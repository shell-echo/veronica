# CT61 Execution publication and governed client reconnect

## Status and phases

`accepted / execution-publication-reconnect-closed`. This plan was independently
indexed before Contract writes. Implementation, verification, independent reviews
and local commits are authorized; push requires separate authorization.

1. Lock actual owner interfaces, authority and bounded mappings (complete).
2. Implement the explicit source/consumer composition and adversarial fixtures
   (complete).
3. Verify current/no-Git identical runtime, unchanged upstream regressions and
   exact-candidate independent reviews, then close locally (complete).

All three phases are complete; this slice has **0 remaining items**. The result
remains an unissued finite Contract candidate.

## Authority and applicable inputs

Sole architecture is accepted `veronica-blueprint-kernel-v1-revision-0027`, Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`, authority
`veronica-repository-owner`, acceptance record `aa65ed48-1462-4711-990a-7f85ee1ee00a`,
record Digest `sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Read member08 scope, immutable/current discipline, publication/incoming application,
event ordering and failure obligations; ADR-BP04-001-R1. Member02 Execution and
client observation, ADR-BP01-008-R1/009-R1, member01 authority matrix/transaction and
writer exclusions, member00 lineage, member04 authorization, member06 handling and
member11 encoding retain their ownership. CT06/07/08/30/58 models, schemas, helpers
and fixtures are exact implementation inputs. CT56 gaps identify work, not authority.

## Scope and finite profile

Add an unissued `execution_publication_v1` composition for a fixed, same-Principal
execution tree with at most eight existing WorkOrder/AgentRun fact slots. Reuse
actual CT58 current authorization/control consumption and actual CT06 transitions.
Every new A-path successor in the selected tree must have an exact CT30 Outbox;
multi-fact transitions stage all successors and entries together. Denied transitions
create no source publication. Prior committed bootstrap history remains a protected
baseline and is not retroactively claimed to have used this adapter.

CT30 owner-state, native CT06 facts and CT07 projections have different encodings.
Bind each CT30 canonical payload to exact native/projection references, their full
canonical-row Digests and lengths, and the native source transaction. The complete
rows remain in the actual owner/replayed projection journals and are revalidated
at the consumer boundary. CT30 opaque values commit the complete materialization;
they never substitute for native facts or invent domain updates.
One configured Execution owner stream and one client-projection owner stream have
independent per-native-slot routes. Existing-slot transitions are supported; new
tree slots/creation require a subsequent profile. Native CT30 payload/history limits
apply without truncation or dependency changes.

Actual CT30 publication/acknowledgement/incoming attempts preserve their distinct
writers and unknown knowledge. The client-projection owner consumes actual CT30
final receipts and scoped watermarks while atomically recording the corresponding
CT07 event/projection successor in the detached finite model. Actual CT08 replay
provides CT06-to-CT07 projection; no receipt writes WorkOrder or AgentRun state.
Reconnect calls actual CT07 validation with the exact governed snapshot and complete
delivered event chain, bound to current CT30 receipt/watermark and native current
source and the exact native WorkOrder dependency of that Run projection. A source
dependency from the protected prior baseline needs no retroactive receipt; a new
dependency requires its actual CT30 final receipt/watermark. Routes remain independent,
with explicitly declared causal checks rather than one global watermark.
Pending/gapped delivery cannot appear as a fully current source. Every fresh read
checks complete request/source/current native predicates before reporting even a
gap; historical replay cannot issue fresh observation.

The observation API covers one selected Run and the exact WorkOrder version that
its CT08 projection references. It does not claim observation of every slot in the
tree: a later WorkOrder-only successor not referenced by that Run is outside this
read result, even though its source publication/incoming receipt is governed by
the same adapter. A complete WorkOrder client-event/window profile remains open.

Whole-model reconstruction checks bootstrap/restoration, atomic members and
cross-model mappings. Each later mutation starts from a verified exact typed state,
runs the actual owner checks and complete declared mapping, then commits one detached
verified state copy. Unchanged state/bootstrap may reuse that verification; any
mismatch requires complete reconstruction and comparison, without repair. This
avoids re-executing all earlier authorization transactions after every native action
while still rejecting missing/corrupt facts, knowledge or mappings. Logical
before/after-commit fault windows and complete journal recovery prove
only this serial finite model. Source and consumer commits are distinct boundaries;
this work does not claim a real shared database or cross-process durability.

## Ownership, reuse and non-goals

Main owns architecture, core adapter, integration, tests and acceptance. A delegated
implementation agent may own only the fixture file after explicit handoff. Two
nonwriter reviewers inspect exact committed candidates. No recursive delegation.

