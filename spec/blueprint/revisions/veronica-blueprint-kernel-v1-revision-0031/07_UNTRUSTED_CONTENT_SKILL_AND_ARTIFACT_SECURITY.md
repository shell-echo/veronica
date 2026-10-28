# Untrusted Content, Skill, and Artifact Security Predicates

## Scope and authority

This document is a normative member of
`veronica-blueprint-kernel-v1-revision-0031`. It defines the BP03R3 semantic
boundary for untrusted-content consumption, interpretation modes, Skill safety,
and Artifact scanning. It does not assert lifecycle acceptance and is not a
Contract schema, implementation design, Gate result, Evidence, security
certification, or maturity claim.

BP03R3 has four separate semantic authorities:

- Content Safety Authority;
- Content Interpretation Safety Authority;
- Skill Safety Authority; and
- Artifact Scan Authority.

They issue different decisions and cannot issue, replace, or infer one another's
facts. BP01 remains the authority for Context source cuts, declared content role,
instruction precedence, execution state, and Context consumption. BP02 remains
the authority for Artifact, TransformationOperation, SkillPackageRevision,
classification, semantic completion, and delivery eligibility. BP03R2 remains
the authority for classification, privacy, lifecycle, export, and Data Handling.
BP03 remains the final operation-authorization authority. BP04 owns attempts,
sandbox and resource enforcement, timeout, retry, cleanup, delivery, fencing,
recovery, and operational convergence.

Content, a model, a Tool, a Provider, a scanner, a parser, a decoder, a renderer,
a Skill, a sandbox, an Adapter, or an observation is never one of the four
semantic authorities merely because it produced bytes, metadata, a finding, an
exit code, or an attestation.

## Common decision revision and current-head discipline

Each authority owns an independent namespace of immutable decision identities
and immutable decision revisions. Each revision binds:

- its opaque decision identity and opaque revision identity;
- a canonical payload Digest;
- the exact subject identity, revision, Digest, and lineage or immutable source
  cut;
- the decision kind, action or mode, purpose, representation, and policy scope;
- the issuing authority, issuance time, idempotency identity, reason, expiry,
  and complete decision payload; and
- every exact upstream decision identity, revision identity, and payload Digest
  required by that payload.

Initial issuance binds expected absence for the complete decision key and uses
an authority-owned atomic compare-and-set to establish one current head.
Same-idempotency same-payload replay is the same issuance. Same-idempotency with
a different payload, stale expected absence, or competing initial revisions is a
conflict and creates no second current head.

Every successor binds the exact predecessor decision identity, predecessor
revision identity, and predecessor payload Digest and uses expected-current
atomic compare-and-set to replace the one current head. A stale predecessor,
Digest mismatch, fork, duplicate successor, reordered revision, or competing
compare-and-set fails closed and does not select an implicit winner.

Denial, unresolved knowledge, failure, expiry, revocation, supersession, or
policy, content, representation, evidence, and dependency drift is expressed by
a new immutable successor. History is not rewritten. Once drift is known, an
older positive result is not current-applicable while a successor is pending.
Cached state, a receipt, the same bytes, a historical success, or a mutable
`latest` or `current` alias cannot restore it.

A consumer may use a positive predicate only when exactly one current head is
verifiable, the head carries the one positive outcome defined for that decision
kind, and its exact revision, Digest, subject, lineage, action or mode, purpose,
representation, policy, evidence, coverage, expiry, and upstream current
references all match the consumption. A denied, failed, unresolved, missing,
expired, revoked, stale, conflicting, forked, multiply-current, or
not-provably-current result supplies no grant.

Multiply-current or damaged head state is not an ordinary successor input and
must not be merged automatically. Consumption and successor issuance stop,
conflicting immutable evidence is retained, and a separately governed recovery
or incident boundary is entered. BP04 and a later Contract may recover or
isolate storage reliably, but they cannot select the semantic winner or rewrite
decision history.

An upstream decision reference always binds its exact identity, revision, and
Digest. Upstream drift invalidates dependent positive consumption. A dependency
graph is declared by current policy and is acyclic for each exact action. No
decision directly or indirectly consumes itself, the decision being produced,
or its downstream DataHandlingDecision, final authorization, attempt,
completion, eligibility, or delivery result.

## Content safety and confused-deputy boundary

Only Content Safety Authority issues an immutable `ContentSafetyDecision`. It
binds the common revision fields plus:

