# CT90 complete original Run response encoding

`Model(execution, database, config, inputs, history=())` creates one original CT61
owner from the exact JSON-shaped original bootstrap plus complete history. It
never accepts a caller-owned model or a state-only restore. `inputs` binds this
entry and exact unchanged CT61/CT08 implementation bytes. Small fixed metadata
binds those inputs and the full original bootstrap commitment, with a separately
bounded seal. The original complete bootstrap/proofs/journals remain in CT61;
the commitment is not a replacement for them. Metadata and native integrity are
checked before public operations. Mutation, preview, history and consumer-value
operations delegate to that same original owner; no new transition/event/writer.
Every integrity check also compares the complete metadata shape with freshly
computed contract_inputs() and the original bootstrap commitment; synchronously
editing metadata and seal cannot replace that fixed binding.

The original CT08 replay still requires one exact source-bundle cut per native
Run revision and validates its complete referenced sources, lineage and fencing.
CT61 compares replayed CT06 state with its actual CT58 owner. Opaque/missing/
mismatched cuts fail before observation; no relabelling, inferred null content,
fallback or fabricated source mapping is provided. Only the original fixture's
explicit source-bundle inputs can declare Context/History/Workspace absent.

`view(run)` is protected construction assistance with the same meaning as CT61.
It does not publish or permit a read. `reconnect(envelope, run)` requires an exact
built-in string for the selected already-existing Run, rejecting subclasses or
callback-bearing labels before comparison. The envelope is exactly original CT61/
CT07, including current independent classification/privacy/lifecycle/export/
safety/interpretation/projection/reconciliation/handling/authorization predicates.
The original operation/purpose remains `reconnect`/`observe execution`; no wider
source operation or permission is introduced.

The adapter first retains the complete verified typed owner state and the precise
selected Run/delivery cut, then calls actual original CT61 reconnect, which calls
actual CT07. Every native predicate precedes even a publication/causal-source gap.
Afterward it rechecks native integrity, complete typed state, bootstrap binding
and cut. A valid source/authority/delivery change during the read is retained but
rejects the response. This serial model is not distributed snapshot evidence.

An observed response has version `ct90.full-run-observation.v1`, current projection
reference, governed snapshot reference, complete ordered event references, and a
database containing exactly their reachable original CT07 native records, in
original source order. Current references are restricted to that closure. Full
projection payloads preserve lineage, causal WorkOrder, phase, outcome, ownership,
predecessor, Context/History/Workspace, lease/fencing and checkpoint. Referenced
native source dependencies and prior projection chain remain complete. External
references retain their original meaning; they are not invented source rows.
No caller-provided extra row, predicate proof or source-bundle payload is returned.
Any reachable predicate, including a non-null historical Workspace.decision,
rejects the whole observed response with full-run-source-profile after the native
authorization/delivery check. No row is filtered to conceal an incomplete closure.
Decision=null Workspace remains supported; wider decision-proof disclosure is
excluded from this finite profile. Native gap responses still expose no sources.
This is complete original projected content, not every private CT06 fact field.
The causal WorkOrder may precede current WorkOrder; this is not a joint-tree read.

The public source-window cut repeats exactly the authorized projection, snapshot
and ordered event references. The literal format version is a fixed CT90 wrapper
tag, not a source-derived fact. Implementation/bootstrap commitments, selected
native Run refs, raw original CT61 delivery cut/receipt/watermark and complete
outer journal all remain private; even their extra commitments are excluded from
the selected-source response. Original CT61's private cut and full typed state
still participate in before/after checks. Predicate-ID cut commitments establish
currentness and do not authorize extra metadata disclosure. The public window
is not a new domain/Contract fact, permission producer or replacement proof.
Only `fixture_full_run_observation_current` may be true; other grant/application/
fresh-mutation flags remain false. A gap response has null sources/projection/
snapshot/events/database/cut and preserves its original explicit reason.

All original caps remain:64 events/16MiB outer history,4MiB complete segmented
event,8 predeclared slots,4096-byte publication payload, and native JSON/schema
limits. Metadata and its seal each use the original complete64KiB JSON primitive.
The whole response, including every repeated reference and all complete records,
passes the same original primitive/JCS64KiB bound before detached copying. An
over-cap response fails closed, without truncation, omission, deduplication
discount, new segmentation or original-budget increase. Public outputs and
historical mutation responses are detached. Restore replays full original inputs
and history. Real durability, source authenticity/currentness, concurrency, wider
profiles and result-use eligibility remain unproved protected premises or gaps.
