# CT134 finite cleanup executor Binding

## Status and ownership

`accepted / cleanup-executor-binding-closed`. Main owns audit, design, implementation,
integration and acceptance and is the sole writer. Two uninvolved read-only
implementation_agent reviewers independently review exact committed candidates.
No child delegation. Local commit and push to the current branch are authorized.

## Applicable authority and current reach

Root AGENTS, STATUS, plan index, [CT133](CT133_R29_BLUEPRINT_ACCEPTANCE.md),
[CT131](CT131_CLEANUP_DISPATCH_BASIS.md) and
[current gaps](contract_foundation/CT56_COMPOSITION_GAPS.md) apply. The explicitly
accepted architecture is the complete standalone
[r29 package](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0029/README.md):
veronica-blueprint-kernel-v1-revision-0029, Blueprint Digest
sha256:be66414d114b4d2f315009792727877b365959b224cb530e081a96171eec6386,
authority veronica-repository-owner, record0fad3ceb-68af-46a7-8036-dcf39638f714,
record Digest sha256:66328ca1d2eb560ecc7c87c428104902b338b4d7d3b93495fe82445b9609aca4.
Members01/04/08/11 and ADR-BP03-004-R1 / BP04-011-R1 govern the acyclic independent
binding-creation authorization -> BP04 Binding -> final effect authorization ->
separately committed admission chain. The old r27/r28 primitives remain explicitly
pinned and independently verified; this component alone consumes r29 additionally.

Audit found a real modeled BP04 cleanup attempt, negative current Lease, completed
use, retained orphan obligation and exact read-only dispatch basis in the existing
resource_completion_v1 owner. No CleanupExecutorBinding producer exists. CT15's
authorization chain does not supply this cleanup actor/action authorization;
CT40/43 do not provide an authenticated current cleanup route/endpoint producer.
Their finite synthetic tests cannot be renamed as those actual sources. Thus real
BP03 authentication/authority, BP02 route currentness, execution admission and
physical dispatch remain unavailable. The reachable slice is the same owner's
technical Binding transaction with explicitly protected external-input premises,
not a claim that those missing producers or physical authentication now exist.

## Scope and invariants

Extend resource_completion_v1 in place, reusing its complete actual source replay,
current slot, record/reference checks, staged commit and publication primitives.
No second owner, store, cache or compatibility wrapper. Reuse existing Python,
canonical records and guards rather than introducing a queue/workflow/storage
framework: such frameworks cannot supply BP03/BP02 domain authority or currentness,
and no new dependency is justified for this bounded serial reference model.

A read-authorized proposal producer derives the stable resource key, original full
cleanup command/attempt, allocation/holder/ownership provenance, current negative
resource generation/token, completed use and exact observation/resolution cut.
Caller selection is closed and includes a cleanup actor, endpoint, required governed
Capability Port/Profile, applicability, eligibility, Provider Binding/configuration
and authentication/authority/policy source references. No missing/inapplicable/private
route branch, resource remap, widened scope or caller replacement for owned facts.
The proposal is detached preparation and grants no operation authority.

The Binding consumer verifies the exact owned proposal, independent BP03 command
authorization and read decision, plus separately bound protected BP03 identity/
source and BP02 current-route assertions. These assertions are serialized fixture
premises, not implemented issuers or authentication. Their full payloads bind the
proposal, lineage, actor, endpoint, source revisions and required route. No record
is authorized from its own output. One local commit writes the immutable technical
Binding, unique attempt/idempotency claim, replay tail and unsent publication intent.
Changed same-ID bytes, competing IDs, cross-operation collisions, stale current/cut
or denied/unresolved predicates reject without a write. Response loss retains all
committed facts; a fresh current read permits historical replay without reissue.

A separate current-read consumer returns the committed Binding with an explicit
owner-cut match indicator; later observations/reconciliation never rewrite it or
restore authority. It does not claim external route/policy currentness. Preserve
original holder Binding, Run/Workspace, negative lifecycle/Lease, completed use and
orphan obligation. All effect/admission/dispatch/reuse grants remain false. The
additional one Binding event gives a separately bounded seven-entry successor tail;
the original BP04 history5, observation2/knowledge3 and every raw/native byte/depth
limit remain unchanged. No historical-format adapter is added.

## Non-goals

No final effect authorization, CleanupExecutionAdmission, dispatch attempt/call,
endpoint acceptance/result producer, physical source authentication or effect/fence
proof, successful reconciliation/orphan closure/reuse, Workspace mutation/writer
reassignment, automatic retry, cross-owner transaction/Outbox publication, durable
concurrency, complete pause, issued Contract/Application or higher maturity.
Blueprint and every earlier source package remain immutable.

