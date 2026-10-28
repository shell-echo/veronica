# CT127 Execution completion settlement

## Status and ownership

`accepted / execution-completion-settlement-closed`. Main owns audit, design,
implementation, integration and acceptance. Two uninvolved implementation_agent
reviewers independently review exact committed candidates for authority/security/
reliability and semantics/architecture. Reviewers are read-only, without child
delegation. Source acceptance and authorized actual Git delivery are separate.

## Applicable authority and inputs

Root AGENTS, STATUS, plan index, [CT126](CT126_COMPLETION_INBOX_RECEPTION.md),
[gap register](contract_foundation/CT56_COMPOSITION_GAPS.md), immutable
completion_publication_v1 and its pinned work/use/Context/CT30 sources apply.
Architecture: accepted veronica-blueprint-kernel-v1-revision-0028,
Blueprint Digest sha256:459a0a606f5578b01a1415e6fd2f25a9b9d0da086e48512b5f0bece10a436fba,
authority veronica-repository-owner, record247ced43-ce08-470b-953f-957b022ede7d,
record Digest sha256:5c95fdb742268f1e5a680638633ea20d58f89b747339d7a718050e801e202f55.
Members01/02/08/11 and ADR-BP01-010-R1 / ADR-BP04-001-R1 authorize each actual
owner's idempotent obligation convergence, atomic final receipt/successor/watermark
and retained foreign obligations. Original r27 primitive qualification is distinct.
Blueprint and all upstream sources remain read-only.

## Audit and finite scope

CT126 receives protected attempts but neither CT121 work nor CT122 use owner has
a completion operation. Native generic consume writes a synthetic owner-state,
not a real work/use obligation successor. Select only Execution work convergence.
A new finite execution_completion_v1 profile inherits CT121 Model and its actual
native Execution state, current slots, dispositions, reference bindings, journal
and restrictions. It reconstructs the complete immutable CT126 source and Inbox
history; no caller-provided projection seeds authority. Its work source/history
must reproduce the exact admission/active/original obligation in the actual Context
completion. No generic consume is opened in CT126 and no parallel domain owner is
created. Inputs are independently locked; existing source files and locks stay exact.

Add one Execution-owned obligation_current subslot in the existing workspace_work
slot. The closed native current map remains WorkOrder/Run-only; its Schema and
command envelope are unchanged. A fresh
settlement checks an owned execution-route Inbox attempt and exact message bytes,
completion/consumed assignment/active/work/use/merge command, original outstanding
obligation and current WorkOrder/Run/ownership. Only the original ownership is
covered. Work restrictions may precede convergence: settlement records a committed
merge and never requires permission to start new business work. Independently
bound BP03 convergence authorization and current read authorization remain required.
Reuse CT30 Schema and destination authorization/handling/technical Lease guards on
a disposable native reconstruction. Its guards cannot replace domain authority.
No synthetic destination head or CT30 final index is presented as real owner state.

Within one inherited staged commit write the existing work obligation's completed
revision/current slot, owner final Inbox receipt, exact source ordering watermark,
idempotency result and unsent local intent. Keep only transaction member refs,
identity and event Digest in native state; full packets/results occur only in the
bounded segmented tail. Preserve the original aggregate native-state64KiB bound.
Authorization identity binds its complete payload; changing BP03 decisions uses
a different identity, never same-tuple byte replacement. Fresh settlement binds
both authorizations; historical lookup also checks known reference bindings. Preserve native Run/WorkOrder phase,
all admission and Context facts, original intent, BP04 use and allocation orphan
obligations. Expose the actual current work status and outstanding=None only after
that atomic commit. Remove only the work-specific terminal/quiescence blocker;
original native effects/fence/criteria/children predicates must still decide.

Complete-envelope retries and duplicate delivery of the same fixed effect return
the same final receipt without another successor or watermark. Same committed
identity with changed envelope rejects. Historical responses require independently
current read authorization and grant no new effects. Restore from original raw
source and an ordered tail of at most four native events and one fresh settlement;
reject duplicate/reordered/outcome-tampered history. Before-commit failure leaves
all transaction members absent; after-commit response loss keeps all members.

