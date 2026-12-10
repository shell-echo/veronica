# `data_handling_r36` (r36 B13 Data Handling, Privacy, Lifecycle, and Export)

Normative r36 implementation of B13 (`data_handling_v1`, `privacy_v1`, `lifecycle_v1`, `export_v1`) following accepted r36 `member04`/`member06` (`BP03R2-001-R2`) and `CONTRACT_DECLARATION.md` (`A06`/`B13`).

## Separate Authority Boundaries (No Merged Writer)

Each B13 authority owns its own independent SQLite store and writes only its own facts:

1. `DataHandlingStore` (`BP03R2 Data Handling Authority`): issues, revokes, and serves protected reads/recovery of `DataHandlingDecision` (`permitted` / `denied` / `unresolved`, classification tier, allowed purposes, redaction fields, `[valid_from, expires_at)`).
2. `PrivacyAccessStore` (`BP03R2 Privacy Access Authority`): consumes protected `ConsentProjection` and `DataHandlingDecision` proofs to issue/revoke `PrivacyAccessDecision`; never substitutes a consent projection for original consent current.
3. `DataLifecycleStore` (`BP03R2 Data Lifecycle Authority`): manages retention policies, legal holds, and deletion decisions; active legal holds block deletion completion, and deletion completion requires independent sufficient proof (`proof_sufficient=True`), otherwise remaining `unresolved`.
4. `ExportGovernanceStore` (`BP03R2 Export Governance Authority`): consumes protected `DataHandlingDecision`, `PrivacyAccessDecision`, and `DataLifecycleState` proofs to issue export decisions and record independent sufficient export completion proofs; any expired/revoked/denied/unresolved upstream proof blocks consumption.

## Non-Goals & Maturity Honesty

- None of the four stores issues BP03 read policies or OAD dispositions (`read_policy_issued=False`, `oad_disposition_issued=False`).
- None of the four stores executes physical deletion or external export transmission locally (`deletion_executed_locally=False`, `export_transmitted_locally=False`).
- Does not claim C4/C5/C6/C7 exit, ContractArtifactGate pass, or production readiness.
