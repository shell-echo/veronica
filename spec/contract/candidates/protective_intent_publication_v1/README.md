# Governed publication mapping of protective suspension intent

Finite unissued candidate under the [independent plan](../../../../plans/CT99_PROTECTIVE_INTENT_PUBLICATION_MAPPING.md).
Only accepted Blueprint r27 supplies architecture authority.

This new entry replays a complete raw CT98 prefix with one genuine protection A.
It verifies the exact current suspending parent row, committed protection proof,
original intent and immutable Resource/child/parent provenance. Those source
owners are transient validators. The publication model retains all thirteen raw
source components and the complete derived material; it has no current BP01
execution writer or selectively retained source-owner caches.

The actual CT30 owner commits one protocol owner-state and Outbox together. Its
value commits the full material, and its canonical bounded payload commits the
native row ref/digest/byte length, exact original intent, protection, mapping and
source/input bases. The complete raw source and material remain available for
reconstruction. Caller strings or compact references alone cannot supply them.
Native CT30 source transaction and the earlier native Run transaction are distinct.
This adapter does not backfill an original Run/CT30 atomic boundary or claim a
complete Run/client projection.

Native CT30 config/scope/actor, independent authorization/handling/publication
Lease and CAS guards remain mandatory. The revoked CT33 execution Lease supplies
none of those permissions. Publication denial leaves this protocol state unchanged
and retains the already committed protection. Only one deterministic intent-bound
commit is admitted; exact retry is historical, and conflict rejects. Both fault
windows preserve native protocol state/Outbox atomicity. Recovery replays complete
source and publication histories. Resolver output is historical provenance only.

Sixteen complete state segments retain the thirteen raw source components, complete
material, whole native CT30 state excluding immutable schemas, and wrapper control.
All occurrences count toward16MiB plus a separate equal seal budget; original
CT98/native limits remain unchanged. Per segment expanded nodes100000/depth48/
string262144, events2MiB, one new commit/16MiB including bootstrap. No truncation,
sharing discount, dynamic splitting or omitted persistent native cache.

API: `Model(source, config, inputs, history=())`, detached `prepare()`,
`apply(event, fail_at=None)`, `snapshot()`/`history()`/`bootstrap()`, and historical
`resolve(bootstrap, inputs)`. Event is exactly `{kind: commit, envelope}` with an
original native CT30 envelope. Prepared request fields grant nothing; all original
current guards must independently bind the whole actual native command.

```sh
python3 -I -S -B spec/contract/candidates/protective_intent_publication_v1/run.py tests
```

Use existing admitted tools without installing or changing configuration. `smoke`
selects the real source/Outbox, independent material/payload and native guard checks.
No Git is needed. No physical delivery, Inbox/client observation, physical fencing,
completed suspension, checkpoint/resume, full Lease/effects collections, complete
Run observation, issued Contract, Application/platform Gate or production durability
is established. Authentic source and guards plus serial memory remain premises.
