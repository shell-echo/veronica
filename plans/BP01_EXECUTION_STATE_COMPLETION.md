# BP01 execution-state completion proposal

## Status and authorization

`accepted / execution-state-delivery-closed`. The owner has confirmed the exact
reviewed r27 issuance, both new ADR identities, byte-identical members/helper and
separate acceptance record plus package-external trust tuple listed below, and
requested continuation into F01. Local implementation, checks, independent reviews
and commits are authorized. No push, installation, network or runtime is authorized.
The semantic proposal is closed to edits; this phase only materializes its reviewed
bytes and updates the current selection after strict accepted verification.

## Scope and evidence

r26 member 01 assigns exact execution state machines to BP01; member 02 and all eight
BP01 ADRs define CAS, A/B/C, topology and recovery boundaries but contain no closed
WorkOrder/AgentRun state vocabulary or transition matrix. Member 11 prohibits
Contract from deciding missing state transitions or terminal meaning. The CT00 F01
inventory's reference to a source transition matrix is therefore not implementable.

Prepare one complete non-authoritative r27 preview: BP01 owns lifecycle states,
transition predicates, admission consumption, root/child propagation, cancellation,
pause/recovery, terminal closure and adversarial cases. A BP00 interface amendment
aligns member-01 Admission/Execution rows with the already explicit member-04 rule:
BP03 issues admission and BP01 alone consumes it to create WorkOrder state. No change
to BP03 grant/approval/accounting, BP04 physical outcome or BP02 completion owners.
Retain all existing Context/Workspace/source-cut rules; this is an execution-state
completion, not a claim that every future Contract type is finished.

## Applicable inputs

Root AGENTS, spec/blueprint/AGENTS, current STATUS/index, CT00 F01 inventory and encoding
design; selected r26 all local members/effective ADRs, especially 01/02/04/05/08/11
and ADR-BP00-008-R4 plus BP01-001 through BP01-008. Existing acceptance/issuance
protocol implementation is reused unchanged except revision and ordered ADR constants.

Selected Blueprint Digest: sha256:2130410c3377807a2641190bd106d968df31c6a1ad19efa87cc682cdfff91bc2.
Authority: veronica-repository-owner; record identity: a8edc184-1235-4ca3-b0c8-d7db8e53f2ad;
record Digest: sha256:e5c21c88b90275693570a47477cb40fa0614eeeabddd09223748da5a851ccde3.
No history, sibling package or Git object supplies semantics. Input byte hashes:

- 01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md: sha256:18caf78addca38f0acfe4d18a8024a64fa2a782c65e11007882202506277fe4e
- 02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md: sha256:db822ea697ce33bfc96f5cf1dacb3095c8a848d3b1b203a7a38e059c2263b072
- 04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md: sha256:d261a4aaab39a6639ed2479e75a82d30570404c24e566e104ed92037c99514cb
- 05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md: sha256:c285589228271888a096d52019eff857c2c461f49b1f431620f709342b296961
- 08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md: sha256:5ebc3c5833e8b34259ba464c4bbbd6adaea3f8cf46d1e28641a2df26cb6cd21b
- 11_ARCHITECTURE_ACCEPTANCE.md: sha256:270da38d347071662f9e21be49341cd9860b6ff0ee8c9763136811e050af36d2
- DECISIONS.md: sha256:359441450dead9320e7aec1f857227b758208831b740ff09c763c9e76d5c8b91
- verify_revision.py: sha256:9c7f4585ffe334e99bdf8aea0c2198588e41aeecf770b311951a7bbb80ea6745

## Proposed identity and exact ownership

Issue the owner-confirmed veronica-blueprint-kernel-v1-revision-0027,
ADR-BP00-009-R1 and ADR-BP01-009-R1. Preserve all 54 inherited ADR payloads and append
these two in that order, giving 56 effective entries without replacement. Existing
metadata/canonicalization/record protocols remain unchanged. Proposed eventual
canonical paths are the preview paths below with only the draft transport prefix
plans/bp01_execution_state_draft/preview-r27/ removed. The owner-confirmed materialization adds these 16 exact spec paths and the separate
noncanonical ACCEPTANCE_RECORD to the writer set. Copy the record from
PROPOSED_ACCEPTANCE_RECORD without changes. Preview and proposed-record bytes are frozen.

