# Workspace resource-use scope and planned predecessor

This is a private, unissued Contract fixture component for the accepted
[r28 architecture](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0028/README.md),
particularly members01/02/08/11 and ADR-BP01-010-R1 / ADR-BP04-010-R1. It implements
the BP04 namespace claim and initial planned lifecycle predecessor before a BP01
pending writer assignment can reference its selected resource-use key. It is not a public extension surface,
issued ContractRevision, deployed allocator or production authentication system.

The finite BP04 Resource Lifecycle model owns one initial scope mapping/current
slot, one initial `planned` lifecycle/current, request idempotency and unsent
publication intents. The stable key is
the fixed Context authority, exact native Workspace lineage, produced Workspace
identity and protected single-use merge boundary. Resource/configuration, holder,
Run, request, actor and purpose do not choose another namespace. A second mapping
contends on the same slot, including if it proposes another Resource or policy.

The unchanged native CT07 owner actually forks the selected Workspace, then
validates a fresh read with its entire native proof closure. Reconstruction runs
on disposable objects; this component does not write Workspace heads or issue a
CT33 Lease. Complete protected seed/fork inputs and the complete protected BP04
scope journal are premises of this serial fixture, not facts authenticated by
hashes or by calling an object an owner. Native currentness remains relative to
that supplied source; there is no global currentness or real absence proof.

A separate exact current BP03 authorization record for each claim or planning
command is also a protected fixture input. Its command/key/source binding, issuer,
current and allowed fields must all match; native read or claim authorization
cannot replace the distinct planning authorization. This
component validates that input but does not implement the BP03 issuer, signature,
external identity service or a revocation-delivery protocol.

`Model(producer, contract_inputs(), history=())` accepts exactly seed plus one
genuinely applied native fork. `claim(envelope)` commits one immutable scope
record/current, idempotency and `not-sent` publication together. `plan(envelope)`
consumes that exact owned scope reference, same Resource/policy/actor/purpose and
a fresh actual native read, then atomically commits one separate generation-one
planned lifecycle/current, idempotency and unsent intent. `current()` always
selects the namespace; `lifecycle_current()` selects the lifecycle decision.
`resolve(ref)` resolves either exact owned record. `key()` is an identity projection
without authority by itself. Exact replay is detached historical knowledge;
it creates no second event/publication. A changed payload or second initial
claim/plan rejects. Two-event list/tuple restoration recomputes the original source
and claim -> plan facts; a suffix/receipt is not restoration input. Faults before
commit preserve the previous state; faults after commit preserve the committed
fact and permit exact historical retry. The namespace claim's original intent
remains available through historical replay after the latest plan publication.

`pending_basis(scope_ref, lifecycle_ref)` reads the actual owned records/key and
exact planned predecessor. It rejects before planning and for unknown/wrong
references. It does not consume a caller-created receipt or select an independent
configuration journal. Namespace claim alone cannot supply lifecycle absence.
Planning uses expected absence at this protected owner's initial lifecycle slot;
the returned planned predecessor supplies a concrete reference for a later
pending proposal. Its null Lease does not prove external Resource/Lease absence.
There is no BP01 pending assignment producer in this component.

All grants remain false: no writer assignment, work/Lease-use admission, Lease
allocation/absence, Workspace write, physical writer/fence, completed suspension,
global-current or maturity assertion. The produced claim is Platform Governance.
Remap/revoke/reuse, pending/active assignment, actual execution ownership and
authenticated holder/physical enforcement remain separate later slices.

Run with the existing admitted offline tools:

```sh
tools/contract/.venv/bin/python -I -S -B spec/contract/candidates/workspace_resource_scope_v1/run.py tests
```

The launcher verifies accepted r28, the unchanged native r27 input, exact native
source bytes and the existing tool/runtime closure. No dependencies are added.
See [ENCODING](ENCODING.md) and the indexed
[implementation plan](../../../../plans/CT117_WORKSPACE_SCOPED_LIFECYCLE_PREDECESSOR.md).
