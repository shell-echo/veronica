# CT17 Credential grants and material release

## Status, scope and phases

`accepted / credential-grants-material-release-slice-closed`. All three phases
are complete; this slice has zero remaining items. Owner authorization covers this F03.4 slice,
validation, necessary independent review and local commits. Push remains deferred.
The main writer locks the clean current execution baseline only in task context.

1. Lock accepted r27 inputs and index this finite composition.
2. Implement Credential revision/protected-reference separation, current contracted
   grant decisions, immutable reservations and material-release outcomes, unknown
   release fencing and explicit BP04 reconciliation consumption.
3. Verify current/no-Git fixtures/tests, affected CT15/CT16 regressions and pins;
   independently review the exact candidate and close findings before acceptance.

## Authority and owners

Sole architecture is accepted
`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027`, Blueprint
Digest `sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Lock member04 Credential identity/reference/grant, authorization context, F4/F5
and ADR-BP03-003-R1; member00 identity/lineage, member01 fact/atomic ownership,
member03 exact Provider references, member08 immutable/current discipline.
Verify the entire accepted package and exact source projections.

BP03 Authorization owns operation permission; Approval owns approval use;
Credential Authority owns CredentialGrantDecision/grant/use semantics. A protected
resolver enforces one already authorized release and cannot mint grants. BP02 owns
Provider/capability inputs; BP04 owns release uncertainty reconciliation. Its
protected reconciliation input does not itself edit the BP03 use chain. BP01
execution and all other owner facts remain separate.

## Design and alternatives

Reuse admitted Schema/JCS mechanics and actual CT15/CT16 models. Secret stores,
KMS products and generic token counters cannot define Veronica's authorization
order or release-use semantics. Selecting a storage product would add untested
operational assumptions to this finite oracle. The custom part is only the domain
state machine; no dependency, store, SDK, backend or Application is selected.

Minimal default-denying CT15/CT16 seams let only the integrated CT17 model check
an exact protected Credential intent at operation authorization. This checks
current intended revision/ref/scope/purpose/resource/action/Provider/protocol/
direction, not a CredentialGrant. All other actual authorization predicates and
approval-use rules still apply. Only afterward can Credential Authority evaluate
an exact policy and current authorized decision to issue a contracted grant.
Standalone CT15/CT16 cannot treat a supplied Credential ref as permission.
Issuance evaluation and downstream consumption have separate guards: evaluating
the current authorization as a grant prerequisite produces no positive consume
result; material consumption additionally requires the exact current grant and
reservation. Direct nested consumption without that owned proof fails closed.

The finite profile uses authenticated principal actors and explicit protected
synthetic Credential source, store, BP02 operation-context and policy inputs.
Provider references and their operation binding are consumed as BP02 projections;
full Provider lifecycle composition remains outside this slice. Revision history,
scope/issuer identity, selected current revision and revocation watermark stay
separate from a protected handle. No secret bytes, URI resolver, dynamic callback
or caller-selected implementation is accepted or invoked.
This profile requires an explicit Provider definition/service/Binding tuple;
provider-free applicability needs a later separately governed profile.

Each exact operation can receive at most one positive CredentialGrant in this
profile. Its finite-use/validity boundaries contract the operation and all
Credential inputs. Renewal and service-actor delegation require separate profiles;
negative successors or revoke cannot reset previously issued capacity.

Reservations and immutable watermarks provide expected-current CAS. Begin-release
revalidates the complete current chain and marks one attempt pending before any
synthetic release outcome. Successful authorized material release consumes it;
proven pre-release failure permits one explicit released successor. Pending/unknown
cannot be retried or released. Only a protected exact BP04 reconciliation input can
resolve unknown, with BP03 applying the resulting successor. Historical replay
never releases material again. Reconciliation of an earlier release may record
consumption after revocation but cannot authorize a new release.

## Non-goals

No Blueprint changes, real material, secret-store access, live authentication,
real dispatch, network, feasibility rerun, dependency change, durable transaction
backend, actual concurrency, Application, platform Gate or maturity claim.
Grant-level deferred-owner requirements retain existing fail-closed behavior.
Fixtures prove bounded serial semantics, not operational secrecy or exactly-once
effects in a distributed system.

## Ownership and allowed paths

Main agent owns core design/integration and is initially sole writer. Any bounded
test-only delegation must name its sole writer in task context before writing.
Independent reviewers write no files and create no subagents.

- STATUS.md
- plans/README.md
- plans/CT17_CREDENTIAL_GRANTS_AND_MATERIAL_RELEASE.md
- plans/contract_foundation/CT17_REVIEW.md
- spec/contract/candidates/credential_v1/README.md
- spec/contract/candidates/credential_v1/ENCODING.md
- spec/contract/candidates/credential_v1/catalog.json
- spec/contract/candidates/credential_v1/schemas/credential.schema.json
- spec/contract/candidates/credential_v1/fixtures/cases.json
- spec/contract/candidates/credential_v1/run.py
- spec/contract/candidates/credential_v1/validate_credential.py
- spec/contract/candidates/credential_v1/tests/test_credential_contract.py
- spec/contract/candidates/authorization_v1/README.md
- spec/contract/candidates/authorization_v1/ENCODING.md
- spec/contract/candidates/authorization_v1/schemas/authorization.schema.json
- spec/contract/candidates/authorization_v1/validate_authorization.py
- spec/contract/candidates/authorization_v1/tests/test_authorization_contract.py
- spec/contract/candidates/approval_v1/README.md
- spec/contract/candidates/approval_v1/ENCODING.md
- spec/contract/candidates/approval_v1/schemas/approval.schema.json
- spec/contract/candidates/approval_v1/validate_approval.py
- spec/contract/candidates/approval_v1/tests/test_approval_contract.py

Blueprint, tools, CT14 and all other candidates remain unchanged. Owned temporary
files/exports live only under `plans/contract_foundation/.checks/ct17-*` and are
removed at completion. All manual Python uses -I -S -B.

## Verification and stop conditions

Cover exact authorization-before-grant and release-after-grant, approval co-use,
three decision outcomes, missing inputs and all independent predicates, expiry/
rotation/revocation/current conflict/omitted observed adverse inputs, full actor/
operation/Provider/purpose/protocol/direction binding and non-expansion, final-use
CAS, payload replay/conflict, pending/unknown quarantine, exact resolver/BP04
authority and outcomes, no retry/restoration after consumed, atomic publication
failure, detached recovery, bounded processing and closed secret-free schemas.
Run current/no-Git CT17 plus CT15/CT16 regressions; check exact sources/tools,
actual paths, UTF-8/LF, links, syntax and git diff --check. Required independent
security/reliability and semantics reviews receive the exact candidate commit.

Stop affected work on authority/tool/input drift, unclosed findings, unsupported
semantics, invalid evidence or unapproved effects. Change this plan before any
material scope, input or verification change.

## Rollback, deviations and remaining risks

Preserve reviewable changes; correct commits with new explicit commits, never
rewrite shared history. Remove only owned scratch. No deviations currently.
Implementation and current/no-Git verification are complete: each passed 59 tests
and 20 scenarios. CT15 61 tests/14 scenarios and CT16 53 tests/10 scenarios passed.
The no-Git export uses byte-identical source and the same independently checked
admitted tool root; no environment is copied or mixed. Independent security/reliability
and semantic reviews each concluded 0 blocker / 0 major / 0 minor; each reviewer
independently ran all 20 scenarios. No findings remain open. Main-agent review required
stronger tests to distinguish current dimension mismatch from stale-reference
failure and to exercise the actual consumption guard and post-release publication
rollback. Existing CT15 unresolved-reason semantics are preserved. Synthetic protected
inputs cannot prove real identity, complete currentness or secret-store safety;
serial CAS cannot prove real concurrency, durable recovery or material cleanup.
The next slice is F04.1 Technical usage recognition and Entry application. Index
its independent plan before implementation and lock accepted r27 member05 and
ADR-BP03R1-001-R1. BP03R1 owns usage recognition; BP04 applies the exact authorized
Entry atomically. Observations are not usage authority or proof of zero usage.
Remaining F03/F04-F11 rules, full owner composition, complete Contract and
Application require later independently planned work, not a fixed step count.
