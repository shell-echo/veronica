# Environment declaration and source-read interface (unissued)

This B19 interface checks untrusted Environment declaration/query/read candidates.
It resolves canonical declaration bytes and derives every direct reference explicitly
present. It is not a source issuer, current reader, authenticator or published Contract.
See the [current plan](../../../../plans/CT156_DATA_HANDLING_CONSUMPTION.md)
and [source obligations](../../../../plans/contract_foundation/SOURCE_INPUTS.md).
source_binding.json retains the exact accepted r29 input and admitted generic code;
older candidate meanings are not architectural input.

```sh
tools/contract/.venv/bin/python -I -S -B spec/contract/source_inputs/assessment_environment/run.py
```

The offline launcher checks admitted runtime/wheel bytes before and after the
related tests and consumes complete accepted r29. A relocated no-Git source export
uses --tool-root for the separately admitted original tools/contract. No install,
network retrieval, source service, physical test, Witness or Gate runs. Synthetic
candidates include explicit gaps and deliberately unproved source-role mappings;
they are not valid physical Environment evidence.

## Canonical declaration candidate

Declaration has encoding, fixed EnvironmentRevision type/ENV authority, canonical
version identity, purpose, principal scope, claims and exact source_cuts. Nineteen
required groups cover member11's platform/toolchain/build/dependencies/components,
applicable configuration/activation, isolation/network/file/data policies,
resource limits/classes, topology/failure domains, clock/observation interfaces,
operational owner and validity. Shared identity/reference/description/static
validity carriers bind source refs. Required unknown values use explicit gaps,
never missing fields, defaults or empty-as-N/A repair. Wider scope and positive
applicability profiles are not supplied by this finite codec.

The candidate contains no own Digest/current head/future result. Its fixed type
and closed shape/UTF-8/NFC are verified before canonical RFC8785 bytes and SHA-256.
declaration_ref(raw) identifies these bytes, not issuance/authenticity. Any claim
or cut change changes this reference. Arbitrary dictionaries, Git/host labels,
raw Credential and self-result fields cannot replace original content/identity.

declared_sources(raw) derives the complete direct declared union from every
support base and reference value. Shared exact versions are one root entry;
conflicting Digest/authority for one canonical version identity rejects. Original
sequences are ordered/unique, never sorted or silently repaired. Each derived
reference has exactly one source_cuts entry containing all ordered unique cut
descriptions; missing/extra/duplicate/rebound entries reject. Distinct immutable
versions do not acquire a universal current head.

An all-gap declaration can have an empty known source set and explicit empty
query/read sequences; it remains unresolved and never waives real requirements.
Clearing both sequences against a nonempty declaration is blocked, rather than
requiring a fabricated source just to encode an unknown state.

SourceReferenceCandidate and cut descriptions are unverified metadata, not
admitted fact types/issuers or typed cut proof. Their closed identity alternatives
preserve both versioned references and immutable append observations without a
revision; nothing synthesizes a revision/current slot. Environment and admission
refs retain their separate required version identities. Declaration, Query and
Read carry the same candidate forms and at most 64 direct sources. Unsupported
types retain either identity form; the five known source types require their exact
original owner and version identity in all three carriers. Malformed known types
reject structurally rather than falling back to unsupported candidates. Unsupported
BP02/BP03/BP04 refs remain present, never filtered to five selected semantic source
codecs. Missing cut encoding/locator is explicit null. A name
does not select a verifier: only the bounded Contract content candidate below has
a selected typed codec; missing or other claimed cut encodings remain unresolved. A fresh current-read locator
is not blindly equated to the immutable declaration's original cut.

## Query, read and assessment

Query selects an existing EnvironmentRef, exact scope/purpose, correlation ID,
phase and required_sources. Admission does not pre-store a future admission or
execution fact; execution requires the existing BP02 MinimumTestAdmission reference
and its same environment. Witness and non-Witness tests use the same rule. Actual
admission authenticity/currentness and other execution inputs remain unproved.

