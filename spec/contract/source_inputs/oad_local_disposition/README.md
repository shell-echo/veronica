# BP03-local OAD disposition source candidate

This unissued, owner-internal C3 subset produces a bounded local cut from actual
SQLite commits and checks it against the same owner's current transaction snapshot.
It records references to separately issued OADs; it does not issue OADs, authenticate
a caller, provide an A/B source-read endpoint, or authorize an operation.
[CT184](../../../../plans/CT184_OAD_LOCAL_DISPOSITION_SOURCE.md) defines the finite scope.

The sole architecture input is the complete accepted r31 package, with independently
pinned acceptance expectations in [source_binding.json](source_binding.json) and
run.py. Original authority: member01 Operation Authorization, member04 independent
trust/A/B/own disposition and actual consumption, member06 bounded source-read
Handling, and the complete BP03-001-R3/BP03R2-001-R2 decisions. The source/obligation
navigation is [CT183](../../../../plans/contract_foundation/OAD_SOURCE_READ_TRACE.md),
particularly O295–O311 and O320–O333; it cannot add authority to the Blueprint.

```sh
tools/contract/.venv/bin/python -I -S -B spec/contract/source_inputs/oad_local_disposition/run.py
```

The launcher verifies the independently selected r31 accepted package and admitted
runtime/wheels before and after tests. `--tool-root` supports a relocated export
with separately admitted original tools. Only CT01 bounded JSON/JCS/Schema mechanics
and the existing bootstrap/tool verifier are reused; their r26/r30 domain models
are not imported as semantic inputs. CPython 3.13.16 bundles the admitted SQLite
3.53.1 (public domain); no installation, network access, new package or PKI is used.

## Original writer and local transaction

BP03 alone owns OAD committed identity and local restriction/successor knowledge.
`LocalStore` is an internal storage adapter over a caller-owned, exclusively assigned
SQLite connection in explicit transaction mode. SQLite connections/SQL/private
tables are not normalized Contract fields, public Ports or Application-facing APIs.
The adapter neither accepts database paths from a message nor opens a source URL.
Tests allocate their own temporary databases and close all connections. Each
transaction rejects read-uncommitted isolation, insufficient synchronization and
unsafe journal modes before accessing state. Disk stores require rollback journals
or WAL; MEMORY journals are allowed only for ephemeral in-memory databases. SQL
uses the main schema explicitly so temporary tables cannot impersonate the source.

`apply(canonical_command_bytes)` handles `register`, `restrict`, and `supersede`
as local encoding tags. Each transaction validates the complete previous history,
compares the exact expected cut, and commits the event, request idempotency/payload,
unsent publication intent, separate pending expected-audit obligation addressed to
the original Audit Append Authority, and internal committed cut anchor. The local
domain event is not an AuditRecord; only the original Audit Append Authority may
append that record. Both obligations bind the canonical event base independently.
An insert or anchor failure rolls back the whole update. Reopening validates the
stored anchor/history; a missing committed suffix is corruption, not a new current
cut. The anchor detects inconsistency within owned storage, not an attacker rewriting
both the whole database and its anchor. Trust in the original service is still absent.

The context Digest binds one independently selected existing authorization context.
It grants no authority and selects no Grant key or per-Run head. `register` records
an original OAD Ref, not its native authorization outcome or an execution instance.
`supersede` records an explicitly accepted original-owner relation, not inferred
ordering of opaque revision strings. Competing successors, reuse/cycles, reference
Digest rebinding and an unrelated same-logical version are rejected by this finite
profile. Restriction knowledge is never erased by retry or successor. A successor's
own local status cannot restore its predecessor or prove its upstream authorization.

An exact idempotent retry returns the original historical receipt; a different
payload conflicts. The current store is unchanged. Publication intents remain
unsent and expected-audit obligations remain pending; this candidate performs no
Outbox delivery, AuditRecord append/acknowledgment, reconciliation, Inbox settlement
or external effect.

## Cut production and consumption

`snapshot()` returns canonical bytes of the entire bounded owner-local journal.
`verify_cut(raw, expected_context=..., expected_cut=..., requested=...)` independently
checks bytes, authority, Ref, context, ordered history, predecessor comparisons,
request/intent/expected-audit bindings and the exact expected cut. That expected cut must come from
an independent original source; copying a Digest from the candidate authenticates
nothing. `check_current(raw, requested)` obtains the expected cut from an actual
current local transaction snapshot rather than a caller's reported-current flag.

