# Current migration recovery bridge (CT62)

Unissued read-only finite composition of actual CT34 Provider convergence with
actual CT07 checkpoint/recovery validation. Select this entry point explicitly;
original CT07/CT34 and CT56 entry points retain their original bytes and premises.

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/recovery_bridge_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/recovery_bridge_v1/run.py tests
```

No-Git runs use `--tool-root` for the original separately admitted tool directory,
without copying its environment. Core fixture methods overlap the full test suite.
See [encoding](ENCODING.md), [trace](TRACE.md),
[plan](../../../../plans/CT62_CURRENT_MIGRATION_RECOVERY_BRIDGE.md) and
[review](../../../../plans/contract_foundation/CT62_REVIEW.md).
This is not a continuation engine, authenticated migration, durable runtime,
complete Contract, platform Gate or Application.
