# r36 C2/C3 全域收口缺口总账与后续切片路线

本总账为 Repository 收口规划与实查盘点资产（非 Contract 规范或平台 Gate 结果），用于把当前工作从“逐个追加局部 C3 fixture”收敛到 [CONTRACT_CLOSEOUT.md](CONTRACT_CLOSEOUT.md) 定义的主干关键路径：
`C1 → C2 → C3/C4 → C5 → C6 → C7 → Application 依赖锁 → 组件基线 → 平台集成与首个业务闭环 → Kernel freeze 至生产就绪`。
[CT570 计划](../CT570_R36_C2_C3_CLOSEOUT_GAP_LEDGER.md) · [CT459 原文定位](R36_C2_SOURCE_LOCATION_AUDIT.md) · [R36 差异路由](R36_INPUT_DELTA.md)

---

## 一、实查基线总览（机器可核）

| 维度 | 实查数量 | 依据与当前状态 |
|---|---:|---|
| accepted r36 规范成员 | 15 | `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/`（`00`–`12`、`DECISIONS.md`、`README.md`），60 项有效 ADR（含 5 项 R1→R2 替换）。 |
| 原父义务登记 | 8,600 | 13 张原 obligations 表与 69 张原 C3 矩阵（164 encoded / 1,250 partial / 7,186 out）；原父全部 `open`，原案例全部 `not_executed`。 |
| r36 来源定位表 | 19 | `plans/contract_foundation/traceability/r36*_sources.csv`；覆盖 7,988 / 8,113 非空行，含 `direct_work_ids` 行 6,715 / 8,113。 |
| CT459 引文差集 / 无直接工作行 | 125 / 1,273 | 引文差集 125 行（`DECISIONS.md` 72、`member04` 28、`README.md` 13、`member02/03/09/10` 各 3）；已定位但无直接工作引用行 1,273 行（CT460–CT545 局部消化，尚未全量重算清零）。 |
| CT437 起有限 C2 专项切片 | 26 | CT438–CT545 共 26 个有限 C2 切片已接受，尚未完成 15 成员/60 ADR 全域双向收口。 |
| `spec/contract/source_inputs/` 目录 | 21 | 生产 `.py` 共 148 个（26,798 行）、测试 `.py` 共 150 个；其中 13 个生产模块各自实现 `BEGIN IMMEDIATE` 事务封装，**4 个目录使用 Python 3.10+ 注解语法**（与 3.9 不兼容）。 |
| `spec/contract/candidates/` 旧候选目录 | 110 | C1 已处置（55/46/7/2），留待 C4 选定唯一实现与归并迁移。 |

---

## 二、21 个 `source_inputs/` 模块实查盘点

| 目录 | 生产文件 | 生产行数 | 测试文件 | SQLite 写事务模块 | 需 Python 3.10+ | 对应主要语义族 |
|---|---:|---:|---:|---:|---|---|
| `approval_use_r36` | 11 | 2,289 | 10 | 1 | 是 | F03/F07（OAD/approval-use/派发准备） |
| `assessment_environment` | 2 | 568 | 9 | 0 | 否 | F10（旧 r29 环境接口候选） |
| `assessment_environment_r36` | 8 | 2,033 | 9 | 1 | 否 | F10（r36 环境声明/生命周期/受限测试） |
| `capability_grant` | 13 | 2,263 | 19 | 0 | 否 | F03（r30 两级 Grant 读与提案绑定） |
| `capacity_r36` | 3 | 501 | 1 | 0 | 否 | F07（容量准入组合） |
| `commissioning_mandate` | 4 | 374 | 3 | 0 | 否 | F00（初始委任/seed 静态内容） |
| `contract_subject_r36` | 25 | 5,828 | 26 | 3 | 否 | F10/F11（Contract/Gate/Baseline/Integration/Kernel Freeze 发布与消费） |
| `credential_r36` | 2 | 428 | 1 | 0 | 否 | F03（Credential 授权/使用组合） |
| `dispatch_r36` | 3 | 480 | 1 | 0 | 否 | F07（BP04 派发尝试与对账组合） |
| `evidence_trust_r36` | 7 | 1,061 | 7 | 1 | 否 | F10（Evidence Trust/内联/受保护解析/删节） |
| `memory_r36` | 10 | 890 | 9 | 1 | 是 | F01/F05（r36 Memory record/cut 事务与重验） |
| `oad_local_disposition` | 3 | 395 | 3 | 1 | 否 | F03（OAD 本地处置） |
| `operation_payload_binding` | 2 | 287 | 2 | 0 | 否 | F03/F05（payload/Handling 内容边） |
| `projection_classification_binding` | 3 | 484 | 2 | 0 | 否 | F05（DCD/投影分类内容边） |
| `provider_convergence_r36` | 3 | 390 | 1 | 0 | 否 | F07（Provider 回调/轮询收敛观察） |
| `provider_r36` | 20 | 2,165 | 19 | 1 | 是 | F02/F08（Provider 三原事实/配置/Binding/决策） |
| `scenario_exact_selection` | 2 | 315 | 2 | 0 | 否 | F09（Scenario 精确选择内容） |
| `service_account_mapping` | 2 | 314 | 1 | 1 | 否 | F00（服务账号映射本地存储） |
| `witness_branch_design` | 3 | 488 | 2 | 0 | 否 | F09（Witness 分支设计绑定） |
| `witness_scenario_r36` | 8 | 1,841 | 7 | 1 | 否 | F09（r36 Scenario 注册/读取/恢复） |
| `workspace_writer_r36` | 14 | 3,404 | 16 | 2 | 是 | F01/F06/F07（Workspace 合并/内容安全/Outbox/交付/结算） |
| **合计** | **148** | **26,798** | **150** | **13** | **4 目录** | — |

