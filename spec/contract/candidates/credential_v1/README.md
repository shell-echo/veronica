# Credential grants and material release

CT17 encodes accepted r27 F03.4 as an **unissued partial Contract candidate**.
Credential identity/revision, protected reference, current revocation state,
operation authorization, CredentialGrantDecision, grant, reservation, release
attempt and result remain separate. The model contains no secret material and
never invokes a resolver, secret store, Provider, network or external operation.

The actual CT15/CT16 authorization and approval models are composed. A protected
Credential intent can be checked before operation authorization; it does not
grant material access. Only a current authorized decision can support a contracted
CredentialGrant. Consumption additionally requires that grant and an exact
available reservation. Successful authorized material release is the use producer;
reference issuance and operation authorization do not consume Credential use.

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/credential_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/credential_v1/run.py tests
```

The isolated offline launcher checks admitted tools before and after execution,
the entire accepted r27 package and exact reused source/schema bytes. No dependency
or new environment is introduced. Standalone CT15/CT16 still fail closed for
Credential requirements or a supplied Credential intent.

Unknown release stays unavailable until an exact protected BP04 reconciliation
input is consumed by the BP03 state machine. Retry, cache, timeout, historical
success and Audit cannot restore capacity or release material again. An already
consumed Approval use remains consumed even when later Credential issuance fails.

This finite profile admits synthetic authenticated principal actors, one positive
CredentialGrant per operation identity and protected BP02 operation-context
projections. It does not establish real authentication, complete Provider lifecycle
composition, distributed transactions, secret-store safety or production readiness.
Every operational/maturity output flag remains false.

See [encoding](ENCODING.md), [plan](../../../../plans/CT17_CREDENTIAL_GRANTS_AND_MATERIAL_RELEASE.md),
[review](../../../../plans/contract_foundation/CT17_REVIEW.md) and
[tool admission](../../../../tools/contract/README.md).
