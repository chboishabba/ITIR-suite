"""Transport-only fixtures; the native SLR status command owns semantics."""
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from itir_mcp.contracts import ToolExecutionError
from itir_mcp.factory_status_transport import factory_status_transport


class FactoryStatusTransportTests(unittest.TestCase):
    def test_passes_configured_scope_and_returns_native_response(self):
        with TemporaryDirectory() as d:
            binary = Path(d) / "sl-factory"
            binary.touch()
            with patch.dict(os.environ, {"ITIR_SLR_FACTORY_BIN": str(binary),
                                        "ITIR_SLR_FACTORY_OBJECTIVE": "smii"}):
                with patch("itir_mcp.factory_status_transport.subprocess.run") as run:
                    run.return_value = subprocess.CompletedProcess([], 0,
                        '{"schema":"slr.factory_status.v1","candidate_only":true}', "")
                    self.assertTrue(factory_status_transport()["candidate_only"])
                    self.assertEqual(run.call_args.args[0], [str(binary), "status", "smii"])

    def test_unconfigured_or_wrong_response_holds(self):
        with patch.dict(os.environ, {"ITIR_SLR_FACTORY_BIN": "",
                                    "ITIR_SLR_FACTORY_OBJECTIVE": ""}):
            with self.assertRaises(ToolExecutionError):
                factory_status_transport()
        with TemporaryDirectory() as d:
            binary = Path(d) / "sl-factory"
            binary.touch()
            with patch.dict(os.environ, {"ITIR_SLR_FACTORY_BIN": str(binary),
                                        "ITIR_SLR_FACTORY_OBJECTIVE": "smii"}):
                with patch("itir_mcp.factory_status_transport.subprocess.run") as run:
                    run.return_value = subprocess.CompletedProcess([], 0, '{"schema":"wrong"}', "")
                    with self.assertRaises(ToolExecutionError):
                        factory_status_transport()
