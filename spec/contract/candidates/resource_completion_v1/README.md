# BP04 completion, cleanup knowledge and conservative reconciliation

CT131 extends the unissued r28 finite serial reference profile. It inherits the actual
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

Use admitted Python with `-I -S -B` through `run.py tests` (all40 methods),
`run.py cleanup` (the16 earlier cleanup/affected methods) or `run.py reconciliation`
(the15 observation/reconciliation and affected original methods), or
`run.py dispatch_basis` (the7 dispatch-basis and affected knowledge methods). Accepted r28, original r27,
source pins and admitted tools are checked before/after the child. This delivers
no live transport, physical holder authentication/fence acknowledgement, physical
cleanup/succeeded-reconciliation/reuse, settlement Outbox dispatch/recovery, original Context-Outbox atomicity,
durable concurrency, global latestness, complete pause or higher maturity.
See [encoding](ENCODING.md) and [plan](../../../../plans/CT131_CLEANUP_DISPATCH_BASIS.md).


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
