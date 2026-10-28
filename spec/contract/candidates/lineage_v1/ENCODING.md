# CT02 encoding and snapshot predicates

Unissued encoding version `veronica-contract-lineage-foundation-jcs-v1`, proposed
internal_governed candidate. Exact r26 authority and source trace are in README.md.
This is a static partial Contract artifact, with no platform issuance or grant.

## Primitive representation

Identity fields use CT01 arrays [space, namespace_owner, local_identity]. They are
ordinary unversioned identities in the synthetic spaces ct02.fixture.<kind>; exactly
three UTF-8 NFC strings, case-sensitive, without trimming or normalization. Owners
must be listed in the supplied fixture context. No UUID rule, public registration
requirement or externally named alias is introduced. Unknown kind/owner, fourth
revision component, malformed Unicode and retired/duplicate tuples fail closed.

CT01 strict JSON/JCS and CBOR remain unchanged. Input is bounded to 65,536 bytes with
its existing depth/traversal budget. Duplicate keys, invalid scalars, nonfinite or
precision-losing numbers reject rather than coerce. Resource limits do not decide
domain identity length validity. The four local schemas plus the pinned CT01 identity
schema form the exact offline registry; no remote or unknown schema/checker/format.
URNs are identifiers within the reviewed unissued snapshot, not published contracts.

Scope and actor canonical JSON comes from mature RFC 8785 JCS after shape and snapshot
validation. The encoding version is supplied by this candidate profile, not inferred
from the unversioned bytes. No new generic payload-Digest or GateSubject resolver is
provided. All canonical fixture key names are ASCII and values contain only strings,
objects and arrays; expected fixture hex is independently derived from explicit
sorted-key compact JSON for that subset, not from the JCS implementation under test.
A separate literal `{"kind":"platform"}` byte vector also tests canonical output.

## Context inputs

Exactly five required fields; extras reject:

| Field | Complete contents |
|---|---|
| namespace_owners | Exact six kind keys, each with a nonempty unique list of NFC owner strings. These are fixture oracle inputs, not registry decisions. |
| nodes | Closed node union: business_application has kind/identity only; client_application has a business parent; tenant a client parent; principal a tenant parent; client_application_service_principal a client parent. All other nodes have exactly kind/identity/parent. |
| governed_services | Entries have only identity (veronica_service_actor) and boundary (ScopeRef). Synthetic assertions of already governed lineage constraints, not new production fact/decision definitions. |
| authenticated_actors | Closed role/typed-identity pairs: tenant_principal→principal, client_application_service_principal→same identity kind, veronica_service_actor→same identity kind. Inputs assert authentication for this snapshot; they do not perform it. |
| retired | Closed kind/typed-identity pairs witnessing previously used canonical tuples in this finite test universe. |

Unknown/missing references reject. Active nodes/governed services are unique, retired
claims are unique, and active/retired sets do not overlap. Each authentication pair
is unique and must resolve to an active identity of its role. Parent types impose the
fixed finite lineage; there is no arbitrary graph traversal or cycle interpretation.
Node/list order does not change parent resolution. The constructor deep-copies input;
resolver reads return copies. Public predicate calls do not mutate the snapshot.

## Scope fields and relation

`kind` is one of platform/client_application/tenant/principal. Exact remaining fields:

- platform: none; no implicit BusinessApplication/Tenant field or default.
- client_application: business_application, client_application.
- tenant: business_application, client_application, tenant.
- principal: business_application, client_application, tenant, principal.

Every identity is typed and must match each resolved parent edge. A contraction from
P to C checks both first, requires C at equal/greater depth, and requires every P
lineage field unchanged in C. The explicit platform branch may be constrained to any
known product lineage; a missing field in another branch never acts as a wildcard.
Sibling Principal/Tenant/client and even clients under the same BusinessApplication
remain distinct. Successful contraction expresses containment only, not eligibility
or permission. A principal-private scope cannot become tenant/platform scope.

