# BP04 use completion and unknown cleanup start

CT129 extends the unissued r28 finite serial reference profile. It inherits the actual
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

Use admitted Python with `-I -S -B` through `run.py tests` (all28 methods) or
`run.py cleanup` (the16 cleanup and affected original methods). Accepted r28, original r27,
source pins and admitted tools are checked before/after the child. This delivers
no live transport, physical holder authentication/fence acknowledgement, physical
cleanup/reconciliation/reuse, settlement Outbox dispatch/recovery, original Context-Outbox atomicity,
durable concurrency, global latestness, complete pause or higher maturity.
See [encoding](ENCODING.md) and [plan](../../../../plans/CT129_WORKSPACE_CLEANUP_START.md).
