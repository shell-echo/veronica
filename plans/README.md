# 实施切片计划索引

只有本索引中的任务可以修改 Blueprint、Contract、Application 或 `modules/`。同一所有权边界只允许一个 writer；只读研究可以并行，但不能修改交付物或权威输入。

项目文档导航和职责见 [文档索引](../docs/README.md)。未来 Blueprint 与机器 Contract 的 canonical 根路径分别为 `spec/blueprint/` 与 `spec/contract/`。Application 是独立阶段和实现交付概念，仓库根作为未来实现 workspace，不绑定固定 `application/` 目录。

BP00、BP00R1 与 BP00R2 当前均为 `accepted`，BP00R3 B0 finding correction 为 `in_progress`，BP01 当前为 `blocked`，BP02-BP05 保持 `planned`。BP00R1 已以 `veronica-blueprint-kernel-v1-revision-0003` 解决原有 revision packaging/evolution correctness/authority blocker：B1 形成 `base_plus_delta` 规则、`ADR-BP00-006-R1` 与非权威 verifier，C 已完成，owner 已发行新的 revision-scoped package-external trusted tuple，D2 创建唯一 AcceptanceRecord，D3 独立复审达到 0 blocker / 0 major / 0 minor，D4 已完成低风险 Repository closeout 同步。该结果使精确 `revision-0003` 的 accepted consumption 成立，但其 canonical README、delta 与 ADR 保留 Candidate-only lifecycle 陈述，与现有 AcceptanceRecord 及 BP00 的 lifecycle-neutral rule 冲突。BP00R2 已完成：`revision-0004` 以 accepted revision-0002 为唯一 verified base，B1/C、D1 trusted tuple、D2 AcceptanceRecord、D3 独立 0/0/0 与 D4 closeout 均已闭合；其 Blueprint Digest 为 `sha256:bbba8e5c53218dec92c6cab1f6cc8e118eb1f34e286ee7fb402ea44901fa082b`，record identity/trusted record ID 为 `9c196bdc-b60a-4f29-8a6e-525b55c76348`，record Digest 为 `sha256:6acf40218c7ff10ac06a2551306c4a8ad2e9f474d2c286afa17d83f66c23b4f7`。E1 independent review 及环境恢复复核均为 0 blocker / 0 major / 0 minor，E2 已同步 BP01 `ready`，owner 随后完成独立 dispatch。BP01 pre-writer B0 发现 r4 未定义 successor 对 accepted `base_plus_delta` base 的 recursive resolution，因而停止 BP01 writer；该状态不撤销 readiness 或 dispatch 的历史事实，也不形成 Blueprint rollback。BP00R3 P0 original independent review 为 0 blocker / 2 major / 0 minor；finding correction 的独立 review 已达到 0 blocker / 0 major / 0 minor，P0 review gate 已满足。原 B0 architecture review 为 0 blocker / 3 major / 1 minor；当前 finding-correction candidate 已形成，等待对该 exact final tree 的 finding-focused independent rereview。它不构成 B1 授权、BlueprintRevision/ADR/canonicalization issuance、verifier/fixture、AcceptanceRecord 或 trusted tuple。Contract、Application、Module、TF00、Gate/Evidence 与后继成熟度均未开始。

当前 BP00R3 正在执行 B0 architecture finding correction：原 independent review 为 0 blocker / 3 major / 1 minor，correction 已锁定 metadata-v2 raw wire grammar、recursive origin/package-root mapping 与 independent historical-authority closure，等待对 exact final tree 的 finding-focused independent rereview。它不改变 r2 bootstrap、r3 exclusion、r4 non-direct-base、五条 future B1 path boundary 或 B1 单独授权要求；B1 review 闭合前禁止 B1。

## 状态规则

- `planned`：计划已索引，但上游输入、范围或验证尚未全部就绪。
- `ready`：适用权威输入、所有权边界和验证可执行，可以由仓库所有者派发。
- `in_progress`：写入已开始，只能修改计划白名单路径。
- `blocked`：命中停止条件；停止写入并记录原因、当前 diff、恢复条件和未证明风险。
- `accepted`：交付已提交，验证、必要审查、偏差和剩余风险已记录，可由后继计划按语义身份消费。
- `superseded`：已由新的索引计划替代，不得继续执行。

