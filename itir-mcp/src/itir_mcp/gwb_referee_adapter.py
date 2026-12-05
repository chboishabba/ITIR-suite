"""Local referee orchestration only. SLR computes semantics and demand binding;
Lean supplies the golden declaration and answer. Never accept actor paths,
answers, executable settings or receipt bodies as referee inputs.
"""
from pathlib import Path
import hashlib
import json
import subprocess
from collections.abc import Mapping

THEOREM_PATH = "DASHI/output-final_aristotle/RequestProject/Slr/GwbMultilingualOffice.lean"
ROOT_THEOREM_PATH = "DASHI/output-final_aristotle/RequestProject/Slr/GwbFamilyClosure.lean"
ROOT_QUERY = "query:gwb:recorded-head-root:v1"
OFFICE_QUERIES = {"query:gwb:office-years:v1", "query:gwb:office-days:v1"}
SCOPE = "slr-reciprocal-source-query-binding-v1"

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return "sha256:" + h.hexdigest()

def within(root, relative):
    require(isinstance(relative, str) and not Path(relative).is_absolute(),
            "trusted relative path required")
    path = (root / relative).resolve(strict=True)
    require(path.is_relative_to(root) and path.is_file(), "path escapes staged root")
    return path

def plan(trusted, artifact, data):
    require(trusted.get("authenticated_local_referee") is True
            and trusted.get("isolated_checkout_verified") is True
            and trusted.get("domain_scope") == SCOPE,
            "independent local staged checkout required")
    cfg = trusted.get("gwb_pair")
    require(isinstance(cfg, Mapping), "trusted pair plan unavailable")
    root = Path(cfg["lean_root"]).resolve(strict=True)
    query = cfg.get("query_ref")
    require(query == ROOT_QUERY or query in OFFICE_QUERIES,
            "unsupported trusted query")
    theorem_path = ROOT_THEOREM_PATH if query == ROOT_QUERY else THEOREM_PATH
    theorem = within(root, theorem_path)
    require(trusted["path"] == theorem_path, "unexpected golden theorem artifact")
    require(data["demand_ref"] == cfg["demand_ref"]
            and data["obligation_ref"] == cfg["obligation_ref"]
            and data["statement_digest"] == cfg["statement_digest"]
            and data.get("da51_address") == cfg.get("da51_address")
            and data.get("checker") in (None, "lean"), "actor demand differs from trusted plan")
    require(artifact.get("contentDigest") == digest(theorem)
            and artifact.get("logicalArtifactRef") == cfg["artifact_ref"]
            and artifact.get("objectRef", {}).get("uri") == theorem.as_uri()
            and artifact.get("transport", {}).get("uri") == theorem.as_uri(),
            "artifact is not the staged exact golden theorem")
    deps = cfg["dependencies"]
    require(isinstance(deps, list) and len(deps) > 0
            and all(isinstance(x, str) and x for x in deps),
            "trusted staged dependency closure required")
    return cfg, root, theorem

def certification_kwargs(trusted, artifact, data):
    cfg, root, _ = plan(trusted, artifact, data)
    return {"source_root": root, "dependencies": cfg["dependencies"],
            "result_kind": cfg["result_kind"]}

def native_check_command(cfg, exe, root, commit, evidence):
    """Only trusted local configuration selects the native verifier.
    Recorded-root reads exact canonical bytes from the original SLR store;
    office semantics retain their independently staged source-file inputs.
    """
    prefix = [str(exe), "gwb-semantic"]
    common = [cfg["demand_ref"], cfg["family_ref"], cfg["left_selector_ref"],
              cfg["right_selector_ref"]]
    query = cfg["query_ref"]
    if query == ROOT_QUERY:
        return (prefix + ["verify-recorded-root-demand"] + common +
                [cfg["statement_digest"], evidence, str(root), commit], root)
    require(query in OFFICE_QUERIES, "unsupported trusted query")
    sources = Path(cfg["source_root"]).resolve(strict=True)
    left = within(sources, cfg["left_source"])
    right = within(sources, cfg["right_source"])
    return (prefix + ["verify-referee-demand"] + common +
            [query, cfg["statement_digest"], evidence, cfg["left_edition"],
             str(left), cfg["right_edition"], str(right), str(root), commit], sources)

