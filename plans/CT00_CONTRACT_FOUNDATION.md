# CT00 Contract foundation

## Status and scope

`accepted / foundation-closed`. Architecture design and acceptance are complete at
r26. This is the next separately indexed ProjectControl slice; it prepares the
first machine Contract delivery without inventing architecture. No Contract artifact,
ConformanceSuite execution, Application implementation or platform Gate is claimed.

The bounded deliverable is an exhaustive authority/obligation inventory, an encoding
and validation decision document, and one concrete Contract implementation plan.
Review corrections belong inside this scope. Actual Contract files are written only
under that later indexed implementation plan with complete exact paths and inputs.

## Applicable authority inputs

- Root AGENTS.md, STATUS.md and plans/README.md.
- Sole selected architecture package:
  spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026.
- Blueprint Digest:
  sha256:2130410c3377807a2641190bd106d968df31c6a1ad19efa87cc682cdfff91bc2.
- Owner-confirmed package-external authority: veronica-repository-owner.
- AcceptanceRecord identity: a8edc184-1235-4ca3-b0c8-d7db8e53f2ad;
  record Digest: sha256:e5c21c88b90275693570a47477cb40fa0614eeeabddd09223748da5a851ccde3.
- The package's complete 15-member / 54-effective-ADR closure is authoritative;
  verify strict accepted consumption before inventory. No historical package,
  preview, proposal, Git revision or feasibility result supplies Contract semantics.
- docs/TERMINOLOGY.md supplies project naming guidance only; docs/ROADMAP.md describes
  stage order only. Any discrepancy returns to the accepted Blueprint meaning.

## Deliverables and execution order

1. Inventory every normative member/ADR obligation, its unique fact owner, exact
   identity/revision/scope, stability tier, current-head and transition conditions,
   authorization/applicability, cross-owner references, failure/unresolved behavior,
   compatibility/invalidation, and required positive/negative cases. Trace every
   proposed Contract surface in both directions to accepted meaning; include a
   reasoned private/deferred disposition where no machine surface is required.
2. Compare applicable mature representation and validation standards/tools with a
   custom option for the identified needs. Resolve only Contract-owned encoding:
   unambiguous length-delimited identities, Unicode/canonical bytes and Digests,
   typed references/discriminators, schema/validation organization, deterministic
   fixture format, dependency closure and portable no-Git verification. Record
   limitations and Adapter boundaries. Research primary official sources; any
   introduced dependency needs exact version, source/license/security/supply-chain
   and upgrade/exit review before acquisition or use. This step adds no dependency.
3. Produce one implementation plan with exact file ownership, selected reviewed
   inputs, executable conformance strategy, publication/acceptance boundaries and
   a runnable first slice. Keep all 13 Gate definitions and eight freeze predecessors
   grounded in member 11/12; Repository checks must never impersonate platform
   GateResult/Evidence. Independently review the inventory, decisions and dispatch
   plan at an exact candidate before Contract writing.

The inventory must preserve all BP00-BP05 owners, the closed GateSubject branches,
EnvironmentRevision description/source-owner separation, test-to-formal admission
order, explicit empty public-target baseline, mandatory Kernel independence,
current trust/cleanup obligations and Evaluation's ProductionReadiness consumption.
Contract cannot introduce a new public target, authority, grant, Gate, applicability
waiver, side-effect retry rule or maturity claim. A missing meaning is a Blueprint
issue, not an encoding decision.

## Ownership

One writer owns this plan and the following ProjectControl outputs:

- plans/contract_foundation/AUTHORITY_INVENTORY.md
- plans/contract_foundation/ENCODING_AND_VALIDATION.md
- plans/contract_foundation/CONTRACT_DELIVERY.md
- Current CT00 state/next-action text in STATUS.md and plans/README.md.
- Only the two stale r24 navigation cells in docs/TERMINOLOGY.md; current authority
  continues to come from STATUS and accepted r26, not that project glossary.
- Exclusively created transient verification exports under
  plans/contract_foundation/.checks/, removed after checks.

Architecture closeout created this handoff plan. The owner has now authorized
CT00 execution; all three planning outputs are complete, committed and independently
reviewed. No spec/contract, Blueprint,
Application, Module or dependency file is writable under this planning slice.
Independent reviewers have read-only ownership; no parallel writer owns this set.

## Non-goals

No Blueprint semantic change, framework/database/runtime selection, package download
or installation, business/production traffic, live runtime, Contract artifact or
platform Gate execution. No repeat of consumed TF00 experiments. No push, PR,
deployment or external publication. Existing unrelated work remains untouched.

## Validation and acceptance

