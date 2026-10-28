# CT16 finite approval and control encoding

## Identity, upstream input and ownership

Closed JSON Schema 2020-12 uses only local references. CT01 strict JSON/JCS and
SHA-256 bind canonical exact refs: kind, ordinary identity, decimal revision and
immutable payload Digest. Digest equality never establishes issuer authority.
The supplied current cut and persistent high-water/semantic identity checks are
independent of integrity. Unknown or conflicting current facts fail closed.

Construction consumes one fixed exact CT14 journal and a CT15 bootstrap journal
containing only WorkOrder/run grant issuance or revocation. Their combined Digest
binds every CT16 request and input cut. Renewal of that baseline requires an
explicit composition, not hidden reference rebinding. Recovery consumes those
same two journals and the ordered CT16 event journal; no Git data or caller-owned
mutable current slots are recovery authority.

The external database contains the exact CT15 current database and separate
protected approval/control rows. Policy/response/control facts are synthetic owner
inputs; this oracle does not authenticate real humans, services or issuers.
Authenticated principal actors and principal scopes must share one Tenant lineage;
an approver may be a different explicitly selected principal in that same Tenant.
Grant use still binds the original actor exactly. Service delegation is not
admitted merely because it claims a safety or reduction purpose.

## Approval decision and grant

`request-approval` validates a current exact eligibility policy and an ordered,
nonempty set of at most eight exact operation refs under one current run grant.
Each operation, actor, scope, payload/action/target, source cut, purpose, capability
and time boundary must fit the CT15 chain. The requested use maximum also contracts
the run grant. The request's policy names an authenticated allowed approver; it
does not create a decision or a grant. The request is immutable and binds its
complete semantic content, source/input cuts, policy, idempotency and expected
absence. Missing dimensions never become wildcards.

`decide` binds that request and one current protected response from its designated
approver. Policy, response, original operations and all governing inputs are
revalidated. Outcomes are exactly granted/denied/unresolved. Only granted creates
an immutable ApprovalGrant and initial use watermark in the same transaction.
This finite profile permits one decision per request, under expected absence;
renewed approval requires a new explicit request and response. It does not reset
an existing grant's uses or mutate a previous negative decision.

Approval policy identity is unique for an exact semantic request; response
identity is unique for an exact ApprovalRequest. Alternate favorable identities,
duplicate current slots, omitted observed higher revisions and byte rebinding
cannot restore permission. Negative authorization decisions retain knowledge, and
recovery rebuilds it even when a later input cut omits the adverse row.

## Reservations and atomic semantic use

Each ApprovalGrant owns a sequence of immutable use watermarks. A watermark lists
the exact current reservation revisions. Semantic unavailability is the number
of reserved or consumed entries; released entries remain historical facts.
There is no authoritative mutable used_count. Reservations bind exact grant,
operation, actor, scope, request Digest/idempotency and expected-current watermark.
Two requests competing for the final use cannot both win. The same operation
cannot hold two unavailable reservations from one grant. A released operation may
be explicitly reserved again while the grant and inputs remain current.

An authorization request may carry an exact `approval` reservation ref. CT15's
default internal approval check rejects both approval requirements and supplied
refs. CT16 supplies its owned-state check only inside the staged composition;
no serialized callback, Boolean or caller claim can select that implementation.
Grant-level Approval/Credential requirements and operation Credential requirements
remain outside the supported profile. Unknown requirements remain unresolved.

When approval is required, current grant/response/policy, exact operation/actor,
reserved state and expected-current watermark must all match. The actual CT15
authorization model then evaluates every other current boundary and predicate.
Only an authorized result consumes exactly one reservation. Its immutable consumed
successor cites the exact authorization decision; the decision's immutable request
cites the reserved predecessor. Publication includes both sets of facts without a
cyclic Digest dependency. Neither half is externally visible before the complete
model transaction commits. Any failure, including publication failure after the
inner authorization returned, leaves the original model and both journals intact.

Denied or unresolved authorization leaves the reservation reserved. `release`
requires its exact still-reserved revision, actor and current watermark and
creates one released successor. A consumed reservation cannot be released after
dispatch failure, cancellation, timeout, unknown side effects, negative successor,
Audit or retry. `revoke` requires an exact current protected reduction rule and
grant CAS; it blocks new use without erasing previous consumed facts. Expiry or
revocation can prevent later consumption but cannot replenish already used approval.

Current consumer checks reuse CT15's real current-decision validation and every
governing input. The original reserved ref must now have the exact consumed
successor bound to that decision. Later watermark revisions for unrelated uses do
not invalidate an already committed use. Same-idempotency/same-payload replay
returns a detached historical result and creates no new use, authorization or
dispatch. Different payload is a conflict. A fresh consumer always revalidates.

## Safety intervention and BP01 control

An intervention requires an exact current protected BP03 reduction rule, actor,
scope and current target grant. The finite action set is reduce, pause, isolate,
quarantine and revoke. Reduce carries a full boundary contracting the target;
other actions cannot attach a replacement boundary. A decision may report allowed,
denied or unresolved within this fixture encoding. It never creates an ApprovalGrant,
ordinary authorization, Credential, execution transition or broader visibility.
Its separate current consumer check revalidates the rule and target; it does not
apply effects. Revocation/reduction can be evaluated without claiming that stale
commercial authority is restored.

A protected BP01 ControlAuthority and command remain external execution inputs.
The finite command profile covers pause/cancel with exact WorkOrder/run, actor,
scope, authority, action/resource, sequence, idempotency and time boundary. The
authorized operation's payload Digest covers that entire command payload except
its operation/authorization back-references, which are matched independently to
the exact decision and operation. This prevents circular content Digests without
allowing target or sequence substitution. Authority action/scope and execution
bindings are rechecked. A fixture consumer claims the next sequence per WorkOrder;
replay is idempotent and a different request cannot accept that sequence again.
No BP01 execution transition is applied and no BP04 dispatch result is inferred.

## Finite resource and evidence limits

Each primitive segment retains CT01's 65,536-unit/byte and depth-32 budget. Each
CT16 envelope is at most 512 KiB, with at most 64 own input rows and current refs;
the nested CT15 database keeps its separate 256 KiB profile. Sets have at most
eight entries. CT16 recovery accepts at most 64 events and 8 MiB, in addition to
the separately bounded CT14/CT15 bootstrap journals. Source/schema paths and tools
are checked before execution; remote schema retrieval and network use are absent.

Staged copy-and-commit verifies serial model atomicity and CAS conflicts. It is
not a durable backend, real concurrent transaction, live-time proof or distributed
recovery implementation. Exact protected input provenance, real approver identity,
durable publication and full owner composition need later implementations and
evidence. Fixture permission/use/control flags remain false.

CT17's optional exact Credential intent participates in the nested authorization
request and semantic policy Digest. CT16 delegates issuance and consumption checks
through distinct internal owner methods, both default-denying here. Only CT17's
fixed composition checks the actual current intent, then independently requires
the owned current CredentialGrant/reservation at material consumption. No supplied
ref, Boolean or serialized callback changes the standalone default. The consumed
Approval successor remains consumed if subsequent Credential issuance/release fails.
