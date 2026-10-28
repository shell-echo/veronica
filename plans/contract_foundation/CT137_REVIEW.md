# CT137 cleanup dispatch knowledge review

[Plan](../CT137_CLEANUP_DISPATCH_KNOWLEDGE.md).
`accepted / cleanup-dispatch-knowledge-closed` for a bounded serial reference candidate.

## Implemented boundary

The existing BP04 Dispatch Reliability owner retains the same single immutable
attempt and unique admission claim. observe/reconcile/current_knowledge extend
that owner; no second authority, producer, callback or endpoint is introduced.
Actual unchanged Resource reconstruction and full original source/prefix/admission
checks remain. Every write consumes independent Resource current read, own current
read and command authorization. Own reads now bind the exact observation/resolution
cut as well as the claim, so every accepted write invalidates old read proofs.

Up to2 observations retain exact original Dispatch attempt, admission/Binding,
full owned proposal (complete original command/cleanup attempt, actor/endpoint/scope,
route and original negative lifecycle/fence), producer/policy identity, positive
sequence and raw Digest. Current independent collection/authentication/handling
assertions cover the precise observation and raw-content Digest. These assertion
helpers are protected fixture premises, not real BP03/BP02 issuers or physical
source authentication. Late collection need not renew expired effect permission;
it still requires lawful current command/collection/read and same-source actual
Resource owner. Resource drift cannot rewrite the original observed fence/bounds.

Transport acknowledgement/response loss, endpoint reception reports and technical outcome
are distinct classes. endpoint-report=accepted retains an observer report only,
not an independently authenticated endpoint acceptance record or dispatched proof.
The first two alone cannot normalize technical success or
prove application. Only a complete ordered current observation cut permits one
explicit normalized Dispatch outcome. Homogeneous succeeded/failed/cancelled
technical evidence yields dispatched plus that value; missing/unknown/conflicting
technical values yield possibly-dispatched/unknown. The original attempt remains
possibly-dispatched/unknown; dispatched describes protected model knowledge, not
actual physical call/effect proof (call_proven stays false). No inferred physical proof or retry follows any value. A later
observation outside the single resolution preserves all history but makes effective
current outcome unknown and cut_unreconciled true. No automatic second successor.

Each local write stages its immutable record, identity disposition, references,
ordered journal and unsent publication atomically. Before-commit failure writes
nothing; postcommit response loss retains the whole fact and exact lawful replay
returns history without another write. Duplicate observations under new request
IDs, changed bytes under accepted producer/sequence/ref identities, cross-operation
identity collisions, shortened/reordered cuts and extra journal fields reject.
Rejected requests do not reserve identity. Foreign Resource facts retain their
own reference namespace; the Dispatch cache binds only explicit own boundary refs.
All stored fields have typed native canonical seals and public outputs detach.
The bounded journal now permits four entries: claim,2 observations,1 resolution.
Each original native64KiB/depth32 segment and1MiB entry cap remains; source tail8/
native5/knowledge3 and all80 upstream pins stay unchanged. Full restore executes
the actual owner methods with original reads/current Resource histories and exact
result comparison, not injected receipts or snapshots.

Resource/Workspace/Run/holder facts and use/orphan obligations remain unchanged.
The original knowledge getter returns the historical attempt; protected current
knowledge exposes observation cut, historical resolution and effective outcome.
Dispatch/retry/reuse/physical cleanup/fence/call/non-dispatch proofs and all grants
stay false, including normalized success. No lifecycle reconciliation, absence,
orphan discharge, semantic completion or maturity follows this Dispatch result.

## Verification and independent review

Main detected an invalid possibly-dispatched/conclusive-outcome pair before the
initial test methods completed. Only the two owned test children were stopped;
both launcher exits241/coordinator exits1 and empty method logs were preserved,
with zero passing evidence claimed. The implementation correction changes only
explicit normalized knowledge/current projection, keeps the original attempt
immutable, and tests terminal/unknown/conflict pairs and late fallback. This was
an implementation defect, not an accepted-input or scope change.

Current and scoped no-Git roots each effectively cover14 methods: original8
plus6 new. Conversation interruption ended both corrected full-run process trees
with no available exit; each log has four completed ok methods00-03 and only an
incomplete method04 start. All six component files and upstreams stayed unchanged.
The remaining10 methods04-13 passed per root in isolated supplemental children
using the unchanged checked launcher and source/tool checks before/after. Actual
supplemental child/coordinator exits0 are observed. No single complete14/14 run
or interrupted command exit is claimed; completed-method evidence retains its
exact scope without rerunning unrelated original methods. Tests cover original claim semantics,
exact original bounds, independent producer/collection and command/both-read denial,
stale read invalidation, lawful late Resource restrictions, separate transport/
acceptance/technical outcome classes, all four normalized values and conflicts,
complete cuts/late invalidation, one-claim/replay/identity/fault windows, detachment/
hidden typed seals and complete four-entry raw replay/tamper/order/overflow.

Both roots independently passed source, accepted r29/r28/original r27 and admitted
tool postrun checks. Six component files stayed frozen; original8 test AST and80
upstream byte pins match baseline. All140 scoped export files were checked. Five-
report refresh preserves the other135 files and all tested source/upstream bytes;
report-only changes are not claimed as a new test run. Unchanged upstream54/native
suites were not rerun; previous evidence retains its original scope. Whitelist,
paths/links, syntax and diff/show whitespace checks passed.

Two uninvolved read-only reviewers accepted the exact source: authority/security/
reliability and semantics/architecture each P1/P2/P3=0/0/0. Both performed zero
writes/network/test reruns and ended all own commands. Main inspected the complete
change, critical call/permission/current/cut/identity/cache paths, actual assertions
and raw evidence. No required finding or scope deviation remains. Final five-report
review verifies evidence/source preservation; Git delivery and actual remote
equality are separately verified in task context and create no platform authority.

## Remaining boundaries

Full provenance replay is computationally expensive in this reference model.
These checks establish functional behavior, not latency, throughput or production
sizing; performance still needs assessment before later Application/enforcement.
This is a protected serial fixture, not a durable or globally authenticated owner
registry. Complete journals, one owner per namespace and independently verified
external authority heads remain premises. Actual BP03 collection/authentication/
policy and BP02 producer/route facts must come from their respective owners; a
label, Digest, current flag or expected payload cannot authenticate them.
Real endpoint acceptance and physical fence/effect ordering, durable unique claims,
Resource consumption/reconciliation, orphan closure/reuse, Outbox publication and
cross-owner recovery, complete pause and issued Contract/Application/higher
maturity remain successor work. No real external operation is authorized.
