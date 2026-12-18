# Deterministic formal gap join (no AO orchestrator)

A batch invocation of the **existing** `itir.formal.route` function, retaining
its own discovery observation. It neither creates a new semantic engine nor
invokes any LLM or orchestration services.

## Why it exists

The Agda preflight service already knows source declarations, related symbols,
proof-owner discovery, requirements and dependency closures. The ITIR formal
MCP already supplies bounded, candidate-only inspect and obligation-routing
receipts. Rather than duplicating any of that, `scripts/formal_gap_join.py`
takes explicit *formal obligations* and uses one existing route call per
obligation. Discovery is performed by the route owner itself. An external
orchestrator may invoke the script, but the script never dispatches an agent.

The separate `formalverification/lean2agda` translator is a **candidate
transport implementation**, not the gap-finding service. Its issue #61 is
outreach, not completion of library translation. The user's existing
`chboishabba/agda2lean` repository already implements the reverse direction
with independent Lean validation. Both remain outside the scope of this script.

## Invocation

```sh
export PYTHONPATH=itir-mcp/src
export DASHI_AGDA_ROOT=/path/to/dashi_agda
export DASHI_AGDA_INDEX=/path/to/dashi_agda/.dashi/repository.sqlite3

python scripts/formal_gap_join.py \
  --input /tmp/formal_obligations.jsonl \
  --output /tmp/formal_gap_candidates.jsonl
```

One input row per independent formal demand:

```json
{"obligation_ref":"example:hecke:1","target_prover":"lean","query":"Hecke prime-power recurrence","statement_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}
```

The caller **must** provide the real statement SHA-256 digest instead of the
example's placeholder. Output is sorted by `obligation_ref` and always
`candidate_only=true`, `establishes_proof=false`,
`discharges_obligation=false`. The original `statement_digest` is forwarded
unaltered to `proof_route_for_obligation`; no guessed equivalence is promoted.

**Source prerequisites:** The caller is responsible for running
`dashi-repo index` and ensuring the inventory is fresh; the script uses the
existing `DashiAgdaMcpTools` provider and its configured database. The
`itir_mcp.formal_tools` default database path may be historical: set
`DASHI_AGDA_INDEX` explicitly to the canonical index.

Run offline unit tests:

```sh
python -m unittest discover -s tests -p 'test_formal_gap_join.py' -v
```

## Precise boundary

- This is **Agda owner/gap discovery for either Agda or Lean target obligations**.
  It does not elaborate all 21,481 external Lean repositories.
- An external Lean declaration must first be inspected in its pinned Lean
  environment and attached as source evidence; source metadata or
  names alone cannot pay the target obligation.
- A later source-aware, kernel-checked Lean-to-Lean proof is checked by Lean.
  A subsequent Lean-to-Agda transport may use lean2agda, where translation
  is supported and independent Agda acceptance is obtained.
- ITIR's existing `itir.formal.certify` is a separate trusted-referee
  boundary: candidate evidence cannot invoke it to declare a proof.
- The emitted JSONL is an **ephemeral interoperability receipt**, not a new
  canonical database. Persistence, if required, belongs to the existing
  formally governed authority.
- Unpublished DASHI proof material is not submitted to upstream repositories.
  No third-party issue, PR, comment or upload is performed.

## Remaining acceptance cut

1. Verify the default `itir.formal.*` provider works against the current
   `dashi-repo` canonical index and is not reading stale metadata.
2. Execute the tests and a real two-obligation batch on the pinned
   `dashi_agda` checkout, retaining exact candidate/absence receipts.
3. Supply Lean-source declaration metadata for selected cross-corpus donors
   and make its *elaborated* type available to the source-aware matcher.
4. Connect an actual kernel-accepted Lean proof-reuse result, retaining
   assumptions, axiom closure and source revision.
5. Require separately accepted Agda translation/interpretation before
   declaring a Lean donor's theorem available as an Agda theorem.

Do not introduce a new AO fleet, orchestration state, PNF authority, source
parser, theorem fingerprint system, or proof transport here.

## Translator round-trip interoperability (2026-11-09)