Reverify exact r26 accepted consumption and a no-Git export; validate owned paths,
UTF-8/LF, local links, git diff --check and candidate git show --check. Review the
complete member/ADR inventory for omissions, double writers and invented authority;
exercise positive/negative examples for proposed encoding and mark any unverified
claim explicitly. No custom ProjectControl validation framework is required.
Cross-owner/security/reliability planning requires independent exact-candidate
review; accept this slice only when all deliverables, relevant checks, review,
deviations and remaining risks are recorded and locally committed. Its acceptance
only makes the next Contract implementation plan usable within its stated scope.

## Stop conditions

Selected Blueprint or trust-binding drift; unowned/missing/contradictory architectural
meaning; unresolved review; an encoding that changes meaning or loses required
failure/scope distinctions; unreviewed dependency; proposed output outside the
allowlist; or Repository checks presented as platform maturity. Preserve reviewable
work, stop only affected downstream writing and identify the exact upstream owner.

## Rollback

Correct unaccepted planning outputs within this scope; preserve received review
facts. Revert committed planning changes with a new explicit commit if necessary.
Never change accepted r26, rewrite shared history or repair a consumed Contract
identity in place. No external side effects exist in this slice.

## Deviation

The glossary still named r24 in two navigation cells; this scope corrects only
those navigation references. CT00 begins after the architecture was separately accepted;
it is not unfinished BP05 work or another feasibility retry.

## Remaining risk

Exhaustive Contract encoding and conformance are not yet implemented. Standard formats
are selected in the design; implementation dependencies remain unadmitted and are the
first explicit phase of CT01. The explicit
zero-member public-target baseline must not be mistaken for waived Kernel tests or
an existing extension compatibility promise. New authority gaps, if discovered,
require their owning Blueprint slice before affected Contract writing.

## Deliveries and current validation

- [Authority inventory](contract_foundation/AUTHORITY_INVENTORY.md): all 15 canonical
  members, 151 member/subsection entries outside DECISIONS, 54 exact effective ADRs,
  owner/transition/reference/invalidation cases and the complete 13-Gate catalog.
  These counts establish source trace closure, not executed conformance coverage.
- [Encoding design](contract_foundation/ENCODING_AND_VALIDATION.md): mature-standard
  comparison, restricted identity CBOR, JSON Schema/JCS and strict validation layers.
- [CT01 delivery plan](contract_foundation/CONTRACT_DELIVERY.md): exact first-slice
  scope/paths, dependency-admission prerequisite, machine work and bounded tests.
- Current and relocated no-Git r26 strict accepted consumption passed. All seven
  owned documents passed UTF-8/LF/trailing-space/final-LF and local-link checks;
  section/ADR order/catalog counts matched their sources. NFC/UTF-8/manual framing
  spot checks passed. No serializer, schema suite, new package or runtime was used.
- Working diff and exact-candidate Git checks passed; both independent reviews now
  report `0 blocker / 0 major / 0 minor`. No
  architecture bytes or unrelated paths were changed. Review corrections, if needed,
  stay inside this same CT00 scope; they do not create new architecture steps.

## Independent review and corrections

The authority/inventory review reported `0 blocker / 3 major / 0 minor`. All three
findings are corrected in the current documents and independently confirmed closed:

- WorkOrderAdmissionDecision uses the precise BP03 Authorization Authority from
  member 04 / ADR-BP03-001-R1, not the broad member-01 admission responsibility label.
- PlatformTechnicalOperation accounting projection and TechnicalUsageSourceObservation
  registration use BP03R1 Usage Accounting Authority. Original execution/source facts
  retain their owners; separate BudgetLedgerAdjustmentDecision and append-only
  correction/reversal constraints are explicit under ADR-BP03R1-002-R1.
- CredentialGrantDecision is exactly granted/denied/unresolved, with only granted
  creating CredentialGrant. It is distinct from authorized OperationAuthorizationDecision.

Related abbreviated source names were expanded to their exact accepted names.
No Blueprint, identity, contract artifact, dependency or execution permission changed.
The encoding/dispatch review reported `0 blocker / 0 major / 1 minor`, identifying
one fixture-isolation issue: the
numeric-component negative vector also used a non-shortest integer. Its integer
now uses the shortest encoding, isolating the intended wrong-component-type
rejection; the separate non-shortest vector remains unchanged. Both independent exact-candidate correction reviews confirmed
`0 blocker / 0 major / 0 minor`. All findings are closed.


## Completion and handoff

All three bounded deliverables are complete and locally committed; CT00 has no
remaining action. Final status-only synchronization uses submitter self-check and
changes no reviewed semantics. No dependencies or Contract artifacts were introduced,
no platform Gate ran, and no push occurred. The current successor is CT01 Phase A
(toolchain/dependency admission), ready under its indexed plan. Phase B remains
planned and cannot acquire/use dependencies or write the candidate until A's exact
closure has been independently accepted. Later domain Contract work remains outside
this completed planning slice and is not unfinished architecture.
