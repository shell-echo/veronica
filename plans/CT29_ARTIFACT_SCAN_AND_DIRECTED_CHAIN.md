# CT29 Artifact scan and directed consumption boundary

## Status and phases

`accepted / artifact-scan-slice-closed`. This independent slice implements the finite F06.4
scan predicate and directed non-cyclic consumption boundary. The clean execution
baseline is retained only in task context. Implementation, tests, necessary reviews
and local commits are authorized; push is not authorized.

1. Lock authority, compare reuse and index this plan (complete).
2. Implement scan owner and actual CT11 identity/source adapter (complete).
3. Validate final current/no-Git combinations, independently review and close (complete).

All three phases are complete. This slice has zero remaining items.

## Authority and ownership

Sole architecture input is accepted `veronica-blueprint-kernel-v1-revision-0027`,
Digest `sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Read member07 scope/common current-head discipline, Artifact scan, directed chain,
ownership and F5-F8; ADR-BP03R3-004-R1. Read member03 Artifact identity/lifecycle and
ADR-BP02-005-R1. Reuse member00 identity, member04 authorization, member06 handling
and member08 delivery boundaries through byte-pinned CT11 source inputs. CT11 is
executable input, not architecture authority.

Artifact Scan Authority alone issues passed/failed/unresolved. BP02 alone owns
Artifact identity, promotion, transformation completion and delivery eligibility.
Content/Interpretation Safety and BP03R2 prerequisite meanings remain separate.
Data Handling and final authorization are downstream; BP04 owns real scanning
attempts, resource enforcement, timeout/retry/cleanup and physical delivery.

## Scope, reuse and finite profile

Reuse admitted JSON Schema/JCS, CT02 typed lineage and actual CT11 Model(history),
Database, continuity and source_for to verify an exact owned ArtifactRevision and
its source bytes, Digest/length, original creator and lineage. Validate owned
Artifact/revision/creation payloads and complete version chains; do not manufacture
eligibility or delivery.check requests as identity proofs. Exact older immutable
Artifact versions remain independently addressable when their source is still
current; a successor output cannot inherit their scan decision.

Generic scanner engines, rule formats and policy engines may provide observations,
but cannot replace these owner namespaces, exact CT11 identities, current-head CAS
or later eligibility/authorization. No new engine or dependency is selected. Reuse
the existing local encoding/launcher mechanics; custom code is limited to the
missing finite scan authority and typed adapter.

A protected same-Principal context binds exact ArtifactRevision, scan action,
purpose, destination, interpretation mode and five requested scopes. A protected
rooted closure contains at most 16 exact root/archive/embedded/referenced regions;
root bytes and known source metadata match CT11. Protected observed representation
may fill an unknown source observation without rewriting BP02 metadata. Policy
explicitly covers representation pairs, rule-set/profile, engine inputs, protected
scanner identity/version, scopes, allowed finding severities and required inputs.
Evidence binds those exact inputs, closure revision/Digest, complete canonical
coverage, findings/severity, every incomplete region, attestation/revocation and
lifetime. Exit status and Provider claims never replace evidence.

Content/interpretation and classification/privacy/lifecycle/export inputs are
protected normalized current projections. CT22/27 have no accepted exact Artifact
mapping; equal raw bytes versus BP01 source-unit Digests cannot establish it. This
slice does not claim actual CT22/27 current consumption. The graph must be acyclic
and cannot consume a scan decision being produced or downstream handling,
authorization, attempt, completion, eligibility or delivery. Fresh scan consumption
returns only a predicate; a real scan action still requires its own actual current
DataHandling and final authorization before dispatch. No executor adapter is exposed.

## Non-goals

No real scan, parser, archive extraction, malware signature verification, network,
file acquisition, engine efficacy, promotion from scan outcome, eligibility writer,
real handling/authorization dispatch, complete upstream-owner composition, physical
delivery, cross-Principal access, durable/concurrent store, new dependency, Blueprint
change, feasibility rerun, complete Contract, Application or maturity grant.

## Paths and ownership

Main owns architecture, core/schema/launcher/catalog/docs and final integration.
A delegated writer may own only tests/fixtures after an explicit interface handoff.
Reviewers are read-only, do not spawn agents and receive an exact committed candidate.
All manual Python uses -I -S -B and the admitted runtime.

- STATUS.md
- plans/README.md
- plans/CT29_ARTIFACT_SCAN_AND_DIRECTED_CHAIN.md
- plans/contract_foundation/CT29_REVIEW.md
- spec/contract/candidates/artifact_scan_v1/README.md
- spec/contract/candidates/artifact_scan_v1/ENCODING.md
- spec/contract/candidates/artifact_scan_v1/catalog.json
- spec/contract/candidates/artifact_scan_v1/run.py
- spec/contract/candidates/artifact_scan_v1/validate_artifact_scan.py
- spec/contract/candidates/artifact_scan_v1/schemas/artifact_scan.schema.json
- spec/contract/candidates/artifact_scan_v1/tests/test_artifact_scan_contract.py
- spec/contract/candidates/artifact_scan_v1/fixtures/cases.json

Owned temporary generators/exports: plans/contract_foundation/.checks/ct29-* only.
All prior slices, Blueprint, tools and dependencies remain unchanged.

## Validation and stopping

Cover actual CT11 source/version integrity, equal-byte distinct identity, old version
versus transformed output, exact representation/rule/profile/engine/closure/evidence
bindings, unknown formats, all incomplete region classes, findings and severity,
attestation rebind/revocation, canonical unique sets, complete rooted closure,
cycles and forbidden downstream edges before domain gaps, actor/lineage isolation,
current-head/CAS/replay/expiry/high-water, corruption, recovery and failure atomicity.
Run current/no-Git tests and fixtures, unchanged CT11 regression, schema/source/tool
preflight, actual path/link/allowlist checks and git diff --check. Non-implementing
security/reliability and semantic reviews inspect final exact bytes after writers stop.

Authority gaps, input drift, unclosed findings, unsafe effects, invalid evidence or
material scope/validation changes stop affected work. Update this plan before
continuing changed scope. Preserve reviewable diff. Rollback uses explicit new
commits, not reset or rewritten shared history.

## Deviations and remaining risks

No deviation or open finding. Final current/no-Git combinations each passed 38 tests
and 38 scenarios; unchanged CT11 passed 37 regression tests. All 309 tracked runtime
input files matched source/export before and after execution. Path, pin, schema,
local-link and diff checks passed; owned exports were removed and all related
commands exited. Non-implementing security/reliability and semantic reviews of the
exact candidate both report 0 blocker / 0 major / 0 minor. See the
[review record](contract_foundation/CT29_REVIEW.md).

Protected closure/evidence/projections and complete fresh input cuts remain finite
trust premises. No real scanner efficacy, authenticated remote heads, durable
transactions, full Contract or Application follows from fixture conformance.

## Successor

Next requires an independent F07.1 Publication and Inbox application plan, locking
accepted r27 member08 and ADR-BP04-001-R1. Preserve source/consumer semantic owners,
immutable Outbox and separate attempts/receipts, final consumer transaction and
watermark boundaries, scoped ordering, data handling and final authorization.
No reliability implementation or higher maturity is accepted by this closeout.