- exact source kind, issuer, provenance, and product, Tenant, and Principal
  lineage;
- the BP01-owned declared role and exact instruction-precedence reference;
- consumer, action, purpose, target Context or operation, and representation;
- current content-safety policy revision;
- applicable current BP03R2 classification, privacy, lifecycle, and export
  predicate references, excluding downstream Data Handling;
- a canonical unique evidence and coverage sequence; and
- uncertainty, omissions, expiry, reason, and expected-current or initial
  expected-absence boundary.

Its outcome is exactly `satisfied`, `denied`, or `unresolved`. Only the unique
current `satisfied` decision is a positive predicate for the exact consumption.
The other outcomes and every non-current state supply no grant.

A ContentSafetyDecision does not assign a BP01 role, reorder instruction
precedence, convert data into control input, issue execution intent, authorize
an operation, or make content true. Prompt text, quoted policy, nested
instructions, Conversation or History content, Memory, retrieval, Tool or
Provider output, model output, document metadata, image, audio or video text,
encoded or steganographic material, a generated Tool call, and a claimed system
message remain subject content. Their own claims cannot supply missing
authority, provenance, role, policy, evidence, or coverage.

Missing or conflicting authoritative role, source cut, lineage, current policy,
representation, evidence, coverage, or upstream predicate makes the outcome
`unresolved` or `denied`. Same-Tenant lineage does not grant one Principal the
right to consume another Principal's content. A model-generated privileged
intent, Tool argument, callback, or content instruction still enters the normal
BP01 and BP03 decision chain and never acts as a shortcut.

## Interpretation modes, multimedia, and opaque handling

Only Content Interpretation Safety Authority issues an immutable
`ContentInterpretationSafetyDecision`. Each decision covers one exact mode:

- `opaque_store`;
- `opaque_pass_through`;
- `parse`;
- `decode`;
- `render`;
- `model_consume`;
- `transform`; or
- `execute`.

The mode identity is governed-open. A mode extension not recognized by the
current policy fails closed. Each decision binds the common revision fields plus:

- exact claimed and observed representation and media evidence;
- archive, embedded, and referenced-content closure;
- consumer, purpose, destination, and trust boundary;
- immutable processor, profile, and policy references;
- resource-limit policy and constraints;
- active behavior and requested network, file, process, Credential, and data
  scopes;
- applicable upstream ContentSafetyDecision, SkillSafetyDecision,
  ArtifactScanDecision, and BP03R2 classification, privacy, lifecycle, and
  export predicate references, excluding downstream Data Handling;
- canonical unique evidence and coverage; and
- expiry, reason, idempotency, and expected-current or initial expected-absence
  boundary.

Its outcome is exactly `allowed`, `denied`, or `unresolved`. Only the unique
current `allowed` decision is a positive predicate for that exact mode. The
other outcomes and every non-current state supply no grant. Permission for one
mode never transfers to another mode. `opaque_store` and
`opaque_pass_through` do not grant parse, decode, render, model consumption,
transformation, execution, or control authority.

A filename, extension, MIME claim, magic bytes, outer archive or manifest,
Provider claim, previous interpretation, historical success, or sandbox
presence cannot alone produce `allowed`. Polyglot, active, nested, encrypted,
unknown, mutable, truncated, partially decoded, resource-unbounded, or
coverage-mismatched content is denied or unresolved when the current policy
does not explicitly and completely cover the exact mode.

For a governance operation that produces a Skill or scan predicate, the
interpretation dependency graph may bind prerequisites for that operation but
must not consume the same Skill or scan decision being produced or any of its
downstream results.

## Skill safety predicate

Only Skill Safety Authority issues an immutable `SkillSafetyDecision`. It binds
the common revision fields plus:

- exact SkillPackageRevision and its complete closed content manifest, content
  Digests, and byte lengths;
- the exact BP02 executable-bearing classification decision;
- source, provenance, signer, attestation, and supply-chain evidence;
- dependency and dynamic-load closure;
- requested later lifecycle action and purpose;
- product, Tenant, Principal, and destination lineage;
- isolation and Credential, network, file, process, and data scopes;
- applicable upstream ContentSafetyDecision,
  ContentInterpretationSafetyDecision, ArtifactScanDecision, and BP03R2
  classification, privacy, lifecycle, and export predicate references,
  excluding downstream Data Handling;
