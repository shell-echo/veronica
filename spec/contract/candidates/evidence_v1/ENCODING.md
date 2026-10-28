# CT52 finite evidence encoding and trust boundaries

## Authority and reuse

Accepted r27 member11 owns ordered complete evidence and Evidence Trust Authority;
member04 owns operation authorization and secret isolation; member06 owns data
classification, handling, retention/deletion, projection and export. Source facts
retain their own owners. The exact selected text is retained in `catalog.json` and
verified against the accepted package. CT49 SafeTree and CT51 typed Gate semantics
are byte-pinned reuse. No upstream candidate or accepted Blueprint is rewritten.

JCS encodes exact JSON primitives. The CT52 record Digest covers the encoding name,
kind, issuer, identity, revision and complete payload. Files must contain those
exact canonical bytes, with no duplicate keys, defaults, float coercion or silent
normalization. Offline closed Draft202012 schemas reject extensions and unknown
methods. The source resolver's limits remain 512 filesystem nodes, depth five,
one MiB per file and eight MiB per package. Protected artifacts have the same
one MiB per-object limit; combined envelope/local/protected bytes are capped at
eight MiB per evidence closure. JCS uses CT51's four MiB frame/depth 96 limits. Policy
history and source limits are additional finite resource limits, not architecture
restrictions or production capacity claims.

## Manifest, Bundle and original facts

An `evidence-manifest` binds one exact definition, typed subject, Gate execution,
policy, consumer principal scope/purpose/destination, root environment/usage,
BP03 governance references, validity and explicit gaps. Its items are in JCS
byte order, unique by logical issuer/kind/identity across revisions. Each item
binds an exact artifact ref, obligation, role, representation and content byte
Digest/length. Duplicate, reordered, missing, extra or changed items reject;
the checker does not sort or repair received input.

An `evidence-bundle` from the same collector binds that exact manifest and has
entries in the identical item order. Each entry selects exactly one relative
local locator or immutable protected reference, and carries producer authentication.
The package contains canonical `manifest.json`, `bundle.json`, `seals.json`, and
exactly the declared `artifacts/NNN.json` local files and their parent directories.
Paths locate bytes and do not become evidence identity. Symlinks, hardlinks,
traversal, undeclared files/directories, missing content and mutation during
descriptor-anchored reading fail closed. No implicit provenance file is permitted.
Protected resolution uses a runtime adapter after access approval, returns bounded
bytes, and must match the same exact content Digest/length and record identity.
No URL, executable or arbitrary artifact-supplied resolver is invoked.

An `evidence-artifact` binds its producer, definition/subject/execution/scope/purpose,
original typed obligation verdict/reason, source fact/decision refs and source cut,
collection definition, distinct producer-execution identity, evaluator/Fixture,
environment/usage, dependency identities,
classification/export/retention/handling/final-authorization refs, representation,
projection rule, validity and explicit gaps. Source refs and governance sequences
are ordered and unique. Equal content bytes cannot substitute any of these joins.
Only an evaluator permitted by the exact source-owned evidence rule fills a required
obligation. Collection, audit and telemetry artifacts are supplemental observations;
they cannot fill a missing authoritative verdict. Every applicable required
obligation has exactly one evaluator artifact. This finite profile does not permit
alternative evidence aggregation or majority voting.

Source-fact truth and exact evaluator correspondence remain protected owner inputs.
The authenticated producer's original verdict/reason is preserved into CT51;
authenticating a collector does not authenticate an original domain transition.
The protected rule resolver binds the current exact evidence-rule ref and permitted
producer/representations and the complete exact source/cut/collection/dependency
closure for this observation. A redacted/metadata projection additionally requires its
exact nonnull projection-rule ref, and retains the full original verdict, reason,
source refs and gaps. A failed verdict remains failed. Missing/gapped/unverifiable
proof cannot become passed merely because a redaction or no-export rule applies.

## Verification mechanism and secret boundary

The only encoded method is `hmac-sha256-v1`, implemented with the admitted Python
standard library `hmac`/SHA-256 and constant-time tag comparison. Each policy permits
an exact issuer/role, key revision and protected verifier ref for `gate-evidence`.
Unknown method, issuer, key, policy or verifier cannot fall back to a hash check.
A key reference is not a key or proof of trust. The policy cannot assign one exact
key to multiple issuers. Actual independent custody/enrollment is still a protected
premise: different references cannot prove that real key bytes are independent.

