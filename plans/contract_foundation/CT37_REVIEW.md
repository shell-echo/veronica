# CT37 verification and review

## Current state

`in_progress / observability-validation`. Implementation is a finite unissued
candidate under accepted r27 member08 and ADR-BP04-008-R1. Repository acceptance
does not issue a Contract, authorize export or establish platform maturity.

## Scope and checks

The [plan](../CT37_VENDOR_NEUTRAL_OBSERVABILITY.md) owns the exact twelve-path
boundary. Main implements core/schema/catalog, documents and integration; a scoped
implementation agent owns tests and fixtures. Independent reviewers do not write.
The existing Darwin arm64 tool environment and accepted Blueprint input were checked;
the source catalog and closed JSON Schema passed isolated validation. Unchanged
CT18 regression passed **73 tests**. The initial candidate passed **33 tests /
33 scenarios** in both current and no-Git trees, all grant flags false. Its 373 runtime
files matched the committed export before/after execution and the export was cleaned.
Main inspected the combined implementation and assertions; test writer ownership
returned and its processes ended. Physical paths, AST/JSON, local links and diff
checks passed. The stricter encoding correction below requires new current/no-Git
validation and independent review before acceptance; initial results do not replace it.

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
The corrected checkout passed **34 tests / 34 scenarios**, including all seven
strict encoding locations. The correction stays within planned canonical encoding;
corrected no-Git validation and exact candidate reviews remain pending.

## Boundaries and remaining work

Only protected complete current inputs, a fixed Principal/correlation universe,
bounded local clock and in-memory transactions are modeled. The five governance
roles are narrow projections, not a complete CT22-CT25 gateway. Telemetry supports
logical queue retention, not deletion of fixture history or physical copies.
Actual CT18 original Entries are historical projections, not current CT19 totals.
Export attempts are simulated and release no network bytes or permissions.

Remaining: final current/no-Git validation, independent
security/reliability and semantic review, then local acceptance documentation.
F07.9 ReliabilityProfile requires its own successor plan. Complete Contract and
Application are still unfinished.
