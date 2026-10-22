# Workspace active assignment

This private unissued profile consumes accepted
[r28](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0028/README.md),
members01/02/08/11 and ADR-BP01-010-R1 / ADR-BP04-010-R1. It inherits the existing
CT118 Context assignment Model. The same instance owns assignment/current,
idempotency, complete Context journal and publication; no second assignment writer
or BP04 lifecycle registry is introduced. Original producers remain byte-unchanged.

`Model(sources, allocation_history, current, contract_inputs(), history)` consumes
the original seven pending sources, complete three-event BP04 claim/plan/allocate
journal and full one/two-event Context pending/active journal. `current` is exactly
`{execution:[tail0..4], workspace:[merge-tail0..1], read:full-native-read}`. These
tails complete the original producers at a protected serial cut; they do not
prove global latestness. Current cut eligibility is checked at `activate`, so a
failed current-source check preserves the already produced pending/allocations.

`activate({request, authorization}, fault=None)` reconstructs the actual CT119
owner and resolves its current allocation, positive Lease and issued holder
Binding for this exact pending/key. It checks immutable bounds/full merge,
planned source, Resource/holder/policy and matching generation/token/Binding.
Caller records, positive receipts or independent config journals cannot select
these sources. No future active hash is needed by BP04.

Activation independently reconstructs CT07 Workspace, applies at most one real
same-target merge source event, and actually validates a complete fresh native
read with the entire owned Workspace record/current view. The actual head must
still equal the pending expected head. A valid read of a genuinely changed head
rejects active; no source Workspace or assigned merge is written here.

CT06 is replayed from real create/activate plus the supplied root-only current
tail. Every request keeps the exact actor and ordered full lineage. Actual
can-work plus explicit running/no-wait/null-outcome, same ownership, purpose and
fork-cut conditions apply. A running progress revision3 with ownership1 may
activate an assignment originated at revision2. Waiting/reduced/closed phases,
restricted WorkOrder, a resumed ownership2 or a changed cut cannot. This is a
finite single-root profile, not generic tree eligibility or physical attribution.

A distinct protected current BP03 active decision binds the full command/key and
all original/allocation/current source commitments. Earlier pending/allocation/
holder/native decisions cannot substitute. It authorizes this Context transition,
not later work, resource use or the actual merge. Protected complete sources and
independently current decisions are fixture premises, not live authentication or
a cross-owner atomic/global snapshot.

One staged Context transaction advances the same assignment identity to active
generation/ref revision2 with previous pending, immutable bounds/merge/cuts,
exact allocation/Lease/Binding, actual current execution refs/read provenance,
idempotency and unsent publication. Technical lease_allocated/holder_bound and
prospective writer_assigned/active_assignment are true; operation authorization,
work/use admission, Workspace write, physical writer/fence, global currentness
and maturity remain false. BP04's source obligation stays recorded; neither
failed nor successful local activation silently reconciles another owner.

`current()`, `resolve(ref)`, `history()`, `publication()` and `snapshot()` return
detached owned knowledge, including historical pending. `activation_basis()`
commits all bounded sources. Exact active and pending retries return historical
knowledge without another revision/intent or fresh entitlement. Full Context
restoration, same-key competition and pre/post-commit simulated faults preserve
that boundary. See [encoding](ENCODING.md) and the
[implementation plan](../../../../plans/CT120_WORKSPACE_ACTIVE_ASSIGNMENT.md).

Run with the existing admitted offline tools:

```sh
tools/contract/.venv/bin/python -I -S -B spec/contract/candidates/workspace_active_v1/run.py tests
```

The launcher checks accepted r28, unchanged native r27 locks, exact producer/helper
bytes and the original tool closure before/after execution. No dependency is
added. Next Execution Authority work admission, BP04 use admission and actual
mutation/fence enforcement remain separate ordered work; active alone cannot
start a protected operation or complete suspension.
