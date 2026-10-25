# CT139 finite cleanup endpoint acceptance

## Status, ownership and inputs

`accepted / cleanup-endpoint-acceptance-closed`. Main alone owns implementation and
integration; two uninvolved reviewers independently review exact source/final
candidates read-only, with no subdelegation. Local commit and current-branch push
are authorized. Execution baseline is locked in task context; preserve old checks.

Root AGENTS, STATUS, plan index, [CT138](CT138_CLEANUP_RECONCILIATION_BASIS.md),
[current gaps](contract_foundation/CT56_COMPOSITION_GAPS.md) and accepted
[r29](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0029/README.md)
apply: veronica-blueprint-kernel-v1-revision-0029, Blueprint Digest
sha256:be66414d114b4d2f315009792727877b365959b224cb530e081a96171eec6386,
authority veronica-repository-owner, record0fad3ceb-68af-46a7-8036-dcf39638f714,
record Digest sha256:66328ca1d2eb560ecc7c87c428104902b338b4d7d3b93495fe82445b9609aca4.
Members04/08/11 require distinct admission, Dispatch and endpoint serialization,
current independent authority/route and scoped monotonic fence ordering. Existing
r28/r27 and all upstream code, fixtures, locks and tools remain unchanged.

## Gap, choice and scope

CT138 supplies a protected joint read but no endpoint-local acceptance claim.
Native Resource observations require protected-runtime sources; Dispatch results
and endpoint acceptance are not physical outcomes. Native Resource history also
lacks complete future runtime raw evidence. Extending that source requires its
own Resource-writer change and one-way Dispatch dependency migration. It cannot
import/pin its downstream consumer or be replaced by a second Resource writer.
This slice first establishes the separate endpoint reference serialization point.

Add cleanup_endpoint_v1 downstream of the exact six Dispatch files and its80
pins (86 total). Reuse actual native Resource/Dispatch validation and CT138's three
independent protected reads. Constructor reconstructs a complete real source with
one initial committed Dispatch claim, not a receipt or caller-selected key. One
protected serial endpoint namespace derives key/admission/endpoint and initial
logical watermark from that owned original basis. This is not a durable global
registry, authenticated physical installation or external currentness proof.

Fresh accept requires actual sealed same-source Dispatch and Resource instances,
full original Dispatch/Resource prefixes, the three independent exact read purposes,
exact owned current basis and original admission/Binding/command/actor/endpoint/
route/fence. Current negative lifecycle/Lease and original owner cut must still
match; pre-existing Dispatch observations/resolution block a fresh initial accept.
Independent endpoint-stage BP03 final effect, identity/coverage and BP02 route
assertions, exact command and own current read are required. Earlier Binding,
admission or Dispatch-stage approvals cannot substitute. Expected-payload helpers
only describe protected fixture premises, never authenticate or issue authority.

One local acceptance commit records a unique admission claim, modeled in-flight
acceptance with unknown effect, ordered event, own references and unsent intent.
No effect is executed. Exact replay under fresh lawful reads returns history only,
even after later restrictions; another identity/payload cannot accept again.
Before-commit failure writes nothing; response loss retains the local fact.

A separately authorized install_fence consumes the actual current same-key Resource
cut and exact endpoint/scope under all three reads, command/own read and an independent
scoped-fence assertion. It may only advance the local generation/token to the exact
current native values, strictly increasing the token and never decreasing generation.
At most one such install and one acceptance are recorded. Fence before a stale
acceptance rejects; acceptance before a later fence remains an in-flight historical
fact. No stored watermark/fixture flag proves physical installation or complete
endpoint coverage. Partial/missing coverage assertions block this finite profile.

Both writes serialize on this one endpoint model and preserve both foreign owners.
Replay reconstructs native sources and re-executes original methods with full exact
results, preserving raw foreign evidence, all independent proofs and original fence.
Own typed seals/detached snapshots and native64KiB/depth32 segments remain. A local
entry combines at most4 independently bounded Dispatch entries,8 Resource entries
and local event/read/result segments within5MiB; no upstream primitive limit rises.
No foreign ref namespaces are flattened into a local cache.

Existing native owners and checked loaders are reused. SQLite, queues and workflow
frameworks do not provide missing actor/source/fence authority; generic transaction
or transport machinery is outside this fixture. No external dependency, legacy
adapter, actual endpoint call or generic registry is introduced.

## Non-goals and ownership whitelist

No physical authentication/acceptance/effect/fence proof, Resource observation or
reconciliation write, Dispatch mutation, orphan closure/reuse, resend, global
atomicity/current head, durable distributed uniqueness, publication send/recovery,
complete pause, performance claim, issued Contract/Application or higher maturity.
All physical/call/retry/reuse/work grants remain false. Only modeled local facts
are asserted; accepted r29 grants no executable physical dispatch permission.

Only STATUS.md, plans/README.md, this plan,
plans/contract_foundation/CT139_REVIEW.md,
plans/contract_foundation/CT56_COMPOSITION_GAPS.md and six new component files:
spec/contract/candidates/cleanup_endpoint_v1/{run.py,pins.py,validate_endpoint.py,
README.md,ENCODING.md,tests/test_endpoint.py}. Scratch only
plans/contract_foundation/.checks/ct139-20261025/. Main is the sole writer.

