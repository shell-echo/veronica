# CT15 encoding, directed inputs and finite limits

JSON Schema 2020-12 has closed local references and no remote retrieval. CT01
strict JSON/JCS supplies bounded primitives and canonical SHA-256. Exact refs bind
kind, ordinary identity, decimal revision and immutable payload Digest. The
supplied current view, known high revisions, semantic identity claims, actor
lineage and all records remain separate checks; a matching Digest is not authority.

## Commercial authority and compatible CT14 extension

Construction replays one fixed, exact CT14 journal with the pinned implementation.
Its Digest is included in every CT15 input cut and output request. The current
commercial database is independently supplied and validated on every event. Root
grant issuance and all later positive chain consumption recheck the exact current
projection, GrantSnapshot, Intent/Grant source, issuer/status/verifier and lineage.
A new CT14 projection baseline requires an explicit new fixture composition; this
model never selects a newer source behind an old grant's identity.

CT14 gains only an optional `authorization_boundary` in the source Intent/Grant
payload: nonempty exact action, resource-target, source-cut and payload-Digest
sets plus positive max uses. Source Digest and verification cover these fields.
CT14 copies them unchanged into immutable verified snapshots. They are source
limits, not a policy-generated annex. Missing dimensions reject CT15 issuance;
old CT14 admission behavior remains available. Both Intent and Grant bound the
requested root grant, including their existing scope, capabilities, purpose and
validity intervals. A restriction absent from one source is not a wildcard.

## Grants and independent owners

WorkOrder grants bind an exact BP01 WorkOrder fact; root grants bind its exact root
run, child grants bind the exact parent run grant and BP01 topology. The supplied
BP01 rows are protected synthetic owner facts, not caller-authenticated state.
CT15 never creates or updates execution. Scope contracts with CT02 lineage;
actor delegation is deliberately outside this profile, so the actor remains exact
through a grant chain. All scopes originate in CT14's principal-scoped profile.

Actions, targets, source cuts, payload Digests and Port/Profile/lifecycle tuples
contract by canonical set inclusion. Purpose remains exact; validity intervals
and max uses never expand. An active successor contracts both its source parent
and its own predecessor. Stable identities derive from the exact logical
WorkOrder/run slot, while each version binds its current full ref and Digest.
Creation requires expected absence; successors require exact expected-current.
A BP03 policy-bound revocation may reduce an existing grant despite stale source
inputs; it cannot restore or widen it. Revoked grant slots cannot be reactivated
inside this profile. Every current child or operation rechecks every ancestor.

The no-Approval/no-Credential profile applies to every governing policy, including
initial WorkOrder/root/child grants, immutable successors and revocation. Both
modes must be explicitly `not-required`; `required` or `unknown` rejects these
mutations atomically. Chain revalidation enforces the same requirement on every
ancestor. A downstream permissive policy cannot erase an upstream requirement.

## Authorization and consumer boundary

A protected BP01/BP02 requested-operation record binds its exact WorkOrder/run,
actor/lineage, action, resource, payload Digest, purpose, capability tuple, source
cut, validity, units, and explicit Approval/Credential requirements. Changing any
field changes its immutable ref. BP03 policy binds the full semantic request,
including parent and operation refs, and is independently current. The admission,
chain and policy are neither an executed effect nor a completed operation.

Every positive operation needs five exact ordered protected predicates: BP02
capability and BP03 handling, safety, budget and use. Each binds the request,
operation, complete chain, policy, upstream predicate refs and source-base Digest.
These synthetic seams anticipate their separate owner slices; none is inferred
from another. Unknown evidence is unresolved, authoritative denial is denied,
complete current satisfaction may be authorized. Alternate current identities or
higher revisions cannot be hidden by selecting a favorable row. Known conflicts
and high revisions survive negative decisions, omission and journal recovery.

Use availability explicitly binds the exact operation and chain. Requested units
must fit the contracted max and current available uses; zero availability is an
explicit denial. This oracle is not a use producer, aggregate accounting engine or
reservation allocator. The supplied protected predicate stands for those external
obligations. It does not implement or claim last-use concurrency. Approval-required,
Credential-required, or unknown operation requirement policy stays unresolved: a Boolean
predicate cannot substitute for later Approval-use/secret-release transactions.

Only the explicit no-Approval/no-Credential profile may be positive. `consume`
is a BP04-bound fixture check of the exact unique current positive decision and
all referenced current inputs. It neither dispatches nor consumes a real resource.
All operational/maturity flags remain false. `fixture_authorization_consumable`
describes the finite oracle result, not a transferable permission. Same-idempotency,
same-payload replay returns the original record/result; changing the payload is a
conflict. Replaying a historical positive creates no new action, authorization
revision or permission. A fresh check always revalidates current authority.

## Immutability, recovery and resources

Domain records, requests, decisions, successor heads, input high-water/conflict
knowledge and publication intents commit together in the finite model. All checks
precede mutation, and all returned inputs/results/journals are detached copies.
A negative authorization successor supersedes the old positive without rewriting
it. Recovery replays immutable events; caller-supplied heads are never accepted.
Source facts, execution topology and BP03 decisions keep independent ownership.

A primitive segment retains CT01's 65,536-unit/byte budget and depth 32. An
operation envelope is at most 256 KiB, with at most 64 external rows/current refs;
its commercial database remains within the CT14 profile. Boundary sets have at
most 8 members, predicate chains exactly 5 for positive operations, and grant
ancestry at most 16. The CT15 journal has at most 64 events and 4 MiB; its fixed
CT14 source journal retains CT14's own bounds. Time is a monotonic synthetic
observation across events, not proof of remote currentness.

Real source/policy authentication, live freshness, durable CAS/publication,
actual use allocation, full owner composition, dispatch/fencing, complete Contract,
Application and production safety require separate implementations and evidence.

CT16's compatible optional `approval` field binds one exact reservation in an
authorization request and therefore its semantic policy/predicate Digest. The
default internal approval check remains fail-closed in standalone CT15. Only the
integrated CT16 owned-state evaluator supports this input; it commits approval use
and the actual authorization decision atomically. Credential and grant-level owner
requirements keep their existing unresolved/rejection behavior. No serialized
callback, Boolean or claimed approval outcome selects a more permissive checker.

CT17 adds an optional exact `credential` intent to the authorization request and
its semantic Digest. Standalone issuance and consumption remain default-denying.
The integrated Credential owner checks current intent before the upstream decision,
then requires the exact current CredentialGrant/reservation at consumption. These
are separate internal hooks: a positive issuance evaluation alone cannot pass the
material-use consumer. Grant-level deferred requirements remain unsupported.
