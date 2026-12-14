# CT659 受治理模块全生命周期手册对齐与全 12 套集成 / 5 套核心双版全量回归零 P3 封板

`accepted`（阶段 D/AP00/Modules→受治理模块全生命周期运维手册同步与全仓双版全量回归 + 实机一键五层三报告全链零 P3 封板，非正式 ModuleAdmissionGate、ContractArtifactGate、DeploymentQualificationGate 或生产批准声明）。承接已合入 `main`（`3dbd4ffc`）的 [CT658](CT658_GOVERNED_MODULE_DEPRECATION_LIFECYCLE.md)，同步 `docs/DEPLOYMENT_PROTOTYPE.md` 补齐 `POST /v1/tenants/<tenant_id>/modules/<module_dir>/deprecate`，并执行 CPython `3.9.6` 与 `3.13.16` 全 12 套集成套件 + 5 套核心契约套件双版全量回归与本机 macOS + Docker 一键 `veronica run-full-handoff` 五层全链复验。

## 范围与权威

- **Scope**：
  1. `docs/DEPLOYMENT_PROTOTYPE.md`：在多租户受治理模块 HTTP 端点清单补齐 `POST /v1/tenants/<tenant_id>/modules/<module_dir>/deprecate`（完整记录 `admit -> invoke -> deprecate -> revoke` 与只读 `GET /modules`）。
  2. 全量回归与实机五层复验：
     - CPython `3.9.6` & `3.13.16` 双版本实跑 5 套核心契约单测 + 全部 12 套 `tests/integration/test_*.py` + `veronica verify-reproducible`；
     - 本机 macOS + Docker 实跑一键 `veronica run-full-handoff` 五层三报告全链验真。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`src/`、`modules/`、`Dockerfile`、`compose*.yaml`、`pyproject.toml` 或锁文件；不引入未锁第三方依赖；不声称正式 `ModuleAdmissionGate`、`ContractArtifactGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`3dbd4ffc8bda8eb1ff8a1124c91b495337b7dbec`（从 `main` 切出的分支 `codex/ct659-docs-sync-and-full-regression-seal`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT659_DOCS_SYNC_AND_FULL_REGRESSION_SEAL.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 5 套核心单测 + 全部 12 套集成套件 + `veronica verify-reproducible`；
  - 本机 macOS + Docker 实跑一键 `veronica run-full-handoff`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、任一双版测试或实机 Docker 验真失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **Python 3.9.6**：
  - 5 套核心契约单测：**19/19 OK**（`26.990s`）；
  - 全 12 套集成套件（`tests/integration/test_*.py`）：**48/48 OK**（`53.626s`）；
  - `veronica verify-reproducible` 通过（`file_count = 463`、`source_tree_digest = sha256:f6e18f07...`、`evidence_bundle_digest = sha256:9f5b303f...`）；`git diff --check` 通过。
- **Python 3.13.16**：
  - 5 套核心契约单测：**19/19 OK**（`21.256s`）；
  - 全 12 套集成套件：**48/48 OK**（`52.360s`）；
  - `veronica verify-reproducible` 跨版本 `source_tree_digest` / `manifest_digest` / `evidence_bundle_digest` / `module_lifecycle_report_digest` / `observation_digest` 逐字节一致。
- **本机 macOS + Docker 实跑一键五层三报告全链**（`veronica run-full-handoff`）：**`46s` 退出码 `0`**，`mode = full_cross_os`、`verified = true`、`cross_report_observation_digest_matched = true`、`handoff_packet_digest = sha256:635286d4943aa4f638ef162829324763654d95996be4e073055148fadddf6759`。
- **独立只读审查**（候选提交 `d790baf7b95826f1c4293299982a6efb4c394d23`，基线 `3dbd4ffc8bda8eb1ff8a1124c91b495337b7dbec`）：**`P1: 0, P2: 0, P3: 0`**（APPROVE，全仓零遗留 P3）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片完成受治理模块全生命周期（CT649–CT659）工程闭环的最终文档对齐、双版全量回归与实机一键五层全链零 P3 封板，不构成正式 ModuleAdmissionGate、ContractArtifactGate、DeploymentQualificationGate 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
