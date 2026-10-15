# CT65 accepted authority and actual consumer trace

Sole architecture is accepted r27 with the exact acceptance tuple locked in the
[plan](../../../../plans/CT65_SELECTION_CONTEXT_AND_DISPATCH_CONSUMPTION.md).
Original CT42/CT40/CT07/CT32 and their transitive inputs are exact byte-pinned reuse
artifacts, not additional authority. This is a finite trace, not all-domain coverage.

| Accepted authority | Actual boundary | Verification requirement |
|---|---|---|
| member09 Offering/deterministic selection; ADR-BP02R3-002-R1 | Actual CT42 current policy/universe/order/lifecycle and selected decision | Selected/no-match/unresolved, revoked Offering/Provider/policy, exact source/operation/payload |
| member02 Context Engineering; member03 ModelOffering | Original CT07 validation after exact target/source correspondence, independent BP01 application | Heterogeneous capacity/output re-selection creates fresh Context; fixed source cannot silently change input representation; exact binding/unit/capacity substitutions reject |
| member01 sole fact writers; member04 independent current permission | Only native BP02 selection predicate derived; other CT07/CT32 predicates stay independent | Negative/conflicting Context/current dispatch denial retained, no selection-as-authorization |
| member08 dispatch knowledge; ADR-BP04-003-R1 | Both complete actual CT32 journals, fresh Context/selection cut before native begin | Unknown/late/conflicting old-target effects block; exact governed no-effect reconciliation; same-target retry cannot authorize fallback |
| member00 immutable identity/currentness; member03 Port/Profile/configuration | Explicit lossless versioned typed mappings and shared operation idempotency | Wrong exact association/ref Digest, stale proofs/receipts, cross-target changed payload and history corruption refuse |
| member11 explicit encoding | Isolated pinned runtime and finite serial composition without original edits | Current/no-Git same bytes, applicable native regression, before/after commit and race checks |

Independent authenticity, physical serialization/side effects/reconciliation,
durability and other profiles remain governed successor work.