The MAC input is domain-separated and binds the full canonical artifact's immutable
record ref, role, issuer, method, key, verifier, policy, artifact class, Gate,
subject, execution, scope, purpose and destination. The artifact Digest is recomputed
from its complete canonical content before the MAC is checked. The manifest and
bundle have their own separate collector MACs. A MAC does not sign itself, and
identity construction has no future-result or manifest/bundle cycle.

`HMACVerifier` is a protected runtime boundary, outside Policy/Gate Models. Its
authenticated key provider must establish exact request binding, current issuer/key
custody, BP03 permission, observation tick and expiry before transiently returning
material inside that boundary. The adapter never stores a secret in JSON, records,
history, logs or verification output. Local Python references are dropped; this
oracle does not claim secure memory zeroization or production process isolation.
HMAC authenticates controlled shared-secret possession; a holder able to verify
with the key can also forge. It is not third-party nonrepudiation. Synthetic test
providers are not real issuer enrollment, a real Credential service or a trust root.

`ProtectedAccess` similarly consumes authenticated BP03 service results bound to
the exact actor, source, representation, destination, subject/execution and current
tick. Sensitive envelope metadata is authorized before opening files; artifact
access is authorized before local/protected content reads; declared governance is
then bound at consumption. BP03 owns the full classification/privacy/lifecycle/
export/content-safety -> handling -> final-authorization composition. This adapter
does not replace those engines, manufacture grants or make metadata public. It
does not perform physical deletion or assert deletion completion. A missing or
inaccessible required object blocks use even when historical metadata remains.

## Policy owner lifecycle

Evidence Trust Authority owns a single current `evidence-trust-policy` slot per
Gate/principal scope/purpose. Policy content binds permitted methods and issuer
roles, exact keys/verifiers, BP03 inputs, revocation rule and validity. CT02 verifies
actual actor/principal lineage. Creation requires expected absence and revision one;
replacement is the exact successor against the current disposition. Revocation
does not rewrite prior records. Every write needs protected BP03 authorization for
the exact command, and authorization replay/equivocation is checked independently.

Complete ordered current cuts retain original issuers, exact refs, source serials,
validity and current/revoked/missing/unknown dispositions. Learned serial and revision
high water prevent known stale inputs becoming current again. Denied proposals
cannot reserve new source identities. State/publication intent stage atomically
in the serial model; before-commit failure has no effects and after-commit lost
response replays the same result. Changed-payload idempotency reuse, stale expected
head, clock rollback and internal history corruption reject. Returned views are
detached. No durable store or distributed transaction is claimed.

Inspection binds the exact policy and complete additional evidence reference closure.
Only the latest same-tick inspection for the unchanged nonrevoked current policy,
with identical additional inputs, is usable. Multiple frames governed by one policy
use one aggregate inspection of their complete union. Each frame must be wholly
covered; GateAdapter requires one live model and one identical receipt/aggregate for
the logical Gate/scope/purpose slot, regardless of a freely chosen policy owner
label, and verifies that the aggregate is exactly the union of consumed
frames. It neither loses earlier receipts by inspecting frames separately nor
weakens exact source checks to arbitrary subset authorization. Independent checks for integrity,
authenticity, current trust, completeness, applicability, validity and handling
must all be valid; a self-computed Digest supplies none of the external premises.
Malformed structure, forbidden access or unreadable proof rejects consumption;
well-formed unknown/invalid verification produces nonpositive checks. Policy expiry,
key revocation or unknown current sources do not mutate historical proof.

## CT51 integration and limits

The deterministic `gate-evidence-check` retains exact original obligation semantics
and verdicts. Its identity covers the entire check payload, including current
check results and validity, so changed verification cannot rebind an immutable
check identity. It is the CT51 wire projection, not a reusable grant. `GateAdapter`
resolves and verifies all root and predecessor evidence anew for issue, replacement,
inspection and consumption, compares the exact projection, then invokes the actual
CT51 owner model with CT49 package/CT50 environment checks. A changed current state
or deleted proof invalidates a historical positive projection. Exact command replay
returns historical output only; it is not fresh consumption.

The finite Contract supports these boundaries; it does not run real Gates, implement
source-owner services or admit production keys. Direct use of older CT51's protected
premise interface is not CT52 verification. Full Contract composition, F11 decisions
and Application remain separately planned work. Every grant flag stays false.
