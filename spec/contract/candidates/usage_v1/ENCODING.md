# CT18 finite technical accounting encoding

## Inputs and identity

Closed JSON Schema 2020-12 and admitted CT01 JSON/JCS encode exact kind/id/revision/
Digest references. A Digest protects bytes, not issuer authentication. All source
projections and the complete accepted r27 package are checked. The actual CT15 code,
schema and source checks are reused; CT02 validates lineage and authenticated actors.

`Model(source_history, authorization_history, history)` replays actual CT14/CT15
history, then its ordered CT18 journal. Source-base and input cuts bind all supplied
bytes. Recovery needs no Git, caller-owned mutable heads or caller-supplied facts
claiming that an Entry was applied. The CT15 bootstrap is a fixed cut; extending
it is a different input/model, not an implicit refresh of an existing ledger.

The database carries protected CT18 records/current refs and a full CT15 database.
Records include:

- `accounting-authority`: BP03R1 Usage authority for exact scope/actor and validity.
- `accounting-policy`: the authority's exact-request policy with allow/deny/unknown.
- `accounting-context`: protected BP02 operation/actor/scope/Capability/Provider/
  attempt/source-cut projection, not a dispatch fact or full CT10 composition.
- `usage-dimension` / `usage-unit`: exact current scoped semantic revisions, unit
  dimension and decimal scale. Names do not equate identities or authorize conversion.
- `source-evidence`: protected source identity/revision, class, collector, scope,
  projection, observation/received/source cuts, raw Digest, dimension/unit/quantity
  candidates, provenance and duplicate/conflict keys. No raw external payload.
- `operation-commitment`: protected BP04 committed/not-committed/unknown knowledge,
  bound to the exact projection/scope/source cut.
- `settlement-status`: protected Settlement open/closed/unknown applicability with
  exact projection/scope and scope revision; CT18 never issues or reopens Settlement.
- `application-observation` / `application-reconciliation`: protected BP04 outcome
  bound to an exact decision, attempt and application revision; reconciliation also
  binds the original unknown observation. Outcomes are applied/not-applied/unknown.

Every current input checks exact unique head, all supplied revisions, persistent
observed high-water marks and semantic identity conflicts. Omitted known adverse
successors cannot revive an older positive input. Alternate favorable policy,
authority, context, commitment, Settlement or reliability identities reject.
Unseen external facts and real source authentication remain outside this oracle.

Request scope and actor are validated together against real CT02 lineage. This
profile admits principal actors only and requires an explicit Provider tuple.
Other profiles, service delegation and provider-free applicability remain deferred.

## BP03R1 facts and recognition

`project` requires exact current actual CT15 authorization and reevaluates its
original policy and independent predicates. Standalone CT15 refuses unresolved
Approval/Credential requirements. The exact BP02 context must match the operation's
actor, scope, Capability, purpose and source cut. One immutable accounting projection
binds WorkOrder/run/operation, authorization, Provider/attempt context, authority,
policy and event. It grants neither dispatch nor usage. Projection identity cannot
be reset by rotating the requested-operation revision.

`register` consumes protected evidence under an exact current accounting policy.
One source identity retains its scope/class/collector; a source revision cannot be
rebound to other evidence. These bindings are checked for every supplied evidence
row and retained after successful transitions, including rows not selected for
registration. Its duplicate key is scoped by source identity. Exact
duplicates resolve to the same immutable registered observation; changed duplicate
payloads fail closed. Conflict keys bind projection plus occurrence. Sources with
conflicting values remain separate observations and cannot write an Entry.

`recognize` binds the projection, full registered source set for one occurrence,
exact current dimension/unit, quantity, source cut, commitment, Settlement status,
accounting authorization, policy, reason, expected-absence and expected decision.
Recognition uses the projection's historical execution authorization as provenance;
it does not grant new execution or require that historical authorization stay live
forever. Current accounting policy, source applicability and commitment still apply.

