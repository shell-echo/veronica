# CT599 r36 49 项新增架构要求映射总账与 AP00 Application Repository 规划

`accepted`（阶段 D→AP00 规划衔接）。承接 [CT598 全 31 包 C6 全绿基线](CT598_R36_C6_C7_31_PACKAGE_FULL_PASS_BASELINE.md)（31/31 `passed`，1,325/1,325 测试全绿，本地技术与代码阻断 100% 清零），依据 [CONTRACT_CLOSEOUT.md](contract_foundation/CONTRACT_CLOSEOUT.md)（首个可运行闭环 8 项固定功能靶子与「AP00 Repository 规划：可据本板与 C1 先准备，未知保持可见；不生成 passed lock」）、[R36_INPUT_DELTA.md](contract_foundation/R36_INPUT_DELTA.md) 与根 `AGENTS.md`「外部依赖与协议」规则，产出两份长期可审的规划与追溯资产：
1. [R36_49_REQUIREMENTS_COVERAGE_MAP.md](contract_foundation/R36_49_REQUIREMENTS_COVERAGE_MAP.md)：将 CT312 路由的 49 项 r36 新增架构要求（`M1–M7`、`P1–P7`、`A1–A15`、`S1–S20`）逐条映射至现有 31 个 `r36_canonical` 包的精确本地契约测试模块，并逐条标明仍待真实目标环境执行的运行缺口（严守 `not_executed` 口径）。
2. [AP00_APPLICATION_PLANNING.md](contract_foundation/AP00_APPLICATION_PLANNING.md)：在不伪造 `ApplicationDependencyLockGate` 或 `ContractArtifactGate` 通过结果的前提下，完成 AP00 Repository 规划（候选技术栈与自定义方案对比、语言原生 workspace 草案、首个可运行闭环 8 项靶子的跨进程独立 owner 服务拓扑、候选第三方依赖/协议准入预审表，以及需仓库所有者决策/授权的阻断清单）。

## 范围与权威

- **Scope**：
  1. 新建 `plans/contract_foundation/R36_49_REQUIREMENTS_COVERAGE_MAP.md`（49/49 逐条覆盖映射，所有链接路径实查存在）；
  2. 新建 `plans/contract_foundation/AP00_APPLICATION_PLANNING.md`（AP00 Repository 规划，明确标注 `candidate_proposed` 与待决授权项）；
  3. 更新 `STATUS.md`、`plans/README.md` 与 `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`。
- **Non-goals**：不修改任何 `spec/contract/` 代码或测试；不将 49 项新要求或 8,600 原父标记为 `executed`/`closed`；不生成 `passed` 依赖锁文件、不引入新的第三方依赖包或创建 Application 生产源码目录；不替代仓库所有者对技术栈、正式 C7 `ContractArtifactGate` 签发路径或部署环境的授权。

## 所有权、验证、停止与回滚

- **Execution baseline**：`08099b84f5087d902f614b9efcc5ee1635cb2596`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT599_R36_49_REQUIREMENTS_MAP_AND_AP00_PLANNING.md`
  - `plans/contract_foundation/R36_49_REQUIREMENTS_COVERAGE_MAP.md`
  - `plans/contract_foundation/AP00_APPLICATION_PLANNING.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/README.md`
  - `STATUS.md`
- **验证**：
  - 机器核验 `R36_49_REQUIREMENTS_COVERAGE_MAP.md` 覆盖全部 49 个唯一 ID（`M1..M7`, `P1..P7`, `A1..A15`, `S1..S20`）且所有引用文件路径存在；
  - `git diff --check`、白名单核对；
  - 纯规划与追溯文档刷新，提交者逐项自检（严守零越权成熟度声明）。
- **停止条件**：出现非白名单改动、断链路径、49 项漏项/重项、或将规划文档表述为已通过依赖锁/Gate 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验收结果、偏差与剩余风险

- **验证结果**：
  - 机器校验 `R36_49_REQUIREMENTS_COVERAGE_MAP.md`：精确覆盖全部 **49/49 唯一 ID**（`M1–M7`、`P1–P7`、`A1–A15`、`S1–S20`），97 处规范测试文件引用 100% 实查存在，49 项正式状态全部诚实保持 `not_executed`；
  - 核验 `AP00_APPLICATION_PLANNING.md`：包含三方案对比、拟议 `src/veronica/` 独立 owner 分库布局、首个可运行闭环 8 项固定功能靶子真实服务拓扑、候选依赖预审表（全部标注 `candidate_proposed`）及待仓库所有者决策/授权的 3 项显式清单，零越权成熟度声明；
  - `git diff --check` 通过，全部修改严格落入白名单。
- **偏差与剩余风险**：无偏差。进入正式 `ApplicationDependencyLockGate` 与组件基线实现前，仍须仓库所有者拍板技术栈与工作区方案、明确正式 C7 `ContractArtifactGate` 签发路径（U4）及目标运行环境/认证源安排（U3/U5）。