The **authoritative** translator-specific phase/deliverable/exact-lemma
ledger is [agda2lean/docs/BIDIRECTIONAL_ROUNDTRIP_MAX_CUT.md](https://github.com/chboishabba/agda2lean/blob/main/docs/BIDIRECTIONAL_ROUNDTRIP_MAX_CUT.md).
Existing `itir.formal.inspect`, `itir.formal.route`, and this
`scripts/formal_gap_join.py` remain read-only, candidate-only source
discovery. Neither the AO fleet nor LLM orchestration is part of this
mathematical script.

Bidirectional benchmark roles are explicitly separate:

1. `dashi_lean4`/Lean: primary ingestion and kernel checking for external
   Lean theorem donors.
2. `agda2lean`: Agda → Lean typed-IR and strict capability/translation;
   plus the new round-trip source/audit runner and feature taxonomy.
3. `formalverification/lean2agda`: independent Lean → Agda candidate
   translator, inspected but not modified.
4. `dashi_agda`: Agda source-owning theorem proof and cross-language
   representation/correspondence obligations.
5. `ITIR-suite`: a small external-automation-optional gap query,
   **not** the runtime or theorem proof authority.

The audited corpora have 19 agda2lean feature fixtures, zero source-promoted
correspondences, and 12 lean2agda hand-translation corpus entries. A
conservative reviewed feature crosswalk creates 42 candidate pairs;
zero become formal equivalences by lookup. Generic inverse-law theorems
have been written on Agda and Lean sides, but neither a real selected
translation cycle nor the two required independent kernel receipts has
yet been executed and paid by this effort.

No unpublished DASHI source is supplied to upstream maintainers.


## 15 December 2026 — single-observation gap join

Existing owners, not a new proof engine: DASHI [ProofRouter](https://github.com/chboishabba/dashi_agda/blob/9f1bbba7f0c11f1bff65991bdb8cb3855984398b/tools/agda_preflight/agda_preflight/proof_router.py) and [ExternalProofRouter](https://github.com/chboishabba/dashi_agda/blob/9f1bbba7f0c11f1bff65991bdb8cb3855984398b/tools/agda_preflight/agda_preflight/external_proof_bridge.py), JMD's original producer programme, [SLR #79](https://github.com/chboishabba/slr/pull/79) authenticated re-entry, and [SLR #83](https://github.com/chboishabba/slr/pull/83) recurrent execution. See [existing DA51–SLR contract](da51_slr_formal_evidence_artifact_contract_v1_20261017.md). This glue repair is an ITIR extension, not authorship of SOLFUNMEME or its original objective.

The old batch performed an independent inspect and then routing, even though routing internally ran discovery again. The route facade ignored the caller's limit, and the alphabetically condensed display summary was insufficient as a stable join surface. The repaired [facade](../../itir-mcp/src/itir_mcp/formal_tools.py) forwards the bound, requires an exact candidate-only response for the requested demand/obligation/statement/query/target, and projects explicit route keys and bounded candidate matches from that same observation. The [batch](../../scripts/formal_gap_join.py) validates all input identities before route calls, preserves the original provider digests and emits one route-derived discovery projection per obligation. The previous display summary remains available; it is not a full machine-readable proof object. Match projection truncation is separate from search completeness. Logical route IDs are routing coordinates, not immutable historical observations; do not infer an immutable referee binding from them.

```plantuml
@startuml
actor Consumer
participant "ITIR gap join" as Glue
participant "Existing DASHI proof router" as Router
participant "Existing preflight index" as Index
participant "Independent checker / SLR" as Check
Consumer -> Glue : demand, statement, target, limit
Glue -> Router : one route request
Router -> Index : discover within bound
Index --> Router : candidate observations
Router --> Glue : route and same discovery
Glue --> Consumer : exact join keys, bounded matches, residual
note over Glue, Check
A candidate route cannot discharge a theorem.
Independent certification and current-scope re-entry remain separate.
end note
@enduml
```

ZKP scope: O = existing producers and SLR referee; R = exact scoped routing and bounded discovery; C = existing ITIR glue and DASHI route owner; S = current requested coordinates and route observation; L = candidate-only projection, no authority promotion; P = existing reuse review or remaining acquisition route; G = independent checker/current-scope authority; F = provider freshness, actual donor transport and native runtime acceptance. Preconditions: valid batch and exact provider contract; postconditions: no duplicated inspect call, retained route and discovery coordinates, no proof payment.

Acceptance: [facade tests](../../itir-mcp/tests/test_formal_tools.py) and [batch tests](../../tests/test_formal_gap_join.py) cover bound forwarding, exact scope, foreign/missing observations, invalid batches before provider calls, candidate-only authority and deterministic output. On n valid obligations the batch dispatches n route calls, with zero independent inspect calls, instead of n inspect plus n route calls. This is a call-count result, not a measured native latency or a claim of complete discovery. Existing live provider/SLR kernel/database and GWB two-consumer acceptance remain open. No new production Python semantics, index, checker, or autonomous agent. Standards guidance is applied as traceable scope, least privilege, validation and explicit user-facing residuals; no certification or formal standards conformance claimed.
