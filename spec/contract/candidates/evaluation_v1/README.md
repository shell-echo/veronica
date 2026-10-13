# CT48 post-freeze Evaluation candidate

Finite unissued F09.3 Contract candidate, locked to accepted r27 member10 and
ADR-BP05-004-R1. See [encoding](ENCODING.md) and the indexed
[plan](../../../../plans/CT48_EVALUATION.md).

Profiles freeze exact deployment inputs and separate required metric groups before
execution intents. Immutable reports preserve every failed/unresolved run and retry;
conditional decisions require all metrics and current predicates. Only the named
ProductionReadinessGate boundary may consume them. No real assessment or Gate runs;
protected fixtures do not prove freeze, activation, deployment or production readiness.
Every higher maturity and permission flag remains false.

Use the admitted environment:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/evaluation_v1/run.py tests
/usr/bin/python3 -I -S -B spec/contract/candidates/evaluation_v1/run.py fixtures
```

For an exact no-Git export, pass `--tool-root` pointing to the separately admitted
original `tools/contract`. No old virtual environment, installation or download is used.
