# r36 Credential grant/use composition

This private candidate encodes the accepted r36 Blueprint member04 Credential
boundary as a finite relation. It keeps Credential identity, revision, protected
reference, grant decision, grant, one-use reservation, release observation and
BP04 reconciliation distinct. It contains no secret material and never invokes a
resolver, secret store, Provider, network or external operation.

`Registry.decide` requires exact current authorization/approval/revocation inputs,
actor and product lineage, scope, WorkOrder/AgentRun/operation, Port/Profile,
Provider/Binding, CredentialRevision/Ref, purpose/resource/action/protocol/
direction, validity/current watermark, one-use, idempotency and payload Digest.
The Registry must be constructed with an externally supplied authority-allocation
claim map and grant-identity map; absent maps remain unresolved, and a shared map
rejects the same grant in another allocation or a second current grant for one
non-recycled identity. A granted result
creates only a synthetic grant checkpoint with `usable=False`; denied/unresolved,
stale, revoked, rotated, expired, conflicting or malformed inputs fail closed.

`reserve` binds the exact grant, operation, purpose, remaining-use watermark,
expected-current and idempotency. `resolve` requires the fixed protected-release
authority plus exact grant/operation/purpose/current binding, then records one of `consumed`, `released`
(failure proven before material release), or `unknown`. Unknown reservations are
quarantined until an exact BP04 reconciliation; they cannot be re-resolved by
retry or inference. Consumed use is never restored. Same-payload replay is
idempotent and changed payloads conflict. All results keep `material_released`
and `attempt_created` false because this is a finite relation model only.

Run the isolated local suite:

```sh
/usr/bin/python3 -I -S -B spec/contract/source_inputs/credential_r36/run.py --suite all
```

This proves only the bounded synthetic state relation. It does not prove real
issuer/key authentication, source/current/read legality, secret-store safety,
cross-process atomicity, physical durability, BP04 dispatch/fencing, runtime/Gate
or production readiness.

Existing allocation/grant claims without this instance's use history return unknown-grant-history; a new Registry cannot mint another unit from existing claims.
