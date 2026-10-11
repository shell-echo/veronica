# ReliabilityProfile finite candidate

CT38 / F07.9 is an **unissued partial Contract candidate**, under accepted r27
member08 and ADR-BP04-009-R1. It models one exact protected Capability/Profile/Binding
and Principal lineage. It does not execute measurements or prove platform reliability.

`Model` accepts a protected configuration, creates versioned profiles with exact
predecessor CAS, ingests protected immutable measurement/source cuts and issues its own
three-state candidate evaluation. `consume` rechecks the exact unique current positive
profile/evaluation/cut and full subject, policy, window and architecture/Contract inputs.
Missing/conflicting measurements give `unknown`; any definite missed target in otherwise
complete evidence gives `not_satisfied`. Unknown has no positive applicability.

Each profile includes workload/data/failure constraints, execution/resource classes,
region/failure domain, measurement window, availability definition, RTO/RPO, queue,
recovery/cleanup limits, capacity/operability obligations and required fixtures. Nine
obligation categories are mandatory; multiple exact obligations per category are allowed.
Each requirement has an immutable payload and exact definition/unit/threshold. The finite
minimum/maximum integer comparison is explicitly candidate-specific. It does not select
a universal availability formula, production RTO/RPO target or deployment promise.

All mutating commands belong to Reliability Profile Authority. `observe` only records
its consumption of protected source facts/recordings and measurement data; it neither
issues those source facts nor changes any source owner. Support records must be complete,
byte/Digest consistent and exactly match each measurement's target, window and value.
A complete successor retains every already-known measurement for the same exact profile;
conflicts cannot disappear by dropping records. No measurement-withdrawal/correction
protocol is modeled. Source trust, complete current cuts and truthful measurement values are explicit fixture
premises. Naming an issuer and hashing its payload are not authentication. Configuration
references are protected current projections; this slice does not implement upstream
BP02 identity/lifecycle resolvers or full BP04 instrumentation/gateway composition.

The model is a bounded single-process oracle (64 commands, 512 facts, 16 requirements,
32 measurements per cut). Crash hooks stage a local deepcopy; they do not prove database
or distributed durability. No telemetry-only support, private workflow history, TF00
report, model/task quality, Artifact correctness, business cost, product evaluation,
Gate, deployment or production grant is admitted. No live dependencies or effects.

Use the admitted environment via host Python isolation, from the repository root:

```
/usr/bin/python3 -I -S -B spec/contract/candidates/reliability_v1/run.py tests
/usr/bin/python3 -I -S -B spec/contract/candidates/reliability_v1/run.py fixtures
```

The launcher validates the accepted r27 tuple and pinned tool/helper bytes. An exported
source tree without `.git` uses the original admitted environment with `--tool-root`;
it does not copy or mix environments. See [encoding](ENCODING.md), [plan](../../../../plans/CT38_RELIABILITY_PROFILE.md)
and the [current repository status](../../../../STATUS.md).
