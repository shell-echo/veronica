# Witness scenario and applicability candidate

CT46 encodes the F09.1 design boundary of accepted r27 member10 and
ADR-BP05-001-R1. It is an unissued finite Contract candidate, not an executable
Witness engine, a passing Witness result, a platform Gate or a full Contract.

The Scenario writer publishes immutable design revisions and revocations. The
Applicability writer replays a separate Scenario journal with a fresh exact
consumption receipt. Both retain their own CAS/idempotency history and publication
intent. Applicability consumes facts; it cannot change Scenario or source-domain
facts. An old mapping remains historical after revocation, expiry or input drift.
Only a new `consume` assessment can report present design applicability.

The Kernel profile preserves all eleven source table obligations and the four
required MCP/Skill scope cases. Every obligation has separate positive and
negative branch designs; durable recovery also has a fault branch. Expected
owner outcomes, absence of unauthorized effects, observation interfaces, immutable
fixture/source inputs, deterministic seeds/order, cleanup and limits are explicit.
Actual CT02 lineage validates two distinct BusinessApplications, same-Tenant peers,
and Tenant-shared versus Principal-private normalized synthetic integrations.
This does not assert protocol compatibility or grant access across those scopes.

The ordered applicability result always contains fifteen entries. A valid exact
subject, current Scenario, environment, accepted target declaration and mandatory
rule binding produce `required`; missing or stale inputs produce `unresolved`.
The accepted classification vocabulary includes `not-applicable`, but r27 grants
no exclusion for these fifteen mandatory Kernel entries. There is no caller
classification field. Exact zero public targets produce zero extension child rows;
a missing or unverified declaration produces an unknown child matrix, not an
inferred empty set. The public-target coverage obligation itself remains required.

Run with the admitted Apple Silicon macOS toolchain:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/witness_applicability_v1/run.py tests
/usr/bin/python3 -I -S -B spec/contract/candidates/witness_applicability_v1/run.py fixtures
```

The launcher verifies the accepted Blueprint tuple and existing pinned tool
admission; it neither downloads dependencies nor runs feasibility experiments.
For an identical-byte export without `.git`, pass the original admitted tool
root with `--tool-root`. Never copy the virtual environment.

See [encoding](ENCODING.md), [implementation plan](../../../../plans/CT46_WITNESS_SCENARIO_AND_APPLICABILITY.md)
and [source catalog](catalog.json). F09.2 must independently define execution
identity, real-implementation independence, individual branch verdicts and evidence.
Opaque branch/evaluator references here do not prove semantic adequacy or execution.
