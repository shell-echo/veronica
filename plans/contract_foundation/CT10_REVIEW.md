# CT10 independent review

## Subject

F02.3 normalized Provider references and lifecycle consumption, as an unissued
finite Contract candidate. Exact commits belong only to reviewer task context.

## Verification and review

Current isolated execution passes 6 scenarios and 43 tests. CT09 regression passes
63 tests; earlier candidate/Blueprint/tool bytes are unchanged. Tests cover exact
identity and source bytes, private-object rejection, current reference/predicate
checks, explicit profile/configuration sets, scope contraction/cross-lineage,
lifecycle refusal/unknown/revocation/history rollback, exact actual CT09 composition,
newer model-head rejection, detached results and bounded resource failures.

No-Git execution also passes 6 scenarios and 43 tests. Exact paths, syntax, text,
local links, Git checks and scratch cleanup pass. Final independent exact candidate
security and semantic reviews each report 0 blocker / 0 major / 0 minor. Both
initial semantic findings are closed; no finding remains open. Reviewers confirmed
the actual 6 scenarios and 43 tests, and the 63-test CT09 regression. The slice is
accepted and closed with zero remaining actions; this is Repository acceptance of
the finite candidate, not Contract issuance or a platform Gate result.

## Source-decision correction

Initial semantic review identified reuse of one immutable source decision across
multiple lifecycle projections, including a changed binding revision. The correction
requires each exact source decision to identify at most one projection in the whole
supplied history. Tests cover changed binding/configuration, disposition and purpose,
and preserve a valid new-source successor. This tightens the existing immutable
source boundary without adding an F08 lifecycle issuer.

## Current-predicate correction

An unselected current predicate with the same issuer/role/request Digest could
contradict the selected permit. The correction requires a unique applicable current
assertion for each selected proof, both in the Provider view and in the nested CT09
consumption view before calling the unchanged actual consumer. Tests cover contrary,
unknown, duplicate-permit and changed-input assertions, resolution/dispatch nested
conflicts, and unrelated/noncurrent assertions. Final exact review confirms closure.
The immutable CT09 primitive itself is not changed: this additional composition
precondition must also be observed by future adapters and full owner composition. No
platform Gate, activation or operation authorization is established by these checks.

## Remaining risk

Owner/currentness assertions remain synthetic; F08.2 activation, BP03/BP04 facts,
full cross-domain conformance and Contract acceptance remain separate work.
