# CT59 selected obligation trace

Authority is accepted r27, selected and verified by `run.py`; `pins.py` locks the
exact original owner schemas, implementations, catalogs and test construction
helpers. Source assertions here refer to that immutable package. The original
CT08/23/24 source catalog checks also run. This is a selected connection trace,
not exhaustive r27 coverage or a ContractArtifactGate result.

| Selected authority / obligation | Adapter field and real consumer | Positive / negative test method in `tests/test_governance.py` |
| --- | --- | --- |
| member02 Context and Conversation; ADR-BP01-004-R1: BP01 owns messages, immutable histories and Memory; governance remains independent | Native `envelope`, exact asset and sources; real CT08 `Model.apply` | `test_ten_actions_actual_owner_chain`; `test_late_owner_failure_discards_bp01_and_all_receipts` |
| member06 Consent, privacy, Conversation and Memory; ADR-BP03R2-002-R2: later read, reuse and export require current privacy | `privacy`, exact CT23 context/action/actor/purpose/session; actual `consume-privacy` | `test_history_replay_is_not_fresh_access`; `test_withdrawal_after_success_blocks_fresh_query_but_not_historical_audit` |
| member06 Classification and handling: classify exact source and provenance without source authority expansion | `sources`, source payload Digest and provenance, exact CT22 current classification sequence in CT23/24 | `test_ten_actions_actual_owner_chain`; `test_missing_or_substituted_source_cannot_consume`; `test_same_bytes_do_not_replace_native_identity_or_representation`; `test_retired_classification_cannot_be_restored_by_old_input` |
| member06 Retention, hold and deletion; ADR-BP03R2-003-R2: retention, legal hold, semantic deletion and physical completion are separate | `retention`, `hold`, `lifecycle_cut`; actual owner reevaluation and two lifecycle consumes | `test_known_retention_and_hold_do_not_replace_permissions`; `test_known_deletion_intents_do_not_claim_physical_completion`; `test_unresolved_completion_never_restores_full_payload`; `test_unknown_or_stale_owner_inputs_block` |
| member00 lineage and member06 same owner/purpose boundaries: membership and copied content do not grant authority | Fixed resolved scope/actor; request target and Digest; native owner, lineage, scope and complete branch inventory | `test_ten_actions_actual_owner_chain`; `test_request_substitution_cannot_reuse_owner_decisions`; `test_current_owner_head_and_lifecycle_cut_are_required` |
| member01 directed owner checks; member06 lawful handling and final authorization remain required | All native CT08 proof roles, exact upstream chain, unique current assertion; managed proof refs tied to real owner decisions | `test_all_protected_predicates_still_required`; `test_managed_proof_ids_bind_exact_owner_decisions`; `test_conflicting_current_protected_assertion_is_not_selectable` |
| member08 immutable currentness, failure and replay: history cannot become fresh permission | Separate `observe` transaction, source knowledge maxima and conflict/retirement sets; replay journal and read-only current query | `test_withdrawal_survives_failed_consume_old_cut_and_recovery`; `test_recovery_replays_actual_consumption`; `test_owner_replays_do_not_regress_time_or_duplicate_history`; `test_replacement_privacy_and_retention_decisions_invalidate_old_refs` |
| member08 transaction boundary: late owner failure cannot apply BP01 or partial receipts | Staged model across all three owner consumes and BP01; detached results | `test_late_owner_failure_discards_bp01_and_all_receipts`; `test_output_is_detached`; `test_journal_capacity_is_atomic_and_allows_no_write_replays` |
| member11 Contract encoding: bounded canonical inputs, explicit revision and isolated exact dependencies | Closed event fields, owner schema/ref checks, per-field limits, hashed bounded consumer IDs, pinned loaders | `test_reference_and_event_shapes_reject_atomically`; `test_event_resource_and_json_boundaries`; `test_consumer_identity_encoding_is_bounded_and_distinct`; `test_source_catalog` |

Every real permission is false in the ten-action positive assertions. Both source
query and application results are finite fixture facts. Expired inputs, old
observation references, undeclared databases and direct reserved owner consumption
are exercised separately. Test methods overlap; fixtures mode runs the same core
methods as tests mode, so their counts must not be added.

`tests/test_composition_edges.py` additionally exercises omitted owned branches,
stale branch CAS, changed payload under an old identity, duplicate journal events,
seed-visible application identity reuse, Memory store/merge destination mismatch,
and repeated message contents mapping to one exact native classified source.
These cover the adapter-specific edges around the selected obligations above;
they do not expand the protected owner or maturity claims.

Protected seams are explicit: source authentication/completeness, serial ownership,
CT08 handling/final authorization/export/content-safety/interpretation assertions,
native seed state, and actual BP04 copy observation. No CT15 read/store grant is
fabricated from CT24's deletion-only execution adapter. Cross-Principal privacy,
per-copy post-deletion payload eligibility, CT25 export, CT26/27 current safety,
CT30 publication, CT34 recovery and CT07 Context entry-point selection remain
separate owner connections. Existing source files are retained unchanged.
