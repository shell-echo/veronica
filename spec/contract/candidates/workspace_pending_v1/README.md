# Initial Workspace writer pending assignment

This private unissued Contract fixture consumes accepted
[r28](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0028/README.md),
members01/02/08/11 and ADR-BP01-010-R1 / ADR-BP04-010-R1. It implements one
Context Authority pending proposal for a newly activated root Run. Pending
grants no active assignment, Lease, work/use admission or Workspace write.

`Model(sources, contract_inputs(), history=())` consumes exactly seven primitive
source segments: CT117 seed/fork and full claim/plan journal, CT06 WorkOrder
create/root activate, and a complete same-head CT07 merge envelope. The original
owners actually replay their producers. BP04 supplies its owned scope/planned
current; CT06 supplies actual WorkOrder/Run current, initial ownership1 and
activation revision2; CT07 validates the complete merge on a disposable fork
owner. This component changes only its own pending journal. It has no Workspace
head store or BP04/Execution state writer.

The finite Run profile is open WorkOrder, one running root, no children, first
ownership. Both native requests' actor strings equal the native Digest of the
exact Workspace actor ref. Full business/client/tenant/principal lineage and
criteria purpose must match, and the initial source cut is exactly the produced
fork's cut. CT06 does not store actor in its facts; this explicit correspondence
is required. It is a private input relation, not actor or process authentication.
Native activation's protected fencing predicate is checked by unchanged CT06;
it is not this Workspace's scoped Lease or physical fencing evidence.

The merge targets the actual fork head and full lineage, with the exact actor,
purpose, native source/identity/proof closure, contribution/result cuts and policy.
Its Workspace record/current sets match the fork owner's entire view. A genuine
native applied `merged` result is required on the disposable object. The pending
result explicitly reports `workspace_applied=False`; that counterfactual does not
write the source Workspace or authorize its execution.

`propose({request, authorization}, fault=None)` binds actual source refs, exact
planned predecessor, complete merge Digest, Resource/holder nomination and
required holder-authentication policy. Its distinct protected BP03 authorization
binds the whole command/key and all seven source Digests. No native predicate,
namespace authorization, caller receipt or config journal substitutes for it.
The stable assignment slot depends only on BP04's owned scoped key, not Run,
holder, command or idempotency. One transaction commits pending/current,
idempotency and unsent intent. Exact retry returns historical knowledge; a changed
payload or second proposal rejects. `current()`, `resolve(ref)`, `publication()`,
`history()` and `snapshot()` return detached owned knowledge. One-event full
restoration and pre/post-commit fault simulation retain the same boundary.

Complete protected source/assignment journals and independently current protected
authorizations are serial fixture premises. Hashes, current markers and process
objects do not authenticate them or prove global latestness. There is no
cross-owner atomic snapshot, physical Run attribution, issued Contract or platform
Gate. Descendant/advanced history, BP04 allocation/holder Binding, active
assignment, admission, real merge/fence and pause completion remain later work.

Run with the existing admitted offline tools:

```sh
tools/contract/.venv/bin/python -I -S -B spec/contract/candidates/workspace_pending_v1/run.py tests
```

The launcher verifies accepted r28, explicit native r27 locks, exact producer/
helper bytes and the original tool closure before/after execution. No dependency
is added. See [encoding](ENCODING.md) and the
[implementation plan](../../../../plans/CT118_PENDING_WORKSPACE_ASSIGNMENT.md).
