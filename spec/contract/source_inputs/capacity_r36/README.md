# r36 Capacity admission and reservation composition

This finite model encodes BP04 Capacity authority. It performs atomic in-memory
multi-bucket admission with per-Tenant FIFO, then models attach/renew/expire/revoke/release,
protected use observations and reconciliation. It never issues a Lease,
FencingToken, Budget result, Provider success, completion or physical capacity
claim.

```sh
/usr/bin/python3 -I -S -B spec/contract/source_inputs/capacity_r36/run.py --suite all
```

Reservation history retains immutable predecessor identity/revision/canonical Digest;
readback returns independent copies. Current authorization is an explicit admission
input; missing/unknown inputs preserve a pending request. Lifecycle replay returns
historical results and never reattaches an already-bound execution. Expiry/revocation
retain units until a current protected release cut is supplied. Reconciliation
payload/idempotency conflicts do not edit reservations or bucket usage.

The 26 focused cases cover these finite relations. Status strings, refs, use
observations and clearance are synthetic protected premises, not authenticated
source/current proofs. Calls are serial: distributed CAS, durable storage, clocks,
physical resource clearance, runtime/Gate and complete C2/C3 remain unproven.

Every lifecycle action requires an explicit current authorization input. Admission denials replay unchanged. Blocked buckets prevent attach/renew; reservation refs encode request identity and revision without path ambiguity.
