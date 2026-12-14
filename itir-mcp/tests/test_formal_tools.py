from __future__ import annotations

import pytest

from itir_mcp.contracts import ToolInputError
from itir_mcp.formal_tools import _digest, get_formal_tools


class FakePreflight:
    def diagnose(self, target, errors_only=False, limit=10):
        return {"target": target, "diagnostics": ["x" * 3000], "count": 1}

    def next_error(self, target, require_fix=False):
        return {"target": target, "error": "missing proof"}

    def affected(self, target, within=None):
        return {"target": target, "within": within}

    def related_symbols(self, symbol, include_history=False, limit=10):
        return {"symbol": symbol, "match": "similar"}

    def discover(self, query, limit=10):
        return {"query": query}

    def round_lineage(self, prefix=None):
        return {"prefix": prefix}

    def proof_route_for_obligation(self, query, **kwargs):
        limit = kwargs.pop("limit")
        return {"query": query, **kwargs, "route_id": "route",
                "external_route_id": "external-route", "absence_status": "search_incomplete",
                "debt_kind": "discovery-debt", "recommended_backend": "repository-discovery",
                "generation_permitted": False, "authority": "routing-only",
                "establishes_proof": False, "translation_establishes_proof": False,
                "discovery": {"query": query, "limit": limit},
                "matches": [{"kind": "live", "symbol_id": f"owner:{i}", "similarity": None}
                            for i in range(3)]}

    def da51_resolve(self, address):
        return {"address": address}

    def formal_evidence_for_obligation(self, *, demand_ref, external_obligation_ref, statement_digest):
        return {"demand_ref": demand_ref, "external_obligation_ref": external_obligation_ref,
                "statement_digest": statement_digest}


def handlers(**kwargs):
    return {spec.name: handler for spec, handler in get_formal_tools(
        tools_provider=FakePreflight, **kwargs)}


def test_inspect_is_bounded_deterministic_and_candidate_only():
    inspect = handlers()["itir.formal.inspect"]
    a = inspect({"target": "Example.agda"})
    b = inspect({"target": "Example.agda"})
    assert a == b
    assert a["candidate_only"] is True
    assert a["establishes_proof"] is False
    assert len(a["summary"]["diagnostics"][0]) < 2500


def test_similarity_and_route_cannot_establish_proof():
    tools = handlers()
    similar = tools["itir.formal.inspect"]({
        "action": "related_symbols", "symbol": "prove"})
    routed = tools["itir.formal.route"]({"query": "obligation",
        "demand_ref": "demand", "external_obligation_ref": "obligation",
        "statement_digest": "statement", "limit": 2})
    assert similar["authority_kind"] == "similarity"
    assert routed["authority_kind"] == "obligation_routing"
    assert not similar["establishes_proof"]
    assert not routed["establishes_proof"]


def test_route_retains_exact_scope_and_one_discovery_under_the_requested_limit():
    route = handlers()["itir.formal.route"]
    request = {"query": "goal", "demand_ref": "d", "external_obligation_ref": "o",
               "statement_digest": "s", "target_prover": "agda", "limit": 2}
    result = route(request)
    binding = result["route_binding"]
    assert all(binding[k] == request[k] for k in request if k != "limit")
    assert binding["requested_limit"] == 2
    assert binding["external_route_id"] == "external-route"
    assert binding["generation_permitted"] is False
    assert result["discovery"]["evidence_digest"] == _digest({"query": "goal", "limit": 2})
    assert result["candidate_matches"] == [
        {"kind": "live", "symbol_id": "owner:0", "similarity": None},
        {"kind": "live", "symbol_id": "owner:1", "similarity": None}]
    assert result["candidate_match_count"] == 3
    assert result["candidate_matches_truncated"] is True
    assert result["establishes_proof"] is False
    for bad in (0, 51, True, "2"):
        with pytest.raises(ToolInputError):
            route({**request, "limit": bad})


def test_route_rejects_foreign_scope_and_missing_discovery():
    class Foreign(FakePreflight):
        def proof_route_for_obligation(self, query, **kwargs):
            raw = super().proof_route_for_obligation(query, **kwargs)
            raw["statement_digest"] = "foreign"
            return raw
    class Missing(FakePreflight):
        def proof_route_for_obligation(self, query, **kwargs):
            raw = super().proof_route_for_obligation(query, **kwargs)
            del raw["discovery"]
            return raw
    request = {"query": "goal", "demand_ref": "d", "external_obligation_ref": "o",
               "statement_digest": "s"}
    for provider in (Foreign, Missing):
        route = {spec.name: handler for spec, handler in get_formal_tools(
            tools_provider=provider)}["itir.formal.route"]
        with pytest.raises(ToolInputError):
            route(request)


def test_interactive_success_cannot_self_certify():
    tools = handlers(interactive_backend=lambda _: {
        "goal_solved": True, "establishes_proof": True,
        "candidate_only": False, "authority_kind": "isolated_kernel_check",
    })
    result = tools["itir.formal.refine"]({"target": "Hole.agda"})
    assert result["candidate_only"] is True
    assert result["establishes_proof"] is False
    assert result["authority_kind"] == "interactive_goal"
    rejected = tools["itir.formal.certify"]({
        **result, "authenticated_local_referee": True})
    assert rejected["status"] == "held"
    assert rejected["kernel_handoff_eligible"] is False


