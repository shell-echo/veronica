# CT09 Capability identity and checkpoints

Unissued partial Contract candidate for F02.1/F02.2 under accepted r27. The finite
model validates Port/Profile identity, explicit compatibility, nongrant classification,
exact scope binding and separate discovery/resolution/dispatch checkpoint records.
It runs no registry, Provider, operation or transport attempt.

From the repository root with the already admitted local tools:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/capability_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/capability_v1/run.py tests
```

The isolated launcher verifies the complete accepted r27 package, pinned helpers
and admitted interpreter/package bytes before and after execution. No install,
network, credentials or Git database is required. A portable test copy retains r27,
identity_v1, lineage_v1, context_v1, capability_v1 and the complete admitted tools.

[Encoding](ENCODING.md) explains the closed candidate profile and explicit owner
oracle limits. [Plan](../../../../plans/CT09_CAPABILITY_IDENTITY_AND_CHECKPOINTS.md)
records scope, source pins, review and remaining work. Success validates only the
supplied fixture; it is never operation authorization, dispatch or platform Gate.
