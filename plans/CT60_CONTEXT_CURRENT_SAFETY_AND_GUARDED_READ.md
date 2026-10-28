# CT60 Context current safety and guarded source reads

## Status and phases

`accepted / context-current-safety-consumption-closed`. The independently indexed plan preceded
Contract writes. Local implementation, verification, necessary independent review
and commits are authorized; push and external effects are not requested.

1. Lock actual interfaces, accepted authority and bounded mappings (complete).
2. Implement explicit guarded Context entry and adversarial fixtures (complete).
3. Verify current/no-Git copies, obtain exact-candidate nonwriter reviews and close
   findings with local commits (complete).

All three phases are complete; this slice has **0 remaining items**. The accepted
result remains an unissued finite candidate, not a complete Contract.

## Authority and applicable inputs

Sole architecture is accepted `veronica-blueprint-kernel-v1-revision-0027`, Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`, authority
`veronica-repository-owner`, acceptance record `aa65ed48-1462-4711-990a-7f85ee1ee00a`,
record Digest `sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Read member02 Context/Conversation/Context Engineering, member07 common current-head
discipline, content safety, interpretation, directed consumption and F1/F2/F6/F7/F8;
ADR-BP01-004-R1/005-R1 and ADR-BP03R3-001-R1/002-R1. Member00 lineage, member01
ownership, member06 privacy/lifecycle/handling, member08 immutable current/replay
and member11 encoding retain their boundaries. Actual CT07/08/26/27/59 plans,
models, schemas and fixtures are pinned implementation inputs. CT56 gaps identify
work but do not define authority. Original accepted candidates and tool bytes stay
unchanged; their entry points do not automatically acquire the new boundary.

## Scope and ownership

Add an unissued `context_guard_v1` finite same-Principal composition that explicitly
selects CT59 guarded reads before CT07 Context consumption and consumes actual
current CT26 ContentSafety and CT27 InterpretationSafety decisions. Cover
Conversation read and Memory retrieve/reuse/export as source reads into an exact
`model_consume` Context. Preserve exact source projection, provenance/units, actor,
scope, purpose, representation, declared role/precedence, target, destination,
intent, policy/evidence and owner references. Classification encodings differ:
CT59 classifies complete native source payloads; CT26 classifies projected unit
bytes. Validate both exact maps; equal bytes do not alias their facts.

The existing CT27 technical profile has one source mapping. This slice accepts
only a complete single-source projection and rejects multi-source Contexts; it
does not drop extra sources or broaden CT27. Other modes, non-read CT08 actions
and multi-source/per-copy composition remain explicit subsequent work.

Independent validated source observations must survive failed consumption and
recovery. Current owner revalidation precedes source release; cached historical
success never supplies fresh access. Context failure leaves staged owner receipts
and BP01 consumption uncommitted. Explicit source and safety bindings replace
only their managed predicate seams, preserving all remaining independent owners.
Current privacy/lifecycle at the read boundary must be tied to the same exact
source used by safety; normalized safety inputs cannot restore revoked access.

Main owns architecture, core implementation, integration, tests and acceptance.
An implementation agent may investigate read-only and own an explicitly delegated
fixture file. Two nonwriter reviewers inspect the same exact candidate. No recursive
delegation and no concurrent writers on shared files.

## Alternatives and non-goals

Reuse admitted JSON Schema/JCS, actual CT59/27/26/07 models, CT08 projection and
unittest. A context framework, policy engine or parser cannot provide the required
owner-current decision identities or projection mapping. A versioned adapter is
needed for those existing typed seams; no new library or generic policy engine.

No real model/parser/detector or content access, external export, physical resource
enforcement, durable distributed transaction, cross-Principal expansion, CT25
export/complete handling and final-authorization producer joins, CT30 publication,
CT34 recovery, new Blueprint, dependency/tool upgrade, feasibility call or service.
Protected role/target/capacity/quality, source authenticity/completeness and remaining
owner predicates stay visible. No full Contract, Gate, Application or production claim.

## Write allowlist

`plans/CT60_CONTEXT_CURRENT_SAFETY_AND_GUARDED_READ.md`, `plans/README.md`, `STATUS.md`,
`plans/contract_foundation/CT56_COMPOSITION_GAPS.md`,
`plans/contract_foundation/CT60_REVIEW.md`,
`spec/contract/candidates/context_guard_v1/` and exclusively owned scratch under
`plans/contract_foundation/.checks/ct60-*`. Preserve every other tracked file.

## Verification

First prove actual CT59 fresh read plus CT26/27 current consumption followed by
actual CT07 validation. Then test source/privacy/retention/safety/interpretation
withdrawal, unknown/expired/conflicting inputs, rollback after failure and recovery.
Cover all four source operations, exact source/projection/intent/mode/actor/scope/
purpose/representation/role/target/destination substitutions, duplicate or omitted
source coverage, old predicate and historical replay non-grants, invalid Context
atomicity, detached results, schema/resource and offline input checks.

Run current/no-Git tests and fixtures on identical reviewed bytes with admitted
tools; unchanged CT59/26/27/07 and CT08 composition regressions; input hashes,
actual paths, local links, syntax and `git diff --check`. Every manual Python start
uses `-I -S -B`. Final security/reliability and semantic nonwriter reviews must
close material findings; tests attest only this finite profile.

## Stops, rollback, deviations and remaining risks

Stop affected work for missing authority, unprovable mapping/currentness, source
or tool drift, invalid admission/evidence, unresolved required review or unapproved
effects. Update this plan before material scope/input/validation changes. Preserve
reviewable diff; committed correction/rollback uses explicit new commits, never
reset or history rewriting. Remove only task-owned scratch.

No deviation declared. Single-source/model-consume restriction, protected complete
original assertions, separate remaining owner predicates and serial finite recovery
are limitations, not broader maturity. Full Contract conformance, other owner joins
and Application remain open.

## Verification result and next priority

Current and no-Git copies each passed **29 tests and 15 core fixture methods**;
the fixture assertions overlap the tests and are not additive. All four commands
exited successfully. Unchanged CT59/26/27/07 and CT08 composition regressions passed
**38/27/29/78/29** tests. Admitted tools, accepted r27, input bytes, paths, syntax,
local links and Git whitespace checks passed. The 558 original runtime inputs
remain unchanged; 568 runtime files and 1,516 no-Git exported files matched before
and after execution. Final status-only updates do not change the reviewed runtime.

Independent security/reliability and semantic reviews of the exact implementation
each returned **P1/P2/P3 = 0/0/0**, with no open finding. See the
[review record](contract_foundation/CT60_REVIEW.md). Commands and delegated work
have ended; task-owned scratch is removed at closeout. Local commits only, no push.

The next priority is an independently planned CT30 current publication/incoming-cut
connection for execution and reconnect consumers. Multi-source/other-mode Contexts,
remaining handling/export/authorization joins, CT34 recovery mappings and the other
[composition gaps](contract_foundation/CT56_COMPOSITION_GAPS.md) remain open;
they are not a fixed number of remaining project steps.
