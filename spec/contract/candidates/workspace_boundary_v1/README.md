# Protected Context merge reference boundary

This private unissued profile consumes accepted
[r28](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0028/README.md),
members01/02/08/11 and ADR-BP01-010-R1 / ADR-BP04-010-R1. It extends the real
[active Context owner](../workspace_active_v1/README.md) and runs the unchanged
[native Workspace reducer](../context_v1/README.md) on its own staged state.
[BP04 use](../workspace_use_v1/README.md) is a source, not a second Context writer.

`Model({source,history}, contract_inputs(), history=None)` actually reconstructs
CT122 with an issued use, restores its exact original active assignment into this
Context owner and rebuilds native seed/fork state. The outer source contains the
CT122 work source and complete BP04 history. Optional history is the full Context
pending/active prefix plus at most two fence installs and one consume OR revoke.
Receipts do not seed authority. Complete protected serial histories and independent
current BP03 decisions remain fixture premises, not global latestness or live
submitting endpoint authentication.

`install_fence(event, fault=None)` explicitly installs this reference boundary's
initial watermark from actual BP04 current. A later installation consumes at most
one real logical revoke tail under the same key; generation and Token must strictly
increase. Expected local fence, lifecycle/Lease/Binding/holder/Resource and whole
source tail are exact and independently authorized. No install means no merge.
A negative Lease and an installed fence are distinct. This local producer is not
a physical endpoint or multi-endpoint acknowledgement; physical_fenced stays false.

`consume(event, fault=None)` authenticates the protected normalized holder decision
against issued Binding/credential/policy/ownership, validates exact active/work/use,
full original native envelope and separate request Digest, current positive Lease,
generation/Token and installed local watermark. Ten BP03 mutation predicates and
five read predicates are independent. The actual native merged/applied outcome
atomically commits assignment consumed revision3, Workspace record/head, all
native identity/ref/replay knowledge, outer idempotency, causal completion knowledge
and unsent intent. It creates no new work/use permission. Work/use/orphan obligations
stay outstanding until their owners consume completion separately.

Fence and merge share this owner's staged transaction: fence-first rejects a
stale admitted use; merge-first remains committed after a negative fence. Before-
commit fault preserves all prestate; after-commit fault preserves consumed/head/
intent. `revoke(event, fault=None)` independently revokes active assignment at the
same Context CAS. Revoke-first blocks consumption; consumed cannot be rewritten
as revoked. Context revoke never implicitly revokes BP04 or installs a fence.

Exact replay requires current independent read authorization and returns
historical/fresh=False, even if mutation authorization now denies. It invokes no
new native mutation or fence and cannot refresh current/publication. Changed
command/identity, a second use or cross-operation collision rejects. Only this
profile's guarded consume can mutate its owned Workspace; old direct entries
retain their old semantics and are not claimed as physically protected.

`workspace()`, `facts()`, `resource()`, `fence()`, `current()`, `resolve(ref)`,
`publication()`, `history()` and `snapshot()` return detached knowledge.
`boundary_basis()` commits each raw source separately. Snapshot includes encoded
native implementation knowledge, which is not a new public platform fact.
`apply()` dispatches only consume/install/revoke. There is no unchecked native
apply method on this Context profile.

This is a serial in-memory reference model. No live write, physical holder/Run
process attribution, real credential verifier, multi-endpoint scoped fence ack,
durable concurrency, reuse, full competing Workspace writes, nonapplication
reconciliation, completion delivery, full pause or higher maturity is proved.
The exact merged envelope is immutable; original native CAS/nonmerged behavior
is checked separately rather than manufacturing an unfenced competing writer.

```sh
tools/contract/.venv/bin/python -I -S -B spec/contract/candidates/workspace_boundary_v1/run.py tests
```

The launcher verifies exact upstream inputs, accepted r28, unchanged native r27
and original admitted tool closure before/after. No dependency is added. See
[encoding](ENCODING.md) and [plan](../../../../plans/CT123_PROTECTED_CONTEXT_BOUNDARY.md).

Unchanged already reconstructed resource facts are reused only after typed seal
verification; a new BP04 tail is actually replayed. This cache adds no global
currentness/authentication claim and cannot advance or reset the watermark.
