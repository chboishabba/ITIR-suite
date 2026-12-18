"""ACP wire and mutation-boundary fixtures; no live ChatGPT account calls."""
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import time
import unittest

from itir_mcp.chatgpt_acp import Agent, TOOL_CREATE, TOOL_DISPATCH, TOOL_STATUS


def receipt(**op):
    return {"ok": True, "result": {"operation": op}}


class ACPTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.messages = []
        self.calls = []
        self.results = []
        self.agent = Agent(self.invoke, self.messages.append, allowed_root=self.root,
                           enabled=True, sleep=lambda _: None)
        self.request(0, "initialize", {"protocolVersion": 1})
        self.request(1, "session/new", {"cwd": str(self.root), "mcpServers": []})
        self.sid = self.messages[-1]["result"]["sessionId"]

    def invoke(self, name, payload):
        self.calls.append((name, payload))
        return self.results.pop(0)

    def request(self, rid, method, params):
        self.agent.handle({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})

    def prompt(self, rid, text="test"):
        self.request(rid, "session/prompt", {"sessionId": self.sid,
                     "prompt": [{"type": "text", "text": text}]})

    def wait(self):
        deadline = time.monotonic() + 2
        while self.agent.busy and time.monotonic() < deadline:
            time.sleep(0.001)
        self.assertFalse(self.agent.busy)

    def test_creation_and_continuation(self):
        self.assertEqual(self.calls, [])
        self.results.extend([
            receipt(operation_id="op1", state="committed_pending", conversation_id="c1"),
            receipt(operation_id="op1", state="complete", assistant_text="first"),
            receipt(operation_id="op2", state="complete", assistant_text="second"),
        ])
        self.prompt(2)
        self.wait()
        self.assertEqual(self.messages[-1]["result"]["stopReason"], "end_turn")
        self.assertEqual(self.messages[-2]["params"]["update"]["content"]["text"], "first")
        self.prompt(3)
        self.wait()
        self.assertEqual([n for n, _ in self.calls], [TOOL_CREATE, TOOL_STATUS, TOOL_DISPATCH])
        self.assertEqual(self.calls[-1][1]["conversation_id"], "c1")
        self.prompt(3)
        self.assertEqual(len(self.calls), 3)

    def test_unknown_holds_no_resend(self):
        self.results.append(receipt(operation_id="op1", state="commit_unknown"))
        self.prompt(2)
        self.wait()
        self.assertIn("op1", self.messages[-1]["error"]["message"])
        self.prompt(3)
        self.assertIn("held", self.messages[-1]["error"]["message"])
        self.assertEqual(len(self.calls), 1)

    def test_missing_or_mismatched_receipt_holds(self):
        self.results.extend([receipt(operation_id="op1", state="committed"),
                             receipt(operation_id="wrong", state="complete",
                                     conversation_id="c1", assistant_text="unrelated")])
        self.prompt(2)
        self.wait()
        self.assertTrue(self.agent.sessions[self.sid].held)
        self.assertFalse(any(m.get("method") == "session/update" for m in self.messages))

    def test_complete_without_answer_holds(self):
        self.results.append(receipt(operation_id="op1", state="complete", conversation_id="c1"))
        self.prompt(2)
        self.wait()
        self.assertIn("error", self.messages[-1])

    def test_scope_and_unsupported_content(self):
        self.request(2, "session/new", {"cwd": "/", "mcpServers": []})
        self.assertIn("error", self.messages[-1])
        self.request(3, "session/prompt", {"sessionId": self.sid,
                     "prompt": [{"type": "image", "data": "abc"}]})
        self.assertIn("error", self.messages[-1])
        self.assertEqual(self.calls, [])

    def test_cancel_and_busy_hold(self):
        entered, release = threading.Event(), threading.Event()

        def blocking(name, payload):
            self.calls.append((name, payload))
            entered.set()
            release.wait(2)
            return receipt(operation_id="op1", state="complete",
                           conversation_id="c1", assistant_text="not emitted")

        self.agent.invoke = blocking
        self.addCleanup(release.set)
        self.prompt(2)
        self.assertTrue(entered.wait(1))
        self.prompt(3)
        self.assertIn("busy", self.messages[-1]["error"]["message"])
        self.agent.handle({"jsonrpc": "2.0", "method": "session/cancel",
                           "params": {"sessionId": self.sid}})
        release.set()
        self.wait()
        self.assertEqual(self.messages[-1]["result"]["stopReason"], "cancelled")
        self.assertTrue(self.agent.sessions[self.sid].held)
        self.prompt(4)
        self.assertEqual(len(self.calls), 1)

    def test_disabled_default(self):
        a = Agent(self.invoke, self.messages.append, allowed_root=self.root)
        a.handle({"jsonrpc": "2.0", "id": 0, "method": "initialize",
                  "params": {"protocolVersion": 1}})
        a.handle({"jsonrpc": "2.0", "id": 1, "method": "session/new",
                  "params": {"cwd": str(self.root), "mcpServers": []}})
        self.assertIn("error", self.messages[-1])
        self.assertEqual(self.calls, [])


if __name__ == "__main__":
    unittest.main()
