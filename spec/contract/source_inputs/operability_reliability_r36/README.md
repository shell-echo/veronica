# `operability_reliability_r36` (r36 B15/B16/B17 Handoff, Reliability, Observability & Operability)

Normative r36 implementation of B15 (`resource_handoff_v1`), B16 (`reliability_v1`), and B17 (`observability_v1`, `operability_v1`) following accepted r36 `member01`/`member08` (`BP04`) and `CONTRACT_DECLARATION.md`.

## Four Separate Authority Stores (No Merged Writer)

1. `ResourceHandoffStore` (`BP04 Resource Lifecycle Authority`): `proposed → accepted | aborted` resource handoff state machine with fence token and irreversible terminal states.
2. `ReliabilityProfileStore` (`BP04 Reliability Profile Authority`): route-scoped reliability profiles; never executes transport or writes domain facts.
3. `ObservabilityPolicyStore` (`BP04 Observability Policy Authority`): stream-scoped sampling/redaction/retention policies; no state or authorization writeback.
4. `PlatformOperabilityStore` (`BP04 Platform Event and Operability Authority`): monotonic-sequence platform event stream (preserving original source fact owner) and controlled operability procedure registry.

## Non-Goals

- Never mutates domain facts, writes authorization, executes transport, or mutates production (`domain_fact_mutated=False`, `authorization_written=False`, `transport_executed=False`, `production_mutated=False`).
- Does not claim C4/C5/C6/C7 exit, Gate pass, or production readiness.
