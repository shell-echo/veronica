# CT670 真实 `Ed25519SignatureAdapter`、`uvicorn` + `httpx` 实机 TCP 集成验真与 CT669 P3 清零

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方案 A2 端到端实跑验证（隔离 `tools/runtime/.venv` 内实跑真实 `uvicorn` + `httpx` + `cryptography` Ed25519，零私有框架对象泄漏至领域层，关闭 CT669 全部 3 项 P3；非正式 Gate 声明）
- **基线**：`fb9da8db`（`main`，CT669 已合入）
- **分支**：`codex/ct670-ed25519-and-live-uvicorn-a2-verify`
- **适用权威输入**：
  - 根 `AGENTS.md`（外部依赖与协议：Adapter 严格边界、零私有框架对象泄漏）
  - `src/veronica/adapters/signature_boundary.py`、`src/veronica/adapters/http_boundary.py`
  - `tools/runtime/requirements.a2.lock.json`、`tools/runtime/setup_a2.py`

## Scope（修改白名单）

1. `plans/CT670_ED25519_AND_LIVE_UVICORN_A2_VERIFY.md`（本切片计划）
2. `plans/README.md`（索引 CT670）
3. `tools/runtime/setup_a2.py`（关闭 CT669 全部 3 项 P3：`--verify-only` 增补 `VENV_DIR.is_symlink()` 检查、下载清理改捕获 `BaseException`、`venv`/冒烟子进程透传 `clean_env` 与 `resp.url` 复核）
4. `src/veronica/adapters/ed25519_boundary.py`（新增实现 `SignatureVerifierPort` 的 `Ed25519SignatureAdapter` 与 `sign_ed25519_request`，惰性导入 `cryptography`、支持多 `key_id` 零停机轮换与时间戳/nonce 防重放，缺依赖时 fail-closed）
5. `src/veronica/adapters/__init__.py`（导出 `Ed25519SignatureAdapter` 与 `sign_ed25519_request`）
6. `tests/integration/test_a2_live_uvicorn_ed25519.py`（新增双版 stdlib 兼容测试 + 隔离 `tools/runtime/.venv` 实机 `uvicorn` 托管 `MultiTenantAsgiAdapter` + `httpx.Client` + 真实 Ed25519 签名/双密钥轮换/跨租户 `403`/`/audit`/`/modules/audit`/`413`/`lifespan` 端到端 TCP 集成测试）
7. `.github/workflows/veronica-ci.yml`（将 `tests.integration.test_a2_live_uvicorn_ed25519` 纳入双版 CI）
8. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT670）
9. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不修改 `pyproject.toml`（保持 `dependencies = []`），不将 `cryptography`/`uvicorn` 私有对象泄漏至 `src/veronica/adapters/` 之外的任何领域模块。
- 不签发正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval`。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误。
- Apple CPython `3.9.6` & CPython `3.13.16`（无第三方依赖裸环境）执行 `tests/integration/test_a2_live_uvicorn_ed25519.py` 全绿。
- 隔离 A2 环境 `tools/runtime/.venv/bin/python -B` 执行 `tests/integration/test_a2_live_uvicorn_ed25519.py` 实机 TCP 全绿（真实 `uvicorn 0.56.0` + `httpx 0.29.0` + `cryptography 51.0.1` Ed25519 全链通过）。
- `mise exec python@3.13.16 -- python3 -B tools/runtime/setup_a2.py --verify-only` 离线复核通过。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0`）。

## 停止条件

- 若裸双版 Python 导入失败、实机 `uvicorn` TCP 集成测试失败、或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏差；全部改动严格落在白名单内，`pyproject.toml` 保持 `dependencies = []`。
- **验证与审查结论**：
  - 关闭 CT669 全部 3 项 P3，`mise exec python@3.13.16 -- python3 -B tools/runtime/setup_a2.py --verify-only` 离线复核通过。
  - 裸 Apple CPython `3.9.6` & 裸 CPython `3.13.16` 零依赖兼容全绿；隔离 A2 环境 `tools/runtime/.venv/bin/python` 实机 TCP 全链（真实 `uvicorn 0.56.0` + `httpx 0.29.0` + `cryptography 51.0.1` Ed25519 双密钥轮换/防重放/跨租户 `403`/`/audit`/`/modules/audit`/`413`/`/metrics`/`lifespan`）**2/2 OK（`1.85s`）**；`.github/workflows/veronica-ci.yml` YAML 校验与 `git diff --check` 零错误。
  - 独立只读审查首审 **PASS（`P1: 0, P2: 0, P3: 2`）**；2 项低风险 P3（`Ed25519SignatureAdapter` 独立大小写不敏感头查找与补齐 `deprecate`/`revoke`/时间戳过期/篡改负测）记入 CT671 闭环。
- **剩余风险与诚实边界**：
  - 全部正式 Gate（C7 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`ModuleAdmissionGate`、`DeploymentQualificationGate`、`ProductionApproval`）仍保持 `not_executed`。
