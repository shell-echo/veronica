# CT37 vendor-neutral observability candidate

Unissued finite Contract candidate under accepted r27 member08 and
ADR-BP04-008-R1. It defines telemetry policy/profile succession, governed
correlation, guarded queue/export diagnostics and one-way TechnicalUsageEntry
projection. It does not implement an SDK, backend, transport or production gateway.

Run from the repository root using the separately admitted local tool environment:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/observability_v1/run.py tests
/usr/bin/python3 -I -S -B spec/contract/candidates/observability_v1/run.py fixtures
```

No-Git exports use the same commands with `--tool-root` pointing to the original
admitted `tools/contract` directory, before `tests` or `fixtures`. The launcher
checks the exact accepted Blueprint tuple and tool bytes before execution and
checks tool integrity again afterward. No environment is copied or installed.

[Encoding and limits](ENCODING.md) explains the protected input boundary and API.
[Implementation plan](../../../../plans/CT37_VENDOR_NEUTRAL_OBSERVABILITY.md)
records current phase and verification. Every grant flag is false; a successful
fixture or simulated export attempt is not permission, a delivery receipt, an
accounting fact or a platform Gate.
