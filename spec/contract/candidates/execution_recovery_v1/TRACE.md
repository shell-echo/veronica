# CT64 accepted authority and actual consumer trace

| Accepted authority | Actual boundary | Verification |
|---|---|---|
| member02; ADR-BP01-007/009-R1 | Actual CT06 checkpoint predecessor/current slot, unique use claim, fresh ownership, successor/publication | Ready/waiting/Handoff restore, one claim, before/after commit, historical replay/new identity denial |
| member01 separate sole writers and A/B/C | Actual CT58 consumer/CT06 reducer; prior upstream/Approval commits stay separate | BP01 denial has no claim/publication, audit cannot change B, application race preserves resource change |
| member08; ADR-BP04-004/005-R1 | Actual CT63 Lease/fencing/handoff/current CT34 migration through CT62/CT07 | Revocation/renewal/late observation/stale cut deny, exact bound new fencing, pending effects not resent |
| member00 lineage; member04 current authorization | Actual CT58 CT15/CT16 consumption binds complete resume request and native target | Revocation, wrong actor/lineage/target, Approval consumption survives refusal |
| member02 Context/checkpoint source relations; member06 handling | Independent full source closure precommitted in native cut; actual CT07 current predicates | Non-circular native-derived projection, source changes/negative knowledge, foreign labels refused |
| member11 lossless explicit encoding | Same-slot versioned projection commits full original native association, no upstream edits | Closed shapes/bounds, source/claim/journal corruption, final same runtime bytes current/no-Git |

This trace does not claim all-domain conformance. Physical/authentic/durable services,
other profiles and unjoined protected producers remain separately governed work.
