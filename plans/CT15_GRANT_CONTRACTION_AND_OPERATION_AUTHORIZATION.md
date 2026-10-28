# CT15 Grant contraction and operation authorization

## Status, scope and phases

`accepted / grant-contraction-authorization-slice-closed`. All three phases below
are complete; this slice has zero remaining items. Owner authorization covers implementation,
verification, independent review and local commits; push remains deferred. Main
writer locks the clean execution baseline only in transient task context.

1. Index this F03.2 plan and lock accepted r27 authority and CT14 integration.
2. Implement finite WorkOrder/root/child AgentRun grant contraction, immutable
   operation authorization and exact current consumption checks. Add a compatible
   optional authorization boundary to CT14 source facts, not implied permission.
3. Verify current/no-Git fixtures/tests, CT14/CT02 regressions, exact source and
   tool pins, paths/text/links and Git checks. Commit the candidate, independently
   review security/reliability and semantics, correct findings and close locally.

## Non-goals and owners

No Blueprint changes, live IAM/policy/issuer authentication, network, real dispatch,
execution changes, use accounting, Approval/Credential reservation or material
release, capacity, new dependency, Application or Gate. BusinessApplication owns
source limits; BP03 alone owns grants and final authorization. BP01 execution
topology, BP02 capability/lifecycle, other BP03 predicates and BP04 side effects
remain independent inputs/consumers. Positive fixture results issue no real grant.
Every governing policy must explicitly select the no-Approval/no-Credential
profile. Required or unknown modes reject grant issuance/succession and revocation
atomically; ancestor revalidation must enforce the same profile. Required
operations remain unresolved until their later owner slices provide their full
semantics; a supplied Boolean cannot waive them. Required later data/content/budget/use predicates are protected synthetic
inputs, not fabricated by this slice and not substitutes for final authorization.

## Applicable authority and implementation inputs

Root AGENTS, current STATUS/index and CT14 closeout apply. Sole architecture:
`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027`, Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Pin member04 authorization lineage/contraction, F2/F5 and the Approval/Credential
ownership boundary; ADR-BP03-001-R1; member00 identity/lineage; member01 ownership;
member02 execution topology; member03 independent capability checkpoints; member08
immutable/current discipline and dispatch preconditions. Inventory F03.2 is a guide.
Verify complete accepted r27 and exact projected source sections at startup.

Reuse pinned CT01 strict JSON/JCS, CT02 lineage, CT07 records and CT14 verified
GrantSnapshot. CT14's optional `authorization_boundary` is source payload, included
in source Digest and immutable verified snapshots. It explicitly encodes finite
actions, targets, source cuts, payload Digests and max uses. Existing source bytes
and admission behavior are unchanged; missing limits cannot become wildcards.
CT15 preserves a fixed exact CT14 journal input and rechecks all its commercial
current dependencies on each governed action. Renewed CT14 projection selection
requires a separately constructed fixture composition, not hidden source rebinding.

## Design, alternatives and finite profile

JSON Schema/JCS and existing lineage/projection code supply generic mechanics.
Generic token libraries or IAM engines cannot establish Veronica source authority,
cross-owner currentness or reduction-only dimensions. Custom code is limited to a
bounded semantic oracle; no external engine/dependency is selected or installed.

Every grant binds full lineage, actor, exact WorkOrder/run topology, source grant,
policy and upstream revision. Boundary sets contract by exact inclusion; validity
interval and max uses never widen. WorkOrder grants derive from exact CT14 source
limits; root grants derive from their WorkOrder, child grants from the exact parent
run grant. Immutable successors use expected-current, initial grants expected
absence; revocation only reduces an existing boundary. Operation decisions are
exactly authorized/denied/unresolved and bind complete payload, target, purpose,
source cut, current policy/predicates, actor, chain and expected predecessor.

