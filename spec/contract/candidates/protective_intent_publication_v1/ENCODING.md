# Internal intent publication encoding

The [plan](../../../../plans/CT99_PROTECTIVE_INTENT_PUBLICATION_MAPPING.md) and
[README](README.md) state the complete scope and limits. This is a private synthetic
candidate, without a new public domain fact or compatibility promise.

`ct99.protective-intent-publication.v1` material contains the complete original
native parent row, exact native publication intent, CT98 protection mapping and
all thirteen primitive source-component digests, plus the exact input lock. The
components are the eleven CT97 raw components followed by CT98 inputs and complete
CT98 outer history. Replaying them reconstructs every source owner and cache.
Only that full replay can initially derive the material. Persisted state contains
all raw input, material and native CT30 caches; no source-owner object is persisted.
Full typed seals permit unchanged validated material to be reused, without treating
cache presence as a new source or permission. Restoration performs full raw replay.

The compact native4096-byte payload records the original row ref, full canonical
row digest/byte length, exact original intent, protection ref, mapping digest and
source/input commitments. Native value commits the entire retained material via
admitted JCS. Full material and raw source cannot be omitted or substituted by the
compact payload. The deterministic command id is bound to that material and profile.
Original CT30 guard intent binds the entire native command independently.

CT30 `owner-state` and `outbox` references remain protocol encodings. Outbox's
`source_fact` is the new CT30 protocol state; its `source_transaction` is that
protocol transaction. The earlier native Run ref/transaction/intent are explicit
payload provenance, not aliases of those fields. Mapping does not retroactively
make the earlier Run and this Outbox one transaction. No CT08 bundle/Lease alias,
CT61 projection, delivery/final receipt or client current observation is produced.

The only event is a native `commit`. Exact live retry returns false-grant historical
metadata; duplicate restoration events reject. Missing publication history can
only reconstruct the unpublished prefix and cannot resolve an Outbox mapping.
A post-commit response loss keeps one state and one Outbox; before-commit failure
changes neither. Failed publication never rolls back the earlier source suspension.
