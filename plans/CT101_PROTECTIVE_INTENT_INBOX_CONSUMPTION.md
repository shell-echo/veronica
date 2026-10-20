# CT101 Protective intent Inbox and final protocol consumption

## Status, phases and ownership

`in_progress / inbox-consumption-integration`. Owner authorizes the bounded audit,
implementation, verification, independent dual review, commits and push to the
current branch with local/remote equality. Principal owns architecture, runtime,
fixtures, integration and acceptance. Separately assigned test work owns only its
named new file; two uninvolved reviewers inspect the precise candidate. Phases:
audit/plan; genuine positive/capacity and implementation; frozen verification,
reviews and delivery. Execution baseline is temporarily locked in task context.

## Authority, gaps and actual reachability

Sole architecture is accepted veronica-blueprint-kernel-v1-revision-0027, Digest
sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd,
authority veronica-repository-owner, AcceptanceRecord
aa65ed48-1462-4711-990a-7f85ee1ee00a, record Digest
sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895.
Applicable members00/01/02/04/06/08/11 and ADR-BP01-004/005/006/007/008/009-R1,
BP03-001/002-R1 and BP04-001/004/005-R1 retain fact ownership, protective
convergence, independent authorization/handling and Inbox transaction boundaries.
Root AGENTS, STATUS, plan index and CT56 govern repository work. Actual unchanged
CT100/99/98/97/58/06 and CT30 are implementation inputs; CT61/81/88 are consumer
boundary references, without automatically extending their applicability.

CT100 genuinely reconstructs the mapped native CT30 Outbox and records publication
attempts/receipts, but has no receive/consume entry. CT30 already supports Inbox
attempts with protected delivery evidence and consuming-owner final receipt,
successor and scoped watermark in one transaction. This edge is reachable without
a complete CT08 source-bundle. CT61's full Run projection and CT81/88's terminal
WorkOrder profiles remain inapplicable. Same-parent physical old-owner fencing,
confirm-suspend/checkpoint/resume and complete Lease/effects/source collections
still have no sufficient producer. Protocol consumption cannot close those gaps.

## Scope, invariants and alternatives

Reconstruct a complete CT100 raw bootstrap/journal with at least one actual mapped
publication attempt and receipt, within its unchanged eight-event bound. Do not
require succeeded knowledge: protected delivery and fresh destination guards are
independent of acknowledgement knowledge. Unknown/failed/conflicting source
receipts remain immutable provenance, neither an automatic rejection nor a grant.
The sole transferred native CT30 owner has no destination head, watermark or final
Inbox receipt initially. Retain complete raw source, full material/mapping and all
mutable native state; transient source validators are not persisted selective
caches or additional BP01 execution writers.

Admit only receive and consume for the mapped immutable Outbox and actual Inbox
attempts. Receive remains owned by BP04-InboxReliability with native protected
delivery/consumer/payload/interval binding and independent destination authorization,
handling and Lease/fencing. It appends an attempt, not a final receipt or successor.
Consume remains owned by configured BP01-ClientProjection, with its own fresh
destination guards. Publication guards, receipt success and execution Lease
revocation grant none of those permissions.

The consumer value commits this private profile, own input lock, full CT99 material,
exact mapping and Outbox, and digests of all eighteen primitive raw components.
It is fully recomputed; callers cannot choose semantic value, forward Outbox or
expected head. First destination head is absent; the stable semantic plan is
expected=None, recomputed value, forward=None. This is protocol consumption of
the existing mapping, not a new Run projection, client event or current observation.
Source Run/intent and CT99 protocol transactions stay distinct immutable provenance.

