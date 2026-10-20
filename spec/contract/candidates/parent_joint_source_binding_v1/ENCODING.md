# Joint parent source encoding

## Construction and ownership

`Model(context, parent, workspace, inputs, history=())` accepts only full primitive
native construction inputs. Context has `source, assembly, history`; source has
`producer, consumer, inputs, history` and consumer has `governance, safety`.
Parent has `source, authority_source, inputs, history`; Workspace is a native CT07
database. Inputs must equal this candidate's exact contract_inputs(), committing
its runtime/launcher/pins and both unchanged CT95/CT92 input trees. No caller model,
seal, snapshot or validation callback can supply the original owners. Context must
already be issued and parent bootstrap must contain no existing continuation.

There is one native CT94 Context owner, one native CT07 Workspace owner and one
native CT83 parent owner. The latter retains the sole original CT58/CT06 execution
writer. Shared scope/raw actor/purpose and four lineage projections must agree;
the native identity graphs and distinct actor-ref encodings remain independently
validated. Context attempt is an opaque protected ref, not CT32 dispatch identity.

## Events, witness and original execution

Outer events are exactly one of:

- `context`: `kind, envelope`, only original CT94 source observations.
- `parent`: `kind, envelope`, only original CT83 source or authority observations.
- `workspace`: `kind, envelope`, one native fork from the current seed head.
- `continue`: `kind, transition, consume, read, binding`.

Transition is the original CT83 continuation, consume is the original CT94 fresh
consume envelope, and read is a new native authorized read of the produced fork
head. `prepare(transition, consume, read)` performs actual source decisions on
complete staged owners, returns a detached proposal and changes no live owner.
Apply repeats current source decisions, then requires the exact prepared witness.

Binding has `version, inputs, context, workspace, qualified`. Version is
`ct96.parent-joint-source.v1`; context is the exact CT95-pattern witness, including
its original input lock, eight full raw source commitments, actual causal consume
and result digests, current issued Context/History/attempt and original parent
request/predecessor/result witness/cut. Workspace is the CT92-pattern witness,
committing complete seed, fork event/result and fresh read plus governed head/cut,
lineage/actor/purpose and the same parent request/predecessor/result witness/cut.
Qualified requires both actual decisions. An unqualified Context yields no
Workspace witness and no Workspace or parent call, retaining native negative
knowledge. Workspace refusal or malformed input rejects the staged operation.

Only a qualified joint witness can generate this version's BP01 source_cuts
predicate, whose identity commits version, whole witness and exact predicate body.
It replaces exactly the original source_cuts proof. Original request, result cut,
Handoff wait proof, BP03 authorization and other predicates remain required.
Only original parent A plus exact committed successor predecessor/decision/inputs/
cut records a mapping. B/adverse knowledge remains native and creates no mapping.
Either old single-source proof, forged witness or changed source rejects.

## Journal, replay, faults and historical resolution

Kind-scoped bounded idempotency keys index full stored events. Exact replay returns
historical_replay with no native/source result or new mapping and all grants false;
changed payload rejects. All owners, caches, seals, bootstraps, journal and mapping
claims stage together. A before_commit fault leaves all unchanged; after_commit
response loss retains one committed outcome, and retry remains historical.

`resolve(bootstrap, cut, inputs)` accepts exactly `context, parent, workspace,
inputs, history`, replays every ordered event through native owners and requires
one exact committed mapping for the original result cut. Missing/reordered/changed/
duplicate history fails. Result is detached historical provenance, all grants
false, source_bundle/projection null, original_cut_namespace_compatible false and
unknown_execution_attempt_assignment true. Effects/leases/provider/
provider_checkpoint/plan/step remain unknown, with no absence inference.

## Complete bounds

The35 fixed complete state segments are CT94's9 native fields and9 seal fields,
CT83's3 view segments and3 seal segments,7 complete Context/parent bootstrap
segments,1 outer wrapper,1 Workspace state (all fields except immutable schema
mechanics),1 full Workspace seed and1 full fork event/result. Every repeat is
charged. Aggregate is16MiB, plus an equal-budget outer seal; each segment allows
100000 expanded nodes/depth48/string262144. Native limits remain independently
unchanged. Events are2MiB; journal64/16MiB includes complete bootstrap. Bounds
precede copying/JCS; no dynamic partitioning or selective authoritative cache.
These limits describe this private finite profile, not a general platform budget.
