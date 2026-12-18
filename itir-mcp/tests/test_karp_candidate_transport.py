"""Transport-only tests. Native arithmetic is separately tested in SLR #82."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from itir_mcp.contracts import ToolInputError
from itir_mcp.karp_candidate_transport import karp_candidate


class NativeKarpTransportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.bin = Path(self.tmp.name) / "sl-karp-cut"
        self.bin.touch()
        env = patch.dict(os.environ, {"ITIR_SLR_KARP_CUT_BIN": str(self.bin)})
        env.start()
        self.addCleanup(env.stop)
        self.payload = {
            "revision": "fixture:rev1",
            "vertices": ["a", "b", "c"],
            "edges": [
                {"source_ref": "p", "from": 0, "to": 1, "weight": 1},
                {"source_ref": "m", "from": 1, "to": 2, "weight": 3},
                {"source_ref": "c", "from": 2, "to": 0, "weight": -9},
            ],
            "node_budget": 64,
        }

    @patch("itir_mcp.karp_candidate_transport.subprocess.run")
    def test_candidate_not_dispatch(self, run):
        run.return_value = subprocess.CompletedProcess(
            [str(self.bin)], 0, "KARP1\tfixture:rev1\t010\t4\t4\t5\t1\n", ""
        )
        result = karp_candidate(self.payload)
        self.assertEqual(result["native_result"]["score"], "4")
        self.assertEqual(result["native_result"]["labels"], {"a": 0, "b": 1, "c": 0})
        self.assertTrue(result["candidate_only"])
        self.assertFalse(result["dispatch_authorized"])
        self.assertFalse(result["source_receipt_verified"])
        self.assertFalse(result["proof_authority"])
        self.assertEqual(run.call_args.args[0], [str(self.bin)])
        self.assertIn("E\tc\t2\t0\t-9\n", run.call_args.kwargs["input"])
        self.assertEqual(run.call_args.kwargs["timeout"], 90)

    @patch("itir_mcp.karp_candidate_transport.subprocess.run")
    def test_bad_envelope_rejected(self, run):
        for output in (
            "KARP1\twrong\t010\t4\t4\t5\t1\n",
            "KARP1\tfixture:rev1\t012\t4\t4\t5\t1\n",
            "KARP1\tfixture:rev1\t010\t4\t3\t5\t0\n",
            "KARP1\tfixture:rev1\t010\t4\t5\t5\t1\n",
            "KARP1\tfixture:rev1\t010\t4\t4\t65\t1\n",
        ):
            run.return_value = subprocess.CompletedProcess([], 0, output, "")
            with self.assertRaises(ToolInputError):
                karp_candidate(self.payload)

    @patch("itir_mcp.karp_candidate_transport.subprocess.run")
    def test_failure_or_timeout_is_held(self, run):
        run.return_value = subprocess.CompletedProcess([], 2, "", "rejected")
        with self.assertRaises(ToolInputError):
            karp_candidate(self.payload)
        run.side_effect = subprocess.TimeoutExpired([], 90)
        with self.assertRaises(ToolInputError):
            karp_candidate(self.payload)
        self.assertEqual(run.call_count, 2)

    @patch("itir_mcp.karp_candidate_transport.subprocess.run")
    def test_wire_injection_rejected_before_native(self, run):
        self.payload["vertices"][0] = "a\nEND"
        with self.assertRaises(ToolInputError):
            karp_candidate(self.payload)
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