## Alternatives and non-goals

Reuse existing reducers, native Inbox checks, JCS/AST/Schema tooling. Generic queue
or workflow libraries cannot supply Veronica's actual owner semantics. Copying
CT30 consume or relabeling synthetic owner-state would duplicate or falsify
ownership. A small owner-specific transaction uses admitted record/reference and
staging machinery. No dependency, service or public Contract issuance is added.
No private-format backward compatibility is needed.

No BP04 use/orphan settlement, ownership-transfer reconciliation, nonmerged or
ambiguous outcome, full-tree pause/closure, new Run phase, replayed Workspace merge,
original source-Outbox atomicity/scanner, CT127 settlement-to-Outbox atomic
publication/dispatch/recovery, physical holder/fence acknowledgement,
durable concurrent storage, production transport/authentication or higher maturity.
Existing raw26-segment/64KiB source, CT126 history18, native512KiB/48record/8MiB
bounds remain. New local history is bounded separately; no larger upstream budget.

## Validation

First prove the actual complete Context -> mapping -> possible publication ->
protected Inbox -> inherited Execution settlement chain, no mocks. Prove real
obligation revision/current plus final receipt/watermark/intent atomic, same owner
native progress/restriction, unchanged Run phase and foreign obligations. Stop for
architecture/current/owner ambiguity before expanding. Then record and freeze all new source
for current and scoped no-Git coverage of all22 unique methods. A complete run is
preferred. If only a pure detached-copy correction to a test fixture changes,
compare the actual source, test AST and JSON-only call chain: unchanged product
code and already-passed methods that never mutate the aliased refs retain their
narrow evidence. Re-execute every failed/unrun affected method plus the actual
first chain on both roots. Record composed coverage explicitly, including prior
passes, new actual exits and overlap; never label a failed whole run as passing.
Report-only closure does not invalidate unchanged tested source. Check accepted r28/original r27,
all upstream hashes and admitted tools at launch, after child exit and independently
postrun. Reuse unchanged upstream evidence only at its actual scope; run original
CT121 and CT30 targeted checks for native outstanding barriers and attempt/final
separation. No claim of rerunning old full suites.

Run22 unique component methods, including a four-native-plus-settlement maximum
history/state case and explicit authorization same-tuple/Digest conflicts.
Cover exact message/source/admission/command/current/ownership, no publication ack
substitute, wrong route/attempt/consumer, every BP03 predicate, destination guards/
writer/fencing, stale or changed read authority, duplicate delivery/exact retry/
conflict, faults, mixed recovery, history ordering/tamper/limits, detached responses
and typed hidden-state mutation. Demonstrate original native terminal predicates
still reject incomplete effects after work settlement, and settlement after a
restriction remains convergence. Main inspects assertions, full diff, actual exits.
Check paths/local links/syntax/whitespace, git diff --check and candidate show --check.
Both independent exact-candidate reviews must close required findings before
nonforce push and HEAD/tracking/FETCH_HEAD/actual remote equality verification.

## Whitelist, stops and rollback

Only STATUS.md, plans/README.md, this plan,
plans/contract_foundation/CT127_REVIEW.md,
plans/contract_foundation/CT56_COMPOSITION_GAPS.md;
spec/contract/candidates/execution_completion_v1/{run.py,pins.py,validate_settlement.py,
README.md,ENCODING.md,tests/test_settlement.py}; and owned untracked
plans/contract_foundation/.checks/ct127-20261023/.
Preserve all upstream candidates, Blueprint, tools, AGENTS/configuration/credentials,
user work and earlier scratch. Main is the sole writer in these paths.
Stop affected work on authority/input/tool drift, lost/foreign obligation, synthetic
owner substitution, native guard bypass, unbounded/raw-invalid reconstruction,
invalid evidence, open required finding or uncontrolled effect. Update this plan
before material scope/input/verification changes. Preserve reviewable diff and
resume conditions. Rollback uses a new explicit commit/indexed slice, never shared
history rewriting.

