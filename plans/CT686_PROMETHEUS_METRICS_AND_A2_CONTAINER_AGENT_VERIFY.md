# CT686 零 PII Prometheus 指标导出与方案 A2 只读容器 Agent Tool-Calling / `SIGKILL` 实机验真

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方案 A2 可观测性与容器实测补齐（在多租户 HTTP 与 ASGI 运行时新增零 PII 标准 Prometheus 文本指标导出 `GET /metrics?format=prometheus` / `Accept: text/plain`，并在本机 Docker `--read-only` 实跑 `Dockerfile.a2` 容器验证 Ed25519 `/agent/tool-turns` + Prometheus + `SIGKILL` 冷启恢复 + Go Witness 跨语言验真；非正式 Gate 声明）
- **基线**：`50b9ca07`（`main`，CT685 已合入，全仓零遗留 P3）
- **分支**：`codex/ct686-prometheus-metrics-and-a2-container-agent-verify`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/tenant_runtime.py`
  - `src/veronica/adapters/http_boundary.py`
  - `Dockerfile.a2`

## Scope（修改白名单）

1. `plans/CT686_PROMETHEUS_METRICS_AND_A2_CONTAINER_AGENT_VERIFY.md`（本切片计划）
2. `plans/README.md`（索引 CT686）
3. `src/veronica/tenant_runtime.py`（新增纯 stdlib `render_prometheus_metrics(snapshot)`，在 `_make_multitenant_handler` 支持 `GET /metrics?format=prometheus` 或 `Accept: text/plain` 返回标准 Prometheus `0.0.4` 文本指标，严格零 PII 且受 `--require-hmac` 验签保护，保持默认 JSON 100% 兼容）
4. `src/veronica/adapters/http_boundary.py`（为 `HttpAdapterResponse` 新增 `text_response`，在 `MultiTenantAsgiAdapter` 同步支持 `GET /metrics?format=prometheus` 与 `Accept: text/plain`，受 HMAC/Ed25519 签名保护）
5. `tests/integration/test_asgi_adapter.py`（新增 Prometheus 文本导出、未验签 `401`、零租户 PII、计数精确性与诚实 `veronica_formal_gate_passed 0` 指标断言）
6. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT686）
7. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不引入任何第三方运行时依赖（保持 `pyproject.toml: dependencies = []`）。
- 不修改 `spec/`、`Dockerfile`、根 `.dockerignore`。
- 不改变任何正式 Gate 的 `not_executed` 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `tests.integration.test_asgi_adapter`、`tests.integration.test_multitenant_runtime`、`tests.integration.test_governed_agent_runner`、`tests.integration.test_a2_live_uvicorn_ed25519` 全绿。
- 本机 Docker 实机构建并运行 `Dockerfile.a2`（`--read-only --cap-drop=ALL --security-opt=no-new-privileges`），实测 Ed25519 签名的 `/agent/grants` → `/agent/tool-turns`（B08 `echo_governed_module`）→ `/agent/audit` → `/metrics?format=prometheus` → `SIGKILL` → 冷启后 `/agent/audit` 摘要逐字节一致并由独立 Go Witness 二进制验真 `verified: true`。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0`）。

## 停止条件

- 若 Prometheus 指标出现租户/主体/工单 PII 泄漏、未验签可读取、或容器 `SIGKILL` 后审计摘要漂移、或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- **验证记录**：
  - Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `test_asgi_adapter`、`test_governed_agent_runner`、`test_a2_live_uvicorn_ed25519` 均为 **16 项 OK（3 项隔离 A2 预期跳过）**；隔离 A2 `tools/runtime/.venv` 执行 **16/16 OK（`3.33s`）**。
  - 本机 Docker `29.9.2` 实机构建并运行 `Dockerfile.a2`（`--read-only --cap-drop=ALL --security-opt=no-new-privileges`），实测 Ed25519 签名的 `/agent/grants` → `/agent/tool-turns`（B08 `echo_governed_module`）→ `/metrics?format=prometheus`（零租户 PII）→ `SIGKILL` → 冷启后 `/agent/audit` 摘要（`sha256:5e70505f...`）逐字节一致并由独立 Go Witness 验真 `verified: true`。
  - 未参与修改的独立只读审查者（`CT686 Independent Reviewer`）审查精确候选 commit `88a08bf44ad91ef43dab9306666cfe09abf6e1f2`，结论 **APPROVE（`P1=0, P2=0, P3=2`）**。
- **剩余低风险 P3（统一转入 CT687 闭环清零）**：
  1. 将 `test_asgi_adapter.py` 中 Prometheus 测试拆分为独立测试方法并补齐 ASGI `__call__`（`query_string=b'format=prometheus'`）校验。
  2. 将 `gauge` 类型指标 `veronica_tenants_total` / `veronica_work_orders_total` 规范为 OpenMetrics 1.0 兼容的 `veronica_tenants_count` / `veronica_work_orders_count`。
- **成熟度诚实边界**：本切片仅交付 AP00 方案 A2 可观测性与只读容器实测，不构成正式 Gate 签发或 `ProductionApproval`。