ReadCandidate binds the full query Digest, original ENV issuer label,
environment/scope/purpose, reported disposition/head and source reports. Changed
phase/correlation/input changes that Digest; matching old replies does not prove
freshness. Only reported_usable requires nonempty cut_token; the other three
statuses can explicitly lack it. No token supplies proof.

assess(query_bytes, read_bytes=None, *, declaration_raw=None, source_contents=(), source_reads=(), read_context_raw=None, handling_bases=(), handling_decisions=(), handling_reads=()) requires the exact
declaration candidate, matches its derived Ref/scope/purpose and source union,
then checks all request/read bindings before testing semantic source-codec support.
Query and Read cannot jointly omit even an unsupported declared source; known
set omissions are blocked first. Missing declaration/read, declaration gaps, unsupported source
mapping or unavailable typed cuts remain unresolved. Known mismatches or reported
invalidation block condition matching. Malformed wire rejects locally, not as a
GateResult. There is no legacy conditional-match path bypassing the declaration.

Every ContractCheck is unverified_source_candidate with explicit unproved
obligations and no authenticated/current/permission/Gate success flag. Only the
fixed owned schema validator is compiled/cached; declaration/query/read/source,
currentness, authorization and cut results are never cached.

## Native Contract content candidate

ContractSource uses veronica-contract-source-content-jcs-v1 with fixed
ContractRevision type, original Contract revision authority and version identity.
Its closed content binds the exact accepted Blueprint plus complete ordered ADR
set, all declared inline schema/fixture/conformance members, compatibility versions
and encoding versions. Every member is strict canonical JSON text, keyed by a
unique ordered urn:veronica:source-member name. All three roles are required.
No filesystem, URL, module, member code or Conformance execution is selected.

The finite schema profile requires JSON Schema 2020-12 and its member key as $id.
Only resolvable local fragment $ref is allowed. External/cross-member references,
dynamic references, anchors and nested $id are rejected; reference-like data
inside annotations is subject to the same conservative restriction. This is not
a general final Contract content format. Fixture/conformance members are only
JSON content; their coverage and truth remain unproved.

contract_source_ref(raw) first checks typed canonical content and every member,
then hashes those original bytes. Blueprint source resolution reuses the pinned
native r29 verifier for all normative members, ordered ADRs and independently
trusted acceptance, without Git, fallback or cached source status. The launcher
performs this check before and after tests as well as admitted tool-byte checks.

source_contents is an explicit tuple of these candidate bytes. Recomputed refs
must match declared sources exactly; duplicates, extra sources and changed
content reject. A declared immutable cut for this codec has its own source Digest
as locator. It never stands for the independent fresh read token. Missing native
bytes remain unresolved; other types/codecs are unsupported. Matching local bytes
also require an independent original-owner read candidate below. Matching all local
inputs returns unresolved with source-authentication-currentness-unproven and all original
proof obligations. There is no trusted Contract issuer or reader here, and actual
required members/transitive closure, compatibility, handling and currentness are
not established. Schema/fixture/conformance labels cannot issue a Contract or Gate.

## Independent Contract owner read candidates

contract_read_query(query_bytes, source_ref, *, read_context_raw) creates canonical ContractReadQuery
bytes only for an exact ContractRevision already listed in the Environment Query.
It binds the entire query Digest and original whole-content immutable cut, including
the source's own Digest, together with the explicit read context below. The Environment query Digest covers scope, purpose, phase,
correlation, source set and any admission binding. It is not authentication or a
proof of freshness, actor legitimacy or permission.

ContractReadCandidate binds that separate request Digest, original Contract revision
authority issuer label and exact source. Status is reported_usable, invalidated,
unknown or unavailable. read_access is reported_allowed, reported_denied or unknown;
it reports candidate read-check knowledge, never a BP03 authorization decision.
Only reported_usable requires a nonempty opaque cut_token; other statuses permit
null gaps. The fresh token remains separate from the immutable content cut and
from ENV's own untrusted report. No global Contract head or implicit latest exists.