Scope、Non-goals、输入、验证或停止条件实质变化时必须停止并更新计划。状态变化可以和实际修改放在同一提交中，不要求维护 readiness、candidate 或 closeout 的长期提交链副本。

## 最小计划字段

每个计划至少包含：状态与阶段、Scope、Non-goals、适用权威输入、所有权边界、验证、证据、停止条件、Rollback、偏差和剩余风险。计划必须明确唯一 writer 边界、禁止路径、必要审查类型以及下游可消费的语义身份；不得把 Repository 记录当作平台 Gate/Evidence。

## 当前运行规则

1. 启动时读取根 `AGENTS.md`、`STATUS.md`、本索引、当前计划和计划列明的适用权威输入；核验当前 branch/HEAD、working/staged/untracked 与写边界。
2. 在实际 `ready -> in_progress` 时把未漂移的当前 HEAD 临时锁定为 execution baseline，只保存在可见任务上下文，不写入 tracked 文档。
3. 汇总 baseline 至当前 HEAD、working、staged 与 untracked 的实际路径，必须全部位于计划白名单；执行 `git diff --check`、cached 检查和变更相关测试/文档检查。
4. 形成 candidate 后核对 Parent、提交路径、累计路径和 `git show --check`。高风险或跨边界切片由未参与修改者审查精确 candidate Commit；低风险维护按计划记录自检。
5. 验证失败、输入漂移、无法归因变更、第二 writer、权威缺口或未关闭审查 finding 会停止后继写入。修复或回滚使用新的显式 Commit，不重写历史。

Git 只用于 Repository project management、history/provenance，且不作为内容输入。移除 `.git` 后，当前 tracked 内容仍必须自包含地表达项目含义、架构输入、当前状态、开放风险与后继计划。Blueprint 与 ADR 的下游消费依赖其自身 accepted Revision identity 与 canonical Digest；Contract、Application、Module 和平台 Gate 继续消费各自权威定义的 VCS-neutral 身份、Digest 与证据。Git Commit 不作为 subject identity、canonical Digest、必填验证输入或适用性判断。

## Blueprint 切片

BP00-BP05 依次形成 Blueprint Candidate。规范 BlueprintRevision 成员文本与 ADR Decision Revision 规范文本使用英文；翻译与本地化不属于当前六个切片。Blueprint 交付统一使用 `spec/blueprint/README.md` 作为唯一阅读入口，不创建职责重复的 `START_HERE.md`。

