# 实施切片计划索引

只有本索引中的切片可以修改 Blueprint、Contract、Application 或 `modules/`。同一
ownership boundary 同时只允许一个 writer；read-only research 可以并行，但不得修改
deliverable 或 authority input。

BP00、BP00R1、BP00R2 与 BP00R3 均为 `accepted`。r5 recursive Candidate 与 r6 standalone
snapshot Candidate 均为 unaccepted immutable history。BP00R3 的 r7 repository-shaped
standalone snapshot 已完成 B1、D1-D4 与 required independent reviews；r7 是当前 selected
accepted Blueprint input。BP00R4 为 `in_progress`，用于先定义 future standalone successor
snapshot 的 BP00-owned authority；BP01 为 `blocked`，BP02-BP05 为 `planned`。

## 状态规则

- `planned`：scope、upstream input 或 validation 尚未就绪。
- `ready`：可 dispatch 的 input、ownership 和 validation 已完整。
- `in_progress`：authorized writer 已在 exact allowlist 内开始写入。
- `blocked`：stop condition 阻止受影响的 follow-on work。
- `accepted`：delivery、verification、必要 review 和 remaining risk 已记录；下游可
  消费其声明的 semantic output。
- `superseded`：已被索引计划替代，不得继续执行。

Git 只承担 Repository provenance。Commit、parent、review target 或 execution baseline
只属于 transient task context，不是 Blueprint identity、canonical Digest input、lifecycle
authority 或长期 ProjectControl fact。

## 当前切片

| ID | 状态 | 唯一交付责任 | 计划 | 当前依赖 |
|---|---|---|---|---|
| BP00 | `accepted` | 核心 architecture authority 与原始 acceptance boundary | [最小架构基线](BP00_MINIMUM_ARCHITECTURE_BASELINE.md) | accepted baseline package |
| BP00R1 | `accepted` | historical revision packaging/evolution | [Revision packaging and evolution](BP00R1_BLUEPRINT_REVISION_PACKAGING_AND_EVOLUTION.md) | retained historical revision |
| BP00R2 | `accepted` | 历史 accepted lifecycle-neutral Blueprint revision | [Accepted revision lifecycle consistency](BP00R2_ACCEPTED_REVISION_LIFECYCLE_CONSISTENCY.md) | retained revision-0004 package 与 external tuple |
| BP00R3 | `accepted` | standalone snapshot packaging、selection、integrity 与 acceptance closeout boundary | [独立 Blueprint 快照重规划](BP00R3_RECURSIVE_BLUEPRINT_REVISION_RESOLUTION.md) | accepted r7 package、revision-scoped record 与 package-external trusted tuple |
| BP00R4 | `in_progress` | successor standalone snapshot 的 issuance、canonicalization、package 与 verifier boundary | [通用独立后继快照协议](BP00R4_GENERIC_STANDALONE_SUCCESSOR_SNAPSHOT_PROTOCOL.md) | accepted r7；r8-r10 Candidates 均为 immutable unaccepted history，r10 review 为 `0 blocker / 1 major / 0 minor`；r11/ADR-008-R4 path-boundary correction proposal 继续使用 c14n-v2，B1 仅允许四个 Markdown canonical members，verifier implementation deferred；该 correction 需重新冻结并独立审查，B1 未授权 |
| BP01 | `blocked` | Agent execution、context、workspace、recovery 与 multi-agent semantics | [Agent execution and multi-agent](BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md) | accepted BP00R4、new reconciliation、independent readiness review、readiness transition、dispatch 与 new baseline |
| BP02 | `planned` | Extension、Provider、Module、model 与 Artifact lifecycle | [Extension and Provider model](BP02_EXTENSION_PROVIDER_MODULE_AND_MODEL.md) | BP01=`accepted` |
| BP03 | `planned` | Business、安全、tenancy、credential、usage 与 data governance | [Security and data governance](BP03_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md) | BP02=`accepted` |
| BP04 | `planned` | Control plane、reliability、recovery、capacity 与 operations | [Reliability and operations](BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md) | BP03=`accepted` |
| BP05 | `planned` | Witness、freeze input 与 later evaluation | [Witness and freeze acceptance](BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md) | BP04=`accepted` 与单独索引的 TF00 work |

## 执行规则

1. 写入前读取根 `AGENTS.md`、`STATUS.md`、本索引、active plan 与 plan 声明的输入。
2. 重新验证 branch、HEAD、worktree、index、untracked、worktree topology、lock state 和
   exact write boundary。只有 owner-authorized writer 开始时，才在 visible task context
   临时锁定 execution baseline。
3. 核对实际 changed paths、`git diff --check`、relevant tests/document checks 以及
   plan 的 protected inputs。
4. independent review 前必须 freeze candidate。reviewer 审查 exact immutable candidate，
   不得审查 mutable worktree；非零 verdict 一律 fail closed。
5. 不得把 candidate creation、review、acceptance、closeout、readiness、dispatch 与
   implementation 合并为同一阶段。

## 依赖拓扑

以下只表达 implementation order，不是 dispatch authorization 或 platform maturity
state machine：

```text
BP00 -> BP01 -> BP02 -> BP03 -> BP04
  -> future TF00 technology feasibility
  -> BP05
  -> Contract -> Application dependency lock -> Application implementation
```

BP00R4 is a required BP00-owned predecessor to the next BP01 reconciliation. Its
plan-only work does not dispatch BP01 or change the implementation order above.

future TF00 是单独索引的 non-authoritative feasibility slice，不形成 Gate/Evidence、
selection authority 或 maturity。Contract 编码 accepted Blueprint semantics；Application
消费 accepted Contract inputs；两者均不得反向定义 upstream authority boundary。
