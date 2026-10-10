# CT30 review and validation

`accepted / publication-inbox-slice-closed`. All phases are complete; zero slice
items remain. This is a finite unissued F07.1 candidate, not complete Contract,
Application, platform Gate or production durability.

## Independent reviews and correction

Initial security/reliability review: 0 Blocker / 1 Major / 0 Minor; semantic
review: 0/0/0. The Major concerned unchecked owned records during historical
Inbox resolution, publication retry and knowledge aggregation. A corrupt
successor could yield a false completed receipt; a corrupt attempt could make a
possibly dispatched non-idempotent publication appear safe to retry.

One concentrated correction reconstructs the complete bounded command history
and compares every derived fact/index with exact typed equality before public
apply, cached replay or publication-knowledge read. It rejects partial/lost
transactions, corrupt observations, head/watermark/dedup/cache damage and Boolean/
integer confusion without repair. Valid historical receipts remain resolvable
after legitimate successors. Added regressions include eleven transaction/state
corruption subcases plus retry, knowledge, replay-cache and legitimate advancement.

Both final independent reviews of the same exact corrected candidate report
**0 Blocker / 0 Major / 0 Minor**. The Major is closed; no finding or material
scope/authority deviation remains. Reviewers did not implement this slice and
reported all commands ended. Main personally inspected core paths and assertions,
added acceptance cases, integrated the correction and ran final combined validation.

## Actual validation

| Check | Result |
|---|---|
| Current source | 54 tests passed; 54 scenarios passed |
| No-Git source export | 54 tests passed; 54 scenarios passed |
| Unchanged CT02 regression | 33 tests passed |
| Accepted r27, pinned helpers and admitted tools | Passed |
| Export/source byte checks | 317 tracked runtime input files matched before and after |
| Paths, JSON/AST, local links, allowed paths and git diff --check | Passed |
| Related processes and temporary exports | All commands ended; owned exports/logs removed |

No environment was copied into the export. Each execution used the verified
admitted local tool environment; all result grant flags remained false. Earlier
49-test/49-scenario success did not cover the Major and is superseded by the
corrected final evidence above. Runtime inputs were unchanged during final tests
and reviews; only current-state/plan/review documentation changes at closeout.

## Limits and successor

Configuration, owner proposals, current guards and transport evidence are protected
synthetic fixture premises. History is the only supported restoration input;
raw inspection helpers such as resolve/records are not overall consistency proofs.
Action/final-receipt resolution uses apply, and publication knowledge uses knowledge.
No real transport, durable store, service, authentication, concurrent deployment or
full CT15/CT22/domain-owner composition was exercised. No dependency install,
feasibility rerun, external publication or push occurred.

Next requires an independently indexed F07.2 accounting-application plan, locking
accepted r27 member08, ADR-BP04-002-R1 and exact BP03R1 semantic decisions.
Application may apply an authorized decision once; it cannot recreate recognition,
infer ledger mutation from timeout or let reconciliation observations write a ledger.
