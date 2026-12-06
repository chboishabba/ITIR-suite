"""Thin transport for SLR's Rust ACP provider; no lifecycle decisions here."""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys

_ALLOWED = {
    "itir.chatgpt.create_conversation",
    "itir.chatgpt.dispatch_worker",
    "itir.chatgpt.operation_status",
}
_MAX_REQUEST = 1_048_576


def main() -> None:
    binary = os.environ.get("ITIR_SLR_ACP_BIN", "")
    if not binary or not Path(binary).is_absolute() or not Path(binary).is_file():
        raise SystemExit("Configure the native SLR ACP binary")
    os.execv(binary, [binary])


def invoke_once() -> None:
    # Preserve one JSON response on stdout; existing registry logging is
    # redirected to stderr. This is only a fixed capability transport.
    wire = os.fdopen(os.dup(sys.stdout.fileno()), "w", encoding="utf-8")
    os.dup2(sys.stderr.fileno(), sys.stdout.fileno())
    try:
        raw = sys.stdin.buffer.read(_MAX_REQUEST + 1)
        if len(raw) > _MAX_REQUEST:
            raise ValueError("oversized transport request")
        request = json.loads(raw)
        if (
            not isinstance(request, dict)
            or set(request) != {"tool", "payload"}
            or request["tool"] not in _ALLOWED
            or not isinstance(request["payload"], dict)
        ):
            raise ValueError("outside fixed worker transport schema")
        from .registry import build_default_registry

        response = build_default_registry().invoke(request["tool"], request["payload"])
        json.dump(response, wire, ensure_ascii=True, separators=(",", ":"))
        wire.write("\n")
        wire.flush()
    except Exception:
        raise SystemExit("ITIR worker transport unavailable") from None
    finally:
        wire.close()
