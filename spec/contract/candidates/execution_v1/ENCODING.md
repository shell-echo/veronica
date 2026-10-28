# CT06 detached execution encoding

## Authority and input closure

The selected r27 package, external tuple and exact implementation pins are in
[the plan](../../../../plans/CT06_EXECUTION_STATE_MACHINE.md). The launcher verifies
all accepted package members before the checker loads domain inputs. `catalog.json`
is an exact member-02 projection, never architecture authority. The five WorkOrder
and thirteen AgentRun row names are checked against the source. Prior candidates
remain immutable; their parser/loader utilities are reused only as implementation.

Schema IDs, predicate role names, `permit/refuse/unknown` and `ct06-detached-traces-v1`
are local fixture encodings, not issued domain types or a public protocol. Digest tokens have exactly 71 ASCII characters; decimal tokens reject whitespace
and non-digits. All JSON objects are closed, parsing is strict and schema references resolve offline. Numbers
that represent generations/control sequences are decimal strings, bounded here to
20 digits for fixture resources. Consumed and generated reference identity/revision bindings are immutable across
applications and are committed with the applied candidate; any Digest rebind is
rejected before recording a disposition. Malformed inputs are not denied transition
facts and do not consume an application identity. State is constructed only from an empty machine
through valid requests; caller-supplied arbitrary historical snapshots are not loaded.

## Exact reference and oracle bindings

A fixture reference has `kind`, `id`, `revision` and a lower-case SHA-256 Digest.
Execution revisions hash their full JCS payload, including fact, predecessor, causal
decision, inputs, application identity and publication identity. Criteria, fixture
decisions and predicate records also check their body Digests. External grant,
accounting, cut, fencing and result references are exact opaque fixture inputs;
their actual resolvers and full domain payloads are outside this slice. Predicate
records explicitly assert their resolution/currentness and bind the entire request.
This does not establish trust in a caller who can author the oracle.

A request binds workorder/run/peer, four-part fixture lineage, actor, optional exact
control authority/sequence, expected current cut, operation-specific data, requested
atomic result phases and application/idempotency identity. Fixture decisions bind
that request Digest and the exact ordered predicate references. Missing, duplicate,
wrong-issuer, stale, mismatched or unknown required inputs do not apply successors.
Predicate issuers follow the Blueprint owners: BP03 admission/authorization/control/
handling/grant/accounting, BP02 capability, BP04 resource/fencing/effects/cleanup/
migration, and BP01 source/criteria/ownership/recovery meaning. These are assertions
from the fixture oracle, not a mechanism for accepting self-signed production facts.

Creation consumes admission with no invented second operation authorization.
Continuation requires current authorization and the operation's own predicates.
Pause/cancel binds a control command or reduction-only intervention; protective
narrowing consumes BP01's governed evidence. State-only convergence requires lawful
handling and current source evidence, not renewed permission to do business work.
The absence of actual effects is essential: an emitted durable intent grants none.

## Reference transaction and state meaning

All successful model updates use a detached candidate then replace the current
model state only after every comparison succeeds. The candidate includes all changed
revisions, current slots, immutable decision/disposition, identity and consumption
claims, and publication intents. Request phase sets must equal the complete actual
set, including both WorkOrder/root, parent/child or checkpoint-associated run changes.
No subset can be accepted. In-memory assembly is not a durability/crash guarantee.

A failed request records only its non-success disposition outside execution state;
there is no generation, consumed checkpoint, claimed identity or success publication.
The separate audit method records C over that exact application, immutable decision
and disposition, with its own stable order. Reusing an audit identity for a different
source conflicts even when the two denied result shapes are equal. C never changes B to A.
The fixture's complete tree cut is deliberately conservative scheduling; it is not
a new requirement that a runtime CAS include unrelated facts. Unknown real prior
commit knowledge must be resolved from its authoritative store; this model's internal
claim table is fully known and cannot certify an inaccessible external store.

Criteria are immutable fixture assertions bound to admitted purpose. Child roles
are prebound before spawn. In this finite profile a required role requires a
successful child result; optional child failures are visible but do not themselves
defeat that criterion. All children must nevertheless close. A failed required
child or an independently cancelled required child defeats this success criterion;
a child cancelled only by the same ancestor restriction does not create a separate
failure. A new cancellation has an explicitly absent cancellation source; propagation
binds the exact committed ancestor decision reference and retains that causal origin,
not the new child application identity. Wrong/uncommitted/non-ancestor sources reject.
Protective propagation applies the existing restriction under BP01; a new cancellation
still needs BP03 control or intervention authority. BP01's supplied failure/criteria predicates cover other declared local
criteria; they cannot turn missing effects/cleanup/results into success. This is not
a permanent closed vocabulary for all future completion rules.

Handoff binds the exact direct child, that child's prebound responsibility role,
application identity and new parent waiting generation. Its original waiting revision
is resolvable in immutable history; it is not a self-referential Digest field.
Only that child's current closed revision (which binds outcome/result) resolves the
wait, once. Checkpoint and resume preserve the original obligation; resume restores
waiting. A stopped/closed parent may abandon continuation without pretending the
wait or Artifact delivery succeeded. Ordinary waits require their own resolved input.

A checkpoint stores the exact suspending predecessor, cuts, retained wait and old
ownership/fencing. The suspended revision binds it; resume compares that exact
predecessor/checkpoint and claims one continuation. New BP01 ownership is separate
from BP04 fencing. A rebound Digest on the old fencing identity/revision is not fresh
fencing. Unknown effect knowledge remains represented by governed source cuts and
checkpoint obligations; neither resume nor timeout proves the effects absent.

## Limits and reproducibility

Trace data declares independent expected dispositions/phases/outcomes. The test
factory materializes synthetic references/current proofs from these trace requests;
it does not derive expected outcomes from the reducer. Negative tests mutate valid
positive envelopes and assert unchanged execution state. The same run works in a
no-Git export containing only r27, this candidate, pinned CT01/CT02 helpers and the
admitted tool input tree; old architecture packages are unnecessary.

Partial model validation does not complete Context/Workspace, BP03/BP04 schemas,
Contract composition/acceptance, live revocation/atomicity, runtime recovery,
platform qualification or production approval. Later complete Contract composition
must explicitly reconcile prior candidates' r26 bindings.
