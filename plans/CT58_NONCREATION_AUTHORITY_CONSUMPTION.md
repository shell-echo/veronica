# CT58 Non-creation execution authority consumption

## Status and phases

`accepted / noncreation-authority-consumption-closed`. This independent plan was indexed before
Contract writes. Phase A locks the actual CT06/CT15/CT16 interfaces and the r27
operation-class matrix. Phase B implements and tests a finite owner composition.
Phase C validates the final combination in current/no-Git trees, obtains exact
candidate nonwriter security and semantic reviews, and closes the slice locally.
The owner authorizes implementation, verification, review and local commits; no push.

## Applicable authority and inputs

Sole architecture: accepted `veronica-blueprint-kernel-v1-revision-0027`, Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`, authority
`veronica-repository-owner`, record `aa65ed48-1462-4711-990a-7f85ee1ee00a`, record
Digest `sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Read member02 execution/control boundary, complete closed state/operation matrices,
serialization and A/B/C rules; member04 authorization contraction, Approval/control,
F2/F3/F5; member00 identity/lineage; member01 owner/transaction boundaries; member08
immutable/current discipline; member11 Contract encoding/authority. Effective
ADR-BP00-009-R1, ADR-BP01-002-R1/009-R1 and ADR-BP03-001-R1/002-R1 apply.
CT57 and the CT56 gap register identify this successor but create no domain rules.

Implementation inputs are the exact existing CT06 Machine, CT15 grant/authorization
model, CT16 approval/control/intervention model and their pinned transitive CT01/02,
CT07 and CT14 helpers. Preserve their original bytes and tests. Reuse the admitted
Darwin arm64 tool lock/runtime and exact accepted r27 verifier. No old fixture
Boolean becomes a new final authorization or an authenticated external service.

## Scope and ownership

Add an unissued `execution_authority_v1` candidate that actually consumes current
CT15/CT16 decisions before applying CT06 non-creation transitions:

- Spawn, activate, continue-wait, record-progress, Handoff and resume require exact
  current operation authorization, bound to actor/scope, purpose, target, complete
  execution request/current cut and applicable grant ancestry.
- Requested pause/cancellation, including new cancellation through record-drain,
  consume CT16 current control command/authority/sequence plus final authorization,
  or a current applicable reduction-only intervention with its real target/action.
- Protective suspension/stop and pure cessation/convergence keep their distinct
  BP01 authority; no fresh permission to continue work is invented. Handling,
  lawful evidence and other BP03/BP04 predicates remain required. No cleanup or
  other external effect follows merely from a successful state transition.
- Explicitly resolve the type mismatch between CT15 execution projections and
  CT06's complete state vocabulary, and stable grant topology versus immutable
  execution revisions. Do not relabel waiting/suspended as running or accept an
  old projection as current. Validate actual CT06 state and every source binding.
- Preserve exact historical replay as historical disposition only, rejection and
  expected-current atomicity, current negative knowledge, control sequence claims,
  revoked/unknown authority rejection, and already consumed Approval uses after
  downstream execution failure. BP03 issuance and BP01 application stay separate.

Main owns architecture, implementation, integration and final acceptance. A scoped
implementation_agent owns only `tests/test_adversarial.py` after CT16 investigation.
Two independent
nonwriter reviewers inspect the exact committed candidate; no subdelegation.

## Alternatives and non-goals

Reuse existing JSON Schema/JCS, owner models, unittest and checked offline loaders.
Mutating original candidates would invalidate pinned downstream consumers. A new
IAM/workflow engine or database would neither define missing Veronica authority
nor prove durable transactions. A small explicitly versioned domain adapter is
appropriate; its exact derived schema and reference mapping must be documented.

No Blueprint edits, live IAM/approver authentication, Credential material release,
real dispatch, transport/fencing/cleanup, durable backend, dependency install,
network or feasibility rerun. CT17 remains required only for material release;
Credential-required operations fail closed here. Data/safety/accounting/capability
owner predicates remain explicit protected inputs until their separately planned
joins. No full F01, all-domain conformance, ContractArtifactGate, Application or
production acceptance is claimed.

