# T3 Code + ITIR AO lights-out research/software factory — phased delivery roadmap

Date: 2026-12-02. Status: proposed architecture / roadmap only; all new runtime gates remain open until locally executed. Owner: ITIR-suite integration; not a new competing agent harness, corpus or semantic engine.

## Objective and P0

Deliver an operator-controlled, unattended objective-to-PR loop on the local workstation, with T3 Code as the desktop/mobile agent control surface and ITIR Autonomous Orchestrator (AO) as the authoritative research work graph and admission/coordination owner. Expose the existing governed ChatGPT MCP worker **as an additional selectable T3 agent**, alongside Codex, Claude Code and OpenCode, not merely as a tool called from those agents. Preserve remote ChatGPT conversation lineage and async operation receipts. Local agents are cooperative discriminators/referees; remote ChatGPT actors may implement via GitHub within the explicitly authorized repo/branch scope. No automatic merge in P0.

Prior roadmap correction: do not introduce Gas City/Beads/Symphony as a second authoritative scheduler or task store. Evaluate them only as donors for missing execution primitives, after auditing AO. Do not duplicate the existing re-gpt runtime, T3 event store, SLR parser, DASHI formal owners, or PG corpus.

## Existing owners (main source inspected 2026-12-02)

- [AGENTS.md](../../AGENTS.md) and [OPENCODE-ROLE.md](../../OPENCODE-ROLE.md): actor/discriminator, context commons, exact feedback, no unverified merge. Older SQLite references are superseded by [sole canonical PG roadmap](../architecture/SINGLE_CANONICAL_STORE_AND_PG_SPINE_ROADMAP.md).
- [Registry](../../itir-mcp/src/itir_mcp/registry.py), [MCP README](../../itir-mcp/README.md).
- [ChatGPT worker tools](../../itir-mcp/src/itir_mcp/chatgpt_worker_tools.py): dispatch_worker (existing conversation ID, prompt/preset, optional follow/model/effort), operation_status, reconcile, operation_receipts, revive/revive_multi, fleet_status, fleet_opportunities, view_messages. [Creation](../../itir-mcp/src/itir_mcp/chatgpt_creation_tools.py): create_conversation; not interchangeable with existing-thread dispatch. Unknown dispatch/creation is hold/reconcile/no-resend.
- [PG conversation tools](../../itir-mcp/src/itir_mcp/pg_conversation_tools.py): pg_roster_list, pg_search, pg_read, explicit sync/hydrate operations. Canonical corpus/identity is PG; do not silently substitute legacy SQLite.
- [AO tools](../../itir-mcp/src/itir_mcp/autonomous_orchestrator_tools.py): status, claim_lane, heartbeat, report_result, gap_check, spawn_parallel_lanes, pareto_conductor. Existing claims/status use .autonomous-orchestrator; claims alone do not establish atomic leases or durable exclusion. Current parallel spawn accepts explicit ChatGPT conversations and typed independent supports; generalizing to T3 workers is a remaining weld. Conductor defaults to non-dispatch and capacity 1–20; admission requires evidence, not model similarity.
- [AO operator workflow](ao_operator_workflow_v1.md): read-only candidate handoff, typed evidence and explicit holds; not promotion/dispatch authority.
- [Canonical candidate ledger](canonical_candidate_ledger_v1.md): stable canonical coordinates and evidence; never use title carousel as identity.
- Open PR [#64](https://github.com/chboishabba/ITIR-suite/pull/64): TUI-independent PG operation_events/job_status/queue_turn/cancel_queued; prerequisite for preferred event/queue seam, not assumed merged or deployed. Pair with exact matching re-gpt revision and schema acceptance. [#63](https://github.com/chboishabba/ITIR-suite/pull/63): existing multi-chat runtime/Herdr/dex roadmap; align projections rather than replace.
- Open AO stack [#47](https://github.com/chboishabba/ITIR-suite/pull/47), [#48](https://github.com/chboishabba/ITIR-suite/pull/48), [#49](https://github.com/chboishabba/ITIR-suite/pull/49), [#50](https://github.com/chboishabba/ITIR-suite/pull/50), [#51](https://github.com/chboishabba/ITIR-suite/pull/51): typed noTypedMeet, real revision-bound PNF graph, hyperfabric fibres, multiscale topic discovery, Pareto allocation. Re-audit exact heads before relying on them; source-written does not imply integrated/executed.
- T3 upstream [ACP provider configuration](https://github.com/pingdotgg/t3code/blob/main/docs/user/providers-acp.md), [adding a provider](https://github.com/pingdotgg/t3code/blob/main/docs/internals/adding-a-provider.md), [orchestrator MCP](https://github.com/pingdotgg/t3code/blob/main/docs/orchestration-v2/orchestrator-mcp-server.md), [outside agents](https://github.com/pingdotgg/t3code/blob/main/docs/user/outside-agents.md). Generic local ACP command support is the preferred first-class agent seam; pin actual upstream release/SHA and test capability negotiation. Native ProviderAdapterV2 only if ACP cannot faithfully represent required semantics. External T3 MCP is the reverse control direction, not itself a ChatGPT provider.

## Architecture and authority

Operator -> T3 UI / authenticated external MCP -> AO admission and coordinator -> provider-neutral lane dispatch -> {ITIR ChatGPT ACP bridge, T3 native local providers} -> independent local referee -> AO receipt/gap update -> next eligible lane / PR.

T3 owns its thread/worktree UI and provider-native execution events. AO owns research objective/lane identity, support and admission, scheduling authority and residual disposition. re-gpt owns transport outcomes; canonical PG owns corpus/event persistence according to existing storage roadmap. SLR owns source/parser/semantic evidence; golden Agda/Lean owns formal meaning; ITIR consumes typed receipts and native interfaces. GitHub owns PR/commit identities. Never infer canonical equality from display names, thread titles or matching text. T3 native event cache is a presentation/runtime store, not a second AO or corpus authority. Existing project renderer can remain; no migration forced.

## P0 — usable T3 + ChatGPT + AO vertical slice

- [ ] P0.1 Pin T3 version, ITIR/re-gpt heads, local ACP protocol version and existing MCP schemas. Verify local Linux install, provider profiles, authenticated remote supervision, actual default branches (main/master), repo/PR permissions and resource budgets. No unsupported claims about provider modes.
- [ ] P0.2 Implement thin local ACP server command (proposed `itir-chatgpt-acp`) over allowlisted ITIR MCP calls, installable/configurable without a T3 fork. Register as named ITIR ChatGPT provider in T3. Start with deterministic mock MCP. Implement negotiated initialize, session/new, session/prompt, session/update and cancellation semantics; optional load/list only if exact remote identity/event replay exists. Use standard ACP messages and capability negotiation, not invented protocol methods. A session/new may allocate a local binding before first prompt; create remote conversation exactly once on first prompt where approved, or bind an explicitly selected existing conversation. Never both create and dispatch the same first prompt.
- [ ] P0.3 Define stable binding: AO objective/lane/attempt + generation/fence, T3 thread/session, canonical conversation/source IDs, re-gpt operation/job ID, prompt digest, event cursor, repo/ref/base SHA, scope. Durable mapping in existing PG-owned runtime (review actual owner/schema); no new SQLite or ad hoc task DB. A creation or dispatch with uncertain commitment is a hold, not retry. Creation idempotency, crash-window and receipt recovery tested before real unattended use. Existing dispatch tool has no caller-supplied request_id in inspected schema: do not pretend it is idempotent; reconcile exact durable operation or hold for operator.
- [ ] P0.4 Implement provider event translation: queued/submitted/working/unknown/reconciled/terminal -> truthful ACP/T3 updates; use PG queue/event replay from #64 when integrated, otherwise bounded status/reconcile and explicit limited capability. Event cursor monotonic, deduplicate by identity, preserve provenance, terminal only on source evidence. No raw reasoning trace assumption; only available user-visible text/artifacts and safe progress events. Distinguish cancellation before dispatch from requested/unsupported remote interruption. No simulated cancellation or fabricated token usage.
- [ ] P0.5 Enable ChatGPT as a selectable and delegatable provider in T3; test direct thread, native provider -> ChatGPT delegation, ChatGPT -> AO/T3 reverse direction only via separately authorized scoped MCP connection if available. Do not assume ACP automatically injects arbitrary MCP into remote ChatGPT. Provide read-only AO status and explicitly authorized operator actions via T3 or local controller. Do not expose session/token/CDP capture tools through bridge; no auth data, browser/session scraping or bypass of provider access controls; use authorized supported access and stop if unavailable.
- [ ] P0.6 AO-first dispatch: map a real eligible lane to a provider-neutral worker handle, preserving existing ChatGPT dispatch compatibility. Claim, heartbeat, report, exact branch/worktree, typed support, budget and independent verification. T3 scheduler may wake AO, never independently launch the same admitted lane. For P0 serialize dispatch through one coordinator if atomic lease not yet paid. Interactive T3 tasks outside AO cannot silently claim factory authority.
- [ ] P0.7 Commit objective/roadmap, exact task/receipt references, one independent test command and local verification result; native worker verifies GitHub PR against intended commit. Gate acceptance on exact source and verifier receipt, not ChatGPT final response. No CI dependency. 90s bounded/checkpointed research checks where applicable, configurable per test; longer approved workloads report progress/rate/ETA.
- [ ] P0.8 Unattended five-cycle campaign: one real scoped objective (start small non-destructive ITIR/SLR fixture), multiple iterations including a failure and repair, no repeated continuation prompts. Pause/resume, stop intake, capacity limits, explicit held status, no auto-merge. Report completed vs source-written vs held. First dry-run and mock; then operator-approved real provider smoke using a harmless dedicated conversation and repository branch.
- [ ] P0.9 Install docs, role profiles, sample objective/workflow config, runbook, acceptance receipt and rollback/uninstall; all committed on PR. No live account/session mutation during roadmap authoring.

P0 exit: T3 displays ITIR ChatGPT as its own selectable agent, sends one authorized prompt and reflects genuine completion/unknown states; AO admits and tracks a real lane, another local provider independently checks delivered PR, and five successive eligible cycles progress without manual prompting. Negative cases (duplicate dispatch, stale receipt, unauthorized scope, unknown operation, paused coordinator, branch mismatch) fail closed. Mock acceptance alone is not live acceptance.

## P1 — durable orchestration, concurrency and recovery

- [ ] P1.1 Audit current filesystem claims/heartbeats and PG job lifecycle; derive single durable lease with fencing/expiry and compare-and-swap, not a duplicate ledger; explicit transitions and recovery receipts.
- [ ] P1.2 Provider-neutral worker catalogue, capacity and scope; adapt existing ChatGPT-only worker descriptors; AO remains sole admission authority; T3 delegation constrained to an admitted lane for factory work.
- [ ] P1.3 Typed DAG with exact prerequisites, blocked frontier and ownership; pairwise noTypedMeet plus actual write/dependency collision check, reject missing support. Preserve independent leaf scheduling, real PNF graph/spectral stack and existing Pareto conductor; no synthetic semantic features.
- [ ] P1.4 Restart-safe dispatch outbox, receipt reconciliation, dedup and fencing; bounded retries only for known uncommitted failures, no resend on uncertain mutation. Transport/semantic failures classified separately.
- [ ] P1.5 Exact worktree/ref and integration queue, current-head rebase/review, independent revalidation, checkpoint restoration and minimal context capsules. Separate context handoff from provider session continuation.
- [ ] P1.6 Events, resource budgets, progress/rate/ETA, deadlock/blocked reporting, pause/cancel and graceful recovery. Use event notifications where available; bounded status reads otherwise, no dashboard polling storms.
- [ ] P1.7 Recovery and concurrency campaign: terminate worker/bridge/coordinator at every dispatch boundary, replay events, stale fence, duplicate wake, overlapping worktree; no lost accepted work, double mutation or double integration.

## P2 — independent acceptance

- [ ] P2.1 Versioned objective/acceptance contracts and protected verifier policy/fixtures outside actor write authority. Separate source-written, kernel checked, independently accepted and integrated accepted.
- [ ] P2.2 Local Agda/Lean checks (safe/axiom audit), Rust tests/properties, SymPy exact referees, native GPU CPU/reference parity, relevant local Python tests only for existing glue. No new Python semantic ownership; no GitHub Actions acceptance.
- [ ] P2.3 Authenticated receipts bound to source commit, test/fixture digest, toolchain/environment, command, outcome and verifier identity. Independently check final integrated commit, not just producer head.
- [ ] P2.4 Negative controls for altered assertions, stale or forged receipt, missing proof, unauthorized files, drift, failure to execute. Distinguish promotion/merge authority from candidate evidence.
- [ ] P2.5 Fail-closed review/merge policy; no autonomous merge until separately authorized. Acceptance: every injected bad case rejected and positive fixture accepted with reproducible evidence.

## P3 — autonomous research

- [ ] P3.1 Persistent global P0 objective and exact target conditions; audit current main/master and all relevant PR heads before gap claims.
- [ ] P3.2 Use existing gap_check, fleet_opportunities, PNF bounded work packets, formal bridge and evidence selectors; no raw transcript dump, no claim that lexical PNF is verified semantic evidence.
- [ ] P3.3 Coarse whole-system solution, forward and reverse solve, weld existing constructors, geometry-first refinement, steelman/counterexamples, introspective visual analysis where material.
- [ ] P3.4 Golden Agda/Lean source formalisation leads Rust/native implementation; proofs written vs checked remain distinct. SLR owns semantic producers, ITIR thin interface.
- [ ] P3.5 Replan from actual unpaid residuals and acceptance receipts; distinguish theorem impossibility/open research from engineering backlog. Acceptance: objective without ticket decomposition yields grounded donor audit, whole dependency roadmap, implemented reachable welds and explicit unpaid gaps; no circular/conditional completion claims.

## P4 — shared cross-repository intelligence

- [ ] P4.1 Incremental source/revision ingestion through native SLR interfaces, exact provenance and typed dependency fabric; no parallel parser or embeddings as truth.
- [ ] P4.2 Constructor index (Agda/Lean/Rust), cross-language correspondence and structural donor discovery, preserve assumptions and disagreement.
- [ ] P4.3 PG shared parser products, source-local signed residuals, consumer-relative invalidation; reopen only affected fibres and dependencies, no full fibre recomputation by default.
- [ ] P4.4 Proof-gap-directed acquisition using existing PNF/MP diagnostic and typed evidence; retain candidate-only status and source-local uncertainty. Context capsules include exact IDs and bounded receipts.
- [ ] P4.5 Acceptance: relevant donor in another PR/repository discovered and reused; mutate donor and verify only affected cone recomputed, unrelated evidence remains unchanged.

## P5 — federated native execution

- [ ] P5.1 Discover CPU/RAM/GPU/storage/agent capabilities; route by real resource envelope. Start conservatively on i7-7700K/RX580 gfx803, preserve display availability.
- [ ] P5.2 GPU-native ROCm/Vulkan and local proof/test workers, exclusive resource leases where needed; explicit approval for destabilizing GPU repros. Bounded runs, checkpoints and progress/rate/ETA.
- [ ] P5.3 Additional hosts and content-addressed checkpoint/receipt transport; exact environment manifests, authenticated transport and scoped credentials. Federated LILA/DASHI training via existing native owners, not a new training stack.
- [ ] P5.4 Acceptance: simultaneous independent campaigns, resource contention/host failure/restart without lost work, starvation, unsafe GPU load or fake acceptance.

## P6 — independently evaluated self-improvement

- [ ] P6.1 Measure accepted work/time/token/compute, failures, resource use and held residuals; no raw secret logs.
- [ ] P6.2 Empirical provider/workflow selection and versioned prompts, new OSS donor evaluation, repeated-failure diagnosis, controlled experiments.
- [ ] P6.3 Factory improvements as isolated AO lanes; protected independent verification and explicit approval for permission/policy changes; no self-weakened acceptance.
- [ ] P6.4 Acceptance: measured improvement on protected comparable benchmark campaigns with no regression in correctness, recovery or policy compliance.

## Cross-phase master campaigns

Paper 9 exact arithmetic and native GPU; P vs NP exact residuals; YM proof chain; SLR recursive acquisition/incremental source evidence; LILA/DASHI native training and measured gains; GPU reproduction-first RCA; repository migration; factory recovery itself. Each campaign pins source revisions and local acceptance commands. Mathematical open problems are not promised solved by orchestration.

## Implementation placement and immediate work order

Prefer a thin bridge under existing ITIR MCP integration or sibling package after reading local doctrine; no new semantic layer. ACP protocol adapter can be Rust or TypeScript depending existing runtime/pinning and reuse; no language choice mandated yet. T3 config/profile and local runbook remain declarative. Existing PG schema owners approve any new mapping/outbox fields. Do not fork T3 until a reproducible generic ACP limitation is established. Do not touch root ROADMAP.md or unrelated active PRs in this document-only slice.

First implementation lane: pin T3 and test mock ACP provider -> governed MCP contract; second lane: re-audit #64 and exact re-gpt event/queue producer then close event/idempotency weld; third lane: AO provider-neutral dispatch, scoped admission and local referee. Coarse vertical slice first, then deepen all remaining gates. Each lane claims exact support and commits roadmap updates/tests; independent integration verifies against current heads.

O/R/C/S/L/P/G/F: O = ITIR AO ownership; R = T3 presentation/ACP + existing governed ChatGPT and SLR/formal owners; C = provider/session/lane/operation binding; S = exact revision and scope; L = unknown commitment and unpaid evidence preserved; P = independent source-bound verification; G = no duplicate dispatch, no unreviewed authority, no auth exposure; F = all P0–P6 checkboxes open until appropriate receipts.

Validation of this document: repository sources and public T3 provider/orchestrator docs inspected; no ACP bridge, live account call, runtime tests, CI or merge performed. The ITIR MCP live endpoint is not available in this author's tool environment. Verify real deployed schemas, provider terms/access, current PR heads and exact T3 capability support on the operator machine before execution.
