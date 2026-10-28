# CT40 finite encoding

## Authority and protected input

The catalog contains byte-checked r27 authority excerpts; the launcher validates the
accepted package tuple. Protected immutable config binds the actual oracle/schema/
catalog/launcher bytes, CT02 authenticated Principal lineage, CT10 registry and CT09
identity database, environment, scope, purpose, policy, clock/epoch and bounded test
fixture/limits/cleanup owners. Exact registry content cannot drift inside this model.
The complete current binding input attests current use independently of that identity
snapshot. An absent scope dimension never widens access.

`provider-input` records are a **protected synthetic bridge premise**, not a public
JSON trust API. Each binds fixed role issuer/authority, full config and command Digest,
purpose, exact current owner source, validity and exact preceding input head. There
is one role per complete cut. Unknown, omitted, stale or expired required roles yield
unresolved; all-conclusive refusal yields denied. Conflicting duplicate roles, wrong
owner/Digest/subject or equivocation reject the local transaction. A source cannot
change its outcome or bound subject; new subject requires a new current revision.
Per-role source high watermarks prevent returning to old positive sources. Rejection
retains no new external knowledge; a real bridge must reacquire the complete current cut.
No gateway authenticity/completeness acquisition is implemented here.

Admission sources bind the exact configuration revision and test context, transitively
binding definition/binding/profiles/deployment/endpoint/transport/Credential purpose.
Provenance/security/data/credential/isolation and integration sources bind that same
subject; they cannot be moved between configurations. Authorization sources bind the
whole command. Module sources bind the exact Module cut and configuration. Lease,
fence and capacity sources bind configuration, instance and resource; their refs must
also match activation payload. Dispatchability/final-authorization sources bind exact
activation, operation and payload Digest. Physical and retained-data sources bind the
reserved activation and exact physical receipt. The protected issuer asserts its own
complete current rules, including all in-flight effects; CT40 cannot create them.

## Configuration and identity

Closed configuration payload has one actual CT10 definition/binding, exact sorted
supported profiles, binding's exact immutable configuration inputs, protected Endpoint
and transport references, finite non-secret settings and sorted unique Credential refs
with purpose. Settings permit only bounded timeout, zero automatic retries and a
streaming boolean. There is no free-form settings/secret/URL/session/SDK-object field.
Opaque reference identifiers are supplied by the protected bridge; no raw Provider
identifier is promoted to normalized identity. Credential refs do not release material.

The binding's earlier opaque configuration inputs and this lifecycle-owned configuration
revision are distinct: CT40 binds those inputs and the immutable binding without a
circular content-Digest dependency. Configuration revisions append serially under one
provider identity. A recorded denied/unresolved revision remains immutable; its successor
compares against that exact revision. Separately, only a successful configuration decision
advances the active configuration head. Negative decisions do not fabricate an active
configuration or replace an earlier successful lifecycle state. Every new use still
requires a fresh complete cut. Configuration `active` is not activation.

Service deployment binds the exact external-service integration in CT10 plus its
independently admitted current integration input. Package deployment binds exact Module
package/Contract/module configuration. The adapter reconstructs the pinned CT39 history,
requires its latest command to be `consume`, verifies its exact receipt/current head,
`usable` outcome, current enabled installation without pending operations, exact installed
binding and supported profiles. Actor/scope/environment/purpose/clock/epoch/test context
must match, and the consumption time equals the Provider action time. A known Module
config cannot be replaced and a known history cannot be shortened or rewritten. This
finite read-only adapter uses pinned internal fields, not a public compatibility API.
It reconstructs the complete owner history once into a fresh local model, then only reads
that unexposed validated model. Malformed owner transcripts normalize to CT40 rejection
without committing Provider state; no cached owner validation is trusted.
It never invokes Module.apply in a Provider transaction. Module transcript integrity is
historical evidence; the separate fresh Module bridge is still required to assert currentness.
An omitted proof is unresolved, malformed or mismatched proof is rejected.

## Activation, reduction and consumption

