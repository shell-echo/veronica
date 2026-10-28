# CT02 lineage, scope and actor Contract candidate

## Status and authorization

`accepted / lineage-scope-actor-slice-closed`. All three phases are complete; zero
remaining CT02 actions or review findings. The owner authorized continuing the remaining work
and local commits. Complete this slice's implementation, validation, independent
review and correction without another routine confirmation. No push, PR, deployment
or external publication. The writer locks the unchanged execution baseline in task
context; Git identities do not become tracked semantic inputs.

## Scope

Deliver an unissued partial Contract candidate for the remaining **static F00.1
lineage/scope/actor foundation**: BusinessApplication projection → ClientApplication
→ Tenant → Principal; ClientApplication service principals; explicitly governed
Veronica service actor fixture bindings; the four CapabilityScopeRef and three
OperationActorRef alternatives. Use closed schema shape and explicit finite snapshot
predicates, exact typed identity/parent resolution, same-lineage scope contraction,
authentication assertions separate from identity, and non-granting outputs.

No new architecture or technology selection: reuse CT01's admitted Python/jsonschema,
strict JSON, NFC and identity CBOR adapter. The new fixture context adds only domain
relationships. No partial result is represented as a completed F00, full Contract,
ContractArtifactGate, trusted authentication, Application or runtime capability.

## Non-goals

No identity registration, commercial facts, online resolver/authentication, real
namespace allocation, authorization/grant policy engine, actual migration, deletion,
current-slot/CAS/lifecycle implementation, platform side effect, Gate/Evidence,
ContractRevision/manifest/acceptance issuance, durable schema/public API or Application.
Do not change r26, CT01, tools/contract, accepted plans, feasibility outputs, or
unrelated .f4-research-capture-parent. Do not reinstall or acquire dependencies.

## Applicable authority and implementation inputs

- Root AGENTS.md, current STATUS.md and plans/README.md; CT00 inventory F00.1 and
  encoding design in plans/contract_foundation/; accepted CT01 delivery/review.
- Sole architecture: spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026.
  Blueprint Digest sha256:2130410c3377807a2641190bd106d968df31c6a1ad19efa87cc682cdfff91bc2;
  external authority veronica-repository-owner; record identity
  a8edc184-1235-4ca3-b0c8-d7db8e53f2ad; record Digest
  sha256:e5c21c88b90275693570a47477cb40fa0614eeeabddd09223748da5a851ccde3.
- r26 member 00: Project concept audit, Identity spaces, Lineage/scope/actor foundation;
  member 01: Lineage and Identity fact owner, writer exclusions, Kernel Admission Matrix;
  DECISIONS.md ADR-BP00-001-R2 (product isolation) and 002-R2 (surface tiers);
  member 04: Commercial source facts and verified projections, Authorization lineage
  and contraction, reduction-only service actor non-grant boundary;
  member 11: Blueprint acceptance versus platform maturity/Contract encoding permission.
- Read-only CT01 helper spec/contract/candidates/identity_v1/validate.py, SHA-256
  622326375f878d6c364b3a2b1b12bed69f28ca08fb9ff6f3041a22da1259397d;
  its schemas/identity.schema.json, SHA-256
  de9ffb4d231774c3edd6581386e3d20d60a41c82bbbe81d9acc11ed52a70bdc4.
  These are implementation inputs, not architecture authority. Check bytes before
  importing/reading; no arbitrary module path supplied by fixtures.
- tools/contract/requirements.lock, SHA-256
  2e1b18cbfcfaa0aadfb2850db4d1879db7af9ab500a8d7af7e4c5c6dab41e166;
  the existing admitted CPython 3.13.16 environment and eight exact packages. No extras,
  package upgrade, acquisition, install or build is needed or authorized in CT02.

Strict accepted r26 verification and the existing runtime/package closure were
checked before dispatch. No applicable stricter child AGENTS exists under the new
candidate/plans paths. Check again if those paths gain a child rule during execution.

## Mature mechanism comparison

Reuse admitted Draft 2020-12 schemas for structural unions, JCS for canonical scope/
actor JSON, and CT01 for strict parsing and NFC/identity bytes. No new generic parser,
serializer or dependency resolver. A graph/workflow/policy framework would not supply
Veronica's authority meanings and adds an unnecessary dependency/runtime for fixed
parent-type relationships. Custom code is limited to the source-defined domain
predicates and a finite fixture harness; it does not implement a general graph engine
or substitute for BP03 authorization. JSON fields/discriminators are Contract encoding
choices under member 11; fixture namespace strings are not production allocations.

## Machine boundary and field matrix