source_reads is an explicit tuple of these response bytes. All provided bindings
are checked before aggregating their restrictions. Duplicates, extra/foreign sources,
changed requests or absent original declared cuts reject. Reported denial or source
invalidation blocks candidate matching even when ENV claims usable, is unknown or
has no read response. This conservative rejection writes no real domain fact.
Original-owner unknown/unavailable or unknown read access remain unresolved; ENV's
own negative guards remain. An unsupported source cannot hide a known negative.

For a fully supplied selected native content cut, a separate owner read response
is mandatory. Missing response yields missing-contract-source-read; response without
content still cannot fill that content. Claimed usable/allowed and matching tokens
never authenticate either owner or establish current lawful handling. All local
matching retains unverified_source_candidate and the seven proof obligations. A real
issuer, protected reader, trust/actor/handling rules and complete required/transitive
source closure remain absent; no callback or self-asserted Boolean can supply them.

## Explicit actor, destination and representation

ContractReadContext is a closed canonical candidate with action read_contract_source,
an explicit tenant_principal actor carrying complete PrincipalScope lineage, a
destination PrincipalScope and requested representation source_reference or
canonical_content. This finite profile only represents principal actors/recipients
in the Environment query's same product and Tenant. Different principals are
represented separately; sharing a Tenant grants no permission to read their data.
Other actor branches and representations are unsupported, never coerced to this
profile. No production default infers an authenticated actor from query scope.

The complete context participates in ContractReadQuery and its response Digest.
A response for another actor, recipient or representation rejects, even with the
same Environment/source and original content bytes. Query scope, purpose, phase,
admission and source closure bindings remain independently covered by its Digest.

assess validates metadata, context and provided response bindings first. Reported
denial/invalidation, known unknown/unavailable state and reference-only scope
return before _source_contents or native member parsing. Missing context cannot
consume supplied native bytes or owner responses. A reference-only request never
upgrades to canonical_content because bytes happen to be supplied. Explicit
canonical_content only continues local validation of untrusted candidate bytes;
all matching still remains unresolved/unverified with seven original obligations.

This is no protected source fetch, material release or authorization execution.
Real actor authentication, original-owner reader/currentness, the independent
DataHandlingDecision and final BP03 OperationAuthorizationDecision with all current
inputs, and actual required/transitive closure still need proof. A context or
reported_allowed cannot replace any of them; no combined authorization fact is
issued. Schema, hash and synthetic tests do not establish lawful current reading.

## Independent handling consumption candidates

HandlingRequest carries the complete Environment Query and original ContractReadQuery.
handling_request(query_bytes, source_ref, *, read_context_raw) checks both, including
the full query Digest, original source/cut, purpose, actor, recipient and representation.
HandlingBasis is an independent expected input, rather than being selected from a
decision after it arrives. It contains policy reference/current report/cut, complete
declared classification bindings and privacy/lifecycle/export/content_safety groups.

Classification bindings retain original DataClassificationDecision refs, source and
representation, classifier-policy/registry references or explicit gaps, classified/
unresolved outcome and exact DataClassRef candidate outputs, current report and cut.
Classified outputs are nonempty; unresolved outputs are empty. Identity duplicates,
wrong original owner/version/space and conflicting coverage reject. The candidate
class refs are not registered or known classes. Unknown policy/registry issuers and
current keys remain unresolved reference candidates, never inferred from the owner
of a decision. No missing predicate becomes not-applicable.

