# Resource lifecycle candidate (CT33)

Unissued finite F07.4 Contract candidate locked to accepted r27 member08 and
ADR-BP04-004-R1. The Resource Lifecycle owner issues exact-current decisions,
bounded Lease predicates and explicit cleanup/destruction reconciliation. Time,
Heartbeat, Provider observations and a usable session are not lifecycle authority.

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/resource_lifecycle_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/resource_lifecycle_v1/run.py tests
```

For no-Git validation, `--tool-root` selects the separately admitted tool root;
no environment is copied or dependency installed. See [encoding](ENCODING.md),
[plan](../../../../plans/CT33_RESOURCE_LIFECYCLE_LEASE_AND_TIME.md) and
[review](../../../../plans/contract_foundation/CT33_REVIEW.md).
This is a bounded in-memory reference oracle with actual CT32 consumption, not
physical allocation, destruction, production durability, full Contract or Application.
