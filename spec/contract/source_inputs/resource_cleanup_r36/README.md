# r36 BP04 Resource Cleanup, Release Proof, and Unknown-Blocks-Reuse Stores

This package models the two distinct BP04 authorities for scoped resource
cleanup defined in accepted r36 `08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`
lines 151–340, each with its own SQLite store, fact identity namespace, and
idempotency namespace:

- `ResourceLifecycleCleanupStore` (`BP04 Resource Lifecycle Authority`):
  negative cleanup lifecycle under one stable `resource_key`, separate local
  transactions for `CleanupExecutorBinding` and `CleanupExecutionAdmission`
  separated by distinct BP03 binding-creation vs final cleanup-effect
  authorizations, unique per-attempt admission claims, reconciliation
  (`succeeded`/`failed`/`unknown` requiring full endpoint coverage, fence
  acknowledgement, and no conflicting effects for `succeeded`), and
  `authorize_scope_reuse` (strictly blocked while `cleanup_unknown` or
  `orphan_obligation_open`).
- `CleanupDispatchStore` (`BP04 Dispatch Reliability Authority`): single
  pre-call `CleanupDispatchAttempt` claim starting in `possibly_dispatched`,
  exact idempotent replay without second dispatch, and observation recording
  where timeout/response_lost/transport_ack/endpoint_accepted never prove
  non-dispatch or physical cleanup completion.

All receipts and outbox publications keep `workspace_content_mutated`,
`positive_lease_created`, `business_work_created`,
`former_holder_authority_granted`, and `expected_absence_fabricated` false.

From `spec/contract/source_inputs`, run the tests with default optimization:

```sh
python3 -B -m unittest resource_cleanup_r36.test_cleanup_store
```

[CT573](../../../../plans/CT573_R36_RESOURCE_CLEANUP_AND_RELEASE_PROOF.md)
