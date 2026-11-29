# r36 Memory content declarations

This unissued private candidate implements finite content relations for the two
Memory concepts already allocated to BP01 Context Authority. It does not issue a
public Contract, source fact, current proof, permission, execution or Gate result.
The [mapping](../../../../plans/contract_foundation/R36_MEMORY_CONTENT.md) binds
accepted r36 and records remaining mandatory C3 work.

`encode/decode('Record'|'Cut', ...)` use the admitted bounded JSON parser, JSON
Schema 2020-12 and RFC8785. Each canonical JSON object is at most 65,536 bytes,
maximum depth 32 under the existing codec's exact primitive/budget rules. A record
retains exact original refs/cuts/lineage/representation and maximum/declared
subject, purpose and scope bounds. Declared bounds must be an exact subset of
maxima. One original fact cannot declare conflicting original lineages, including
across a cut's records. Different representations of that same fact are allowed.

The finite material profile is text/plain UTF8, at most 16,384 code points and
subject to the total byte budget. Its exact UTF8 SHA256 is checked, including
empty text, whitespace, combining characters and control characters. Payload
text and narrative omissions/uncertainty/reason are preserved verbatim. Structural
identity/labels require NFC, no outer whitespace, wildcard or Cc/Cs characters;
there is no case folding, trimming, identifier parsing or version sorting.
These are private validation bounds, not OS isolation or platform limits.

A record has a version identity. A cut has its own unversioned immutable identity,
ordered exact record-version refs, declared bounds, bound consumer and explicit
representation/loss/omissions/uncertainty; it has no current/head alias. Both have
separate keys of kind, BP01 owner, exact Context allocation and full logical
identity; revisions and payload Digests are outside the key. Labels are only
declarations, never authentication or authority over original facts/BP03.

`compare(kind, raw, record_contents=(), expected_raw=..., expected_records=(),
expected_ref=..., expected_key=..., actual_key=...)` requires immutable canonical
bytes for root, independently selected full Ref, expected key and actual routing
key. Cut record frames are exact tuples of at most 32 complete records; the total
closure budget is 2 MiB on each side. Both actual and expected closures are
validated before equality. Missing/extra/duplicate/reordered/conflicting members,
reference/version rebinding or a projected root are rejected. Cut bounds must be
covered by the selected records' declared bounds; lawful cross-lineage access
is still unproven. The caller must select the expected inputs independently;
equality cannot establish that selection's provenance or independence.

Every comparison returns immutable bytes plus `content_matches=True`,
`unresolved=True`, `usable=False` and seven source/current/read/use/execution/
Witness/Gate flags false. Repetition grants nothing. Known source labels do not
prove original identity, integrity protection, issuer role, source currentness or
permission; declared loss consistency does not prove fidelity/completeness.
Creating or comparing these bytes does not authorize a cut, dispatch, grant use,
data release or physical effect. Projection provenance still requires its
original exact source, not a framework store/vector result masquerading as truth.

No registration, permanent claim, absence/CAS/current slot, fixed-bounds successor
or import lifecycle, merge target transaction, idempotency/publication/recovery,
BP03 applicability, ordinary lawful read or new-use revalidation is implemented
here. They remain mandatory C3. M1–M7 are not marked executed. Old r27/r28/r34
components/pins retain their old scopes. Installation/execution remain closed.

Run only the repository offline synthetic suite with the existing exact tool view:

```sh
/usr/bin/python3 -I -S -B spec/contract/source_inputs/memory_r36/run.py \
  --tool-root plans/contract_foundation/.checks/ct319-20261117/admitted-tools
```

The launcher verifies the full existing lock/archive/runtime/wheel RECORD/site and
accepted-r36 tuple before and after the isolated child. No install or network is
performed; these checks do not prove race-free isolation or a trusted producer.


## Transaction relation

