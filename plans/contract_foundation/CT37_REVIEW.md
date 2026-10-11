# CT37 verification and review

## Current state

`accepted / observability-slice-closed`. F07.8 has zero remaining slice items.
Implementation is a finite unissued
candidate under accepted r27 member08 and ADR-BP04-008-R1. Repository acceptance
does not issue a Contract, authorize export or establish platform maturity.

## Scope and checks

The [plan](../CT37_VENDOR_NEUTRAL_OBSERVABILITY.md) owns the exact twelve-path
boundary. Main implements core/schema/catalog, documents and integration; a scoped
implementation agent wrote the initial tests and fixtures, then stopped and returned
ownership. Main added the final encoding regression. Independent reviewers did not write.
The existing Darwin arm64 tool environment and accepted Blueprint input were checked;
the source catalog and closed JSON Schema passed isolated validation. Unchanged
CT18 regression passed **73 tests**. The initial candidate passed **33 tests /
33 scenarios** in both current and no-Git trees, all grant flags false. Its 373 runtime
files matched the committed export before/after execution and the export was cleaned.
Main inspected the combined implementation and assertions; test writer ownership
returned and its processes ended. Physical paths, AST/JSON, local links and diff
checks passed. Initial results were superseded for acceptance by the corrected
combined verification below.

## Development corrections

An initial producer-label validation used the wrong canonical tuple length; the
minimal positive test exposed it and the core check was corrected before the full
matrix. Main self-review added classification revision high-watermarks so newer
classification knowledge invalidates all affected queued predicates. CT18 read-only
reconstruction uses newly constructed pinned validators. These are development
corrections, not independent formal review findings.

After the initial independent reviews, main self-review found that Python's `$`
regex end anchor accepts a trailing LF. An isolated negative test reproduced all
three affected value classes (Digest, revision, quantity coefficient). The safety
reviewer confirmed all seven schema locations. Each now uses an absolute terminal
negative lookahead, and the added test covers every location plus valid controls.
The corrected checkout and no-Git export each passed **34 tests / 34 scenarios**,
including all seven strict encoding locations. The correction stays within planned
canonical encoding. Final independent security/reliability and semantic reviewers
each inspected the exact corrected candidate and returned **0 Blocker / 0 Major /
0 Minor**. The defect is closed, with no open finding.

## Final verification

All **373** committed runtime files matched source and no-Git export bytes before
and after execution. The export contained no Git database or copied environment;
the existing separately admitted tool root was used. Current/no-Git isolated
launchers checked the accepted r27 input and tool integrity. Unchanged CT18's
**73 tests** remain valid; no CT18 or tool bytes changed. Main verified all changes,
actual source-consumption paths and test assertions. Physical path/whitelist,
JSON/AST, local links and diff checks passed. All owned temporary exports were
removed after commands exited; writers/reviewers stopped. No push occurred.

## Boundaries and remaining work

Only protected complete current inputs, a fixed Principal/correlation universe,
bounded local clock and in-memory transactions are modeled. The five governance
roles are narrow projections, not a complete CT22-CT25 gateway. Telemetry supports
logical queue retention, not deletion of fixture history or physical copies.
Actual CT18 original Entries are historical projections, not current CT19 totals.
Export attempts are simulated and release no network bytes or permissions.

Implementation, verification and necessary review are complete; no slice work remains.
F07.9 ReliabilityProfile requires its own successor plan. Complete Contract and
Application are still unfinished.
