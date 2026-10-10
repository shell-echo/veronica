# CT28 review and validation

`in_progress / validation-and-review`. Scope: [CT28 plan](../CT28_SKILL_SAFETY.md).
The current development branch began clean; exact execution baseline is retained
only in task context. Native Darwin arm64 and isolated host Python 3.9.6 were
checked; the unchanged admitted runtime and accepted r27 preflight passed.

Core/schema/source projection and real CT13 integration are implemented. The
embedded CT13 schema definitions match the original constraints exactly; unchanged
CT13 passed 48 regression tests and CT28 passed 31 development tests. Final current/no-Git validation
and non-implementing security/reliability and semantic exact-candidate reviews remain
pending. No acceptance is asserted yet.

CT28 is a finite unissued partial Contract candidate. Protected normalized upstream
predicates, supply-chain attestations, dependency completeness and fresh input cuts
remain trust premises; actual signature verification, full safety-owner composition,
BP02 lifecycle, dispatch, complete Contract and Application are outside this slice.
No push is authorized.