def test_unavailable_interactive_backend_is_non_authoritative():
    result = handlers()["itir.formal.refine"]({})
    assert result["status"] == "unavailable"
    assert result["candidate_only"] is True


def test_kernel_handoff_requires_independent_referee_and_exact_digests():
    artifact = {"schemaVersion": "artifact-resolution-receipt/v1",
                "contentDigest": "artifact", "verified": True,
                "authority": "transport-only", "establishesProof": False,
                "logicalArtifactRef": "proof.agda"}
    kernel = {"schemaVersion": "kernel-certification-receipt/v1",
              "authority": "formal-checker-only", "certifiesFormalResult": True,
              "createsLegalAuthority": False, "applicabilityPromoted": False,
              "claimTruthPromoted": False, "certificationState": "kernel-certified",
              "sourceRevision": "git:" + "a" * 40,
              "artifactRef": "proof.agda", "artifactDigest": "artifact",
              "checker": "agda", "checkerRevision": "2.9",
              "dependencies": ["cubical@v1"]}
    normalized = {"artifact_digest": "artifact"}
    trusted = {
        "authenticated_local_referee": True,
        "independent_kernel_success": True,
        "subject_commit": "a" * 40,
        "source_digest": "artifact",
        "artifact_digest": "artifact",
        "checker_digest": _digest({"checker": "agda", "revision": "2.9"}),
        "dependency_digest": _digest(["cubical@v1"]),
    }
    def certifier(**kwargs):
        return kernel

    def validator(receipt, resolution):
        assert receipt is kernel
        assert resolution is artifact
        return normalized

    payload = {"artifact_resolution_receipt": artifact,
               "demand_ref": "d", "obligation_ref": "o",
               "statement_digest": "s"}
    certify = handlers(certifier=certifier, handoff_validator=validator,
                       referee_context=lambda: trusted)["itir.formal.certify"]
    assert certify(payload)["kernel_handoff_eligible"] is True
    assert certify({**payload, "authority_kind": "similarity"})[
        "kernel_handoff_eligible"] is False
    trusted["dependency_digest"] = ""
    assert certify(payload)["kernel_handoff_eligible"] is False
    trusted["dependency_digest"] = _digest(["cubical@v1"])
    trusted["authenticated_local_referee"] = False
    assert certify(payload)["kernel_handoff_eligible"] is False


def test_no_referee_context_never_executes_certifier():
    def forbidden(**kwargs):
        raise AssertionError("actor must not trigger local certification")
    result = handlers(certifier=forbidden)["itir.formal.certify"]({
        "artifact_resolution_receipt": {}, "demand_ref": "x"})
    assert result["status"] == "held"


def test_formal_evidence_routing_uses_keyword_only_identity():
    result = handlers()["itir.formal.route"]({
        "action": "formal_evidence_for_obligation",
        "demand_ref": "demand",
        "external_obligation_ref": "obligation",
        "statement_digest": "sha256:statement",
    })
    assert result["summary"] == {
        "demand_ref": "demand",
        "external_obligation_ref": "obligation",
        "statement_digest": "sha256:statement",
    }
    assert result["candidate_only"] is True


def test_kernel_metadata_tampering_fails_closed():
    artifact = {
        "schemaVersion": "artifact-resolution-receipt/v1",
        "contentDigest": "a", "verified": True,
        "authority": "transport-only", "establishesProof": False,
        "logicalArtifactRef": "file.agda",
    }
    kernel = {
        "schemaVersion": "kernel-certification-receipt/v1",
        "authority": "formal-checker-only", "certifiesFormalResult": True,
        "createsLegalAuthority": False, "applicabilityPromoted": False,
        "claimTruthPromoted": False, "certificationState": "kernel-certified",
        "sourceRevision": "git:" + "b" * 40,
        "artifactRef": "file.agda", "artifactDigest": "a",
        "checker": "agda", "checkerRevision": "2.9",
        "dependencies": ["lib-a"],
    }
    trusted = {
        "authenticated_local_referee": True,
        "independent_kernel_success": True,
        "subject_commit": "b" * 40,
        "source_digest": "a", "artifact_digest": "a",
        "checker_digest": _digest({"checker": "agda", "revision": "2.9"}),
        "dependency_digest": _digest(["lib-a"]),
    }
    def certifier(**kwargs):
        return kernel

    certify = handlers(
        certifier=certifier,
        handoff_validator=lambda *_: {"artifact_digest": "a"},
        referee_context=lambda: trusted,
    )["itir.formal.certify"]
    request = {"artifact_resolution_receipt": artifact,
               "demand_ref": "d", "obligation_ref": "o", "statement_digest": "s"}
    assert certify(request)["kernel_handoff_eligible"] is True
    for field, forged in (
        ("checkerRevision", "2.8"),
        ("dependencies", ["lib-b"]),
        ("authority", "candidate-only"),
        ("claimTruthPromoted", True),
        ("artifactRef", "other.agda"),
        ("sourceRevision", "git:" + "c" * 40),
    ):
        original = kernel[field]
        kernel[field] = forged
        assert certify(request)["kernel_handoff_eligible"] is False, field
        kernel[field] = original
    artifact["contentDigest"] = "stale"
    assert certify(request)["kernel_handoff_eligible"] is False
