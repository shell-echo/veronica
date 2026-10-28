# CT04 fact ownership and observation candidate

Unissued static F00.4 Contract foundation. It preserves exact architecture rules
and checks explicitly supplied finite fixture bindings. No source fact, operation,
replay, retention/deletion decision, runtime transaction, Gate or surface is issued.

## Authority and read-only reuse

The sole semantic input is [accepted r26](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/README.md).
Blueprint Digest is sha256:2130410c3377807a2641190bd106d968df31c6a1ad19efa87cc682cdfff91bc2.
The externally owner-selected authority is veronica-repository-owner; record identity
is a8edc184-1235-4ca3-b0c8-d7db8e53f2ad; record Digest is
sha256:e5c21c88b90275693570a47477cb40fa0614eeeabddd09223748da5a851ccde3.
These values are existing selections, not trust created by this validator.

run.py checks the exact CT03 launcher bytes before execution, then reuses its pinned
CT02 tool bootstrap and strict accepted r26 verifier. The complete extracted runtime
and installed packages are checked against the nine locked cached archives before
and after candidate execution. Existing CPython 3.13.16/Darwin arm64 and eight package
versions stay unchanged. Isolated -I -S -B startup, explicit verified site path and a
minimal child environment prevent normal cwd/PYTHONPATH/.pth injection. No network,
setup, installation, extraction, dependency change or tool mutation is involved.

| Read-only source/helper | SHA-256 |
|---|---|
| surface_v1/run.py | c345ea04a1f02d1fd64823087c7336f1a5637c6c63866d044ee4bda726b81af9 |
| lineage_v1/validate_lineage.py | f88989b2d9451f07f8df53ecd31c89afec1b417c6e743635afd82a8c947ee228 |
| r26 member 01 | 18caf78addca38f0acfe4d18a8024a64fa2a782c65e11007882202506277fe4e |
| r26 member 02 | db822ea697ce33bfc96f5cf1dacb3095c8a848d3b1b203a7a38e059c2263b072 |
| r26 member 06 | 5e8efabbf02e6c52d7de6e9027db8ae3763e36df23ceaa2bb647d72904ea1d3f |
| r26 member 08 | 5ebc3c5833e8b34259ba464c4bbbd6adaea3f8cf46d1e28641a2df26cb6cd21b |
| r26 member 11 | 270da38d347071662f9e21be49341cd9860b6ff0ee8c9763136811e050af36d2 |

CT03 transitively pins CT02 run.py, r26 verifier and CT01 helper/schema/tool lock;
see [CT03 input boundary](../surface_v1/README.md). Catalog construction separately
checks member 01 bytes. Strict accepted-package verification binds all other member
bytes before any supported run. No historical revision or Git object is an input.

## Surface and encoding

Proposed surface ct04.composition-foundation has only offline Contract validators
as consumers and proposes internal_governed. Versions ct04-source-tables-v1 and
ct04-fixtures-v1 name this candidate encoding, not issued immutable ContractRevision
identities or public APIs. JSON key order is transport-only. Source-table rows and
explicit source-cut arrays preserve order; no universal causal/global order follows.

Fixture refs are closed id/revision/digest triples, resolved against a detached
synthetic source inventory. They are not a new FactVersionRef union, namespace,
production type registry or Digest codec; the supplied Digests are oracle labels,
not hashes of arbitrary dictionaries. Fixture transaction equality is a static
co-location assertion, not evidence of a database transaction. Likewise availability,
policy, classification and transform labels do not authenticate facts or decisions.

## Source-to-check and deferred obligation trace

