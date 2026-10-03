# CT01 Identity and reference Contract candidate

## Status and dispatch boundary

`in_progress / phase-C-independent-review`. This is the concrete first implementation slice,
indexed from [plans/README.md](../README.md). CT00 is accepted after both independent
reviews reached `0 blocker / 0 major / 0 minor`. CT01 execution is owner-authorized.
Phase A is accepted with independent 0/0/0 review of its exact dependency closure;
phase B implementation and initial checks are complete; phase C independent review is pending. This is a phase boundary inside this plan, not permission to invent more
architecture, skip dependency admission or call a partially specified build ready.

The owner has authorized continuing the remaining work and local commits. Within
this scope, completing phase A and its required independent review permits phase B
without another owner confirmation. Push, PR, deployment and external publication
remain unauthorized. No unbounded platform implementation is hidden in this slice.

## Scope and non-goals

Produce a reviewable, runnable **partial Contract candidate** for the F00.1 canonical
identity and existing/planned reference distinction, using the design below. It
includes admitted local validation tools, strict encoding adapters, a schema/fixture
set, tests and exact source trace. A test report states only that bounded artifact
validation passed; it is not ContractArtifactGate, accepted ContractRevision,
Application readiness or Kernel freeze.

No domain lifecycle/authorization/accounting schemas, real identity issuance,
registry service, online fact/currentness resolver, production credentials, external
side effect, Application runtime, live Gate, Module or public compatibility promise.
No modification of accepted Blueprint packages, previous feasibility outputs or
unrelated `.f4-research-capture-parent/`. No package may be acquired or executed merely
because its name appears in this plan.

## Applicable inputs

- Root [AGENTS.md](../../AGENTS.md), [STATUS.md](../../STATUS.md), plan index and
  [CT00](../CT00_CONTRACT_FOUNDATION.md) with its completed independent review.
- [Authority inventory](AUTHORITY_INVENTORY.md), including all exact r26 source
  references and the explicit deferred groups; [encoding design](ENCODING_AND_VALIDATION.md).
- Sole accepted architecture: `veronica-blueprint-kernel-v1-revision-0026` at
  `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026`.
  Blueprint Digest `sha256:2130410c3377807a2641190bd106d968df31c6a1ad19efa87cc682cdfff91bc2`;
  authority `veronica-repository-owner`; record `a8edc184-1235-4ca3-b0c8-d7db8e53f2ad`;
  record Digest `sha256:e5c21c88b90275693570a47477cb40fa0614eeeabddd09223748da5a851ccde3`.
- F00.1 source rules in member 00 Identity spaces / Lineage, scope, and actor foundation;
  member 01 KernelAdmissionMatrix and writer exclusions; ADR-BP00-001-R2, 002-R2,
  003-R2 and 004-R2; member 11's encoding/authority boundary. The complete selected
  r26 package remains the meaning authority even for this limited subset.
- Exact standards: JSON Schema Draft 2020-12, RFC 8785, RFC 8949 restricted profile
  in the encoding design. Their implementation artifacts are phase-A outputs,
  now admitted by the phase-A record for bounded local use only.

Read any applicable child AGENTS before writing. Check branch/HEAD and the three
Git trees; lock an unchanged execution baseline in visible task context. Stop on
input drift and preserve unrelated user work. There is one writer for all paths
below; independent reviewers do not write them.

## Ownership and path allowlist

ProjectControl, writable from phase A:

- This plan's current execution, validation, deviation and risk sections.
- `plans/contract_foundation/TOOLCHAIN_ADMISSION.md` — exact selected candidates,
  comparison, metadata/source/license/security/supply-chain/upgrade/exit decision.
- `plans/contract_foundation/CT01_REVIEW.md` — current bounded findings and resolution.
- Only CT01 state/next-action text in `STATUS.md` and `plans/README.md`.

After successful phase-A review, phase B may create only:

- `tools/contract/setup.py` — stdlib-only reproducible implementation of the reviewed local setup safeguards.
- `tools/contract/requirements.lock` — exact full package/artifact hash closure.
- `tools/contract/README.md` — exact reviewed local setup and offline test commands.
- `tools/contract/.gitignore` — only task-local `.venv/`, `artifacts/` and `__pycache__/`.
- `spec/contract/candidates/identity_v1/README.md` — partial candidate scope and trace.
- `spec/contract/candidates/identity_v1/ENCODING.md` — exact local encoding and errors.
- `spec/contract/candidates/identity_v1/schemas/identity.schema.json`.
- `spec/contract/candidates/identity_v1/schemas/reference.schema.json`.
- `spec/contract/candidates/identity_v1/schemas/fixture.schema.json`.
- `spec/contract/candidates/identity_v1/fixtures/identity.json`.
- `spec/contract/candidates/identity_v1/fixtures/reference.json`.
- `spec/contract/candidates/identity_v1/fixtures/canonical_payload.json`.
- `spec/contract/candidates/identity_v1/validate.py` — strict adapters/pure predicates.
- `spec/contract/candidates/identity_v1/tests/test_identity_contract.py`.