## Deviations and remaining risks

No deviation currently recorded. Protected complete source, normalized bridge,
delivery and independent current BP03 decisions are serial fixture premises.
Real authentication, durability/concurrency, global latestness, ownership transfer,
Resource use/orphan convergence and complete pause remain open. Source implementation, validation and independent exact-source reviews are closed.
Final report-candidate review checks unchanged tested source and actual evidence;
authorized Git delivery/ref equality is a separate actual operation.

## Results and remaining scope

Current and scoped no-Git each have valid coverage of all22 unique methods:
9 previously passed methods plus14 actual supplemental passes, with the first
actual chain overlapping once. Both supplemental child/launcher/coordinator exits
are0. Earlier whole runs ended Ran10 FAILED; no fresh successful whole22 run is
claimed. Only the fixture return gained a deep copy: all five product files and
all22 method ASTs are unchanged, prior9 never mutate those private refs, and all
product consumers compare typed JSON values. Main and both reviewers checked the
actual diff/call chain and exact coverage sets before reusing that narrow evidence.

Both supplemental roots used the same frozen six source files;67 immutable
upstream pins and111 scoped export files were checked. Launch/after-child source,
accepted-r28/original-r27/tool checks and independent final postrun checks passed
on both roots. No-Git execution had no Git metadata.

The first method traverses actual Context completion, both protected reception
routes and the inherited Execution settlement. Completed obligation revision2,
its current subslot, final receipt, watermark, unsent intent and idempotency commit
as one stage. Run/WorkOrder phases, original admission/obligation1, Context source,
BP04 use/orphan and unknown publication knowledge remain unchanged. Fault windows,
duplicate attempts, full-envelope conflict, current/read/domain/native guard
binding, restriction before convergence and mixed ordered recovery are covered. The
maximum four-native-plus-settlement case passes original aggregate state64KiB and
exact recovery; fifth native operation is rejected without mutation.

Reference tests require payload-bound unique authorization identities, reject
same-tuple replacement, bind fresh read/settlement references and validate historical
reads against current state and known bindings. Same admission cannot reopen work.
Valid source plus a native consume command is rejected with the exact early
settlement-source-operation code, independently of source-shape rejection.

Original CT30 publication/Inbox separation, attempt-before-final crash and delivery
bindings plus original CT121 positive-fence/effects outstanding barriers passed5/5
before the local corrections. Their exact primitive/source inputs and admitted
tools remain unchanged, so only that upstream scope is reused; this is not a new
full old-suite run or evidence of the failed earlier component combination. Final
new-profile coverage is the explicit9+14-minus1 composition above; failed whole
runs are not labeled as passing. The failed/unrun methods all passed the new
supplemental group, which also repeats the actual complete first chain.

Main inspected the actual code,22 assertions, native call chain and final combined
scope. Source review findings about reference identity, aggregate state size and
public helper aliases were corrected; early-operation refusal and settlement publication boundaries were
clarified. Independent exact corrected-source authority/reliability and semantics
reviews each returned P1/P2/P3=0/0/0, zero writes, ended commands, findings remaining0.
Path/link/syntax/source/pin/export/whitespace and Git diff/show checks passed. Only
five reports close after source freeze. Final report review and actual Git delivery
are separate from the completed source acceptance.

Only Execution work is settled. Resource use completion and allocation orphan
cleanup remain independent owner obligations. This transaction creates an unsent
intent; CT127 settlement-to-Outbox atomic publication/dispatch/recovery is still
open, separately from original Context merge-to-Outbox atomicity/scanner. Ownership
transfer, actual credentials/physical fencing, concurrent durability/global
latestness, complete pause/closure and higher maturity remain open. A successor
must select one owner/publication gap and verify its actual complete chain under
an independently indexed plan, without converting this serial fixture to production
or platform Gate evidence.
