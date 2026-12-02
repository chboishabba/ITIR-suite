"""ACP v1 text-only adapter for the existing governed ITIR ChatGPT worker.

No new ChatGPT transport, credential handling, local shell/filesystem tools,
or semantic engine. Remote work is not sandboxed by the local cwd. The
operator must configure an authorized worker/account and dedicated project.
Unknown operations are held, never resent. Session persistence/replay belongs
to the existing PG operation owner, not a second ACP database.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import threading
import time
from dataclasses import dataclass
from typing import Any, Callable
from uuid import uuid4

MAX_PROMPT = 100_000
MAX_MESSAGE = 1_048_576
POLL_SECONDS = 2.0
POLL_LIMIT = 90.0
TOOL_CREATE = "itir.chatgpt.create_conversation"
TOOL_DISPATCH = "itir.chatgpt.dispatch_worker"
TOOL_STATUS = "itir.chatgpt.operation_status"


class RpcError(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


@dataclass
class Session:
    cwd: str
    conversation_id: str | None = None
    operation_id: str | None = None
    held: bool = False
    active: bool = False
    cancelled: bool = False


class Agent:
    def __init__(self, invoke: Callable, send: Callable, *, allowed_root: Path | None,
                 enabled: bool = False, poll_limit: float = POLL_LIMIT,
                 sleep: Callable = time.sleep):
        self.invoke = invoke
        self.send = send
        self.root = allowed_root.resolve() if allowed_root is not None else None
        self.enabled = enabled
        self.poll_limit = poll_limit
        self.sleep = sleep
        self.initialized = False
        self.sessions: dict[str, Session] = {}
        self.lock = threading.RLock()
        self.busy = False
        self.seen: set[tuple[type, Any]] = set()

    def result(self, rid, result):
        self.send({"jsonrpc": "2.0", "id": rid, "result": result})

    def error(self, rid, code, message):
        self.send({"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}})

    def update(self, sid, text):
        self.send({"jsonrpc": "2.0", "method": "session/update", "params": {
            "sessionId": sid, "update": {"sessionUpdate": "agent_message_chunk",
                "content": {"type": "text", "text": text}}
        }})

    def _session(self, params):
        sid = params.get("sessionId")
        if not isinstance(sid, str) or sid not in self.sessions:
            raise RpcError(-32602, "Unknown ACP session; no automatic remote recovery")
        return sid, self.sessions[sid]

    def _prompt_text(self, params):
        blocks = params.get("prompt")
        if not isinstance(blocks, list) or not blocks:
            raise RpcError(-32602, "Text prompt required")
        if any(not isinstance(b, dict) or b.get("type") != "text"
               or not isinstance(b.get("text"), str) for b in blocks):
            raise RpcError(-32602, "Only text prompts are supported")
        text = "\n".join(b["text"] for b in blocks)
        if not text.strip() or len(text) > MAX_PROMPT:
            raise RpcError(-32602, "Empty or oversized prompt")
        return text

    def _call(self, tool, payload):
        envelope = self.invoke(tool, payload)
        if not isinstance(envelope, dict) or envelope.get("ok") is not True:
            raise RuntimeError("ITIR operation did not return a successful envelope")
        result = envelope.get("result")
        if not isinstance(result, dict) or not isinstance(result.get("operation"), dict):
            raise RuntimeError("ITIR operation receipt missing")
        return result["operation"]

    @staticmethod
    def _ref(value):
        return value if isinstance(value, str) and value.strip() else None

    def _run_prompt(self, rid, sid, session, text):
        try:
            with self.lock:
                if session.cancelled:
                    self.result(rid, {"stopReason": "cancelled"})
                    return
            # One authorized mutation per turn. Existing worker transport owns
            # commit receipts. Never fall back to a new conversation or resend.
            if session.conversation_id is None:
                op = self._call(TOOL_CREATE, {"prompt": text, "follow": False})
            else:
                op = self._call(TOOL_DISPATCH, {"conversation_id": session.conversation_id,
                                               "prompt": text, "follow": False})
            operation_id = self._ref(op.get("operation_id"))
            if not operation_id:
                raise RuntimeError("Missing operation identity")
            with self.lock:
                session.operation_id = operation_id
            observed_conversation = self._ref(op.get("conversation_id"))
            if session.conversation_id and observed_conversation and observed_conversation != session.conversation_id:
                raise RuntimeError("Conversation identity changed")
            deadline = time.monotonic() + self.poll_limit
            # Read-only status requests only. An explicit unknown state holds
            # immediately rather than initiating an alternate write.
            while op.get("state") in {"async_starting", "committed", "committed_pending"}:
                with self.lock:
                    if session.cancelled:
                        session.held = True
                        self.result(rid, {"stopReason": "cancelled"})
                        return
                if time.monotonic() >= deadline:
                    raise RuntimeError("Operation status deadline")
                self.sleep(min(POLL_SECONDS, max(0, deadline - time.monotonic())))
                op = self._call(TOOL_STATUS, {"operation_id": operation_id})
                if self._ref(op.get("operation_id")) != operation_id:
                    raise RuntimeError("Operation identity mismatch")
            if op.get("state") != "complete":
                raise RuntimeError("Operation not complete")
            final_conversation = self._ref(op.get("conversation_id"))
            if observed_conversation and final_conversation and observed_conversation != final_conversation:
                raise RuntimeError("Conversation identity changed")
            remote = final_conversation or observed_conversation or session.conversation_id
            if not remote or (session.conversation_id and remote != session.conversation_id):
                raise RuntimeError("Conversation identity missing or changed")
            answer = op.get("assistant_text")
            if not isinstance(answer, str) or not answer.strip():
                raise RuntimeError("Completed operation has no attributable assistant text")
            with self.lock:
                session.conversation_id = remote
                if session.cancelled:
                    session.held = True
                    self.result(rid, {"stopReason": "cancelled"})
                    return
                self.update(sid, answer)
                self.result(rid, {"stopReason": "end_turn"})
        except Exception:
            # Deliberately do not expose transport exceptions/credentials.
            # An exception may follow a committed POST: no automatic resend.
            with self.lock:
                session.held = True
                if session.cancelled:
                    self.result(rid, {"stopReason": "cancelled"})
                else:
                    ref = session.operation_id or "unknown"
                    self.error(rid, -32603, "ITIR turn held; reconcile existing operation "
                               + ref + " before continuing. No resend.")
        finally:
            with self.lock:
                session.active = False
                self.busy = False

    def handle(self, msg):
        if not isinstance(msg, dict):
            self.error(None, -32600, "Invalid request")
            return
        rid = msg.get("id")
        notification = "id" not in msg
        method = msg.get("method")
        params = msg.get("params", {})
        if (msg.get("jsonrpc") != "2.0" or not isinstance(method, str)
                or not isinstance(params, dict)
                or (not notification and type(rid) not in (str, int, type(None)))):
            self.error(None, -32600, "Invalid request")
            return
        with self.lock:
            if not notification:
                key = (type(rid), rid)
                if key in self.seen:
                    # Duplicate RPC IDs must not cause a second remote mutation.
                    # Do not emit a second response for the same request.
                    return
                self.seen.add(key)
            try:
                if method == "session/cancel":
                    _, session = self._session(params)
                    if session.active:
                        session.cancelled = True
                        session.held = True
                    if not notification:
                        self.result(rid, {})
                    return
                if notification:
                    return
                if method == "initialize":
                    if type(params.get("protocolVersion")) is not int or params["protocolVersion"] < 1:
                        raise RpcError(-32602, "Invalid protocol version")
                    self.initialized = True
                    self.result(rid, {"protocolVersion": 1, "agentCapabilities": {
                        "loadSession": False,
                        "promptCapabilities": {"image": False, "audio": False,
                                               "embeddedContext": False},
                        "mcpCapabilities": {"http": False, "sse": False},
                    }, "agentInfo": {"name": "itir-chatgpt", "title": "ITIR ChatGPT",
                                     "version": "0.1.0"}, "authMethods": []})
                    return
                if not self.initialized:
                    raise RpcError(-32600, "Initialize first")
                if method == "session/new":
                    if not self.enabled or self.root is None:
                        raise RpcError(-32603, "Authorized ITIR ACP worker not enabled")
                    cwd = params.get("cwd")
                    if not isinstance(cwd, str) or not Path(cwd).is_absolute():
                        raise RpcError(-32602, "Absolute project cwd required")
                    try:
                        p = Path(cwd).resolve()
                    except (OSError, RuntimeError, ValueError) as exc:
                        raise RpcError(-32602, "Invalid project path") from exc
                    if not p.is_dir() or not p.is_relative_to(self.root):
                        raise RpcError(-32602, "Project outside configured ACP scope")
                    # Client MCP descriptors are not forwarded, invoked or
                    # represented as remote tools. No credential propagation.
                    if len(self.sessions) >= 128:
                        raise RpcError(-32603, "ACP session capacity exhausted")
                    if not isinstance(params.get("mcpServers", []), list):
                        raise RpcError(-32602, "Invalid MCP server list")
                    sid = str(uuid4())
                    self.sessions[sid] = Session(str(p))
                    self.result(rid, {"sessionId": sid})
                    return
                if method == "session/prompt":
                    sid, session = self._session(params)
                    text = self._prompt_text(params)
                    if session.held:
                        raise RpcError(-32603, "Session held; operator reconciliation required")
                    if self.busy or session.active:
                        raise RpcError(-32603, "ITIR worker busy; no dispatch")
                    session.active = True
                    session.cancelled = False
                    session.operation_id = None
                    self.busy = True
                    threading.Thread(target=self._run_prompt,
                                     args=(rid, sid, session, text), daemon=False).start()
                    return
                raise RpcError(-32601, "Unsupported ACP method")
            except RpcError as exc:
                if not notification:
                    self.error(rid, exc.code, str(exc))


def main():
    # ACP owns stdout. Existing adapter logging must not corrupt JSON-RPC.
    wire = os.fdopen(os.dup(sys.stdout.fileno()), "w", encoding="utf-8", buffering=1)
    os.dup2(sys.stderr.fileno(), sys.stdout.fileno())
    out_lock = threading.Lock()

    def send(message):
        with out_lock:
            wire.write(json.dumps(message, ensure_ascii=True, separators=(",", ":")) + "\n")
            wire.flush()

    registry = None

    def invoke(name, payload):
        nonlocal registry
        if name not in {TOOL_CREATE, TOOL_DISPATCH, TOOL_STATUS}:
            raise RuntimeError("ACP tool outside allowlist")
        if registry is None:
            from .registry import build_default_registry
            registry = build_default_registry()
        return registry.invoke(name, payload)

    root = os.environ.get("ITIR_ACP_ALLOWED_ROOT")
    agent = Agent(invoke, send, allowed_root=Path(root) if root else None,
                  enabled=os.environ.get("ITIR_ACP_ENABLE") == "1")
    while True:
        line = sys.stdin.buffer.readline(MAX_MESSAGE + 1)
        if not line:
            break
        if len(line) > MAX_MESSAGE:
            agent.error(None, -32600, "ACP message too large")
            break
        try:
            msg = json.loads(line)
        except (ValueError, UnicodeError):
            agent.error(None, -32700, "Invalid JSON")
            continue
        agent.handle(msg)


if __name__ == "__main__":
    main()
