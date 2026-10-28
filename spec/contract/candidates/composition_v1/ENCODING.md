# CT04 bounded composition encoding

The only public entry is the isolated run.py wrapper. This candidate emits static
consistency results and never applies a fact or grants an operation. Exactly two
local Draft 2020-12 schemas form an offline registry; strict JSON/NFC and resource
limits reuse CT01 (65,536-byte file/value budget, bounded depth, no duplicate keys,
coercion, normalization, BOM, invalid Unicode or non-JSON numeric values). All five Digest fields also require exactly 71 characters;
regex end anchoring cannot admit an extra trailing newline or suffix.

## Source catalog

catalog.json contains encoding, blueprint_revision, owners (15), patterns (7),
failures (11), layers (4), negative_layers (4) and writer_exclusions (6). The selected
member's exact cell/bullet text and row order must match. Markdown table delimiters
and padding are omitted. JSON object key order is not semantic. Grouped fact labels
are not split into newly invented types or used for fuzzy identity resolution.

## Fixture snapshot

The context has exactly sources, messages, receipts, cuts, recordings and events.
Every synthetic label is nonempty NFC; lists and dictionaries are detached from
caller mutation. No lookup changes a context or registers a new declaration.

| Declaration | Exact fields and closure |
|---|---|
| ref | id, revision, digest (lower-case sha256: plus 64 hex digits); exact inventory lookup, not a payload hash algorithm |
| source | ref, context, available; context is Lineage and Identity, Execution or Context and Workspace; same id/revision cannot occur twice, even with a different Digest |
| message | id, source ref, payload_digest, destination, consumer_context; exact known source and one declared consumer context |
| receipt | message_id, payload_digest, result ref; one per message, matching declared payload and consumer-owned result |
| cut | id, ordered nonempty unique source refs, watermark; every ref resolves exactly |
| recording | id, cut_id, present, integrity_digest, classification, transform, transform_available, gaps, duplicates; present iff a Digest is supplied; gaps/duplicates are explicit unique fixture markers |
| event | id, cut_id, stream, cursor, payload_digest, retention_policy, projection_version, gaps, duplicates, reordered, replayed; exact known cut and explicit observations |

Messages/cuts/recordings/events each have unique IDs within their own fixture kind.
The context asserts source availability and metadata; no real data, policy, producer,
transform or authority is authenticated. Unavailable source payload is allowed to
retain its reference: this does not authorize regeneration or permanent retention.

## Checks

| Check | Inputs | Consistency boundary |
|---|---|---|
| rule | table, key, full row | Exact known selected-source row; preserves every field, not just an owner label |
| publication | source, outbox_source, source_writer, outbox_writer, source_transaction, outbox_transaction | Same exact known source, its owning writer for both facts, same transaction label; neither transport publisher nor gateway acquires the source writer |
| inbox | complete message, result ref, attempt_writer, receipt_writer, successor_writer, watermark_writer, receipt_transaction, successor_transaction, watermark_transaction, nullable outbox_transaction | Exact declared message/payload/destination/consumer; result owned by consumer; attempt writer distinct from consumer-owned final members; all present transaction labels equal; prior receipt cannot acquire a new result |
| audit | action ref, writer, placement local/cross, action_transaction, nullable audit_transaction, nullable record_source, nullable obligation_source, obligation_durable, nullable obligation_transaction | Exact action and Audit Append Authority; record and append transaction are present together; local requires matching action/append transaction and no cross obligation fields; cross requires durable exact expected obligation in the action transaction; a later Audit append has a distinct transaction, and may remain missing |
| recording | complete recording declaration, writer, complete source_cut, claim_complete, regenerate | Exact immutable metadata and cut/watermark, Recording Append Authority; partial/unavailable cannot claim complete; regeneration requires all declared source payloads and same transform available |
| event | complete event declaration, writer, complete source_cut, ordering_scope, claim_source_state, claim_gap_free | Exact stream/cursor/policy/source/observation binding and Platform Event and Operability Authority; order scope is that stream only; gap cannot be hidden; event never creates source state |
| probe | closed symbolic kind | Source-mandated forbidden inference rejects, without applying a decision or simulating a real domain engine |

The optional Inbox outbox_transaction is only a grouping marker for any new
publication intent; it is not a full Outbox definition or transport message. Likewise
Audit record_source names an observed binding, not a complete AuditRecord schema.
Positive outputs mean the supplied fixture assertion is consistent at this boundary,
not that an operation may execute. Empty knowledge cannot create an authorizing
positive; runtime truth and completeness remain outside these checks.

Probe kinds cover the four member-01 negative layer fixtures; provider/gateway/
reconciler writer borrowing; unknown dispatch as safe retry; stored Artifact as
eligible; exporter/partial-recording as state mutation; and four retention/deletion
shortcuts. The source-to-obligation and runtime disposition tables are in README.md.

## Envelope, source binding and errors

boundaries.json has fixture_format=ct04-fixtures-v1, context and nonempty cases.
Each case has unique id, check, source, raw input and exact pass value or rejection
layer/code. Malformed check input can be a negative fixture; malformed envelope,
unknown check/probe/source or wrong source-to-check binding cannot be hidden by an
expected rejection. Source validation occurs outside the expected-result catcher.

| Check/probe family | Required source key |
|---|---|
| rule | bp00.tables |
| publication / inbox | bp04.publication / bp04.inbox |
| audit / recording / event | bp00.audit / bp00.recording / bp04.events |
| four layer negatives and partial_recording_changes_state | bp00.layers |
| provider/gateway/reconciler writer probes | bp00.writers |
| timeout_means_not_dispatched / artifact_exists_means_deliverable | bp00.failures |
| telemetry_export_failure_changes_state | bp04.telemetry |
| four retention/deletion probes | bp03.retention |

Schema/fixture filename sets are exact; extra files and duplicate cases reject.
Unknown external schema references cannot trigger a network lookup. Shape failures
use schema/schema-identity/schema-closure/schema-reference/unknown-check. Semantic
errors distinguish source-projection-drift/source-rule, duplicate/unknown source or
declaration, source-binding/source-cut-binding, wrong writer, split-transaction,
message-binding/message-conflict/duplicate-outcome-conflict, audit obligation/presence, audit-obligation-split/audit-cross-transaction,
recording/event metadata or completeness, and each forbidden inference. Dependency
path/hash drift raises a RuntimeError before importing the changed helper.
