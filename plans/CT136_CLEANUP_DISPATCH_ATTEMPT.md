# CT136 finite cleanup dispatch attempt knowledge

## Status and ownership

`accepted / cleanup-dispatch-attempt-closed`. Main is sole writer for audit, design,
implementation, integration and acceptance. Two uninvolved read-only reviewers
review exact source and final report candidates, without child delegation. Local
commit/current-branch push are authorized. Execution baseline is locked in task
context; preserve all older untracked checks and unrelated work.

## Applicable inputs and actual reach

Root AGENTS, STATUS, plan index, [CT135](CT135_CLEANUP_EXECUTION_ADMISSION.md),
[current gaps](contract_foundation/CT56_COMPOSITION_GAPS.md) and complete accepted
[r29](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0029/README.md)
apply: revision veronica-blueprint-kernel-v1-revision-0029, Blueprint Digest
sha256:be66414d114b4d2f315009792727877b365959b224cb530e081a96171eec6386,
authority veronica-repository-owner, record0fad3ceb-68af-46a7-8036-dcf39638f714,
record Digest sha256:66328ca1d2eb560ecc7c87c428104902b338b4d7d3b93495fe82445b9609aca4.
Members04/08/11 and ADR-BP03-004-R1/BP04-011-R1 govern independent Resource
admission -> Dispatch Reliability attempt -> protected endpoint serialization.
Existing r28/r27 source primitives and all74 CT135 pins remain unchanged.

The actual modeled complete source chain, immutable Binding and separate admission
are available. Current Resource read/cut can be consumed from the actual verified
Resource owner in the protected serial fixture. No cleanup dispatch owner consumes
that admission yet. BP03 actor/action and BP02 current-route producers, global
current-source authentication, durable namespace registry and real endpoints remain
absent; fixture labels/digests do not authenticate them. Only pre-call attempt
knowledge is reachable, not a physical call or enforcement qualification.

## Scope and invariants

Add cleanup_dispatch_v1, a distinct BP04-DispatchReliability owner with one stable
resource/admission namespace. It consumes the unchanged, hash-pinned complete
resource_completion_v1 source and actual owner operations. Resource Lifecycle
remains sole writer of its original facts; do not extend its journal/current/claims.

Validate a complete raw Resource source and admission baseline, derive the stable
key and bind its immutable admission, Binding/full proposal and original attempt.
Fresh requests consume the actual same-source Resource owner, an independently
authorized current Resource read and matching full original-prefix history. Reject
foreign, shortened/unresolvable sources, stale owner cuts, alternate key/config,
command/actor/endpoint/route/fence or caller-invented admission. Resource currentness
is relative to this protected serial input, not a globally authenticated head.

Re-evaluate independent exact final effect, identity and required-route protected
assertions at dispatch stage, plus separate BP03 command and Dispatch read guards.
All bind the issued admission, full original command/bounds and exact current cut.
Each BP02 owner's payload/authorization/current head and cross-ref agreement must
already be independently verified; no aggregate label/current flag supplies proof.
No owner issues authority from its proposed output. Foreign facts retain their original
authority reference namespaces and full Resource verification; only Dispatch-owned
boundary authorization/record refs enter the Dispatch reference cache. Never flatten
the legacy source tree into a new shared cache.

One local Dispatch transaction commits one immutable attempt, unique admission/
original-attempt claim/idempotency disposition, reference bindings, possibly-dispatched
and unknown knowledge and unsent publication intent. Another identity/payload/config
cannot claim again. Before-commit failure writes nothing; response loss after commit
retains the whole unknown fact. Exact replay needs lawful fresh reads and returns
historical knowledge only, never another attempt or call. Later Resource knowledge
may block fresh claims but cannot rewrite the committed Dispatch fact or grant retry.

No transport/callback/hook is invoked or accepted. A committed claim is conservative
possibly-dispatched knowledge, not proof that a call occurred or did not occur.
Dispatch/effect/fence/reuse/generic work/use grants stay false. Resource source,
Binding/admission/negative Lease/holder/completed use/orphan remain untouched.
The basis carries exact admission/Binding refs and their full owned proposal, not
duplicate foreign record payloads. Resource history identity uses an ordered list of
natively validated per-event hashes. The one-entry raw journal separately validates
event, Resource read, own read, result and up to8 Resource history entries under the
original64KiB/depth32 primitive limits; total own-entry bytes stay within1MiB.
Own raw journal is bounded to one committed attempt; source tail stays8, native
history5, observation2/knowledge3 and all existing raw byte/depth limits unchanged.
Reuse canonical records, exact guards, checked loader and reference binding. CT32's
unchanged tenant/principal schema cannot represent this r29 governance cleanup and
negative-Lease admission; adapting it would change locked authority. A finite
role-specific consumer is needed. Existing stdlib primitives suffice; SQLite/queue/
workflow frameworks cannot supply the missing authorities and durable execution is
outside this serial reference scope. No package/service/dependency is introduced.

