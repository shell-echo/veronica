# Data classification and handling — unissued partial candidate

CT22 implements accepted r27 F05.1 in a bounded offline oracle. The indexed
[plan](../../../../plans/CT22_DATA_CLASSIFICATION_AND_HANDLING.md) locks member06
and ADR-BP03R2-001-R1. This is a finite Contract artifact, not a complete Contract,
Application, platform Gate or production data protection system.

Classification owns current immutable decisions over exact data identity, owner,
lineage, source, representation, provenance and complete protected evidence.
DataClassRef tuples come from an accepted protected registry and never grant use.
Handling separately consumes the complete current classification sequence and
independent privacy/lifecycle/export/safety inputs for one exact operation context.
Negative successors do not restore an older positive decision.

The adapter gates actual CT15 authorization issuance with current allowed handling
and records an immutable exact binding. BP04 consumption validates that binding,
handling and every referenced classification/input, then invokes actual CT15
consumption and its independent grant/policy/predicate checks. A bare CT15 handling
predicate does not prove this composition. Classification and handling never
consume final authorization; neither issues the other's decisions.

Protected registry, policy, evidence, coverage and predicates are synthetic trusted
owner inputs. Their authentication/completeness and live classifier algorithms are
not implemented. The serial transaction oracle does not prove distributed atomicity,
durable execution, consent, deletion, export qualification or live data access.
All external grant flags stay false, including on a fixture-consumable result.

Use the already admitted native Apple Silicon tool environment:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/data_handling_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/data_handling_v1/run.py tests
```

The launcher verifies exact accepted r27 and locked tool bytes. It uses no network
or Git database. Detached exports pass `--tool-root` pointing to the real verified
tool directory, without copying its environment. See [ENCODING.md](ENCODING.md).
