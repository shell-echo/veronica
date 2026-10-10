# CT29 finite encoding and trust boundary

## Closed input and actual Artifact owner

Reuse bounded closed JSON Schema 2020-12, JCS/SHA-256, NFC case-sensitive labels,
exact kind/id/revision/Digest references and local-only schema resolution. Raw
content_hex retains byte semantics including zero bytes. Embedded CT11 definitions
retain original constraints under renamed references; original CT11 validators
independently validate the source database and any source-owner command.

Model initialization replays the actual bounded CT11 history. A scan never accepts
caller-supplied Artifact heads. It verifies owned Artifact, revision and promotion
payload Digests, complete linear revision chain, creation request, original actor,
source, metadata, content Digest/length and CT02 lineage. Actual CT11 Database,
continuity and source_for validate source bytes and source history; no fabricated
delivery.check or eligibility request supplies an identity proof. A damaged owned
chain rejects before scan issuance. Current complete source input remains a trust
premise; this model does not authenticate remote stores.

Artifact identity and content Digest remain distinct. Equal bytes do not merge
Artifacts or transfer scan decisions. An exact older immutable revision can still
be scanned if its original source is current; the logical Artifact's newest-version
alias does not invalidate every older revision. Source drift blocks positive
consumption and may produce an unresolved successor. A new transformed, redacted,
repackaged, decoded or captured output requires its own exact subject and decision.

The database contains CT29 records/current refs and the original CT11 source database
under artifact. The input cut binds own record Digests/current refs, the original
CT11 source cut and a base derived from validated initial Artifact history. CT29
records never enter or replace CT11's source facts or its historical BP03 assertions.
An explicit fixture source-owner wrapper accepts only actual CT11 promote commands;
it validates matching inner/outer databases and rejects reuse of historical inner
idempotency. It does not derive promotion from a scan result or expose eligibility.

## Intent, representation and closed regions

An immutable protected same-Principal context binds exact ArtifactRevision, scan
action, purpose, destination lineage, interpretation-mode tuple and separate
Credential/network/file/process/data scope sets. The actor is the revision creator;
this conservative profile does not implement delegated or cross-Principal scanning.
Changing context identity cannot create a second head for the same immutable intent.
Modes use the governed tuple [interpretation.mode, namespace owner, name, revision];
only the exact mode recognized by current policy and interpretation input qualifies.
No mode supplies dispatch or grants another mode.

One protected current closure has at most 16 unique exact region identities. The
root is the actual ArtifactRevision. Every other node has a scan-content identity,
exact parent and archive/embedded/referenced relation. Missing parents, multiple
roots, disconnected cycles and noncanonical or duplicate identities reject.
Each exact content reference permanently binds its Digest/length across observations,
including prior rows later omitted. Root Digest/length and claimed media match CT11.
A known BP02 observed media value must also match; when it is unknown, a protected
scanner observation may supply observed media without rewriting BP02 metadata.

Policy explicitly enumerates recognized declared/observed representation pairs.
Unknown observed format never passes. All nodes must be complete in this finite
profile; unsupported, skipped, timed_out, errored, encrypted, unreachable, unknown,
mutable or truncated regions cannot pass. There is no archive extraction, network
resolution or real parser; protected closure completeness is an input premise.
Different representation or containment evidence advances the closure observation,
and the old scan cannot be freshly consumed against the newer observation.

## Rules, engine observations and evidence

Policy binds exact rule-set, rule references, profile, engine-input reference,
protected scanner identity/version, evidence authority, current closure, one evidence
record and all prerequisites. Requested scopes must fit the corresponding policy
sets. Scanner identity and
version are closed observation strings, not new public platform identities or SDK
objects. Finding severities and allowed_severities are this finite policy profile's
explicit comparison vocabulary, not a global platform severity taxonomy.

