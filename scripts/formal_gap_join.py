#!/usr/bin/env python3
"""Deterministic formal gap join over the existing itir.formal.route tool.

Consumes newline-delimited obligation requests, emits newline-delimited
candidate-only, source-bound discovery/route projections from the same observation.
This is NOT an LLM agent,
theorem prover, database, indexer or source-translator.

Example:
  PYTHONPATH=itir-mcp/src python scripts/formal_gap_join.py \
      --input /tmp/obligations.jsonl --output /tmp/gap-candidates.jsonl

Default provider delegates to ITIR's existing DashiAgdaMcpTools. All outputs
are explicitly non-certifying. A separate kernel referee is needed to pay
any obligation. No external network or third-party publication is performed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Callable, Mapping, Any

MAX_INPUT = 500
MAX_LIMIT = 50


def _fingerprint(value: object) -> str:
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _nonempty(item: Mapping[str, object], name: str) -> str:
    value = item.get(name)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} required")
    return value.strip()


def normalize(item: Mapping[str, object]) -> dict[str, object]:
    identity = _nonempty(item, "obligation_ref")
    query = _nonempty(item, "query")
    target = _nonempty(item, "target_prover").lower()
    if target not in {"agda", "lean"}:
        raise ValueError("target_prover must be agda or lean")
    digest = _nonempty(item, "statement_digest")
    if not (len(digest) == 64 and all(x in "0123456789abcdefABCDEF" for x in digest)):
        raise ValueError("statement_digest must be a SHA256 hex digest")
    limit = item.get("limit", 10)
    if type(limit) is not int or not 1 <= limit <= MAX_LIMIT:
        raise ValueError("limit must be 1..50")
    return {"obligation_ref": identity, "query": query,
            "target_prover": target, "statement_digest": digest.lower(),
            "limit": limit, "demand_ref": (_nonempty(item, "demand_ref")
                                            if "demand_ref" in item else identity)}


def _safe_candidate(value: Any, label: str) -> dict[str, object]:
    """Never trust an external status bit, even from a caller-supplied fixture."""
    if not isinstance(value, dict):
        raise ValueError(f"{label} returned non-object")
    if value.get("candidate_only") is not True or value.get("establishes_proof") is not False:
        raise ValueError(f"{label} returned non-candidate or proof-promoting evidence")
    return {"authority_kind": str(value.get("authority_kind", "unknown")),
            "evidence_digest": _fingerprint(value),
            "provider_evidence_digest": _nonempty(value, "evidence_digest"),
            "candidate_only": True, "establishes_proof": False,
            "summary": value.get("summary")}


def join_one(obligation: Mapping[str, object],
             route: Callable[[Mapping[str, object]], dict]) -> dict:
    row = normalize(obligation)
    scope = {"query": row["query"], "external_obligation_ref": row["obligation_ref"],
             "demand_ref": row["demand_ref"], "statement_digest": row["statement_digest"],
             "target_prover": row["target_prover"]}
    routed = route({"action": "proof_route_for_obligation", **scope,
                    "limit": row["limit"]})
    route_candidate = _safe_candidate(routed, "proof_route_for_obligation")
    binding = routed.get("route_binding")
    if (not isinstance(binding, dict)
            or any(binding.get(key) != value for key, value in scope.items())
            or binding.get("requested_limit") != row["limit"]):
        raise ValueError("route binding does not match the requested scope")
    for key in ("route_id", "external_route_id", "absence_status",
                "debt_kind", "recommended_backend"):
        _nonempty(binding, key)
    if type(binding.get("generation_permitted")) is not bool:
        raise ValueError("missing route disposition")
    discovery = _safe_candidate(routed.get("discovery"), "route discovery")
    matches = routed.get("candidate_matches")
    count = routed.get("candidate_match_count")
    truncated = routed.get("candidate_matches_truncated")
    if (not isinstance(matches, list) or type(count) is not int or count < 0
            or len(matches) != min(count, row["limit"])
            or type(truncated) is not bool or truncated != (count > row["limit"])):
        raise ValueError("inconsistent bounded route match projection")
    return {
        "schema": "itir.formal.gap-join.v1",
        "obligation_ref": row["obligation_ref"],
        "demand_ref": row["demand_ref"],
        "statement_digest": row["statement_digest"],
        "target_prover": row["target_prover"],
        "query_digest": _fingerprint(row["query"]),
        "discovery": discovery,
        "route": {**route_candidate, "binding": binding,
                  "candidate_matches": matches, "candidate_match_count": count,
                  "candidate_matches_truncated": truncated},
        "shared_route_discovery": True,
        "candidate_only": True,
        "establishes_proof": False,
        "discharges_obligation": False,
    }


def run(inputs: list[Mapping[str, object]],
        route: Callable[[Mapping[str, object]], dict]) -> list[dict]:
    if len(inputs) > MAX_INPUT:
        raise ValueError("Input exceeds bounded batch")
    # Check all identities before touching the provider's existing route store.
    normalized = [normalize(item) for item in inputs]
    references = {item["obligation_ref"] for item in normalized}
    if len(references) != len(normalized):
        raise ValueError("Duplicate obligation_ref")
    return [join_one(item, route) for item in
            sorted(normalized, key=lambda item: item["obligation_ref"])]


def _route_tool():
    from itir_mcp.formal_tools import get_formal_tools
    return next(invoke for spec, invoke in get_formal_tools()
                if spec.name == "itir.formal.route")

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.input.resolve() == args.output.resolve():
        parser.error("input and output must differ")
    inputs = []
    for line, value in enumerate(args.input.read_text(encoding="utf-8").splitlines(), 1):
        if not value.strip():
            continue
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON at line {line}") from exc
        if not isinstance(parsed, dict):
            raise ValueError(f"Expected JSON object at line {line}")
        inputs.append(parsed)
    result = run(inputs, _route_tool())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("".join(json.dumps(item, sort_keys=True) + "\n"
                                   for item in result), encoding="utf-8")
    print(json.dumps({"schema": "itir.formal.gap-join.v1",
                      "obligations": len(result), "proved": 0,
                      "candidate_only": True, "output": str(args.output)},
                     sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
