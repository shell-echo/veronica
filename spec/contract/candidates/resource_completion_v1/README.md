# BP04 completion, cleanup Binding and separate execution admission

CT135 consumes accepted r29 for the technical Binding and separate cleanup admission, retaining
the exact r28/r27 upstream component locks. This unissued finite serial candidate
inherits the actual
CT122 Resource owner, stable Workspace resource key, lifecycle, Lease, holder
Binding, use admission and use obligation. Complete protected CT126 raw Context
and Inbox history is reconstructed. Only the Resource-route attempt can settle
that exact admitted use. CT127 source/record checks and the native guard checks
are reused; generic consume is never executed.

`Model(source, contract_inputs(), history=())` accepts the same complete raw Inbox
source as CT127. `settle(event, read)` atomically writes completed obligation2,
its existing current slot, final receipt, source watermark, idempotency knowledge
and unsent publication intent. `use_status()` exposes current; `outstanding()`
becomes None. Original use/obligation1 and foreign facts remain resolvable.
`resource()` and `orphan_obligation()` expose the independently retained lifecycle
and cleanup/reconciliation obligation. No cleanup or absence follows from completion.

Current lifecycle/Lease/Binding/generation/token and original ownership are bound.
Settlement after logical revoke converges an already admitted effect, without new
eligibility. `apply`/`revoke` preserve the original revoke reducer; a later revoke
cannot undo completion. `history()` is the ordered successor tail; `use_history()`
retains the complete original prefix/revoke history. Raw recovery rejects changed
outcomes, duplicate and reordered commits. Detached public values and typed seals
protect state; retries require current independent read authority.

After original revoke and actual use settlement, `cleanup(event, read)` commits
one unknown cleanup attempt, same-identity lifecycle/negative Lease successors,
pending reconciliation obligation, idempotency and unsent intent together. Exact
current resource/holder/ownership/full command and independent BP03 command/read
records are required. The holder Binding and completed use remain unchanged;
orphan remains outstanding. No external cleanup occurs. A second attempt, success
assertion or reuse is refused. `cleanup_status()` returns detached committed facts.
Historical retry requires fresh current read permission and cannot repeat an effect.

Use admitted Python with `-I -S -B` through `run.py tests` (all54 methods),
`run.py cleanup` (the16 earlier cleanup/affected methods) or `run.py reconciliation`
(the15 observation/reconciliation and affected original methods), or
`run.py dispatch_basis` (the7 dispatch-basis and affected knowledge methods), or
`run.py binding` (the16 earlier Binding/affected methods), or `run.py admission`
(10 selected methods:6 new plus4 affected original Binding methods). Accepted r29/r28, original r27,
source pins and admitted tools are checked before/after the child. This delivers
no live transport, physical holder authentication/fence acknowledgement, physical
cleanup/succeeded-reconciliation/reuse, settlement Outbox dispatch/recovery, original Context-Outbox atomicity,
durable concurrency, global latestness, complete pause or higher maturity.
See [encoding](ENCODING.md) and [plan](../../../../plans/CT134_CLEANUP_EXECUTOR_BINDING.md).


`observe_cleanup(event, read)` consumes an exact immutable runtime observation plus
an independent protected BP03 source/handling assertion. The source assertions are
explicit fixture input premises; this does not implement a physical producer or
process authentication. At most2 source/sequence identities and all3 observation
outcomes are retained, including conflict and late success. They do not change
lifecycle or establish cleanup completion. `reconcile_cleanup(event, read)` issues
one owner successor over the complete ordered cut, choosing unknown or failed only
when every observation says failed. Orphan remains outstanding and reuse denied.
`cleanup_status()` is the immutable original start result; `cleanup_knowledge()`
separately exposes current owner/cut/resolution and conservative effective outcome.
Late evidence makes an earlier resolution cut insufficient and effective outcome
unknown, without rewriting the old decision. No succeeded resolution is supported.

cut_unreconciled reports cut coverage only; a covered unknown/failed cut still has
an outstanding obligation. Cross-ID duplicate observations reject without claiming
the rejected identity; only an accepted command permanently binds its identity.


`cleanup_dispatch_basis(read_authorization)` derives a detached, exact-current
preparation basis under a fresh independent BP03 read decision for the fixed query
from `cleanup_dispatch_read_payload()`. It includes the full committed cleanup
command/start, authoritative key/namespace/Workspace, original attempt fence,
actual current lifecycle/Lease/holder Binding, completed use and retained cleanup
knowledge/obligation. Late evidence or reconciliation invalidates an old read
permission; the original command/attempt remains immutable. No state, identity,
publication or journal is written. The content Digest describes bytes only.

