# CT719：真实 DeepSeek + Docker PostgreSQL A3 会话 + 浏览器工作台 UI 端到端实测与 CT716–CT719 全仓总封板

## 1. Scope

- 为 `tests/integration/test_postgres_store_adapter.py` 增补方案 A3 PostgreSQL 持久化多轮会话与 BP03R2 删除墓碑实机测试 `test_live_postgres_sessions_cold_reconnect_and_bp03r2_erasure`（在配置 `VERONICA_TEST_POSTGRES_DSN` 且安装 `asyncpg` 时执行），并在本机 Docker `postgres:16-alpine` 容器实机跑通：
  - 创建持久化会话 → 多轮工具调用写入 `bp01_agent_session_messages` → 冷重连读取完整历史 → BP03R2 显式擦除删除全部消息并留存不可变 `tombstone_digest` → 擦除后再次执行会话轮次严格 `PermissionError('agent-session-deleted')` 阻断 → 导出 3 库审计快照经 Python & Go Witness 离线验真。
- 实机运行 **4 项端到端实证**（全仓零密钥入库，API Key 仅通过临时环境变量注入并实时清理）：
  1. **Docker `postgres:16-alpine` 方案 A3 会话实机测试**：在 `Dockerfile.a3` / `asyncpg` 环境对本机 `postgres:16-alpine` 执行 `test_postgres_store_adapter` 全量实测。
  2. **真实 DeepSeek API 多轮会话 + CT717 沙箱 B08 模块实测**：临时注入 `VERONICA_LLM_BASE_URL=https://api.deepseek.com`（由 `OpenAICompatibleHttpAdapter` 自动拼接 `/chat/completions`）、`VERONICA_LLM_API_KEY` 与沙箱目录 `VERONICA_WORKSPACE_SEARCH_ROOT`，执行 2 轮有状态会话并真实触发 `workspace_search_module` 与 `json_policy_eval_module`，导出 `agent_audit.json` 与 `module_audit.json` 经双版 Python 与零外部依赖 Go `1.26.10` Witness 离线跨语言验真 `verified: true`，并执行 BP03R2 擦除验真墓碑与字节级擦除。
  3. **真实浏览器工作台 UI (`GET /ui`) 端到端交互实测**：本地启动 Veronica 多租户服务（带沙箱 `VERONICA_WORKSPACE_SEARCH_ROOT`），由独立浏览器实机访问 `http://127.0.0.1:<port>/ui`，端到端验证 `/health` & `/ready` 绿色状态条、诚实 r36 成熟度披露横幅、RBAC 与 B08 模块准入、签发 BP03 Grant、创建会话、勾选 B08 工具发送多轮对话、导出防篡改审计快照并点击一键 BP03R2 物理擦除留存墓碑，留存视觉截图并停服清理。
  4. **CT716–CT719 全仓双版总封板**：双版 Python（`3.9.6` & `3.13.16`，`-B -W default`）全 5 套核心 **19/19** + 全 23 套集成测试 + Go `1.26.10` Witness **8/8 PASS** + 跨语言 **2/2 OK** + 隔离 A2 实机套件 + 无 `.git` 跨版本逐字节一致 `verify-reproducible` + `verify-kernel-freeze-chain`。
- 同步更新 `docs/DEPLOYMENT_PROTOTYPE.md`（更新 OpenAPI 3.1 路径数 `18 -> 22`，新增 §13 持久化多轮会话、CT717 沙箱 B08 工具模块与 CT718 零 CDN 内置工作台 UI 使用文档）。

## 2. Non-goals

- 严禁将任何 API Key、数据库密码、私钥或临时实测密钥写入仓库 tracked 文件或 Git 历史。
- 不修改 `spec/contract/source_inputs/`、不引入默认第三方依赖（保持 `pyproject.toml: dependencies = []` 与 `tools/witness_go/go.mod` 零 `require`）、不变更 8 项诚实成熟度标志。

## 3. 适用权威输入与所有权边界

