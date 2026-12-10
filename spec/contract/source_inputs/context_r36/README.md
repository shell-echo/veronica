# `context_r36` (r36 B05 Context, HistoryCut & ParentJointBinding)

Normative r36 implementation of B05 (`context_v1`, `context_guard_v1`, `context_revision_issuance_v1`, `history_cut_issuance_v1`, `parent_context_binding_v1`, `parent_joint_source_binding_v1`, `parent_workspace_binding_v1`) under `BP01 Context Authority`.

## Authority Boundary & Invariants

- Single local SQLite store owned exclusively by `BP01 Context Authority` via `shared_store_r36.sqlite_tx` (zero raw SQLite `BEGIN`).
- Consumes protected B03 `ActionAuthorization` and B13 `DataHandlingDecision` proofs (`context_guard`), enforcing self-sealed digests and `lineage_ref == self._lineage.principal`.
- Atomically binds parent run, child run, committed `ContextRevision`, committed `HistoryCut`, and workspace assignment within the same `work_order_identity` and `lineage`.
- Never mutates Execution, Resource, or Workspace merge facts (`execution_mutated=False`, `resource_mutated=False`, `workspace_merged=False`, `read_policy_issued=False`, `billing_settled=False`).
