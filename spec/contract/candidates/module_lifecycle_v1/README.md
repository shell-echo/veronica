# CT39 Module lifecycle candidate

Unissued finite F08.1 Contract artifact under accepted r27 member09 and
ADR-BP02R3-001-R1. [Encoding](ENCODING.md) defines this bounded oracle;
[plan](../../../../plans/CT39_MODULE_LIFECYCLE.md) records scope and acceptance.
The catalog contains byte-checked authority excerpts. It creates no new public
Port/Profile, accepted Contract, Application, installer or platform Gate.

The Module Lifecycle Authority registers immutable definitions and inert package
versions, validates actual CT09 compound Port/Profile identity, and issues governed
installation/enable/disable/uninstall/upgrade/rollback decisions. BP03 admission
prerequisites and BP04 physical effects are separate protected inputs. Installation
requires both current purpose admission and an exact physical result; enabling
is another lifecycle predicate. Neither authorizes code execution or Provider use.
Unknown effects reserve the identity/location. Reconciliation can remove a reservation
only after current physical cleanup and retained-data disposition are proven.

The positive path is one synthetic restricted-test context with explicit fixture,
purpose, no network/processes/credentials, bounded inert files and resource-limit /
cleanup-owner references. A consumed positive admission asserts that the independent
Test Admission Authority verified its complete current requirements; this oracle
neither issues that admission nor authenticates its protected bridge. Formal installation and positive-use requests
remain unresolved because the applicable accepted Gate Contract is unavailable.
Package presence, verified bytes, signatures and historic trust cannot fill that gap.

Run with the already admitted Darwin arm64 environment:

```
/usr/bin/python3 -I -S -B spec/contract/candidates/module_lifecycle_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/module_lifecycle_v1/run.py tests
```

No dependency or tool change is needed. A no-Git export uses the identical command
with `--tool-root` pointing to the original admitted `tools/contract` directory.
No file payload is written or executed; no original feasibility invocation is rerun.
Tests are finite synthetic cases, not live BP03/BP04, installation, distributed
publication, durability, compatibility qualification or production evidence.
