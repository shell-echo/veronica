# CT40 Provider lifecycle review

## Current state

Implementation and verification are in progress. Initial independent security/reliability
review found 0/0/0; semantic review found 0 Blocker / 2 Major / 1 Minor. The findings
have implementation corrections pending final verification/review; no final acceptance
verdict is claimed.
No higher maturity or live Provider result is claimed.

## Review scope

Accepted r27 member09 Provider configuration/activation, common decision and purpose
admission rules; member03 exact identity/binding; ADR-BP02R3-001-R1. Check separate
configuration/activation/use predicates, package current consumption and service
integration, immutable subject/current-input bindings, BP03/BP04 ownership, revocation,
drain/unknown cleanup/no reuse, CAS/replay/transaction windows and no formal positivity.
Exact candidate identities are supplied in transient review tasks, not as content authority.

## Initial findings and correction requirements

- Major: current owner source revisions were committed by the result but absent from
  the request Digest. Add the exact sorted role/source cut to the request and validate
  equality with all bridge rows; retain complete input refs on the resulting decision.
- Major: after configuring B, draining/stopping the retained instance A named B as
  its configuration. Reduction decisions must retain the reserved activation's A binding.
- Minor: the CT39 index still called F08.2 unindexed. Point it to the active CT40 plan.

Earlier development test failures were fixture construction mistakes: cross-configuration
instance reuse correctly rejects its binding, and same-revision equivocation must actually
reuse the known source revision. These were corrected without weakening owner validation;
a distinct same-configuration stopped-instance/fresh-fence case covers non-reuse directly.

Malformed Module transcript probing confirmed an upstream rejection type could escape the
adapter while leaving state unchanged. The boundary now normalizes that rejection. The
pinned Module history is reconstructed once into an unexposed local model before reads;
redundant complete reconstructions were removed without accepting cached validation.