The finite profile permits one dimension/unit per operation occurrence. Quantity is
`{coefficient, scale}` with a canonical nonnegative integer coefficient of at most
12 digits and scale 0 through 9, equal to the unit scale. No binary floats, negative
originals, display-label equivalence, implicit conversion or aggregation is admitted.
Normalization is explicitly null. Every source must exactly match the selected
dimension/unit/quantity; conflicting or missing source knowledge is unresolved.
Zero quantity never creates a no-usage attestation. Unknown/not-committed operation
knowledge or closed/unknown Settlement cannot authorize an original Entry.

Only `allowed` creates one original authorization; `denied` and `unresolved` create
no Entry or application watermark. Negative decisions may gain exact expected-current
successors. Once allowed, the occurrence cannot receive another original decision:
the same semantic payload resolves to its historical decision, and incompatible
payloads reject even before application or while application is unknown. New source
evidence may still register but never changes that immutable decision. Corrections,
late-originals, reopen and adjustments require later profiles; arrivals do not silently
replace facts. The full source set is enforced at recognition, not retroactively
recomputed by BP04 while applying a previously accepted decision.

## BP04 directed application

`begin-application` consumes the exact current allowed decision, same actor/scope,
expected application state and expected occurrence watermark. It appends an attempt
and pending application; it does not create an Entry. Pending/unknown cannot be
retried by changing idempotency keys. Only an absent or proven not-applied application
can begin another attempt of the same immutable decision.

`report-application(applied)` is the synchronous synthetic A-path commit point.
It atomically writes one original Entry, an application claim, occurrence-scoped
watermark, applied application revision and publication intent, or none of them.
Entry data are derived only from the decision and exact projection; BP04 input has
no editable quantity/unit/Entry-kind fields. The Entry retains exact sources, scope,
WorkOrder/run/operation, Capability/Provider, dimension/unit/quantity, occurrence/cut,
decision and application identity. The application binds the decision payload Digest
and the Entry/claim/watermark refs. Watermarks are scoped per original occurrence;
there is no aggregate balance or cross-occurrence arrival ordering.

This is no asynchronous physical writer. It does not model a hidden external commit
whose success report arrived late. A real backend must qualify its durable A/B/C-paths
and unknown knowledge independently; the finite oracle cannot prove crash safety.

An unknown report keeps the decision unavailable for another attempt. Only
`reconcile-application` with the exact protected BP04 input and original observation
can produce applied/not-applied/still-unknown. Applied reconciliation uses the same
atomic Entry path; not-applied permits a new attempt of that same decision. Neither
path issues a replacement recognition decision or infers zero. BP04 does not reevaluate
or edit the already accepted quantity; historical operation authorization expiry
cannot turn recognized usage into a different semantic decision.

Same-owner/idempotency/same-payload replay returns a detached historical result with
no writes. Closed schemas, nested databases, input/source cuts and the request Digest
are rechecked against the replay's own bytes before lookup. Later live lineage or
currentness changes cannot invalidate that historical result; new requests still
pass full live continuity/currentness checks. A supplied matching Digest alone is
insufficient when request or input bytes differ. Different payload conflicts.
BP03R1 and BP04 idempotency namespaces remain
separate. A retry after applied resolves to the existing Entry; no new application
claim or watermark is produced. All operational/maturity output flags remain false.

## Atomicity, bounds and deferred work

Each transition stages all facts, claims, heads, knowledge, replay state, journal and
publication before committing. A late failure leaves the original model unchanged.
Recovery replays immutable input events and restores the same facts and currentness
knowledge without executing a physical side effect. Serial CAS is not real concurrency.

CT01 primitive depth/node/string and 65,536-byte budgets remain in force; CT18 accepts
64 own rows/current refs and a 512 KiB envelope, with the nested CT15 256 KiB limit.
Source/provenance sets contain at most eight references. CT18 history permits 64
events and 8 MiB plus the independently bounded CT14/CT15 bootstrap histories.
Unknown fields, remote schema retrieval, raw payloads and dynamic callbacks reject.

F04.2 correction/reversal/late-original, normalization, Budget, Settlement decisions,
commercial billing, durable storage/reconciliation, complete Provider/execution and
owner composition, full Contract and Application remain independently planned work.
