# CT647 多租户 Docker 容器内 3 阶段零停机 HMAC 双密钥滚动轮换实证与 CT646 P3 清零

`accepted`（阶段 AP00→容器编排层零停机密钥滚动轮换实证与低风险 P3 清零，非正式 Gate/冻结/生产批准声明）。承接已合入 `main`（`b18c29e2`）的 [CT646](CT646_RUN_FULL_HANDOFF_CLI_AND_P3_CLOSURE.md)，一次性关闭 CT646 全部 2 项 P3，并在 `verify_multitenant_container` 中接入真实 Docker Compose 容器环境变量 3 阶段零停机 HMAC 双密钥滚动轮换（重叠双密钥 + 切主吊销旧密钥 `401` + 容器内 `/metrics` 零 PII 校验），在本机 Docker `29.9.2` 端到端实跑通过。

## 范围与权威

- **Scope**：
  1. 关闭 CT646 全部 2 项 P3：
     - `src/veronica/handoff_packet.py`：`run_full_handoff_pipeline` 改为回读磁盘 `packet_path` 再调用 `verify_handoff_packet`，顺带验证序列化与落盘往返完整性；
     - `tests/integration/test_handoff_packet.py`：补齐 `full-handoff-work-dir-broken-symlink` 与 `full-handoff-work-dir-not-directory` 单测。
  2. `src/veronica/container_verifier.py`：`verify_multitenant_container` 新增 Step 5 容器编排层实时 3 阶段 HMAC 密钥滚动轮换与 `/metrics` 零 PII 校验（保持报告 schema 与 `handoff_packet.py` 完全向后兼容）：
     - **重叠窗口（主密钥 B + 前置密钥 A）**：通过 `docker compose up -d --wait multitenant` 滚动更新环境变量，实证旧密钥 A 与新密钥 B 均返回 `200` 且摘要逐字节一致，重放 A 签名请求返回 `401`；
     - **切主吊销（仅主密钥 B，清空前置 A）**：再次 `docker compose up -d --wait multitenant`，实证新密钥 B 返回 `200` 且摘要一致、旧密钥 A 立即吊销返回 `401`、签名 `GET /metrics` 返回 `200` 且零租户/主体/工单 PII 泄漏。
  3. 本机真实 Docker `29.9.2` 实跑 `veronica verify-multitenant-container`。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`Dockerfile`、`compose*.yaml`、`pyproject.toml` 或锁文件；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`b18c29e281ae7f75861c936d92f5e75530686a80`（从 `main` 切出的分支 `codex/ct647-docker-multitenant-rotation-and-p3-closure`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT647_DOCKER_MULTITENANT_ROTATION_AND_P3_CLOSURE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/handoff_packet.py`
  - `src/veronica/container_verifier.py`
  - `tests/integration/test_handoff_packet.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_handoff_packet`、`tests.integration.test_container_verifier`、`tests.integration.test_first_loop_8_targets`；
  - 本机真实 Docker `29.9.2` 实跑 `veronica verify-multitenant-container`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试或实机 Docker 验真失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版 Python 集成测试 + AST 守卫**：
  - Apple CPython `3.9.6`：`tests.integration.test_handoff_packet`、`tests.integration.test_container_verifier`、`tests.integration.test_first_loop_8_targets` — **11/11 OK**（`13.469s`）；
  - `mise` CPython `3.13.16`：同套件 — **11/11 OK**（`11.596s`）。
- **本机真实 Docker `29.9.2` 实跑 `veronica verify-multitenant-container`（`18s`）**：
  - 完整验证强制 HMAC、跨租户 `403`、`SIGKILL` 冷启恢复、`/audit` 验真、`/tmp` 只读根文件系统、容器内 3 阶段零停机双密钥滚动轮换（重叠双键 `200` + 重放 `401` + 切主旧键吊销 `401`）与 `/metrics` 零 PII；
  - `multitenant_container_digest = sha256:b5f197f1...`（与 `handoff_packet.py` 100% 向后兼容）。
- **仓库卫生与白名单**：`git diff --check` 通过；`spec/contract/source_inputs/`、`Dockerfile`、`compose*.yaml`、`pyproject.toml`、`tools/contract/requirements.lock` 零修改；`src/veronica/` 零 `test_*`/`unittest` 导入。
- **独立只读审查（`CT647 Independent Reviewer`，审查 `b18c29e2..d93c78b5`）**：**PASS（`P1=0 / P2=0 / P3=1`）**。

## 偏差与剩余风险

- **偏差**：无。
- **独立审查遗留 P3（留待后续切片收口）**：
  - **P3-1**：`src/veronica/container_verifier.py` `/metrics` 零 PII 校验扩展为遍历全部 `specs` 标识（同时覆盖 `tenant-beta`/`principal-b1`/`wo-c-b1`）。
- **剩余风险**：本切片实证多租户容器编排层 3 阶段零停机 HMAC 双密钥滚动轮换并关闭 CT646 全部 2 项 P3，不构成正式 Gate、部署资格或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
