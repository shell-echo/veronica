# CT102 Consumed protective intent to minimal client progress observation

Implementation supersession: [CT103 unified lifecycle](CT103_UNIFIED_PROTECTIVE_INTENT_LIFECYCLE.md) replaces this private implementation in `protective_intent_v1` with one canonical native journal. Historical private formats have no compatibility promise; no adapter or parallel old implementation is retained. The earlier verification below describes its original scope; the current combined implementation is accepted only through CT103 verification and review. Physical execution-owner fencing, suspension completion and complete Run observation remain open.

## Status, phases and ownership

`accepted / protective-progress-observation-closed`. Owner authorizes audit,
this bounded implementation, verification, independent dual review, commits and
push to the current branch followed by local/remote equality. Principal owns
architecture, runtime, fixtures, integration and acceptance. Separately assigned
test work owns only its named new file; two uninvolved reviewers inspect the
precise candidate. Phases: audit/plan; genuine positive/capacity and implementation;
frozen verification, reviews and delivery. Baseline is locked in task context.

## Authority, gaps and actual reachability

Sole architecture is accepted veronica-blueprint-kernel-v1-revision-0027, Digest
sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd,
authority veronica-repository-owner, AcceptanceRecord
aa65ed48-1462-4711-990a-7f85ee1ee00a, record Digest
sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895.
Applicable members00/01/02/04/06/07/08/11 and ADR-BP01-004/005/006/007/008/009-R1,
BP03-001/002-R1 and BP04-001/004/005-R1 retain source ownership, client snapshot/
event semantics, reauthorization, handling and stream reconciliation. Root AGENTS,
STATUS, plan index and CT56 govern repository work. Actual unchanged CT101 through
CT98/97/58/06, CT30 and CT07 are implementation inputs; CT61/79/81/88/90 provide
consumer/profile boundary comparisons.

CT101 has a genuine final consuming receipt, destination protocol successor and
watermark for the mapped protective intent, but no client projection or reconnect.
Original CT07 execution records require full Context/History/Workspace/Lease and
other source relationships. Original CT61/90 require a complete CT08 source-bundle;
CT83 result cuts, opaque attempts and the missing complete Lease/effects/Provider
sources cannot supply it. CT79/81/88 are WorkOrder or terminal profiles. None can
be relabelled as this still-suspending parent's full Run observation.

A smaller surface is reachable: the actually consumed CT99/98 native Run row has
exact lineage, identity/revision, suspending phase, null outcome and known ownership.
Like CT79's private minimal progress adapter, expose only these proven fields and
source payload commitment through a distinct private progress schema, retaining
original CT07 request/predicate/database mechanics. Missing fields are omitted,
never filled with invented absence. This is the selected finite slice.

## Scope and invariants

Initially reconstruct complete raw CT101 bootstrap/journal and all upstream
owners. Require actual final receipt/state/watermark, exact mapped Outbox and
native current suspending parent. Retain all raw components, full material/mapping/
final, entire native CT30 mutable state and complete derived presentation. Source
validators are transient full owners; no selective source cache or BP01 writer is
persisted. Pre-final prefixes are valid upstream but outside this closed-source
profile and reject during protected construction. A resolver/snapshot is not input.

The minimal progress contains exact native Run ref, lineage, suspending/null
outcome/ownership, original source transaction and complete native row digest/byte
length. It conveys a suspension request, never fenced/suspended/complete or whole
tree progress. No Context, Lease, effects or source-bundle alias is created. Original
Run transaction, CT99 source transaction and CT101 consuming transaction remain
distinct. Derived client presentation is built after verified consumption; it does
not retroactively become an atomic member of the earlier consuming transaction.

One distinct versioned stream/projection/retention identity, one sequence1 event
with no predecessor, and one current snapshot anchored at that event/source.
The snapshot-only request has events=[]; the sole event is an anchor, not an
invented retained history or arbitrary replay range. Source Outbox/watermark
sequence is1 and the exact final consuming cut qualifies this view. Stream and
retention references remain protected profile inputs, not actual policy services.
Client cursor is an observation: matching cursor converges; an absent event or
the known anchor with a stale/future sequence detects a gap and converges from the
governed snapshot. Unknown/rebound event references and another stream reject.
This known-anchor restriction follows the original native reference closure and
does not invent a retained history. No cursor changes execution or implies
publication/consumption success.

