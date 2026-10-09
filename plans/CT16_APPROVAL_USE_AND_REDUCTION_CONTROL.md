# CT16 Approval use and reduction-only control

## Status, scope and phases

`accepted / approval-use-reduction-control-slice-closed`. All three phases are
complete; this slice has zero remaining items. Owner authorization covers this F03.3 slice,
validation, necessary independent review and local commits. Push remains deferred.
The main writer locks the clean current execution baseline only in task context.

1. Lock accepted r27 inputs, define the finite composition and index this plan.
2. Implement distinct approval requests/decisions/grants, immutable use reservations
   and successors, atomic authorization/use commitment, and reduction-only safety
   decisions plus a BP01 control-command validation seam.
3. Validate current/no-Git scenarios/tests, CT15/CT14 regressions and source/tool
   pins. Review the exact committed candidate independently, correct findings and
   close this slice locally.

## Non-goals and owners

No Blueprint changes, live human approval/issuer authentication, real dispatch,
secret release, accounting, durable transaction backend, network, new dependency,
Application or Gate. BP03 Approval/Control owns approval and safety decisions;
BP03 Authorization commits final permission and approval use together. BP01 owns
control authority, command inputs and execution transitions. BP04 owns propagation
and reconciliation, not restoration of approval use. Positive synthetic results
create no real permission, execution transition or mature-platform conclusion.
Credential-required operations and grant-level deferred-owner requirements remain
outside the admitted profile. Earlier candidates keep their finite profiles.

## Applicable authority and inputs

