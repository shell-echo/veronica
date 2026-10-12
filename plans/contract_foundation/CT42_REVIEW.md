# CT42 Offering and deterministic selection review

## Current state and verification

CT42 is `accepted / offering-selection-slice-closed`, with **0 remaining slice items**.
The final combined candidate received independent security/reliability and semantic reviews,
each **0 Blocker / 0 Major / 0 Minor**. No finding remains open. Delivery is locally committed
and not pushed; full Contract and Application remain unfinished.

Current and identical-byte no-Git isolated validation each passed **24 tests and 24 fixture
scenarios**, with all four launcher processes exiting successfully. Unchanged CT40 **35**
and CT09 **63** regression tests passed on this machine. All **413** exported runtime/input
files matched the source before and after execution. Actual nonsymlink paths, the twelve-file
whitelist, JSON/AST, local links and `git diff --check` passed. All commands ended; owned
temporary exports and helpers were removed. Closeout documentation preserves tested bytes.

## Review scope

Accepted r27 member09 common governed decisions, Offering/selection and test/formal rules,
ADR-BP02R3-002-R1 and the related exact identity, scope and BP01/BP03/BP04 ownership boundaries.
Review covered separate Offering and Selection owners, immutable offerings and policies,
actual pinned CT40 current consumption, exact Profile/binding/configuration, model versus tool
semantics, complete candidate universes, explicit filters/order/ties, unknown/refused inputs,
reselection authorization/Context/effect reconciliation, source subject/revision binding,
CAS/replay/atomicity, bounded strict encoding and non-grants. Precise candidate commits were
provided in transient review tasks, not recorded as content authority.

Tests use distinct CT10 bindings and actual CT40 finite histories. Cost, equal-cost latency,
canonical tie-break, explicit preference and descending ordering are asserted, along with
a stale command head that is rejected without changing the snapshot. These are synthetic
contract transcripts; no live Provider is routed or executed.

## Closed finding and implementation corrections

The semantic Major was reproduced: after a selected result, an incomplete known-not-dispatched
observation followed by possibly-dispatched knowledge could be bypassed by reusing the older
observation. Each prior selection now retains its current observation chain and pending-effect
knowledge. Reusing an old observation is rejected atomically; a new known-not-dispatched
observation cannot clear pending. Clearing requires explicit immutable reconciliation content
and current positive BP04 input. Negative intermediate selections preserve the last selected
boundary. Regression assertions cover the old replay, unchanged rejected snapshot, retained
pending after refusal and successful explicit reconciliation; independent re-review closed it.

During implementation, inherited CT07 label validation was narrowed at this candidate boundary
because CT42 `selected` is a nullable reference, not CT07's label list; strict reference leaves
remain checked. Fixture corrections canonicalized the declared candidate order and avoided
unsupported positive formal activation. Assertions were retained; upstream code is unchanged.

## Deviations, limits and next slice

No authority or scope deviation. Source authenticity, completeness and currentness remain
protected synthetic premises. Actual CT40 replay does not establish external freshness.
BP01 Context construction and BP03 authorization remain independent; BP04 owns physical
dispatch and reconciliation. Full owner composition, durable concurrent storage, cross-instance
uniqueness, formal admission, full Contract and Application remain later work. Selection grants
no work execution, Credential, usage, public compatibility, platform Gate or production approval.

F08.5 Capability semantic completion requires a separately indexed plan locking accepted r27
member09 `Generic capability semantic completion` and ADR-BP02R3-002-R1. No F08.5 implementation
is included in this delivery.