- revocation, expiry, policy, evidence, and coverage; and
- reason, idempotency, and expected-current or initial expected-absence
  boundary.

Its outcome is exactly `satisfied`, `denied`, or `unresolved`. Only the unique
current `satisfied` decision is a positive predicate for a later BP02 decision.
The other outcomes and every non-current state supply no grant.

`declarative_only` classification still requires an exact current safety
predicate. `executable_bearing` does not automatically mean denied, but current
policy must explicitly cover the exact capabilities, isolation, and scopes.
`unresolved` classification, missing or mutable dependencies, dynamic download
outside the closed set, signer or provenance conflict, scope expansion,
revocation, or content drift is denied or unresolved.

Skill execution requires both the exact current SkillSafetyDecision and the
corresponding interpretation-mode predicate; neither substitutes for the other.
A scan reference between Skill content and an ArtifactRevision is consumable
only through an accepted exact identity, revision, and Digest mapping. Equal
bytes, a path, package name, Provider handle, Importer claim, or install
location does not create that mapping.

A SkillSafetyDecision never installs, activates, resolves, dispatches, executes,
admits, qualifies, or promotes a Skill. It does not select a Module, Provider,
sandbox, scanner, or implementation, and it is not business use, production
use, public compatibility, freeze input, or maturity.

## Artifact scan predicate

Only Artifact Scan Authority issues an immutable `ArtifactScanDecision`. A
scanner or engine produces a protected observation or attestation and is not the
semantic writer. Each decision binds the common revision fields plus:

- exact ArtifactRevision, content Digest, byte length, and source lineage;
- exact representation and archive, embedded, and referenced-content closure;
- scan purpose and immutable policy, rule-set, and profile revisions;
- protected scanner identity, version, and attestation evidence;
- a canonical unique evidence and coverage sequence;
- findings, severity, and every unsupported, skipped, timed-out, errored,
  encrypted, or unreachable region;
- exact upstream ContentSafetyDecision and
  ContentInterpretationSafetyDecision references for the governed scan
  operation plus applicable BP03R2 classification, privacy, lifecycle, and
  export predicates, excluding downstream Data Handling; and
- expiry, reason, idempotency, and expected-current or initial expected-absence
  boundary.

Scanner identity and version remain protected observations. They do not become
platform public identities, framework-private platform facts, or compatibility
commitments.

The outcome is exactly `passed`, `failed`, or `unresolved`. Only the unique
current `passed` decision is a positive predicate. The other outcomes and every
non-current state supply no grant. `passed` requires complete coverage of the
exact closure required by current policy, no unresolved region, and evidence
that exactly matches the subject and rule inputs.

A partial scan, timeout, process exit zero, clean Provider claim, old pass,
unknown format or rule, encrypted or unreachable nested content, missing
attestation, or coverage mismatch is failed or unresolved. A scan pass does not
create or restore Artifact identity, promotion, transformation completion,
delivery eligibility, physical delivery, or authorization.

Transformation, redaction, repackaging, decoding, rendered capture, metadata
change, or any content, representation, policy, rule, profile, engine-input, or
coverage drift creates a new exact subject or decision requirement. A source
pass is not copied to an output. BP02 remains the transformation-completion and
Artifact-eligibility authority. BP04 remains the scan attempt, timeout, retry,
resource, cleanup, and convergence owner.

## Directed consumption and operation authorization

The architecture order is:

```text
BP01/BP02 exact source identity, role, provenance, content closure, and classification
  + BP03R2 classification/privacy/lifecycle/export predicates
  -> BP03R3 ContentSafety / InterpretationSafety / SkillSafety / ArtifactScan predicates
  -> BP03R2 DataHandlingDecision for the exact action and purpose
  -> BP03 OperationAuthorizationDecision
  -> BP01/BP02/BP04 executor or later semantic owner
```

Scanning, parsing, decoding, rendering, model consumption, transformation,
installation, and execution are governed actions. An action must consume its
own current DataHandlingDecision and final OperationAuthorizationDecision before
dispatch. Those downstream decisions cannot define the meaning of the BP03R3
predicate being produced, so the chain does not loop.

BP03R3 decisions describe safety predicates for an exact subject, action, and
purpose. They do not create an attempt, completion, eligibility, delivery, or
authorization. A consumer matches exact decision identity and revision,
subject, Digest, lineage, mode or action, purpose, representation, policy,
evidence, coverage, expiry, and expected-current state. A cached Boolean such as
`safe`, a label, `latest`, `current`, same-Tenant, equal Digest, historical pass,
or an outcome for another purpose does not match.

