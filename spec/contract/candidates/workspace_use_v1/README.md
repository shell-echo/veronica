# Workspace one-use Lease admission

This private unissued profile consumes accepted
[r28](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0028/README.md),
members01/02/08/11 and ADR-BP01-010-R1 / ADR-BP04-010-R1. It inherits the
[allocation owner](../workspace_allocation_v1/README.md); one BP04 instance owns
its namespace, lifecycle/current, Lease, Binding, claims, journal and publication.
It adds first use and one logical revoke, with no parallel issuer or config key.
The [work producer](../workspace_work_v1/README.md) remains unchanged.

`Model({source,history}, contract_inputs(), history=None)` actually restores the
complete CT121 source and mixed Execution journal, requiring one actual admitted
work and its outstanding obligation. It then restores that source's exact original
three-event BP04 prefix. Output receipts cannot seed state. The optional history
is the full BP04 journal, original three plus at most one use and one revoke.
Complete protected serial cuts and independent current BP03 decisions are fixture
premises; none proves global latestness or authenticated endpoint submission.

`admit(event, fault=None)` binds the exact work/active/full merge command and its
distinct original envelope and request Digests. It requires this owner's current
allocated lifecycle, positive Lease, issued holder Binding, generation, Token,
Resource, holder, scope, ownership and immutable bounds. Nine independently
positive BP03 predicates bind the whole command, selected key, source commitments,
input locks, credential and holder policy. Earlier work/allocation/holder approvals
cannot substitute. Already admitted Execution work remains in flight if a later
Execution restriction occurs; it is not a new work admission.

A single staged transaction commits the use, outstanding resource obligation,
idempotency and unsent publication. It does not renew/reissue Lease or Binding,
advance lifecycle, consume Context assignment or apply merge. The prior Execution
and BP04 orphan obligations remain. `resource_use_admitted` becomes true alongside
preceding technical/admission facts; operation authorization, actual Workspace
write, physical writer/fence, global currentness and maturity stay false.

`revoke(event, fault=None)` requires exact current lifecycle/Lease/Binding/
generation/Token/Resource/holder and a distinct current per-key BP03 revoke
approval. It advances the same lifecycle to revision3/generation3 and same Lease
to negative revision2/generation2/token2, retaining the original Binding as
historical attribution. It does not issue a new positive Binding or acknowledge
physical fencing. Revoke-first blocks use, including rewritten requests naming
the negative current; use-first retains outstanding use and Execution obligations.
These are local BP04 orders, not a cross-owner transaction or global clock.

Exact retries validate the protected authorization and return historical facts
with `fresh=False`; they never reset current/publication or start a second use.
A second claim, changed command or cross-operation identity rejects. Inherited
allocation replay remains historical. `current()` is still namespace current;
`lifecycle_current()` is the lifecycle head. `lease()`, `holder_binding()`,
`assignment()`, `work_admission()`, `execution_obligation()`, `use_admission()`,
`outstanding()`, `history()`, `publication()`, `snapshot()` and `resolve(ref)`
return detached knowledge, including old Lease revisions retained by claims.
`apply()` accepts only the two new operations. Fault simulation brackets the
single commit; restoration executes actual producers, never trusts cached results.

No renewal/drain/reuse/cleanup/completion producer, durable concurrency, physical
fence acknowledgement, actual effect or higher maturity is implemented. Next
Context consumption must bind active/work/use/command and the actual current
holder/fence boundary before atomically consuming assignment with merge. Separate
owners still need explicit obligation convergence.

```sh
tools/contract/.venv/bin/python -I -S -B spec/contract/candidates/workspace_use_v1/run.py tests
```

The launcher checks accepted r28, unchanged explicit native r27, exact upstream
and original offline tool closure before/after execution. No package is added.
See [encoding](ENCODING.md) and [plan](../../../../plans/CT122_BP04_LEASE_USE_ADMISSION.md).