- 执行基线：CT718 合入后的 `main` 基线（分支 `codex/ct719-live-deepseek-postgres-a3-ui-e2e-seal`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`docs/DEPLOYMENT_PROTOTYPE.md`、`tests/integration/test_postgres_store_adapter.py`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT719_LIVE_DEEPSEEK_POSTGRES_A3_UI_E2E_SEAL.md`
  - `STATUS.md`
  - `tests/integration/test_postgres_store_adapter.py`
  - `docs/DEPLOYMENT_PROTOTYPE.md`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / 受治理 Agent 产品闭环（CT716–CT719 第 4 片收官总封板，非正式 Gate 声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、全仓零密钥泄漏扫描。
2. 4 项真实端到端实测（Docker Postgres A3 会话、真实 DeepSeek + CT717 B08 模块 + Go Witness 跨语言验真、真实浏览器 `/ui` E2E、全仓双版 5 核心 + 23 集成 + Go 8/8 + 隔离 A2 + 无 `.git` `verify-reproducible`）。
3. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：任何密钥泄漏、任一实测或双版回归失败、Go Witness 验真不通过、浏览器交互异常或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **4 项端到端实测与全仓封板记录**：
  1. **真实 DeepSeek API 多轮会话 + CT717 沙箱 B08 模块 + Python/Go 跨语言验真**：临时注入环境变量实跑 `deepseek-chat` 2 轮有状态会话，第 1 轮真实调用 `workspace_search_module`（`1,457` tokens）定位沙箱目标文件 `release_notes.txt`，第 2 轮真实调用 `json_policy_eval_module`（`2,395` tokens，共 `8` 条消息持久化）返回精确规范摘要；导出 `agent_audit.json`（`sha256:9aa8be96...`，4 轮完成、`3,852` tokens）与 `module_audit.json`（`sha256:d62533d5...`，4 模块）经 Python `3.13.16` 与零外部依赖 Go `1.26.10` Witness 离线验真全部 `verified: true`；执行 BP03R2 擦除（`erased_message_count = 8`、`tombstone_digest = sha256:fa0c9526...`）并逐字节核验磁盘 `bp01_agent_sessions.sqlite` 零残留敏感标记，全仓扫描零密钥泄漏。
  2. **本机 Docker `postgres:16-alpine` + `Dockerfile.a3` 方案 A3 会话实机测试**：实跑 `tests.integration.test_postgres_store_adapter` 全套 **6/6 OK（`0.297s`）**（含新增 `test_live_postgres_sessions_cold_reconnect_and_bp03r2_erasure` 覆盖多轮写入、冷重连读取、BP03R2 擦除与不可变墓碑、擦除后 `PermissionError('agent-session-deleted')` 及 3 库审计快照验真），容器与临时镜像已清理。
  3. **独立浏览器工作台 UI (`GET /ui`) 端到端实测**：本地启动 `veronica serve-multitenant`（带沙箱 `VERONICA_WORKSPACE_SEARCH_ROOT`），独立浏览器访问 `http://127.0.0.1:18719/ui` 完成 `/health` & `/ready` 双绿灯、诚实 r36 8 项成熟度横幅、B08 模块准入、BP03 Grant 签发与实时预算条更新、持久化会话对话（未准入/非法参数 B08 工具 fail-closed `403`/`400`，合规轮次 `200` `tokens=15`）、防篡改审计导出（`sha256:e56c25ad...` + 正确位置参数 Go Witness 命令）与一键 BP03R2 擦除（`state: deleted` + 不可变墓碑 `sha256:608b3a7d...`），零 JS 控制台报错并已停止测试进程。
  4. **CT716–CT719 全仓双版总封板**：双版 Python（Apple `3.9.6` & `mise` `3.13.16`，`-B -W default`）全 5 套核心 **19/19 OK** + 全 23 套集成 + Go 跨语言 **104/104 OK**（含 7 项按条件跳过的外部 PG/A2 专测）；Go `1.26.10` Witness **8/8 PASS**；隔离 A2 `uvicorn` + Ed25519 + Workbench **8/8 OK**；无 `.git` `verify-reproducible` 跨版本逐字节一致（`source_tree_digest = sha256:2239cc48...`，`481` 文件）；`verify-kernel-freeze-chain` 跨版本输出 SHA-256 一致（`214e8c29...`）；独立只读审查终审 **`P1=0, P2=0, P3=0`**。
- **剩余风险**：
  - 全部 8 项 subject 级诚实标志（`formal_contract_gate_passed = False`、`production_approved = False`、`original_parents_open = 8600`、`r36_49_formal_status = 'not_executed'` 等）严格维持未变更；真实生产部署前仍需完成目标环境正式 Gate 验收与授权负责人生产批准。
