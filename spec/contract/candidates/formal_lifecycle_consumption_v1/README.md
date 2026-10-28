# Current formal admission and lifecycle consumption

An **unissued, finite Contract candidate**, selected explicitly by
`ct68.formal-lifecycle-v1`. It connects an actual CT67 formal admission and current
BP05 readers to CT39 Module installation/enabling/current use, then to package-based
CT40 configuration/activation. It does not change the original entry points.

One registered inert Module supplies one exact internal surface and zero public
Profiles/dependencies. CT40 binds the same internal surface; the empty public
target declaration does not exempt Kernel obligations or admit a service.
Installation, enabling, configuration and activation carry the **same actual
formal admission reference**. Independent BP03 and BP04 inputs remain necessary.

Use the already admitted Darwin arm64 environment through the isolated launcher:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/formal_lifecycle_consumption_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/formal_lifecycle_consumption_v1/run.py tests
```

An identical no-Git export uses `--tool-root` pointing to the original admitted
`tools/contract`, never a copied environment. The launcher verifies the full
accepted r27 package/trust tuple, unchanged source pins and existing tool closure.
No new dependency, download or feasibility experiment is introduced.

See [encoding](ENCODING.md), [traceability](TRACE.md) and the
[independent plan](../../../../plans/CT68_FORMAL_ADMISSION_LIFECYCLE_CONSUMPTION.md).
Protected source authentication/current completeness, BP03 enforcement and BP04
physical facts are premises. Fixtures simulate inert physical/Lease/capacity
outcomes; they do not install code, start a Provider, dispatch work, activate a
public target, issue a platform Gate/Contract, deploy or approve production.
