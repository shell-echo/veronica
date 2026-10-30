# Owner-local service-account mapping candidate

Unissued adapter-private C3 component under the complete accepted r31 package.
[CT199](../../../../plans/CT199_SERVICE_ACCOUNT_MAPPING.md) defines its finite scope;
[the authority assessment](../../../../plans/contract_foundation/SERVICE_ACCOUNT_MAPPING.md)
separates real missing inputs from this local storage behavior.

This candidate records one **separately selected existing mapping**, then at most
one reduction-only local restriction. It does not issue canonical identities,
authenticate a reader or credential, verify the original mapping's legitimacy,
or grant a governance operation. All tests supply synthetic original identities
and relationships. Actual SQLite commits/current reads prove local mechanics only.

```sh
tools/contract/artifacts/runtime/python/bin/python3.13 -I -S -B spec/contract/source_inputs/service_account_mapping/run.py
```

The launcher checks the independently fixed accepted r31 tuple and the previously
admitted runtime/wheels before and after tests. `--tool-root` supports source export
with separately admitted original tools. It reuses only the exact pinned OAD
launcher's accepted-package/tool verification and CT01 JSON/JCS/Schema mechanics,
not BP03's local disposition model or any r26/r29/r30 domain predicate. No packages,
services, native Keycloak calls, credentials or new toolchain are introduced.

## Original authority and private encoding

The entire r31 package is authoritative. Member00 owns canonical tuples,
product-scoped lineage and actor non-grant; member01 assigns local identity mappings
to Lineage Authority; member04 keeps independent authentication/governance/current
prerequisites separate; member08 requires immutable revisions, expected-current
comparison and local durable publication membership. Neither a literal authority
name nor this source_binding.json authenticates a running Lineage service.

The closed local profile has three ordinary canonical identity tuples
`{space, namespace_owner, local_identity}` for an already supplied BusinessApplication
projection, ClientApplication and ClientApplicationServicePrincipal. Profile spaces
are exactly those three names, owner `Lineage Authority`; these are proposed private
encoding choices, not an issued namespace registry or public Contract. Tenant and
Principal fields are forbidden. Parent legitimacy and actual namespace claims still
require the original Lineage registry; this component checks only the fixed supplied
tuple and must not turn a synthetic context into an authenticated actor.

External `{issuer, subject, client_id, audience}` is an adapter-private **exact
selector**. These values never become a platform identity, namespace owner, permission
or dynamic source URL. This finite text profile requires NFC, 1–256 characters, no
Unicode Cc control characters or wildcard; it performs no trimming, case folding or URL
normalization. Equal external subjects in different ClientApplications do not merge.
The `observed_at` integer is an observation, not trusted currentness or ordering;
`source_digest` links a separately supplied record but does not authenticate it.

`local.schema.json` defines bounded canonical JCS bytes, two command actions
`record`/`restrict`, and at most two events. These are local codec tags, not new
Kernel types or lifecycle outcomes. No restore/migration/rotation semantics are
inferred. A new identity or store cannot be used to bypass a known restriction.

## Local transaction and current observation

`MappingStore` takes an exclusively assigned owner SQLite connection in explicit
transaction mode and an independently selected exact context. The original owner
must bind that stable context to the correct storage resource. This component cannot
validate that assignment or detect a caller opening a fresh unrelated database;
it is not a source-authentication boundary. It accepts neither credential messages
nor database paths. Connection lifetime belongs to its owner.

[CT201](../../../../plans/CT201_FIXED_MAPPING_CONNECTION.md) pins the instance to
that constructor-selected connection. The public `connection` property is readable
without a setter/deleter; transaction, snapshot and apply use the private selected
connection directly. A public attribute assignment cannot replace a restricted
source with a same-context journal, upgrade a read-only source or supply a fallback
after closure. Separate connections to the same genuine database remain valid.

This is instance encapsulation, not persistent storage allocation or a security
boundary against arbitrary same-process Python/SQL. A new same-context instance,
private-field/method changes, whole-database SQL/deserialize/backup replacement,
underlying file substitution, restore and restart/reconnection assignment remain
outside this proof. The exposed raw connection still permits owner SQL operations;
its Python identity is not a platform source identity, authority or physical fence.

The first `record` requires the empty cut and claims the sole mapping in this
journal. The optional `restrict` binds that same complete mapping and the exact
previous cut. The immutable event, request/idempotency uniqueness, context/lineage
link, local head anchor and unsent publication intent commit together. SQL/anchor
failure rolls back all members. The complete new cut is read back inside the write
transaction before success, so an ignored or rewritten INSERT also rolls back.
This is a **local** uniqueness/current claim, not a
global namespace claim or canonical identity issuance. The pending intent is not
a complete TransactionalOutboxEntry; publication, audit, delivery and settlement
are not implemented or closed by it.

