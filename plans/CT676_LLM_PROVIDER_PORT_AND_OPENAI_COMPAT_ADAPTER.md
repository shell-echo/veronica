# CT676 框架无关 `LlmProviderPort` 隔离边界与 OpenAI 兼容 HTTP Provider Adapter

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方向 2（真实 LLM Provider 接入第一步：在 `src/veronica/adapters/` 建立零私有 SDK 对象泄漏的 `LlmProviderPort` 与 OpenAI 兼容 HTTP 适配器，并归一化 `LlmUsageRecord` 对接 BP03R1 账务；非正式 Gate 声明）
- **基线**：`d33b985e`（`main`，CT675 已合入，全仓零遗留 P3）
- **分支**：`codex/ct676-llm-provider-port-and-openai-compat-adapter`
- **适用权威输入**：
  - 根 `AGENTS.md`（外部依赖与协议：SDK 对象不得进入公共 Schema 或领域事实，Adapter 边界隔离）
  - `docs/REFERENCES.md`、`STATUS.md`
  - `src/veronica/adapters/__init__.py`

## Scope（修改白名单）

1. `plans/CT676_LLM_PROVIDER_PORT_AND_OPENAI_COMPAT_ADAPTER.md`（本切片计划）
2. `plans/README.md`（索引 CT676）
3. `src/veronica/adapters/llm_provider_boundary.py`（新增纯 stdlib `LlmMessage`、`LlmCompletionRequest`、`LlmUsageRecord`、`LlmCompletionResponse`、`LlmProviderPort`、`OpenAICompatibleHttpAdapter` 与 `DeterministicStubLlmAdapter`）
4. `src/veronica/adapters/__init__.py`（导出 LLM Provider 端口与适配器）
5. `tests/integration/test_llm_provider_adapter.py`（新增双版 Python 本地环回真实 OpenAI Wire 协议集成测试、零密钥泄漏错误测试、非环回明文 HTTP 拒绝、响应体上限与归一化用量账务测试）
6. `.github/workflows/veronica-ci.yml`（将 `tests.integration.test_llm_provider_adapter` 纳入双版 CI，共 17 套集成）
7. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT676）
8. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不引入任何第三方 LLM SDK（保持 `pyproject.toml: dependencies = []`），不在仓库中存放任何真实 API Key。
- 不改变任何正式 Gate 的 `not_executed` 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误。
- Apple CPython `3.9.6` & CPython `3.13.16` 双版执行 `tests/integration/test_llm_provider_adapter.py` 全绿。
- 检查 `src/veronica/` 零 `unittest`/`pytest`/`test_` 导入与 `.github/workflows/veronica-ci.yml` YAML 校验通过。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0`）。

## 停止条件

- 若出现 API Key 泄漏至错误/日志/摘要、或双版测试失败、或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏差；全部改动严格落在白名单内，`pyproject.toml` 保持 `dependencies = []`。
- **验证与审查结论**：
  - Apple CPython `3.9.6` & CPython `3.13.16` 双版执行 `tests/integration/test_llm_provider_adapter.py` 均为 **3/3 OK**；`git diff --check` 零错误；`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入；`.github/workflows/veronica-ci.yml` YAML 校验通过（共 17 套集成）。
  - 独立只读审查首审 **PASS（`P1: 0, P2: 0, P3: 0`）**。
- **剩余风险与诚实边界**：
  - 全部正式 Gate 仍保持 `not_executed`。
