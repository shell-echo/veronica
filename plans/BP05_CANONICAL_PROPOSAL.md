# BP05 canonical proposal

## Status, scope and authority

`accepted / owner-issued-and-verified`. The owner confirmed this exact reviewed
identity/path/content/acceptance proposal after independent 0/0/0 review. The actual
package and AcceptanceRecord are now materialized with byte equality to the reviewed
preview and proposed record. Current and no-Git strict accepted consumption pass.
BP05 was materialized and accepted only after strict accepted consumption of r25. It is now the selected complete architecture.
The [delivery plan](BP02_COMPLETION_AND_BP05_DELIVERY.md) records scope and validation.
This ProjectControl file records the received owner action; it does not itself
issue architecture semantics or supply an independent trust authority.

## Exact proposed identity and protocols

- One BlueprintRevision: `veronica-blueprint-kernel-v1-revision-0026`.
- New Decision Revisions: `ADR-BP05-001-R1`, `ADR-BP05-002-R1`, `ADR-BP05-003-R1`, `ADR-BP05-004-R1`.
- Existing metadata: `veronica-blueprint-standalone-successor-metadata-v1`.
- Existing Blueprint canonicalization: `veronica-blueprint-standalone-successor-c14n-v2`.
- Existing ADR canonicalization: `veronica-adr-c14n-v2`.
- Existing record grammar/hash: `veronica-blueprint-acceptance-v1` /
  `veronica-blueprint-acceptance-c14n-v1`.
- No new protocol identity; no replacement of inherited Decision payloads.
- Canonical package path: `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026`.
- Noncanonical helper: `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/verify_revision.py`.

## Exact ordered canonical member and writer path set

The canonical writer set is exactly the following ordered members plus the helper
above. Each member is a full local standalone copy, never a runtime base reference.

1. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/00_ARCHITECTURE_BASELINE.md`
2. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`
3. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`
4. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`
5. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`
6. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md`
7. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md`
8. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md`
9. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`
10. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md`
11. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/10_KERNEL_WITNESS_AND_EVALUATION.md`
12. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/11_ARCHITECTURE_ACCEPTANCE.md`
13. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/12_EXTENSION_AND_KERNEL_FREEZE.md`
14. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/DECISIONS.md`
15. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/README.md`

The separately owner-authorized acceptance record is exactly
`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/ACCEPTANCE_RECORD`, outside the canonical member set.
The package-external trusted tuple is supplied through the owner's exact issuance/
acceptance response and recorded in STATUS.md as the selected current input; neither
Git nor this proposal self-authenticates it. No other spec path is writable.

## Proposal preview representation and derivation

The exact per-file proposal-preview paths are the members/helper above each prefixed
with `plans/architecture_completion_draft/preview-r26/`. This transport prefix is a draft export root only,
not a canonical member-key rewrite or actual spec writer activation. The matching
`plans/architecture_completion_draft/PROPOSED_ACCEPTANCE_RECORD_R26` preserves the reviewed proposed
record bytes outside the preview; the issued byte-identical record resides in the actual package.

Copy the r25 preview locally, preserving all inherited ADR payloads. Only local selected-revision references, member count, README metadata/navigation/effective-set description and the three BP05 member/ADR additions change. r25 remains an authoring comparison, not a runtime base or resolver dependency.
The verifier is the r24 protocol implementation with only exact revision/member/
inherited/effective identity constants and descriptive self-test labels updated.
The content/helper is inspectable in the preview; no production dependency is added.

## Validation, stop, rollback, deviation and risk

Independently review exact proposal paths/identities, all semantic drafts, complete
preview bytes and positive/negative cases at an exact local candidate Commit.
Verify inherited payload equality, every declared Digest, no-Git export with no base,
protocol adversarial self-tests, local links, authored UTF-8/LF/final LF, exact writer
paths and standard Git checks. These checks grant no lifecycle or platform maturity.
Only a 0/0/0 review permits the repository owner to issue the exact reviewed identities
and activate the exact paths; a writer cannot perform that issuance itself. A changed
unissued proposal receives new exact review; an issued rejected candidate is immutable.
Any upstream owner conflict stops affected acceptance and returns to that owner.
Rollback before issuance changes only proposal bytes; after issuance use a distinct
proposal/revision rather than rebinding. The scope fills named architecture gaps,
not runtime implementation, new public targets or Contract encoding. All broader
non-goals, risk and rollback limits remain those of the delivery plan.

## Proposed content binding

Blueprint Digest: `sha256:2130410c3377807a2641190bd106d968df31c6a1ad19efa87cc682cdfff91bc2`.
The full effective ADR binding sequence is local to the preview README/DECISIONS.
No identity or acceptance is issued by this matching Digest.

## Proposed acceptance and external trust binding

Record identity: `a8edc184-1235-4ca3-b0c8-d7db8e53f2ad`; authority: `veronica-repository-owner`;
record Digest: `sha256:e5c21c88b90275693570a47477cb40fa0614eeeabddd09223748da5a851ccde3`.
The owner separately confirmed this exact tuple, record and identity/path set.
The issued AcceptanceRecord in the actual package is byte-identical to the reviewed
proposal. Preview copies remain non-authoritative reference material; accepted
consumption selects only the actual package and the owner-confirmed external tuple.
The exact r25 predecessor passed strict accepted consumption before this package was materialized; this separate acceptance/trust binding was then verified.
No automatic substitution is permitted if review changes either content binding.

Validation and semantic cases: [review record](architecture_completion_draft/REVIEW.md).

Independent exact-proposal final re-review: **0 blocker / 0 major / 0 minor**.
The reviewed content/record bindings above are unchanged. Review and the later owner issuance/acceptance remain distinct actions.
