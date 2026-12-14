# CT674 独立新加坡 Linux `arm64` 目标环境（D2）全链实机取证与 Ubuntu 24.04 测试守卫修正

- **状态**：`accepted`
- **阶段**：阶段 D / D2 独立目标环境取证（阿里云新加坡独立 Linux `arm64` 主机实机全链证据归档与 Ubuntu 24.04 预装 `python3-cryptography` 场景测试修正；非正式 Gate 签发声明）
- **基线**：`82896309`（`main`，CT673 已合入，全仓零遗留 P3）
- **分支**：`codex/ct674-d2-linux-arm64-evidence-and-ubuntu-guard`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `plans/contract_foundation/C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md`
  - `tests/integration/test_a2_live_uvicorn_ed25519.py`

## Scope（修改白名单）

1. `plans/CT674_D2_LINUX_ARM64_EVIDENCE_AND_UBUNTU_GUARD.md`（本切片计划）
2. `plans/README.md`（索引 CT674）
3. `tests/integration/test_a2_live_uvicorn_ed25519.py`（拆分 `HAS_CRYPTOGRAPHY` 与 `HAS_UVICORN` 检测，修复 Ubuntu 24.04 预装系统 `python3-cryptography` 但未装 `uvicorn` 时的误报）
4. `plans/contract_foundation/D2_LINUX_ARM64_TARGET_ENV_EVIDENCE.md`（新增独立新加坡 Linux `arm64` 主机 `i-t4ndo5zg7owxw6rydi8f` 实机全链取证与跨 OS 摘要逐字节一致报告）
5. `plans/contract_foundation/C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md`（更新 D2 状态为「已完成独立新加坡 Linux `arm64` 实机取证，待独立正式 Gate 签发人签批」）
6. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT674）
7. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不修改 `src/`、`spec/`、`modules/`、`pyproject.toml` 或任何容器配置。
- 不签发正式 C7 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`ModuleAdmissionGate`、`DeploymentQualificationGate` 或 `ProductionApproval`（上述正式 Gate 仍保持 `not_executed`）。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误。
- 在远端新加坡 Ubuntu 24.04.5 LTS Linux `arm64` 主机复跑 `tests/integration/test_a2_live_uvicorn_ed25519.py` 全绿（使全 15 套集成在真实 Linux `arm64` 100% 通过）。
- 在本机裸 `3.9.6`、裸 `3.13.16` 及隔离 `tools/runtime/.venv` 三环境复跑 `tests/integration/test_a2_live_uvicorn_ed25519.py` 全绿。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0`）。

## 停止条件

- 若远端 Linux 或本机三环境测试失败、或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏差；全部改动严格落在白名单内，`src/`、`spec/`、`modules/`、`pyproject.toml` 与容器配置零变动。
- **验证与审查结论**：
  - 在阿里云新加坡独立 Linux `arm64` 主机 `i-t4ndo5zg7owxw6rydi8f`（`Ubuntu 24.04.5 LTS` · `Linux 6.8.0-151-generic aarch64` · `Docker 29.1.3`）上实机完成 5 套核心（**19/19 OK**）、全部 15 套集成（含 CT674 Ubuntu 守卫修正后 15/15 全绿）、`verify-reproducible`（`evidence_bundle_digest = sha256:9f5b303f...` 与本机 macOS 逐字节完全一致）、`verify-lock-baseline --runtime-lock`（`manifest_digest` 与 `runtime_lock_summary_digest` 零漂移）、一键 `run-full-handoff`（`handoff_packet_digest = sha256:21e28b5e...` 回传本机 Mac 离线验真 `verified: true`）以及只读 `Dockerfile.a2` `uvicorn 0.56.0` + `cryptography 51.0.1` Ed25519 + `SIGKILL` 恢复验真（`SIGKILL` 前后 `/audit` 与 `/modules/audit` 摘要逐字节一致）。
  - 本机裸 `3.9.6`、裸 `3.13.16` 及隔离 `tools/runtime/.venv` 三环境全绿；`git diff --check` 零错误。
  - 独立只读审查首审 **PASS（`P1: 0, P2: 0, P3: 0`）**（独立复验了本地回传的 `handoff_packet.json` 离线验真通过）。
- **剩余风险与诚实边界**：
  - 独立外部 Linux `arm64` 实机证据已齐备，但正式 C7 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`ApplicationBaselineGate`、`PlatformIntegrationGate`、`ModuleAdmissionGate`、`DeploymentQualificationGate` 与 `ProductionApproval` 仍保持 `not_executed`，须由获授权的独立 Gate 签发者正式签发。
