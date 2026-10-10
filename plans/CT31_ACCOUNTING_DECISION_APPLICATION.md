# CT31 Accounting decision application

## Status and phases

`accepted / accounting-application-slice-closed`. F07.2 was indexed before
Contract writes. The clean execution baseline is held only in task context.
Implementation, validation, independent review and local commits are authorized;
push is not authorized. Authority/reuse/path locking, implementation and final
current/no-Git verification/review/closeout are complete. Zero slice items remain.

## Authority inputs and ownership

Accepted `veronica-blueprint-kernel-v1-revision-0027`, Blueprint Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Read member08 Accounting decision application, member05 accounting authority,
usage/adjustment/Budget/Settlement and directed application/failure boundaries,
ADR-BP04-002-R1, member00 canonical rules and member01 fact authority matrix.
Full accepted package verification runs at launch. CT18–CT21 executable models,
their encodings and CT02/CT07 identity/bootstrap helpers are pinned implementation
inputs, not new authority.

BP03R1 alone issues accounting semantic decisions. BP04 applies their exact
authorized A-path through the existing owner model; it cannot issue recognition,
adjustment, Budget or Settlement semantic commands. Existing owners remain sole
Entry/successor, claim and watermark writers. Application publication is separate
from dispatch, delivery, semantic completion, commercial billing and Capacity.

## Scope, reuse and finite profile

Compare reuse of existing CT18–CT21 application paths with a second custom ledger:
the existing paths already validate current decisions, precise quantities, scopes,
head/watermark and protected application outcomes. Reuse their actual apply APIs;
a second ledger would duplicate those semantics. SQL transactions, brokers and
workflow engines can provide eventual infrastructure, but none is selected here
or supplies Veronica semantic authority. No dependency or service is introduced.

One fixed bootstrap per usage/adjustment/budget/settlement family plus its actual
upstream histories initializes the owner. The selected owner's bootstrap has no
BP04 application commands; applications managed by CT31 start within this
composite transaction. Underlying usage/adjustment/budget cuts may already contain
their own historical applications. Unused bootstrap history fields must be empty.
Only begin/report/reconcile-application are forwarded. Staged owner state, exact
application entry, claim and canonical Outbox binding the real application,
Entry/successor, watermark and original publication intent commit together.
An already applied decision keeps one application publication across command
retries; changed full request bytes under one identity fail closed.

Response-loss fault hooks persist unknown transport knowledge. Recovery reads
the exact already-applied owner successor and matching attempt; a successful tool
observation cannot create a ledger entry. This read-only recovery differs from
the existing owner reconcile-application command, whose protected input can
authorize an A-path application under its existing checks. Full bounded replay
checks facts, indexes, cached results and nested owner state before every action
or knowledge read. No repair, last-write-wins or synthetic accounting fact source.

## Non-goals and remaining limits

No real durable database, process crash or concurrency proof, transport, dispatch,
new authorization/handling grant, automatic merging of four owner journals,
Settlement advance-accounting, owner semantic edits, CT30 synthetic owner-state
adapter, Blueprint/tool changes, dependency selection, feasibility rerun, complete
Contract or Application. Protected complete input cuts remain a trust premise.
Fixed cuts do not automatically advance another accounting owner's view.

## Paths and writers

Main owns core/schema/launcher/catalog/docs and integration. A scoped delegate
owns only tests/fixtures after API handoff. Independent reviewers are read-only,
receive exact committed candidates and do not create children.

- STATUS.md
- plans/README.md
- plans/CT31_ACCOUNTING_DECISION_APPLICATION.md
- plans/contract_foundation/CT31_REVIEW.md
- spec/contract/candidates/accounting_application_v1/README.md
- spec/contract/candidates/accounting_application_v1/ENCODING.md
- spec/contract/candidates/accounting_application_v1/catalog.json
- spec/contract/candidates/accounting_application_v1/run.py
- spec/contract/candidates/accounting_application_v1/validate_accounting_application.py
- spec/contract/candidates/accounting_application_v1/schemas/accounting_application.schema.json
- spec/contract/candidates/accounting_application_v1/tests/test_accounting_application_contract.py
- spec/contract/candidates/accounting_application_v1/fixtures/cases.json

Owned temporary paths: plans/contract_foundation/.checks/ct31-* only.

## Validation and acceptance

Check paths, whitelist, JSON/AST and git diff --check. Test all four real owners,
negative/stale/cross-scope/changed-payload inputs, exact command/decision retries,
pre-commit rollback, post-commit loss, unknown reconciliation, no duplicate
publication, restored journal and corrupted fact/index/cache fail-closed paths.
Run current and no-Git tests/fixtures on the same final combination, comparing all
exported runtime bytes before and after; use the admitted tool root without copying
its environment. Run unchanged CT18–CT21 regression tests. All manual Python uses
-I -S -B. Security/reliability and semantic independent reviews examine the exact
candidate; findings must close before acceptance. Results are not platform Gates.

## Stop, rollback and deviations

Stop affected writes on authority gaps, scope/input drift, failed tool admission,
invalid evidence, unclosed findings or unexplained state changes. Preserve the
reviewable diff; update this plan before changing scope. Roll back committed work
with explicit follow-up commits, never reset shared history. Initial independent
reviews found one type-normalization Major; one concentrated correction preserves
every runtime container/object/scalar type and adds nested corruption regressions.
Final current/no-Git combinations each passed 33 tests and 33 scenarios; unchanged
CT18 73, CT19 31, CT20 36 and CT21 35 regression tests passed. All 325 exported
runtime files matched source bytes before and after execution. The initial
candidate's interrupted runs are not acceptance evidence. Final security/reliability
and semantic independent reviews both report 0 blocker / 0 major / 0 minor;
the Major and a closeout-only STATUS summary Minor are closed, with no
authority/scope deviation or open finding. Paths,
JSON/AST, local links, whitelist and diff checks passed; owned exports were cleaned
and related commands ended. See [review](contract_foundation/CT31_REVIEW.md).

Following this slice, independently plan F07.3 dispatch knowledge/external effects
with accepted r27 member08 and ADR-BP04-003-R1;
later work and full Contract/Application remain unsized, separate work.