Each predicate input retains its original named owner/ref and a separate consumer-side
classification_snapshot of expected sequence, outputs and coverage. This is not a
required field in the original fact and supplies no independent source proof.
source_binding separately reports full_sequence, applicable_refs or an explicit gap;
classification_dependency is also untrusted. Only classification-dependent privacy,
lifecycle and export reports require the original complete sequence. Content safety
may carry only applicable upstream refs without inventing fields in its fact.
Reported independent/unknown dependency has no accepted exemption here and remains
unresolved. Applicable upstream refs reject self-dependency and known downstream
Handling/final authorization. The four safety types separately accept only the
upstream predicate roles explicitly listed for them in r29 member07; a ContentSafety
ref does not inherit the wider upstream set of an interpretation or Skill decision.
ArtifactScan requires explicit exact ContentSafetyDecision and
ContentInterpretationSafetyDecision refs. Empty or partial applicable refs and a
classification-only full_sequence cannot stand in for those required upstreams;
an explicit source-binding gap remains unresolved before native content parsing.
The three BP03R2 groups also reject downstream safety predicates. Unsupported or
unobtained original binding knowledge may remain an explicit gap. These checks do
not verify actual policy applicability or the complete dependency graph.
Policy determines order; the codec preserves it, checks uniqueness and
compares consumer snapshots with the independent basis.
It does not replace policy order with JSON sorting. Equal candidates may share a
wrong or incomplete declaration; actual order, registry and semantic closure remain
unproved. Neither current labels nor nonempty tokens supply source verification.

HandlingDecision is closed, unissued DataHandlingDecision content owned only by
Data Handling Authority. It binds the full basis, idempotency, reason, predecessor
and allowed/denied/unresolved. payload_digest hashes the validated typed basis bytes;
handling_ref(raw) identifies the original complete canonical decision candidate bytes.
There is no own Digest, signature, current or Gate field. Only consumption of existing
decisions is modeled: predecessor is an exact previous Handling ref or an explicit
gap. First issuance/expected absence is not inferred from classification rules.

handling_read_query(basis_bytes, decision_ref) binds that basis Digest and exact
decision/source. HandlingReadCandidate separately reports Data Handling Authority's
current knowledge/head/cut for this Handling logical key. This creates no global
Contract head. The response must bind the exact read query and original decision;
changed head, reported invalidation, unknown/unavailable or missing current cut
cannot produce positive consumption. Authenticity/currentness remain unproved.

assess accepts explicit independent handling_bases/handling_decisions/handling_reads
byte tuples. All provided bindings are checked before restrictions; duplicate/extra
sources, changed basis, wrong current response or identity rebinding reject. Required
original-owner source reads and all handling inputs must be present before native
content parsing. Denied/unresolved, invalidated, missing/gap or reported unknown input
stops there; source_reference is no exemption. Only complete matching local candidate
preconditions continue untrusted native-byte integrity validation, with the final
result still unverified/unresolved and all seven proof obligations. No actual read,
material release, handling issuance, final BP03 authorization or Gate is performed.

handling.schema.json is a separate owned schema registered alongside protocol.schema.json;
only these fixed local resources resolve. No payload supplies a schema/module URL.
The generic reference carrier also preserves the newly known decisions' original
owner/version header constraints. Known downstream decisions cannot fill handling
policy, classifier policy or class registry roles. Known source/content facts and
the separately named PrivacyPolicyRevision/RetentionPolicyRevision are also rejected
in those three roles; no issuer or new policy type is selected. Unselected genuine roles retain
their unresolved issuer/source obligations. Real classification/policy/registry/provenance,
full current input coverage and the independent final authorization remain required.

## Independent final authorization consumption candidates

CT157 adds four unissued kinds: AuthorizationRequest, AuthorizationDecision,
AuthorizationReadQuery and AuthorizationReadCandidate. They are partial consumer
binding candidates, not native codecs or issuance for grants, approval, Credential,
actor authentication or policy. No real BP03 issuer or protected reader is present.

