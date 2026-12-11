# r36 Provider content

This private candidate encodes finite content relations for the three Provider
facts and two configuration roles already allocated by accepted r36. It does not
authenticate an external issuer or current source and does not authorize
activation, dispatch or runtime use.

`provider.compare` requires complete canonical expected/actual fact objects and
exact allocation-plus-logical-identity keys. The three fact kinds are distinct;
lineage, scope, payload and its SHA-256 Digest are required. Payloads containing
future activation/binding references are rejected. Definition-bound basis and
binding-bound runtime roles have distinct immutable identities; basis cannot refer
to future binding or activation. Results remain unresolved, unusable and all
source/current/activation flags false.

## Source/current composition

`source_current_composition.compose` combines the accepted source evidence and current
revalidation seams. Source verification runs first; its exact ordered refs must equal the
current observation's refs, and every source evidence lineage must equal the current request
lineage, before binding/configuration/scope/lineage/purpose currentness is checked. A complete
match returns only a checkpoint with every source/current/read/use/
activation flag false. The relation does not authenticate an issuer or source head, read an
external service, or authorize activation, dispatch, or runtime use.

## OAD/source-current composition

`oad_source_current_composition.compose` combines CT337 OAD content with the CT344
source/current checkpoint. OAD content is validated first and only an `authorized` outcome
may continue; binding, configuration, lineage, purpose, source-cut, and expected-current
references must match the same current request and observation. The result remains a
checkpoint only and never issues a Credential, creates an attempt, or permits an effect.

## Runtime checkpoint composition

`runtime_checkpoint_composition.compose` combines activation, dispatchability, and the
OAD/source-current checkpoint. Active and dispatchable outcomes are explicit gates, and the
activation, operation, profile, scope, purpose, and current references must form one exact
chain. The result remains unresolved and does not authorize activation, dispatch, Credential
issuance, an attempt, or an effect.

## Source trust/read binding checkpoint

`source_trust_read.bind` binds the BP03 trust-policy revision and verification-material
reference, Lineage reader-authentication observation, original-owner source mapping/currentness
and lawful-disclosure references to one exact scope, target, action, purpose, representation,
destination, environment and lineage. Trust, reader, source and disclosure statuses are checked
fail closed before expected/actual drift is compared; malformed status values cannot be treated as
current or authenticated.

A complete synthetic tuple returns only `revalidated` with `unresolved=True` and all
trust/source/reader/read/effect flags false. The relation does not authenticate a real issuer or
key, fetch an external source, release OAD or source bytes, issue a Credential, create a BP04
attempt, or authorize an ordinary read. Real trust roots, reader authentication, source
currentness and lawful disclosure remain unresolved.

## Owner-local Provider definition issuance

`DefinitionStore` uses one assigned SQLite connection and one independently
selected `ProviderDefinitionRef` key. `create=True` explicitly provisions empty
fixture storage. The caller supplies exact expected and actual definition
content, the original request ID and an independent request-context Digest.
A first write compares an explicitly selected absence with the empty local
history. A successor requires the exact previous revision and event Digest.
This finite profile keeps lineage and both scope representations equal across
successors. The caller retains responsibility for authenticating the writer and
evaluating the original request.

A successful transaction records the identity claim, immutable revision,
own current slot, request disposition and pending publication intent together.
It preserves the original receipt on an exact retry, including after a later
successor. A changed payload, context or original predecessor conflicts.
`recover` takes a separately selected current local head and returns the
historical receipt and its pending intent from one read transaction. Its
receipt remains unresolved and unusable. Actual publisher delivery and
acknowledgment require a later boundary.

[CT444](../../../../plans/CT444_R36_PROVIDER_DEFINITION_ISSUANCE.md) tests this
private persistence profile with synthetic expected inputs. Real authority,
source/current, lawful disclosure, physical durability, fencing and runtime
admission require their original independent evidence. External-service and
binding issuance retain their additional source and configuration prerequisites.

## External-service projection source checkpoint

`projection_source_binding.bind` consumes independently selected expected and
observed projection inputs. Each includes canonical ExternalProviderServiceRef
content, one original source observation, and the matching BP03 trust/read
observation. The caller also supplies the independently selected canonical
projection key. The source and read observations must share the original owner,
source ref, identity, revision and integrity. Both carry the complete four
governing lineage identities, including identity space and namespace owner.

In this finite profile, the read targets that original source ref, uses the same
purpose as the projection, and represents its scope with the visibility and the
canonical tenant identity. The trust/read observation also binds its own
representation, destination, environment, policy, authentication and disclosure
references. Unknown required input, stale or revoked observations and drift
block the checkpoint. A match returns a Digest of the projection and both
observations. The result remains unresolved and unusable. A subsequent check
requires its own observations.

[CT445](../../../../plans/CT445_R36_PROVIDER_PROJECTION_SOURCE_BINDING.md) covers
this conditional content relationship. Original owner authentication, lawful
read, Lineage mapping provenance, and original fact publication and persistence
require their independent evidence.

## Local external-service projection issuance

`projection_issuance.ProjectionStore` uses a separately assigned SQLite connection
for one exact `ExternalProviderServiceRef` key and a selected `expected_origin`
pair of original issuer and service identity. The local store checks that pair
on reopen and on each issuance or recovery. The initial transaction records
the identity claim, projection bytes, own current slot, request disposition and
pending publication intent. Each event binds the checkpoint Digest of the exact
CT445 source and trust/read observations. This bounded successor profile compares
the exact previous head and keeps the lineage, scope and projection payload fixed.
It uses the same revision constraints for issuance and recovery. New immutable
revisions can carry new selected observations for the same original service.

