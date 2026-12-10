# `foundation_r36` (r36 B00 Shared Primitives & Surface Boundaries)

Normative r36 implementation of B00 (`identity_v1`, `lineage_v1`, `surface_v1`, `applicability_v1`, `composition_v1`) following accepted r36 `member00`/`member01` (`ADR-BP00-002-R2`) and `CONTRACT_DECLARATION.md` (`A01–A08` / `B00`).

## Zero-Writer Boundary

- Pure immutable codec, validator, and cross-boundary packet composition helpers.
- Zero SQLite writes, zero state writers, zero transfer of fact ownership (`fact_writer_created=False`, `owner_authority_transferred=False`).
- Enforces r36 C1 surface rules: exact registered `ClientApplication` bindings on `A01–A08` (no wildcard clients), strictly zero `public_extension_stable` targets, zero `experimental` issuance, no promotion of `adapter_private` handles, and >= 90 calendar-day deprecation window plus all-consumer migration.

## Non-Goals

- Does not register products/clients, issue a final `ContractRevision`, or claim C4/C5/C6/C7 exit, Gate pass, or production readiness.
