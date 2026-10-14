# CT59 current privacy and retention consumption review

## Scope and ownership

The [independent plan](../CT59_CONVERSATION_MEMORY_PRIVACY_RETENTION_CONSUMPTION.md)
locks accepted r27 and unchanged CT08/23/24 owners. Main owns core, tests,
integration and final acceptance. An implementation agent investigated CT24 and
owned only the fixture builder, then returned the file with all commands ended.
Two nonwriter reviewers inspected the same exact candidate for security /
reliability and authority / semantics. Review is Repository ProjectControl, not a Gate.

## Validation evidence

All ten native actions have passed a directed actual owner-chain check. Focused
tests passed current withdrawal, failure then old-input replay, recovery, retired
classes, known retention/hold, deletion intent and unresolved completion boundaries.
The initial combined-base canonicalization limit was found during implementation
and corrected using separately validated input Digests without weakening limits.
The initial candidate passed 31 core methods and four additional composition
methods in separate current runs. Original CT08/23/22 regressions passed 72/27/32
tests; CT24 subsequently passed 29. Corrected final current/no-Git tests each
passed **38 methods**, and fixtures each passed **31 core methods** (overlapping,
not additive). All four commands exited zero with exact tool and accepted r27
checks before/after. The 558-file runtime set and 1,504-file no-Git export matched
before/after; all 549 original Blueprint/Contract/tool inputs remained unchanged.
Syntax, paths, local links
and `git diff --check` passed. Initial no-Git/fixtures runs were deliberately
interrupted after review identified changes, and are not completion evidence.

## Independent review and concentrated correction

Initial security/reliability review: **0 Critical / 0 Major / 0 Minor**.
Initial semantic review: **0 Critical / 2 Major / 0 Minor**.

| Finding | Correction and regression |
| --- | --- |
| State-only CT08 seed loses historical application identity reservations | Reserve every application identity visible in owned seed records; reject a new consume/query reusing one. Recovery retains the full CT59 journal; unknown pre-seed read identities remain an explicit protected-history / fresh-namespace premise. |
| Memory store/merge owner destination was not bound to actual `origin_session` | Bind all actions through an explicit destination encoding: store/merge origin session, other Memory session, share/revoke subject, and a complete-request projection for Conversation actions without a destination field. Test owner-issued decisions for a different write destination. |

The two new regression methods reproduced three failing assertions before the
correction (seed reuse and both Memory write actions). All seven corrected edge
methods passed before integrated runs. Final security/reliability and semantic
nonwriter re-reviews of the same exact corrected candidate are each **0 Critical /
0 Major / 0 Minor**. Both reviewers performed static/incremental review without
rerunning the suites; main then completed integrated validation on the exact
reviewed candidate bytes. The seed query shares the checked rejection path;
the focused seed regression directly exercises application, a stated test-coverage
limit rather than a separate tested query scenario. All agent and validation
commands ended, and no finding remains. Acceptance changes only ProjectControl
documents; tested/reviewed candidate bytes remain unchanged. Local commits only.

## Residual boundaries

Same-Principal scope, authenticated complete external cuts, native seed state,
serial ownership and protected CT08 handling / final authorization / export /
content-safety / interpretation inputs remain premises. Observation is a separate
knowledge transaction, not a lifecycle eligibility decision. Any physical
completion head blocks this finite full-payload profile; partial-copy eligibility
needs a separately planned adapter. Existing CT08 compose must explicitly select
the new boundary in future work. No live access/deletion, durable publication,
distributed transaction, full Contract or Application qualification is proved.
Local commits are authorized; no push is authorized.
