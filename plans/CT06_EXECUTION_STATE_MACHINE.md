# CT06 execution-state machine candidate

## Status and authorization

`accepted / execution-state-slice-closed`. The owner requests autonomous completion,
including implementation, related checks, independent review/correction and local
commits. The r27 materialization reviews have both closed at 0/0/0; Contract writes may begin.
No push, PR, new dependency, install, network, service or feasibility rerun.
Execution baseline stays in task context.

## Scope

Encode accepted r27's closed WorkOrder/AgentRun matrices and execution portion of
F01.1/F01.2/F01.5 in an unissued partial Contract candidate. Deliver a deterministic
in-memory reference transition model, closed JSON request/oracle schema, explicit
trace fixtures and adversarial tests. This model applies immutable revisions to a
detached fixture tree; it is not an Application state store or workflow engine.

Cover all matrix operations, absent/current comparisons, A/B/C separation, immutable
criteria, one root, direct-child spawn/Handoff, ancestor restrictions, ownership
generations, suspension/checkpoint/one continuation, retained wait, terminal
precedence, unresolved cleanup/effects, exact replay and changed-payload conflict.
Successful model application constructs the complete transaction as one return
value; it never performs a real dispatch, cleanup, grant or publication.

External owner inputs are exact current fixture records, bound to the full request
Digest and named predicate role. The oracle explicitly asserts their outcomes;
the checker cannot authenticate them or derive BP03/BP04 decisions. Result flags
always distinguish fixture conformance from permission or Gate acceptance.

## Non-goals

No complete domain decision schemas, live authority/currentness, persistence,
distributed transaction/crash proof, public compatibility, Contract issuance,
Gate/Evidence, Application or production maturity. F01.3 Context Engineering,
F01.4 Workspace and client observation/migration internals remain separately scoped
work; this slice consumes their exact predicate/source-cut assertions only.
CT01-CT05 remain pinned to r26 and do not acquire r27 conformance implicitly.

## Applicable inputs

Root AGENTS, current STATUS/index, CT00 F01 inventory and encoding design, BP01
completion delivery. Sole architecture is the self-contained accepted r27 package:
`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027`.
Blueprint Digest: `sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`;
external authority `veronica-repository-owner`; record identity
`aa65ed48-1462-4711-990a-7f85ee1ee00a`; record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.

Consume member 02 completely and its BP01 ADRs, member 01 Admission/Execution and
transaction boundaries, member 04 admission/authorization/control, member 05
accounting non-ownership, member 08 reliability/fencing, member 11 encoding limits
and ADR-BP00-009-R1 / ADR-BP01-009-R1. Preserve source text as a checked catalog;
it is a projection, not new authority. Exact accepted verification binds all members.

Implementation-only reuse: admitted CPython 3.13.16 Darwin arm64/eight-package tree,
JSON Schema 2020-12, JCS, strict JSON and source-byte loaders. No old Blueprint check
is reused as r27 authority. Pins (SHA-256):

- r27 verifier: `1d9c73add8b8bdd207fada0c8f858d0e31414ba258c6f2db9d0329dfc3a43f30`.
- r27 member 02: `1893343d58601fdc66a100dc3d8beb964d259060938837bf49e5b9bbd9f20d26`.
- CT03 launcher (read-only source of the copied checked-loader algorithm): `c345ea04a1f02d1fd64823087c7336f1a5637c6c63866d044ee4bda726b81af9`.
- CT02 launcher (pre/post installed tree and nine archives): `075cb07ba7a0c36bc5437d3f1ea78e65485f3cc7717919242b18bf5b361673c4`.
- CT02 helper (strict JSON/environment utilities): `f88989b2d9451f07f8df53ecd31c89afec1b417c6e743635afd82a8c947ee228`.
- Tool lock: `2e1b18cbfcfaa0aadfb2850db4d1879db7af9ab500a8d7af7e4c5c6dab41e166`.

## Alternatives and encoding boundary

Reuse mature schema validation/JCS and the admitted isolation/bootstrap. A workflow
framework, runtime database or general rules engine cannot supply missing Veronica
authority and is unnecessary for finite pure transitions. Custom code implements
only the accepted domain predicates/model. Fixture IDs and predicate labels are
local oracle encoding, not issued fact families, permissions or platform registries.
Exact full-tree comparison is the fixture scheduling cut; it does not require a
runtime to compare unrelated facts beyond the matrix's own current/ancestor cuts.
Generation counters use lossless decimal strings; publication and audit are detached
model records. No wall-clock timeout or callback is accepted as terminal evidence.

## Exact ownership and write allowlist

One writer owns exactly these 12 files:

- plans/CT06_EXECUTION_STATE_MACHINE.md
- plans/contract_foundation/CT06_REVIEW.md
- STATUS.md
- plans/README.md
- spec/contract/candidates/execution_v1/README.md
- spec/contract/candidates/execution_v1/ENCODING.md
- spec/contract/candidates/execution_v1/catalog.json
- spec/contract/candidates/execution_v1/schemas/execution.schema.json
- spec/contract/candidates/execution_v1/fixtures/traces.json
- spec/contract/candidates/execution_v1/run.py
- spec/contract/candidates/execution_v1/validate_execution.py
- spec/contract/candidates/execution_v1/tests/test_execution_contract.py

Scratch only in exclusively created `plans/contract_foundation/.checks/ct06-*`
children; remove owned scratch. Preserve all Blueprint packages, prior Contract
candidates, tools, unrelated work and `.f4-research-capture-parent/`.

## Phases and validation

1. Close r27 delivery; lock sources and index this plan before Contract writes.
2. Implement schemas, source projection, reference transitions, traces and tests.
3. Run current/no-Git tests, commit candidate, obtain independent non-author semantic
   and security reviews, fix findings, record results and close locally.

Require git diff/show --check, exact changed paths, UTF-8/LF/final LF/local links,
syntax, accepted r27 and pre/post tool/source pins. Current/no-Git exports execute
the same fixtures and tests without historical Blueprint packages or Git. Exercise
each matrix operation and all forbidden edges; missing/stale/denied/unresolved,
wrong identity/Digest/lineage, replay/payload drift and stale compare; transaction
member closure, checkpoint/Handoff claims, cancellation/failure races and unknown
effects/cleanup. Check source catalog drift, strict JSON/schema closure, no network,
detached copies, preservation of upstream files and no runtime authority in outputs.
Run prior candidate regressions against their original r26 inputs once; they remain
separate evidence, not r27 tests. Static traces cannot prove real crash/atomicity.

## Stop conditions

Stop affected writes for input drift, missing authority, required review failure,
unapproved dependency/effect or scope change; update plan before changing scope.
Do not fill Blueprint gaps with fixture flags or claim unimplemented obligations.

## Rollback

Preserve existing work and issued inputs. Correct unissued candidate with explicit
new commits; never rewrite history. Remove only owned scratch.

## Deviation

F01 is separated at its actual authority boundary: this delivery implements the
now-complete execution state machine; Context/Workspace remain explicit work rather
than being counted as complete by source catalog coverage.

## Remaining risk

Fixture oracles assert lawful current evidence; they cannot prove authenticity,
live revocation, fencing, resource safety or transaction durability. Later complete
Contract composition must reconcile CT01-CT05's r26 pins. F01's other subdomains,
F02-F11, Contract packaging/conformance and Application remain open.

## Current validation

Corrected current and no-Git isolated runs pass seven traces / 54 transitions and
41 tests with only r27 architecture present. Initial 46/33 results exposed five
review findings and did not establish acceptance. CT01-CT05 regressions remain
unchanged at 78/32, 57/33, 55/28, 56/34 and 58/32 against r26. Owned scratch is
removed; scope/text/links/syntax/Git checks pass. Corrected independent security and semantic exact reviews each returned 0/0/0.
All five findings are closed, and this Repository slice is accepted with zero
remaining actions; its Contract artifacts remain unissued and partial.

## Review corrections

Initial exact review confirmed Digest-token trailing-newline acceptance, missing
cross-application immutable reference binding, and ambiguity between an inherited
cancellation restriction and a newly requested independent cancellation. Correct
these within the same unissued candidate and ownership scope: exact Digest/counter
shape; atomic consumed-reference identity/revision/Digest bindings; and explicit
causal cancellation-source references resolved against committed ancestor restrictions.
Repeat affected current/no-Git tests and independent exact review. Prior test/review
results do not cover these corrected bytes; no extra owner action is required.

The completed initial review counts were security 0/3/0 and semantics 0/2/0. The
five findings also require C audit source/decision/order binding and full per-row
negative coverage plus WorkOrder forbidden phases. These are corrections to the
already required scope, not additional implementation phases.

## Closeout and successor

Both final reviewers independently ran 54 trace transitions and 41 tests, confirmed
all five findings closed and found no new issues. The reviewed implementation is
committed; closeout changes only this plan, CT06_REVIEW, STATUS and the plan index.
No Blueprint, prior Contract candidate or tool input changed. Continue with a new
indexed F01 Context/Workspace slice: immutable authorized source cuts, provenance
and instruction precedence; explicit representation/capacity/loss and invalidation;
fork/merge/conflict and expected-current head handling; complete checkpoint payload
and governed client snapshot/event bindings. Use accepted r27 and its named BP02,
BP03 and BP04 inputs. These remaining meanings are not supplied by this model.