---

## 三、面向「首个可运行业务闭环 8 项验收靶子」的 C3 缺口总账

对照 [CONTRACT_CLOSEOUT.md](CONTRACT_CLOSEOUT.md#首个可运行闭环的固定功能靶子) 的 8 项固定验收靶子，逐项区分现有覆盖、真正阻塞 C4/C5 的 C3 缺口，以及归属 Application 实现的 U3 边界：

| 靶子 | 现有 `source_inputs/` 覆盖 | 阻塞 C4/C5 的 C3 必补缺口（高优先级） | 移交 Application 的 U3 实现边界 |
|---|---|---|---|
| **1. 商业 Grant + 同主体 WorkOrder/root Run 创建与跨主体拒绝** | `capability_grant`（r30 静态读/提案绑定）、`approval_use_r36`（OAD/allocation）。 | **缺口 G1（高危）**：缺少 r36 两级 Grant 发行/收缩本地事务与 BP01 `WorkOrder.create` / `root AgentRun.activate` 原子创建及跨 Tenant/Principal 隔离负例的 C3 机器关系。 | 真实身份认证服务、真实 BP03/BP01 持久服务与网络接口。 |
| **2. 受治理内部 Capability/Provider 有界操作 + OAD + Credential** | `approval_use_r36`、`provider_r36`、`credential_r36`、`dispatch_r36`、`provider_convergence_r36`、`capacity_r36`（局部覆盖度高）。 | **缺口 G2（中）**：缺少从 Provider Binding → OAD → Credential → Dispatch 的端到端同版本消费契约对齐（当前分散在 6 个独立目录且各自私有格式）。 | 真实 Provider 适配器、密钥/Credential 托管、无旁路网络隔离。 |
| **3. 受控 Context/History + 唯一 assignment + Lease-use + 受限 Workspace merge** | `workspace_writer_r36`、`memory_r36`（局部覆盖度高，已过 CT535–CT558 及 CT565/CT568 修复）。 | 无重大结构空白；剩余为 C4 归并统一格式与接入 F01 执行终态。 | 真实 Context/Workspace 存储引擎、物理端点 fencing 全集。 |
| **4. 实际结果 + Artifact 资格 + Run/WorkOrder outcome + 独立技术用量/账务** | 仅有旧 r29/r34 矩阵与候选（`spec/contract/source_inputs/` 中 F04 生产文件为 **0**）。 | **缺口 G3（高危）**：缺少 r36 **F01 Run/WorkOrder 终态与 Artifact 资格消费**，以及 **F04 技术用量（`member05`）记录、冲正、Budget 与 Settlement 独立写入**的 C3 机器关系。 | 真实计量采集管线、持久账本与防重复计费对账服务。 |
| **5. 各 owner 持久事实/唯一 claim/Outbox-Inbox 传播与客户端观察重建** | `workspace_writer_r36`（Outbox/Inbox）、`contract_subject_r36`（CT569 BP05→BP04→BP02 传播）。 | **缺口 G4（中）**：缺少客户端 API/CLI 只读观察重建投影（读授权、watermark 一致性、禁止投影反写权威事实）的统一 C3 规范边。 | 真实持久化引擎、耐久消息传输与客户端 API/CLI 服务。 |
| **6. 进程中断重启 + 幂等防二次 effect + 未知副作用保持 unknown** | 多个 store 已覆盖单库重启恢复与 `not_dispatched`/unknown 保护。 | 无新增单库规范空白；跨 owner 组合重启恢复纳入 C6 同版 Conformance。 | 目标环境真实进程强杀、磁盘 fsync、网络丢包与恢复实测。 |
| **7. 取消/撤销阻断新工作 + 已承诺事实收敛 + 历史合法读取** | `kernel_freeze_decision_store`、`kernel_freeze_publication`、`workspace_writer_r36`、`approval_use_r36` 已有局部撤回与历史读。 | **缺口 G5（高危）**：缺少 r36 **F01 BP01 控制命令（cancel/suspend/terminate）树级传播、在途收窄与已承诺事实保留收敛**的 C3 机器关系。 | 真实执行器中断信号传播、在途任务排水与对账执行。 |
| **8. 真实资源 owner 清理/释放与义务结算 + 未知清理阻复用** | 仅有 CT462 有限 C2 追溯（`spec/contract/source_inputs/` 中 r36 cleanup 执行/结算生产文件为 **0**）。 | **缺口 G6（高危）**：缺少 r36 **F07 资源清理提议、受授权执行、独立充分释放证据、义务结算与未知清理阻复用/暂停完成**的 C3 机器关系。 | 真实资源 owner 释放执行器、物理端点回收与孤儿检测。 |

> **补充领域缺口（不直接卡首个 8 项闭环，但阻塞 C2/C6 全域退出）**：
> - **G7（F05/F06 完整治理边）**：`member06` 保留/保全/删除/导出 copy closure，以及 `member07` Skill/Artifact 安全扫描消费。
> - **G8（`member12` 后冻结链）**：冻结后正式 Module 准入、部署资格、后冻结 Evaluation 与 `ProductionApprovalDecision`（CT569 已完成至 BP02 零目标消费）。

---

## 四、C2 全域退出与 C4–C7 收口路线（建议执行顺序）

| 阶段 | 目标与精确交付 | 解除的阻塞 | 退出条件 |
|---|---|---|---|
| **阶段 A：补齐首个闭环的 4 项高危 C3 空白（G1/G3/G5/G6）** | 按独立切片依次交付：<br>1. **CT571**：r36 F01 WorkOrder/AgentRun 创建、终态与取消/控制收敛（G1 BP01 侧 + G5；r36 两级 Grant 发行/收缩单列后继子片）；<br>2. **CT572**：r36 F04 技术用量、冲正、Budget 与 Settlement 独立消费（G3 账务侧；Artifact 资格消费随终态边界衔接或单列子片）；<br>3. **CT573**：r36 F07 资源清理、释放证据与未知清理阻复用（G6）。 | 直接闭合首个可运行业务闭环 8 项靶子中全部 4 项高危 C3 空白（G1/G3/G5/G6）。 | 每片双版/全量回归通过 + 独立只读复审 P1/P2=0。 |
| **阶段 B：C2 全域双向收口（清零 U2）** | 基于 CT459 重跑 15 成员/60 ADR 全量自动化行级与义务级覆盖核对，消化剩余引文差集与无直接工作引用行，补齐 G7（F05/F06）与 G8（`member12` 后冻结）的 C2/C3 剩余边。 | 关闭 **U2**，形成完整的 r36 最终原子义务清单。 | 15 成员与 60 ADR 逐子句双向追溯无遗漏、五项 R2 传递影响闭环。 |
| **阶段 C：C4 实现归并与结构收债（解除 U1 实现侧）** | 1. 统一 Python 最低运行时基线（解决 4 个 3.10+ 目录与 17 个 3.9 目录的割裂）；<br>2. 抽取共享受控 SQLite 事务与规范 JSON/SHA-256 编解码基础层（消解 13 套重复事务与 `reservation_store.py` 1,031 行单体债，关闭审查表 F-12）；<br>3. 为 110 个旧候选完成唯一当前实现选择或显式归档迁移（含 G2/G4 端到端对齐）。 | 关闭 C4，消除重复样板引发的漂移风险。 | 每个声明语义有唯一当前实现与 consumer，无别名重标旧 pass。 |
| **阶段 D：C5 内容闭包 → C6 同版 Conformance → C7 正式 Gate（并行可启动 AP00）** | C5 锁定无 Git 自包含同版 Schema/Fixture/Conformance 闭包；C6 运行同版全量正负/未知/故障 Conformance；C7 按获授权路径执行正式 `ContractArtifactGate`（关闭 U4）。**AP00（技术栈选型比较、workspace 布局与依赖准入规划，U5 前置）可在阶段 A/B 期间并行启动**，但不生成 passed 锁。 | 关闭 U1/U4，合法进入 Application 依赖锁与首个真实业务闭环。 | 获得获授权主体签发的有效 `passed` `ContractArtifactGate` 结果。 |

---

## 五、边界声明

- 本总账所有统计均来自仓库当前实际文件，不代表 C2/C3/C4–C7 或任何平台 Gate 已通过。
- 8,600 原父仍为 `open`，原案例仍为 `not_executed`；五项未决输入 U1–U5 仍按 [CONTRACT_CLOSEOUT.md](CONTRACT_CLOSEOUT.md#当前五项明确未决输入) 各自恢复条件管理。
