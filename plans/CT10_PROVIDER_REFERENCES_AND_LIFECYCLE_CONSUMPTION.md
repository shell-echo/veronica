# CT10 Provider references and lifecycle consumption

## Status and authorization

`accepted / provider-references-lifecycle-consumption-slice-closed`.
All three phases are complete; this slice has zero remaining actions.
The owner authorized continuation, implementation,
verification, independent review/correction and local commits. The clean tracked
execution baseline is locked in task context. No push, PR, install, network,
service, feasibility rerun or external write is part of this slice.

## Scope

Implement F02.3: normalized Provider definition, external-service and immutable
binding references. A binding preserves exactly one definition/service, a finite
nonempty explicit set of exact Port/Profile surfaces, one scope and immutable
configuration references. Reuse CT09's actual identity/classification/scope and
checkpoint checks. Typed protected private observations cannot replace any native
reference or supply lifecycle permission.

Implement a finite consumption seam for a BP02-supplied lifecycle projection,
including exact subject/scope/purpose, source decision/current inputs, immutable
history and current-head checks. Its permit/refuse/unknown values are fixture
assertions about whether a lifecycle prerequisite holds, not new platform
activation states. Inspecting a reference creates no permission. New-use validation
requires the exact current positive lifecycle input and independently supplied
BP03 predicates. A composition operation consumes an actual CT09 resolution or
dispatch checkpoint with the same binding, target, scope, consumer, purpose and
lifecycle; it cannot issue or infer that checkpoint.

## Non-goals

No Provider configuration/activation issuance or durable lifecycle state machine
(F08.2), instance/process/SDK/Endpoint/secret payload, Module installation,
selection/routing, actual invocation/Lease/resource cleanup, public target,
Contract issuance/acceptance or Application. No new architecture or dependency.
Earlier candidates and accepted Blueprint bytes remain unchanged.

## Applicable inputs

Read AGENTS, STATUS, plan index, CT09 closeout and F02.3/F08 inventory boundaries.
Sole architecture is accepted r27:
`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027`;
Blueprint Digest `sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`;
authority `veronica-repository-owner`; record identity
`aa65ed48-1462-4711-990a-7f85ee1ee00a`; record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Member00 invariants/common identity rules; member03 Provider reference boundary;
ADR-BP02-004-R1 and the prior identity/classification/scope rules; member09 common
governed-decision and Provider configuration/activation ownership; member04 BP03
ownership. Full accepted-package verification runs at startup.

Pinned CT09 launcher, validator, Schema and fixture helpers retain their exact
bytes; CT09 then pins CT07/CT02/CT01 mechanics. The new candidate records those
content pins directly. Reuse admitted CPython 3.13.16 and eight packages offline.
No-Git validation retains only r27, the exact helper trees and admitted tools.

## Alternatives and implementation boundary

Reuse admitted JSON Schema, strict parsing, JCS, reference Digests, CT02 lineage
and CT09 conformance logic. A Provider SDK/session registry cannot establish BP02
identity or current governance and is unnecessary for this finite slice. Custom
code is limited to Provider-specific closed records, composition comparisons and
fixture validation; no policy engine, lifecycle issuer or protocol adapter is built.
The finite supplied cut and owner assertions are explicit test inputs, not issuer
authentication, real-world completeness or production freshness proofs.

## Ownership and exact write allowlist

One writer owns exactly twelve paths:

- plans/CT10_PROVIDER_REFERENCES_AND_LIFECYCLE_CONSUMPTION.md
- plans/contract_foundation/CT10_REVIEW.md
- STATUS.md
- plans/README.md
- spec/contract/candidates/provider_v1/README.md
- spec/contract/candidates/provider_v1/ENCODING.md
- spec/contract/candidates/provider_v1/catalog.json
- spec/contract/candidates/provider_v1/schemas/provider.schema.json
- spec/contract/candidates/provider_v1/fixtures/cases.json
- spec/contract/candidates/provider_v1/run.py
- spec/contract/candidates/provider_v1/validate_provider.py
- spec/contract/candidates/provider_v1/tests/test_provider_contract.py

Only owned scratch `plans/contract_foundation/.checks/ct10-*` may be created and
removed. Preserve `.f4-research-capture-parent/` and all earlier deliverables.
All interpreter launches use -I -S -B; do not modify admitted bytecode caches.

## Phases and validation

1. Index plan and lock ownership, source and encoding boundaries.
2. Implement normalized references, lifecycle-consumption seam and actual CT09
   checkpoint composition, with positive and adversarial fixtures.
3. Run isolated current/no-Git tests, CT09 regression, exact candidate commit,
   independent security/semantic review and in-scope corrections, then closeout.

Check exact paths, syntax, UTF-8/LF/final LF, local links and git diff/show --check.
Test wrong/private kinds, malformed or rebound IDs, duplicates/implicit sets,
missing/stale/classification/scope/configuration inputs, current lifecycle refusal
or unknown/revocation, conflicting history/current rollback, mismatched binding,
consumer/purpose/target/checkpoint, detached outputs, no authorization/dispatch/
resource/maturity grants, exact source drift and bounded resource rejection.
Keep the admitted 64 KiB primitive limit per segment and bound combined records
and total canonical segment bytes before domain parsing. A failure must not mutate
the supplied CT09 model or input envelopes. Do not repeat unaffected tests without
new changes or evidence that warrants it.

## Verification and review

Current isolated execution passes 6 scenarios and 43 tests, including actual CT09
resolution/dispatch consumption and rejection against a newer CT09 model head.
CT09 regression passes all 63 tests. No-Git execution also passes 6 scenarios and
43 tests with only r27 and the pinned helper/tool trees. Initial semantic review
found source-decision reuse across lifecycle projections.
A second semantic finding identified ignored conflicting current predicates.
The in-scope correction binds each exact source decision to one projection record
and enforces issuer/role/request-Digest uniqueness for selected current assertions
in both the Provider and nested CT09 consumption views. New judgments require a new
exact source. CT09 bytes stay unchanged; this is the CT10 composition precondition.
Correction verification passes. Final independent security and semantic reviews
each report 0 blocker / 0 major / 0 minor; both initial findings are closed.
Exact paths, syntax, text, local links, Git checks and owned scratch cleanup pass.
Earlier candidates, accepted Blueprint and admitted tool bytes remain unchanged.
Results are recorded in
[CT10 review](contract_foundation/CT10_REVIEW.md).

Next: index an independent F02.4 Artifact identity/revision, source lineage and
delivery-eligibility slice under r27 member03 and ADR-BP02-005-R1. Keep BP03 safety,
handling and authorization predicates and BP04 transport/receipt facts separately
owned; complete current assertion checks are prerequisites of later composition.

## Stop conditions

Stop affected successors for upstream drift, missing authority, failed required
review, unverifiable state or unapproved side effects. Update the plan before any
material scope/input/validation change. In-scope findings use new commits; never
rewrite prior history or invent BP03/BP04/F08 decisions.

## Rollback

Preserve reviewable diff and unrelated work. Revert consumed/committed changes only
through a new explicit commit. Remove only owned scratch.

## Deviation

None. Local fixture lifecycle projections are not new activation outcomes.

## Remaining risk

Synthetic owner/currentness inputs and in-memory CT09 checks do not prove live
trust, complete current views, activation, durable concurrency or dispatch. F02.4-
F02.6, F03-F11 (including F08.2), full owner composition/Contract acceptance and
Application remain further work.