Reuse admitted JSON Schema/JCS, unittest and existing CT58/30/08/07 mechanics.
SQL transactions, queues and workflow frameworks supply persistence/transport but
cannot define these exact domain bindings; no dependency or infrastructure selection
is needed for the missing finite adapter. Protected CT30 authorization/handling/Lease
and transport observations, CT07 remaining predicates, authentic complete source
cuts and serial ownership remain explicit input premises. CT58 does not supply the
separate client reconnect authorization or lease/handling producer joins.

No real transport, broker, persistent store, model/service call, external side effect,
new tree slot, cross-Principal route, CT34 recovery/migration, CT33 handoff, accounting,
new Blueprint/dependency/tool, feasibility rerun, full Contract, Gate or Application.
Original entry points and CT56 packaging keep their bytes and need explicit selection
of the new adapter to consume its boundary.

## Write allowlist

`plans/CT61_EXECUTION_PUBLICATION_AND_CLIENT_RECONNECT.md`, `plans/README.md`,
`STATUS.md`, `plans/contract_foundation/CT56_COMPOSITION_GAPS.md`,
`plans/contract_foundation/CT61_REVIEW.md`,
`spec/contract/candidates/execution_publication_v1/` and exclusively owned scratch
under `plans/contract_foundation/.checks/ct61-*`. Preserve every other tracked file.

## Verification

First prove actual CT58/CT06 A successors plus CT30 source commits, actual attempts
and consumer receipts/watermarks, CT08 projection and actual CT07 reconnect. Test
multi-fact all-or-none publication, native denied transitions, request/ref/payload/
length/lineage/route substitution, wrong owner/current/CAS, response-loss unknown,
unsafe retry, gap/duplicate/conflicting deliveries, stale/fresh reconnect, changed
or revoked native predicates, detached results, historical non-grants, bounded
resources and corruption/loss of an atomic member. Recover from complete bootstrap
and journal; never import a state-only snapshot.

Run current/no-Git tests and core fixtures on identical reviewed bytes; unchanged
CT58, CT30, CT07 and CT08 composition regressions. Verify accepted r27, admitted
tools, exact pins, paths, input preservation, syntax, local links and Git whitespace.
Every manual Python start uses `-I -S -B`. Final security/reliability and semantic
nonwriter reviews must close material findings. Results apply only to this profile.

## Stops, rollback, deviations and remaining risks

Stop affected work for authority/mapping gaps, input or tool drift, invalid admission,
unprovable currentness, unclosed required review or unapproved effects. Material
scope/input/verification changes first update this plan. Preserve reviewable diff;
correction/rollback uses explicit new commits, no reset/history rewriting. Remove
only task-owned scratch after all commands and writers end.

Interface evidence required a payload encoding adjustment before dependent writes:
the default actual activation row plus projection is 4,416 bytes, above CT30's
locked 4,096-byte payload profile. Messages therefore carry exact typed reference,
full canonical-row Digest/length and transaction commitments; actual owner rows
remain separately reconstructed and compared in full. No source field is omitted
from validation, no limit or old input is changed, and complete bytes are not claimed
to have been transported in the CT30 message. Other owner joins, new-slot publication, real authentication,
durable transaction/transport, broader reconnect and all remaining full Contract and
Application work remain open; this slice does not imply a fixed remaining project step count.

## Final verification and next priority

Current and no-Git copies each passed **26 tests and 15 core fixture methods**
(overlapping assertions, not additive); all four commands exited successfully.
Unchanged CT58/CT30/CT07/CT08 regressions passed **30/54/78/72** tests. The 568
original runtime inputs remain unchanged; 577 runtime files and 1,527 exported
files matched before/after execution. Admitted tools, accepted r27, exact pins,
paths, six Python files' syntax, local links and Git whitespace checks passed.
Final status/scope clarification changes no reviewed executable input.

Initial independent reviews found one P1 semantic finding and one P2 security
finding. Both were reproduced and corrected in one concentrated round, with
dedicated negative cases. Corrected exact-candidate security/reliability and
semantic reviews each returned **P1/P2/P3 = 0/0/0**; no open finding remains.
See the [review record](contract_foundation/CT61_REVIEW.md). All commands and
delegated work ended; task-owned scratch is removed at closeout. Local commits,
no push.

The next priority is an independently planned CT34→CT07 recovery type/current-cut
adapter, retaining CT33 migration/handoff ownership. Broader WorkOrder client
observation, new-slot publication and the remaining
[composition gaps](contract_foundation/CT56_COMPOSITION_GAPS.md) remain open.