Recovery takes the original projection and observations plus the independently
selected current local head. It returns the matching historical receipt and
publication intent through one read transaction. Results remain unresolved and
unusable. Trusted origin, live currentness, lawful reads, independent scope and
mapping authority, delivery and physical durability require separate evidence.
[CT466](../../../../plans/CT466_R36_PROVIDER_PROJECTION_ISSUANCE.md)

`ProjectionStore.compare_local_current` checks the selected local head and the
original issuance inputs against the complete journal in one read transaction.
It compares independently selected and supplied source/read observations for
the same exact original source and immutable projection. A new observation may
refer to a new read-policy revision while preserving the original source
identity, revision, integrity and lineage. The match returns an unresolved
checkpoint. Original authentication, lawful reads and cross-owner currentness
require independent evidence.
[CT472](../../../../plans/CT472_R36_PROVIDER_PROJECTION_LOCAL_CURRENT.md)

## Binding prerequisites

`binding_prerequisites.compare` takes independent expected and observed inputs
for one proposed Binding key. Its five groups are one exact definition and one
external-service projection, ordered profiles, one scope and one
definition-bound configuration basis. The normalized Binding payload carries
canonical reference text. Each observation binds that reference, its cut Digest
and the exact lineage and scope context, and supplies current/applicable premises.
The supported context uses Lineage Authority identities, exact PortRevision/Profile
pairs and Capability Governance scope. Its scope fields are purpose and visibility.
This comparison checks structural references and roles, including when an
otherwise valid identity contains words used in the earlier payload name check.

The inert basis contains the first four groups and the Digests of immutable
settings in this finite profile. Its own reference binds the basis content.
The profile permits no runtime configuration role or binding reference in
those fields. Transitive source graphs, protected setting reads and actual
provider issuance require their own validation. A matching comparison yields
a checkpoint, with unresolved true and usability and issuance false.
[CT468](../../../../plans/CT468_R36_PROVIDER_BINDING_PREREQUISITES.md)

## Local Binding issuance

`binding_issuance.BindingStore` uses a separate assigned SQLite connection for
one exact Binding key. It checks the selected prerequisites on issue and binds
their checkpoint Digest to the immutable Binding bytes and request. The first
transaction records the claim, revision, own current slot, idempotency and
pending publication intent. A successor compares the exact previous head and
retains lineage, scope and ordered Profiles. The definition, projection and
basis can use new exact revisions under their previously selected logical
identities. Two descriptions of the same known revision must have the same
Digest.

An exact historical request returns the original receipt. The read-only
`recover` path also compares an independently selected current local head.
Both consume the original selected observations in this fixture. Results
remain unresolved and unusable. Actual source authentication, read authority,
other owners' currentness and ordering, physical persistence, publication,
and the separate lifecycle and activation decisions require their own evidence.
[CT469](../../../../plans/CT469_R36_PROVIDER_BINDING_ISSUANCE.md)

`BindingStore.compare_local_current` compares an independently selected exact
head (revision and event Digest) and whole-fact Digest against the validated
current record in one read-only transaction. It rejects missing or damaged
history, a prior revision, or conflicting content. The match yields an opaque
checkpoint for that snapshot and leaves usability unresolved. Original-source
authentication, lawful reads and an explicit BP02 lifecycle decision are
separate prerequisites for new use.
[CT470](../../../../plans/CT470_R36_PROVIDER_BINDING_LOCAL_CURRENT.md)

## Binding use and revocation check

`binding_use_check.compare_for_new_use` compares a selected BP02 decision
reference and cut with its synthetic observation. It verifies the decision
content Digest and exact Binding subject against a fresh CT470 read. An explicit
revocation blocks new use. The use branch compares the five CT468 prerequisite
groups at the selected cut and verifies the decision's prerequisite commitment.
A match produces an unresolved checkpoint. The decision representation is private
to the fixture. Source authentication, lawful disclosure, cross-owner currentness,
decision issuance, and action-boundary revalidation require independent evidence.
[CT471](../../../../plans/CT471_R36_PROVIDER_BINDING_USE_CHECK.md)

`binding_use_check.compare_with_projection` adds the CT472 comparison to the
use decision's projection observation. The bounded profile requires the exact
projection revision and fact Digest, common scope and lineage, and the matching
projection checkpoint. It rejects a superseded projection, withdrawn source,
or observation cut outside the decision. Revocation blocks before projection
comparison. The Binding and Projection journals are read independently and
the result remains unresolved.
[CT473](../../../../plans/CT473_R36_PROVIDER_BINDING_PROJECTION_USE.md)

`binding_decision_store.BindingDecisionStore` records independently selected
applied decisions for one immutable Binding and decision identity. Its local
journal commits the decision revision, current slot and publication intent
together. The local read compares an independently selected decision Ref and
head and returns the matching decision and observation for that snapshot.
The inherited journal checks support local recovery and replay. The fixture
keeps real decision authority, source authentication, disclosure, publication
and cross-owner currentness subject to their own evidence.
[CT475](../../../../plans/CT475_R36_PROVIDER_BINDING_DECISION_STORE.md)

`BindingDecisionStore.compare_current_for_new_use` reads the actual decision
and its observation from the selected journal cut, then reuses the Binding
and projection checks. The caller supplies the independent expected decision
reference and cut. The three local reads have separate transaction boundaries.
A stale or revoked decision blocks new use. A successful match remains an
unresolved comparison checkpoint.
[CT476](../../../../plans/CT476_R36_PROVIDER_BINDING_DECISION_CONSUMER.md)
