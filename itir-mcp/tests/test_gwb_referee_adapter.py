from pathlib import Path
import pytest
from itir_mcp.gwb_referee_adapter import plan, THEOREM_PATH

def test_actor_paths_cannot_select_golden_artifact(tmp_path):
    theorem = tmp_path / THEOREM_PATH
    theorem.parent.mkdir(parents=True)
    theorem.write_text("theorem checked : True := True.intro")
    import hashlib
    d = "sha256:" + hashlib.sha256(theorem.read_bytes()).hexdigest()
    cfg = {"lean_root": str(tmp_path), "demand_ref": "d", "obligation_ref": "o",
           "statement_digest": "s", "artifact_ref": "a", "dependencies": ["dep"]}
    trusted = {"authenticated_local_referee": True, "isolated_checkout_verified": True,
               "domain_scope": "slr-reciprocal-source-query-binding-v1",
               "path": THEOREM_PATH, "gwb_pair": cfg}
    artifact = {"contentDigest": d, "logicalArtifactRef": "a",
                "objectRef": {"uri": theorem.as_uri()}, "transport": {"uri": theorem.as_uri()}}
    data = {"demand_ref": "d", "obligation_ref": "o", "statement_digest": "s"}
    assert plan(trusted, artifact, data)[2] == theorem
    with pytest.raises(ValueError):
        plan(trusted, artifact, dict(data, statement_digest="foreign"))
    with pytest.raises(ValueError):
        plan(trusted, dict(artifact, transport={"uri": "file:///tmp/actor.lean"}), data)
    with pytest.raises(ValueError):
        plan(dict(trusted, isolated_checkout_verified=False), artifact, data)
