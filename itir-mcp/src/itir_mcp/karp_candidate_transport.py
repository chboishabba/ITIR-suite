"""Thin transport to the native SLR Karp candidate kernel.

No Python graph scoring, optimisation, source authority or worker admission.
The configured local binary must be built from the reviewed SLR revision.
Input is an explicit candidate graph, not a trusted production PNF receipt.
"""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
from typing import Any, Mapping

from .contracts import ToolInputError

MAX_VERTICES = 64
MAX_EDGES = 4096
MAX_NODES = 65536
MAX_REQUEST_BYTES = 1048576


def _token(value: Any) -> str:
    if (
        not isinstance(value, str)
        or not 1 <= len(value) <= 256
        or not all(33 <= ord(c) <= 126 for c in value)
    ):
        raise ToolInputError("Karp wire references must be nonempty ASCII graphic tokens")
    return value


def _integer(value: Any, low: int, high: int) -> int:
    if type(value) is not int or not low <= value <= high:
        raise ToolInputError("Karp wire integer out of range")
    return value


def karp_candidate(payload: Mapping[str, Any]) -> dict[str, Any]:
    revision = _token(payload.get("revision"))
    vertices = payload.get("vertices")
    edges = payload.get("edges")
    budget = _integer(payload.get("node_budget", 4096), 1, MAX_NODES)
    if not isinstance(vertices, list) or len(vertices) > MAX_VERTICES:
        raise ToolInputError("invalid Karp vertex array")
    if not isinstance(edges, list) or len(edges) > MAX_EDGES:
        raise ToolInputError("invalid Karp edge array")
    rows = [f"KARP1\t{revision}\t{budget}"]
    rows.extend(f"V\t{_token(v)}" for v in vertices)
    for edge in edges:
        if not isinstance(edge, Mapping) or set(edge) != {"source_ref", "from", "to", "weight"}:
            raise ToolInputError("invalid Karp edge wire row")
        ref = _token(edge["source_ref"])
        u = _integer(edge["from"], 0, MAX_VERTICES - 1)
        v = _integer(edge["to"], 0, MAX_VERTICES - 1)
        w = _integer(edge["weight"], -(2**63), 2**63 - 1)
        rows.append(f"E\t{ref}\t{u}\t{v}\t{w}")
    rows.append("END")
    wire = "\n".join(rows) + "\n"
    if len(wire) > MAX_REQUEST_BYTES:
        raise ToolInputError("Karp wire request exceeds native byte bound")
    configured = os.environ.get("ITIR_SLR_KARP_CUT_BIN")
    if not configured:
        raise ToolInputError("native SLR Karp binary not configured")
    binary = Path(configured).expanduser()
    if not binary.is_absolute() or not binary.is_file():
        raise ToolInputError("native SLR Karp binary must be an explicit absolute file path")
    try:
        completed = subprocess.run(
            [str(binary)], input=wire, text=True, capture_output=True,
            timeout=90, check=False, encoding="ascii",
        )
    except (OSError, subprocess.TimeoutExpired, UnicodeError) as exc:
        raise ToolInputError("native SLR Karp execution held") from exc
    if completed.returncode != 0:
        raise ToolInputError("native SLR Karp rejected the candidate or failed")
    output = completed.stdout
    if len(output) > 1024 or not output.endswith("\n") or output.count("\n") != 1:
        raise ToolInputError("invalid native Karp receipt envelope")
    fields = output[:-1].split("\t")
    if len(fields) != 7 or fields[0] != "KARP1" or fields[1] != revision:
        raise ToolInputError("native Karp receipt revision/schema mismatch")
    labels = fields[2]
    if len(labels) != len(vertices) or any(c not in "01" for c in labels):
        raise ToolInputError("invalid native Karp receipt label shape")
    try:
        score, upper, visited = map(int, fields[3:6])
    except ValueError as exc:
        raise ToolInputError("invalid native Karp receipt coordinates") from exc
    if fields[6] not in ("0", "1") or not 0 <= visited <= budget or upper < score:
        raise ToolInputError("invalid native Karp receipt bounds")
    if (fields[6] == "1") != (score == upper):
        raise ToolInputError("inconsistent native Karp receipt status")
    return {
        "schema": "itir.ao.karp_candidate.v1",
        "revision": revision,
        "candidate_only": True,
        "source_receipt_verified": False,
        "dispatch_authorized": False,
        "proof_authority": False,
        "native_result": {
            "labels": dict(zip(vertices, (int(c) for c in labels))),
            "score": str(score),
            "upper_bound": str(upper),
            "visited_nodes": visited,
            "optimal_reported_by_native": fields[6] == "1",
        },
        "graph": {"vertices": vertices, "edges": edges},
        "remaining_gate": "trusted_source_incidence_and_independent_native_receipt_and_ao_admission",
    }
