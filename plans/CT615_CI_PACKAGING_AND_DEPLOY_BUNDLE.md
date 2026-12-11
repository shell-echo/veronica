# CT615 GitHub Actions 双版 Python CI、无 `.git` 部署包生成/验真 CLI（`verify-deploy-bundle`）与原型部署手册

`in_progress`（阶段 AP00→持续集成与可部署原型打包验证，非正式 Gate/部署资格/生产批准声明）。承接已合入 `main`（`8f731988`）的 [CT614](CT614_B04_EXECUTION_CONTINUATION_AND_WORKSPACE_BRIDGE_CORE.md)，补齐三项关键工程交付能力：① 仓库根 `.github/workflows/veronica-ci.yml`（CPython 3.9 & 3.13 矩阵自动执行 `git diff --check`、C4 完整性、集成测试与无 `.git` 可复现验证）；② 零未锁第三方依赖的 `src/veronica/deployment_bundle.py` 与 CLI `veronica verify-deploy-bundle`（生成自包含无 `.git` 部署包与防篡改 `deployment_manifest.json`，并在隔离目录内启动真实子进程 HTTP 服务验证 `/health`、全 8 靶 17 SQLite 库及 `SIGTERM` 重启幂等）；③ `docs/DEPLOYMENT_PROTOTYPE.md` 运维部署与验收边界说明。

## 范围与权威

- **Scope**：
  1. 新增 `.github/workflows/veronica-ci.yml`：在 `push` (`main`) 与 `pull_request` 触发 CPython `3.9` 与 `3.13` 双版本矩阵（零未锁第三方 `pip install`），自动校验 `git diff --check`、`shared_store_r36`、`contract_closure_r36`、全部 `tests/integration/` 套件及 `veronica verify-reproducible`。
  2. 新增 `src/veronica/deployment_bundle.py`（零未锁第三方依赖、零 `test_*`/`unittest` 导入）：
     - `stage_deployment_bundle(repo_root, output_dir)`：校验 `output_dir` 非非空目录（`deploy-bundle-dir-not-empty`），生成无 `.git`/无 `__pycache__` 的自包含部署包与带确定性 `manifest_digest` 的 `deployment_manifest.json`（固化 5 项诚实负向成熟度标志）；
     - `verify_deployment_bundle(bundle_dir, *, python_executable=None, run_http_smoke=True)`：fail-closed 拦截 `.git`/`__pycache__` 残留、清单摘要篡改（`deploy-bundle-manifest-tampered`）与文件树篡改（`deploy-bundle-tree-tampered`），并在启用 `run_http_smoke` 时于隔离部署包内拉起真实子进程 `veronica serve` 实证 `/health`、全 8 靶 17 SQLite 库与 `SIGTERM` 重启幂等恢复。
  3. 更新 `src/veronica/cli.py`：新增 `veronica verify-deploy-bundle` 子命令（支持 `--bundle-dir`、`--repo-root`、`--python`、`--skip-http-smoke`、`--output`）。
  4. 新增 `tests/integration/test_deployment_bundle.py`：覆盖双目录确定性 `manifest_digest`、真实子进程 HTTP + `SIGTERM` 重启恢复、清单/文件树篡改 fail-closed、非空目标目录拒收、CLI 入口与 `.github/workflows/veronica-ci.yml` 结构校验。
  5. 新增 `docs/DEPLOYMENT_PROTOTYPE.md`：记录本地与目标环境原型启动、验真命令及诚实成熟度边界。
- **Non-goals**：不引入未锁第三方依赖；不执行任何真实生产部署或发布；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`8f731988fc3e084fd12cc5fdc08eb9b77da46d59`（从 `main` 切出的分支 `codex/ct615-ci-packaging-and-deploy-readiness`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT615_CI_PACKAGING_AND_DEPLOY_BUNDLE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `.github/workflows/veronica-ci.yml`
  - `src/veronica/deployment_bundle.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_deployment_bundle.py`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑全部 `tests/integration/`（含 `test_deployment_bundle.py`、`test_first_loop_8_targets.py`、`test_evidence_harness.py`、`test_concurrency_and_fault_injection.py`、`test_reproducible_no_git.py`）与 `shared_store_r36.test_c4_selection_integrity`；
  - `git diff --check`、白名单核对与 AST 零测试导入守卫；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- 待执行。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片提供 CI 门禁与本地无 `.git` 部署包打包/验真能力，不构成正式 `DeploymentQualificationGate`、`ContractArtifactGate` 或 `ProductionApproval`；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