One fresh native consume atomically commits destination owner-state, final Inbox
receipt and scoped source watermark. Verify exact entry/attempt/source/destination,
payload/identity, cause, sequence/order key, successor, transaction, final index and
watermark agree. Retain the exact wrapper final mapping with the native transaction.
Source head/Outbox/publication receipts stay unchanged. New receive attempts may
exist independently; consuming the same entry and stable semantic plan resolves
the original final receipt without new effects, even with a different command or
Inbox attempt. Historical native resolution has no fresh guards/grants and appends
no wrapper event/claim; changed plan rejects. Exact wrapper retry is historical;
changed same-identity evidence conflicts. Duplicate restoration events reject.

Stage the entire state for new events. Before-commit failure changes nothing;
after-commit response loss retains the native atomic members and claim. Full raw
recovery replays source and new journal; an attempt-only prefix remains unconsumed.
Missing/reordered/changed journals or corrupt caches/seals cannot manufacture a
final state. Views are detached and protocol-only, with no full source bundle or
client projection. All grants remain false.

Reuse admitted stdlib/unittest/JSON Schema/JCS, actual CT100 replay and CT30 protocol.
CT61 needs absent complete sources; CT81/88 need terminal WorkOrders. Generic queues
cannot issue source/Inbox authority. Custom code only binds existing encodings and
recomputes the fixed consuming plan. No new dependencies, schemas, configuration,
services, external idempotency contract or native limits.

## Bounds, verification and stops

Twenty-two fixed complete persisted segments: sixteen CT99 raw components, CT100
input lock and complete publication journal, full material, full mapping, entire
mutable CT30 owner excluding immutable schema mechanics, and own control containing
inputs/history/claims/final mapping/byte count. Aggregate16MiB plus equal seal budget;
no sharing discount, truncation, dynamic splitting or selective persistent cache.
Each component100000 expanded nodes/depth48/string262144; new event2MiB, at most8
fresh events and16MiB raw journal/bootstrap. Bound before copy/JCS. Original source
and native limits remain unchanged. First prove genuine positive/capacity; stop
and revise this plan before materially changing inputs, scope or bounds.

Test genuine raw CT100 reconstruction/native receive/consume and independent raw
commitments; separate Inbox/final writers and atomic members; unknown ack without
permission shortcut; destination guard/observation/fence denials; foreign refs and
operations, wrong value/expected/forward, replay/conflict/native historical final,
complete recovery and damaged journals, both fault windows, detached views, full
cache/seal and primitive/aggregate/eight-event limits. Freeze source; run current
and no-Git suites and affected original CT30 Inbox/consumer/response-loss smoke.
All actual parents/coordinators must exit0. Compare prior source/fixture/schema/
transitive/tool/Blueprint bytes before reusing prior evidence only in unchanged
scope. Principal inspects combined diff, actual native chain and assertions.
Require paths/links/AST/JSON/allowlist, Git whitespace and two uninvolved precise
source reviews. Only five closing reports may change after freeze.

## Whitelist, non-goals, rollback, deviations and remaining risks

Only STATUS.md, plans/README.md, this plan,
plans/contract_foundation/CT56_COMPOSITION_GAPS.md,
plans/contract_foundation/CT101_REVIEW.md,
spec/contract/candidates/protective_intent_consumption_v1/ and new owned scratch
plans/contract_foundation/.checks/ct101-20261021*/. Preserve all older candidates,
Blueprint/AGENTS, tools/locks/config/credentials, old scratch and user work.

No real sending/delivery proof, BP01 transition, physical old-owner fencing,
completed suspension/checkpoint/resume, complete source collections, full Run/client
observation, client event, source transaction rewrite/original Run-Outbox atomicity
upgrade, durable storage/concurrency, issued Contract, Application/Gate/production
claim. Authentic protected sources/config/guards/delivery observations and closed
serial memory remain premises. Stop affected writes for authority/input drift,
missing genuine positive/capacity, writer conflict, material scope/limits change,
invalid evidence or open required finding. Preserve reviewable diff and update plan
before dependent work. Rollback uses a new explicit commit/indexed slice; no history
rewrite or user cleanup. No known authority deviation; protected-input authenticity,
the fixed single-entry consuming profile and in-memory staging remain limitations.
