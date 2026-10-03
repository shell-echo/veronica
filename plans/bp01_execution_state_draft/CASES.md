# BP01 proposal content-consistency cases

These are review cases against the unissued r27 proposal, not executable Contract
fixtures, runtime results, Gate evidence or an accepted transition engine. Matrix
membership and the stated result can be inspected now; real authority/currentness,
atomic CAS, crash, fencing and effect absence still require Contract/Application tests.
All cases bind an exact WorkOrder/run/lineage, immutable inputs and decision. The
common missing, stale, wrong-Digest, cross-lineage and denied/unresolved-input cases
apply to every positive row, not only the examples below.

## Positive transition trace

| Case | Exact row / input condition | Required content result |
|---|---|---|
| P01 | WorkOrder create, current admitted decision, planned WorkOrder/root absent, all required bounded inputs | One atomic open WorkOrder and ready root, consumption/identity/idempotency claims and both publication intents; no second writer or manufactured upstream grant |
| P02 | WorkOrder request-cancel while open, root not closed and authorized command | Closing WorkOrder and stopping root with subtree restriction in one transaction; descendants retain actual states until governed propagation |
| P03 | WorkOrder begin-termination, root has conclusive failure or proven completion criteria | Closing WorkOrder and stopping root together; no early final outcome |
| P04 | WorkOrder record-convergence while closing with new governed observation | New current cut, same closing phase and unchanged criteria/no-new-work restriction |
| P05 | WorkOrder close with root/every descendant closed and complete terminal predicates | One closed successor, exact root outcome propagated; no accounting/Gate claim |
| P06 | AgentRun create-root within P01 | Ready root in that transaction only; root identity family is AgentRun |
| P07 | Spawn from running parent with contracted refs, prebound child-result role and current tree | Parent child-binding successor and exactly one ready child atomically, with both intents |
| P08 | Activate ready run with first assigned/current resumed owner, current fencing and all predicates | Running revision; authority to perform a later dispatch still checked at that boundary |
| P09 | Await from running, exact governed wait and explicit pending-effect cut | Waiting revision; timer/partial result has no terminal interpretation |
| P10 | Continue-wait after exact wait resolution with same valid owner and current inputs | Running revision, no blind resend; invalid old ownership routes to recovery instead |
| P11 | Record-progress in ready/running/waiting within frozen criteria and current rights | New state generation, same phase and ownership generation; no widening |
| P12 | Handoff running parent to its ready direct child with activation predicates | Atomic parent waiting/child running plus responsibility transfer; no sibling or double consumer |
| P13 | Request-suspend active run from exact control/recovery/intervention decision | Suspending phase and immediate subtree no-new-work restriction, governed fence/drain intents |
| P14 | Confirm-suspend after old owner fenced/never active, descendants quiescent, valid cut | One checkpoint referencing predecessor, suspended successor referencing checkpoint; unknown effects remain explicit |
| P15 | Resume suspended from unused exact checkpoint, fresh owner/fencing, exact succeeded migration when applicable | One ready successor, or waiting successor when an unconsumed wait is retained, plus checkpoint-use claim; no descendant automatically resumes |
| P16 | Request-stop nonclosed/nonstopping run under cancellation/failure/completion decision | Stopping with immutable evidence/reasons and no-new-work; if root, WorkOrder restriction changes atomically |
| P17 | Record-drain stopping run with exact governed result or a newly authorized cancellation | Stopping successor, preserve all failures/restrictions and update exact closure knowledge |
| P18 | Run close after all terminal predicates and descendants close | Failure if a required criterion is conclusively defeated; else previously committed cancellation; else proven success; one closed revision |
| P19 | WorkOrder creation has current admitted decision and required bounded inputs but no extra OperationAuthorizationDecision | Create remains valid under admission authority alone; no undefined second permission is required |
| P20 | Rights revoked after stop, but BP03 permits the minimum evidence and BP04 cleanup is already known complete | BP01 may converge and close the owned state without renewing business rights or performing any new effect |
| P21 | Resume checkpoint carries an unconsumed Handoff wait | Fresh BP01 ownership with current BP04 Lease/Fencing, parent restored waiting; same original child-bound obligation, current waiting revision used for later comparison |

## Adversarial and race trace

