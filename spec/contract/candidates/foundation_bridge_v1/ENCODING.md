# CT57 finite encoding and compatibility decisions

## Inputs and selection

`pins.py` contains the exact read-only candidate/source paths and SHA-256 bytes.
`check_inputs` checks every pinned file and the complete eight-candidate directory
sets. Paths must be regular files with no symlink component, bounded to 1 MiB per
file; unexpected upstream files or directories fail before traversal into them.
Directory enumeration counts every entry and only descends into the fixed declared
directories within their declared depth/entry budget. Exact current r27 and comparison r26 acceptance
are checked by their pinned package verifiers in `run.py`. No pins come from a
caller or are refreshed at runtime. The trust boundary is reviewed code plus the
owner-selected accepted packages and admitted tools. Ordinary file drift is detected;
concurrent hostile filesystem replacement is outside the exclusive-writer premise.

The trace file has its separate bounded parse and fixed inventory in
`validate_trace.py`; it cannot choose executable modules or paths. Its resource
bound does not alter CT01's 64 KiB JSON value / depth 32 validation limits.

## Compatibility matrix

| Candidate | r27 source comparison | Finite adapter / consequence |
|---|---|---|
| CT01 | member00 identity/reference meanings unchanged; revision header differs | Same canonical identity CBOR, JCS, explicit snapshot and reference semantics; no new identity owner or authentication |
| CT02 | member00 lineage and member04 meanings unchanged; revision headers differ | Same four scope/three actor branches and non-grant predicates; no new authorization |
| CT03 | all selected audit55/admission34/tier6 rows equal | New `ct57-r27-surface-tables-v1` catalog binds r27; old catalog metadata rejected |
| CT04 | Admission and Execution owner rows differ; other selected rows/exclusions equal | New `ct57-r27-composition-tables-v1` catalog; exact r27 writer roles, two Admission enum additions, no alias |
| CT05 | thirteen selected source regions equal | New `ct57-r27-source-sections-v1`; target declaration requires r27/member09 Digest; old revision fails despite same member bytes |

Comparisons are evidence about this finite selection, not public compatibility or
full semantic equivalence of the revisions. r27's new BP00/BP01 ADRs retain their
separate owners and trace dispositions. r26 is an explicit comparison dependency,
never a resolver base used to supply missing r27 architecture.

## Schema and predicate adapter

`CompositionSchemas` derives a **new** schema identifier
`urn:veronica:ct57:unissued:composition` from the exact pinned CT04 schema. Exactly
`/$defs/source/properties/context/enum` and
`/$defs/message/properties/consumer_context/enum` gain `Admission`. All closed object
fields, local references and other types/limits remain unchanged. The mature
Draft202012 validator and offline registry validate the resulting schema. There
are no new state-write fields. The normalized schema's finite deterministic recipe
is its definition; it does not claim a published URL or public extension surface.

`CompositionSnapshot.writer` permits only:

| Context | Writer |
|---|---|
| Lineage and Identity | Lineage Authority |
| Admission | BP03 Authorization Authority (admission role) |
| Execution | BP01 Execution Authority |
| Context and Workspace | Context Authority selected by BP01 |

Publication keeps source/outbox binding and one local transaction; inbox keeps
receipt/successor/watermark and optional outbox in the consumer's local transaction.
It does not join BP03 and BP01 into a distributed transaction. The actual separate
CT14→CT06 creation consumer remains responsible for current admitted decision,
expected absence and atomic local admission consumption/WorkOrder/root claims.
Publication snapshots are not evidence of durable transaction implementation.

`ApplicabilitySnapshot.evaluate('baseline', ...)` accepts only r27's exact
`target_declaration` fields (`blueprint_revision`, `member`, `source_digest`). It
preserves CT05's empty target set, ordered closed seven-obligation set and required
classifications; unresolved or waived obligations fail. Other branches use the
unchanged CT05 predicates with the new r27 catalog. Labels/source observations do
not grant policy, operation or execution permission.

## Fixture migration and results

Only `fixture_input` reads the exact byte-pinned `boundaries.json` of CT03/04/05.
It validates the original fixture shape first. CT04 rewrites exact old Execution
writer labels in the five declared writer fields; an exact old changed owner row,
if present, maps to the new row. CT05 rewrites only the exact old selected target
declaration. Wrong input values remain negative vectors. This is an offline vector
adapter, not a caller-input translation API; direct runtime old values reject.
Original cases retain IDs, source keys, expected outcomes and order. CT01/02 execute
unmodified runners because their vectors need no translation.

`foundation_vectors` reports per-candidate case counts, not independent test counts.
`admission_consumer` reports fourteen selected CT14 tests: thirteen creation-boundary
tests and one BP03-only unresolved-policy test. Negative creation requests can fail
before CT06; the positive branches use the actual CT14→CT06 consumer. Counts do not
represent new platform transactions. `compatibility` always reports full Contract conformance as
`unresolved`, with public compatibility and platform Gate false. Trace results only
claim inventory/link validation within the selected foundation scope. All outputs
are new values; callers cannot modify original catalogs or grant authority.

The original candidate error codes remain distinct parse/resource/shape/semantic
rejections. Pin/source/path drift is a hard error, not a skipped case. An unexpected
exception, missing case or failed test makes the supported command fail. No network
fallback, automatic install, historical alias, schema widening or success downgrade.