Exactly one protected evidence record binds context, authority, attestation, closure
reference and canonical node Digest, rule-set/rules/profile/engine input/scanner,
complete unique coverage and per-region status, findings with exact rule/subject and
severity, uncertainty, revocation and lifetime. Its coverage and region sequence
must each equal the whole closure. A clean outcome cannot hide findings; unknown
outcome remains nonpositive. Each finding must use a covered subject and current
rule; a severity outside policy allowance fails. Policy denial, revoked evidence
or a negative prerequisite fails; incomplete knowledge is unresolved.

An attestation ref cannot be rebound to a changed payload, even in a non-current
provided row. Every revised evidence payload needs a new exact attestation. A new
closure observation, rule-set/rule/profile/scanner version or engine input cannot
reuse evidence for the old input. A policy change reevaluates all bindings and
findings under a new scan decision; no historical pass is inferred. An exit code,
including zero, has no influence on positive evidence qualification.

All semantic sets use canonical JCS order and exact uniqueness. Reference sets
additionally forbid multiple revisions of one logical identity. Caller input is
validated without sorting or repairing it into conformance.

## Directed prerequisites and non-grant consumption

Every decision requires protected normalized ContentSafety, InterpretationSafety,
classification, privacy, lifecycle and export projections, conservatively covering
every region. Each binds its exact current decision, declaring owner, Artifact,
region/closure coverage, scan action/purpose/destination, mode where applicable,
expiry, outcome and upstream decision refs. Their positive outcomes remain distinct.
A region-specific projection covers that region only; an Artifact projection may
cover its entire closure.

Policy and request select the same complete prerequisite set. The graph closes over
exact selected refs and is acyclic. This finite scan profile excludes all scan
predicate edges as well as downstream handling, authorization, attempt, completion,
eligibility and delivery inputs. Known forbidden edges/cycles and available binding
errors are checked before domain gaps, even when other leaves or the closure are
missing. An unknown leaf cannot conceal a known self-produced governance loop.

These projections do not prove actual CT26/27 or BP03R2 current heads. Existing CT27
adapters bind BP01 source-unit cuts, while CT11 binds raw Artifact bytes; no accepted
cross-owner subject mapping exists here. Equal bytes, path or Provider metadata
cannot invent it. A real scanner action must separately consume its actual current
DataHandling and final OperationAuthorizationDecision before dispatch. CT29 exposes
only fixture_scan_passed for later semantic consumption, with every grant flag false;
it cannot issue that action, restore Artifact eligibility or create BP04 delivery.

## Current heads, replay and atomic publication

Only Artifact Scan Authority owns passed/failed/unresolved scan revisions. Their
canonical payload binds the exact subject/version, intent, request/current inputs,
reason, issuance time, expiry, idempotency and predecessor. Initial absence and
successors use expected-current CAS. Same-idempotency changed payload, stale CAS,
forked/missing/reordered or damaged head state rejects without selecting a winner.
A denied or unresolved successor defeats old-positive fresh consumption.

Fresh consumption requires the exact unique current passed unexpired head, matches
subject/actor/scope/action/purpose/destination/mode, then repeats source, closure,
policy, evidence and all prerequisite checks. Supplied revision high-water, immutable
content bindings and attestation knowledge persist after accepted observations;
omitting a newer observed input cannot restore an older pass. A failed transaction
publishes no knowledge: complete fresh protected cuts remain necessary on every
request, not a claim of persistent knowledge across arbitrary failed attempts.

Exact historical outer replay returns a detached receipt without advancing state;
it is never fresh consumption. Owned records, heads, immutable bindings, knowledge,
publication intent, nested Artifact state, history and replay cache are staged
atomically. Late exceptions publish none. Recovery revalidates the bounded accepted
journal with the same exact initial CT11 history, without Git. No durable storage,
concurrent service or real crash-recovery guarantee is claimed.

Inherited primitive segments remain at most 64 KiB. CT29 permits at most 96 own rows,
plus the original bounded CT11 database, and a total envelope budget of 1 MiB.
Own journals have at most 32 events/8 MiB; initial CT11 history retains its original
32-event/4-MiB limits. These are fixture budgets, not platform content-size limits.
