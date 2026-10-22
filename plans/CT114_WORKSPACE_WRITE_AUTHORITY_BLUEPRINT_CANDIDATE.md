# CT114 Workspace writer and write Lease architecture candidate

## Status, phases and owners

`accepted / blueprint-candidate-delivery-closed`. Three completed finite phases: actual-reach audit
and indexed plan; standalone candidate and bounded validation; exact-candidate
independent dual review and authorized commits/push/equality. The principal owns
all normative architecture, ADRs, integration and reports. A delegated writer
may own only the new package's portable verifier after explicit handoff. Two
uninvolved reviewers assess authority/reliability and semantics independently;
no child delegation. Execution baseline is temporarily locked in visible task
context. Repository acceptance of this slice never accepts a Blueprint.

Formal acceptance and the current selected architecture are governed separately
by [CT115](CT115_R28_BLUEPRINT_ACCEPTANCE.md) and [STATUS](../STATUS.md). This
plan's input/evidence statements below describe its candidate-only delivery scope.

## Applicable authority and audited reach

This candidate-only slice consumed accepted veronica-blueprint-kernel-v1-revision-0027,
Digest sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd,
authority veronica-repository-owner, AcceptanceRecord
aa65ed48-1462-4711-990a-7f85ee1ee00a, record Digest
sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895.
Its entire local member/ADR package applies, especially member01 logical writer,
member02 Workspace/current execution, member08 Resource lifecycle, member11
acceptance, ADR-BP01-006/007/009-R1 and ADR-BP04-004-R1. Root and Blueprint AGENTS,
STATUS, plan index, CT113 plan and CT56 gap register govern this work.

Read-only audit of CT07 Workspace, CT92/96 fork/read, CT97 activation/continuation,
CT98/113 protective refusal, CT33 Lease and CT06 record-progress found no committed
Workspace writer allocation producer. CT33 currentness is relative to the
provided config/journal; changing subject/payload creates another slot. A Worker
holder is not physical Run assignment. CT98's current parent is suspending;
record-progress neither applies there nor grants writer rights anywhere. Existing
accepted Blueprint requires sole fact writers and current fencing but does not
define this allocation producer/selector. An independent read-only audit agrees.
Another Contract receipt cannot close that architecture gap.

## Scope and invariants

Create standalone veronica-blueprint-kernel-v1-revision-0028 as an explicitly
unaccepted candidate, with all fifteen canonical members local, all existing
fifty-six effective ADR payloads byte-preserved, and two new local ADRs:
ADR-BP01-010-R1 and ADR-BP04-010-R1. No AcceptanceRecord, trusted tuple, automatic
current pointer or downstream lock changes. BP01 details a single-use governed
Workspace merge writer assignment; BP04 details its authoritative bounded Lease
selection and fencing interface. Context Authority remains the sole Workspace
fact writer; Execution Authority remains the WorkOrder/Run owner; Resource
Lifecycle Authority alone writes Lease lifecycle. These are distinct from the
authenticated submitting holder and actual enforcement endpoint.

Define acyclic pending assignment -> BP04 allocation -> active assignment,
stable authority-selected resource-use key, exact intent/Run ownership/target
scope, current predicates, one-shot consumption atomic with merge/current slot,
idempotency and publication, explicit revocation/fencing races, orphan allocation
and unknown effects. No cross-owner atomic transaction or global-current claim.
Execution Authority serializes a fresh bounded one-use work admission against
the current Run/tree and suspension; a read snapshot or record-progress cannot
issue it. BP04 separately serializes Lease-use admission against its current
decision. Admitted but unfinished work remains an explicit in-flight obligation;
physical fence acknowledgement and operation completion are separate facts.
The future Contract must prove the currentness/enforcement ordering obligations;
supplied journals, equal fields, process identity, TTL and cached permissions
cannot substitute. New detailed assignment remains Platform Governance, not an
implicitly admitted Kernel Core fact. BP03 independent authorization remains.

Use prose positive/negative architecture cases for identity, authority,
eligibility, applicability, Kernel admission and maturity. They are semantic
review inputs, not an executable domain ConformanceSuite. Do not encode machine
Contract schemas or implement live write authority in this slice.

## Alternatives and validation

Reuse existing expected-current authority transactions, governed immutable
references, Outbox/Inbox convergence and BP04 generation/fencing. Storage CAS or
framework locks alone do not select a platform writer or replace cross-owner
authority. No framework/service/package is selected or introduced. Reuse the
existing standalone verifier/canonicalization and adversarial self-tests locally
in the new export; sharing an old-package import would violate standalone
resolution. The complete snapshot is required architecture packaging, not a
second Application runtime or historical compatibility wrapper.

