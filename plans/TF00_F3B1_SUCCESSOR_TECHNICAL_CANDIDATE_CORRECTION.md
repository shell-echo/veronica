# TF00 F3B1 successor technical candidate correction

## 状态

`accepted`。前一 technical candidate 已保存为 immutable local commit `c48cc61`，但独立
review 发现一个 schema 类型缺口和测试矩阵不完整；该 candidate 不接受且不得原位修复。
本 correction 已在独立 namespace 冻结为 immutable technical candidate，并完成独立
`0 blocker / 0 major / 0 minor` review。20 项 synthetic tests、pre-acquisition verifier、
4 文件内存编译、exact-tree/no-Git 检查和 318 个嵌套 scalar 变异均通过；technical-candidate
阶段未获取 artifact、访问网络、启动 service/worker/workflow 或生成 observation。
候选接受后，按已接受 dispatch 单独尝试了一次 actual acquisition gate；helper 在失败路径检测到
`global cache or package state changed` 并返回失败，未生成 observation。该 gate 已用尽，不能
retry 或据此推断 artifact、网络、系统或远端根因。

## Findings and objective

- `exit_code` 只做 `!= 0` 检查，JSON `false` 会因 Python 相等规则被误接受；correction 必须
  明确要求整数且拒绝 bool。
- 部分 malformed observation 可能抛 `AttributeError` 而非 `VerificationError`；correction
  必须在所有 observation 列表/对象/字段边界 fail closed。
- 前一 candidate 的测试没有覆盖计划冻结的 deadline/interrupt/partial-transfer、静态 digest
  drift、stale/pre-cleanup、observation-on-failure、无 observation cleanup 和 no-Git exact-tree；
  correction 必须补齐 synthetic matrix。

## Scope

Correction namespace 的 exact root 为 `feasibility/tf00/f3b1_successor_r2/`，technical
candidate allowlist 恰为以下 7 个静态路径；`RUNTIME_OBSERVATION.json` 在 review 阶段必须缺失：

- `feasibility/tf00/f3b1_successor_r2/README.md`
- `feasibility/tf00/f3b1_successor_r2/FAILURE_PHASE_CONTRACT.md`
- `feasibility/tf00/f3b1_successor_r2/RUNTIME_LOCK.md`
- `feasibility/tf00/f3b1_successor_r2/acquire_runtime.py`
- `feasibility/tf00/f3b1_successor_r2/verify_runtime_unit.py`
- `feasibility/tf00/f3b1_successor_r2/tests/test_acquire_runtime.py`
- `feasibility/tf00/f3b1_successor_r2/tests/test_verify_runtime_unit.py`

Correction must preserve the accepted artifact, version, host, redirect, security, deadline,
resource, cleanup, no-service and no-disposition boundaries. It uses distinct identity
`tf00-f3b1-successor-failure-phase-v2`; the rejected namespace is never rebound.

## Applicable inputs

The correction reads these inputs as protected, read-only context: root `AGENTS.md`, `STATUS.md`,
`plans/README.md`, this plan, `plans/TF00_F3B1_SUCCESSOR_TECHNICAL_DESIGN_DISPATCH.md`,
`plans/TF00_F3B1_SUCCESSOR_PROVENANCE_CONTRACT_READINESS.md`,
`plans/TF00_F3B1_F3B2_OBSERVABILITY_SUCCESSOR_READINESS.md`,
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`, the accepted r24/F1/F2/F3A/F3B1 inputs, and
legacy `feasibility/tf00/f3/` lock/helper/verifier/tests/observation. Commit `c48cc61` and the
first successor namespace are immutable rejected history, not correction authority.

## Required corrections

1. Keep the complete run/artifact/archive/runtime/dependency/cleanup phase graph and bounded
   redacted failure record from the rejected candidate.
2. Validate every observation root, list item and scalar type explicitly; `bool` is not an integer.
   Reject malformed objects with `VerificationError`, never an uncaught attribute/key exception.
3. Recompute and compare helper, contract, runtime-lock, verifier, both test, artifact-lock and
   observation self digests in one verification pass.
4. Add synthetic positive and negative tests for every published phase, redirect hop, phase
   skip/duplicate/unknown, every failure code, deadline/interrupt/partial transfer mapping,
   raw-error/secret/path/header/body redaction, each provenance digest mismatch, lock mismatch,
   stale/pre-cleanup observation, observation-on-failure, cleanup proof and no-Git exact-tree.

## Non-goals and stop conditions

- Do not modify `feasibility/tf00/f3b1_successor/`, legacy `feasibility/tf00/f3/`, accepted
  upstream inputs, or any runtime observation.
- Do not acquire artifacts, access network, create scratch, start a process/service, bind a socket,
  run T2/T3, retry F3B2, or form a disposition/report.
- Stop and preserve the candidate if an allowlist/protected input drifts, a test or verifier fails,
  a secret/raw error/path is persisted, or independent review is not `0 blocker / 0 major / 0 minor`.

## Ownership and gates

ProjectControl writer allowlist for this correction is this plan, `plans/README.md`, and `STATUS.md`.
The correction technical writer may modify only the seven namespace paths above. The technical
candidate must be frozen at an immutable commit and receive independent `0/0/0` review. That
review is separate from any future acquisition authorization and post-run observation closeout.

## Validation

- Confirm branch/HEAD, three trees, exact seven-path scope, rejected source immutability and no
  legacy diff before and after writing.
- Run all synthetic tests, in-memory Python compile, staged `git diff --check`, exact-tree/no-Git
  pre-acquisition verifier, and explicit absence checks for observation, scratch, listener and
  service/process side effects.
- Review the exact candidate commit, not a mutable worktree. The immutable candidate received
  independent `0 blocker / 0 major / 0 minor`; any future non-zero verdict remains rejected and
  requires another distinct successor.

## Rollback and remaining risk

Deviation: none. The correction stays within the inherited F3B1 boundaries and does not authorize
runtime execution or change any protected input.

The rejected `c48cc61` remains immutable and is not consumed. This correction is accepted only as a
technical candidate; it improves local observability and does not establish a timeout root cause,
support commitment, technology selection, Gate/Evidence, BP05 input or maturity conclusion. The
separate one-time acquisition gate was attempted and failed closed without an observation; F3B2
remains blocked and no retry, observation creation, or F3B2 successor consumption is permitted.
Any later change requires another indexed successor and explicit authorization.

## Actual acquisition gate outcome

The reviewed helper was executed once after the pre-acquisition gate. It exited with
`TF00 F3B1 acquisition failed: global cache or package state changed`; the helper did not start a
service, worker, workflow, or T2/T3, and `RUNTIME_OBSERVATION.json` remains absent. The repository
worktree, candidate namespace, and legacy paths remained unchanged after cleanup. The failure is a
bounded cleanup/global-state fact only; it is not evidence of a network, artifact, operating-system,
or remote cause. Per the stop condition, the acquisition gate is exhausted and F3B2 stays blocked.