`activate` compares exact configuration decision and previous activation, binds a fresh
normalized `provider-instance`, resource, purpose admission, current capacity/Lease/fence,
and full BP03 cut. Instances are immutable, non-recycled semantic boundaries, not physical
processes or external accounts. Resources use protected normalized references. Admission
must match the configuration-active decision; all resource refs must match their current
owner input sources. A prior resource reservation blocks replacement activation, even if
new instance/configuration names are supplied. A later activation requires a strictly newer
fence. No physical allocation or lease is issued by this owner.

Configuration change withdraws new use without retargeting the existing instance.
`deactivate` and `drain` require current independent authorization, immediately narrow
new use, and retain resource/effect obligations. Drain records `draining`; it does not
claim physical completion. `stop` compares the exact current activation and consumes a
BP04 receipt bound to the original reserved activation, instance, resource and fence.
Drain/stop decisions retain that activation's original configuration even if a newer
configuration is now active; they cannot attribute cleanup of A to configuration B.
Current cleanup authorization, physical and retained-data inputs remain required, without
requiring revoked admission to become positive. Only clear effects, proven stop and
complete cleanup allow `inactive` with proven cleanup and release the reservation.
Failure, unknown stop/destruction, pending effects, expiry or fence mismatch stays
unresolved and retains it. After a stop attempt no new work is eligible. This bounded
profile requires the activation fence to remain current; lost-fence recovery is deferred
to a separate BP04 composition. Retained-data inputs do not erase historical usage.

`consume` evaluates current activation/configuration and their fresh current inputs,
AND independent Dispatchability AND independent final operation authorization for the
exact operation/payload. Its local `eligible` result is a conjunction check, not a new
platform enum, external authorization or actual work dispatch. A current negative or
incomplete use cut withdraws new use; subsequent positive inputs or heartbeat cannot
restore it. Cleanup and a new activation are necessary. `status()` reports historical
refs and resource reservation only, never a fresh grant. Configuration and activation
negative outcomes are immutable decisions, not successful transitions.

All positives are confined to the exact synthetic restricted-test context. Formal
configuration/activation/use stays unresolved regardless of alleged positive inputs,
because the necessary Gate Contract is unavailable. No minimum-test result enters a
formal activation chain or formal activation set. Purpose/scope/environment changes are
outside this one protected authority key and require separately governed state, never a
pointer update or copied history. Complete cross-key physical uniqueness is not modeled.

## Local transaction and limits

Requests carry exact actor/scope/environment/purpose/policy/clock epoch, operation, full
payload, Module-cut Digest, exact sorted `inputs` role/source revision set, idempotency,
command predecessor and monotonic integer time. The input set must equal the complete
bridge role/source set, and is part of the request Digest and authorization subject.
It names source revisions rather than bridge-row refs, avoiding a circular Digest between
the request and the bridge rows that bind it.
Every decision and command also commits the exact sorted input-record refs, so changing
current input revisions changes the resulting decision Digest even for an otherwise equal
command and outcome. Configuration and activation have separate exact predecessor comparisons, preventing
same-binding ABA. Same complete-envelope replay returns the identical historical receipt;
it cannot prove current use. Changed payload/inputs/clock under the same key rejects.

The reference model stages a copy and commits decision, local successor, replay receipt,
command head and `provider-publication-intent` atomically. Before-commit failure leaves
nothing; response loss after commit allows exact receipt replay. Publication remains
untransported. Complete bounded history reconstructs owned state before public operations;
mutated fields, heads or receipts fail integrity validation. Returned values are detached.
At most 64 commands and 1536 owned records are modeled. JSON is closed, NFC and bounded;
integers exclude floats/booleans, and reference lexical matching rejects trailing newlines.

No result grants secret release, actual dispatch, resource allocation, Lease creation,
formal admission, qualification, public Profile, accepted Contract, Gate, deployment or
production. Current predicate authentication, physical enforcement, owner publication,
full BP03/BP04 composition, durable storage and distributed concurrency remain future work.
