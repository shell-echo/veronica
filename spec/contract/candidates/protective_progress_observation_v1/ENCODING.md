# Internal protective progress observation encoding

`ct102.protective-progress-observation.v1` uses private
`protective-suspension-progress`, adapted from the original CT07 schema through the
same reduced-profile technique as CT79. Original CT07 execution records/schemas
remain unchanged. The [plan](../../../../plans/CT102_PROTECTIVE_PROGRESS_CLIENT_OBSERVATION.md)
defines the complete finite scope, authorities and limits.

Initial construction and restoration replay complete CT101 raw bootstrap: eighteen
CT100 components plus CT101 inputs and full Inbox/consume history. Retain twenty
raw components, full material/mapping/final, every mutable native CT30 field, all
derived presentation records/request, and own input control. Twenty-six fixed
segments plus equal typed seals exclude only immutable schema mechanics. No
source-owner object or selective native cache persists. The full raw source cannot
be replaced by a digest, derived row, snapshot or resolver result.

Progress binds the exact native Run ref/lineage/phase/outcome/ownership and whole
native-row JCS digest/byte length, with the original Run transaction. Stream,
projection and retention identities bind profile version, config, mapped Outbox
and exact final. Snapshot1 and event1 share source/stream/projection/retention;
event.previous=None and snapshot.last_event points to that exact event. The client
records are derived after the verified consuming transaction and do not repair or
retroactively join it. No persisted/transmitted PlatformEvent claim is made.

Predicate dependencies use original CT07 ordered closure over the reduced native
records and opaque original Run reference. All source/current bytes are independently
checked against the fully reconstructed presentation. Projection/reconciliation
predicate identities additionally commit own inputs, all twenty raw-component
digests, whole material, mapping/final, full native journal and presentation refs.
Native current role/issuer/request/dependency/upstream/outcome checks remain required.
Stream/retention and issuer-currentness are protected premises, not new producer APIs.

The sole supported request is reconnect on the generated snapshot with events=[].
Cursor event is absent or resolves to the known anchor under native closure; other
event references fail closed. The explicit reconciliation verifies the full anchor
before evaluating the cursor, and every native predicate precedes gap/data output.
Response includes only progress, snapshot, anchor and convergence metadata, with
all grants false and no source bundle/full Run data. Protected construction view/
bootstrap and historical resolver output are not client read permissions.