One writer owns these 23 proposal/control paths plus the 17 actual package paths
explicitly derived above (40 paths total; only control documents and new actual
package files may change in this delivery phase):

- README.md
- STATUS.md
- plans/README.md
- plans/BP01_EXECUTION_STATE_COMPLETION.md
- plans/bp01_execution_state_draft/REVIEW.md
- plans/bp01_execution_state_draft/CASES.md
- plans/bp01_execution_state_draft/PROPOSED_ACCEPTANCE_RECORD
- plans/bp01_execution_state_draft/preview-r27/spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/00_ARCHITECTURE_BASELINE.md
- plans/bp01_execution_state_draft/preview-r27/spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md
- plans/bp01_execution_state_draft/preview-r27/spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md
- plans/bp01_execution_state_draft/preview-r27/spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md
- plans/bp01_execution_state_draft/preview-r27/spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md
- plans/bp01_execution_state_draft/preview-r27/spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md
- plans/bp01_execution_state_draft/preview-r27/spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md
- plans/bp01_execution_state_draft/preview-r27/spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md
- plans/bp01_execution_state_draft/preview-r27/spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md
- plans/bp01_execution_state_draft/preview-r27/spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md
- plans/bp01_execution_state_draft/preview-r27/spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/10_KERNEL_WITNESS_AND_EVALUATION.md
- plans/bp01_execution_state_draft/preview-r27/spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/11_ARCHITECTURE_ACCEPTANCE.md
- plans/bp01_execution_state_draft/preview-r27/spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/12_EXTENSION_AND_KERNEL_FREEZE.md
- plans/bp01_execution_state_draft/preview-r27/spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/DECISIONS.md
- plans/bp01_execution_state_draft/preview-r27/spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/README.md
- plans/bp01_execution_state_draft/preview-r27/spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/verify_revision.py

Scratch is only exclusively created children under plans/bp01_execution_state_draft/.checks/.
Set TMPDIR there for the existing verifier self-tests; remove owned scratch. All
preexisting accepted packages, CT00-CT05, tools and .f4-research-capture-parent remain unchanged.

## Exact proposed issuance and acceptance packet

The existing protocol identities are veronica-blueprint-standalone-successor-metadata-v1,
veronica-blueprint-standalone-successor-c14n-v2, veronica-adr-c14n-v2,
veronica-blueprint-acceptance-v1 and veronica-blueprint-acceptance-c14n-v1.
No new protocol is proposed. The ordered members are exactly the 15 preview member
paths listed above, in that order; verify_revision.py is noncanonical. Their actual
writer paths are now active under the owner's exact reviewed issuance confirmation.

Proposed Blueprint Digest: sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd.
Proposed record identity: aa65ed48-1462-4711-990a-7f85ee1ee00a.
Proposed authority: veronica-repository-owner.
Proposed record Digest: sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895.
All 56 ordered ADR identity/Digest bindings are explicit in the preview DECISIONS
and the separate PROPOSED_ACCEPTANCE_RECORD; no lookup or inferred union is used.
The record's accepted token describes proposed bytes only and has no authority here.

Both independent final proposal reviews returned 0/0/0. The owner subsequently
confirmed issuance of these exact identities and paths, and separately confirmed
acceptance of these exact bytes using this record and external trust tuple in the
same response. These are distinct semantic actions. Materialize only byte-identical
copies; verify current/no-Git strict accepted consumption, then select r27. Obtain
independent exact-commit delivery review before dispatching affected Contract work.

## Review correction scope

Initial semantic review passed; security/authority review found 0 blocker / 3 major /
0 minor. Correct this unissued proposal before rereview: M1 replaces universal final
authorization with explicit row-specific admission, control/continuation and pure
state-convergence inputs; it does not waive BP03 content handling or new-effect
checks. M2 separates BP01 ownership generation from BP04 Lease/Fencing inputs. M3
binds Handoff wait to the exact direct-child closed result/responsibility, preserves
its waiting phase through recovery, and tests premature/mismatched wakeups or bypass. Scope/owners/paths/protocols remain unchanged;
refresh proposed content/record hashes and repeat current/no-Git validation before
exact review. No previous review or hash is carried forward as a passing result.