## Write allowlist

`plans/CT58_NONCREATION_AUTHORITY_CONSUMPTION.md`, `plans/README.md`, `STATUS.md`,
`plans/contract_foundation/CT56_COMPOSITION_GAPS.md`,
`plans/contract_foundation/CT58_REVIEW.md`,
`spec/contract/candidates/execution_authority_v1/`, and exclusively task-owned
`plans/contract_foundation/.checks/ct58-*`. Main is sole writer unless a later
explicit file-ownership assignment is recorded in task context. No other files.

## Verification

First exercise the risky current-authorization/actual-transition chain and its
revocation/failed-application cases. Cover each non-creation operation class,
waiting/resume and child topology, actor/scope/target/payload/current substitution,
grant/policy/control/intervention revocation, sequence/replay/conflict, ancestor
restriction, failed CAS/publication, unknown evidence, recovery and detached outputs.
Verify Approval consumption survives execution failure; protective/cessation paths
work without new business authorization but not without lawful required evidence.
Test unsupported action/mode and all resource/path/offline boundaries.

Run current/no-Git fixtures and tests on identical final runtime bytes; retain CT06,
CT15, CT16 and affected creation regression evidence. Verify original source/tool
bytes, actual paths, allowlist, local links and `git diff --check`. Manual Python
always uses `-I -S -B`. Independent security/reliability and semantic reviewers must
close material findings on the exact candidate. Do not sum component test counts
into full Contract acceptance.

## Stops, rollback, deviations and remaining risks

Stop affected writes for source/tool drift, unresolved architecture meaning,
unverifiable current authority, failed admission/platform checks, unclosed review,
or unapproved effects. Update this plan before material scope/input/validation
changes. Preserve reviewable work; correct committed changes with explicit new
commits, never reset or rewrite. Remove only owned scratch.

The adapter preserves immutable grant topology anchors and independently resolves
their current BP01 projection, whose exact source must equal the owned CT06 current
ref and actual phase. It never treats an anchor as current. Requested operation
and command retain CT15/16 exact anchor equality; their target/payload also bind the
complete CT06 request, including expected current, phase results and peer target.
The initial replayed CT06 journal is a protected already-committed BP01 input,
validated by CT06 but not retroactively claimed as CT58-authorized. Every new
transition must enter the guarded consumer. Its source journal is fixed for a model;
recovery replays the complete mixed owner/application journal, not caller heads.
BP03 issuance remains a separate event. CT16's BP01 command-consumption seam is
staged with CT06 application; failed application retains no new control sequence.
Observed adverse input knowledge survives rejection, while committed Approval use
is never rolled back. This serial oracle is not a distributed owner transaction.
Protected source provenance/currentness and serial in-memory models do not prove
real authentication, distributed atomicity or durable recovery. All other CT56
gaps and the independent Application maturity remain outside this slice.

## Delivered result and successor

All three phases are complete; this slice has **0 remaining delivery actions**.
Current/no-Git runs each pass 30 tests and 17 core scenario methods (the core
assertions are included in the test suite, not additive). Original CT06/15/16/14
regressions pass 41/61/53/51 tests. All 540 prior source/tool files are unchanged;
the 549-file runtime/source set and complete 1,493-file no-Git export match
before/after verification. Actual paths, local links and `git diff --check` pass.
Two initial Major and two Minor findings, plus main's related replay findings,
are closed with reproduced negative tests and corrected positive validation.
Final independent security/reliability and semantic reviews each report 0/0/0;
see [review evidence](contract_foundation/CT58_REVIEW.md). All delegated work and
commands have stopped. The delivery is locally committed; no push is authorized.

No scope or authority expansion was needed. The explicit derived projection
schema and historical replay corrections are the documented adapter decisions.
Next priority is CT08 Conversation/Memory consumption of current CT23 privacy and
CT24 retention/lifecycle decisions, including adverse-input failure/recovery.
It requires its own indexed plan; the remaining CT56 owner joins, all-domain
conformance, complete Contract and Application remain open.
