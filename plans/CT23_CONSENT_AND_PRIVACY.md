# CT23 Consent and privacy

## Status and phases

`accepted / consent-privacy-slice-closed`. Execution baseline remains only in
task context. Owner authorizes implementation, validation, independent reviews and
local commits; push remains deferred.

1. Lock authority and index this finite profile (complete).
2. Implement and validate consent projection, policy/basis/access and CT22 adapter (complete).
3. Independently review the exact committed candidate, repair and close this slice (complete).

All three phases are complete; this scoped slice has zero remaining items.

## Authority and ownership

Sole architecture: accepted `veronica-blueprint-kernel-v1-revision-0027`, Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`, authority
`veronica-repository-owner`, AcceptanceRecord `aa65ed48-1462-4711-990a-7f85ee1ee00a`,
record Digest `sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Inputs: member06 authority map, classification dependencies and Consent/privacy/
Conversation/Memory; ADR-BP03R2-002-R2; member00 lineage, member01 ownership and
member08 immutable current decisions/action revalidation. Pinned CT22, CT15 and
inherited CT02 supply executable validation, not architecture.

BusinessApplication alone owns original consent and status successors. Consent
Projection issues verified snapshots. Privacy Access separately issues policy,
basis, Conversation access and Memory use. BP01 source cuts/state, classification,
handling, final authorization, lifecycle and physical execution remain independent.

## Scope and finite design

Reuse admitted JSON Schema/JCS, CT22 actual classification and CT15/CT02 validation.
General policy engines and consent stores can evaluate/persist inputs but cannot
supply Veronica original-source authority, exact owner/actor lineage, current
privacy decisions or directed handling composition. Add only bounded domain rules;
no dependency, live policy engine or persistence implementation is introduced.

Protected BusinessApplication source revisions and current-cut claims include
issuer/subject/lineage/purpose/action/data scope/status/predecessor and exact bytes.
A separate protected verifier binds the complete source cut. Missing, stale,
unverifiable or multiply-current claims produce unresolved snapshots. Verified
withdrawal records a lifecycle-evaluation obligation, not a lifecycle decision.
Successfully committed revision and identity knowledge prevents omission from
restoring that known earlier consent state. Failed attempts do not adopt new cuts.
Protected source/Projection owners must provide complete current inputs across
requests; durable freshness across failed attempts remains an owner-integration
obligation, not a consumer-side hidden write.

Protected accepted governing profiles constrain policy scope, subjects/classes,
actors, purpose/actions and basis-kind/source-authority mappings. Privacy owns
immutable policy revisions and distinct basis chains. Consent basis revalidates
its exact current snapshot; a non-consent basis requires the profile's exact
protected verified source projection. Withdrawal does not revoke a different
explicit applicable basis. All input/decision heads use expected-current CAS.

Protected BP01 contexts bind exact Conversation/Memory identity, owner, source cut,
representation, destination/environment, operation and complete data coverage.
Conversation read/append/branch/share/revoke and Memory store/retrieve/merge/reuse/
export have distinct action-bound requests and decisions. One current privacy
head per family/logical asset/purpose serializes competing actors/actions; policy
and basis chains remain distinct. This conservative profile makes share/revoke
compete on the same expected current decision. Actual CT22 classification
refs and outputs are complete, ordered and revalidated. Same-Tenant cross-Principal
privacy predicates require an explicit policy/basis/access decision; cross-Tenant
and cross-ClientApplication requests are denied by this finite profile. It does
not claim every future cross-scope Memory profile is forbidden.

The same-Principal adapter gates actual CT22 handling and CT15 authorization/
consumption with the owned current privacy decision and an immutable exact binding.
CT22's existing owner==requester restriction remains; cross-Principal positives
are privacy predicates only, not an expanded handling/execution profile. This
limitation is explicit rather than represented by synthetic CT22 privacy rows.
Classification, consent and privacy never consume final authorization. CT08 BP01
mutation/source collection and complete cross-owner composition remain separate.

## Non-goals

No original consent issuance, legal-basis selection, real identity verification,
policy compliance claim, lifecycle/deletion/export decisions, BP01 state mutation,
full cross-Principal handling/execution, Blueprint/upstream/tool changes, network,
install, feasibility reruns, full Contract, Application, Gate or production grant.

## Allowed paths and writers

Main owns core/schema/docs/integration; test agent may write only its explicitly
assigned test and fixture files. Reviewers are read-only and did not implement.
No recursive agents. Every manual Python launch uses `-I -S -B`.

- STATUS.md
- plans/README.md
- plans/CT23_CONSENT_AND_PRIVACY.md
- plans/contract_foundation/CT23_REVIEW.md
- spec/contract/candidates/privacy_v1/README.md
- spec/contract/candidates/privacy_v1/ENCODING.md
- spec/contract/candidates/privacy_v1/catalog.json
- spec/contract/candidates/privacy_v1/schemas/privacy.schema.json
- spec/contract/candidates/privacy_v1/fixtures/cases.json
- spec/contract/candidates/privacy_v1/run.py
- spec/contract/candidates/privacy_v1/validate_privacy.py
- spec/contract/candidates/privacy_v1/tests/test_privacy_contract.py

Owned temporary exports: `plans/contract_foundation/.checks/ct23-*`; remove at
closeout. All other tracked bytes stay unchanged.

## Verification, stops and rollback

Validate all ten actions, source lineage/issuer/digest/predecessor/current-cut
conflicts, unknown/withdrawn consent, policy/basis mapping and currentness,
explicit non-consent basis independence, same-Tenant implicit access rejection,
cross-Principal explicit privacy, cross-Tenant/destination drift, classification
sequence/output coverage, share/revoke and retrieval/withdrawal/source-cut races,
CT22/CT15 adapter consumption, CAS/idempotency/atomic failure, detached replay,
persistent rollback knowledge and schema/resource bounds. Run current/no-Git tests
and fixtures, unchanged CT22 regression, exact source/path/link checks and git diff
--check. Independent security/reliability and semantic reviews inspect the same
committed candidate after writers stop. Authority gaps, material scope/input drift,
invalid evidence, open findings or unsafe side effects stop affected work; revise
this plan before changed scope. Preserve reviewable diff; committed repairs use new
commits, never reset or rewrite shared history.

## Deviations and remaining risks

Current and no-Git each pass 27 tests and 18 mapped scenarios; unchanged CT22
regression passes 32 tests. All 261 source/export files match before/after; the
owned export is removed and all validation processes exited. Main checked the
twelve allowed paths, syntax/JSON, document links and git diff --check.
Security/reliability review found 0/0/0. Semantic review identified one Minor:
negative access short-circuiting could assert exact-current inputs without resolving
the basis. The repair now checks current policy, basis and classification before
explicit negative outcomes. Its targeted regression and renewed current/no-Git
validation pass. Final independent security/reliability and semantic reviews each
conclude 0 blocker / 0 major / 0 minor; the finding is closed. All reviewer processes
exited. Scope and authority are unchanged. See [review](contract_foundation/CT23_REVIEW.md).
Protected source/profile/BP01 cut authenticity and complete currentness are fixture
trust assumptions. Classification
and same-Principal downstream owner composition are executable; full BP01 and
cross-Principal downstream composition remain future work. No production or complete
Contract/Application conclusion follows from this finite slice.

Next independently planned slice: F05.3 Retention, hold and deletion, using accepted
r27 member06 and ADR-BP03R2-003-R2. Full Contract and Application remain incomplete.
