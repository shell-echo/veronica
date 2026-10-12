# CT40 Provider configuration and activation

Unissued finite F08.2 Contract artifact under accepted r27 member09 and
ADR-BP02R3-001-R1. [Encoding](ENCODING.md) specifies this bounded oracle;
[plan](../../../../plans/CT40_PROVIDER_CONFIGURATION_AND_ACTIVATION.md) records
scope and verification. This is neither an accepted complete Contract nor an
Application or live Provider adapter.

Provider Lifecycle Authority owns immutable configuration revisions and decisions,
normalized semantic instances and activation decisions. Actual CT10 Provider and
CT09 profile identity are reused. Package-based configuration consumes a pinned
CT39 Module transcript with a fresh successful consume; service-based configuration
needs independent integration admission. Configuration is separate from activation;
activation is separate from Dispatchability and final operation authorization.

All positive paths are exact synthetic restricted tests. Current owner predicates
are protected inputs, not arbitrary client claims. Formal positivity remains
unresolved because its required accepted Gate Contract does not exist. BP03 retains
Credential/security/data/final authorization; BP04 retains resources/capacity/Lease/
fencing/cleanup. Endpoint/transport and Credential references contain no payload or
released secret. No Provider, SDK, protocol, network call or resource is started.

Run in the existing admitted Darwin arm64 environment:

```
/usr/bin/python3 -I -S -B spec/contract/candidates/provider_lifecycle_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/provider_lifecycle_v1/run.py tests
```

An identical no-Git export uses `--tool-root` pointing to the original admitted
`tools/contract`. No environment copying, dependency update or feasibility rerun.
Synthetic tests do not establish live owner authentication/completeness, enforced
isolation, distributed concurrency, persistence, physical cleanup or production readiness.
