# New adapter obligation trace

All source links below select the accepted r27 package. The machine trace separately
covers the original foundation source units, schemas and fixtures. This table owns
only the finite CT57 overlay. Test names refer to [test_bridge.py](tests/test_bridge.py);
implementations are in [validate_bridge.py](validate_bridge.py). These assertions
must execute in the supported launcher, not merely exist as documentation.

| Accepted obligation / owner | Field or check and actual consumer | Positive and negative evidence |
|---|---|---|
| [member00 identity, lineage, canonical rules](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/00_ARCHITECTURE_BASELINE.md); BP00/Lineage | Pinned CT01/02 schema fields and predicate functions → `foundation_vectors`; source comparison explicit | `test_exact_foundation_vectors`: all 135 old identity/lineage positive and negative cases; original 65 unit regressions retained separately |
| [member00 concept audit; member01 Kernel admission matrix](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md); BP00 | `SurfaceCatalog` → CT03 Snapshot audit/admission/use/reuse predicates | 55 original cases via `test_exact_foundation_vectors`; `test_old_catalogs_rejected`; equality is source projection, not actual Kernel admission |
| member01 Admission owner row; [ADR-BP00-009-R1](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/DECISIONS.md); BP03 | `CompositionCatalog.row('owners','Admission')`; source context enum and `CompositionSnapshot.writer` → publication; consumer context enum → inbox | `test_every_changed_owner_cell_is_preserved`, `test_old_owner_rows_fail_at_new_consumer`, `test_admission_publication_cannot_write_execution`, `test_admission_inbox_context_uses_bp03` |
| member01 Execution owner row, ADR-BP00-009-R1; BP01 | `CompositionCatalog` and publication source_writer/outbox_writer → exact BP01 writer; no old role alias | `test_execution_publication_accepts_only_bp01` independently mutates each writer to old/BP03/reliability roles; row test mutates every changed-row cell |
| member01 consistency patterns / writer exclusions; BP01/BP03/BP04 | CT04 closed schemas + exactly two Admission enum additions; local source_transaction/outbox_transaction and inbox receipt/successor/watermark transaction fields retained | 56 migrated CT04 cases; `test_unknown_context_or_extra_state_fields_rejected`; admission publication split-transaction rejection and per-field wrong inbox writers |
| member01 Admission/Execution split and ADR-BP00-009-R1 cases 1–4; [member04 WorkOrder admission](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md); BP03→BP01 | `admission_consumer` → actual CT14 Model create → CT06 Machine wo.create; no copied state-machine implementation | `test_actual_admission_creation_failure_and_replay` runs 14 named original tests: separate owners; revoked status; drift/unknown/negative policy; once-only; capacity non-admission; failed creation/no claim; exact admission mapping; wrong identity/actor; reused root; recovery; malformed execution; superseding projection |
| [member09 explicit initial target baseline](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md); BP02 | `target_declaration` exact revision/member/Digest → ApplicabilitySnapshot baseline; old revision not interchangeable even with equal member bytes | `test_r27_declaration_with_same_member_digest_required`, `test_target_declaration_wrong_alias_member_digest` |
| member09 zero targets; [member10 applicability](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/10_KERNEL_WITNESS_AND_EVALUATION.md); BP02/BP05 | target_members, kernel_obligations (ordered obligation/classification) → baseline; target emptiness cannot waive Kernel | CT05 58 migrated vectors including nonempty target, omitted/waived/unresolved obligation; `test_every_kernel_obligation_retained` mutates every classification and order |
| [member11 Contract encoding and one-way authority](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/11_ARCHITECTURE_ACCEPTANCE.md); Contract owner | New explicit encoding/schema identifiers; unchanged original modules; `fixture_input` is exact offline-vector migration only | `test_fixture_translation_does_not_mutate_old_declarations`, `test_runtime_catalog_does_not_consult_r26`, `test_explicit_comparison_not_global_conformance` |
| ADR-BP00-003/006/007/008 VCS-neutral exact package consumption; Blueprint/Contract owners | supported `run.py` strict accepted verification, reviewed file pins and bounded path checks; no Git content input | current/no-Git full commands; `test_upstream_byte_and_path_drift_rejected`, `test_bridge_offline`, `test_unisolated_start_rejected_before_import`; original package verifier is reused |

The selected fourteen CT14 tests include thirteen creation-boundary tests and one
BP03-only unresolved-policy test (`test_unknown_policy_unresolved`). The latter is
not cross-owner execution evidence. Negative creation requests may reject before
CT06; successful creation exercises the actual CT14→CT06 consumer.

The r27 ADR-BP01-009-R1 non-creation transition matrix and continued business/control
authorization remain CT06/BP01 and BP03 obligations. The creation assertion subset
does not prove all transitions, current real policy, durable concurrency or BP04
publication/recovery. Those missing owner joins remain in the CT56 gap register.
Trace graph checks likewise cannot infer semantic correctness from linkage alone.