## Verification and acceptance

Six focused new methods cover actual claim/three reads/foreign preservation and
all false grants; independent command/read/effect/identity/route denials and wrong
purpose; exact bounds/source/unclaimed rejection; real Resource advancement and
both fence/accept orders; before/after-commit faults, conflict/one-use/history; and
complete two-entry replay, tamper/order/limits, seals and detached outputs. Run all6
on current and scoped no-Git roots through the checked admitted isolated launcher.
Record actual child/launcher/coordinator exits and independent final source,
accepted r29/r28/original r27/admitted-tool checks. Check six frozen new files,
all86 pins against baseline, complete scoped export, whitelist/paths/links/syntax
and git diff/show whitespace. All unchanged upstream evidence keeps its scope;
no fresh Dispatch18, Resource54 or native whole-suite pass is claimed.

Main inspects combined change, native calls, claims/fence ordering, assertions and
raw evidence. Exact independent source double review must close before five-report
acceptance; final exact double review preserves tested source. Commit/push nonforce
and verify HEAD/tracking/FETCH_HEAD/actual remote equality.

## Stops, rollback, deviations and remaining risks

Stop affected writes on input/tool/HEAD drift, missing original/current source or
independent authority, lost evidence, false physical/grant/coverage claim, foreign
mutation, wrong owner, circular dependency, budget bypass, scope expansion or
unclosed required finding. Update this indexed plan before changed scope/inputs.
Preserve reviewable state; rollback via a new explicit commit/indexed slice, never
rewrite shared history. No scope deviation. Initial validation was stopped during setup before any test
method after main and independent review found an unbounded source-file read before
the existing1MiB check. The corrected loader reads at most1MiB+1 before rejecting;
old interrupted results are preserved and excluded. A second setup-only run was stopped before any method to give own reads the
native read/handling/policy/purpose/sharing predicates rather than command
predicates, with five independent denial assertions added to the original method.
Both interrupted rounds remain excluded. Both implementation defects are closed; corrected validation and source double review passed. Physical
producer/authentication/currentness, durable claim and endpoint coverage/fence/effect
ordering, runtime raw evidence and Resource consumption, orphan closure/reuse,
publication/recovery and performance remain independent successors.


## Results and acceptance

The separate endpoint reference owner reconstructs the actual initial Dispatch
claim and its complete Resource provenance, derives the one namespace from its
owned key/admission/endpoint, and consumes actual same-source sealed live models
through all three independent native read purposes. Fresh acceptance requires the
original current Resource cut/negative Lease/Binding/fence and complete command/
executor/route, no prior Dispatch observation/resolution, independent endpoint-stage
final effect/identity/coverage/route authority and independent command/own read.
Own reads explicitly require native read/handling/policy/purpose/sharing predicates.

One local acceptance atomically commits an in-flight modeled fact with unknown
effect, unique claim/own refs, complete ordered evidence and unsent intent. One
separately authorized fence installation may advance the logical watermark only
to exact current native Resource values, strictly increasing token and never
reducing generation. Fence-before-old-accept rejects; accept-before-later-fence
retains history. Before-commit failure leaves nothing; response loss retains facts.
Exact replay under fresh lawful reads returns history only. Neither foreign owner
is written, no effect is called and all physical/retry/reuse/work grants stay false.

Two early runs at each root were deliberately interrupted during setup, with no
test method completed and actual coordinator exit1. Their raw evidence and source/
export snapshots remain preserved and excluded. Main/independent review identified
unbounded source-file allocation before a1MiB check and incomplete own-read handling
predicates. Bounded1MiB+1 reads and original native read predicates plus five denial
assertions close both defects. The actual admitted launcher separately accepted a
1MiB source and rejected1MiB+1; this is no memory/performance benchmark.

Corrected current and scoped no-Git roots each passed all6 new methods with actual
child/launcher/coordinator exits0. Both independently passed postrun source,
accepted r29/r28/original r27 and admitted-tool checks. Six new source files stayed
frozen; all86 unchanged upstream pins and146 exported files were checked. No fresh
Dispatch18, Resource54 or native suite pass is claimed; previous evidence retains
its original scope. Five-report export refresh preserves other141 tested files.

Two uninvolved read-only reviewers accepted the exact corrected source, each
P1/P2/P3=0/0/0, zero writes/network/test reruns, all own commands ended. Main inspected
all combined changes, source/native reads, independent authority, claims/fence
ordering, raw recovery, tests and actual evidence. No required finding or scope
deviation remains. Final five-report review verifies evidence and tested-source
preservation; authorized Git delivery/actual remote equality are separately checked
in task context. See the self-contained [review](contract_foundation/CT139_REVIEW.md).

This closes only modeled endpoint-local serialization. Physical producers, actor/
endpoint authentication/currentness and all-endpoint coverage/effect-fence ordering
remain protected fixture premises, not proved by local records or booleans. Actual
runtime raw evidence and Resource consumption still need the same Resource writer
and acyclic one-way dependency migration. Orphan closure/reuse, durable uniqueness,
publication/recovery, complete pause, performance and higher maturity remain open.