This basis is not an executable command or dispatch admission: dispatch_allowed
and every grant are false. The physical cleanup executor and authenticated result
producer are absent. Protected source/currentness assertions remain fixture
premises; endpoint authentication, possible-dispatch recording, effect/fence
ordering and crash/replay convergence remain prerequisites for actual dispatch.

## Separately committed technical executor Binding

`cleanup_binding_proposal(selection, read)` derives an exact detached proposal from
the existing committed cleanup basis, under the independent fixed-query read
payload from `cleanup_binding_proposal_read_payload(selection)`. Selection has
exact actor/endpoint/authentication/authority/policy refs and all five mandatory
governed route refs: Capability Port/Profile, applicability, eligibility, Provider
Binding and configuration. Missing/inapplicable/private-route substitutes reject.
The owner supplies key/Workspace, original full cleanup command/attempt, allocation/
holder/ownership provenance, current negative Lease/fence and observation cut.

`bind_cleanup_executor(event, read, fault=None)` consumes that exact proposal with
independent current BP03 binding-creation command authorization/read plus separate
BP03 identity/source and BP02 route assertions. `cleanup_binding_source_payload`
describes their expected protected fixture payloads; it is not an issuer. Actual
BP03 cleanup actor authentication/authorization and BP02 current cleanup routing
producers are still absent. Positive serial tests assume these protected premises,
and do not authenticate actors or endpoints by matching labels/hashes.

One BP04 local commit issues the immutable Binding, one attempt/idempotency claim,
replay event and unsent publication intent. No final effect authorization or
admission is created. Before-commit faults leave no fact/claim/intent; after-commit
response loss retains all. Only exact historical retry with fresh read is allowed;
another ID cannot create a second Binding. Cross-operation identity collisions and
changed full event/source bytes reject. Original holder Binding, current negative
Lease/lifecycle, completed use and orphan obligation remain unchanged.

`cleanup_executor_binding(read)` consumes the fixed-query read payload from
`cleanup_executor_binding_read_payload()`, returning None or the committed record
and `owner_cut_matches`. This Boolean compares only the exact modeled owner resource/
knowledge cut, not external BP03/BP02 currentness. Later knowledge/reconciliation
invalidates old reads and may make the original Binding stale; it never rewrites
the Binding or grants authority. All admission/dispatch/effect/reuse grants remain
false. Final effect authorization, separate admission, physical dispatch/endpoint
authentication/fence enforcement and orphan closure remain successor work.

## Separate cleanup execution admission

`admit_cleanup(event, read)` requires the actual previously committed technical
Binding and exact owner-derived proposal/current cut. Its closed request carries
operation/idempotency/binding/proposal and three independently protected final-stage
inputs: effect_authorization, identity_source and route_source. The final BP03
effect decision is purpose-bound to this exact issued Binding, action and full
proposal; neither binding-creation approval nor command/read approval substitutes.
`cleanup_admission_authority_payload(proposal, role)` only describes expected
protected fixture bytes; it never issues or authenticates BP03/BP02 facts.

The three new input kinds bind the current component/source, full proposal and
issued Binding. Identity and the complete governed route must be independently
re-evaluated at this later step. The private BP02 aggregate remains a conjunction
premise over independently verified respective owner payloads, authorization/current
heads and cross-ref bounds; issuer labels, current=true and digests prove none of
this. Actual cleanup BP03/BP02 producers are still absent.

One same-owner local commit writes an immutable execution admission, unique
attempt/idempotency claim, reference bindings, ordered tail and unsent intent.
`cleanup_admitted=true` describes the bounded retirement admission fact only;
dispatch/effect/fence/reuse and all generic work/use grants remain false. The
Binding, holder, negative Lease, completed use and orphan facts are preserved.
Another ID/config or changed event cannot issue again. Exact retry under a fresh
read returns historical knowledge, never a call or renewed current permission.

`cleanup_execution_admission_read_payload()` and `cleanup_execution_admission(read)`
provide a protected current read of None or the immutable record and owner_cut_matches.
Only BP04's owned cut is compared; external source/policy/route currentness is not
proved. All cleanup read payloads bind the admission claim, invalidating precommit
reads. Later observations/reconciliation can make the original admission cut stale,
without rewriting the fact or authorizing another attempt. Existing history/resolve
are in-process diagnostics, not physical access-control enforcement.

The successor tail now permits8 entries including one separate admission; native
history5, observation2/knowledge3 and all original raw byte/depth budgets remain.
Final effect authorization production, real source authentication/currentness,
Dispatch Reliability's separate possible-dispatch claim, endpoint acceptance and
physical fence/effect ordering remain open, as do orphan closure/reuse and complete
pause. This is an unissued serial reference candidate, not a physical qualification.
