"""Thin read-only transport to the SLR Rust factory status command."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess

from .contracts import JsonDict, ToolExecutionError


def factory_status_transport() -> JsonDict:
    binary = os.environ.get("ITIR_SLR_FACTORY_BIN", "")
    objective = os.environ.get("ITIR_SLR_FACTORY_OBJECTIVE", "")
    if not binary or not Path(binary).is_absolute() or not Path(binary).is_file() or not objective:
        raise ToolExecutionError("Native SLR factory status is not configured")
    # The operator configures the one readable objective; the remote caller
    # cannot supply a path, arbitrary SQL, another objective or a mutation.
    try:
        result = subprocess.run(
            [binary, "status", objective],
            capture_output=True, text=True, encoding="utf-8", timeout=15, check=False,
        )
        if result.returncode != 0 or len(result.stdout) > 16 * 1024 * 1024:
            raise ValueError("native command failed")
        envelope = json.loads(result.stdout)
        if not isinstance(envelope, dict) or envelope.get("schema") != "slr.factory_status.v1":
            raise ValueError("unexpected native response")
    except (OSError, ValueError, UnicodeError, subprocess.TimeoutExpired) as exc:
        raise ToolExecutionError("Native SLR factory status unavailable") from exc
    return envelope
