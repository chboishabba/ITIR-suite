from pathlib import Path
import pytest
from itir_mcp.gwb_referee_adapter import plan, native_check_command, THEOREM_PATH, ROOT_THEOREM_PATH, ROOT_QUERY

def test_actor_paths_cannot_select_golden_artifact(tmp_path):
    theorem = tmp_path / THEOREM_PATH
    theorem.parent.mkdir(parents=True)
    theorem.write_text("theorem checked : True := True.intro")
    import hashlib
    d = "sha256:" + hashlib.sha256(theorem.read_bytes()).hexdigest()
    cfg = {"lean_root": str(tmp_path), "demand_ref": "d", "obligation_ref": "o",
           "statement_digest": "s", "artifact_ref": "a", "dependencies": ["dep"],
           "query_ref": "query:gwb:office-years:v1"}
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

def test_root_query_selects_only_original_family_closure_theorem(tmp_path):
    import hashlib
    theorem = tmp_path / ROOT_THEOREM_PATH
    theorem.parent.mkdir(parents=True)
    theorem.write_text("theorem checked : True := True.intro")
    cfg = {"lean_root": str(tmp_path), "demand_ref": "d", "obligation_ref": "o",
           "statement_digest": "s", "artifact_ref": "a", "dependencies": ["dep"],
           "query_ref": ROOT_QUERY, "family_ref": "family",
           "left_selector_ref": "book", "right_selector_ref": "wiki"}
    trusted = {"authenticated_local_referee": True, "isolated_checkout_verified": True,
               "domain_scope": "slr-reciprocal-source-query-binding-v1",
               "path": ROOT_THEOREM_PATH, "gwb_pair": cfg}
    artifact = {"contentDigest": "sha256:" + hashlib.sha256(theorem.read_bytes()).hexdigest(),
                "logicalArtifactRef": "a", "objectRef": {"uri": theorem.as_uri()},
                "transport": {"uri": theorem.as_uri()}}
    data = {"demand_ref": "d", "obligation_ref": "o", "statement_digest": "s"}
    assert plan(trusted, artifact, data)[2] == theorem
    with pytest.raises(ValueError):
        plan(dict(trusted, path=THEOREM_PATH), artifact, data)
    cmd, cwd = native_check_command(cfg, tmp_path / "native", tmp_path, "commit", "evidence")
    assert cmd == [str(tmp_path / "native"), "gwb-semantic", "verify-recorded-root-demand",
                   "d", "family", "book", "wiki", "s", "evidence", str(tmp_path), "commit"]
    assert cwd == tmp_path
    with pytest.raises(ValueError):
        native_check_command(dict(cfg, query_ref="foreign"), tmp_path / "native", tmp_path, "c", "e")
