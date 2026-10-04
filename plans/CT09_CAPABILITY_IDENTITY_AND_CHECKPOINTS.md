# CT09 Capability identity, scope binding and checkpoints

## Status and authorization

`accepted / capability-identity-checkpoints-slice-closed`. All three phases are
complete; this slice has zero remaining actions. The owner authorized implementation,
verification, independent review/correction and local commits. The unchanged
execution baseline is recorded in task context. No push, PR, installation,
network, service, experiment or external write is authorized by this slice.

## Scope

Implement F02.1/F02.2 under accepted r27: exact PortId/PortRevision/Profile compound
identity, governed namespace allocation assertions, deterministic explicit ProfileSet
encoding, explicit compatible evolution, nongrant classifications, exact scope
bindings and three distinct checkpoint records. Implement finite expected-current
checkpoint issuance/replay and fresh consumption with positive, denied and unresolved
fixture inputs. Direct/headless/cached access gets no exemption. Actual BP03/BP04
inputs remain exact references plus explicit owner fixture assertions.

Use the pinned CT02 scope/lineage validator rather than redefine its closed union.
Bind the complete finite lineage snapshot by Digest. Native scope projections retain
ownership, visibility and activation-target references and never grant eligibility.
Checkpoint contexts have stage-specific fields. Resolution may consume discovery or
be directly addressed; dispatch consumes a distinct current resolution and exact
operation authorization, budget/capacity, lease/fencing and side-effect policy.
No prior checkpoint substitutes for another. Successful output remains an unissued
fixture result with no operation, attempt, completion or maturity grant.

## Non-goals

No namespace registry service, new global namespace allocation or public target.
No F02 Provider/Artifact/Transformation/Skill payload lifecycle, F08 activation,
qualification, real policy/authentication, production dispatch, durable CAS, full
Contract issuance/acceptance or Application. Earlier candidates and r27 are immutable.

## Applicable inputs

Root AGENTS, STATUS, plan index, CT08 closeout and CT00 encoding/inventory as planning
guidance. Sole architecture: accepted
`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027`;
Blueprint Digest `sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`;
authority `veronica-repository-owner`; acceptance identity
`aa65ed48-1462-4711-990a-7f85ee1ee00a`; record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Member00 identity/scope/checkpoint rules; member03 through lifecycle checkpoints;
ADR-BP02-001/002/003-R1; member04 sole authorization ownership; member09 disposition
of namespace storage/ProfileSet serialization and explicit zero public targets.
The launcher verifies the complete accepted package before execution.

Reuse CT08 launcher content (`29ecd622474552a48047cec5401f4528d37f45ec2e671d3884571a3e27a4794e`),
CT07 record/closure primitives (`62d09c7d2d069e0465e505e9462b8e0c1786ed335c6b7daa306e0024cd4bdaf0`),
CT02 helper (`f88989b2d9451f07f8df53ecd31c89afec1b417c6e743635afd82a8c947ee228`),
its exact schemas and transitive CT01 strict JSON/JCS. Candidate source lists the
schema/source file pins. These are implementation inputs, not new architecture.
Admitted CPython3.13.16 and eight packages remain unchanged; no dependency acquisition.

## Alternatives and encoding

Reuse existing admitted JSON Schema/JCS/strict parsing and CT02 lineage semantics.
An SDK, registry database or policy framework cannot supply governed identity,
compatibility or current owner decisions. No such runtime is necessary for finite
conformance. Custom code is limited to domain records, exact comparisons and a
checkpoint model; no serializer, general policy engine or live registry is invented.
Opaque native IDs bind the same canonical tuple principles; finite registry inputs
assert allocation rather than registering real capabilities. ProfileSet is sorted by
canonical compound bytes, with no wildcard/implicit members or order-derived grant.

## Ownership and exact write allowlist

One writer owns twelve files:

- plans/CT09_CAPABILITY_IDENTITY_AND_CHECKPOINTS.md
- plans/contract_foundation/CT09_REVIEW.md
- STATUS.md
- plans/README.md
- spec/contract/candidates/capability_v1/README.md
- spec/contract/candidates/capability_v1/ENCODING.md
- spec/contract/candidates/capability_v1/catalog.json
- spec/contract/candidates/capability_v1/schemas/capability.schema.json
- spec/contract/candidates/capability_v1/fixtures/cases.json
- spec/contract/candidates/capability_v1/run.py
- spec/contract/candidates/capability_v1/validate_capability.py
- spec/contract/candidates/capability_v1/tests/test_capability_contract.py

Owned transient exports: exclusively created `plans/contract_foundation/.checks/ct09-*`,
removed after checks. Preserve unrelated `.f4-research-capture-parent/`.

Validation repair exception: restore only the generated runtime caches
`tools/contract/artifacts/runtime/python/lib/python3.13/encodings/__pycache__/`
`__init__.cpython-313.pyc`, `aliases.cpython-313.pyc` and `utf_8.cpython-313.pyc`
to their exact bytes from the already locked local runtime archive. Read-only byte
comparison found only these three entries drifted. The archive SHA matches the
admitted lock; no tool source, lock, package, tracked input or version changes.
This restores the existing admission boundary rather than introducing a dependency.
The complete runtime/wheel verification must pass before further candidate tests.

## Phases and validation

1. Index scope, lock input/ownership and encoding boundary.
2. Implement records, issuer/checkpoint logic and adversarial fixtures.
3. Current/no-Git tests with bounded 128-record / 512 KiB aggregate envelopes
   and unchanged per-segment primitive limits, exact candidate commit, independent security/semantic
   reviews and in-scope corrections, then repository closeout.

Require Git diff/show --check, exact paths, UTF-8/LF/final LF, syntax and local links.
Exercise namespace collision/reservation/canonical identity, partial/stale/floating
Profile, duplicate/noncanonical set, exact compatibility direction, classification
nongrant, scope contraction/cross-lineage, independent checkpoints and every channel,
current owner inputs, denial/unknown, source drift, replay, one-head races, late
history/unsigned-row poisoning and detached output. No-Git export contains only r27
architecture plus pinned helpers and admitted tools. Run CT02 and CT08 regression;
repeat only where a correction makes it relevant.

## Verification and review

Current/no-Git execution passes 14 scenarios and 63 tests. CT02 regression passes 57
fixtures / 33 tests; CT08 passes 72 tests. Prior candidates and admitted inputs
remain unchanged. All initial and re-review findings are closed. Final independent
security and semantic reviews each returned 0 blocker / 0 major / 0 minor and
independently reran the isolated 14/63 checks. Exact path, syntax, text, local-link,
Git and scratch cleanup checks pass. Delivery is locally committed; no push.
See [review record](contract_foundation/CT09_REVIEW.md).

The next slice to index is F02.3: normalized Provider definition, external-service
and immutable binding references, with explicit lifecycle consumption. Consume
accepted r27 member03 and ADR-BP02-004-R1, and reuse CT09 exact Port/Profile/scope
checks without changing this closed candidate. Provider operational ownership stays
with BP04 and Credential/trust/data/authorization with BP03. Later F02 content and
other domain work remain separate from this closed slice.

## Stop conditions

Stop affected successors for authority gaps, drift, failed required review,
unapproved dependency/side effect or material scope change. Update this plan before
changing scope. Correct in-scope findings via new commits; do not rewrite history or
invent a BP03/BP04 owner result. Missing applicability never becomes permission.

## Rollback

Preserve reviewable work and unrelated files. Revert committed/consumed content only
with a new explicit commit; remove only owned scratch.

## Deviation

Generated interpreter caches required exact local archive-byte restoration during review.
The closed local oracle outcomes are fixture encodings, not new platform
lifecycle authority. Repository acceptance never constitutes Contract/platform Gate.

## Remaining risk

Synthetic currentness, namespace and owner inputs do not prove live issuance,
revocation, durable serialization or eligibility. F02.3-F02.6, F03-F11, complete owner
composition/conformance/Contract acceptance and Application remain further work.