## Validation

Meaningful tests reconstruct the actual pending/allocation/active/work/use/Context/
Inbox settlement/revoke/cleanup chain, then exercise proposal -> independent inputs
-> Binding -> protected read. Cover exact origin/current/route/source bindings,
every denied predicate, missing or purportedly inapplicable required route fields,
changed current and late knowledge, unique claim/idempotency collisions, immutable
references, stale read, detached values/typed seals, before/after-commit failure and
complete ordered raw restoration/tamper/limits. Keep the original40 test method
ASTs and73 source pins unchanged; add the exact r29 verifier pin. Run new and
affected original methods on current and scoped no-Git roots, with actual child/
launcher/coordinator status and raw logs. Choose the exact subset once methods are
defined; no unused/native whole-suite claim. Selected16/48 are new40-47 and
affected original00/06/13/16/25/34/38/39; original40 method ASTs stay unchanged. Untouched evidence retains old scope.

Verify current r29 accepted input as well as existing r28/r27 and admitted tools
before/after execution and independently postrun. Freeze six component files and
verify the scoped export contains the required source and accepted packages without
Git. Main inspects the whole diff, key callers, assertions and actual evidence.
Check whitelist, paths/links/syntax, git diff --check and exact git show --check.
Independent dual review closes required findings on exact source; final five-report
review preserves tested source. Authorized nonforce push follows with actual
HEAD/tracking/FETCH_HEAD/remote equality and clean tracked/index state.

## Whitelist, stops and rollback

Only this plan, STATUS.md, plans/README.md,
plans/contract_foundation/CT134_REVIEW.md,
plans/contract_foundation/CT56_COMPOSITION_GAPS.md and
spec/contract/candidates/resource_completion_v1/{run.py,pins.py,validate_completion.py,
README.md,ENCODING.md,tests/test_completion.py}. Owned untracked scratch is
plans/contract_foundation/.checks/ct134-20261023/. Preserve all earlier scratch,
upstream/Blueprint, tools, AGENTS, configuration, credentials and unrelated work.

Stop affected work on input/tool/HEAD drift, ambiguous owner/current, widened scope,
self-issued authority, synthetic premises presented as real producers, lost
obligations, duplicate grants/claims, invalid evidence or required open findings.
Material input/scope/verification changes update this plan before dependent writes.
Preserve a reviewable diff and recovery conditions. Rollback uses a new explicit
commit/indexed slice, never accepted-byte mutation or shared-history rewriting.

## Results, deviations and remaining work

The same BP04 reference owner now derives the exact cleanup proposal, consumes
independent command/read and protected identity/route inputs, and commits one
immutable technical Binding, unique claim, ordered tail and unsent intent. The
separate protected reader exposes the committed record and owner-cut match only.
The seven-event successor tail restores through the real owner operations; all
original native/history/knowledge limits and all zero-grant boundaries remain.

Current and scoped no-Git roots each passed the selected16/48 methods: new40-47
and affected original00/06/13/16/25/34/38/39. Actual child, launcher and coordinator
exits are0. Both independent postrun source, accepted r29/r28/original r27 and
admitted-tool checks passed. Six component files and the134-file tested export
were checked; original40 method ASTs and73 pins remain unchanged, with only the
r29 verifier pin added for74. This is not a full48/native-suite rerun. The initial
interrupted diagnostic contributes no pass. Final report-only export refresh
changes five reports and preserves the other129 files and all tested source.

Two uninvolved read-only reviewers independently accepted the exact source
candidate, each P1/P2/P3=0/0/0, with zero writes and all own commands ended. Main
checked the combined diff, call/commit/replay path, assertions, raw logs and locks.
No required finding or scope deviation remains. The aggregate BP02 fixture premise
is clarified in [the review](contract_foundation/CT134_REVIEW.md): each independent
owner fact must already have been verified; a label/digest cannot authenticate it.
Final five-report review verifies preservation of tested source and evidence;
actual authorized Git delivery is separately checked in the task context.

Actual BP03 cleanup identity/action authorization and BP02 route producers,
current-source authentication, final effect authorization, separate admission,
possible-dispatch recording, endpoint authentication/fencing, physical outcomes
and orphan closure/reuse remain independent successor work. This slice does not
qualify a complete Contract, Application, full pause or higher maturity.
