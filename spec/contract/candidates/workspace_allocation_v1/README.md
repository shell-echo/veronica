# Workspace pending allocation and holder Binding

This private unissued Contract profile consumes accepted
[r28](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0028/README.md),
members01/02/08/11 and ADR-BP01-010-R1 / ADR-BP04-010-R1. It extends the existing
BP04 scope Model by inheritance: a single instance owns namespace, lifecycle/current,
claims and full journal. Original claim/plan producers are reused, not copied;
allocation advances the same lifecycle identity. The unchanged preceding profile
is not an additional live authority. No independent config journal selects this key.

`Model(sources, pending_history, contract_inputs(), history=None)` requires the
exact seven CT118 primitive source segments and its complete one-event pending
journal. It reconstructs actual CT118 pending/current and the same BP04 claim/plan
prefix. `history=None` uses that two-event BP04 prefix; explicit history must be
the full two/three-event journal and can come directly from `history()`. Output
records, partial histories and supplied head caches cannot replace the producers.

`allocate({request, authorization, holder_authorization}, fault=None)` requires
the exact pending ref, scope, planned predecessor, Resource, nominated holder and
required holder policy. The independently protected current BP03 allocation
authorization binds the whole command/key and all eight raw source/event Digests.
A separate protected BP03 holder decision binds the same command/source, complete
pending bounds and a governed credential under that exact policy. Native merge,
pending or scope authorization cannot replace either. Governed holder/policy and
credential revisions are positive. These are serial fixture premises, not live
authentication or physical Run attribution.

One staged BP04 transaction commits a generation-two allocated lifecycle successor
(same record identity, revision2, previous planned), initial positive Lease
(generation1/token1), technical holder Binding, idempotency and unsent intent.
Binding references the pending/planned source; Lease references that Binding and
complete immutable pending bounds/merge; allocation references both. This graph
does not depend on a future active assignment. The Binding relates the governed
holder and credential to the exact Run ownership/Resource/Workspace scope. It
neither transfers Context fact writing nor proves which process executed the Run.

`current()` remains namespace current; `lifecycle_current()` advances to allocated.
`lease()`, `holder_binding()`, `publication()`, `history()`, `snapshot()` and
`resolve(ref)` return detached owned knowledge; historical scope/planned records
remain resolvable. `allocation_basis()` returns eight source commitments;
inherited `source_basis()` retains its original seed/fork meaning. Exact replay
validates current protected inputs and returns historical knowledge without a new
Lease/Binding/intent. Changed commands and competing allocation reject at the same
key. Before/after-commit fault simulation preserves absence/committed obligation.

Only technical `lease_allocated` and `holder_bound` become true. Active assignment,
writer role, operation/work/use admission, Workspace mutation, physical writer/
fence, global currentness and maturity remain false. The allocation retains an
explicit orphan obligation until Context activation or later BP04 reconciliation;
a failed activation cannot undo it. This component does not execute activation,
renewal, drain/revoke/reuse, protected endpoint authentication or physical fencing.

Complete protected source/journals and independently current BP03 decisions are
explicit premises. Hashes and process objects do not authenticate owning sources
or establish a cross-owner atomic/global latest snapshot. Later Context activation
must consume this exact allocation/Lease/Binding and recheck assignment/Workspace
and current Run eligibility/ownership; fresh admissions and actual effect-boundary
enforcement remain separately ordered work.

Run using the original admitted offline tools:

```sh
tools/contract/.venv/bin/python -I -S -B spec/contract/candidates/workspace_allocation_v1/run.py tests
```

The launcher verifies accepted r28, unchanged native r27 inputs, exact producer/
helper bytes and original tool closure before/after execution. No dependency is
added. See [encoding](ENCODING.md) and the
[implementation plan](../../../../plans/CT119_WORKSPACE_PENDING_ALLOCATION.md).