## Non-goals and alternatives

No new public surface, Kernel admission promotion, target registration, framework
state alias, runtime mechanism, resource allocation or gate result. Reuse existing
immutable decisions, CAS/current slots, idempotency and Outbox/inbox semantics.
Framework-owned lifecycle aliases cannot define Veronica facts. A generic workflow
or policy engine cannot decide this missing domain meaning; no technical selection
or custom scheduler/runtime is introduced. An explicit platform-owned transition
matrix is the architecture alternative selected for review.

## Phases and validation

1. Record the gap and draft complete semantics, alternatives and positive/negative cases.
2. Build byte-complete standalone preview, proposed record and exact identity/path/tuple
   proposal. Recompute ADR/Blueprint/record hashes; verify current/no-Git candidate,
   adversarial self-tests and proposed-record consistency only, never actual acceptance.
3. Commit exact candidate; obtain independent non-author semantic and security reviews;
   correct within this unissued proposal; leave one concrete owner issuance/acceptance
   action only after zero findings. Reviews are internal, not extra owner steps.
4. After that exact confirmation, copy the reviewed package/record unchanged, verify
   accepted consumption in current/no-Git roots, review exact delivery and close.

Validate path scope, UTF-8/LF/final LF/links, git diff/show --check, inherited payload
byte equality, unchanged upstream/tools/CT01-CT05 and byte-identical owner-confirmed r27/record issuance.
Every new transition must have an explicit positive condition and negative boundary;
review crash/replay/race, root/child, unknown effects, grant non-expansion and A/B/C.

## Stop conditions

Stop affected writes for input drift, unresolved cross-owner authority, missing
required review or change outside scope. The ADR-BP00-008-R4 exact proposal review,
subsequent owner issuance and separate acceptance/trust requirements are satisfied
for this reviewed packet. That authorization does not permit changed packet bytes
or editing r26 in place. Stop and preserve the diff if materialized bytes differ.

## Rollback

Issued package and reviewed preview bytes are immutable during delivery. Preserve r26 and prior
candidates. After a local commit use a new explicit corrective commit, not rewritten
history. A changed issued identity would require a distinct reviewed successor.

## Deviation

F01 implementation revealed a missing upstream state machine. The prior blanket
architecture-complete claim is corrected in current navigation; r26's historical
acceptance and completed CT01-CT05 scope remain intact. No new Contract stub is used
to hide the gap.

## Remaining risk

Owner issuance, acceptance and independent delivery review are complete.
Static review cannot prove runtime CAS, cancellation propagation, cleanup or atomicity.
Existing unissued Contract candidates pin r26 and require their own later input
reconciliation before claiming r27 compatibility. Full Contract/Application remain.

## Validation and review record

Accepted r26 verification passes. Current and no-Git proposal candidate self-tests
pass; all 54 inherited payloads are byte-identical, all 56 effective ADRs and 15
canonical members bind, and proposed-record consistency passes. Exact 23-path,
text/link/syntax and standard Git checks pass; protected inputs are unchanged and
owned scratch is empty. The three initial Major findings are closed. Current/no-Git validation was repeated
on the changed proposal, and independent security/authority and semantic exact
rereviews each returned 0 blocker / 0 major / 0 minor. Both reviewers independently
verified candidate integrity, adversarial self-tests and proposed-record consistency.
All preparation/review work and the separate exact owner action are complete;
materialized package verification and delivery review are now being recorded. Reviewed canonical preview/helper/record bytes remain unchanged
during this ProjectControl closeout. Full Contract/Application are not completed.
Execution baseline is locked in task context; no Git identity is a semantic input.

## Delivery closeout

Both independent exact-commit materialization reviews returned 0 blocker / 0 major /
0 minor. All 17 actual files match the reviewed package/record, all 54 inherited ADR
payloads are unchanged, and current/no-Git strict accepted consumption passes. Text,
links, scope and standard Git checks pass; protected inputs remain unchanged. This
slice has zero remaining actions. Continue under CT06's separately indexed scope.