The caller supplies an independent request: the complete HandlingRequest, an exact
expected DataHandlingDecision ref, ordinary WorkOrder/AgentRun identities or an
explicit execution-scope gap, and thirteen closed authority-input knowledge slots.
Those slots cover actor authentication, the three grant-chain references and the
separate original grant-status projection,
applicability, capability route, lifecycle, policy, approval, Credential, time and
use boundaries. Approval retains an exact unresolved ApprovalUseReservation ref,
preserving its supplied Identity/VersionIdentity shape without choosing the still
blocked logical writer/key. Credential retains an upstream CredentialRevision ref
with unselected governing issuer/source. CredentialGrant/GrantDecision/use are
downstream of authorization and cannot serve as its upstream credential input.
The two WorkOrder/AgentRun grants retain known type but unresolved original
producer/source/issuer/authority and Identity/VersionIdentity form. The grant chain
and OAD issuer do not select those owners. Unselected source roles preserve supplied
identity forms; policy, CredentialRevision and the versioned commercial snapshot/
status projection require revisions.
Each slot retains an original reference candidate or gap,
reported currentness/applicability and an opaque cut. Unselected input types,
issuers and current keys remain unselected; a reference never proves its content,
contraction, causal relation to execution scope, expiry, use or accepted applicability.

There is no accepted exemption here for a standalone principal read. Missing
dimensions cannot mean a wildcard, not-required Approval/Credential or an invented
service route. Gaps and unknown applicability stop before native parsing. Complete
synthetic references/reports only exercise local binding checks; they establish no
Grant, reservation, authentication, real currentness, time/use enforcement or legal
read. There is no default authorization fixture in the production API.
Required approval's actual atomic use/consumed successor remains an upstream blocker;
no candidate ref or current label closes its unresolved logical writer/key.

The decision binds the exact independent request, fixed BP03 Authorization Authority,
OperationAuthorizationDecision/version identity, authorized/denied/unresolved,
idempotency, reason, payload Digest and original predecessor ref or gap. It never
merges the Handling and final authorization writers. A typed canonical decision
supplies its own recomputed ref; no arbitrary-dictionary digest fallback exists.
First issuance, expected absence and current-head CAS are outside this profile.

Current-read queries bind the independent request Digest, exact authorization and
Handling refs and source. Replies retain the original BP03 issuer, exact current
head and opaque cut; no global head is invented. Invalidated, revoked, expired,
superseded or mismatched heads block; unknown/unavailable/no-cut stays unresolved.
Headers and reported status never authenticate the source or its currentness.

assess accepts three independent byte tuples: authorization_requests,
authorization_decisions and authorization_reads. It validates every provided packet's
declared source/native cut, complete consumption request, actual supplied Handling
ref, duplicates and exact version/body consistency before aggregating negative
knowledge. It compares independent requests with decision payloads and reads; the
decision cannot select its own expected authority inputs. Missing companions,
gaps and unknowns stop before _source_contents and before reference-only handling.
Known negatives are not hidden by a missing companion or another unknown input.
Authorization cannot repair missing/invalid Handling or original-owner reads.

The fixed local authorization schema joins the two existing offline schema resources.
No payload selects a schema, module or URL. Only refs whose original owner/version
is established get fixed header profiles in generic carriers; the two unresolved
WorkOrder/AgentRun grant refs do not inherit the OAD header. Known authorization,
commercial projection, approval-decision and Credential-grant headers remain fixed;
known wrong roles cannot masquerade as policies or other unresolved input roles.
All matching still returns unverified_source_candidate/unresolved with the original
seven proof obligations. No fetch, material release, state mutation, use reservation,
authorization execution or Gate is performed.

## Remaining proof obligations

Canonical integrity and declared-set equality cannot prove an honest declaration,
actual required/transitive closure or legitimate field/source-role mapping.
Original issuer/namespace/lineage, complete source semantics, each original owner's
typed content/cut/current invalidation and lawful handling/authorization must still
be proved. ENV owns only its declaration/head. Validity syntax/order is not a
trusted clock or currentness/expiry assessment.

Old r27 environment_v1 remains read-only migration material. C4 chooses the unique
current implementation/consumer; C5 issues complete machine content. This adds no
candidate inventory entry, owner, service, dependency, storage/CAS system, platform
Gate or maturity acceptance.
