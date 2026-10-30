# Owner-local service-account mapping candidate

Unissued adapter-private C3 component under the complete accepted r31 package.
[CT199](../../../../plans/CT199_SERVICE_ACCOUNT_MAPPING.md) defines its finite scope;
[the authority assessment](../../../../plans/contract_foundation/SERVICE_ACCOUNT_MAPPING.md)
separates real missing inputs from this local storage behavior.

Each allocated context records one **separately selected existing mapping**, then
at most one reduction-only local restriction. It does not issue canonical identities,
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

## Source integration is blocked

[CT205](../../../../plans/CT205_ROOT_SOURCE_PREREQUISITES.md) records the current
[missing inputs and recovery path](../../../../plans/contract_foundation/ROOT_SOURCE_PREREQUISITES.md).
There is no supplied original Lineage owner/root provisioning, independently
provisioned current trust/read policy, authenticated canonical reader or actual
cross-process source endpoint. Instantiations remain confined to this candidate's
tests. Integration and lawful source-authentication claims are blocked; this does
not erase the local mechanics already proved or prohibit separately scoped
synthetic mechanism work. The original issuer/scope/currentness and authorization
must come from their owners. TLS certificates, local paths/PIDs/object references,
Blueprint acceptance, provider active=true and Repository authorization cannot
by themselves establish those domain facts.

CT205 changes only these readiness documents. Prior current/export 52-test evidence
is reused for unchanged code; no new suite or native/provider run is reported. Both
independent reviews find no necessary issue in the blocker/recovery record; the
implementation status remains blocked.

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

`MappingStorage` takes an independently selected owner SQLite root connection in
explicit transaction mode. Its owner must supply the correct trusted root; the
component cannot authenticate that selection or detect a different self-consistent
root. It accepts neither database paths nor credential messages. The owner retains
connection lifetime. This root is adapter-private storage, not a platform identity,
namespace, new authority or physical fence.

[CT202](../../../../plans/CT202_OWNER_MAPPING_ALLOCATION.md) adds the finite local
allocation producer. `MappingStorage(connection, create=True)` initializes an empty
root once. `allocate(context)` freezes the supplied canonical context, claims its
unique journal in a write transaction if absent, and validates all selected journal
members before commit. If already allocated, it preserves the current journal,
including any restriction. `open(context)` validates an existing allocation without
writing; a missing context fails and never allocates a replacement. A new instance
or connection to the same genuine root, including a disk reopen, selects the same
journal by canonical Context JCS bytes.

`MappingStore` is the returned context journal, bound to that root and its frozen
context. Its former raw-connection/create constructor is removed; there is no
compatibility fallback or per-request database override. Metadata has a unique
context key; event sequence and idempotency are unique within that context. Reads,
budgets, writes, current comparisons and retries all filter by that key. Different
contexts may reuse selectors and idempotency text without sharing journal state.
The root's allocation, journal events, head and unsent intents reside in one SQLite
transaction domain, without a second catalog or per-context physical database.
The private SQL layout changes directly; old unissued candidate databases are not
migrated. The Cut/Command/Binding JSON encoding and source locks are unchanged.

[CT201](../../../../plans/CT201_FIXED_MAPPING_CONNECTION.md)'s connection discipline
continues: the root holds its constructor-selected private connection; root and
journal expose readable `connection` properties without setters/deleters. Internal
transactions and writes use the original private root, not those public getters.
Read-only sources cannot be upgraded by assignment; a closed original connection
fails without fallback. Separate connections to the same actual root remain valid.

This is local storage allocation and encapsulation, not source authentication or a
security boundary against arbitrary same-process Python/SQL. A different owner root
can still claim the same context; its provenance is an independent input. Private
field/method changes, SQL/deserialize/backup rewriting the whole root, underlying
file substitution, restore and restart/reconnection to a different root remain
outside the proof. The exposed raw connection still permits owner SQL operations;
its Python identity and storage bytes do not authenticate the original owner.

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
context fail. Opening/reopening an allocated context checks its persisted anchor. This detects inconsistency
inside owned storage, not an attacker rewriting the entire database and its anchor.
Read-uncommitted, insufficient synchronization, unsafe disk journaling and nested
transactions reject, including unsafe synchronization supplied before construction;
the adapter does not silently change that setting. SQL explicitly uses `main` so
temp tables cannot impersonate it. Durable storage obligations apply to the
disk-backed owner configuration. In-memory `MEMORY` journaling is only an ephemeral
mechanism-fixture profile and supplies no persistence/reopen or power-loss claim.