Every reconnect independently validates all original CT07 source-cuts,
classification, privacy, lifecycle, export, content-safety, interpretation,
projection, stream-reconciliation, handling and authorization predicates. Preserve
role/issuer/request/dependency/upstream/current-pointer binding and require the
exact unique current predicate for each role. Projection/reconciliation predicate
identities additionally bind the complete verified source/consuming/input cut.
Success/receipt/cursor/old positive proofs grant none of these current permissions.
Refuse/unknown, stale/missing/conflicting/wrong-issuer or unbound evidence rejects.

Request actor/purpose/snapshot/event set and all nonpredicate source bytes/current
slots must match the recomputed protected view. Only cursor varies within the
snapshot profile. Apply every native predicate before reporting any cursor gap or
client data. Reconnect is read-only and repeatable, creates no event/claim, and
returns detached minimal progress/snapshot/anchor, without raw source material,
predicate rows, hidden full Run fields or permission to execute/use results.
Protected construction view and bootstrap are not client permissions. Full raw
restore rederives presentation and final proof; corruption rejects, never repairs.

## Alternatives, bounds and verification

Reuse admitted stdlib/unittest/JSON Schema/JCS, full CT101 replay, native CT30 state
and original CT07 Database/predicate validation. Follow CT79's private schema adapter
pattern; full CT07 execution encoding would fabricate unknown fields, CT61/90 need
missing bundles and generic UI/queue frameworks cannot issue these authorities.
Custom code only defines the reduced private projection and single-snapshot
reconciliation. No new dependencies/services/tools/configuration, public fact or
compatibility promise; original candidates and schemas remain unchanged.

Twenty-six fixed complete persisted segments: twenty raw components (eighteen
CT100 components plus CT101 input lock and entire Inbox/consume journal); full
material, mapping and final; all native CT30 state excluding immutable schema
mechanics; complete presentation; own input control. Aggregate16MiB and equal seal
budget, no sharing discount, truncation, dynamic splitting or selective cache.
Components100000 expanded nodes/depth48/string262144. Bound before copy/JCS. Client
envelopes/responses retain original64KiB JCS/primitive and128-record limits; no new
outer journal or native bound changes. First prove genuine positive and capacity;
stop and revise the plan before material scope/input/bounds changes.

Test real full source/final replay and actual native predicate calls; independently
recompute twenty raw commitments, projection/digests/lineage/transactions/anchor;
matching/stale/future/foreign cursors, exact repeat/recovery and detached outputs;
every independent refusal/unknown, wrong owner/current/conflict/request/closure/
cut, forged source/current/snapshot/event, pre-final/missing/corrupt raw journals,
all persisted cache/seal/structural/aggregate and client envelope/response bounds.
No fake native positive. Freeze source; current/no-Git new suites and affected
original CT07 authorization/reconnect smoke must pass with actual parent and
coordinator exits0. Compare prior source/fixture/schema/transitive/tool/Blueprint
bytes before retaining old evidence only in unchanged scope. Principal inspects
combined diff, actual source/client chain and assertions. Require paths/links/AST/
JSON/allowlist, Git whitespace and two uninvolved precise-source reviews. Only five
closing reports may change after freeze.

## Whitelist, non-goals, stops, rollback, deviations and risks

Only STATUS.md, plans/README.md, this plan,
plans/contract_foundation/CT56_COMPOSITION_GAPS.md,
plans/contract_foundation/CT102_REVIEW.md,
spec/contract/candidates/protective_progress_observation_v1/ and new owned scratch
plans/contract_foundation/.checks/ct102-20261021*/. Preserve older candidates,
Blueprint/AGENTS, tools/locks/config/credentials, old scratch and user work.

No original CT08/61/90 full Run/client surface, arbitrary event history, live source
updates, WorkOrder/tree observation, execution/result-use permission, physical old
owner fencing, completed suspension/checkpoint/resume, complete source collections,
real authentication/latestness/delivery, source transaction repair, durable storage/
concurrency, issued Contract, Application/Gate/production claim. Authentic protected
sources/config/current predicates and closed serial memory remain premises; no
real BP03/BP04 issuer producer is newly connected. Stop affected work on authority/
input drift, absent genuine positive/capacity, ownership conflict, material scope/
bounds change, invalid evidence or required finding. Preserve reviewable diff and
update plan before dependent writes. Rollback uses a new explicit commit/indexed
slice, never history rewrite or user cleanup. No known authority deviation; private
single-snapshot profile and protected-input authenticity remain limitations.

