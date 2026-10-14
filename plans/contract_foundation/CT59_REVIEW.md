# CT59 current privacy and retention consumption review

## Scope and ownership

The [independent plan](../CT59_CONVERSATION_MEMORY_PRIVACY_RETENTION_CONSUMPTION.md)
locks accepted r27 and unchanged CT08/23/24 owners. Main owns core, tests,
integration and final acceptance. An implementation agent investigated CT24 and
owned only the fixture builder, then returned the file with all commands ended.
Two nonwriter reviewers will inspect the same exact candidate for security /
reliability and authority / semantics. Review is Repository ProjectControl, not a Gate.

## Validation in progress

All ten native actions have passed a directed actual owner-chain check. Focused
tests passed current withdrawal, failure then old-input replay, recovery, retired
classes, known retention/hold, deletion intent and unresolved completion boundaries.
The initial combined-base canonicalization limit was found during implementation
and corrected using separately validated input Digests without weakening limits.
The initial candidate passed 31 core methods and four additional composition
methods in separate current runs. Original CT08/23/22 regressions passed 72/27/32
tests; CT24 and corrected final current/no-Git runs remain in progress. All 549
original Blueprint/Contract/tool files matched, and syntax, paths, local links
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
correction (seed reuse and both Memory write actions). Corrected focused tests
and final integrated evidence are being collected. Final nonwriter re-review of
the corrected exact candidate is pending; no acceptance result is claimed yet.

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
