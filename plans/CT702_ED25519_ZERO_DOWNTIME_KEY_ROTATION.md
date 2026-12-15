# CT702 Ed25519 公钥环三阶段零停机轮换验真（`veronica verify-ed25519-rotation`）

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方案 A2 & A3 密钥轮换运维（新增惰性导入的 `verify_ed25519_key_rotation` 与 `veronica verify-ed25519-rotation` CLI，实机通过真实 `uvicorn` 子进程验证 `k1` 基线 → `k1+k2` 双密钥重叠与防重放 → `k2` 切流且 `k1` 吊销 `401` 三阶段零停机公钥轮换，保持 `SIGTERM` 退出码 `[0, 0, 0]` 与工单审计快照摘要跨轮换逐字节一致；非正式 Gate 声明）
- **基线**：`49ffcbdb`（`main`，CT701 已合入，全仓零遗留 P3）
- **分支**：`codex/ct702-ed25519-zero-downtime-key-rotation`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/adapters/ed25519_boundary.py`、`src/veronica/adapters/__init__.py`、`src/veronica/cli.py`
  - `tests/integration/test_a2_live_uvicorn_ed25519.py`

## Scope（修改白名单）

1. `plans/CT702_ED25519_ZERO_DOWNTIME_KEY_ROTATION.md`（本切片计划）
2. `plans/README.md`（索引 CT702）
3. `src/veronica/adapters/ed25519_boundary.py`（新增 `ED25519_ROTATION_REPORT_FORMAT = 'veronica-ap00-ed25519-rotation-v1'` 与 `verify_ed25519_key_rotation`，使用纯 stdlib `urllib.request` 与惰性导入 `cryptography`，无 `httpx` 运行时依赖，产出带 `ed25519_rotation_digest` 与诚实 `maturity` 的防篡改轮换报告）
4. `src/veronica/adapters/__init__.py`（PEP 562 惰性导出 `ED25519_ROTATION_REPORT_FORMAT` 与 `verify_ed25519_key_rotation`）
5. `src/veronica/cli.py`（新增 `veronica verify-ed25519-rotation --data-dir <path> [--python <exe>] [--output <path>]` 子命令）
6. `tests/integration/test_a2_live_uvicorn_ed25519.py`（新增实机隔离 A2 环境三阶段 Ed25519 公钥轮换 CLI 端到端测试与裸环境缺依赖守卫测试）
7. `docs/DEPLOYMENT_PROTOTYPE.md`（补充 `veronica verify-ed25519-rotation` 运维说明）
8. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT702）
9. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不向 `pyproject.toml` 写入任何第三方运行时依赖（保持 `dependencies = []`）。
- 不修改 `Dockerfile*`、`compose*.yaml`、`spec/` 或任何正式 Gate 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- 裸双版 Python（Apple `3.9.6` & `mise` `3.13.16`）：`tests.integration.test_a2_live_uvicorn_ed25519` 全绿（零依赖兼容）。
- 隔离 A2 环境 `tools/runtime/.venv/bin/python`：`tests.integration.test_a2_live_uvicorn_ed25519` 全绿 + 实跑 `veronica verify-ed25519-rotation` 产出 `verified: true`、`sigterm_exit_codes: [0, 0, 0]` 与 `ed25519_rotation_digest`。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若任一轮换阶段失败、重放未阻断 `401`、旧密钥 `k1` 切流后未返回 `401`、`SIGTERM` 退出码非 `0` 或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏离白名单与设计目标；独立只读审查首审发现 2 项低风险 P3（失败路径子进程管道清理 + `SIGTERM` 超时 `kill` 兜底、非空 `--data-dir` 强校验），均已当场修复并三环境复验，独立终审 **`0/0/0`**（`P1=0, P2=0, P3=0`，全仓零遗留 P3）。
- 已完成验证：
  - `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入，`pyproject.toml: dependencies = []`。
  - 裸双版 Python（Apple `3.9.6` & `mise` `3.13.16`）：`tests.integration.test_a2_live_uvicorn_ed25519` 全绿（6 项、2 项可选依赖跳过，零警告）。
  - 隔离 A2 环境 `tools/runtime/.venv/bin/python`：`tests.integration.test_a2_live_uvicorn_ed25519` **6/6 OK**（零警告），实机跑通 `veronica verify-ed25519-rotation` 三阶段零停机 Ed25519 公钥轮换（`k1` 基线 + `k2 401` → `k1+k2` 重叠 + 重放 `401` → `k2` 切流 + `k1` 吊销 `401`、`sigterm_exit_codes == [0, 0, 0]`、工单审计摘要跨轮换逐字节一致）。
- 剩余风险：
  - 本切片为方案 A2/A3 Ed25519 公钥环零停机轮换运维验真工具，不构成正式 Gate 签发声明。
