# CT29 review and validation

`accepted / artifact-scan-slice-closed`. See [plan](../CT29_ARTIFACT_SCAN_AND_DIRECTED_CHAIN.md).
All three phases are complete; this slice has zero remaining items and no open finding.
The actual development checkout began clean; execution baseline and exact review
candidates were retained only in task context. Native Darwin arm64, isolated host
Python 3.9.6, the admitted runtime and accepted r27 preflight were verified.

## Delivery and independent review

CT29 implements the independent Artifact Scan Authority over real CT11 Artifact
identity/source validation. It verifies exact revision/creation chains, root raw
bytes and metadata, protected nested closure, rule/profile/engine inputs, coverage,
all incomplete region classes, findings/severity, attestation/revocation, current
upstream projections and non-cyclic directed consumption. It issues only
passed/failed/unresolved and never creates eligibility or operation authorization.

Exact older immutable Artifact revisions remain independently addressable when their
original source remains current. Equal bytes and changed outputs do not inherit a
scan decision. Supplied and remembered high-water prevent old-pointer/omission
rollback. Tests cover current-head CAS, historical replay, negative successors,
corruption, recovery, cross-Principal isolation and late failure after an actual
nested CT11 promotion, including full rollback and successful retry of that request.

Both non-implementing final exact-candidate reviews—security/reliability and
semantics—report **0 blocker / 0 major / 0 minor**. No correction round was needed.
Reviewers read the authoritative inputs, implementation and test assertions without
writing files. Main-session final combination verification covers the reviewed bytes.

## Final verification

- Current checkout: **38 tests and 38 scenarios passed**.
- No-Git export: **38 tests and 38 scenarios passed**, using the existing admitted
  external tool root; no environment or Git database was copied.
- Actual unchanged CT11 input: **37 regression tests passed**.
- All four final CT29 runners exited successfully. All scenario and non-grant checks
  passed. These finite fixtures do not execute a real scanner or governed action.
- **309 tracked runtime input files** matched source/export before and after runs.
  Exact source/schema/Blueprint/tool checks, the 12-path allowlist, non-symlink paths,
  JSON/Python syntax, local Markdown links and `git diff --check` passed.
- Owned temporary export was removed; all related commands/processes exited.
  Blueprint, existing CT11/CT22/CT27/CT28 inputs and tools/dependencies remain unchanged.

## Limits and next slice

Protected closure/evidence/scanner observations and fresh input completeness remain
finite trust premises. Content/interpretation and BP03R2 inputs are normalized
protected projections; there is no accepted CT11-to-CT22/CT27 mapping or actual
handling/authorization/dispatch adapter. This is an unissued partial Contract
candidate, not complete owner composition, scanner efficacy, durable concurrency,
platform Gate, Application or production maturity.

Next requires an independent F07.1 Publication and Inbox application plan under
accepted r27 member08 and ADR-BP04-001-R1. Local commits are authorized; no push is authorized.
