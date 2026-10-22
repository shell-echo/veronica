# CT114 Workspace writer and write Lease candidate review

## Review boundary

The deliverable is an unaccepted standalone r28 Blueprint Candidate. The accepted
r27 architecture, its record/trusted tuple and all Contract/runtime locks stay
unchanged. The new package defines architectural allocation and consumption
obligations; no live write producer, authenticated physical endpoint or actual
fence is implemented. Passing repository review cannot confer Blueprint acceptance.

Principal owns all normative content and personally reviews the complete change.
A delegated writer owns only the portable verifier. Two uninvolved reviewers
will independently examine the same exact source candidate, including all changed
reports and the entire self-contained member/ADR closure. Exact execution commits
are supplied in task context, not made content authority here.

## Validation and independent findings

Candidate Digest:
sha256:459a0a606f5578b01a1415e6fd2f25a9b9d0da086e48512b5f0bece10a436fba.
Principal checked all new normative meaning and the complete r27/r28 delta,
including the verifier's unchanged strict protocol/adversarial checks, byte-level
preservation of fifty-six ADR payloads and absence of lower-layer changes.

Current and standalone candidate-only no-Git integrity/self-tests each pass;
both explicit accepted-consumption probes reject the absent record, and the
unchanged r27 exact trusted tuple passes. Seven command outcomes match their
expected status. Paths/links/syntax/digests and diff whitespace pass under isolated
Python3.13.16 stdlib. Eighteen prose architecture cases cover identity, authority,
eligibility, races, applicability, Kernel admission and maturity; they are review
inputs, not executed domain conformance. No Contract/native suite rerun or real
physical fencing test is claimed. Nonreport bytes are frozen for review.

Independent authority/reliability and semantics reviews of the same exact source
candidate, candidate git show --check and principal final acceptance are pending.

## Remaining boundary

An exact owner-issued AcceptanceRecord and package-external trusted tuple are
required before downstream consumption of r28. Separately indexed Contract work
must then implement and verify real assignment, current work/Lease-use admissions,
holder authentication and physical mutation/fence ordering. The current protective
denial remains the only implemented selected Workspace merge behavior. Full-tree
fencing, complete Lease/effects sets, checkpoint and suspension completion remain
open; no Application, Gate, Evidence or production maturity is asserted.
