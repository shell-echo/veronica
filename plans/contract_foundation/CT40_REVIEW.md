# CT40 Provider lifecycle review

## Current state

CT40 is accepted as a finite unissued F08.2 candidate, with **zero remaining slice
items**. Final independent security/reliability and semantic reviews each report
**0 Blocker / 0 Major / 0 Minor**. All initial findings below are closed. Current and
identical-byte no-Git tests/fixtures each passed **35 tests / 35 scenarios**. CT10 **43**
and CT39 **44** regression tests passed with their bytes unchanged. All 397 committed
runtime files matched before and after execution. Actual paths, whitelist, JSON/AST,
changed links and diff checks passed; commands ended and owned exports/helper were
removed. Local delivery is committed; no push or higher maturity is authorized.

## Review scope

Accepted r27 member09 Provider configuration/activation, common decision and purpose
admission rules; member03 exact identity/binding; ADR-BP02R3-001-R1. Check separate
configuration/activation/use predicates, package current consumption and service
integration, immutable subject/current-input bindings, BP03/BP04 ownership, revocation,
drain/unknown cleanup/no reuse, CAS/replay/transaction windows and no formal positivity.
Exact candidate identities are supplied in transient review tasks, not as content authority.

## Closed findings and corrections

- Closed Major: current owner source revisions were committed by the result but absent
  from the request Digest. The request now includes the exact sorted role/source cut,
  validated against all bridge rows; the decision retains complete input refs. Tests
  reject an unbound cut and distinguish otherwise equal requests using different sources.
- Closed Major: after configuring B, draining/stopping the retained instance A named B
  as its configuration. Both reduction decisions now retain A, with exact assertions.
- Closed Minor: the CT39 index still called F08.2 unindexed. It now points to CT40.

Earlier development test failures were fixture construction mistakes: cross-configuration
instance reuse correctly rejects its binding, and same-revision equivocation must actually
reuse the known source revision. These were corrected without weakening owner validation;
a distinct same-configuration stopped-instance/fresh-fence case covers non-reuse directly.

Malformed Module transcript probing confirmed an upstream rejection type could escape the
adapter while leaving state unchanged. The boundary now normalizes that rejection. The
pinned Module history is reconstructed once into an unexposed local model before reads;
redundant complete reconstructions were removed without accepting cached validation.
