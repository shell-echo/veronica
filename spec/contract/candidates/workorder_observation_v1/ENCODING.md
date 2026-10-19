# CT79 bounded WorkOrder observation encoding

`Model(execution, database, config, inputs, history=())` selects the pinned CT61
owner composition and exact versioned CT79 inputs. The complete prior execution
trace/source-bundle database/configuration is replayed; there is no state-only
restore. Original CT06/07/08/30/58/61 inputs and public entry points keep their bytes.
`apply`, source previews and native publication operations retain CT61's semantics.

Each actual WorkOrder source row deterministically yields a `workorder-progress`
record whose identity is in the private `ct79/workorder/` namespace. Its revision
matches that native source; its payload binds exact native reference, lineage,
open/closing/closed, outcome, root identity, preceding progress reference, complete
native-payload Digest/byte length and original transaction. Full native rows remain
in the replayed owner and the checked source map. Projection never writes native
state, assigns ownership or creates a result. Same-phase native successors remain
distinct immutable progress records. Run-only successors produce no WorkOrder event.

New WorkOrder source commits use the original exact CT30 materialization commitment
encoding with this separately selected projection. Messages bind both full canonical
row Digests/lengths/references and native transaction within the unchanged 4096-byte
payload profile. They do not claim to transport full source rows. The source and its
Outbox are committed together; missing/failed members abort the staged transaction.
An incoming attempt or transport acknowledgement alone advances no client event.
Only the actual native final receipt commits the event, protocol successor, scoped
watermark and replay identity together. Duplicate final delivery stays historical.

WorkOrder streams use the native WorkOrder route and distinct `ct79:` stream,
projection, retention, snapshot and event identities. Their event sequence and
predecessor are checked independently of each Run's stream. The protected initial
snapshot anchors exactly the bootstrap's WorkOrder source, with sequence zero;
prior history is not claimed to have used CT79 publication. Every later WorkOrder
source requires its own governed event. An undelivered WorkOrder-only successor
cannot hide behind an unchanged Run projection.

`workorder_view()` returns detached exact progress/snapshot/event records and a
reconnect request. The private schema identity is
`urn:veronica:ct79:unissued:workorder-observation`; it reuses pinned CT07 structural
primitives but only admits reconnect and WorkOrder progress records, events,
snapshots and ordered predicates. It does not change CT07's AgentRun-shaped
execution schema. The original `view`/`reconnect` API remains Run-scoped.

`bind_reconnect(envelope, model)` binds only projection/stream-reconciliation
predicate identities to the exact current native WorkOrder source/projection,
versioned inputs, native route sequence/final receipt/watermark and full event cut.
It preserves every predicate outcome and reconstructs exact ordered upstream links;
it does not issue authorization. `reconnect_workorder(envelope)` requires exact
request/source bytes, complete event list and current references, this cut binding,
and exactly one current assertion for every native role. Original CT07's ordered
proof verifier checks request/dependency Digests, owner, currentness and permit.
All these checks run before a gap response, including authorization and handling.

A missing final consumption returns unresolved publication gap and no source.
A mismatched cursor may converge only through the entire governed snapshot/event
chain. Wrong stream, omitted/duplicated/reordered/substituted event or stale proof
rejects. A current read returns the exact full committed WorkOrder source row plus
its progress reference and an explicit fixture-only WorkOrder observation flag.
No Run/current-root/tree observation is implied; other grant flags stay false.
The native WorkOrder fact's historical root outcome is reported without recomputing
it, evaluating result eligibility or resolving disputes.

The same complete typed verification cache and detached staged commit remain;
CT79 bootstrap/inputs, progress/source maps, anchor and events are included in the
verified state and full reconstruction. Missing/corrupt members reject without
repair. Before-commit faults preserve the complete prior state; after-commit
response loss resolves to one receipt/event. Source and consumer remain distinct
owner transactions. This is a serial finite model, not production durability.

All original limits remain: eight existing slots, 64 outer events/16 MiB, segmented
4 MiB events/eight source commands, native CT30 bounds, and 128-row/event /64-KiB
canonical reconnect documents. No histories/proofs are dropped or limits increased.
Source authenticity/completeness, real current CT30 guards/transport evidence,
independent CT07 predicate producers and initial source cuts are protected inputs.
This profile does not join CT78, create new slots, observe entire trees, execute
physical effects or establish full Contract/Application/Gate maturity.
