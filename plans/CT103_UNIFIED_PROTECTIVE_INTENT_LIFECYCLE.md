# CT103 Unified protective intent lifecycle

Current constructor ordering is being refined by [CT104](CT104_NATIVE_CONFIG_PREFLIGHT.md).
The lifecycle boundaries remain; the results below retain their original input scope.

## Status, phases and ownership

`accepted / unified-intent-lifecycle-closed`. The owner authorizes this audit,
bounded consolidation, relevant verification, independent dual review, commits,
push and final local/remote equality. The project is not deployed: historical
private code/format compatibility is not a goal. Preserve functionality,
architecture, performance and completeness without redundant implementations.
Principal owns decisions, runtime, fixtures, docs, integration and acceptance.
A separately assigned test writer owns only the named new test; two uninvolved
reviewers inspect the exact candidate. Baseline is locked in visible task context.
Phases: audit/plan; consolidated implementation and genuine positive/capacity;
frozen verification, independent reviews and repository delivery.

## Authority and actual remaining gaps

Sole architecture: accepted veronica-blueprint-kernel-v1-revision-0027, Digest
sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd,
authority veronica-repository-owner, AcceptanceRecord
aa65ed48-1462-4711-990a-7f85ee1ee00a, record Digest
sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895.
Applicable members00/01/02/04/06/07/08/11 and ADR-BP01-004/005/006/007/008/009-R1,
BP03-001/002-R1 and BP04-001/004/005-R1 retain their source ownership, security,
transactional delivery and governed snapshot/reconnect semantics. Root AGENTS,
STATUS, plan index and CT56 govern repository work. Unchanged CT98 and its full
CT97/96/58/06 sources, native CT30 publication and CT07 read machinery are inputs.

CT102 proves minimal observation of a genuinely consumed protective request.
It does not prove old physical execution ownership fenced. CT97 Resource use/
revocation and CT98 protection have no physical effect-attempt/outcome for that
owner; Resource generation is not a BP01 execution-owner generation alias.
The parent has been active, so never-active does not apply. CT06 can verify all
descendants quiescent and atomically checkpoint/confirm-suspend if independently
valid old-owner fencing proof exists, but CT58 has no such source producer.
Checkpoint/resume, complete Lease/effects/Provider source collections, original
CT08/61/90 complete Run observation and global latestness remain unavailable.
Do not manufacture a positive suspension completion from a client cursor/receipt.

A reachable architectural gap is four current CT99-102 wrappers for one intent
lifecycle. Their state/seal/restore/launcher implementations overlap and fixtures
handoff via raw bootstraps that replay upstream owners at each stage. The wrappers
are only consumed by each other; no independent downstream source or public
compatibility obligation was found. Consolidate those stages into one canonical
private owner using the existing native CT30 owner and unchanged CT98 producer.
This is the selected finite slice, rather than another wrapper or invented proof.

## Scope, interfaces and invariants

Current implementation becomes protective_intent_v1. Remove the four replaced
implementation directories and their launchers, fixtures and suites after their
coverage is represented in the new suite. No redirects, compatibility adapters,
parallel legacy implementation or old bootstrap parser remains. Mark the four
predecessor plans as superseded implementations and point readers to this plan.
The existing capability/validation conclusions retain only their previous scope;
new current conclusions rely on this slice's actual combined verification.

Model(source, config, inputs, history=()) receives complete raw CT98 bootstrap,
replays its actual owner once, requires one genuine A/current suspending parent
and exact source Run publication intent, then creates one native CT30 owner with scope/actor/lineage exactly bound to the source.
Retain full raw source, full material/mapping/final, entire mutable native CT30
state, complete derived presentation and own input control. No persisted upstream
owner or selective verified cache substitutes for raw source. Bootstrap returns
source/config/inputs and the native publication journal as the single canonical
lifecycle history. No second wrapper journal/claim/index/counter is maintained.
Restore replays raw source and each native envelope through the same guarded
lifecycle entry; duplicate or damaged history rejects, never repairs.

apply(envelope, fail_at=None) supports only commit/publish/ack/receive/consume.
prepare() gives the exact initial mapping commit; prepare('consume') gives the
fixed expected/value/forward plan. One commit maps the exact source transaction
into a distinct native protocol transaction and atomic owner-state/Outbox.
Publication attempts/receipts keep unknown/failed/conflicting knowledge and forbid
blind resend. First receive requires an actual publication attempt and receipt,
without treating receipt success as its authorization. After first receive the
publication prefix is frozen for the consumer plan; new publish actions stop,
but valid late ack for an existing attempt remains independently appendable before
or after final consumption. Its knowledge can converge or conflict without changing
that prefix, consumer value or final. Count all publish/ack envelopes directly for
the publication budget. Exact historical retries do not change state.
Other native operation-specific writer, authorization/handling/Lease/fence and
protected transport/ack/delivery predicates stay independent and unchanged.

