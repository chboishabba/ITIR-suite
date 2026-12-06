"""Local AO -> T3 launch seam, not a new scheduler or a verification gate.

One operator-configured coordinator, one existing AO lane claim per attempt.
T3 launches via its documented host CLI. A durable attempt marker is written
before launch; missing output, process crash or timeout is hold/no-resend.
The marker is transport evidence, not an atomic AO lane lease or proof receipt.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Callable

SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z")


def _id(value):
    if not isinstance(value, str) or not SAFE_ID.fullmatch(value):
        raise ValueError("Invalid AO identifier")
    return value


def _write_once(path: Path, payload: dict):
    # Exclusive creation makes a lost launch result a hold, including a crash
    # before the receipt is fully written. Never delete the attempt on failure.
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(payload, f, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def launch_claimed_lane(*, root: Path, executable: Path, orchestrator_id: str,
                        parent_id: str, lane: str, provider: str, model: str,
                        base_ref: str, prompt: str, run: Callable = subprocess.run):
    root = root.resolve(strict=True)
    executable = executable.resolve(strict=True)
    if not root.is_dir() or not executable.is_file():
        raise ValueError("Invalid configured T3 root or executable")
    orchestrator_id, parent_id = _id(orchestrator_id), _id(parent_id)
    if (not lane.strip() or not provider.strip() or not model.strip()
            or not base_ref.strip() or base_ref.startswith("-")
            or not prompt.strip() or len(prompt) > 100_000):
        raise ValueError("Missing launch coordinates")
    cp = root / ".autonomous-orchestrator"
    claim_path = cp / "lane_claims" / (orchestrator_id + ".json")
    claim = json.loads(claim_path.read_text(encoding="utf-8"))
    if (claim.get("orchestrator_id") != orchestrator_id
            or claim.get("parent_orchestrator_id") != parent_id
            or claim.get("lane") != lane
            or not isinstance(claim.get("lane_claim"), str)
            or not claim["lane_claim"].strip()):
        raise ValueError("Existing AO claim does not match launch")
    # The operator owns admission in this serialized P0 slice; these legacy
    # claim files do not authenticate operational independence or fences.
    # Resolve the intended base before launch, never use an implicit main.
    base = run(["git", "-C", str(root), "rev-parse", "--verify", base_ref + "^{commit}"],
               text=True, capture_output=True, timeout=10, check=False)
    sha = base.stdout.strip()
    if base.returncode != 0 or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", sha):
        raise ValueError("Cannot resolve intended Git base")
    attempts = cp / "t3_launches"
    attempts.mkdir(mode=0o700, exist_ok=True)
    marker = attempts / (orchestrator_id + ".attempt.json")
    result_path = attempts / (orchestrator_id + ".result.json")
    title = "AO " + orchestrator_id
    binding = {
        "schema": "itir.ao.t3_launch.v1", "orchestrator_id": orchestrator_id,
        "parent_orchestrator_id": parent_id, "lane": lane,
        "repo_root": str(root), "provider": provider, "model": model,
        "base_ref": base_ref, "intended_base_sha": sha,
        "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "title": title, "state": "launch_attempted",
        "promotion_state": "candidate_only",
    }
    try:
        _write_once(marker, binding)
    except FileExistsError as exc:
        raise ValueError("Existing launch attempt; inspect T3 and reconcile, never resend") from exc
    outcome = {**binding, "state": "launch_unknown", "thread_id": None,
               "verified": False, "actual_worktree_verified": False}
    # No --wait: a successful launch is not proof that a turn or background
    # work finished. T3 owns thread lifecycle and worktree creation.
    try:
        response = run([str(executable), "thread", "start", str(root), "-",
                        "--provider", provider, "--model", model,
                        "--worktree", base_ref, "--title", title, "--json"],
                       input=prompt, text=True, capture_output=True, timeout=90, check=False)
        if response.returncode == 0 and len(response.stdout) <= 1_048_576:
            body = json.loads(response.stdout)
            thread_id = body.get("threadId") if isinstance(body, dict) else None
            if isinstance(thread_id, str) and thread_id.strip():
                outcome.update(state="thread_launched", thread_id=thread_id)
    except (OSError, subprocess.TimeoutExpired, ValueError, UnicodeError):
        pass
    _write_once(result_path, outcome)
    return outcome


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--orchestrator-id", required=True)
    parser.add_argument("--parent-id", required=True)
    parser.add_argument("--lane", required=True)
    parser.add_argument("--base-ref", required=True)
    args = parser.parse_args()
    if os.environ.get("ITIR_AO_T3_ENABLE") != "1":
        parser.error("Explicit local AO T3 launch opt-in is required")
    names = ("ITIR_AO_T3_ROOT", "ITIR_AO_T3_BIN", "ITIR_AO_T3_PROVIDER", "ITIR_AO_T3_MODEL")
    if not all(os.environ.get(name) for name in names):
        parser.error("Configure the dedicated project, executable, provider and model")
    root, binary = (Path(os.environ[name]) for name in names[:2])
    if not root.is_absolute() or not binary.is_absolute():
        parser.error("Configure absolute local paths")
    prompt = sys.stdin.read(100_001)
    try:
        result = launch_claimed_lane(root=root, executable=binary,
            orchestrator_id=args.orchestrator_id, parent_id=args.parent_id,
            lane=args.lane, base_ref=args.base_ref, prompt=prompt,
            provider=os.environ[names[2]], model=os.environ[names[3]])
    except (ValueError, OSError, subprocess.TimeoutExpired):
        parser.exit(2, "AO T3 launch refused or held; inspect existing attempt before any retry\n")
    print(json.dumps(result, sort_keys=True))
    if result["state"] != "thread_launched":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
