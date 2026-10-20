# CT92 protected Workspace source relationship

`Model(parent, workspace, inputs, history)` reconstructs complete original CT83
bootstrap/history and constructs original CT07 WorkspaceModel from a complete
protected database. Parent must have no previous continuation event. There is
one fork, from an exact current source head with full business/client/tenant/
principal lineage equality. It must produce a real new native Workspace head;
a supplied initial head, conflicting fork or merge cannot qualify.

Outer events are workspace(fork envelope), parent(original source or authority
event), and continue(original CT83 event, native read envelope, binding). Each
fresh continue performs the actual native current-head read. Its actor is a
versioned private digest correspondence to the exact parent actor; purpose is the
original source profile purpose. This correspondence is not BP03 actor issuance.
The read must address the produced head, exact source cut and full lineage; no
native historical read replay is accepted as fresh. CT07 independently checks
its complete records, closure, identity cut, proof chain and current head.

`prepare(transition, read)` operates on a detached staged owner and returns the
private binding witness. Its commitments cover the complete supplied seed,
actual fork envelope/result, fresh read envelope, original CT83 result witness/
cut, exact waiting parent predecessor and full native request. `source_proof`
uses this witness and request digest to normalize only the existing BP01
source_cuts predicate identity. The caller reseals its original native decision;
the request, CT83 cut and wait_resolved proof are unchanged. Actual apply
recomputes the whole binding and proof before invoking original CT83/CT58/CT06.
These normalized Workspace/BP01 predicates remain protected inputs; no real
authorization service, latest-source registry or physical resource is supplied.

The complete native Workspace mutable state, including bindings, identity claims
and replay cache, is sealed alongside the complete CT83 source/authority state,
bootstrap and full outer event/result journal. Fixed five state segments share
8MiB, with original100000 occurrences/depth48/string262144 per segment and a
separate equally bounded seal; there is no dynamic partition/expansion discount.
Native CT83 three-segment and CT07 checks remain in force. Events stay2MiB,
64-event journal16MiB including charged bootstrap, with complete duplicates
counted. Nothing is truncated, omitted or flattened into a64KiB native document.

Atomic staging covers the fresh read, original parent transition and wrapper
journal. Before-commit failure changes neither owner. After-commit response loss
retains both; identical retries are explicitly historical, with no new mapping
or grant. Native B dispositions and adverse source/authority facts remain in the
original owner and complete outer journal, never producing a positive mapping.
Only an A native parent successor with exact predecessor/cut/decision and bound
source_cuts ref in its inputs produces the private historical relationship.

`resolve(bootstrap, cut, inputs)` accepts exactly parent/workspace/inputs/history,
reconstructs original producers and ordered continuation events, and resolves
only a uniquely applied A for that original cut. It accepts no existing model,
snapshot/seal, alternate checker, late witness or modified execution history.
All arguments, prepare/apply/snapshot/history/resolve outputs are detached.
The complete response uses the original strict JSON/JCS64KiB bound. Every grant
and current-observation flag is false. This material is private and cannot be
sent to a client without independent disclosure authorization.

Workspace is the only qualified source dimension here. Context, History,
Effects, Lease/fencing, provider/checkpoint/plan/step remain unknown, not absent;
null source_bundle/projection mean no such output was produced. An independent
future slice must obtain all owner relationships and define a compatible
versioned projection consumer; CT92 does not upgrade original CT08/61/90 or prove
full Run observation, result-use rights, Contract issuance, Gate or production.
