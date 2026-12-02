"""AO -> T3 local launch seam tests; no provider or GitHub mutations."""
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from itir_mcp.ao_t3_launch import launch_claimed_lane


class T3LaunchTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        claims = self.root / ".autonomous-orchestrator" / "lane_claims"
        claims.mkdir(parents=True)
        (claims / "worker-1.json").write_text(json.dumps({
            "orchestrator_id": "worker-1", "parent_orchestrator_id": "parent-1",
            "lane": "fixture", "lane_claim": "fixture only",
        }))
        self.bin = self.root / "t3"
        self.bin.touch()
        self.calls = []
        self.kwargs = dict(root=self.root, executable=self.bin,
                           orchestrator_id="worker-1", parent_id="parent-1",
                           lane="fixture", provider="codex", model="configured-model",
                           base_ref="master", prompt="fixture prompt", run=self.fake_run)

    def fake_run(self, command, **kwargs):
        self.calls.append((command, kwargs))
        if command[0] == "git":
            return subprocess.CompletedProcess(command, 0, "a"*40 + "\n", "")
        return subprocess.CompletedProcess(command, 0, '{"threadId":"t3-id"}', "")

    def test_one_claimed_launch_and_no_resend(self):
        result = launch_claimed_lane(**self.kwargs)
        self.assertEqual(result["thread_id"], "t3-id")
        self.assertEqual(result["state"], "thread_launched")
        self.assertFalse(result["verified"])
        self.assertFalse(result["actual_worktree_verified"])
        self.assertEqual(self.calls[-1][1]["input"], "fixture prompt")
        self.assertIn("master", self.calls[-1][0])
        self.assertNotIn("--wait", self.calls[-1][0])
        with self.assertRaisesRegex(ValueError, "Existing launch attempt"):
            launch_claimed_lane(**self.kwargs)
        self.assertEqual(sum(cmd[0] != "git" for cmd, _ in self.calls), 1)

    def test_timeout_retains_attempt(self):
        def timeout(command, **kwargs):
            if command[0] == "git":
                return self.fake_run(command, **kwargs)
            self.calls.append((command, kwargs))
            raise subprocess.TimeoutExpired(command, 90)
        self.kwargs["run"] = timeout
        result = launch_claimed_lane(**self.kwargs)
        self.assertEqual(result["state"], "launch_unknown")
        self.assertIsNone(result["thread_id"])
        with self.assertRaises(ValueError):
            launch_claimed_lane(**self.kwargs)
        self.assertEqual(sum(cmd[0] != "git" for cmd, _ in self.calls), 1)

    def test_missing_claim_refuses_before_launch(self):
        self.kwargs["lane"] = "unclaimed"
        with self.assertRaises(ValueError):
            launch_claimed_lane(**self.kwargs)
        self.assertEqual(self.calls, [])


if __name__ == "__main__":
    unittest.main()