Verify canonical member/ADR digests, exact inherited payload preservation and
fifty-eight effective decisions, selected identity/path, local links, source
whitelist, git diff --check and candidate git show --check. Run current and
candidate-only no-Git integrity/self-tests, explicit require-accepted failure for
the absent candidate record, and the unchanged accepted upstream tuple guard.
Inspect semantic cases and cross-member consistency personally and through two
uninvolved reviewers of the same exact candidate commit. Freeze nonreport bytes
before final validation/review; only the five closing reports may change after.
Record tested byte manifest/environment and actual exit status in owned scratch.
No Contract/runtime bytes change, so do not rerun the long native runtime suites
or describe prior runtime evidence as a fresh run. Broaden only on new evidence.

## Write boundary, stops and rollback

Whitelist: STATUS.md, plans/README.md, this plan, plans/CT114_REVIEW.md,
plans/contract_foundation/CT56_COMPOSITION_GAPS.md; the fifteen canonical members
and nonmember verify_revision.py under the new r28 package; owned untracked
plans/contract_foundation/.checks/ct114-20261022*/. No other writes. All prior
scratch, accepted packages, Contract/Application/modules, AGENTS, dependencies,
tools, configuration and credentials remain untouched.

Stop affected work on upstream drift, ambiguous fact owner, circular allocation,
implicit distributed transaction, physical-fencing/global-current claim without
a producer, authority supplied by configuration/hash, widening suspended Run
rights, acceptance/maturity promotion, scope drift, writer conflict, invalid
evidence or unclosed required finding. Update the plan before a material scope,
input or verification change. Preserve the reviewable diff. Rollback uses a new
explicit commit/indexed slice; no rewriting shared history or unrelated cleanup.

## Non-goals, deviations, remaining risks and successor

No live Workspace grant/merge enforcement, physical writer allocation producer,
authentication implementation, general long-lived writer/renewal/resume profile,
complete Lease/effects sets, checkpoint, confirm-suspend, full Run observation,
Contract or Application maturity. No historical private-format compatibility.

Scope selection changes the expected lower-layer direction: the reachable gap
requires a new upstream candidate before a Contract implementation can proceed.
This is an explicit finite architecture delivery, not a claim to have implemented
Workspace write allocation. Candidate acceptance remains an owner decision with
an exact record and external trusted tuple. Only after acceptance may a separately
indexed Contract producer/consumer slice lock that input. Physical enforcement,
all-boundary fencing and suspended-tree completion remain open thereafter.

## Validation and review results

Standalone candidate authoring is complete. Its selected Digest is
sha256:459a0a606f5578b01a1415e6fd2f25a9b9d0da086e48512b5f0bece10a436fba.
All fifteen canonical members and the portable verifier are local; fifty-six
inherited ADR payloads are byte-identical and fifty-eight effective declarations
verify. Current and candidate-only no-Git integrity/self-tests pass (four exit0);
both explicit accepted-consumption attempts reject the absent candidate record
as expected (two exit1). The unchanged r27 exact trusted tuple passes (exit0).
Source whitelist, local links, Python syntax, diff whitespace and unchanged
Contract/tool/accepted-package bytes pass. Eighteen architecture prose cases were
semantically reviewed; they were not executed as domain conformance. No long
native suite was rerun. Environment: isolated offline Python3.13.16 Darwin arm64,
stdlib only. Nonreport byte manifest/export and actual logs are retained in
owned untracked scratch. Independent authority/reliability and semantic reviews
of the same exact source candidate each report P1/P2/P3=0/0/0. Neither reviewer
participated in implementation, changed tracked content or reran the tests.
Principal checked their evidence against the full change and actual logs, with
no remaining required finding. Four unchanged members are raw-byte-identical;
five other members change only this package's revision self-identity, and the
remaining six carry the scoped content/metadata/ADR additions. The original
fifty-six ADR payloads remain identical. The reviewed source commit passes
git show --check. Only the five closing reports change after source freeze;
their path/link/whitespace and source-manifest checks complete repository
acceptance. Existing current/no-Git results remain valid because their sixteen
source files are unchanged; no repeated full test run is claimed. All delegated
writers/reviewers and validation processes have ended. Slice scope has zero
remaining items. CT115 governs formal acceptance separately; runtime production
and enforcement remain subsequent work. The two absent-record rejection results
above describe the candidate stage, not the current accepted package.
