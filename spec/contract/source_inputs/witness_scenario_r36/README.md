# Finite r36 native Scenario content candidate

An unissued private C3 component selected against the complete accepted r36 package,
all sixty effective ADRs and an independently fixed outside acceptance tuple. This
is a separate profile: the old `witness_branch_design` r34 component, its launcher,
schemas and evidence remain unchanged. This is not a pin-only migration, a current
Contract issuance, a Scenario registration, source authentication or permission.
The [plan](../../../../plans/CT319_R36_NATIVE_SCENARIO.md) and
[field mapping](../../../../plans/contract_foundation/R36_NATIVE_SCENARIO.md)
state its scope and remaining obligations.

Reuse is deliberate: the finite branch/row/whole-closure algorithms and derived
regression fixtures come from CT281/282. Their small domain adapters are copied
into this separately selected profile so the fixed r34 dependency chain cannot
silently change meaning. Mature JSON Schema 2020-12, strict bounded JSON and RFC8785
remain the existing admitted implementations. This duplicate private adapter is a
maintenance cost until C4 chooses a unique implementation; no general JSON, schema,
CBOR or calendar framework is introduced.

`branch.py` validates each observation/outcome/unresolved/effect against its own
owner, boundary and subject. Negative/fault designs require prohibited effects;
explicit unmapped absence remains a gap. `scenario.py` validates typed root,
branch and coverage-row canonical frames, exact member Digests and order, all
bidirectional object/obligation links, declared subjects/lineage, two distinct
product designs, four MCP/Skill scope designs, fifteen selected Kernel rows and
positive/negative plus durable-fault information-layer requirements. These are
finite declared designs, not proof of real required coverage or two independent
real implementations. An empty public target list waives no Kernel row.

Every frame is at most 64 KiB/depth32; at most64 branches and exactly15 rows sum
with the root to at most2 MiB. Only the two fixed local schemas resolve; remote
retrieval is forbidden. Setup is ordered, counts are exact integers and native
window endpoints are strict Gregorian UTC seconds with lower < upper. These
content budgets are not OS resource controls. `scenario_ref` accepts only complete
validated closure, never an arbitrary root dictionary or incomplete members.

The native root explicitly selects `finite-kernel-r36-v1`, its window requirement
`required` or `optional`, and `proleptic-gregorian-utc-seconds-v1`. `validity` is a
window or explicit null. Required+null is representable incomplete design content;
new use remains unresolved/blocked. Optional+null adds no time prerequisite.
Optional with a declared window still constrains new use. Endpoints remain
unresolved because r36 defines no global inclusivity. The selected profile and
window cannot override another owner's validity or create trusted time.

`native.compare` validates both actual and independently selected expected complete
root/branch/row closures, then calls CT317 on exact Ref, logical authority key,
whole root bytes and known permanent-version claims. Child bytes are transitively
bound by root Digests. The expected Ref is independently supplied and must equal
the fully validated expected root. The caller must independently select that
entire expected closure before receiving actual input; equality does not prove
selection independence or lawful acquisition. Known claims are neither a complete
store nor authenticated registration. No version ordering or Scenario current head
is introduced.

`native.design` extracts profile/window only after full native validation.
`native.assess` joins both complete independently selected native designs and one
separately selected occurrence to actual CT318 `window.assess`. UTC seconds are
computed by integer day/second arithmetic from epoch, without host-clock reads,
floating timestamp, timezone inference or normalization. The caller supplies the
time claim in that exact domain with bound consumer/occurrence/phase/sample. It
still must establish governed provenance and freshness independently. Content
extraction does not authenticate profile authority, clock, source or original
current inputs. Returned CT317/CT318 results keep their original conservative
unproven lists and seven permission flags false; replay cannot refresh them.

New assessment/execution/repetition/proof consumption differs from historical
comparison, in-flight observation, stop/cleanup/recovery. Existing controls and
stopping rules remain required, with no automatic cancellation/restoration,
historical rewrite, Kernel waiver or override. Ordinary Handling, final OAD,
source disclosure and limited OAD A/B, source trust, original input currentness,
actual boundary, atomic registration/idempotency/publication/audit/recovery and
Applicability/verdict/Gate remain separate C3 work, as does full C2/C3 closure.
S1–20 and the49 r36 architecture cases are not executed by these synthetic tests.

Run only with the exact repository-private admitted tool view:

