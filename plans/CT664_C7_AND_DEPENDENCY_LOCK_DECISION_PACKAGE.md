# CT664 正式 C7 `ContractArtifactGate` 与 `ApplicationDependencyLockGate` 准备及生产运行栈对比决策包

- **状态**：`accepted`
- **阶段**：阶段 D / AP00 准备（正式 C7 `ContractArtifactGate` 与 `ApplicationDependencyLockGate` 决策包与规划刷新；不签发正式 Gate，不生成 `passed` 依赖锁，不引入未锁定第三方依赖）
- **基线**：`8b8042ba`（`main`，CT663 已合入，全仓零遗留 P3）
- **分支**：`codex/ct664-c7-and-dependency-lock-decision-package`
- **适用权威输入**：
  - 根 `AGENTS.md`（变更控制、成熟度边界、外部依赖与协议选型规则）
  - `STATUS.md`（post-CT663 已证明状态）
  - `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/`（`sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0`）
  - `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md`（全 31 包 `1,355/1,355` 全绿、`manifest_digest = sha256:5f8fe47107439d7b6259c3082d000a450cc2acccb5c7149242d68fd5e811cad8`）
  - `plans/contract_foundation/AP00_APPLICATION_PLANNING.md`（CT599 草案基线）
  - `tools/contract/requirements.lock`、`pyproject.toml`、`docs/REFERENCES.md`

## Scope（修改白名单）

1. `plans/CT664_C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md`（本切片计划）
2. `plans/README.md`（索引 CT664）
3. `plans/contract_foundation/AP00_APPLICATION_PLANNING.md`（刷新至 CT663 后实测事实，并按 `AGENTS.md` 补齐生产运行栈三候选方案 A1 / A2 / A3 对比、Adapter 边界、供应链/许可证与退出策略）
4. `plans/contract_foundation/C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md`（新增面向仓库所有者的正式 C7 `ContractArtifactGate` 与 `ApplicationDependencyLockGate` 决策包与签发前置清单）
5. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT664）
6. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不修改 `src/`、`tests/`、`spec/`、`modules/`、`pyproject.toml` 或 `tools/contract/requirements.lock`。
- 不签发正式 C7 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`ApplicationBaselineGate`、`PlatformIntegrationGate`、`ModuleAdmissionGate`、`DeploymentQualificationGate` 或 `ProductionApproval`。
- 不引入任何未锁定第三方运行时依赖，不改变 8,600 原父 `open` 或 49 项 r36 新增架构要求 `not_executed` 诚实边界。

## 所有权边界

- 单一 writer 仅修改白名单内计划与规划文档。

## 验证

- `git diff --check` 零错误。
- 实际路径核对：文档中引用的全部仓库相对路径、摘要哈希、测试计数与 `pyproject.toml` / `tools/contract/requirements.lock` / `R36_C6_C7_PREFLIGHT_BASELINE.md` 逐项一致。
- 成熟度诚实检查：无任何虚假 `passed` Gate 或 `contract_issued = true` 声明。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0`）。

## 停止条件

- 若发现任何上游摘要或锁定工具链元数据与文档不一致，或触及白名单外文件，立即停止并核实。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏差；全部改动严格落在白名单内。
- **验证与审查结论**：
  - `git diff --check` 退出码 `0`；全文档相对路径与锚点自动校验 `ALL LINKS RESOLVED OK`。
  - 独立只读审查者审查候选提交 `303c2ca7`：结论 **PASS**（**`P1: 0, P2: 0, P3: 0`**）。
- **剩余风险与诚实边界**：
  - 本切片仅完成决策包与 AP00 规划刷新，不改变任何正式 Gate（`ContractArtifactGate`、`ApplicationDependencyLockGate`、`ApplicationBaselineGate`、`PlatformIntegrationGate`、`ModuleAdmissionGate`、`DeploymentQualificationGate`、`ProductionApproval`）的 `not_executed` 状态；8,600 原父仍为 `open`，49 项 r36 新增架构要求仍为 `not_executed`。
