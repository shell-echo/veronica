# CT89 private joint closed-snapshot encoding

## Bootstrap, original writer and minimized projection

`Model(source, config, inputs, tree_inputs, history=())` retains exactly the CT88
constructor and complete original replay; `inputs` remains the exact CT88 input
and `tree_inputs` separately binds this entry, CT88 and CT80 implementation inputs.
CT88 still bootstraps only the closing WorkOrder with two closed Runs, successful
required child and independent succeeded/failed root result plus fresh post-root
current CT43 consume. Caller state/seals never substitute for this replay.

The principal selection uses original CT88 close/source/revocation/publication
operations only. Inherited original apply, preview, staging, idempotency, before/
after-commit failures, receipts, full journals and recovery retain their exact
implementation and budgets. No second execution owner, new transition/publication
operation or control/grant expansion exists. Original CT87/58 is the sole writer.

One immutable reader metadata segment binds exact new inputs, ordered root/child
membership and their native closed references. Source history is the original
verified native state. Iterating its original immutable emission order gives each
selected Run's exact causal WorkOrder reference, which may precede the current
closed WorkOrder. Derive one private `closed-run-snapshot` row per selected current
Run, with only lineage, that causal WorkOrder reference, phase, outcome, ownership.
Its reference binds new inputs and the original exact native Run reference/revision.
No missing source-cut content, Context/History/Workspace, lease, checkpoint, grant,
accounting, criteria, result witness or Artifact bytes are filled in or exported.
This is explicitly a smaller new observation profile, not CT08's richer execution
projection or the original public CT07/61 Run reconnect schema/validator.

## Independent predicates and exact current cut

`tree_view()` requires the WorkOrder closed and returns protected construction
inputs, not permission. The closed Runs remain fixed original baselines: no new
Run revision, sequence, event, receipt or retroactive publication. Their private
baseline sequence is zero with empty events and null receipt/watermark. This does
not satisfy or replace WorkOrder's separate subsequent final-delivery condition.

Outer envelope is exactly version/cut/authorization/workorder/runs, with ordered
root then child, each exactly run/envelope. `version` is
`ct89.fixed-tree-observation.v1`. Original CT80 group_request/group_proofs require
independent whole-tree request-bound current predicates; no union of node permits.
Original CT88/CT79 WorkOrder schema, source/event binding, current predicates,
reconcile and final receipt/watermark checks remain actual called validators.

Each Run envelope is exactly request/database/proofs. Its private request binds
operation reconnect, original actor reference, exact purpose `observe fixed
closed run snapshot`, and a `closed-run-observation-cut` commitment. That cut
includes the whole current tree cut, selected run and exact minimized snapshot.
It is a fixture request commitment, not a new formal domain type or permission.
Reuse original CT07 Database/roles/ordered proofs verifier, including all11 roles.
Database is exactly the selected predicate rows, current list equals ordered proof
refs, with every owner/request/dependency/upstream/outcome checked. Unknown/refused,
missing, extra, conflicting, reordered or cross-node predicates reject. These
protected normalized inputs are not connected real BP03 producer/authentication.

The joint cut binds exact inputs, scope/actor/topology, all three original source
references/full canonical native-row digests/lengths, both minimized snapshot
refs and baseline declarations, and CT88's full WorkOrder source-base/current
three-fact/native ordered journal/config/route/event/final-receipt/watermark cut.
Native full proofs/history remain retained; a commitment never replaces them.
Check integrity/cut before and after all reads. All node predicates are checked
even if WorkOrder delivery is pending. Any gap returns tree-publication-gap with
no partial cut/sources/WorkOrder/Runs. Success returns original WorkOrder source,
two minimized snapshot rows and a fixture-only joint-current flag. All other
rights/individual-observation flags stay false. Reads create no journal fact,
receipt or new current slot. Historical mutation replay cannot become a fresh read.
Late source conflict changes the cut and invalidates old predicates while leaving
closed outcomes unchanged; it never proves current result-use eligibility.

## Bounds, isolation and reconstruction

Native CT88 five fixed segments/shared8MiB state plus separate8MiB seal, original
64-event/16MiB journal and every native event/CT43/CT30 limit stay unchanged.
New reader metadata has one fixed complete2MiB/100000-occurrence/depth48/
string262144 segment plus separate same-size seal. It contains only the small
inputs/membership/current-ref declarations, not a duplicate owner or omitted proof.
Both actual metadata and seal are bounded and compared on public integrity checks.
Every original native owner/cache/journal/claim remains checked by CT88.

Original CT80 read accounting validates five complete64KiB documents and exact
outer framing, capped327808 bytes, without flattening all documents through a
single-document limit. Exact dictionary-key and version string types are checked before any version
comparison/substitution; subtypes or callback-bearing labels reject. The version
bytes have exactly the same length, so source
accounting applies unchanged. Run predicate envelopes independently pass original
complete JSON/JCS bounds before copying. No dynamic segmentation, truncated proof,
deduplication discount, native limit increase or capacity guarantee.

All returned native snapshots, reader metadata, construction views, fresh reads
and nested historical replies are detached. Reconstruction replays complete
original inputs plus CT88 history, then recomputes the reader declaration; it does
not import a seal. Corruption of metadata, native state or journal rejects. This is
a finite protected serial-owner model and simulated atomicity, not real auth,
external latestness, distributed snapshots, storage or transport evidence.