Results are `unknown`, `restricted`, `superseded`, or `no-local-restriction`, plus
the exact cut Digest. These are finite local codec results, not Kernel outcome
extensions. `no-local-restriction` says only that this journal has no such knowledge
through that cut. It proves neither a native authorized outcome, complete original
input currentness, nor future nonrevocation. Reading after a restriction invalidates
an old candidate in the local current consumer. A historical pure verification stays
historical and cannot authorize a later effect.

`read_current(exact_ref)` directly reads this same actual owner-local transaction
without requiring the caller to obtain a full cut first. The adapter freezes and
validates the requested Ref, validates the entire committed journal and anchor,
and returns only the existing `LocalDisposition(disposition, cut_digest)`. Other
OAD references, publication intents and expected-audit obligations remain inside
the adapter. Damage anywhere in that journal still rejects the read; it does not
filter away an unrelated damaged event. An owner-assigned read-only SQLite
connection can use this method without domain writes. A later commit requires
a new read; even a concurrent WAL commit does not turn one snapshot into a fence.
[CT185](../../../../plans/CT185_OAD_DIRECT_CURRENT_READ.md) defines this finite scope.

This is an **internal result only**, including its cut Digest and unknown/known
distinction. Neither it nor a full journal is a lawful A representation or a proof
of OAD issuance/commitment. There is no new request/response wire, authentication
result, public endpoint, authorization or selective-disclosure proof. External
exposure could leak existence or other protected facts and requires separately
implemented independent governance, reader admission and original disclosure
constraints. The method does not bypass any of those missing A/B prerequisites.

Full local journal snapshots can contain other OAD references and pending intent
metadata. They are exclusively owner-internal, **not a lawful minimum A/B response**.
This work does not solve lawful selective disclosure or release any protected native
payload. A future cross-boundary reader must independently establish governance
trust, actual actor/reader authentication, current policy, original-owner disclosure,
the exact permitted representation, response/request bindings, and actual-disclosure
revalidation. A remains closed and needs no new DHD/OAD; B still needs complete
OAD-specific Handling and no second OAD. No metadata-public or internal-read exemption
is created. Initial WorkOrder/root admission receives no extra OAD requirement.

## Validation boundary and remaining work

### Known acquisition-dependency structure

[CT186](../../../../plans/CT186_OAD_SOURCE_ACQUISITION_PLAN.md) adds the internal
`source_plan.acquisition_order(dependencies, required=..., blocked=...)` worklist
helper. Mature standard-library `graphlib.TopologicalSorter` handles cycles and
ordering. The adapter rejects missing declared sources, direct/indirect cycles,
known blocked unadmitted outputs, duplicate edges/selections, unrelated nodes and
resource overflow. graphlib's implicit predecessor nodes cannot become invented
independent roots. Plain dict/tuple metadata stays bounded and is not mutated;
there is no provider callback, network call, database access or data disclosure.

Names are private ASCII scheduling labels, **not typed source Refs, authorities,
policy epochs or trusted identities**. Required inputs and blocked outputs must
be independently and completely specified by future trusted composition for its
query; that producer is not implemented. A successful tuple is only an order for
the declared graph. A hidden edge, mislabeled provider, omitted real requirement,
wrong query/scope or false terminal declaration cannot be detected by this helper.
It does not prove the graph's provenance/completeness, independence, legitimate
acquisition, reader authentication, current policy or legal A/B admission.

In particular, no extra Handling/OAD is required by the helper for A, no second
OAD or mandatory A call for B is introduced, and no external original owner is
added to A's closed set. Scheduling a separately acquired privacy/lifecycle/export
input does not route it through A or make DHA/DCA its writer. Existing internal
reader behavior is unchanged. Do not turn this structural preflight into a read
permission or a source-proof wrapper; true cross-boundary reads remain blocked.

Tests use synthetic references and owner-local transitions, not actual issued OADs
or source authentication. They exercise rollback, persistence/restart, actual SQLite
two-connection competition and shared-cache dirty-read rejection, unsafe journal/
synchronization drift, pending audit obligations, exact history, tampering/omission,
replay, identity/context
binding, resource limits and alias isolation. Database restart and transaction tests
are not power-loss qualification or production concurrency/performance guarantees.

Existing Grant/r30 and Environment/r29 sources and all previous traces retain their
locks/results. This candidate is not wired into those reported-byte models and does
not remove any of their seven unproven obligations. Independent governance and legal
authenticated current supply remain blocked; C2/U2/C3 overall, C4–C7, formal Contract,
Application and all platform Gates remain open. No AcceptanceRecord, Witness or
EvidenceBundle is issued by this launcher or these tests.