## Actor fields and authentication separation

- tenant_principal: kind, business_application, client_application, tenant, principal.
- client_application_service_principal: kind, business_application, client_application,
  service_principal. It cannot add Tenant/Principal fields, even from the same client.
- veronica_service_actor: kind, service_actor, scope. Its supplied scope must contract
  the independently supplied governed boundary. No implicit platform scope.

All actor identities resolve and match their exact typed ancestry/governance assertion;
an independent role/identity authentication assertion is then required. A field such
as authenticated/authorized on the actor does nothing except fail the closed shape.
The result says only snapshot-actor-valid. Live authenticated authority, freshness,
revocation and policy remain with their actual owners, not this snapshot class.

The fixture check without-authorization takes exactly actor and target_scope. It
validates each, rejects conflicting shared BusinessApplication/ClientApplication/
Tenant lineage, and then rejects authorization-required in every remaining case.
It accepts no grant/decision and cannot authorize anything. This is a negative fixture
probe for the source non-grant invariant, not an operation authorization API. A valid
service actor performing a reduction-only action receives no Tenant authority here.

## Preservation probe

Given already valid previous and successor snapshots, every previous live record
must remain present with the same kind, identity and parent (or governed boundary).
Changed bindings reject; missing live records yield continuity-unresolved. Previous
retired claims must remain recorded and cannot become active. New distinct nodes
can be structurally consistent, but no actual creation/import/migration is approved.
This probe supplies no deletion, retirement, lifecycle or governance-change policy;
those legitimate operations need their own future authoritative inputs.

Authentication assertions are not preserved by identity continuity. A successor
without an authentication assertion rejects the actor even when all identity/parent
bindings are unchanged. Snapshot equality cannot resurrect a prior authentication.

## Fixture envelope and error layers

Each of lineage.json, scopes.json and actors.json has fixture_format=ct02-fixtures-v1,
context and a nonempty cases array. Each case has unique id, closed check/source,
input and exact expected result. Pass is {outcome:pass,value:...}; rejection is
{outcome:reject,layer:...,code:...}. These are fixture assertions, not platform
Decision outcomes. The runner fails for any skipped/malformed/duplicate/unknown case
or file, unexpected exception or disagreement. Source keys map to README's trace.

| Layer | Codes | Meaning |
|---|---|---|
| parse/canonical/resource | CT01 strict parser, NFC and resource codes | Reused byte/text and operational boundaries. |
| shape | schema, schema-closure, schema-identity, schema-reference, fixture-closure, unknown-check | Closed typed structure/dialect/local registry/check requirement failed. |
| semantic | unknown-owner, identity-kind, unresolved-identity, duplicate-identity, identity-reuse | Typed fixture identity/owner/uniqueness/resolution failed. |
| semantic | cross-lineage, scope-widening, binding-changed, continuity-unresolved | Parent/scope/cohort consistency failed or could not be established; no lifecycle decision. |
| semantic | ungoverned-actor, authentication-unresolved, duplicate-authentication, authorization-required | Required fixture assertion missing/conflicting, or operation authorization absent. |
| semantic | duplicate-fixture | Test identity collision, not a domain fact. |

The supported run.py entry checks exact cached archive hashes and the entire
runtime/site-packages tree before starting isolated Python without site processing.
Only archive-declared runtime symlinks and enumerated installer RECORD differences
are allowed; no added pyc/.pth/startup module is accepted. Installed RECORD does not
supply trusted package hashes or import paths. The launcher never executes generated
venv console scripts. Host/OS trust and exclusive filesystem ownership are external
preconditions, and pre/post checks do not prevent adversarial concurrent replacement.
Dependency/runtime drift raises an environment error before consuming fixtures.
Success labels are snapshot-context-valid, snapshot-scope-valid/compatible,
snapshot-actor-valid and snapshot-existing-bindings-preserved, or canonical hex.
None returns authorized, issues an identity or establishes a GateResult.