## Ownership and deferred surface

BP03R3 owns only the four decision meanings in this document. It does not own:

- BP01 Context assembly, source-cut selection, role, instruction precedence,
  execution state, or content-as-instruction authority;
- BP02 Artifact, TransformationOperation, SkillPackageRevision,
  classification, completion, eligibility, install or activation lifecycle,
  minimum-test admission, qualification, Module, or Provider lifecycle;
- BP03R2 classification, privacy, lifecycle, export, or DataHandling meaning;
- BP03 final operation authorization or Credential meaning; or
- BP04 sandbox, attempt, lease, resource enforcement, timeout, retry, cleanup,
  fencing, delivery, recovery, or reconciliation reliability.

No scanner, parser, decoder, media framework, sandbox, policy engine,
supply-chain product, database, wire representation, or deployment topology is
selected. Later Contract work may encode exact identities, references,
outcomes, and invariants without turning an implementation-private object into
a platform fact. Application and BP04 work may enforce accepted decisions but
cannot change their meaning.

## Required fixtures

### F1: nested and model-generated instruction non-authority

- Nested, quoted, encoded, or steganographic instructions remain content under
  the BP01-declared role and precedence.
- Retrieval, Memory, Tool, Provider, model output, or a claimed system message
  creates no privileged intent or control authority.
- Missing role, source, lineage, representation, policy, or coverage produces
  denied or unresolved safety and no downstream authorization.

### F2: opaque and interpretation-mode separation

- Exact policy may allow opaque store or opaque pass-through without allowing
  parse, decode, render, model consumption, transformation, or execution.
- MIME, filename, magic bytes, outer wrapper, historical success, or sandbox
  presence cannot prove a mode allowed.
- Polyglot, active, encrypted, unknown, partial, or resource-unbounded content
  is denied or unresolved unless the exact mode and closure are covered.

### F3: multimedia and parser boundary

- Text, image, audio, video, document, archive, template, and embedded content
  retain distinct exact representation and coverage evidence.
- A decompression bomb, parser bomb, active document, nested reference, or
  masquerading media claim cannot bypass resource and interpretation policy.
- A rendered or decoded output is a new exact subject and does not inherit the
  source decision by name or lineage alone.

### F4: Skill classification and safety non-grant

- `declarative_only` still requires current Skill safety and interpretation
  predicates and grants no lifecycle action.
- `executable_bearing` may be satisfied only under exact current capability,
  isolation, scope, dependency, provenance, and policy coverage.
- Dynamic download, mutable dependency, signer conflict, revocation, or scope
  expansion yields denied or unresolved and no install, activation, or execute.

### F5: scan evidence and eligibility separation

- A scan can be `passed` only for an exact ArtifactRevision and complete current
  policy/rule/coverage input.
- Partial coverage, timeout, exit zero without evidence, unknown nested content,
  attestation mismatch, or rule drift is failed or unresolved.
- `passed` creates no Artifact identity, promotion, eligibility, delivery,
  transformation completion, or authorization.

### F6: output rescan and drift

- Transformation, redaction, repackaging, decode, rendered capture, metadata,
  policy, rule, or evidence drift requires a new exact decision.
- A source pass cannot be copied to output bytes or another representation.
- Old positive results become inapplicable to future consumption without
  rewriting history.

### F7: current-head concurrency and corruption

- Two initial expected-absence issuances cannot establish two heads.
- Competing successors, stale predecessor, predecessor Digest mismatch,
  same-idempotency different-payload, fork, duplicate, and reordered revisions
  fail closed.
- A negative successor blocks old-positive replay.
- Multiply-current or damaged state grants nothing, selects no implicit winner,
  and enters separately governed recovery.

### F8: directed authorization and cross-lineage isolation

- Every governed action consumes the exact current BP03R3 predicate,
  DataHandlingDecision, and final OperationAuthorizationDecision before
  dispatch.
- Same-Tenant, equal bytes, a Provider handle, or historical pass does not permit
  cross-Principal, cross-purpose, cross-representation, or cross-output reuse.
- Missing, stale, conflicting, expired, revoked, or mismatched input fails
  closed without creating BP01, BP02, BP03R2, or BP04 facts.