## Non-goals

No actual dispatch/call, endpoint acceptance/outcome, physical source authentication,
monotonic physical fence/effect, result convergence, orphan closure/reuse, retry,
Resource mutation, cross-owner atomicity/Outbox publication, persistent multi-process
namespace/durability, full pause, issued Contract/Application or higher maturity.

## Validation

Add eight meaningful tests for actual admission/current read -> distinct owner claim,
exact source/command/bounds and source-current drift, independent final/identity/
route/command/both-read denials, one claim/replay/conflict, before/after-commit faults,
Resource preservation, detached values/hidden typed seals and full bounded raw
restore/tamper/order/overflow. Run all8 on current and scoped no-Git roots; record
actual child/launcher/coordinator and independent postrun source/r29/r28/r27/tools
results. No rerun claim for unchanged CT135's54 methods or native suites; previous
valid evidence retains original scope. Lock all6 CT135 files plus its74 pins (80),
freeze six new component files, audit complete scoped export and unchanged upstream
bytes, paths/links/syntax, whitelist and diff/show whitespace. Main inspects combined
change, key calls/guards/claims and raw evidence. Close required exact independent
dual-review findings, five-report closeout/final review, then authorized nonforce
push and HEAD/tracking/FETCH_HEAD/actual remote equality.

## Whitelist, stops and rollback

Only STATUS.md, plans/README.md, this plan,
plans/contract_foundation/CT136_REVIEW.md,
plans/contract_foundation/CT56_COMPOSITION_GAPS.md and six new files under
spec/contract/candidates/cleanup_dispatch_v1/: run.py,pins.py,validate_dispatch.py,
README.md,ENCODING.md,tests/test_dispatch.py. Owned untracked scratch is
plans/contract_foundation/.checks/ct136-20261024/. All upstream/Blueprint/tools/
AGENTS/configuration and unrelated files stay unchanged. Stop affected work on
HEAD/input/tool drift, ambiguous owner/current, scope expansion, self-issued
permission, fixture presented as real source, duplicate claim/call/retry, lost
obligations, invalid evidence or required finding. Update plan before dependent
writes if input/scope/verification changes. Preserve reviewable diff/recovery
conditions; rollback uses a new explicit commit/indexed slice, never shared history
rewrite or locked-source mutation.

## Results, deviations and remaining risks

The distinct Dispatch owner now reconstructs actual Resource admission, binds the
stable namespace and independently consumes the same-source/current Resource read,
complete baseline prefix/owned basis and exact dispatch-stage protected authorities.
One local commit records the unique attempt/claim, possibly-dispatched/unknown,
reference bindings, ordered one-entry journal and unsent publication. Exact replay
returns history only. Resource Lifecycle and all its facts/obligations stay unchanged;
there is no transport/callback/hook, effect/retry/fence/reuse or ordinary work grant.

Initial current/no-Git initialization failed after valid native Resource replay
because foreign raw reference namespaces were flattened into one Dispatch cache.
Both ran0 methods and exited1; no pass is claimed. The local correction preserves
full native source/getter/prefix/basis validation and sealed raw replay, while each
foreign authority retains its reference namespace and Dispatch caches only its own
boundary records plus the explicit admission ref. A second run failed its first method (zero passes) on a whole-history Digest over
the native64KiB limit. Both failures remain preserved and excluded. Ordered
native-validated event hashing, exact record refs/full proposal and separately
native-bounded journal segments correct that encoding defect without raising any
primitive budget. These were implementation defects, not accepted-input/scope
changes.

Corrected current/no-Git roots each passed all8 methods with actual child/launcher/
coordinator exits0, and independent postrun source/accepted r29/r28/original r27/
admitted-tool checks passed at both roots. Six new source files stayed frozen;
all80 upstream pins and140 tested export files were checked. CT135 six files and
its74 pins remain exact baseline bytes; its54/native methods were not rerun or
claimed fresh. Final export refresh changes five reports only, preserving the
other135 files and all tested source/upstream bytes. Earlier evidence keeps its scope.

Two uninvolved read-only reviewers accepted the corrected exact source, each
P1/P2/P3=0/0/0, zero writes/network/test reruns and all own commands ended. Main
checked combined changes, source/current/read/claim/cache boundaries, assertions,
raw failures and corrected passes. No required finding or scope deviation remains.
Final five-report review verifies evidence and unchanged tested source; authorized
Git delivery and actual remote equality are separately checked in the task context.
See the self-contained [review](contract_foundation/CT136_REVIEW.md).

Real BP03/BP02 sources, global authenticated current heads/namespace and durable
claims remain protected premises. Dispatch observations/results, protected endpoint
acceptance and physical fence/effect ordering, orphan closure/reuse, complete pause
and issued Contract/Application or higher maturity remain independent successors.
