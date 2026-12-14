# CT673 方案 A2 只读容器镜像（`Dockerfile.a2`）、`compose.a2.yaml` 与本机 Docker 实跑 `uvicorn` + Ed25519 验真

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方案 A2 容器化运维封装（基于 `tools/runtime/requirements.a2.lock.json` 多阶段 SHA256 验签离线构建只读非 root 容器镜像，并在本机 Docker 实跑 `uvicorn` + Ed25519 端到端验真；非正式 Gate 声明）
- **基线**：`b1aae755`（`main`，CT672 已合入，全仓零遗留 P3）
- **分支**：`codex/ct673-a2-readonly-docker-image-and-verify`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `Dockerfile`、`compose.multitenant.yaml`、`tools/runtime/requirements.a2.lock.json`
  - `src/veronica/adapters/http_boundary.py`、`src/veronica/adapters/ed25519_boundary.py`

## Scope（修改白名单）

1. `plans/CT673_A2_READONLY_DOCKER_IMAGE_AND_VERIFY.md`（本切片计划）
2. `plans/README.md`（索引 CT673）
3. `tools/runtime/install_a2_container_wheels.py`（纯 stdlib 容器构建阶段安装器：先调用 `verify_runtime_candidate_lock` 验锁，按容器架构 `linux/amd64` 或 `linux/arm64` 仅从 `https://files.pythonhosted.org/` 校验体积+SHA256 下载 13 个锁定 wheel，以 `--no-index --no-deps --no-compile` 安装至指定 venv 并清理临时目录）
4. `Dockerfile.a2`（多阶段构建：Stage 1 校验安装 13 个锁定 wheel 至 `/opt/veronica-a2-venv`，Stage 2 非 root `veronica` 只读镜像运行 `veronica serve-asgi`）
5. `compose.a2.yaml`（只读 `read_only: true`、`cap_drop: [ALL]`、`no-new-privileges:true`、只读挂载 Ed25519 公钥环的方案 A2 编排模板）
6. `Dockerfile.a2.dockerignore`（BuildKit 独立忽略文件：精确白名单放行 `tools/runtime/requirements.a2.lock.json` 与 `tools/runtime/install_a2_container_wheels.py`，保持根 `.dockerignore` 原样零回归）
7. `tests/integration/test_a2_live_uvicorn_ed25519.py`（新增 `Dockerfile.a2` 与 `compose.a2.yaml` 静态安全契约双版单测）
8. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT673）
9. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不修改既有零依赖 `Dockerfile`、`compose.multitenant.yaml` 或 `pyproject.toml`（保持 `dependencies = []`）。
- 不签发正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval`。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误。
- 裸双版 Python `3.9.6` & `3.13.16` 及隔离 A2 `tools/runtime/.venv` 执行 `tests/integration/test_a2_live_uvicorn_ed25519.py` 全绿。
- 本机 Docker 实机构建 `Dockerfile.a2` 并以 `--read-only --cap-drop=ALL --security-opt=no-new-privileges` 启动真实 `uvicorn 0.56.0` + `cryptography 51.0.1` Ed25519 容器，实证 `/health`、`401`/`200`/`403`/`413`、工单 `/audit`、受治理模块 `admit`/`invoke`/`/modules/audit` 离线验真与只读根文件系统防护全绿，随后清理测试容器与卷。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0`）。

## 停止条件

- 若 Docker 镜像构建失败、容器内任何安全/功能探针失败、或独立审查发现未关闭 P1/P2，立即停止排查。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏差；全部改动严格落在白名单内，`Dockerfile`、`compose.multitenant.yaml`、`pyproject.toml` 与根 `.dockerignore` 均零变动。
- **验证与审查结论**：
  - 本机 Docker 实机构建 `Dockerfile.a2`（Stage 1 按 SHA256 验签安装 13/13 `linux/arm64` 锁定 wheel 并卸载运行时 `pip`，Stage 2 非 root `veronica`），并以 `--read-only --cap-drop=ALL --security-opt=no-new-privileges` 启动容器实证 `uvicorn 0.56.0` + `cryptography 51.0.1` Ed25519 全链（`/health`、`401`/`200`/`413`、工单 `/audit`、受治理模块 `admit`/`invoke`/`/modules/audit` 离线验真与只读 `/tmp` 拦截，`LIVE_DOCKER_A2_READONLY_ED25519_VERIFIED_OK`）。
  - 独立审查首审检出 1 P1（根 `.dockerignore` 变更影响 `container_verifier.py`），于提交 `8c69c327` 恢复根 `.dockerignore` 原样并改用 BuildKit 独立 `Dockerfile.a2.dockerignore` 闭环；双版 `test_container_verifier` + `test_handoff_packet` + `test_a2_live_uvicorn_ed25519`（**12/12 OK**）、隔离 A2（**5/5 OK**）与实机 `docker build -f Dockerfile.a2` 全绿，独立终审 **PASS（`P1: 0, P2: 0, P3: 0`）**。
- **剩余风险与诚实边界**：
  - 全部正式 Gate（C7 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`ModuleAdmissionGate`、`DeploymentQualificationGate`、`ProductionApproval`）仍保持 `not_executed`；剩余唯一待仓库所有者拍板项为 **D2（正式 C7 独立目标评估环境与签发路径）**。
