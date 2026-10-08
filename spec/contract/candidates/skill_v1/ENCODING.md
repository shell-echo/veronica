# CT13 Skill content and classification encoding

## Authority and finite boundary

Member03 Skill/F7 and ADR-BP02-007-R1 in accepted r27 define the domain. The
catalog pins source bytes and exact sections; the launcher separately verifies
the complete accepted package/record. BP03 owns Skill safety, interpretation,
provenance/supply-chain and authorization. F08 owns Skill installation/activation
and directional interoperability. No real parser, importer, classifier, protocol,
Module, Provider, runtime or scanner is selected or invoked here.

Protected classifier observations are **synthetic external inputs**. The oracle
checks coverage and binding; it does not infer arbitrary program behavior from
bytes or authenticate a real classifier. A claimed complete observation only
means the finite fixture assumption holds. Full engine admission, attestation
verification, semantic correctness and authenticated current authorities remain
future owner work. The fixture's typed actor is checked with actual CT02 lineage
and authentication inputs; that finite snapshot is not production authentication.

## Closed input encoding

An envelope contains `database`, `request`, `payload_digest`. Database is a bounded
set of immutable `content`, `classifier` and `observation` rows, explicit current
references and a typed CT02 lineage snapshot. Row references bind kind/id/revision
and JCS SHA-256 of the entire payload. Duplicate rows, multiple current heads,
unresolved current references, noncanonical identities, cross-event reference
rebinding and corrupt encodings reject the request without mutation.

The input cut commits sorted row Digests, sorted current refs and the lineage
Digest. The request commits the cut and all exact selected references; its JCS
SHA-256 is `payload_digest`. Arrays with semantic order retain that order. Changing
a proof/reference/current input under the same idempotency key conflicts. No
Boolean `safe` or package self-claim substitutes for a reference-bound decision.

Content rows bind exact scope, raw bytes encoded as lowercase hex, raw SHA-256,
byte length, media claim, nonempty provenance and source-lineage reference sets,
and sorted unique immutable content references. The media claim is metadata, not
classification. Content references cannot be a mutable path, URL or Provider
handle. All graph nodes in this profile have the same exact typed scope; broader
cross-scope import/access needs a separately governed boundary.

Classifier rows are governed BP02 input projections binding exact scope/purpose,
policy, protected engine identity, rule revision, representation and a complete-
closure coverage policy. They are not observations and do not classify a package.
For this finite profile, a current input must be the highest supplied revision
for its kind/id and cannot precede any revision already observed by the model.
The model persists the highest revision of **every supplied row**, even when a
stale current pointer obscures that row; journal recovery restores this knowledge.
Omitting a known higher classifier, content or observation revision cannot restore
old positive classification. Supplied rows are admitted input revisions, not unpublished candidate revisions. The model
cannot discover omitted, previously unseen remote revisions or authenticate a
remote current head. Full input freshness remains external.

## Package revision and graph closure

`revise` creates a logical Skill identity from JCS-Digest
`["ct13.skill", scope, name]`, or a successor revision of that identity. Initial
issuance requires expected absence, successors the exact current package ref.
The request, logical identity and revision are separate immutable records.
An existing identity can acquire new content/provenance only in a new explicit
revision; equal bytes never merge logical identity, scope or classification.

Entries are unique, lexically sorted logical member names and exact content refs.
Names are NFC, relative slash-separated identifiers with no empty/dot/dot-dot
segments or backslashes. They are never opened as filesystem paths. Case and
whitespace are preserved; there is no archive extraction. Entry aliases may
refer to one node; a node contributes its bytes once to the closure manifest.

The oracle traverses every declared reference from every entry, resolving exact
current nodes, validating raw byte Digest/length and scope, and refusing cycles,
missing nodes, duplicate/reordered refs or a closure with extra/unreachable nodes.
The manifest binds entries plus canonically ordered node refs, raw Digests,
lengths, provenance, lineage and dependency references, and total byte length.
The immutable SkillPackageRevision records that manifest, its JCS Digest, closure,
scope/purpose, predecessor, request and initial governed classifier input. It is
not an installation/activation/qualification identity or a claim of safety.