The consumer plan binds complete source material, mapping/Outbox, own inputs,
all thirteen raw components and the entire immutable publication-prefix journal.
It has expected=None and forward=None. Actual consume atomically creates the
native destination state/final receipt/watermark. Historical final queries use a
staged native owner then discard its full query journal/caches; live state and
claims do not grow. Fresh receive attempts after final remain native protocol
knowledge and require their own predicates, never semantic Run updates.

view()/reconnect(envelope) require actual final consumption and derive the same
private minimal progress: exact native Run ref, lineage, suspending/null outcome,
known ownership, whole-row digest/bytes and original transaction. Unknown full
Run fields stay omitted. One versioned sequence1 snapshot/event anchor binds the
consuming cut. Derived presentation is not a member of the original Run/native
consuming transaction or a transmitted PlatformEvent. Every reconnect checks all
11 original CT07 predicates and exact source/current/request/complete-cut binding
before gap or data output. Matching/absent/known-anchor cursors retain the finite
snapshot semantics; unknown/rebound events, another stream and event ranges reject.
Reads/retries are pure, outputs deeply detached, all grants false. Changed native
knowledge, including late ack, invalidates the previous cut's projection/reconciliation proofs.

Nineteen fixed complete state segments: thirteen raw CT98 components; material,
mapping, final, all native mutable state excluding immutable schema mechanics,
presentation, own input control. Aggregate16MiB plus equal typed seals, expanded
nodes100000/depth48/string262144 per component. Bound before copy/JCS; no sharing
discount, truncation, splitting or selective cache. Native CT30 64-history/8MiB,
64KiB envelope/client response and128-record bounds stay unchanged. Lifecycle
fresh mutations are bounded to one commit/eight publication/eight Inbox envelopes;
exact replay and historical-final queries do not create journal entries.

## Alternatives and verification

Reuse admitted stdlib/unittest/JSON Schema/JCS and native CT30/CT07 validators.
A new queue/workflow framework cannot issue missing BP01/BP03/BP04 authorities;
no dependency/service selection is needed. Four compatibility wrappers preserve
duplication and replay handoffs, while a new generic framework widens scope.
One domain owner with the existing native journal removes the repeated mechanism
without redefining transactions or source authority. No package, tool, SDK,
credential, configuration, Blueprint or Application change is authorized here.

First demonstrate genuine CT98 A -> mapping -> publication receipt -> Inbox/final
-> reauthorized minimal client observation and capacity with actual native calls.
Instrument the genuine CT98 reconstruction after raw source preparation: a single
lifecycle construction and all live stages must invoke it exactly once. Compare
source/launcher counts and fixed19 vs prior26 segments. Record elapsed time as an
observation, without an environment-independent wall-time promise. No fake native
positive, validated snapshot shortcut or integrity/predicate elision is allowed.

New 16-method suite must cover the replaced 32-method functional scope with equal
or stronger source/value/transaction/guard, unknown/conflict/retry/late protected ack, fixed consumer
plan, historical query/no-new-claim, fault-window, raw restore/corruption, all
mutable caches/seals/bounds, 11 independent read predicates, cursor/anchor/source
binding, deep alias and cut-refresh assertions. Use one genuine fixture and
trusted internal full clones for per-case isolation. Validate semantic negative
fixture Schema shapes before expensive replay. Full frozen current/no-Git suites
must finish and retain their actual results; fail-fast is not required for
independent cases. If a complete run's only failure is a diagnostic literal in
one test assertion, preserve that failure, correct only the literal, and compare
all runtime/launcher/pins/fixtures, remaining assertions and transitive native/
tool/Blueprint bytes. The fifteen unchanged passing methods may retain their
actual scope. Run the complete affected source/config method on both corrected
frozen current/no-Git trees with actual child/parent/coordinator exits0; this
provides sixteen combined methods, not a fresh final full-suite rerun. Additional
failures or any wider input/behavior change require reassessing the affected
scope before writes or reuse. Original CT30/CT07 smoke must have actual exits0.
Compare
unchanged upstream source/fixture/schema/transitive/tool/Blueprint bytes before
reusing prior evidence only within its old scope. No automatic old full reruns.

Freeze exact candidate; two uninvolved read-only reviewers assess architecture,
authority, security/reliability and replacement coverage. Principal inspects the
combined source, real calls, assertions, actual results, paths/links/AST/JSON,
allowlist, removals/no surviving imports or pins, and Git whitespace. Only nine
closing reports may change after freeze. Commit and push current branch nonforce,
fetch and verify local/remote equality; repository checks do not issue a Contract
or prove Application/Gate/production maturity.

