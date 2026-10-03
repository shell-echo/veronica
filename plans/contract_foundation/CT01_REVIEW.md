# CT01 review and validation

## Current review

Phase A initial independent review: 0 blocker / 1 major / 0 minor. No acquisition,
installation or candidate execution has occurred. The reviewer must check exact
closure, source/license/security/provenance, mitigated native parser risk and setup
boundary. Candidate commit identity is supplied in task context, not stored here.

CT01-A-R1-M1: download/archive/install safeguards were underspecified, including
installer's default RECORD validation=none. Corrected by exact bounded transport,
static tar/ZIP member restrictions, host-side complete RECORD hash/size checks before
bootstrap, installer --validate-record all, fresh venv and containment verification.
Correction is awaiting independent exact-candidate re-review.

## Validation

Official metadata research completed on 2026-10-03. Exact current r26 remains selected;
only the five CT01 ProjectControl paths changed. UTF-8, LF/final LF, trailing whitespace,
actual paths and git diff --check pass. B/C machine tests have not yet run.

## Deviation and remaining risk

The cbor2 recursion advisory has no confirmed fix for the chosen release; admission
is restricted to a preflighted flat profile, with guard tests mandatory before
candidate acceptance. Dependency integrity and runtime behavior await acquisition
and tests after successful independent admission review. No higher maturity claim.
