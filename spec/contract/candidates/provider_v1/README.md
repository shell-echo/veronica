# CT10 Provider references and lifecycle consumption

Unissued partial Contract candidate for F02.3 under accepted r27. It validates
normalized definition, external-service and binding identities; consumes explicit
synthetic BP02 lifecycle inputs; and composes with actual CT09 checkpoint checks.
It creates no configuration, activation, lease, dispatch or authorization.

Run with the already admitted local tools from the repository root:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/provider_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/provider_v1/run.py tests
```

The isolated launcher verifies accepted r27 and the complete admitted tool bytes
before and after execution. No install, network, credential or Git database is
needed. A no-Git copy keeps r27, identity_v1, lineage_v1, context_v1, capability_v1,
provider_v1 and the complete admitted tools, including their original cache bytes.

See [encoding and limits](ENCODING.md), the
[plan](../../../../plans/CT10_PROVIDER_REFERENCES_AND_LIFECYCLE_CONSUMPTION.md), and
[review](../../../../plans/contract_foundation/CT10_REVIEW.md). Success refers only
to supplied fixture conformance, never activation or a platform Gate.
