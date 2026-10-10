# CT27 review and validation

`accepted / interpretation-safety-slice-closed`. Scope: [CT27 plan](../CT27_INTERPRETATION_SAFETY.md).
The execution baseline was clean on the current development branch, recorded only
in task context. Native Darwin arm64 and isolated host Python 3.9.6 were checked.
The admitted runtime is consumed through the unchanged byte-pinned preflight.

Final current and no-Git runs each passed **29 tests and 29 scenarios**. All fixture
grant flags remained false. Unchanged CT26 passed **27 regression tests**. The 293
tracked runtime input files matched the export before and after execution; the
export contained no Git database and used the existing admitted tool environment.
All eight owned validation processes exited. Temporary exports/logs were removed.
All 12 changed paths stayed inside the whitelist; actual paths, 382 local Markdown
links, AST/JSON, schema bounds/source equivalence and git diff --check passed.
Blueprint, tools, dependencies and all prior candidates remained byte-unchanged.

Initial security/reliability review identified two distinct Major findings; semantic
review independently identified the cache issue. Both are closed. Failing regression
reproductions preceded the repairs: fresh outer wrappers could reuse historical
handling/authorization results, and upstream domain gaps could hide structural
prerequisite errors. Corrections reject cached delegation at CT26/CT22 and applicable
CT15 boundaries and inspect all available structural graph branches before domain-gap
issuance, even when another branch is missing. Exact outer replay remains historical.
The corrected related six tests and both final complete combinations passed.

Non-implementing security/reliability and semantic reviewers each returned
**0 Blocker / 0 Major / 0 Minor** for the exact corrected committed candidate.
No review finding remains open. All three phases are complete; CT27 has zero remaining
items. Next is separately planned F06.3 Skill safety under r27 member07 and
ADR-BP03R3-003-R1, preserving distinct Skill lifecycle, interpretation and operation owners.

The bounded candidate grants no physical action or platform maturity. Protected
intent/inspection/prerequisite assertions and complete current input cuts remain
finite trust premises; durable freshness, real resource enforcement, full Skill/scan
composition, broader mode action adapters, complete Contract and Application remain
outside this slice. No push is authorized.