A missing dependency at creation refuses issuance of a closed revision; no fake
partial revision is called complete. An existing intact revision can later be
classified `unresolved` when its current content is unavailable/stale, or classifier
evidence reveals undeclared or unknown referenced content. Thus immutable content
integrity and fail-closed current classification are separate checks.

## Coverage observations and classification

An observation binds one exact package revision and content node, classifier input,
protected engine, scope/purpose, raw content Digest/length, representation,
observed immutable references, behavior, coverage/status and protected attestation
reference. This is a finite protected-input projection, not an external semantic
writer. Its `issuer` marker is not a signature or proof of authentication.

For an entire exact closure, classification requires exactly one current matching
observation per node and no observation for a node outside that closure. The
selected evidence vector is exactly in canonical manifest-node order. Scope,
purpose, engine, representation, Digests, lengths and observed references match
the governed inputs and manifest. Coverage is complete and status is observed.
The same attestation reference cannot be rebound to a different observation
payload, including non-current rows or previously accepted events; once an
attestation conflict is observed it cannot become positive by omission later.

- All nodes proven `non_executable` under those finite governed inputs produce
  `declarative_only`.
- Known script, code, binary, command, installer, macro, active-template or
  resource-triggered behavior produces `executable_bearing` when coverage is complete.
- Any missing/stale/conflicting/partial/masquerading input, unknown behavior,
  dynamic loading/download or newly observed outside reference produces
  `unresolved`. Uncertainty dominates a known executable observation.

Dynamic behavior conservatively remains unresolved in this profile. Member03
permits executable-bearing or unresolved; CT13 promises no broader static proof.
Outer declarative wrappers, names, extensions, MIME values, manifests, package
locations, Importers and historical execution have no classification authority.

`classify` is an explicit BP02 fixture command, not an automatic reaction to an
observation. It requires the current exact package revision and expected current
classification decision or absence. The result binds package/manifest, scope,
purpose, classifier, full input cut, selected coverage, request, predecessor,
computed outcome and deterministic uncertainty reasons. A new classifier may
produce a new decision for the same immutable content revision; content changes
require a new package revision. Old records are never rewritten.

## Consumption, recovery and resource bounds

`consume` is a read-only check of the exact directed classification input to BP03,
not a Skill use operation. It matches the current package and decision, classifier,
evidence and complete input cut, then repeats classification checks. It propagates
all three outcomes explicitly, including unresolved, and never substitutes for a
later safety, authorization or lifecycle decision. Missing BP03 inputs cannot
cause any use because this candidate exposes no such operation or grant. Artifact
scan mapping also remains separate; equal bytes cannot create a Skill/Artifact map.

Every result returns false for installation, activation, resolution, dispatch,
parsing, rendering, execution, safety, authorization, minimum-test admission,
qualification, business/production use, public compatibility, freeze input and
maturity. Executable-bearing is not automatically denied by this classifier, and
declarative-only is not automatically authorized. Unknown commands/extra grant
fields fail. Current input drift blocks old positive consumption; a later negative
decision supersedes the head while preserving history.

Same-key/same-payload replay returns only a detached historical receipt, with no
head change or new consumption. A different payload conflicts. Recovery replays
complete accepted events, rejecting duplicate/out-of-order journals. Rejection
is atomic; input, snapshot, history and result objects are detached. Consumption
does not advance knowledge or mutate model state; the caller must provide fresh
authenticated inputs in a real implementation.

The unchanged CT01 primitive bound is 64 KiB per segment. An envelope is at most
512 KiB over request, records, current and lineage segments; at most 128 input rows,
32 closure nodes, 16 entries, 8 references/provenance/lineage items per node and
8 KiB raw bytes per node. The accepted journal is at most 32 events and 4 MiB.
These are fixture resource limits, not platform limits. Existing CT01-CT12,
Blueprint, dependency locks and admitted tool/cache bytes remain unchanged.
