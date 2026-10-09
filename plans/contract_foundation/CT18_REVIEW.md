# CT18 verification and independent review

Current state: implementation and current/no-Git verification complete. Independent
candidate reviews and acceptance remain open.

The finite F04.1 oracle separates actual CT15 authorization evaluation for an
accounting projection, registered protected sources, BP03R1 recognition and BP04
Entry application. Current and no-Git each passed **70 tests / 20 scenarios**. CT15
passed **61 tests / 14 scenarios**. The test agent ran the final current suite and
scenarios; the main agent verified final test/core/schema hashes, inspected key
assertions, reran current scenarios and ran the full no-Git suite/scenarios.
The no-Git export contained 217 byte-identical spec files and used the same checked
tool root without copying its environment. Actual paths, UTF-8/LF, source/schema/code
pins, local links, syntax and Git checks passed; owned scratch is removed. Earlier
candidates, tools and accepted Blueprint remain byte-identical.

The main agent strengthened source-identity/version knowledge across all supplied
evidence, exact schema end anchors, and explicit applied Entry/claim/watermark
bindings. Tests cover historical execution authorization versus current accounting
authority, source duplicates/conflicts, all decision outcomes, exact-unit quantities,
zero non-authority, immutable application/reconciliation, CAS, detached recovery of
observed high-water marks, and atomic failure including a clean retry. No core defect
was found by the expanded test pass. Independent candidate reviews remain pending.

Main owns core implementation/integration; a test-only implementation agent owns
the test file and fixture index while assigned. Independent reviewers receive an
exact committed candidate after writers stop and write no files. Role configuration
is gpt-6-sol/xhigh; actual runtime model metadata is unexposed, as already disclosed.

Synthetic protected inputs and serial transitions do not prove authentication,
complete external evidence, durable accounting, financial correctness or production
maturity. The implementation selects no storage, SDK, Provider or billing product.
Push remains deferred.
