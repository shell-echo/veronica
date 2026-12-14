# CT679 方向 2 零 P3 封板、实机 `uvicorn` + Ed25519 `/agent/*` 验真与全 18 套双版全量回归

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方向 2（关闭 CT678 剩余 2 项低风险 P3，补齐实机 `uvicorn` + `httpx` + Ed25519 `/agent/*` 端到端验真，并完成全 18 套集成 / 5 套核心双版全量回归零 P3 封板；非正式 Gate 声明）
- **基线**：`a201d959`（`main`，CT678 已合入）
- **分支**：`codex/ct679-direction2-zero-p3-seal-and-full-regression`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `plans/CT678_MULTITENANT_AGENT_LLM_ENDPOINTS_AND_P3_CLOSURE.md`

## Scope（修改白名单）

1. `plans/CT679_DIRECTION2_ZERO_P3_SEAL_AND_FULL_REGRESSION.md`（本切片计划）
2. `plans/README.md`（索引 CT679）
3. `src/veronica/governed_agent_runner.py`（关闭 CT678 P3-3：`execute_turn` 校验 `res.response_digest` 满足 `sha256:<64-hex>` 格式）
4. `src/veronica/tenant_runtime.py`（关闭 CT678 P3-3：`execute_agent_turn` 返回体统一附带 `'maturity': _honest_maturity()`）
5. `tests/integration/test_governed_agent_runner.py`（关闭 CT678 P3-2：补齐 `bytes` `allowed_models`、`_next_turn_id` 跨库 `usage_max_seq > turn_max_seq`、符号链接次库初始化清理、畸形 `response_digest` 拦截、`turns` 响应 `maturity` 字段断言，以及隔离 A2 环境下实机 `uvicorn` + `httpx` + Ed25519 `/agent/{grants,turns,audit,revoke}` TCP 全链验真）
6. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT679）
7. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不引入任何第三方运行时依赖（保持 `pyproject.toml: dependencies = []`）。
- 不修改 `spec/`、`Dockerfile`、根 `.dockerignore`。
- 不改变任何正式 Gate 的 `not_executed` 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- Apple CPython `3.9.6` & CPython `3.13.16` 双版全量回归：5 套核心 + 全 18 套集成 + `verify-reproducible` + `verify-lock-baseline --runtime-lock` 全绿且跨版本摘要一致。
- 隔离 A2 `tools/runtime/.venv/bin/python` 实跑 `tests.integration.test_governed_agent_runner`（含实机 `uvicorn` + `httpx` + Ed25519 `/agent/*` 全链）与 `tests.integration.test_a2_live_uvicorn_ed25519` 全绿。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若双版全量回归或实机 `uvicorn` + Ed25519 任一用例失败，或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- **验证记录**：
  - Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版全量回归全绿：5 套核心 **19/19 OK** + 全 18 套集成 **74/74 OK**（3 项隔离 A2 预期跳过）+ `verify-reproducible`（`file_count = 471`，`evidence_bundle_digest = sha256:9f5b303f...` 跨版本逐字节一致）+ `verify-lock-baseline --require-artifacts --runtime-lock tools/runtime/requirements.a2.lock.json` 跨版本逐字节一致。
  - 隔离 A2 `tools/runtime/.venv/bin/python` 实跑 `test_governed_agent_runner` + `test_a2_live_uvicorn_ed25519` **11/11 OK（`1.58s`）**，实机通过真实 `uvicorn` + `httpx` + Ed25519 `/agent/{grants,turns,audit,revoke}` TCP 全链验真。
  - `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
  - 未参与修改的独立只读审查者（`CT679 Independent Reviewer`）审查精确候选 commit `4433a1ade19205e3df7b8b1e22db2ab4f7cfd432`，确认 CT678 剩余 2 项 P3 全部闭环，结论 **APPROVE（`P1=0, P2=0, P3=0`）**。
- **剩余风险**：全仓零遗留 P3；方向 2（真实 LLM Provider + 受治理 Agent LLM 业务闭环）零 P3 封板。正式 C7 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate` 与 `ProductionApproval` 仍保持诚实 `not_executed`。