All identities are ordinary three-string CT01 tuples in clearly synthetic
ct02.fixture.<kind> spaces. A fixture explicitly supplies allowed namespace owners
for each kind. Ordinary instances acquire no public registration requirement.
The kinds are business_application, client_application, tenant, principal,
client_application_service_principal, veronica_service_actor. No external alias field
is used for lookup or equality. BusinessApplication here is an identity projection,
not its original commercial facts.

The context has exactly namespace_owners, nodes, governed_services,
authenticated_actors and retired. Nodes have kind/identity and, except for a business
projection, one parent identity of the source-required type. Service principals have
a ClientApplication parent, not a Tenant. Governed service inputs separately bind a
service actor identity and explicit maximum lineage boundary; this is a synthetic
oracle assertion, not a new production governance fact/writer. Authentication inputs
are separately asserted exact role/identity pairs, not actor-supplied booleans.
All references resolve within the supplied finite snapshot; unknown/duplicate/type-
mismatched/retired references fail. The constructed context detaches caller inputs.

Scope branch matrix:

| kind | Required lineage fields, no extras |
|---|---|
| platform | none |
| client_application | business_application, client_application |
| tenant | business_application, client_application, tenant |
| principal | business_application, client_application, tenant, principal |

Every field is a typed identity resolved through the exact parent chain. Platform is
the explicitly lineage-free branch, not an inferred missing-field wildcard. A pure
contraction check permits equality or a deeper scope under the same prefix; no
same-depth sibling, widening or cross-product scope. It establishes no permission.

Actor branches:

- tenant_principal: kind plus the complete principal scope lineage.
- client_application_service_principal: kind plus business_application,
  client_application and service_principal; Tenant/Principal fields are forbidden.
- veronica_service_actor: kind, service_actor, and explicit scope which cannot exceed
  that actor's supplied governed boundary. No implicit platform/Tenant authority.

An actor must resolve to the correct identity kind and appear in the independent
fixture authenticated_actors input. This tests supplied assertions, not real login,
currentness or credential verification. A negative-only fixture operation probe
validates actor/target scope, rejects conflicting shared product/Tenant lineage, then
always rejects for missing authorization. It has no authorization-input/positive
branch and is not a BP03 OperationAuthorizationDecision implementation.

A bounded lineage-preservation check compares two explicit snapshots: every old live
identity must still resolve with the same kind/parent (or same governed boundary),
and old retired claims cannot be revived/lost. Missing old live identities produce
continuity-unresolved, not a conclusion that legitimate deletion/migration is
forbidden. New identities may be structurally consistent but this check never
creates them or approves import/migration. Actual lifecycle/authenticated authority,
source provenance, currentness and atomic non-reuse remain future work.

## Ownership and exact write allowlist

One writer owns only:

- plans/CT02_LINEAGE_SCOPE_AND_ACTOR.md (this plan).
- plans/contract_foundation/CT02_REVIEW.md.
- STATUS.md and plans/README.md current CT02 state/next action and index entry.
- spec/contract/candidates/lineage_v1/README.md and ENCODING.md.
- spec/contract/candidates/lineage_v1/schemas/context.schema.json.
- spec/contract/candidates/lineage_v1/schemas/scope.schema.json.
- spec/contract/candidates/lineage_v1/schemas/actor.schema.json.
- spec/contract/candidates/lineage_v1/schemas/fixture.schema.json.
- spec/contract/candidates/lineage_v1/fixtures/lineage.json.
- spec/contract/candidates/lineage_v1/fixtures/scopes.json.
- spec/contract/candidates/lineage_v1/fixtures/actors.json.
- spec/contract/candidates/lineage_v1/validate_lineage.py.
- spec/contract/candidates/lineage_v1/run.py (stdlib-only offline integrity bootstrap).
- spec/contract/candidates/lineage_v1/tests/test_lineage_contract.py.

Temporary checks only in exclusively created plans/contract_foundation/.checks/ct02-*
children, removed when done. The explicitly requested CT01 regression suite may
create its existing exclusively owned ct01-* scratch children under the same parent
and cleans them on completion; no unrelated child is removed. Existing reviewed
tool environment is read-only.
No generic control schema/manifest or new framework. The unissued candidate can be
corrected under this plan before acceptance; a consumed input is never silently edited.

## Phases and validation

1. Lock these inputs/field boundaries and index the plan before implementation.
2. Implement schemas, pure predicates, fixtures, tests and exact source trace.
3. Run checks, commit the exact candidate, get independent non-author review of the
   security/shared-contract boundaries, fix findings within scope, and close with
   local commits. These are fixed phases, not additional approval requests.

