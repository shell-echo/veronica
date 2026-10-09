# CT14 finite encoding and trust boundaries

The schema uses JSON Schema 2020-12 with local closed references and no resolver
network. Strict CT01 JSON/JCS primitives enforce bounded structure and canonical
Digests before schema/semantic validation. Record refs bind kind, ordinary id,
decimal revision and canonical payload Digest. Every supplied record is immutable;
reusing an identity/revision with different content rejects atomically. All public
results, stored records and journals are detached copies.

## Protected input boundary

The database contains exact immutable `intent`, `grant`, `status`, `issuer`,
`verification` and `policy` fixture rows plus one explicit current view and CT02
lineage snapshot. The first four stand for external commercial authority. The
last two are protected synthetic verification/policy results. They are not
self-authenticating wire payloads: production must supply authenticated owner
records and a trustworthy current view. This oracle does not authenticate them.

Commercial sources bind BusinessApplication issuer, principal scope, purpose,
nonempty exact Port/Profile/lifecycle boundaries and validity interval. Separate
statuses bind exact intent/grant revisions and active/revoked/superseded/unknown.
An issuer row establishes an explicit active/revoked/unknown status. Verification
binds the complete five-ref cut, exact lineage Digest, reason, protected integrity
reference, observation and validity. The grant-status projection remains a
Veronica-owned view; no original source row is emitted or modified.

`valid_from <= now < expires_at` is a synthetic integer-time rule. Observation
must fall inside its validity interval and cannot come from the future. Time is
monotonic across journal events; it never establishes current authority by itself.
Issuer/status/verifier/policy semantic slots have stable row identities. A second
identity claiming the same slot is unresolved, even if later omitted. Identity
migration is outside this finite profile. Highest supplied revisions persist
across accepted events, including unresolved decisions, and journal recovery;
omitting higher rows cannot restore earlier positives.

CT02 verifies target principal lineage and authenticated actors. A tenant
principal must match all four fields; a client service actor must match the
BusinessApplication/ClientApplication and cannot fabricate deeper actor fields.
Its target Tenant/Principal comes from verified sources and an exact policy, not
from service identity. Governed platform actors and non-principal commercial
scopes are outside this profile.

## Projection, admission and creation

`project` first verifies all current source/status/issuer/evidence fields. It
appends three immutable snapshots and one projection bundle under expected
absence/current CAS. A successor invalidates consumption of the prior bundle.
Unknown or revoked input creates no verified projection.

`admit` binds one `PlannedTargetRef` with ordinary three-part fixture identity,
the exact current projection bundle, policy, scope/actor, purpose, capability
boundary, expected absence, idempotency and whole supplied input cut. The policy
binds that target, actor and projection. Complete deny or purpose/capability
expansion yields `rejected`; unavailable, ambiguous or stale owner input yields
`unresolved`. Only a complete current evaluation yields `admitted`. One target
has one immutable admission decision in this profile, including negative outcomes;
retry after a negative outcome uses a new target. There is no mutable allow flag.
Admission appends its request, decision and publication intent atomically in the
finite model, without touching execution or capacity.

`create` is BP01-only. It resolves the exact current positive admission, verifies
actor/target/scope and re-evaluates its bound sources and policy at consumption.
The execution WorkOrder id is the canonical Digest of the planned target; lineage
and actor mappings are exact canonical Digests of their CT02 values. The admission
predicate id binds both the CT14 admission ref and exact CT06 request Digest.
The root identity and completion criteria remain BP01 inputs. The criteria purpose
must match admission. The pinned CT06 machine still requires its own handling,
source-cut, grant, accounting and criteria predicates, current transition decision
and expected absence. CT14 never synthesizes those positive predicates.

Successful CT06 creation atomically establishes WorkOrder/open, root/ready,
publication intents, identity and admission-consumption claims. A failed creation
retains its immutable application disposition without claiming admission or root.
New CT14 delivery ids cannot erase that BP01 idempotency history. Exact historical
replay returns the original disposition and refs, even after time or inputs change;
it creates nothing new. New consumption must satisfy current authority again.
Generic publication records for failed creation contain no success facts.

## Limits and non-goals

The strict primitive budget is 65,536 units with depth 32; canonical JSON also has
its inherited 65,536-byte limit. A database has at most 48 records/current refs;
capability sets have at most 8 entries. A journal has at most 64 events and 2 MiB
of canonical envelopes. Limits are a fixture profile, not platform quotas.

All operational/maturity flags remain false. `fixture_workorder_created` describes
only the CT06 reference model. Real issuer and policy authentication, remote
freshness, live time, durable CAS/publication, full BP03 authorization contraction,
capacity/dispatch, production recovery, complete Contract and Application require
separate implementations and evidence. Equal labels, Digests, recent timestamps,
transport success, historical permission or BP04 capacity are never substitutes.

CT15 adds an optional `authorization_boundary` to commercial intent/grant source
payloads: exact action/target/source-cut/payload-Digest sets and max uses. The
field is included in source Digest and copied unchanged into verified snapshots.
Existing sources without this field retain admission behavior; they do not
supply the explicit dimensions required for later operation authorization.
