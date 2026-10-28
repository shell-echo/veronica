# T7 observability feasibility result

Status: accepted standalone T7=pass; independent result review 0 blocker / 0 major / 0 minor. Runtime technical review closed at
0 blocker / 0 major / 0 minor after correction of five majors. One reviewed invocation is consumed;
no further runtime or acquisition is permitted by this package.

## Inputs and result

The experiment consumes accepted r24, frozen F1 comparison/reducer and the twelve fixture groups
through runtime/INPUTS.json. Runtime/SPEC.md defines the reviewed operational boundary. The exact
technical digest is `da0708abaf0dbb69a322bb568ff3cad97269cbc3d70d8eb43a02a57807ff1473`.
Official native otelcol-otlp 0.162.0 and separately pinned OTLP protocol v1.10.0 were used.
Source/license/security and publisher-HTTPS trust limitations remain in ../T7_DEPENDENCY_ASSESSMENT.md.

Raw records in runtime/ are immutable:

| Record | SHA-256 |
| --- | --- |
| START.json | 8021dac013f336b906d569617107108c64f0cc8edf1f6bf32efa672865c39b32 |
| OBSERVATION.json | 229893a88430ac5bd6a8f027bab1966b05b9cca522b073e2f564bfaceebdf392 |
| RESULT.json | d10019e5a7be1e689aabe6a22c32062ace042d5cc683030cd02e507992559c95 |

Three real Collector and three reference runs passed all twelve fixture groups each (72 total).
The three native runs each observed physical SIGKILL exit -9, 27,799 captured bytes and expected
HTTP 400/503/429 responses under injected backend failures. Seed 96 selected duplicate-delivery in
every run. Correlation, non-model operations, local intervals, sampling, redaction, no-export,
one-way usage, forged identity rejection and unavailable/malformed/reordered telemetry were checked
against immutable synthetic authority. This is a bounded fixture oracle, not a production platform.

Five actual sandbox denials passed. Native Collector TCP listener inspections found none; each run
used a private Unix receiver and a separate retained loopback capture sink. All 61 children (including
observers) were reaped. Output drained to EOF before sentinel scanning, with 47,643 log bytes hashed.
Peak observed owned child count was 2, aggregate RSS 79,282,176 bytes and runtime scratch 32,953,666
bytes; maximum observation gap was 0.207 seconds. These are observations, not hard RSS/CPU quotas.
Errors were empty. Both exact runtime scratch and admitted acquisition root were removed, capture
threads/sockets closed and endpoint reuse proved. Historical acquisition records remain unchanged.

## Validation, deviation and remaining risk

Twenty-four offline tests and dry preflight passed before the only invocation. After execution,
raw digests, exact run matrix, frozen F1 reduction, cleanup paths and authored text/diff checks are
verified without re-executing the consumed experiment. Independent result review passed; this result is accepted.

No architecture semantic deviation. Unix OTLP replaces the unsafe host TCP receiver filter and the
new digest-bound runtime specification replaces the old procedural controller, as already reviewed.
The dependency trust boundary does not claim cryptographic Sigstore verification or a reproducible
vendor build. Synthetic single-in-flight traffic does not establish production throughput, durable
telemetry delivery, PublicExtensionPort qualification, a platform Gate or Blueprint freeze.
SIGKILL of the outer controller/host failure remains a manual residue-recovery limit. No such residue
was observed in this invocation. T6 and BP05 remain separate obligations.