All reads validate the complete committed journal and its anchor in the same
transaction. Missing suffixes, changed event/request/intent bindings or mismatched
context fail. Reopening checks the persisted anchor. This detects inconsistency
inside owned storage, not an attacker rewriting the entire database and its anchor.
Read-uncommitted, insufficient synchronization, unsafe disk journaling and nested
transactions reject, including unsafe synchronization supplied before construction;
the adapter does not silently change that setting. SQL explicitly uses `main` so
temp tables cannot impersonate it. Durable storage obligations apply to the
disk-backed owner configuration. In-memory `MEMORY` journaling is only an ephemeral
mechanism-fixture profile and supplies no persistence/reopen or power-loss claim.

`read_current(expected_binding, *, candidate_raw=None)` requires the existing complete
`{context, selector}` Binding shape. The caller must independently select its
canonical context and exact external selector; the reader never fills a missing
context from the selected store or response. It freezes that whole input, rejects
any canonical-context difference before opening a SQLite transaction or observing
source state, and passes the explicit expected context/selector to the existing
current-cut verifier. Selector-only calls are removed from this unissued private
API; no compatibility fallback, new wire shape or routing registry is introduced.

Two ClientApplications can have identical external selectors. Each correct full
binding can match its own local source; a source for the other context cannot
satisfy that request, even if the intended source is restricted. This does not
validate physical source assignment: another database claiming the **same**
context is still outside the proof, and the API cannot establish the expectation's
provenance or authenticity. Those prerequisites remain with the real source owner
and future admitted consumer.

The read returns only frozen
`LocalMatch(disposition, cut_digest)`. Its private states are `unrecorded`,
`mapping-mismatch`, `restricted` and `local-binding-match`. Only the final state
means that **this local cut** records the exact supplied selector without a known
local restriction; it grants nothing. It returns no actor, native original payload,
authentication result or policy. Exposing these distinctions externally could leak
existence and requires separately implemented reader/disclosure admission.

Supplying a historical cut compares it with the actual current local transaction;
a later restriction invalidates it. Pure `verify_cut` requires a separately supplied
expected context/cut and is historical consistency only. Copying a cut's own Digest
cannot establish trust/currentness. Retrying an identical old `record` returns its
historical receipt and never changes the restricted current state. A WAL read can
retain an earlier snapshot while another connection commits; it is not a fence
for future consumption. A subsequent action must re-read/revalidate its real inputs.

## Verification and remaining inputs

Tests cover independent selected bytes and normal local matches, all four selector
dimensions, missing/cross-context/extra actor fields, case/space/NFC handling,
restriction and replay, stale cuts, corrupted committed suffix/intent/head,
idempotency conflicts, transaction rollback, disk reopen, two-connection competition,
WAL snapshots, read-only connections, unsafe modes, temp-table shadowing and alias
isolation. They are offline synthetic-domain tests with real SQLite behavior; no
actual provider, original Lineage service, credential verification or governance
writer is exercised. They do not qualify power-loss or production performance.

CT198's temporary provider `active=true` still cannot supply a mapping, current
Lineage validity, independent trust or BP03 authorization. Legitimate original
mapping issuance, parent/namespace validation, independently authenticated source
reads, expiry/nonrevocation/rotation evidence, credential verification, BP03 trust/
policy and governance-write admission remain missing. Existing r26 Lineage fixtures,
r29 Environment, r30 Grant and r31 BP03 sources retain their locks and results.
No Gate, formal Contract, Application admission, A/B lawful read or C3 completion
is issued by this candidate or its tests.

The owner-local writer and current-cut foundation was validated by CT199, including
strict original-string controls, pre-construction unsafe-mode rejection and
transactional write-readback. [CT200](../../../../plans/CT200_BOUND_MAPPING_READ.md)
adds explicit complete read expectations and cross-context/alias coverage. Its
28-test suite passes both in the current tree and a 28-file source export without
Git/caches; the original writer/concurrency/rollback assertions remain covered.
Both CT200 independent reviews found no necessary findings in that increment. Schema,
source bindings and original helper/tool inputs are unchanged. This remains synthetic-domain validation with real
SQLite transactions, not real source authentication or governance admission.

CT201 adds five stateful connection-binding tests while retaining all 28 preceding
assertions. Both current and independent 28-file source-export runs pass all 33 tests;
both independent reviews report no necessary findings. Protected inputs, schema,
source bindings and tested code bytes are unchanged. The same-context restricted/unrestricted
rebind first reproduced a failing local observation before the fix. Persistent
allocation and real source authentication remain missing.
