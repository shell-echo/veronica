# TF00 T2/T3 durable-runtime static candidate v1

This namespace freezes the preexecution candidate input for the combined T2/T3
route. It does not install or execute Temporal, create a database, open a
listener, start a worker or workflow, emit a RunRecord, or change either
hypothesis disposition.

## Candidate boundary

The mature family is `temporal-server`. The selected development topology is
Temporal CLI `1.9.1`, which embeds Temporal Server `1.32.0`, with a new
file-backed SQLite database and Temporal Python SDK `1.33.0`. The official
standalone Server Darwin arm64 archive is locked for provenance comparison but
is not the selected executable. The repository-owned
`python-state-machine-reference` is an exact, non-runnable comparison boundary
in `reference_boundary.py`; it is not a durable runtime and cannot satisfy the
mature-family pass rule.

`MIGRATION_FIXTURE.json` gives the T2 worker/workflow migration source and
target exact identities. Both implementations remain unauthored and are a
preexecution blocker; the file is a locked contract, not an executable fixture.

The CLI development server is suitable only for testing. Its source creates a
SQLite schema only when the selected database file does not exist. Official
documentation also states that file-backed SQLite schema upgrade is not
supported. Every later authorized invocation must therefore start from a new
database file. T2's migration fixture is limited to worker/workflow version
change and exportable Veronica-owned watermark continuity on the same locked
Server version. It cannot claim a Server or SQLite schema migration result.

## Compatibility blocker

The active host observation records Python `3.9.6`; Temporal Python SDK
`1.33.0` requires Python `>=3.10`. The static candidate is therefore
`preexecution-blocked`. A later acquisition plan must lock a task-local Python
interpreter and SDK wheel, or select and review a different compatible SDK.
Global Python changes and package installation are outside this package.
The empty GitHub repository-advisory observations are scoped to those public
API endpoints and do not claim complete vulnerability clearance.

## Authority and separation

Temporal workflow history, timers, task queues, callback state, runtime IDs and
metrics are observation-only. Veronica-owned lifecycle, Lease, generation,
fencing, cancellation, completion, delivery and usage facts remain the only
inputs that may decide a semantic outcome.

T2 and T3 share one candidate topology but have disjoint fixture IDs, run IDs,
task queues, observation schemas and reducer records. No T2 result can fill a
T3 field, and no Temporal observation can replace an absent Veronica-owned
fact. Each family requires three runs per hypothesis under the unchanged F1
reducer.

## Static verification

The only commands authorized by this package are offline checks:

```text
PYTHONDONTWRITEBYTECODE=1 python3 feasibility/tf00/t2_t3_durable_runtime_v1/verify_static_candidate.py --root .
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest feasibility.tf00.t2_t3_durable_runtime_v1.tests.test_static_candidate
```

These checks read repository files and evaluate in-memory projections. They do
not inspect credentials, import an SDK, allocate ports, create scratch state,
or execute a candidate.
