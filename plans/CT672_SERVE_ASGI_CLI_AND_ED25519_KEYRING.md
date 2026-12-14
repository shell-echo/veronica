# CT672 方案 A2 生产运行入口 `veronica serve-asgi` CLI 与 Ed25519 公钥环加载器

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方案 A2 运维封装（交付可独立启动的 `veronica serve-asgi` CLI 与防篡改 Ed25519 公钥环文件加载器，非正式 Gate 声明）
- **基线**：`2457cb1b`（`main`，CT671 已合入，全仓零遗留 P3）
- **分支**：`codex/ct672-serve-asgi-cli-and-ed25519-keyring`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/adapters/http_boundary.py`、`src/veronica/adapters/ed25519_boundary.py`、`src/veronica/cli.py`

## Scope（修改白名单）

1. `plans/CT672_SERVE_ASGI_CLI_AND_ED25519_KEYRING.md`（本切片计划）
2. `plans/README.md`（索引 CT672）
3. `src/veronica/adapters/ed25519_boundary.py`（新增纯 stdlib `load_ed25519_public_keys_file`，防符号链接、校验 JSON `{"keys": {"<kid>": "<64-hex>"}}`）
4. `src/veronica/adapters/http_boundary.py`（新增 `serve_multitenant_asgi`，惰性导入 `uvicorn`，支持 Ed25519 公钥环或 HMAC 双密钥环境变量、`--max-body-bytes` 与优雅关闭）
5. `src/veronica/adapters/__init__.py`（导出 `load_ed25519_public_keys_file` 与 `serve_multitenant_asgi`）
6. `src/veronica/cli.py`（新增 `veronica serve-asgi` 子命令）
7. `tests/integration/test_a2_live_uvicorn_ed25519.py`（新增公钥环正/负/符号链接测试、裸环境缺 `uvicorn` fail-closed 测试及隔离 A2 `tools/runtime/.venv` 实机 `veronica serve-asgi` 子进程 + `httpx` + `SIGTERM` 优雅退出集成测试）
8. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT672）
9. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不修改 `pyproject.toml`（保持 `dependencies = []`），不改变任何正式 Gate 的 `not_executed` 状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误。
- 裸 Apple CPython `3.9.6`、裸 CPython `3.13.16` 及隔离 A2 `tools/runtime/.venv/bin/python` 三环境全绿执行 `tests/integration/test_a2_live_uvicorn_ed25519.py`。
- 检查 `src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0`）。

## 停止条件

- 若裸环境导入失败、实机子进程 `SIGTERM` 未优雅退出、或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏差；全部改动严格落在白名单内，`pyproject.toml` 保持 `dependencies = []`。
- **验证与审查结论**：
  - 裸 Apple CPython `3.9.6`、裸 CPython `3.13.16` 及隔离 A2 `tools/runtime/.venv/bin/python` 三环境全绿（隔离 A2 **4/4 OK `0.97s`**，实证 `veronica serve-asgi` 子进程 Ed25519 公钥环验签与 `SIGTERM` 退出码 `0`）；`git diff --check` 零错误；`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
  - 独立只读审查首审 **PASS（`P1: 0, P2: 0, P3: 0`）**。
- **剩余风险与诚实边界**：
  - 全部正式 Gate 仍保持 `not_executed`。
