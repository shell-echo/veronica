# CT87 finite tree WorkOrder result encoding

## Original owner and complete journal

`Model(source, authority_source, continuation_history, source_config, inputs, history=())`
uses exact CT87 inputs and the original CT86 bootstrap shapes. The adapter validates
its own commitment, constructs unchanged CT86 with its own original contract inputs,
and replays the complete shared event sequence. It uses that original CT58 writer;
no snapshot/seal or separately manufactured execution/result is admitted. Root close
is still an original CT86 event consuming its independent current parent CT43 result.
The inherited source/authority/execution kinds preserve original behavior and limits.
The new exact input commitment is additionally charged in the same journal budget
and included in the complete wrapper state/seal. There is no new state segment.

## New WorkOrder event

`{kind: workorder, transition, witness}` has original CT58 transition shape. Its
native request must be wo.close, same WorkOrder/root, no peer, exact Principal actor/
lineage. All kinds share one replay namespace, including old CT86 events and original
bootstrap reservations. Fresh same-id/different-full-event conflicts. Exact replay
returns a detached historical result, no new application/grant, including after
closure or adverse knowledge. A native B is retained, never overwritten as A.

The result witness requires WorkOrder closing, actual committed root close and
exactly two closed Runs: root plus its succeeded required direct child. Root outcome
is succeeded or failed and retains its own nonempty CT86 result. The corresponding
native history row/decision/applied disposition and actual original close event must
agree on current root revision, result, criteria, invocation, consumed wait and inputs.

A new parent-source consume must be later in the owning journal than the committed
root close; this is logical ordering, not cross-owner wall time. Latest original
CT43 receipt must be conformant, its current operation/completion must still match
the original root result, and exact invocation/source cut/output/Artifact/content
must remain current. Historical replay, decide-only, adverse/expired/unknown source,
a newer completion, partial or missing output, different child result or stale
Artifact cannot refresh the committed root result.

`ct87.workorder-tree-current-result.v1` binds input commitments, execution base,
current WorkOrder/root and both current Run refs, whole current map, exact root
outcome/result/criteria, wait claim, actor/scope/source scope/invocation, original
root close request/decision/witness and complete current source command/receipt/journal.
`ct87.workorder-tree-results.v1` binds that complete witness and exact native request
in the BP01 results predicate; original native decision binds its exact reference.
These are private adapter domains, not new formal Blueprint/Dispatch/Gate facts.

Original CT58 consumes pure convergence with no invented fresh business grant.
Current handling and independent failure/criteria/effects/cleanup remain required;
semantic completion proves none of them. Original CT06 compares all three current
facts and propagates exact root outcome, creating one WO successor/publication.
A new conflicting failure cannot recompute a succeeded root as failed. Failed root
remains failed even when its Capability operation completed and child succeeded.
No Run, wait, immutable criterion, accounting, Artifact eligibility or side effect
is rewritten or authorized by WorkOrder closure.

## Recovery, isolation and limits

Inherited CT86 staging applies the complete shared event, checks complete owner/cache
state and commits once. Before-commit failure leaves the previous model; after-commit
response loss recovers from full original inputs+journal and exact replay. Complete
historical responses and all public views remain detached. After closure, valid
adverse parent-source observations are retained without mutating execution facts;
old WO replay remains historical. Invalid events fail atomically, not as proof of
actual source latestness. No authenticated external state or durable store is claimed.

All original native/event budgets remain: 2-MiB event,100000 expanded occurrences,
depth48/string262144,64 shared wrapper events and16-MiB charged bootstrap/input/journal.
State/seal still have exactly four complete fixed CT86 segments: CT82 provenance,
CT58 execution/authority, parent CT43 and wrapper bootstrap/history/claims plus CT87
inputs. Each retains100000 occurrences/depth48/string262144; structural ceiling400000,
one shared8-MiB encoded state budget plus another8-MiB seal. Every duplicated occurrence
is charged. No dynamic segmentation, truncation, dropped proof or deduplication
benefit; bounds precede dependent copying/encoding. Original CT43 also keeps its own
16-event cap. Scope/capacity drift stops for an indexed replan.

The suite has26 unique methods plus an overlapping smoke subset. Real currentness/
authentication, normalized independent owner producers, broader tree/control profiles,
physical cleanup, durability, client observation and full Contract/Application are
not established by this finite entry.
