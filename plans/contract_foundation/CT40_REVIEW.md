# CT40 Provider lifecycle review

## Current state

Implementation and verification are in progress. Independent exact-candidate
security/reliability and semantic reviews have not yet produced acceptance verdicts.
No higher maturity or live Provider result is claimed.

## Review scope

Accepted r27 member09 Provider configuration/activation, common decision and purpose
admission rules; member03 exact identity/binding; ADR-BP02R3-001-R1. Check separate
configuration/activation/use predicates, package current consumption and service
integration, immutable subject/current-input bindings, BP03/BP04 ownership, revocation,
drain/unknown cleanup/no reuse, CAS/replay/transaction windows and no formal positivity.
Exact candidate identities are supplied in transient review tasks, not as content authority.
