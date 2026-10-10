# CT27 finite encoding and trust boundary

Closed JSON Schema 2020-12, bounded JCS/SHA-256 records, NFC case-sensitive labels,
local references and the admitted CT01/CT02 stack are reused. Raw BP01 source-unit
text retains exact bytes, including non-NFC content. Short internal schema names
keep the inherited 64 KiB reader limit; retained upstream definitions have the
same expanded constraints. Unused standalone upstream schema entry points are
omitted. Actual nested CT26, CT22 and CT15 validators check their own databases
and requests. No open authorization object is trusted without those validators.
The catalog is a byte-checked projection of accepted r27, not new authority.

## Intent, mode and operation commitment

One exact same-Principal source/cut is bound to a protected interpretation intent:
subject, source cut, mode, consumer, purpose, destination, trust boundary, processor,
profile, claimed/observed representation and media, rooted content closure, resource
limits, active behavior, requested scopes and optional logical governance output.
A mode is `["interpretation.mode", namespace_owner, local_identity, revision]`.
The eight Blueprint names use namespace `veronica` and revision `1` in this finite
encoding. Schema is governed open: current protected policy must explicitly list
the complete mode tuple. A new namespace or revision has no implicit qualification.
Policy is the finite governance premise, not an implementation of a public registry.
Opaque modes never imply parse, decode, render, model_consume, transform or execute.

Intent contains no downstream operation, context or decision references. CT27's
local protected content-consumer projection is exactly:

- kind = `content-consumer`, revision = `1`;
- id = JCS/SHA-256 Digest of `["ct27.intent", intent]`;
- digest = JCS/SHA-256 Digest of `intent`.

This is a checked projection, not a `c.record` with an invented upstream payload.
CT26 embeds it in its original content payload, which is bound by the actual CT15
operation and commercial/grant boundaries before safety issuance. CT27 checks the
projection and actual operation payload, source cut, purpose and destination.
Changing any intent field requires a new CT26 context and operation identity.
Policy/evidence revisions for the same intent use current inputs and CAS successors.
Context identity cannot change scope, actor, upstream context identity or intent.
A second context identity for the same upstream context cannot bypass the head.

## Closure and observations

The protected closure is one rooted tree of at most 16 exact subject revisions.
Every non-root node is an archive, embedded or referenced child with an exact parent.
Logical subject identities are unique; disconnected nodes, missing parents and
cycles fail. Equal content Digests never merge subject identities. Root Digest and
length bind the actual data subject and canonical bytes of the BP01 source-unit
array (including unit identities), not a filesystem encoding or claimed MIME size.
Each child binds its own immutable identity, content Digest, length, representations
and state. These closure refs do not register new BP02 outputs or CT22 source grants.
A decoded/transformed output needs its own subject, source context, intent and current
decisions; an input's predicate cannot be copied to a new output. No parser, file,
URL or remote object is accessed by this model.

Every claimed/observed format and ordered format pair must be explicitly recognized
by policy. Evidence is exactly one protected complete inspection in this finite
profile, bound to context, mode, processor, profile, inspection authority and closure
Digest. Its canonical coverage must equal all closure subjects exactly once.
All evidence/coverage/prerequisite/policy set sequences use JCS byte total order;
caller order is checked, never silently normalized. Hidden uncertainty or omissions
reject; declared uncertainty/omissions and incomplete evidence cannot yield allowed.

Known polyglot, active and nested traits require explicit current policy recognition.
Encrypted, unknown, mutable, partial, truncated, unreachable or unbounded regions
cannot produce a positive result in this conservative finite profile, even if an
opaque mode or metadata claim would otherwise match. Broader opaque treatment or a
new inspector profile needs a later indexed slice with exact upstream inputs.
Policy recognition and protected observations are trust premises, not real detection.
A filename, MIME, wrapper, manifest, historical success or sandbox supplies no grant.