`read_current(expected_binding, *, expected_storage, candidate_raw=None)` requires the existing complete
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
authenticate the owner root: another root claiming the **same**
context is still outside the proof, and the API cannot establish the expectation's
provenance or authenticity. Those prerequisites remain with the real source owner
and future admitted consumer.

[CT203](../../../../plans/CT203_EXPECTED_MAPPING_ROOT.md) also requires a separate
explicit `expected_storage`: the consumer's previously selected live MappingStorage
root. Its exact type and reference must match the source journal's held root before
any SQLite transaction or source observation. A same-context journal from another
root cannot satisfy that selected root expectation, even if it reports a positive
cut while the intended source is restricted. Missing roots do not default to the
source's own root; None, connections, source objects and subclass claims reject.
All existing callers now pass declared owner variables, without deriving the
expectation from the response or the source's private state.

The comparison is local reference binding, not physical database equivalence or
root authentication. Another MappingStorage wrapper around the same connection or
file is a different live selection and is not automatically an alias. Each lawful
local session, including a reopened database, must explicitly select its own root.
That selection's independent provenance remains a caller responsibility; selecting
both the source and expected root from the same untrusted response still proves
nothing. No durable Root ID, new wire field, registry, trust bootstrap or permission
is created. Real original provisioning, cross-process authentication and root
rotation/restore remain missing.

[CT204](../../../../plans/CT204_PROCESS_OWNED_MAPPING_ROOT.md) records the root's
constructing process. Transaction entry and both public connection getters reject
an inherited root before connection inspection. Transaction exit checks again before
COMMIT; a foreign process propagates an error without inspecting in_transaction,
rolling back or closing the inherited connection. This follows SQLite's
[fork constraint](https://www.sqlite.org/howtocorrupt.html), which requires a child
to open its own connection. The original process continues normally, and a separate
exec interpreter with a freshly opened connection can use the existing allocated
journal and explicit local root.

This PID check is resource lifecycle validation, not authentication, isolation or
a durable Root ID. The owner must still supply a genuinely process-local raw
connection; rewrapping an inherited raw connection, direct SQLite access, private
Python mutation or a fork inside a SQLite call is outside this encapsulation. No
automatic reconnect, trusted-root provisioning, cross-process source protocol,
credential, current trust or governed read is supplied by it.

The guard also cannot intercept sqlite3.Connection finalizers: the
[CPython 3.13 implementation](https://github.com/python/cpython/blob/3.13/Modules/_sqlite/connection.c)
can close a connection during GC or normal interpreter shutdown. The caller must
prevent finalization of an inherited raw connection, for example with a controlled
fork-to-exec/_exit path, or fork before opening connections. General fork-child
normal-exit safety is not established. The tests deliberately do not execute that
unsafe native path; a component API rejection does not resolve raw finalization.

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
rebind first reproduced a failing local observation before the fix. The authoritative
root selection and real source authentication remain missing.

CT202 preserves those 33 checks under the root API and adds eight allocation tests.
Both current and independent 28-file source-export runs pass all 41 tests; exact
candidate double review reports zero necessary findings in both reviews. Only
result documents changed after the tested code; the original tools, source locks
and 39 protected inputs remain unchanged. The pre-change raw constructor counterexample
failed as expected (34 tests, one failure). This demonstrates the new API requirement
and prior reachable source selection, not a proven production authorization bypass.
Root-local allocation does not complete real identity/lineage issuance, root trust,
independent authentication/currentness, publication/audit/governance or C3.

CT203 keeps the previous 41 tests with explicit owner-root variables and adds five
boundary tests. The new unbound-read requirement first failed on the old API (42
tests, one failure). Both current and independent 28-file source-export runs pass
all 46 tests; both exact-candidate reviews report zero necessary findings. The
result-only documentation update leaves tested code and protected inputs unchanged. Root selection is an
independent required input, not an authenticated output of this local component.

CT204 retains the prior 46 checks and adds six process-boundary tests. The pre-fix
fork counterexample failed among 47 tests: the copied expected reference matched,
but the old transaction reached a pure Python connection tripwire. It did not run
SQLite through an inherited child connection. Both current and independent 28-file
source-export runs pass all 52 tests; both independent reviews report zero necessary
findings. The original 46 test method bodies are unchanged by AST comparison.
Result-only documents leave the tested code and 39 protected inputs unchanged.
Tests use bounded owned children and _exit without inherited SQLite finalizers;
a dedicated timeout case verifies owned-child reaping with bounded polling. The
transaction-exit tests use Python recorders, while the fresh exec session exercises
real SQLite disk commits. None supplies real cross-process source authentication.