## Delivered finite state and verification

All three finite phases are complete; remaining work within this slice is zero.
Full raw CT101 replay proves the exact mapped Outbox/final receipt, destination
state and watermark. The actual source Run row derives a private minimal progress
with exact lineage, source, suspending phase, null outcome, known ownership and
whole-row digest/bytes/original transaction. Missing complete Run fields remain
omitted. Client stream/projection/retention and the sequence1 snapshot/event anchor
bind the verified consuming cut; these are derived after consumption and do not
retroactively join its transaction or prove physical event publication.

Every reconnect checks exact source/current/request/cut, all eleven original CT07
predicates and the full snapshot/anchor relationship before returning data or gap
metadata. Matching cursor converges; absent/known event with stale/future sequence
detects a gap and converges from snapshot. Foreign streams, unknown/rebound event
refs and nonempty event requests reject. Reads/retries are pure; all grants remain
false. Outputs are detached minimal progress/snapshot/anchor without raw material,
predicate rows, complete Run data or execution/result-use permission. Full raw
recovery rederives the presentation; pre-final or damaged sources and cache/seal
corruption reject. Principal inspected combined diff, actual native predicate and
source chain, and test assertions. No source changed after the final freeze.

Initial current/no-Git runs each passed three methods before the fourth expected
the later source-byte diagnostic for a self-consistent source/snapshot replacement.
Request binding correctly refused it first. The expected code/comment was corrected.
An independent review then requested direct source-byte guard coverage; an extra
valid progress record with the original request/current/proofs intact was added.
Intermediate runs were stopped through their verified owned native children before
source edits. Both failed/interrupted diagnostic pairs are retained. Runtime,
fixture and original native bytes stayed unchanged during these test corrections. Both complete final suites below
were repeated on the final freeze; earlier genuine probe and original CT07 smoke
remain valid only for their unchanged runtime/native scope. The review coverage
finding is closed by the added independent negative and exact-candidate re-review. A later
run passed four methods before finding a test issuer outside the native Schema
enum. It was replaced with a valid but wrongly owned issuer; explicit Schema
prechecks now precede those semantic negative assertions. Those failed diagnostic
runs are also retained, and their passing cases do not substitute for final runs.

Frozen current and no-Git each passed8 unique methods. Affected original CT07 every
predicate fail-closed, cursor-gap convergence, actor/proof drift, snapshot-current
and anchor-mismatch smoke passed5. Final suite and reused probe/smoke parents and coordinators all
exited0. Two uninvolved precise-source reviews independently returned P1/P2/P3=
0/0/0 with zero open findings. Both were read-only and ran no tests/scripts;
principal verified all closing runtime, byte and report conditions.

The no-Git export has1939 frozen paths;1934 nonreport files match current source,
with five closing reports checked separately. All1925 prior nonreport source/
fixture/schema/transitive/tool/Blueprint bytes remain unchanged. Prior CT101
current/no-Git8 and CT30 smoke5 plus retained deeper evidence are reused only in
their unchanged scope; no old full suite was newly rerun. Paths/links/AST/JSON,
allowlist and Git whitespace passed. Existing isolated admitted Darwin arm64
Python3.13.16, tools and accepted r27 checks passed before/after runs without new
dependencies, installation, tools or configuration. Twenty-six complete persisted
segments charge 1804674 bytes both before and after the read, within16MiB plus
equal seals. Genuine client envelope 21635 and response 4868 bytes fit
unchanged64KiB limits. Original source/native bounds remain unchanged.

No authority deviation or source/native limit change was required. The cursor
scope is explicitly restricted to absent/known anchor under original reference
closure; unknown/rebound events reject without inventing a retained history.
Authentic protected sources/config/current predicates, stream/retention inputs
and closed serial memory remain premises. This finite unissued profile observes
only the verified source cut. Full CT08/61/90 Run/client observation, global latest
Run state, complete source collections, physical BP01 fencing, completed suspension,
checkpoint/resume, actual transport/persistence, original transaction repair and
Application/platform Gate/production qualification remain open. Successors require
their own actual producer audit and indexed bounded plan.