Task-local reviewed runtime/artifacts may be installed only under `tools/contract/`
`.venv/` and `artifacts/` after phase A, never system/global. Temporary no-Git exports
may use exclusively created `plans/contract_foundation/.checks/` children; clean only
those owned children. Retain source acquisition identity/Digests in the admission
record, not package binaries in Git. No wildcard permission to edit the repository.
The candidate directory remains explicitly unissued and mutable under review; it
must never be selected as an accepted Contract by path alone.

## Phase A — tool and dependency admission

This phase is runnable as read-only official-source/metadata research plus a scoped
admission document; it requires no new interpreter or third-party package. Use the
existing shell/document tools, not a candidate's setup/build/import code.

1. Compare current maintained implementations of the selected standards. Prefer a
   small task-local Python stack for this offline validator, while explicitly
   comparing another mature language implementation if Python availability or
   security/support makes it unsuitable. Do not select an old unsupported package
   solely to fit the observed host Python 3.9.6.
2. Resolve one exact interpreter build/distribution and platform plus complete
   transitive package closure, markers/extras/build requirements, artifact URLs,
   SHA-256 values and source revisions. Source metadata retrieval is allowed;
   no package/source acquisition or execution before admission. If a build is needed,
   its toolchain is part of the closure; prefer an auditable compatible published
   artifact where available.
3. Record license and notice obligations from upstream artifacts/metadata, source
   ownership, supported Python/platform versions, current advisory evidence/date,
   provenance/signature verification where provided, known limitations, safe parser
   configuration, disabled network/schema retrieval, and upgrade/rollback/exit.
   An unavailable required review is unresolved, not a statement of safety.
4. Commit the exact proposed admission record for a reviewer who did not author it.
   Resolve findings inside this scope. Only a complete accepted admission permits
   acquisition/use. Record the actual decision and limitations; do not repurpose
   a Repository review as MinimumTestAdmissionDecision or ApplicationDependencyLockGate.

Exit: exact reviewed toolchain/closure recorded, no unresolved acquisition prerequisite.
If no eligible stack exists, stop B and name the concrete missing prerequisite;
CT00 remains a completed planning result. Do not invent a replacement serializer.

## Phase B — bounded machine candidate

Acquire only the reviewed artifacts into the task-local paths, verify hashes before
installation/use and use the exact admitted interpreter. Setup must neither fetch
undeclared dependencies nor change the system environment. Reproduce the lock in a
clean task-local environment; any resolver drift stops this phase.

Implement the restricted identity codec through the mature CBOR library, JCS through
an admitted implementation and shape validation through the admitted 2020-12 engine.
No network resolver, custom general-purpose parser or schema engine. Encode the
source-defined tuples only. Schema validation is followed by explicit NFC/scalar,
arity, full-byte-consumption, canonical re-encoding and known-owner/space checks.
The registry supplied to pure tests is finite and explicit; no production registry
or authority is created by fixture values.

Reference schemas have a closed existing-versus-planned discriminator. Existing
references bind a known typed identity/version and content Digest and must resolve
under an explicitly supplied type-specific test resolver. Planned targets require
expected absence and cannot carry a fabricated existing version/Digest. Do not add
a generic arbitrary-object resolver. Domain target alternatives beyond the bounded
fixture types require that domain's future slice; fixture-only types never enter a
platform namespace or imply that an unimplemented type is admissible.

Candidate README contains a bidirectional field/rule/fixture trace to F00.1 and its
exact source sections/ADRs, chosen internal consumer/tier, error-layer meanings and
all exclusions. The fixture schema distinguishes codec examples, shape cases and
semantic context cases so a syntactically valid unregistered tuple cannot be reported
as an admissible platform identity. Raw malformed bytes use explicit hex/raw text
fields rather than invalid JSON files silently skipped by a loader.

No full ContractManifest, issued Contract identity, AcceptanceRecord, GateResult,
EvidenceBundle or signed artifact is fabricated in this partial slice. The later
full Contract delivery must close all F00-F11 groups and provide its own typed
manifest/resolvers/compatibility and authority-bound Gate execution.

## Phase C — validation, independent review and closeout

After setup the planned commands, from repository root, are:

```sh
tools/contract/.venv/bin/python -B spec/contract/candidates/identity_v1/validate.py --self-test
tools/contract/.venv/bin/python -B -m unittest discover -s spec/contract/candidates/identity_v1/tests -p 'test_*.py'
git diff --check
```

