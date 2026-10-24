# CT136 cleanup dispatch attempt review

[Plan](../CT136_CLEANUP_DISPATCH_ATTEMPT.md).
`accepted / cleanup-dispatch-attempt-closed` for a bounded serial reference candidate.

## Actual reachable boundary

The new cleanup_dispatch_v1 owner is BP04-DispatchReliability, distinct from
Resource Lifecycle. Its constructor validates the bounded complete raw Resource
source and replays the unchanged Resource model to obtain an actual admission.
A standalone receipt cannot seed a Dispatch owner. Stable key and exact admission
come from that source, with full baseline history/source/input binding. No caller
config/hash creates an alternative Resource mapping or local attempt namespace.

Fresh claims require the actual sealed Resource model with the same original
inbox/input/key and complete baseline prefix. Its separate authorized current
admission getter must match the issued admission with owner_cut_matches=true.
The exact owned basis binds exact admission/Binding refs plus complete owned proposal/original cleanup attempt/
command, scope/actor/endpoint/full required route, negative current resource/fence,
knowledge cut refs, Resource input/source/history Digests. Independent dispatch-stage
final effect/identity/route protected records, command and own current read are
all verified. Earlier approvals cannot substitute. Helpers describe expected
fixture bytes, not actual BP03/BP02 authority or authentication producers.

One local staged Dispatch commit writes an immutable attempt, unique claim,
reference bindings, one ordered journal entry and unsent publication intent.
Disposition is possibly-dispatched and outcome unknown; neither call_proven nor
non_dispatch_proven is true. Exact replay under fresh lawful reads returns only
historical knowledge. New IDs/bytes/config cannot claim again. Later Resource
knowledge can deny a fresh claim without rewriting the committed attempt or
restoring retry. Before-commit failure writes nothing; response loss after commit
retains the complete unknown fact. No transport, callback or hook exists.

Resource Lifecycle is never written: Binding/admission/current/negative Lease,
holder/completed use/orphan and its own history/claims stay unchanged. All dispatch/
retry/effect/fence/reuse/generic work-use grants remain false. Own protected reads
bind the claim and become stale after commit. history/snapshot are detached
in-process diagnostics, not physical access control. The own journal allows one
entry bounded to1MiB; Resource tail8/native5/knowledge3 and all original raw limits
stay unchanged. No extra framework/dependency or old-format adapter was added.

## Diagnosis, corrected validation and review

The initial candidate failed setup in both roots after native Resource validation:
recursively merging all foreign source refs into one Dispatch cache conflated their
original namespaces and raised reference-rebind. Both actual runs exited1 with
Ran0; they contribute no passing evidence. The correction keeps complete Resource
replay, actual current getter/prefix/basis checks and sealed full raw history/read
proofs. Foreign refs stay in their authority namespaces; the Dispatch cache binds
only its command/read/role assertions, own attempt/publication and explicit
admission leaf ref. These full foreign proofs are still replayed with native methods.
Typed seals and own immutable-reference checks are preserved, with an assertion
rejecting changed bytes under a previously accepted source identity. A second run
reached the first method but exceeded the original64KiB limit when digesting the
whole Resource history; both ran1 with zero passes and exited1. Its evidence is
also preserved and excluded. The correction hashes the native-validated individual
events in order and carries exact admission/Binding refs plus the full proposal,
instead of duplicate foreign record payloads. Event/Resource-read/own-read/result
are four independent original64KiB/depth32 segments, plus at most8 independently
native-checked Resource events, with total entry bytes within1MiB. Original foreign
records remain in the sealed source/journal and are reconstructed; no native limit
was raised or verification skipped. Both were implementation defects; scope and
accepted inputs are unchanged and the defects are closed.

Corrected current and scoped no-Git roots each passed all8 new methods; child,
launcher and coordinator exits0. Tests cover actual joint admission/current reads,
foreign/incomplete/receipt-only source rejection, exact owned command/bounds and
wrong-stage final authority, independent source/command/both-read denials, one
claim/conflicts/response-loss retry, late cut without renewal, before/after-commit
faults, Resource preservation, detachment/hidden typed seals, and complete eight-
event Resource plus single-Dispatch raw recovery/tamper/order/overflow.

Both roots independently passed postrun source, accepted r29/r28/original r27 and
admitted-tool checks. Six new component files stayed frozen; all80 upstream pins
and140 tested export files were checked. CT135 six files plus its74 pins remain
unchanged, preserving its54 methods byte for byte; those tests/native suites were
not freshly rerun. Five-report export refresh preserves the other135 files and
all tested source/upstream bytes; tests are not claimed rerun on report changes.
Path/link/syntax, whitelist, diff whitespace and exact candidate checks passed.

Two uninvolved read-only reviewers independently accepted the corrected exact
source: authority/security/reliability and semantics/architecture each0/0/0.
Both performed zero writes/network/test reruns and ended all own commands. Main
inspected combined implementation, correction, key calls/claims/cache boundaries,
assertions, original failed runs and corrected raw evidence. No required finding
or scope deviation remains. Final five-report review checks evidence and source
preservation; actual Git delivery is separately verified in the task context and
creates no platform authority.

## Protected premises and successors

The source and supplied live Resource owner are current only in the protected
serial fixture. A complete journal and one owner per stable namespace are required
premises; constructing/restoring a model does not authenticate a global head or
provide a durable distributed registry. External BP03 actor/action/authentication/
policy and BP02 route producers remain absent. Every BP02 owner's payload,
authorization/current head and cross-ref scope/profile/configuration/applicability/
eligibility must already be independently verified; an aggregate label/current
flag/digest is not proof or a combined issuer. No proposed output authorizes itself.

Conservative attempt knowledge is not a call, transport acknowledgement, endpoint
acceptance or physical outcome. Real endpoint acceptance must authenticate actor/
Binding/admission/current authority and order the effect against the current
scoped monotonic fence. Dispatch observations/results and Resource reconciliation
remain distinct owners. Actual sources/currentness, durable claims, physical fence/
effect coverage, orphan closure/reuse, automatic recovery, cross-owner publication
atomicity, complete pause, issued Contract/Application and higher maturity remain
unimplemented. This candidate permits no real external call.
