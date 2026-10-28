# Approval use and reduction-only control

CT16 implements accepted r27 F03.3 as an **unissued partial Contract candidate**.
Approval requests, protected approver responses, decisions, grants, reservations,
consumed/released successors, safety decisions and BP01 control inputs remain
separate facts. An approved response or grant never supplies final authorization.

The integrated model reuses the actual CT15 grant/operation/predicate checks.
One staged transaction publishes the exact authorized decision and the consumed
approval successor together. Denied/unresolved authorization does not consume;
an explicit release is permitted only before an authorized decision committed.
Dispatch failure, timeout, unknown effects, Audit and retries cannot restore use.

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/approval_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/approval_v1/run.py tests
```

The isolated offline launcher checks the complete accepted r27 package, exact
reused CT15/schema bytes and admitted tools; tool bytes are rechecked afterward.
No additional package, service, network or feasibility experiment is used.

The finite model uses protected synthetic current policy, approver, execution and
control inputs. Only authenticated same-Tenant principals are admitted here;
service-actor delegation requires a separate governed profile. BP01 applies actual
control; BP04 owns propagation. Credential use, live authentication, distributed
transactions and full Contract/Application conformance remain separate work.
All operational and maturity flags remain false, even when fixture checks succeed.

See [encoding and limits](ENCODING.md), [plan](../../../../plans/CT16_APPROVAL_USE_AND_REDUCTION_CONTROL.md),
[review](../../../../plans/contract_foundation/CT16_REVIEW.md) and [tool admission](../../../../tools/contract/README.md).

CT17 composes this model through separate default-denying Credential issuance and
consumption hooks. Standalone CT16 still rejects a Credential intent or requirement
and does not consume Approval for that failed authorization. See the
[Credential composition](../credential_v1/README.md) for current intent/grant/use checks.