def verify_gwb_domain(trusted, kernel, artifact):
    from agda_preflight.kernel_evidence_handoff import validate_kernel_handoff, stable_evidence_ref
    normalized = validate_kernel_handoff(kernel, artifact)
    cfg, root, theorem = plan(trusted, artifact, {
        "demand_ref": normalized["demand_ref"], "obligation_ref": normalized["obligation_ref"],
        "statement_digest": normalized["statement_digest"],
        "da51_address": normalized["da51_address"], "checker": normalized["checker"]})
    require(normalized["source_revision"] == "git:" + trusted["subject_commit"]
            and normalized["checker"] == "lean"
            and normalized["result_kind"] == cfg["result_kind"]
            and normalized["dependencies"] == cfg["dependencies"]
            and normalized["artifact_digest"] == digest(theorem),
            "kernel result differs from trusted staged proof")
    exe = Path(cfg["native_executable"]).resolve(strict=True)
    require(exe.is_file() and digest(exe) == cfg["native_executable_digest"],
            "independently staged SLR executable mismatch")
    evidence = stable_evidence_ref(normalized)
    command, cwd = native_check_command(cfg, exe, root, trusted["subject_commit"], evidence)
    # The independently staged binary runs the native and golden checks;
    # no caller payload or precomputed answer is passed to it.
    try:
        completed = subprocess.run(command, check=True, capture_output=True, timeout=90,
                                   cwd=str(cwd))
    except (subprocess.SubprocessError, OSError) as exc:
        raise ValueError("independent native/golden execution held") from exc
    require(len(completed.stdout) <= 8 << 20, "oversized native readback")
    result = json.loads(completed.stdout)
    require(digest(exe) == cfg["native_executable_digest"] and
            digest(theorem) == normalized["artifact_digest"], "staged input changed")
    require(result.get("schema") == "slr.native-referee-demand-readback.v1"
            and result.get("exact_demand_bound") is True
            and result.get("candidate_only") is True
            and result.get("referee_authority_paid") is False
            and result.get("world_truth_paid") is False
            and result.get("writes_database") is False, "invalid native demand readback")
    parity = result["pair_parity"]
    require(parity["native_golden_bounded_answer_equal"] is True
            and parity["statement_digest_verified"] is True
            and parity["derived_statement_digest"] == cfg["statement_digest"]
            and parity["golden_commit"] == trusted["subject_commit"]
            and parity["statement_material"]["lean_version"] == normalized["checker_revision"]
            and "sha256:" + parity["theorem_source_sha256"] == normalized["artifact_digest"],
            "native/golden theorem-demand mismatch")
    binding = parity["native_binding_candidate"]["proposed_binding"]
    answer = parity["native_binding_candidate"]["proposed_answer"]
    p = result["persisted_demand"]
    require(binding["evidence_ref"] == evidence and binding["family_ref"] == cfg["family_ref"]
            and binding["query_ref"] == cfg["query_ref"]
            and binding["left_selector_ref"] == cfg["left_selector_ref"]
            and binding["right_selector_ref"] == cfg["right_selector_ref"]
            and p["demand_ref"] == normalized["demand_ref"]
            and p["obligation_ref"] == normalized["obligation_ref"]
            and p["statement_digest"] == normalized["statement_digest"]
            and p["da51_address"] == normalized["da51_address"]
            and p["result_kind"] == normalized["result_kind"],
            "native demand and certified artifact diverged")
    premise = dict(p, evidence_ref=evidence,
                   **{k: normalized[k] for k in ("artifact_ref", "artifact_digest",
                       "checker", "checker_revision", "source_revision", "producer", "dependencies")})
    return {"slr_premise_binding": premise, "slr_reciprocal_query_binding": binding,
            "slr_reciprocal_query_answer": answer}
