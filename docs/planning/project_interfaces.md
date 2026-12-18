# ITIR Project Interface Index

This index tracks the intended intersections, interaction models, and exchange
channels for each core project directory in this workspace.

## Orchestrator Contract
- `docs/planning/itir_orchestrator.md` (ITIR-suite control-plane role)
- ITIR object model ownership: `SensibLaw/docs/itir_model.md`
- Refactor execution control plane:
  `docs/planning/refactor-master-coordination.md`

## Component Interface Specs
- `SensibLaw/docs/interfaces.md`
- `SL-reasoner/docs/interfaces.md`
- `tircorder-JOBBIE/docs/interfaces.md`
- `StatiBaker/docs/interfaces.md`
- `WhisperX-WebUI/docs/interfaces.md`
- `reverse-engineered-chatgpt/docs/interfaces.md`
- `chat-export-structurer/docs/interfaces.md`
- `notebooklm-py/docs/interfaces.md`
- `Chatistics/docs/interfaces.md`
- `pyThunderbird/docs/interfaces.md`
- `SimulStreaming/docs/interfaces.md`
- `whisper_streaming/docs/interfaces.md`
- `itir-ribbon/docs/interfaces.md`
- `fuzzymodo/docs/interfaces.md`
- `casey-git-clone/docs/interfaces.md`
- `itir-mcp/docs/interfaces.md`

## Suite-Level Intent
- Every component defines explicit ingress/egress channels.
- Cross-component handoffs should map directly to declared channels.
- Implementation work should follow these contracts before adding new behavior.
- "State" is authority-scoped rather than global: semantic/epistemic world state,
  temporal observer state, possibility/workspace state and projection state
  remain distinct.
- Cross-suite values should preserve source-addressable identity so projections
  can navigate back to exact revision/anchor and transformation/review receipts.
- New domains add typed refinements/adapters over the shared provenance fabric;
  they do not create parallel canonical evidence universes.

## Current federated-world ownership

```text
SensibLaw / SLR
  semantic construction, review/admission, legal consumer projection

WorldMonitor / formal world surfaces
  world observations, source health, gaps/baselines and epistemic coordinates

StatiBaker
  temporal observer compilation, continuity, receipts and deterministic replay

casey-git-clone
  live candidate/workspace/collapse/build authority

dashi_agda / dashi_lean4
  formal/reference contracts and executable bounded checking/proof workers
  (dashi_lean4 is the consolidation direction)

itir-ribbon / Streamline
  projection-only timeline/ribbon/Sankey surfaces
```

See:
- `docs/planning/federated_typed_world_projection_contract_20260920.md`
- `docs/planning/federated_world_materialisation_boundary_20260915.md`

## Focused Intersection Artifacts
- `docs/planning/federated_typed_world_projection_contract_20260920.md`:
  current cross-suite world/state/projection ownership, source-addressable
  semantic-node doctrine, typed refinements and SLR Sprint-3 consequence.
- `docs/planning/sl_tircorder_ribbon_sb_intersection_20260208.md`:
  four-way contract map for `SensibLaw`, `tircorder-JOBBIE`, `itir-ribbon`,
  and `StatiBaker`.
- `docs/planning/fuzzymodo_statiBaker_interface_20260309.md`:
  minimal observer-only contract for `fuzzymodo` selector decisions entering
  `StatiBaker` as append-only events or reference-heavy overlays.
- `docs/planning/casey_fuzzymodo_interface_contract_20260319.md`:
  minimal read-only contract for exporting Casey candidate/workspace/build
  state into fuzzymodo as advisory reasoning input.
- `docs/planning/casey_git_clone_statiBaker_interface_20260309.md`:
  minimal observer-only contract for `casey-git-clone` workspace/collapse/build
  receipts entering `StatiBaker` as append-only events or reference-heavy
  overlays.
- `docs/planning/casey_statiBaker_receipt_schema_20260319.md`:
  exact Casey workspace/operation/build receipt semantics for the
  `casey_workspace_v1` observer seam.
- `docs/planning/jmd_itir_intended_surface_20260319.md`:
  awareness-only note for a future JMD/ERDFA shard-graph surface that could
  later map into Casey runtime state, fuzzymodo ranking, and StatiBaker
  receipts, without changing current Casey/fuzzymodo/SB contracts.
- `docs/planning/jmd_sl_corpus_bridge_contract_20260319.md`:
  read-safe boundary for exposing JMD canonical objects to SL corpus
  organisation and for returning advisory anchors, overlays, and optimisation
  hints without transferring canonical object authority out of JMD.
- `docs/planning/textgraphs_sl_bridge_contract_20260324.md`:
  bridge/interface doctrine for how `TextGraphs`-style derived observations may
  inform `SensibLaw` below promotion, how SL canonical vs spaCy lanes differ,
  and why downstream systems like `Zelph` must consume promoted state rather
  than raw graph observables.