The initial direct-interpreter checks below passed but do not establish installed
byte integrity. Review finding CT02-SEC-R1-M1 requires the isolated bootstrap before
any further candidate import. Invoke run.py with cleared environment and trusted
host /usr/bin/python3 -I -S -B. It reads the existing exact runtime/wheel archives,
verifies lock/size/SHA, and compares runtime and installed site-packages members
before invoking the checked runtime with -I -S -B and an explicit site path. No
extraction, installation, .pth processing, dependency acquisition or tools mutation.
Trusted host/OS and absence of a concurrent malicious filesystem writer are explicit
preconditions, not properties this bootstrap can prove. The same entry supplies:

- spec/contract/candidates/lineage_v1/validate_lineage.py --self-test.
- -m unittest discover -s spec/contract/candidates/lineage_v1/tests -p 'test_*.py'.
- Both existing CT01 self-test and test suite as compatibility regression.

Add negative checks for modified installed Python/native bytes, added startup hooks,
extra/missing members, symlink/path and lock/archive drift, with no import on failure;
cwd/environment shadowing must not execute. Synthetic/copy-only checks use owned
ct02-* scratch, never mutate the admitted environment. A relocated source export
may name the existing verified tool root explicitly; it does not copy/install tools.

Verify all scope/actor branches, same- vs cross-lineage, wrong typed/missing parents,
duplicate/retired identities, NFC/case/partition behavior, shared external label
non-equivalence, authenticated role separation, service-principal Tenant forging,
service-actor scope widening, no authorization promotion, immutable parent bindings,
canonical JCS vectors and exact parser/errors. Unknown check/file/case and remote
schema refs must fail; no network/side effects. Use bounded strict JSON from CT01.

Run the same suites and strict r26 accepted consumption in a relocated no-Git export
with CT01, CT02, exact r26 and tools source/lock plus the separately admitted interpreter.
Check changed paths, UTF-8/LF/final LF/links, dependency bytes, git diff --check and
independent exact-candidate review. Do not repeat old feasibility runtime experiments.

## Stop conditions

Upstream or dependency drift; unknown architecture meaning/owner; conflicting field
semantics; unresolved required review; need for a new dependency, platform writer,
authentication/grant decision or online/side-effect mechanism; path/scope expansion;
or inability to establish current claims. Stop only affected downstream work, retain
diff and state recovery requirements. Update the plan before material scope changes.

## Rollback

Preserve existing work. Use a new explicit commit to revert committed changes, never
rewrite shared history. Remove only task-owned temporary paths. No accepted r26 or
consumed CT01 byte is changed. Future issued/consumed Contract changes need their own
indexed slice/revision and consumer compatibility treatment.

## Validation record

Ready-input checks passed: branch/HEAD/three trees, accepted r26, exact helper/schema/
lock hashes and existing Python 3.13.16/eight-package closure. Implementation is
complete. Initial security review was 0 blocker / 1 major / 0 minor; semantic review
was 0/0/0. The startup/integrity finding is closed. Both independent exact-candidate
correction reviews are 0 blocker / 0 major / 0 minor. Current and relocated no-Git isolated validation both passed all 57 CT02
cases and 33 unit tests; unchanged CT01 regression passed all 78 cases and 32 tests.
Strict accepted r26 consumption passed in both locations. Export/copy scratch was
removed. The reviewed implementation and correction are locally committed; the
slice is accepted as an unissued partial candidate only. Closeout synchronizes four
ProjectControl files without changing reviewed candidate bytes. Detailed results and remaining limitations are in
[CT02_REVIEW.md](contract_foundation/CT02_REVIEW.md).

## Deviation

Independent security review found that version-only environment checks do not prove
installed bytes and direct interpreter startup can process hooks before validation.
The plan adds one bootstrap file before writing it, and strengthens launch/byte-drift
tests using already admitted artifacts. This changes the execution safeguard, not
dependencies or domain semantics. No repeated dependency admission, install or
separate plan-review loop is added. Review still applies to the exact candidate.

## Remaining risk and subsequent work

Trusted host/OS and absence of concurrent malicious filesystem replacement remain
execution preconditions; pre/post integrity checks do not provide an OS sandbox.
Static fixture assertions cannot establish production authentication, governance,
currentness, atomic lineage claims, migrations or authorization. Fixture spaces are
synthetic, and no production identity has been issued. CT01 native-parser/provenance
risks remain scoped to its admitted flat profile. The full F00 surface/authority
composition and F01-F11 domains, Contract packaging/conformance/Gate and Application
remain future work. Do not call completion of this slice full Contract completion.