```sh
/usr/bin/python3 -I -S -B spec/contract/source_inputs/witness_scenario_r36/run.py --tool-root /absolute/path/to/admitted-tools
```

The host stdlib verifies current lock, all nine archive hashes/sizes, runtime tree,
wheel RECORD and installed site before supplier import and again after validation.
The child uses isolated/no-site/no-bytecode Python, explicit paths and minimal env.
This is offline repository artifact validation under the existing bounded tool
admission, not real Scenario/SDK/VM/security software/platform execution. The old
external workspace is only a candidate byte source, never architecture authority;
no outside writes, installer hooks, package resolution, download or global changes.

## Registration recovery

After an ambiguous registration result, the owner can call
`LocalStore.recover_registration(expected_checkpoint, request, scenario_ref, context_digest)`
on an owner-assigned read-only connection. Obtain the expected store checkpoint
independently of the queried storage. The method validates the complete history
and matches the checkpoint in the same SQLite read transaction. It then compares
the original request and exact payload under the store's fixed logical key.
A match returns the original receipt and the checkpoint from that registration,
even after a later registration. Missing or stale checkpoints, unknown requests,
conflicting payloads and inconsistent history fail closed. Recovery leaves the
receipt's source, current, read, use and execution flags false. Real checkpoint
authentication, lawful disclosure and delivery of pending obligations require
their own evidence.

`LocalStore.recover_pending_publication(expected_checkpoint, event, registration_receipt_digest)`
recovers one exact pending obligation from the same kind of validated snapshot.
The caller independently selects the store checkpoint, event identity and
SHA-256 Digest of the original registration receipt. Exact recovery is read-only
and can be repeated after later registrations. The returned event and receipt
are internal registration data. A publication consumer still needs the governed
Outbox entry, protected inputs, transport attempt and acknowledgement evidence.

## Source verification payload candidate

`source.py` connects the complete native comparison to independently preselected
source/binding/request/cut inputs. It constructs one exact JCS domain message and
an explicit detached Ed25519 **verification task**, never an authentication result.
The expected binding fixes the owning Scenario key, source boundary, governance
policy and epoch, material revision/epoch, exact public bytes and exact verifier
artifact. A returned response cannot select those inputs. Request binding includes
actor, ordered four-part lineage declaration, query, consumer, occurrence, action,
purpose, representation, destination and environment. The signed-message candidate
also binds the complete native root and ordered branch/row Digests, exact Scenario,
original source cut, restrictions and gaps. No Scenario current slot is created.

The private Anchor is only an exact owner/identity/revision/Digest declaration;
it is not a new Kernel Ref type or a proof. Equality to an expected anchor does
not prove independent acquisition, approved mechanism or current governance.
Material is exactly32 raw Ed25519 public-key bytes, signature exactly64 bytes; this
checks shape only. The domain is the full canonical JCS message with the fixed
`scenario-source-ed25519-jcs-v1` tag, not the native root alone or a self-signed
header. No digest-only/raw-message fallback, algorithm selection, code path, callback,
`verified` Boolean, signing, cryptographic verifier import or key discovery runs.
The selected candidate is not an approved source wire protocol or trust root.

Unknown independent cut, public key, verifier artifact or signature keeps an
explicit missing requirement and emits no complete task. Known context/content
conflicts reject first. A complete task, even with arbitrary64-byte signature,
remains unresolved and all seven source/current/read/use/Witness/Gate flags false.
An independently approved mature verifier still must verify the exact task and
its own governed selection/material/current inputs. This component cannot consume
a future verification output as a credential or turn an old proof into currentness.

Sigstore/TUF concerns supplier trust and does not govern Scenario read admission;
its existing tool intake is not source-verifier execution admission. DSSE/JWS can
carry signed payloads but cannot supply the domain context or independent roots.
The finite JCS-message adapter reuses existing mature canonicalization and emits
an Ed25519 task for later admitted implementation, avoiding a custom cryptographic
engine or a second package ecosystem. This limited candidate leaves actual scheme
approval, material provenance/revocation, protected reads, full ordinary Handling/
finalOAD/disclosure, actual source-cut completeness and original current checks open.
OAD A/B remains confined to OAD objects. Repository acceptance does not authenticate
Scenario or approve this cryptographic profile for real use.

Run the changed suite only, using the same separately admitted exact tools:

```sh
/usr/bin/python3 -I -S -B spec/contract/source_inputs/witness_scenario_r36/run.py --suite source --tool-root /absolute/path/to/admitted-tools
```

Default `--suite all` preserves discovery of all tests; the explicit source choice
runs only the new composition cases. Neither mode executes Ed25519 or a Scenario.

## Synthetic registration candidate

`registration.py` calls the complete native comparison before committing one
logical authority key's full root/members, permanent version claim, independent
request disposition, unsent publication and pending expected-audit obligation in
one SQLite transaction. Exact retries return their historical receipt/checkpoint;
new opaque revisions coexist without current/head/revocation/replacement. A new
request duplicating a claimed version is rejected in this finite profile.

Recovery requires an independently supplied checkpoint and validates every stored
fact, member, claim, request and obligation. No absent/corrupt state is repaired.
Explicit creation allocates synthetic storage only; empty storage cannot satisfy
a nonempty checkpoint. External checkpoint authenticity, actual writer exclusion,
whole-store rollback protection and physical durability remain unproved. SQL and
checkpoint objects are private implementation details, never public authority.
The profile caps eight facts and 16MiB native content, checks persisted lengths
before blob parsing, requires safe SQLite isolation/synchronization/journaling and
qualifies main tables against temporary-table shadowing. Budgets are not OS limits.

Use `--suite registration` for its synthetic transaction tests. All returned
permission flags stay false/unresolved. No source service, lawful read, audit
append, publication delivery or real Scenario execution occurs. The
[mapping](../../../../plans/contract_foundation/R36_SCENARIO_REGISTRATION.md)
records the exact finite coverage and remaining full C2/C3 obligations.

## Ordinary Scenario read declaration binding

`read_binding.py` connects complete native comparison to independently selected
full read, classification, Handling, final OAD and original-source disclosure
**declarations**. It covers only the private native-content representation.
Each DCD retains its own data subject/lineage/owner/provenance/evidence, policy,
registry, complete outputs and issuance comparison. Reader identity cannot
supply data ownership. Each of the four original predicate declarations binds
the same complete classification coverage, and the OAD binds the complete
Handling body and the original read payload Digest. Missing decisions remain
explicit, known cross-side conflicts still reject, and known denied/unresolved
disclosure remains a blocker even with a matching authorized OAD declaration.

These are bounded frozen private models and fixed JCS content envelopes, not
an issued wire protocol or verified source/current facts. Canonical policy order,
registry applicability, actor branches, original predicate semantics, full grant/
approval/Credential inputs and actual-boundary revalidation remain unproved.
Empty approval/Credential lists prove no exemption. The OAD A/B representation,
references, metadata and service actors grant no Scenario-read exception.
All seven permission flags stay false; repeat comparison refreshes no rights.
Run the new synthetic content suite with `--suite read_binding`. The
[mapping](../../../../plans/contract_foundation/R36_SCENARIO_READ_BINDING.md)
records its exact finite scope and remaining full C2/C3 work.

The OAD context explicitly retains capability Port, Profile and lifecycle refs;
their current validity remains a separate proof. Positive predicate/Handling
content cannot bind empty classification outputs even when both complete DCDs
are missing. Denied/unresolved content may retain empty outputs without granting
permission. These local consistency rules do not authenticate any declaration.

Explicit suites retain a 90-second child-process timeout. The default complete
component suite has a 240-second timeout because the CT322 combination
verified 118 tests in more than 90 seconds; this changes no frame/database budget or real execution gate.

## Original-current and actual-use verification tasks

`current_use.py` re-runs the complete read binding and native window/use relation.
For a bounded same-consumer/occurrence profile it prepares separate DHD and OAD
current-view verification tasks, binding the full original decision Ref, original
owner context/slot, independent governance/material/mechanism, source cut, read
payload Digest, exact use/time sample/tick, disposition and restrictions. There
is no Scenario own-current fact or generic mutable head. A response cannot choose
its expected fact or key. Missing independent material/cut/signature prevents a
complete task; known conflicts still reject, and noncurrent declarations block.

No crypto executes and no status claim authenticates currentness. All permission
flags remain false; independent governance/slot continuity, current material,
lawful acquisition, actual-boundary verification and other original current
inputs remain unproved. Use `--suite current_use` for synthetic tests and see the
[mapping](../../../../plans/contract_foundation/R36_SCENARIO_CURRENT_USE.md).