These entrypoints do not exist before B and are not claimed executed by CT00. The
admitted interpreter record supplies their exact runtime. Success must cover:

- Standard/independently derived canonical vectors; UTF-8 byte lengths, NFC rejection,
  distinct tuple partitions, correct versioned arity, no trimming/folding.
- Non-shortest/indefinite CBOR, wrong component type, tag/map/byte-string, trailing
  object, invalid Unicode, oversize/depth handling; strict parser rejection without
  executing a tag hook or allocating unbounded content.
- JCS UTF-16 key order, escaping and numeric vectors within its supported domain;
  duplicate keys/non-finite values/large exact quantities cannot be silently coerced.
- Closed schema branches, extra/missing fields, unknown space/owner/type, mismatched
  identity/version/Digest, unresolved fact, planned-existing substitution and wrong
  context. No test promotes a fixture's namespace or grants authorization.
- Schema references entirely offline; full fixture enumeration/no silent skip;
  exact errors and absence of any external side effects.
- No-Git relocated export with declared candidate files, selected r26 package/trust
  inputs and the separately admitted local tool environment. Strict accepted r26
  consumption still passes; no historical package or filesystem discovery is used.
- Actual changed paths/UTF-8/LF/links, standard Git checks and exact-candidate review
  by a non-author of shared identity/encoding/security boundaries.

Review fixes stay inside this slice. Acceptance requires committed candidate,
verification, closed findings, deviations and risks, and honest limited state in
STATUS/index. A passed unit suite cannot be called a completed Contract layer.

## Subsequent coverage order, not additional authorized writes

After CT01, use the existing inventory to scope the next concrete slice before its
writes. The remaining dependency order is: lineage/actor/scope and common decision
references; execution/capability/security/data/accounting/reliability domain rules;
lifecycle/qualification and Witness/Gate/environment/evidence/freeze rules; then full
Contract closure, compatibility and applicable ContractArtifactGate preparation.
Cross-owner dependencies must resolve before positive cases are claimed. These are
coverage groups, not a promised count of implementation steps and not permission to
re-plan architecture. Keep the complete 13-Gate order and eight freeze predecessors
from the inventory; Application and production stages remain separately governed.

## Stop conditions

Unaccepted/drifted Blueprint or CT00 input; missing semantic owner/meaning; unsafe or
unreviewed dependency; unresolved necessary review; inability to validate exact
bytes without changing meaning; invented production identity/grant/type; scope/path
expansion; online resolver or external effect; incomplete current-state assertion;
or partial validation presented as platform maturity. Preserve a reviewable diff
and stop only the affected downstream phase. Update this plan first for any material
scope/input/validation change; old test results never cover new inputs implicitly.

## Rollback

Before issuance correct the explicitly unissued candidate in place under this plan.
Revert committed changes through a new explicit commit; never rewrite shared history.
Remove only exclusively created temporary/runtime paths under this plan if rollback
requires it, keeping reviewed locks and failure records. No accepted upstream bytes
or unrelated work may change. Future consumed/issued Contract identity requires its
own new revision rather than in-place repair.

## Validation record

Phase A is accepted after independent correction review reached 0/0/0. Nine exact
artifacts passed size/SHA verification; all wheels passed host-side RECORD checks and
installer --validate-record all. Actual venv is Python 3.13.16 with exactly the eight
admitted packages, no pip/setuptools; runtime notices retained. OpenSSL 3.5.9,
SQLite 3.53.1, Expat 2.8.5 and Unicode data 15.1.0 were observed.

Phase B produced the 3 schemas, 3 fixture files, strict adapters and setup/tests/docs.
Current and relocated no-Git runs pass all 78 declared cases and 32 unit tests;
strict accepted r26 consumption also passes in both. No accepted upstream bytes or
unrelated user work changed. Current document/path/lock checks pass. Phase C exact
candidate initial reviews found five distinct local implementation/document issues;
all are corrected and re-reviewed candidate checks pass, with independent correction
reviews still pending in [CT01 review](CT01_REVIEW.md).

## Deviation

Before B writes, the allowlist adds tools/contract/setup.py to make the already
reviewed setup safeguards reproducible. It introduces no dependency, authority or
external behavior beyond phase A; its code is included in phase-C security review.

Toolchain admission is an explicit phase because the current host interpreter and
candidate package names are not a reviewed dependency lock. No implementation was
silently tested on an assumed newer Python. This adds no Blueprint work or new Gate.

## Remaining risk

The flat parser guards and independent standard vectors are tested; native binary
provenance risk and independent cross-language platform conformance remain open. This first slice implements a small foundational subset; domain/state
machines, total obligation fixtures, full Contract packaging and Gate evidence remain
future work. No delivery estimate or remaining-step count for the entire product is
implied by this three-phase plan.
