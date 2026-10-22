# Execution one-use Workspace work admission

This private unissued profile consumes accepted
[r28](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0028/README.md),
members01/02/08/11 and ADR-BP01-010-R1 / ADR-BP04-010-R1. It inherits the original
CT06 Machine. Native restrictions and the new work admission share that instance,
WorkOrder authority key, candidate state and complete ordered local journal.
Original producers and their explicit input locks remain unchanged.

`Model(source, contract_inputs(), history=())` consumes exactly
`{sources, allocation_history, current, history}`: the original CT120 constructor
sources, complete BP04 three-event journal, activation current context, and
complete Context two-event pending/active journal. It actually restores CT120
and resolves its owned active current, then replays the original native Execution
prefix into this Machine. An output record or cached running cut cannot seed it.
Protected complete serial sources/current decisions remain fixture premises;
this does not authenticate a live globally latest BP01 source.

`admit({request, authorization}, fault=None)` binds the exact active reference,
complete immutable merge request and original native envelope Digest, recording
the request command Digest separately. Current WorkOrder/
Run refs and assigned ownership come from this same Machine. Actual can-work
plus running/no-wait/null-outcome, root-only, purpose and fork-cut predicates
apply. Later same-ownership running progress is valid with fresh refs; stale
refs, waiting/reduced/closed phases, restricted WorkOrder and resumed ownership2
cannot start new work. Originating, active-source and current execution refs
are retained separately.

A distinct protected current BP03 decision binds the full request, WorkOrder
key, source commitment, input locks and actual grant/accounting refs. Operation,
grant, accounting, handling, policy, credential, approval and sharing predicates
must independently be positive. This consumes a decision, not a new BP03 issuer.
Earlier active/native decisions or rehashed foreign bounds cannot substitute.

One candidate transaction records a unique assignment/operation admission,
outstanding ownership obligation, idempotency and unsent publication. Admission/
obligation records enter the same owned Execution history; no new AgentRun phase
or artificial phase revision is introduced. `execution_admitted=True` describes
this bounded fact; resource-use, dispatch, actual Workspace write, physical
execution/fence and end-to-end operation permission remain ungranted. BP04's
existing obligation is retained.

`apply(native_envelope, fault=None)` uses the actual inherited reducer. A new A
must advance native current; a B retains native denial/unresolved knowledge.
Restriction-first rejects admission. Admission-first allows request-suspend/stop
to reduce eligibility while retaining the exact obligation. The inherited native
candidate transition blocks confirm-suspend/run.close/wo.close while it remains
outstanding, despite old positive generic fencing/effects proofs. This finite
profile has no completion/reconciliation producer and cannot discard the slot.

Exact work/native retries are historical and add no journal entry. Work retries
return `fresh=False`, including after restrictions; they do not start another
operation. Another identity for the claimed assignment/operation, changed payload
or a native/work identity collision rejects. `history()` contains at most four
native entries and one admission entry, each `{type,event,result}`. Restoration
actually re-executes each event and checks the expected result; results never
seed state. A valid earlier prefix is a different cut, not global absence proof.

`current()`, `snapshot()`, `assignment()`, `admission()`, `outstanding()`,
`publication()`, `resolve(ref)`, `key()` and `source_basis()` return detached
owned views. Before/after-commit simulated faults preserve prestate or committed
facts, publications and obligations. Typed seals cover inherited and added state.
See [encoding](ENCODING.md) and the
[plan](../../../../plans/CT121_EXECUTION_WORK_ADMISSION.md).

Run with the original admitted offline tools:

```sh
tools/contract/.venv/bin/python -I -S -B spec/contract/candidates/workspace_work_v1/run.py tests
```

The launcher checks accepted r28, original r27/tool locks and exact producer/helper
bytes before/after. No dependency is added. Next BP04 must admit the exact Lease
use for this work admission/active/command. Actual protected merge consumption,
holder authentication, scoped fencing, obligation convergence and complete
suspension remain separate work. Repository tests are not production end-to-end,
durable concurrency, domain Contract issuance or a higher maturity result.
