# CT38 verification and review

## Current state

`accepted / reliability-profile-slice-closed`. F07.9 has zero remaining slice items.
The finite unissued candidate consumes accepted r27 member08 and ADR-BP04-009-R1,
with member00/01 boundaries. Repository acceptance neither issues a Contract nor
establishes a formal SLO, ReliabilityGate or deployment/production approval.

## Scope and combined verification

The [plan](../CT38_RELIABILITY_PROFILE.md) owns the twelve-path scope. Main implemented
core/schema/catalog/launcher and docs, inspected the full combined core and assertions,
and integrated final corrections. A scoped implementation agent wrote initial tests and
fixtures, stopped its commands and returned ownership before main's two new regression
tests. Independent reviewers did not implement or write files.

Corrected current checkout and no-Git export each passed **38 tests / 38 scenarios**.
Unchanged CT02 lineage regression passed **33 tests**. The launchers verified the accepted
r27 tuple and admitted Darwin arm64 tool closure before/after execution. All **381**
committed runtime files matched candidate, source and export bytes before/after; the
export had no Git database or copied environment. Physical/no-symlink paths, exact
whitelist, JSON/AST, local links and diff checks passed. Owned temporary exports were
cleaned only after commands exited. No Blueprint, upstream candidate, tool or admitted
environment changed. No push occurred.

## Corrections and independent review

Development testing exposed a duplicate `previous` keyword in successor construction;
main fixed it before final validation. Self-review added future-window rejection, known
input revision high-water marks and same-slot uniqueness. Runs during runtime edits were
discarded. Negative tests check intended rejection causes and all six strict lexical
patterns have valid controls plus trailing-LF negatives.

The initial candidate passed current/no-Git 36 tests/scenarios, but independent security
review reproduced a Major: a later complete measurement cut could omit already accepted
conflicting observations and restore satisfied applicability. It is fixed by recording
all accepted measurement references per exact profile, including observations first seen
in incomplete cuts, and requiring every complete successor to retain them. No withdrawal
or correction authority is invented. Rejection is atomic; normal equal-value cumulative
successors remain valid. An independent isolated probe confirmed both original attack
variants fail with `source-cut-omission` while retained conflict stays unknown.

Main also reproduced acceptance of an integral float expiry. Explicit recursive
integer-only validation now precedes Schema/JCS, preventing float/int canonical collisions.
The new regression covers request time, expiry, measurement-window and threshold fields.
These two changes are covered by the corrected 38-test combined verification above.
Initial 36-test results do not certify the corrected bytes.

Final independent security/reliability and semantic reviewers inspected the exact
corrected committed candidate. Both returned **0 Blocker / 0 Major / 0 Minor**.
The original Major is closed. A final documentation Minor (overbroad wording about
clock changes invalidating applicability) was corrected to crossing profile expiry,
matching the implementation and ENCODING. No finding remains open. All writer/reviewer commands
ended and ownership is with main. Final closeout changes only repository documentation;
verified runtime bytes remain unchanged.

## Limits and next work

Configuration/measurement-source trust, truthful values and complete upstream currentness
are protected fixture premises. Issuer labels and payload Digests are not authentication.
The finite scalar definitions, single local clock and staged memory commits do not prove
actual recovery, physical availability, database durability or full owner composition.
A profile with retained unavailable/conflicting measurements stays conservatively unknown;
measurement withdrawal/correction is not modeled. No TF00 calls were rerun and no backend
or Application dependency was selected. Higher-level grant flags are always false.

Next independently index F08.1 Module lifecycle under r27 member09 and ADR-BP02R3-001-R1.
Other ownership/composition rules, full Contract and Application remain unfinished; they
are not a fixed number of undispatched steps.