Resource dimensions are input_bytes, expanded_bytes, nodes, depth, cpu_ms and
memory_bytes. Requested ceilings are positive bounded integers and cannot exceed
policy ceilings. Observed usage cannot exceed requested ceilings. Its first four
dimensions must cover the root byte length, sum of all declared node lengths,
node count and maximum rooted depth respectively. CPU/memory values are protected
observations; this model never measures or enforces them. Network/file/process/
Credential/data scopes are five separate exact-ref sets, each contained in policy's
corresponding allowlist. Active behavior is also explicitly bounded by policy.

## Directed prerequisites and owner boundaries

Every issuance cites one actual owned CT26 ContentSafetyDecision plus exact BP03R2
classification/privacy/lifecycle/export refs from that decision. Only its current
satisfied state with revalidated inputs supports allowed. A separate protected
normalized prerequisite row may cite SkillSafety or ArtifactScan with its own
issuer, exact decision identity/revision/Digest, subject, context and dependencies.
These rows are finite trust premises, not the complete future Skill/scan authorities.
The proper positive is `satisfied` for Skill and `passed` for scan.

Policy and request enumerate the same complete prerequisite set. Its graph closes
only over these exact refs and the exact current ContentSafetyDecision and is
acyclic. `produces`, when present, is the logical Skill/scan decision being produced;
no prerequisite or transitive dependency may use that identity. Downstream Data
Handling, final authorization, attempts, completion, eligibility and delivery are
not admissible prerequisite kinds. Missing/stale/inactive/negative inputs grant
nothing. Future full owner composition remains separate work.

## Issuance, consumption and recovery

The Interpretation Safety issuer owns allowed/denied/unresolved decision revisions.
Before an unresolved result can claim a head, current context, genuine operation,
actor/scope, intent projection and source identity/bytes must be proved. Unknown or
cross-owner requests cannot reserve another context's head. Initial absence and
successors use exact CAS, immutable predecessor and complete payload references.
Malformed requests, binding errors, noncanonical sets and structural defects reject
atomically. Before evaluating domain gaps, issuance checks the exact available
policy/request prerequisite set and every available prerequisite graph branch,
including forbidden governance outputs and cycles. Missing leaves cannot mask a
known forbidden branch; stale or negative upstream inputs cannot skip this check.
Only explicitly enumerated domain gaps may issue unresolved. Damaged
or multiply-current heads stop consumption and issuance; no semantic winner is
chosen. Missing source history or current knowledge is not repaired from a Boolean.

Consumption recomputes all current upstream, policy, representation, evidence,
coverage, resource, scope and prerequisite checks and matches exact context/mode.
The standalone consume-interpretation path grants only a fixture predicate. Its
BP01 source carrier may retain model_consume as a source profile for other modes;
that does not establish a corresponding parser/renderer/executor integration.

Only `["interpretation.mode","veronica","model_consume","1"]` can enter the data
adapter, and the actual BP01 target must also be model_consume and the operation
must be read. Each handle/authorize/fresh-consume step revalidates interpretation
and delegates through actual CT26 -> CT22 -> CT15. Immutable adapter bindings tie
handling to the same interpretation and content decision. Every fresh handle,
authorize or consume request rejects CT26/CT22 cache reuse and, where applicable,
CT15 cache reuse. The content operation only delegates
upstream safety issuance or classification; it cannot bypass the interpretation
check to handle, authorize or consume. Other modes need later action-specific
integration before dispatch and are not executed using a read grant.

Exact historical outer replay returns the original historical result, not a fresh
action. New requests require fresh current inputs. Identity/ref bindings, observed
high-water, semantic slots, heads, nested owner state, publication intent, journals
and idempotency publish atomically in a staged in-memory model. Exceptions publish
none of them. Detached history reconstructs the same bounded state without Git. CT27's bootstrap
commits the ordered CT26 payload digests only after actual CT26 replay validates each
payload digest and its complete database/source input cut; nested envelopes are not
flattened into an oversized CT02 primitive.
The inherited limits remain 64 rows per current database, 512 KiB envelopes,
64-event/8 MiB journals and bounded emitted records. This is not durable storage,
resource enforcement, real interpretation, full Contract, Application or a Gate.