| Case | Counterexample | Required rejection or preserved knowledge |
|---|---|---|
| N01 | Callback/model/WorkflowRun claims completed | No transition decision/current state; remains protected observation |
| N02 | Rejected/unresolved/stale admission, competing planned ID or different payload replay | Neither root nor WorkOrder; no consumed grant/capacity or fabricated success |
| N03 | Crash after only one proposed creation member | Such partial commit is invalid; resolve authoritative transaction/claim, never infer a valid partial pair |
| N04 | Same-idempotency/same-payload after prior success or later state change | Return exact old disposition/refs; no new generation, dispatch or permission |
| N05 | Old denied/unresolved identity reused after inputs improve | Preserve old disposition; require new decision/application identity |
| N06 | Stale compare or denied decision followed by ordered audit | B/C stays distinct from A; no state-generation allocation or successful publication |
| N07 | Unlisted phase pair, open directly to closed, closed to any active phase | Reject; matrix closure is normative |
| N08 | Second root, duplicate changed Spawn or handoff to self/ancestor/sibling/grandchild/cross-WorkOrder | Reject identity/topology/current-binding failure; no second child or responsibility owner |
| N09 | Child grant/accounting/purpose/criteria wider than parent, or optional role assigned after failure | Reject; execution cannot issue rights or hide a required branch |
| N10 | Parent/WorkOrder reduction wins before child activate/spawn/dispatch | Current ancestor restriction blocks new effect; in-flight known work converges under BP04 |
| N11 | Parent suspends but child still active, or old owner not fenced | No suspended successor; remain suspending with unresolved quiescence |
| N12 | Resume with stale source cut, old fencing, unknown/failed migration or reused checkpoint | No continuation; source uncertainty is not a new owner or safe replay |
| N13 | Crash before versus after resume claim; crash again on successor | Before: unconsumed source; after: same recorded successor; subsequent recovery requires distinct checkpoint |
| N14 | Wait completes after ownership loss | Cannot continue under old owner; request-suspend/confirm-suspend/resume governs recovery |
| N15 | Stop with possibly-dispatched effect or unknown cleanup | Remain stopping/closing; no success/failure/cancelled terminal shortcut |
| N16 | Cleanup conclusively fails but external obligations remain | Still no closed revision; required safe convergence must later be established by its owner |
| N17 | Cancellation wins before root close versus root closes first | First: non-removable restriction participates in outcome choice; second: deny retrospective cancellation, propagate exact closed root outcome |
| N18 | Independent required failure and cancellation coexist | Failure remains visible and takes precedence; child cancelled only by that ancestor cancellation does not alone manufacture failure |
| N19 | Optional child still running although result is unnecessary | Parent cannot close until child's ownership/cleanup is closed; optional result is not optional cleanup |
| N20 | Required criterion unavailable or completion rule relaxed after result | No terminal success; new objective/relaxed criteria require new admission and WorkOrder |
| N21 | Late child callback, client disconnect/receipt, missing usage or accounting finalization | No execution rewrite, zero-usage inference, implicit cancellation or reopening; preserve separate owner obligations |
| N22 | Conflicting late source evidence after closed state | Preserve history and block affected future result consumption pending investigation; do not resurrect old identity |
| N23 | State-only convergence emits a cleanup/fencing/other external operation without current BP03 authorization or BP04 predicates | The effect rejects; recording state/intents never authorizes it |
| N24 | Revoked source content or forbidden handling used to establish closure proof | Access rejects; if no lawful required proof exists, remain unresolved rather than waive BP03 policy |
| N25 | BP04 Lease/Fencing result is treated as issuer of a BP01 ownership generation | Reject; only BP01 resume/activation assigns its execution ownership; BP04 resources alone create no execution successor |
| N26 | Handoff child still running, wrong child, partial output, started event, receipt, callback or stale/mismatched result wakes parent | Do not resolve the obligation or restore transferred responsibility; only bound direct-child closed terminal/result cut qualifies |
| N27 | Same child terminal result tries to consume the Handoff wait a second time or after cancellation changes parent | Return existing disposition for exact replay; otherwise current comparison rejects without another successor |
| N28 | Resume to ready/activate or progress/replan clears an unconsumed Handoff wait | Reject bypass; recovery restores waiting with the original obligation; stopping may end continuation but cannot fabricate resolution |

## Scope and maturity checks

- BP00 only resolves the Admission/Execution interface; BP01 supplies detailed states.
- The exact member-04 BP03 admission producer and BP01 consumption rule is preserved.
- Context/Workspace, BP02 completion, BP03 authorization/accounting and BP04 physical
  state owners remain separate; a runtime mechanism or framework is not selected.
- The proposal contains no actual r27 AcceptanceRecord or external trusted selection.
  Its proposed record is deliberately outside the preview and is not an acceptance act.
- CT01-CT05 remain pinned to r26. They do not silently become r27 conformance evidence.

## Verification disposition

Both independent final content reviews pass with zero findings. The 21 positive
and 28 adversarial/race cases have consistent source dispositions in the proposal.
Packaging validation checks explicit identities,
all 56 ADR declarations and 15 canonical members; it does not execute P01-P21/N01-N28.
