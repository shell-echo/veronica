# CT28 finite encoding and trust boundary

## Closed encoding and actual upstream input

Reuse closed JSON Schema 2020-12, bounded JCS/SHA-256, NFC case-sensitive labels,
exact kind/id/revision/Digest references and local schema resolution. Raw content
hex retains CT13's byte semantics, including empty content. The schema embeds
unchanged CT13 database/request/envelope definitions under renamed local references;
actual CT13 validators independently validate the source database and consumption.
Typed scope and actor objects use actual CT02 Snapshot validation, not open JSON
as an authorization claim. No external schema retrieval is possible.

An envelope has database, request and payload_digest. The database has CT28 records,
explicit current references and a separate original CT13 database under skill.
The input cut commits all own record Digests, current refs, the actual CT13 input
cut and a base derived from already validated initial CT13 history. CT28 records
are never inserted into CT13's input cut or substituted for its owned decisions.

CT28 reconstructs a real CT13 Model from its validated history. Every safety issue
or fresh consumption resolves the actual current package, its original creator,
classification and manifest, and calls Model.consume with the exact original
classification input. This rechecks current content, closure, Digests, lengths,
classifier, coverage, observations, attestation conflicts and classification outcome.
A conformant unresolved classification remains unresolved safety. Successful CT28
observations also preserve CT13 supplied-revision high-water and attestation knowledge;
omission cannot restore a known older positive. The source wrapper permits only
actual CT13 revise/classify commands and rejects historical inner cache reuse.

## Identity and protected intent

The protected context binds an exact package revision and immutable intent. Scope,
actor, package and intent cannot change under a context identity. The actor must be
the actual package revision's creator; package and actor typed lineage must match.
This finite profile has the same Principal and scope at the destination. Unknown
or mismatched ownership rejects before a decision can reserve a head.

Intent binds later action and purpose, exact destination and its lineage, governed
interpretation-mode tuple, capabilities, isolation profile, five independent scope
sets (Credential, network, file, process, data), sources/source lineage, signer,
dependency roots and declared dynamic loads. A mode is the CT27-style exact tuple
[interpretation.mode, namespace owner, local identity, revision]; it is a protected
projection binding here, not a direct CT27 source mapping. The execute action in
this finite profile requires [interpretation.mode, veronica, execute, 1].

Policy explicitly covers the action, mode, classification, capabilities, isolation,
scopes, sources and signers. Executable-bearing is not automatically denied;
declarative-only never bypasses these checks. Case, identity and revision matter.
Equal bytes, package names, paths or historical success never merge package identity.

## Dependency closure and supply-chain evidence

Protected dependency nodes bind immutable dependency revision refs, Digest/length,
source, signer, child refs and state. They describe a finite declared dependency
closure; CT28 neither resolves URLs nor obtains packages. All selected nodes must
be reachable from declared roots, no node may be missing/mutable/unknown/revoked,
and dynamic loads must be inside that exact set. Dependency cycles reject before
any domain gap; unknown leaves cannot hide a known cycle elsewhere. Source/signers
must be covered by policy. Full dependency-owner composition remains future work.
An exact external dependency revision permanently binds its content Digest, length,
source, signer and children across supplied rows and accepted history. A later
observation may change lifetime or state, but cannot rebind that immutable payload;
omitting an earlier row does not erase the commitment.

Exactly one protected supply-chain evidence record binds the context, authority,
attestation, exact origin, complete unique content-and-dependency coverage and the
exact current protected dependency row references,
capabilities, isolation, scopes, dynamic loads, provenance finding, revocation,
uncertainties and current lifetime. Observation mismatches cannot expand requested
scope or policy. The evidence has no actual signature verification or detection
claim. Reusing an attestation reference for a different payload rejects, including
when that payload is in a non-current supplied row. New evidence needs a new exact
attestation. Advancing a dependency observation requires fresh evidence committing
that exact row even when its immutable content is unchanged. Revoked/denied evidence
cannot satisfy; incomplete or unknown evidence
and declared uncertainty supply no positive predicate.

All semantic sets use canonical JCS order and uniqueness; reference sets also forbid
multiple revisions of one logical identity. The caller must supply that order;
validation never silently repairs a reordered set. Source provenance and lineage
must equal the unions in the actual complete CT13 manifest.

## Normalized prerequisite and scan boundaries

Content safety, interpretation safety and BP03R2 classification/privacy/lifecycle/
export projections are required conservatively for every content node. A scan is
also required when exact current policy says so. Each protected projection binds
its declaring authority, exact decision ref, package, subject, action, purpose,
destination lineage, coverage, state/expiry, outcome, mode where applicable and
acyclic dependency refs. A content-specific projection covers only that content;
a package projection may cover the whole closed set. Missing, stale, nonpositive
or wrong-mode projections supply no positive predicate. Downstream DataHandling,
authorization, attempt, completion, eligibility and delivery are not input kinds.
SkillSafety decision edges are excluded to prevent a self-produced governance loop.

The projection sequence must exactly match current policy. All available structural
branches, owner/context bindings and policy sets are checked before domain gaps
may issue unresolved. Missing leaves do not conceal a known forbidden edge or cycle.
These rows are protected normalized input premises; issuer strings do not authenticate
real authorities. CT28 does not claim actual CT26/CT27/scan/BP03R2 current-head checks.
There is no accepted direct CT13-to-CT27 mapping in these finite candidates. A future
executor must additionally consume the real exact current interpretation decision,
DataHandling and final authorization; the projected execute mode is insufficient.

An Artifact scan ref is usable only with a protected accepted BP02 mapping binding
exact Skill package/content and ArtifactRevision refs, each with revision/Digest,
plus the actual CT13 content Digest and byte length. Mapping state, currentness and
identity are checked separately from byte equality. Equal bytes, an install path,
Provider handle or Importer claim cannot manufacture this mapping. These protected
mapping inputs do not issue an Artifact or create a BP02 lifecycle fact.

## Issuance, consumption and atomicity

Only Skill Safety Authority issues satisfied/denied/unresolved revisions. Each owns
its canonical full payload, exact request/upstream inputs, manifest/classification,
intent, issuance time, reason, expiry and immutable predecessor. First issuance
uses expected absence; successors use exact expected current. Noncanonical or
structurally invalid input rejects atomically; only enumerated domain gaps may
produce unresolved. Damaged heads or incomplete predecessor chains reject without
choosing a semantic winner.

Fresh consumption matches exact context, package, actor/scope, action, purpose,
destination and mode; requires the unique current satisfied unexpired head; then
repeats actual CT13 and all protected current input checks. Old positive decisions
cannot survive negative successors or observed input drift. The result is only a
fixture_skill_safety_satisfied predicate, never installation, activation, resolution,
dispatch, execution, admission, qualification, promotion or maturity.

Exact historical outer replay returns its original detached receipt; it is not a
fresh consumption or action. Changed payload conflicts. Publication of owned records,
heads, immutable bindings, high-water, semantic slots, attestations, nested source
state, history and idempotency is staged atomically. Exceptions publish none of them.
History reconstruction requires the same exact validated initial CT13 history and
bounded accepted CT28 events, independently of Git. Returned/supplied objects are
detached. There is no durable store, external publication, concurrent service or
production recovery claim.

Inherited primitive segments remain at most 64 KiB. A CT28 database has at most 96
own rows plus the original CT13 bounded database; the total envelope is at most
1 MiB. CT28 journals have at most 32 events and 8 MiB, and the initial CT13 journal
retains its original limits. These finite fixture bounds do not change platform limits.