`memory_tx.Registry` is an in-memory SQLite relation model. It atomically records
record absence/current revisions, fixed bounds, cut ordered manifests, request
payload dispositions and publication intents. Successors use exact CAS; merge
writes only the target and validates source cuts. Replaying an identical request
returns its recorded result, while changed payload, stale targets and unknown
members fail closed. Publication acknowledgement may be retried from the
recorded outbox intent without creating a second fact. Request identity and its
operation context (target, expected revision, bounds, manifest or source cuts) are
part of the allocation-scoped idempotency fingerprint; merge results retain an
immutable disposition containing expected revision, bounds and exact source cuts. `None` required inputs
return unresolved. SQLite `:memory:` and these tests do not prove disk durability,
crash recovery, cross-process fencing or actual producer authority.

`Registry(database=path)` is the bounded file-backed recovery seam. After `close()`
and a fresh open, committed records, immutable revisions, cuts, request dispositions
and pending or published outbox intents remain available for exact replay, successor
CAS and publication retry. This proves only the SQLite process-level reopen relation;
it does not prove fsync, media survival, crash ordering, cross-process fencing,
distributed durability or a trusted producer. An explicit non-empty string database
path is required, and the default remains `:memory:` for the synthetic suite.

An exact cut retry checks the stored request, immutable ordered manifest, referenced
revisions and original publication intent in one SQLite transaction. It preserves
the intent's recorded pending or published state. Missing or conflicting history
rejects the retry without reconstructing the cut or intent. These local states
describe the SQLite model. Delivery and acknowledgement require their own evidence.

The file-backed process durability profile selects SQLite WAL with `synchronous=FULL` and a
bounded WAL checkpoint on close. A committed request remains replayable after a writer exits
through `os._exit` in the isolated fixture, and the profile is inspectable through
`durability_profile()`. This is process-level SQLite evidence only; it does not establish
power-loss, media, filesystem, cross-host, or production durability.

## Per-consumer revalidation

`memory_use.revalidate` binds one exact cut and ordered record refs to a new
purpose, lineage and representation. It requires one current source watermark
per selected record, all nine BP03 predicate snapshots (`privacy`, `consent`,
`retention`, `deletion`, `classification`, `retrieval`, `export`, `isolation`,
`audit`) with `allowed` status, and an independent lawful-read observation.
Revoked, deleted, expired, unavailable or unknown sources; missing predicates or
watermarks; cut/manifest drift; and purpose/lineage/representation changes block
or remain unresolved. A complete revalidation returns `revalidated` while still
leaving `unresolved=True`, `eligible=False`, and all read/use flags false.
Repeated calls do not refresh observations or grant permission. This is a finite
relation model; it does not authenticate source owners, prove currentness, issue
ordinary read authorization, or execute data release/effects.

## Source evidence binding

`source_evidence.verify` compares an independently selected ordered tuple of
source evidence to the actual tuple and exact record/cut refs. Each item binds a
source role, issuer label, mechanism, integrity Digest, `current` status and
boolean lawful disclosure proof. Missing, duplicate, foreign, reordered, drifted,
revoked, stale, unavailable or unknown evidence fails closed. A complete match
returns only `revalidated/unresolved`; labels do not authenticate a real issuer,
mechanism, source currentness or ordinary read.

## Cross-product import boundary

`import_boundary.validate` checks the M7 import tuple independently: source allocation,
identity, revision, ref, lineage and provenance remain exact, while the destination gets a
different allocation and identity. Source currentness, lawful disclosure and explicit import
authorization are separate boolean inputs. A complete match returns only a revalidated
checkpoint with `destination_new=True`; it does not apply a destination write, reparent the
source, read or release bytes, or authorize use. Same-allocation/identity reuse, drift,
revoked/stale/unknown/unauthorized inputs and malformed or wildcard values fail closed.

## Read admission composition

`read_admission_composition.compose` requires the CT340 admission decision to bind its exact
target cut, purpose and representation to the CT339 declared consumer purpose/representation,
along with request and consumer references to the evidence and consumer checkpoint. Admission
validation runs first; evidence coverage/currentness/lawful
disclosure runs before consumer BP03/current/lawful-read revalidation. A complete composition
returns only a revalidated checkpoint. It never returns bytes or changes the read/use flags;
only `outcome='allowed'` may enter the composition; denied/unresolved admission, admission
drift, evidence failure, consumer failure, cache/heartbeat input and malformed values fail
closed in that order.
