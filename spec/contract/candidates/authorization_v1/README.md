# Reduction-only grants and operation authorization

CT15 implements F03.2 from accepted r27 as an **unissued partial Contract
candidate**. It creates immutable WorkOrder and root/child AgentRun capability
grants from exact CT14 commercial snapshots, and `authorized`, `denied` or
`unresolved` OperationAuthorizationDecision records for exact operations.

Every grant/operation dimension is explicit and reduction-only. A current
consumer check revalidates the entire ancestor chain, commercial inputs,
execution topology, policy and exact predicates. Historical positive decisions,
capability eligibility, content, observations and transport success never replace
current operation authorization. The oracle does not dispatch or create effects.

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/authorization_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/authorization_v1/run.py tests
```

The offline launcher verifies the complete accepted r27 package and admitted tool
bytes before execution and rechecks tool bytes afterward. It reuses pinned CT14,
CT07, CT02 and CT01 primitives, with no new package, network or service.

CT14's additive optional source `authorization_boundary` is included in the
original source Digest and verified projection. Earlier CT14 source shapes retain
admission behavior; missing operation limits cannot produce a CT15 grant.
Every grant/successor/revocation policy must explicitly require neither Approval
nor Credential; required or unknown modes reject those mutations. Required or
unknown operation requirements remain unresolved pending their full owner
semantics. Ancestor checks preserve this boundary. Synthetic current/use/evidence inputs are not real
issuer authentication, durable reservation or production permission.

See [encoding and limits](ENCODING.md), [plan](../../../../plans/CT15_GRANT_CONTRACTION_AND_OPERATION_AUTHORIZATION.md),
[review](../../../../plans/contract_foundation/CT15_REVIEW.md) and [tool admission](../../../../tools/contract/README.md).

CT16 adds an optional exact approval-reservation reference and a default-denying
internal owner check for its atomic composition. Standalone CT15 still rejects
required Approval or any supplied approval ref; a ref is never a Boolean override.
See the [CT16 composition](../approval_v1/README.md) for its separate finite profile.

CT17 adds an optional exact Credential intent with separate default-denying issuance
and consumption checks. Standalone CT15 cannot authorize required Credential use or
a supplied intent. The [CT17 composition](../credential_v1/README.md) checks current
intent before authorization and current grant/reservation before material consumption.