Root AGENTS, STATUS/index, CT15 closeout and the F03.3 inventory row apply. Sole
architecture is `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027`:
Blueprint Digest `sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Lock member04 Approval and control boundary, authorization context, F3/F5 and
ADR-BP03-002-R1; member00 identity/lineage; member01 ownership/atomic boundaries;
member02 control boundary/current execution predicates; member08 immutable/current
discipline. Verify the complete accepted package and exact source projections.

Reuse CT15 current grant/operation/predicate checks, CT14 commercial projection,
CT02 lineage and CT01 strict JSON/JCS. A minimal CT15 extension admits an optional
exact approval-reservation reference and a default-denying internal approval
check. CT15 standalone still cannot authorize required approval or a supplied
approval reference. Only the integrated CT16 model checks owned approval state;
no caller Boolean, injected callback or external claimed decision grants approval.

## Design and alternatives

Existing Schema/JCS/reference/currentness mechanics are reused. Generic counters,
token libraries and workflow engines cannot establish Veronica's semantic use
producer or cross-owner atomic membership. A database transaction would be needed
by a later Application; adding one here would neither prove production concurrency
nor improve this bounded Contract oracle. Custom code is limited to the domain
state machine; no new dependency or backend is selected.

Approval eligibility policy and protected approver response remain separate from
the owned immutable ApprovalDecision and Grant. A finite request enumerates exact
allowed operations under one contracted run grant, actor, scope and time/use
boundary. Only a current granted decision creates a grant. Denied/unresolved
decisions create none. Authenticating the policy and response is an external seam.

Each reservation binds one exact grant revision and operation, actor, request
Digest/idempotency and expected-current use watermark. Remaining capacity is
derived from immutable reservation successors; no mutable used_count is authority.
Competing final-use reservations cannot both win. Release requires a still-reserved
use with no committed authorization. Expiry, revoke and dispatch failure cannot
release a consumed use. Revocation and negative/current drift block new consumption.

An outer staged model transaction includes approval records/use heads, the real
CT15 authorization model, idempotency, persistent input knowledge and publication
intents. An authorized decision and its consumed reservation successor become
visible together or neither does. Denied/unresolved authorization leaves the use
reserved and eligible for explicit release. Recovery replays complete input events;
historical positive replay is not new authorization, dispatch or permission.
Consumption rechecks current grant, approval policy/response and all CT15 inputs.

Safety intervention evaluates only an exact protected reduction rule and a current
owned grant; it never applies execution or creates ordinary authorization. A BP01
control command binds current ControlAuthority, exact authorized operation,
execution target, sequence and idempotency. Its fixture consumer verifies bindings
and sequence without writing execution state. Unsupported actors/scopes/actions
fail closed; a service actor gains no Tenant authority from reduction alone.

## Ownership and allowed paths

Main agent is sole writer. Independent security/reliability and semantic reviewers
read exact candidate commits, write no files and create no subagents.

- STATUS.md
- plans/README.md
- plans/CT16_APPROVAL_USE_AND_REDUCTION_CONTROL.md
- plans/contract_foundation/CT16_REVIEW.md
- spec/contract/candidates/approval_v1/README.md
- spec/contract/candidates/approval_v1/ENCODING.md
- spec/contract/candidates/approval_v1/catalog.json
- spec/contract/candidates/approval_v1/schemas/approval.schema.json
- spec/contract/candidates/approval_v1/fixtures/cases.json
- spec/contract/candidates/approval_v1/run.py
- spec/contract/candidates/approval_v1/validate_approval.py
- spec/contract/candidates/approval_v1/tests/test_approval_contract.py
- spec/contract/candidates/authorization_v1/README.md
- spec/contract/candidates/authorization_v1/ENCODING.md
- spec/contract/candidates/authorization_v1/schemas/authorization.schema.json
- spec/contract/candidates/authorization_v1/validate_authorization.py
- spec/contract/candidates/authorization_v1/tests/test_authorization_contract.py

Keep Blueprint, tools, CT14 and other earlier candidates unchanged. Owned scratch
is `plans/contract_foundation/.checks/ct16-*`; manual Python uses -I -S -B. No
feasibility reruns, network, installs or external effects.

## Verification and stop conditions

Cover F3/F5; no grant from observation/denial/unresolved; exact actor/lineage/action/
operation/payload binding; reservation last-use races and stale CAS; replay/conflict;
atomic authorization/use/publication failure; deny/unresolved then explicit release;
post-commit dispatch failure/timeout/unknown and Audit never replenish uses; revoke/
expiry/stale/conflicting current facts and omission after observation/recovery;
default CT15 cannot bypass Approval; Credential remains fail-closed; control
authority/target/sequence substitution; safety reduction never expands grants or
execution; detached results and bounded input/journal processing. Verify current
and no-Git exports, CT15 and CT14 regressions, paths/links/UTF-8 and git diff --check.
Stop affected work on input/tool/authority drift, unsupported semantics, unclosed
findings, unverifiable current state or unapproved effects; update this plan before
material scope or validation changes.

## Rollback, deviations and remaining risks

Preserve reviewable changes; correct committed work with explicit new commits,
never rewrite history. Remove only owned scratch. No deviations currently.
Implementation, validation and independent reviews are complete. Current/no-Git each passed
10 scenarios and 52 tests; CT15 14 scenarios/60 tests and CT14 51 tests passed.
The new default-denial test confirms standalone CT15 cannot use an approval ref.
An implementation-time regression exposed the missing explicit parent use bound;
the bound is now enforced and the test passes. An approver fixture was corrected
to include its principal in the originally verified lineage, preserving CT14's
source-Digest check. Source/package/tool checks, the 17-path allowlist, actual
paths, UTF-8/LF, links, Python syntax and Git checks passed. Owned scratch is removed.
Independent security/reliability and semantic reviews of the exact candidate each
returned 0 blocker / 0 major / 0 minor, with no open finding. Each reviewer separately
passed CT16 10 scenarios/52 tests and CT15 60 tests, preserved the clean candidate
and left no owned process. See [review record](contract_foundation/CT16_REVIEW.md).
The four-document closeout preserves reviewed implementation bytes and records the
completed slice without changing its authority or maturity. No slice work remains.
Synthetic trusted inputs and serial CAS traces cannot establish live authentication,
distributed concurrency, durable recovery or production safety. F03.4 Credential
must first receive an independently indexed plan locking r27 member04 Credential
identity/reference/grant, F4/F5 and ADR-BP03-003-R1. Its material-release use event
is distinct from approval authorization commitment. Other BP03
and F04-F11 rules, full Contract composition and Application remain later work,
not a fixed count of implementation steps.