- `SensibLaw/docs/planning/mary_parity_acceptance_workbench_20260315.md`:
  Mary-parity persisted fact-review contract and the current operator/workbench
  pressure surface, including `wave1_legal`, source-centric reopen posture, and
  the read-only `itir-svelte` fact-review consumer route.
- `SensibLaw/docs/wiki_revision_pack_runner_contract_v0_2.md`:
  bounded history-aware Wikipedia revision monitor contract, including
  candidate-pair scoring, section-delta targeting, and observer-only
  cross-project handoff posture.
- `SensibLaw/docs/wiki_revision_pack_runner_contract_v0_3.md`:
  contested-region graph extension over the revision monitor, including
  graph artifacts/read models and the dedicated `itir-svelte` graph page.
- `docs/planning/itir_idempotency_dedupe_cooperation_20260208.md`:
  shared-vs-siloed idempotency/dedupe model, authority-crossing handshake,
  and schema-freeze decision queue (`Q1`-`Q11`).
- `docs/planning/reducer_ownership_contract_20260208.md`:
  reducer ownership/reuse contract for SL, TiRCorder, and SB
  (shared runtime + SL semantic governance).
- `docs/planning/itir_consumption_matrix_20260208.md`:
  canonical producer/consumer matrix with authority-write null-path
  clarifications for SL/TiRCorder/SB/Ribbon.
- `docs/planning/receipts_pack_automation_contract_20260208.md`:
  target receipts-pack automation contract (seed traversal, reproducibility,
  verify bundle, expansion invariant constraints).
- `docs/planning/concept_ruleatom_expansion_contradiction_contract_20260208.md`:
  semantic-vs-logic atom boundary contract + expansion cost model +
  contradiction-finder output rules.
- `docs/planning/tirc_sl_context_envelope_promotion_receipts_contract_20260208.md`:
  TiRCorder->SL reducer integration contract + context-envelope grounding +
  authority-crossing promotion receipt requirements.
- `docs/planning/three_locks_narrative_sovereignty_contract_20260208.md`:
  public-artifact lock enforcement contract (thesis/receipt/action + anti-gaming
  quality gates).
- `docs/planning/assumption_stress_test_20260208.md`:
  cross-cutting assumption stress register with failure modes and gate controls
  for axis policy, SB fold neutrality, receipts-to-claim causality, plural-law
  preservation, and performance/sovereignty constraints.
- `docs/planning/ui_surface_registry_20260208.md`:
  suite UI entrypoint registry (URLs/paths, launch commands, ownership, and
  authority class boundaries).
- `docs/planning/ui_integration_strategy_20260208.md`:
  phased integration policy for multi-renderer coexistence, link-hub rollout,
  and optional Svelte-hosted federation.
- `docs/planning/ui_surface_manifest.json`:
  machine-readable registry backing a future launcher/portal and automated
  interface checks.
- `docs/planning/itir_mcp_dioxus_contract_20260326.md`:
  suite-level MCP adapter contract, first tool namespace, and Dioxus
  backend/native integration posture.
- `docs/planning/itir_windows_compliance_mcp_contract_20260407.md`:
  planned Windows evidence/evaluate/plan/apply MCP lane for deterministic
  endpoint compliance checks, receipts, and guarded remediation posture.
- `docs/planning/itir_linux_compliance_mcp_contract_20260407.md`:
  planned Linux evidence/evaluate/plan/apply MCP lane for deterministic
  host compliance checks, receipts, and guarded remediation posture across
  files, services, kernel, and runtime state.
- `docs/planning/canonical_text_span_evidence_contract_20260407.md`:
  canonical document-evidence substrate for compliance, standards, legal, and
  audit lanes; retrieval helpers must resolve back to exact canonical
  revision/span refs before stronger evaluation or receipt claims.
- `docs/planning/cursor_claude_extension_supply_chain_contract_20261101.md`:
  source-anchored Cursor/Claude extension marketplace supply-chain incident
  formalisation; distinguishes package provenance, exposure, execution,
  persistence, authenticated access and independently verified recovery;
  companion fixture and non-promotion regression checks.
- `docs/planning/itir_public_repo_security_discovery_contract_20260407.md`:
  planned lower-trust public repo/security-surface discovery lane for
  candidate risk findings, follow obligations, and internal exposure checks
  without public-source promotion to action authority.
- WorldMonitor native MCP seam:
  `../worldmonitor/api/mcp.ts` is the correct plugin/integration boundary for
  external ITIR tool consumption. `WorldMonitor` now consumes ITIR comparison
  and coherence semantics via MCP adapter wrappers and posts bounded envelopes
  back to its local read model.
  ITIR logic should cross there via MCP/API, not by copying suite semantics into
  WorldMonitor internals.