Each exact operation has an explicit protected use-availability predicate bound
to its whole chain and requested units. CT15 checks the bound, not a use producer
or mutable counter; Approval use and Credential release remain later owners.
The finite no-Approval/no-Credential profile must be explicitly selected by current
policy. Current consumer checks revalidate every ancestor and referenced input;
old positives and historical idempotent replay never dispatch or create success.
All supplied current inputs have persistent high-water/identity-conflict memory;
omitting known adverse inputs cannot restore permission. Finite journal recovery
rebuilds detached state with no caller-supplied current heads. Unknown authority,
cross-owner/lineage/topology substitution and missing dimensions fail closed.

## Ownership and allowlist

Main agent is sole writer. Two independent reviewers read exact candidate commits,
write no files and create no subagents. Allowed tracked paths:

- STATUS.md
- plans/README.md
- plans/CT15_GRANT_CONTRACTION_AND_OPERATION_AUTHORIZATION.md
- plans/contract_foundation/CT15_REVIEW.md
- spec/contract/candidates/authorization_v1/README.md
- spec/contract/candidates/authorization_v1/ENCODING.md
- spec/contract/candidates/authorization_v1/catalog.json
- spec/contract/candidates/authorization_v1/schemas/authorization.schema.json
- spec/contract/candidates/authorization_v1/fixtures/cases.json
- spec/contract/candidates/authorization_v1/run.py
- spec/contract/candidates/authorization_v1/validate_authorization.py
- spec/contract/candidates/authorization_v1/tests/test_authorization_contract.py
- spec/contract/candidates/admission_v1/schemas/admission.schema.json
- spec/contract/candidates/admission_v1/ENCODING.md
- spec/contract/candidates/admission_v1/README.md

Keep Blueprint, tool lock/admitted bytes, earlier sources/tests and all other
candidates unchanged. Owned scratch: `plans/contract_foundation/.checks/ct15-*`.
All manual Python uses -I -S -B. No feasibility reruns or network effects.

## Verification and stopping

Cover each F2/F5 obligation; all dimensions of root/child/operation contraction;
missing source boundaries, revoked/stale/expired/unknown/conflicting ancestors;
lineage/actor/WorkOrder/run/operation/target/payload substitution; current lifecycle
and external predicate non-substitution; Approval/Credential closure; duplicate
current and hidden high revision; idempotency/CAS races, immutable negative
successors, historical replay/recovery, detached outputs, rejection atomicity,
bounded resources, exact no-Git source and old CT14 admission compatibility.
Stop affected work on authority/tool/input drift, unclosed review, unverifiable
state or unapproved effects. Update this plan before material scope/input changes.

## Rollback, deviations and remaining risks

Preserve reviewable changes and unrelated work. Correct committed work with new
commits, never rewrite history. Remove only owned scratch. No deviation yet.
Finite protected inputs cannot prove real authentication/freshness, durable
concurrency/use reservation, dispatch or production safety. Initial current/no-Git
each passed 12 scenarios and 54 tests; CT14 51-test compatibility and CT02 33-test
regressions passed. Both initial independent reviews reported 0/0/0. Subsequent
submitter self-review reproduced a Major: required upstream policy modes could be
ignored by grant issuance and chain validation. This is an implementation gap in
the finite profile, not a change to architecture or scope. All governing policy
paths now check the profile. New tests reproduced 26 failing assertions before
the fix. Corrected current/no-Git validation each passes 14 scenarios and 59 tests;
the unchanged CT14/CT02 regression inputs retain their prior passing evidence.
Source/package/tool, 15-path/text/link/AST and Git checks pass. Owned scratch is
removed. Both final independent security/reliability and semantic correction
reviews report 0 blocker / 0 major / 0 minor; the submitter Major is closed.
The exact-current-policy concern raised during review was withdrawn after
independent reference inspection; details remain in the review record. No findings
or slice actions remain. Local closeout updates only current status and review
metadata; implementation and its validated inputs are unchanged.
Next is F03.3 Approval/control under a separately indexed plan locking member04
Approval and control boundary, F3/F5 and ADR-BP03-002-R1. Authorization commitment
must atomically consume approval use; later dispatch failure cannot restore it.
F03.4 Credential,
other F04-F11 slices, full owner composition, complete Contract and Application
remain future work, not a fixed number of implementation steps.