## Whitelist, non-goals, stops, rollback and remaining risks

Writes only STATUS.md, plans/README.md, this plan,
plans/contract_foundation/CT103_REVIEW.md,
plans/contract_foundation/CT56_COMPOSITION_GAPS.md, the four CT99/100/101/102 plans
for implementation-supersession notices, new spec/contract/candidates/protective_intent_v1/,
removal of protective_intent_publication_v1/, protective_intent_delivery_v1/,
protective_intent_consumption_v1/, protective_progress_observation_v1/, and new
owned scratch plans/contract_foundation/.checks/ct103-20261021*/. Preserve all other
candidates, Blueprint/AGENTS, tools/locks/configuration/credentials and old scratch.
Root owns runtime/fixtures/removals/docs; test writer owns only new
protective_intent_v1/tests/test_intent.py. Reviewers never write or run tests.

No historical code/format compatibility, original physical Run/Outbox atomicity,
physical owner fencing, suspension completion/checkpoint/resume, new full Run or
tree observation, live Run source changes, new policy/source producer, real
transport/authentication/currentness, durability/concurrency, formal Contract,
Application, Gate or production claim. Authentic protected sources/config/current
predicates and closed serial memory remain premises. Refactoring cannot turn
unknown input into a fact or weaken independent security/source checks.

Stop affected writes on authority/input drift, unknown dependent caller, absent
genuine positive/capacity, expanded ownership/scope/bounds, invalid evidence or
required open finding. Update plan before changed inputs/scope/verification. Keep
reviewable diff; rollback with a new explicit commit/indexed slice, not history
rewrite or user cleanup. No known authority deviation. Complete physical-owner
and full-source producers remain prerequisites for later functional expansion.

## Acceptance and remaining work

All three finite phases are complete; no slice implementation/validation/review
item remains. One current private lifecycle replaces the four earlier owners,
launchers and format handoffs, with no parallel legacy code or compatibility
parser. Current and no-Git each have sixteen-method combined coverage: fifteen unchanged
methods passed in the complete runs, and the corrected complete source/config
method passed in supplemental runs with actual child/parent/coordinator exits0.
The complete runs each exited1 solely because routes expected intent-routes
instead of the runtime's intent-route; they remain failed runs. Only that literal
assertion changed afterward. Runtime/launcher/pins/fixtures, other assertions and
all native inputs are byte-identical, so the fifteen results retain their actual
scope. This is not a fresh final sixteen-method full-suite rerun. Original
CT30 and CT07 smoke each passed5/5 with exits0, reused in unchanged native scope.
All16 unique methods include genuine complete source reconstruction once after
raw source preparation, five live native stages, final client observation,
nineteen complete segments within16MiB, independent guards/observations, every
mutable native field, restore/corruption, faults/retries and read predicates/cuts.
Original64KiB document bounds remain unchanged. Full tests use genuine native
calls and trusted complete internal clones; no fake positive or source shortcut.

Initial semantic review found a P2 late-ack rejection: it is corrected by keeping
late protected receipt knowledge appendable while the consumer prefix/plan/final
remain fixed. Late acknowledgement, restore, fault/budget and old-cut rejection
coverage passed. Two uninvolved final exact-candidate read-only reviews closed
with P1/P2/P3=0/0/0 each.
Principal checked all combined source/assertions and actual results, frozen byte
identity, current/export paths, removals/no surviving callers or pins, AST/JSON,
links and Git whitespace. Closing reports leave all nonreport bytes unchanged.
Unchanged surviving upstream source/fixture/schema/transitive/tool/Blueprint
inputs retain their earlier evidence only in the original scope. Initial probe
results were on their original input lock; the sixteen combined methods validate
the current runtime lock. No authority deviation remains; initial interrupted
and failed full runs are not passes.
The original native smoke is reused only after exact unchanged native input and
launcher/import/harness byte comparisons; lifecycle admission changes do not
execute in those original native tests.

Structural savings are one lifecycle/native journal, one CT98 reconstruction
per construction/live lifecycle, four launchers replaced by one, and19 vs26
complete segments. Wall time is an environment-specific observation, not a
portable speed promise. No source/guard/integrity/capacity validation was elided.
Physical old-owner fencing needs a genuine BP04 producer; only after that and
all native confirm-suspend prerequisites can checkpoint/suspension completion
be evaluated. Complete source collections, physical effect attempts, full Run/
tree observation/global latestness and real authentication/transport/persistence
remain separate future work. This accepts no issued Contract, Application or Gate.