| Accepted source | Machine coverage here | Remaining owning work |
|---|---|---|
| Member 01 Purpose and logical context/fact authority matrix | Exact 15-row/five-column catalog including all minimum atomic members and convergence; all rows/columns tested | Distributed/sharded authority-key serialization; every refined domain schema and real transaction belongs to its domain slice |
| Member 01 Writer exclusion rules | All six full bullet texts preserved; wrong publication/Inbox/Audit/Recording/event writers reject; explicit provider/gateway/reconciler/projection probes | Original BusinessApplication facts versus verified projections remain F00.1/F03; actual authorization and physical actor identity are not verified here |
| Member 01 Cross-context consistency patterns | All seven rows/columns; source+Outbox grouping, final receipt grouping, exact source cuts, unknown retry/storage/projection probes | Real saga steps/compensations, transport idempotency, dispatch reconciliation, Artifact staging/eligibility and revocation/drain remain F01-F08 |
| Member 01 Failure convergence matrix | All 11 rows/columns unchanged; replay preserves prior outcome; no timeout-as-not-dispatched, false zero, storage-as-delivery or exporter-as-state | Fault injection and runtime convergence for each failure point listed below |
| Member 01 Information layers and negative fixtures | All four layers/six columns and all four negative rows; every substitution tested; recording/audit/telemetry/projection negative probes | Authentic append sources, protected evidence, real replay, access, retention/deletion and missing-append reconciliation |
| Member 08 scope/invariant writers and Publication/incoming application | Source owner owns source+Outbox; Inbox Reliability Authority owns attempt; consumer owner owns final receipt/successor/watermark; one transaction label; exact declared message/payload/result | Full immutable Outbox/attempt/receipt schemas, causal/idempotency/authorization/handling bindings, durable commit/CAS and delivery protocol remain F07.1 |
| Member 01 Audit row | Exact action binding, local action/record grouping or cross-context durable expected obligation in the action transaction with separate later append; missing append is visible | Real action/record transaction, durable obligation persistence, alerting and reconciliation; Audit never applies the domain change |
| Member 01 Recording row/layer | Exact cut/watermark, integrity/classification/transform/gaps/duplicates; unavailable/partial cannot claim completeness; regeneration requires declared sources and transform available | Digest verification of actual segment bytes, immutable append/index, actual transform equivalence, missing data and policy-governed redaction |
| Member 08 Platform events | Exact declared stream/cursor/source cut/payload Digest/retention/projection version/gaps/duplicates/reorder/replay bindings; no global ordering or source-state creation | Full event append identity/sequence uniqueness and monotonicity, real replay eligibility, retention and operational procedures remain F07.7 |
| Member 08 Observability/telemetry | Export failure never changes state; observations do not finalize unresolved usage; complete source rule text preserves diagnostic limits | Actual propagation, optional model fields, latency, no-export-before-queue, redaction, export isolation and technical-usage projection remain F07.8/F05 |
| Member 02 Execution boundary | Recording/callback/audit are not execution state; publication grouping preserves one source owner | Actual state transitions, expected-absent/current CAS, control/recovery and audit-order independence remain F01 |
| Member 06 Retention/hold/deletion | Explicit rejection of permanent-Digest retention, single-copy completion, absence-as-completion and retention-not-required-as-authorization | Exact current policy/classification/hold/authorization, copy closure, minimum permitted causal retention, tombstones and physical completion remain F05/F07 |
| Member 11 Blueprint acceptance versus maturity | Non-grant report flags and separate candidate identity | Full ContractRevision/ConformanceSuite/Gates and Application remain future work |

Broad member-01 context labels never override the refined source/receipt writers in
member 08 or the domain owners in members 02-12. Concrete bundle examples are limited
to Lineage and Identity, Execution, and Context and Workspace. The full other-context
rows are preserved for source fidelity, not promoted into incomplete runtime APIs.

Every failure-matrix obligation remains explicitly assigned:

| Failure point | Static treatment | Required runtime proof still deferred |
|---|---|---|
| Before local commit | Source rule preserves no-success and at-most-one result | Owner transaction/idempotency and crash test |
| Commit before publication | Same source/owner/transaction grouping | Durable Outbox plus publish/blocked convergence |
| Delivered message, acknowledgement lost | Exact prior receipt/payload/result survives replay | Atomic final receipt and no repeated side effect |
| External request possibly crossed boundary | Unsafe-retry shortcut rejects | Dispatch attempt, Lease/fencing and governed observation |
| Conflicting/late Provider result | Full fail-closed rule retained | Dispatch observation/current-outcome conflict matrix |
| Revocation during work | Full block/drain/history rule retained | Current authority at action boundary and drain/cancel |
| Worker dies after checkpoint | Complete recovery input rule retained | Non-stale state/checkpoint/source/side-effect cuts |
| Stored Artifact without eligibility | Storage-to-eligibility shortcut rejects | Staging cleanup and Artifact Authority eligibility |
| Usage arrives after closure | No-usage shortcut rejects; full reopen rule retained | Accounting append correction/reopening/finalization |
| Audit/Recording exporter unavailable | Missing audit or partial/unavailable recording stays visible | Durable append obligation, reconciliation and alerts |
| Telemetry exporter unavailable | State-change inference rejects | Isolated exporter and diagnosis/operability degradation |

These deferred observations are required for later protocol/Application claims;
passing static cases does not establish them. [ENCODING.md](ENCODING.md) gives the
exact bounded checker interface and source-key rules.

## Run and relocate

Use the admitted local tools/cache from repository root:

```sh
env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/python3 -I -S -B spec/contract/candidates/composition_v1/run.py fixtures
env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/python3 -I -S -B spec/contract/candidates/composition_v1/run.py tests
```

The current suite has 56 fixtures and 34 unit tests. Reports always set
platform_gate=false, operation_authorized=false and state_changed=false.
A no-Git export includes identity_v1, lineage_v1, surface_v1 and composition_v1,
the full selected r26 package and tools/contract source/lock. Use
--tool-root /absolute/path/to/tools/contract before the mode to select the separately
admitted exact tool tree/cache. The candidate cannot select that path. Missing input,
source/tool drift or failed accepted consumption stops execution. No runtime binaries
need be committed; this slice does not install a different platform's environment.

## Remaining risk

Host Python/OS, reviewed source and exclusive filesystem ownership must be trusted.
Pre/post checks detect ordinary drift but cannot defeat malicious concurrent file
replacement. CT01's flat CBOR and publisher-provenance limitations remain. Finite
fixture declarations prove neither actual authority/currentness nor complete runtime
semantics. Full F00 composition, F01-F11, Contract conformance/Gate and Application
remain separate deliverables.