| ID | 状态 | 唯一交付责任 | 计划 | 上游语义依赖 |
|---|---|---|---|---|
| `BP00` | `accepted` | 项目权威、候选概念审计、Contract stability surface、Kernel admission、VCS-neutral identity/Digest 与 Technology Feasibility Track 边界 | [项目权威与稳定内核基线](BP00_MINIMUM_ARCHITECTURE_BASELINE.md) | accepted BlueprintRevision、五个 ADR Decision Revisions、AcceptanceRecord 与 0/0/0 closeout 验证已记录 |
| `BP00R1` | `accepted` | `revision-0003` packaging/evolution rule、`ADR-BP00-006-R1`、revision-scoped trusted tuple、AcceptanceRecord、D3 0/0/0 与 D4 closeout 已闭合 | [Blueprint revision packaging and evolution](BP00R1_BLUEPRINT_REVISION_PACKAGING_AND_EVOLUTION.md) | accepted BP00 package；accepted `revision-0003` identity/Digest、六项 ADR bindings、AcceptanceRecord 与 package-external trusted tuple |
| `BP00R2` | `accepted` | `revision-0004` 以 accepted revision-0002 为唯一 verified base；D1 trusted tuple、D2 AcceptanceRecord、D3 独立 0/0/0 与 D4 closeout 已闭合 | [Accepted revision lifecycle consistency](BP00R2_ACCEPTED_REVISION_LIFECYCLE_CONSISTENCY.md) | accepted revision-0004 identity/Digest、六项有序 ADR bindings、AcceptanceRecord 与 package-external trusted tuple；revision-0003 不得作为 inherited base；不得把 Git 或 ProjectControl 状态作为 lifecycle authority |
| `BP00R3` | `in_progress` | Recursive Blueprint revision-resolution authority：accepted `base_plus_delta` base、dependency closure、ordered effective member/ADR set、VCS-neutral recursive verification | [Recursive Blueprint revision resolution](BP00R3_RECURSIVE_BLUEPRINT_REVISION_RESOLUTION.md) | P0 review gate 已满足；original B0 review 为 0 blocker / 3 major / 1 minor。finding-correction candidate 待对 exact final tree finding-focused 独立只读 rereview；它不能授权 B1、发行 Blueprint/ADR/canonicalization artifact 或创建 canonical content；不得将 r4 直接用作 successor Candidate base |
| `BP01` | `blocked` | Agent 执行、Context Engineering、Workspace、Recovery 与多 Agent 语义 | [Agent 执行与多 Agent](BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md) | r4 lacks recursive successor-resolution authority; recovery requires accepted BP00R3, reconciliation candidate, independent 0/0/0 readiness review, owner blocked -> ready, separate dispatch, and a new writer baseline |
| `BP02` | `planned` | Extension、Provider、Module、Model 与 Artifact 生命周期 | [扩展与 Provider 模型](BP02_EXTENSION_PROVIDER_MODULE_AND_MODEL.md) | BP01=`accepted`；accepted 累计 BlueprintRevision 与适用 ADR identities/Digests |
| `BP03` | `planned` | Business、安全、多租户、Credential、用量与数据治理 | [安全与数据治理](BP03_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md) | BP02=`accepted`；accepted 累计 BlueprintRevision 与适用 ADR identities/Digests |
| `BP04` | `planned` | Control Plane、可靠性、恢复、容量与运维 | [可靠性与运维](BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md) | BP03=`accepted`；accepted 累计 BlueprintRevision 与适用 ADR identities/Digests |
| `BP05` | `planned` | Kernel obligation 分层 Witness、target PublicExtensionPort extension Witness、Kernel Freeze 输入与后继 Evaluation | [见证与冻结验收](BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md) | BP04=`accepted`；future TF00 适用报告完整；accepted 累计 BlueprintRevision 与适用 ADR identities/Digests |

后继切片不得重写已 accepted 上游事实；共享接口只消费上游身份、输出和明确待决点。发现责任冲突时停止，由当前计划记录 conflict 和唯一修订 owner，不由后继阶段猜测。

## 后继依赖拓扑

以下只表达实施依赖，不是当前可派发任务，也不规定平台 Gate 的正式状态机：

```text
BP00 -> BP01 -> BP02 -> BP03 -> BP04
  -> future TF00  non-authoritative technology feasibility
  -> BP05
  -> CT00  identity、conversation/workspace、admission、agent tree、control、event/evidence foundation
  -> CT01  capability/extension、provider/module package/config、offering 与 artifact foundation
  -> CT02  operational lifecycle、resolution/invocation、context/recovery、budget/usage/recording
  -> CT03  Contract authority/aggregation、witness resolution 与 typed maturity consistency
  -> AL00  ApplicationDependencyLock
  -> AP00  repository-root Application workspace 与语言原生实现布局
  -> Application baseline -> platform integration
  -> extension build/test admission/conformance/qualification
  -> reliability -> security -> compatibility evolution -> kernel freeze
  -> module admission / deployment qualification / post-freeze evaluation
  -> production readiness -> production approval
```

future TF00 不是当前索引中的可派发任务；未来任何写入前仍须另行索引包含完整字段的计划。它只在 BP04 accepted 后执行 BP04 形成的高风险假设验证，为 BP05 提供可否决候选的非权威 feasibility evidence；它不是平台 Gate/Evidence、Application、成熟度、选型锁或架构事实 owner。CT00-CT03 只能把 accepted Blueprint 授权的语义变成机器可执行 Contract，不得补写 Blueprint。AL00 只锁定 Application 输入；AP00 才决定语言原生源码目录和实现拓扑。Extension 的受限测试、兼容资格与正式 Module 运行治理不可互相替代。场景/产品 Evaluation 不属于 Kernel Freeze 的统一前置，其精确后继消费点由 BP05 ADR 决定。生产运行仍需要适用 Module、环境、运行资格、Production Readiness 和独立批准全部闭合。
