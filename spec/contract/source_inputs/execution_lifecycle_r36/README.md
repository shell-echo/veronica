# r36 BP01 WorkOrder and AgentRun execution lifecycle

`execution_store.py` models one BP01 `Execution Authority` SQLite store bound to
a single `scope`, `authority`, `control_authority`, and `ExecutionLineage`
(`business_application`, `client_application`, `tenant`, `principal`).

- `WorkOrder` and `AgentRun` remain separate immutable-revision fact boundaries
  with durable `outbox` publication intents committed in the same SQLite
  transaction.
- `create_work_order` requires an `admitted` decision and `expected_previous=None`
  (expected-absent), and rejects cross-lineage inputs.
- `activate_run`, `spawn_child`, `apply_control` (`cancel`/`suspend`/`resume`),
  `settle_run`, and `close_work_order` enforce expected-current CAS, tree
  topology uniqueness, monotonic cancellation propagation (via durable
  `cancellation_requested` flags that survive `unresolved`, including
  `root -> WorkOrder` sync), ancestor-chain checks, and explicit `unresolved`
  handling when unknown effects exist.
- Bounded C3 phase mapping (against r36 `02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`
  lines 16–65 and 353–636): fixture `WorkOrder` phases `created`/`active`/`suspended`
  map to normative `open` sub-states, `cancelling`/`unresolved` to `closing`/unresolved
  convergence, and terminal phases to `closed`; fixture `AgentRun` `active` maps to
  normative `running`.
- Receipts keep `billing_settled`, `artifact_delivered`, `cleanup_completed`,
  and `operation_authorization_created` false.

From `spec/contract/source_inputs`, run the tests with default optimization:

```sh
python3 -B -m unittest execution_lifecycle_r36.test_execution_store
```

[CT571](../../../../plans/CT571_R36_EXECUTION_LIFECYCLE_AND_CONTROL.md)
