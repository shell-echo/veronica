<p align="right"><a href="ARCHITECTURE.md">English</a> · <a href="ARCHITECTURE.zh-CN.md"><strong>简体中文</strong></a></p>

# Veronica 架构设计

Veronica 将领域权威、可执行契约、运行时治理强约束与可选基础设施适配器严格分离，整体遵循单向权威链：

```text
Blueprint (spec/blueprint/) -> Contract (spec/contract/) -> Application (src/veronica/) -> Module (modules/)
```

蓝图负责定义边界与不变量，契约将语义固化为可机检规范，应用与内置模块仅消费上游契约，严禁削弱隔离门禁或改写正式治理状态标志（`prototype_only=true`、`production_approved=false`）。

---

## 五层系统架构图

![Veronica 系统架构总览](assets/architecture.zh-CN.svg)

---

## 受治理执行、崩溃对账与跨语言验证流程

![Veronica 受治理执行、崩溃对账与跨语言验证闭环](assets/lifecycle-and-witness.zh-CN.svg)

---

## 分层与模块职责

| 层次 | 关键源码路径 | 职责说明 |
|---|---|---|
| **接入协议与工作台** | `apps/web/`、`src/veronica/workbench_ui.py`、`src/veronica/cli.py`、`src/veronica/adapters/openai_gateway_boundary.py`、`src/veronica/adapters/mcp_server_boundary.py` | 与 **用户 -> 租户 -> 平台** 身份架构一一对应的 Node.js 26 + Vite 8 四 SPA 套件（`spa/studio` `/`、`spa/tenant-console` `/tenant/`、`spa/control-plane` `/admin/`、`spa/public-surfaces` `/_public/`）与独立 Node 26 BFF（`apps/web/`，服务端 Sig v2、OIDC PKCE + 原生 JWKS、HITL 门禁、`ui-capabilities.manifest.json`、视角收窄 `GET /api/dev/openapi`、挂载于 `/tenant/api-docs` 与 `/admin/api-docs` 的零 CDN 交互式开发文档（默认 4 章定制开发指南 + 后端 OpenAPI 参考 + BFF/SSE 协议）、4 层目录多语言及可复制 `templates/minimal-app/`）、零依赖 CLI OpenAPI 3.1.0 导出（`veronica.cli export-openapi`）、零 CDN 与严格 CSP `/ui` 流式分支工作台、OpenAI Chat Completions（同步与 SSE）与 Responses API（同步/SSE/ASGI WebSocket）代理、MCP HTTP/`stdio` 多版本宿主（`2025-11-25`..`2024-11-05`） |
| **网关与访问边界** | `src/veronica/adapters/http_boundary.py`、`src/veronica/adapters/ed25519_boundary.py`、`src/veronica/adapters/signature_boundary.py`、`src/veronica/adapters/rbac_boundary.py` | HTTP/ASGI/WebSocket 适配、`X-Veronica-Sig-Version: 2` 与 v1 HMAC-SHA256 / 三阶段 Ed25519 验签、防重放 Nonce、面向 **用户（主体）-- 租户（业务层）-- 平台核心层** 的三级 RBAC 鉴权与作用域隔离、有界背压限流（`429`）、`/health`、`/ready`、`/openapi.json` 及零 PII `/metrics` |
| **受治理运行时与控制平面** | `src/veronica/tenant_runtime.py`、`src/veronica/first_loop_runtime.py`、`src/veronica/governed_agent_runner.py`、`src/veronica/adapters/llm_provider_boundary.py`、`src/veronica/module_host.py` | 租户/主体隔离、平台控制平面（`/v1/platform/*`：租户生命周期、动态 RBAC CAS 与防锁死、租户感知 `RoutingLlmProviderAdapter` 与健康探测、预算冻结与恢复、哈希链审计）、8 步工作单闭环、有界 Agent LRU 缓存与 `RUNNING -> DRAINING -> CLOSED` 排水、原子预算预留与租约/纪元防脑裂、工具幂等声明、协作式运行取消与模块 SHA-256 生命周期 |
| **持久化适配器** | `src/veronica/adapters/control_plane_boundary.py`、`src/veronica/adapters/store_boundary.py`、`src/veronica/adapters/platform_state_boundary.py`、`src/veronica/adapters/postgres_store_boundary.py` | SQLite 与 PostgreSQL 18 双后端对等的 `ControlPlaneStorePort`（`tenants`、`rbac_policies`、`model_providers`、`provider_circuit_states`、`model_roles`、`model_offerings`、`offering_telemetry_snapshots`、`routing_rules`、`routing_decision_logs`、`control_plane_audit`）、本地 SQLite WAL（17 个工作单库 + 4 个 Agent 库、`agent_session_entries` 树、`secure_delete` 与证明版本）与分布式 PostgreSQL 18（Agent 表与树节点/意图/声明、共享 CAS 快照、`pg_advisory_lock`、WAL 持久 Nonce） |
| **契约与双语言见证** | `spec/`、`src/veronica/*verifier*.py`、`tools/witness_go/` | 可执行契约套件、Python 离线校验器与零依赖 Go Witness（13 项子命令、孤立代理码位拒绝及 4300 位整数严格跨语言一致性） |
| **非权威可观测性层（`partial`）** | `src/veronica/telemetry/`、`src/veronica/adapters/otlp_codec.py`、`langfuse_projection.py`、`otlp_http_sink.py` | 纯标准库内部 Span 核心、每流隔离 ContextVar、`prod_zero_pii` 闭集与 `dev_whitebox` 脱敏模式、面向业务执行的 fail-open 隔离，以及面向本地或外部 Langfuse v4/v3 与标准 OTLP 后端的 fail-closed 授权导出（详见 [OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md](OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md)） |

---

## RBAC 角色与权限矩阵

配置 `--rbac-policy-file` / `VERONICA_RBAC_POLICY_FILE` 后，系统在租户隔离之上按角色严格鉴权：

| 权限项 | `tenant_admin` | `agent_operator` | `workorder_operator` | `module_operator` | `auditor` |
|---|:---:|:---:|:---:|:---:|:---:|
| 工作单读取 | ✓ | — | ✓ | — | ✓ |
| 工作单执行 | ✓ | — | ✓ | — | — |
| 工作单审计 | ✓ | — | ✓ | — | ✓ |
| 模块发现与读取 | ✓ | — | — | ✓ | ✓ |
| 模块准入 / 弃用 / 吊销 | ✓ | — | — | ✓ | — |
| 模块调用 | ✓ | ✓ | — | ✓ | — |
| 模块审计 | ✓ | — | — | ✓ | ✓ |
| Agent 授权读取 | ✓ | ✓ | — | — | ✓ |
| Agent 授权管理 | ✓ | — | — | — | — |
| Agent 轮次执行与会话擦除 | ✓ | ✓ | — | — | — |
| Agent 账本与擦除审计 | ✓ | ✓ | — | — | ✓ |

注意：`agent_operator` 具备模块调用权限（供 Agent 工具循环与 MCP `tools/call` 使用），但不具备通用模块枚举权限（`module:read` / MCP `tools/list`）。

### 平台控制平面 RBAC（`/v1/platform/*`）

配置 `--platform-admin-policy-file` 后（且强制 `X-Veronica-Sig-Version: 2` 签名），`/v1/platform/*` 启用独立的平台级权限分层（未配置时默认拒绝返回 `403`）：

| 权限项 | `platform_admin` | `platform_auditor` |
|---|:---:|:---:|
| 查看平台概览、租户列表、RBAC 策略与审计账本 | ✓ | ✓ |
| 创建 / 更新 / 冻结（`423`） / 恢复 / 归档（`410`）租户 | ✓ | — |
| 修改平台与租户动态 RBAC 策略（版本 CAS + 防锁死） | ✓ | — |
| 查看与健康探测模型 Provider（`platform:provider:read`） | ✓ | ✓ |
| 注册 / 更新 / 删除模型 Provider（`platform:provider:write`） | ✓ | — |
| 诊断与恢复 / 冻结令牌预算（`platform:budget:recover`） | ✓ | — |

---

## 持久化与一致性模型

- **17 个独立工作单存储**：单个工作单按各自逻辑权威域维护独立 SQLite 库并绑定 `workorder_owner.json` 完整性校验。共享快照拒绝 0 字节 SQLite 载荷，并在快速路径全程持 `SHARED` 读事务核验前后的文件与 WAL 变化，遇并发修改自动回退 SQLite `Online Backup` 与 `PRAGMA quick_check`。
- **Agent 跨独立库崩溃对账（用量账本 ↔ 会话轮次日志）**：调用前先通过原子预算预留表（`agent_budget_reservations`）、单调序列 `turn_id`（`agent_turn_seq`）与租约/纪元锁落盘意图，配合工具幂等声明表（`agent_tool_call_claims`），在用量记账与完成回执之间崩溃或过期租约并发恢复时自动完成幂等对账与超额熔断；来自早期数据库的未完成待决记录升级时保守归类为 `'legacy_unknown'` 并安全回收。
- **分叉树形会话与证明版本 v2 全树加密擦除**：会话采用仅追加树形结构（`agent_session_entries`、`parent_entry_id`、`active_leaf_id`），配合空值安全的 `version` CAS、未闭合工具调用分叉守卫及 `reasoning_content` 三重隔离（严禁进入日志、指标、审计快照或未开启外显字段的客户端响应）。SQLite 删除时开启 `PRAGMA secure_delete = ON`，经 `deleting` -> `deleted` 状态清除全树消息与分支并写入 v2 格式墓碑（`veronica-bp03r2-session-tree-tombstone-v2`，同步落盘 `erasure_proof_version=2` 格式版本号与初始 `erasure_checkpoint_verified=0`），将早期/未验证历史记录保守降级为 `pending`，仅在 `PRAGMA wal_checkpoint(TRUNCATE)` 校验通过后将 `erasure_checkpoint_verified` 置为 `1`。PostgreSQL 同样执行全树原子清理与防篡改 v2 墓碑留存。
- **实时流式、WebSocket 与受控 WebRTC 实时会话代理边界**：Chat Completions、Responses API 与会话轮次均支持纯标准库 SSE 流式传输（配 ASGI 有界队列背压、慢消费者超时与断连取消联动）。`MultiTenantAsgiAdapter` 支持纯标准库 ASGI WebSocket（`scope['type'] == 'websocket'`），握手前强制核验 `Origin`、禁止查询串传密与 `X-Veronica-Sig-Version: 2` 签名（锁定可选 ASGI/PostgreSQL 轮子尚未打包 `websockets`/`wsproto`）。WebRTC 媒体/DataChannel 保持在独立的 **Realtime Session Broker（实时会话代理）** 架构边界之外。
- **规划中的交互式执行与人类接管边界（Planned）**：后续低延迟语音与交互式桌面操控场景将 WebRTC/WebSocket 媒体连接保留在外部 **Realtime Session Broker**，将屏幕捕获、OS 键鼠注入及 Overlay 渲染收敛在外部 **Desktop Control Sandbox**（人类接管与紧急中止在本地沙箱立即停机，不等待跨网络控制面 ACK）。Veronica 自身维持零依赖**治理控制面**定位——规划提供有界会话租约、共享连续预算窗口与检查点（对于无法强制实施累计消费上限的无界客户端直连流，拒绝宣称严格硬预算保证）、单调递增的 `ControlEpoch` 接管屏障与一次性 `ActionPermit`、分离观察/引导/输入权限的 RBAC 矩阵以及原始音视频零内核持久化与隐私隔离——上述能力须遵循 `Blueprint -> Contract` 治理并完成独立验证后方可启用。
- **PostgreSQL 18 多副本生产形态**：使用租户/工作单及 Grant 粒度的 `pg_advisory_lock` / `pg_advisory_xact_lock` 实现跨副本互斥，使用乐观 CAS 版本控制共享状态快照，并在事务级建议锁下保证 Nonce 有界容量约束与启动/就绪持久表校验。

---

## 核心安全不变量

1. **双栈零强制依赖**：核心 Python 运行时（`pyproject.toml`）与 Go 离线校验器（`tools/witness_go/go.mod`）不依赖任何第三方包；`uvicorn`、`cryptography`、`httpx` 与 `asyncpg` 严格隔离在可选适配器中。
2. **启动与探针 Fail-Closed**：HMAC 密钥校验先于 PostgreSQL Nonce 线程创建；全零 Ed25519 公钥、符号链接、认证模式下的存量 `UNLOGGED` Nonce 表、开启 `VERONICA_REQUIRE_EXTERNAL_LLM=1` 时缺失外置 LLM 地址以及就绪探针临时文件删除失败均直接拒绝并无泄漏清理后台资源。
3. **`RUNNING -> DRAINING -> CLOSED` 在途操作平滑排水**：`MultiTenantPlatformRuntime.close(drain_timeout_seconds=...)` 立即切换至 `DRAINING` 并拒绝新请求，在有界超时内等待在途操作（含流式 SSE、WebSocket 与嵌套工具循环）完成；若超时仍有未结束租约则安全停留在 `DRAINING` 状态而不粗暴销毁底层存储，全部排水完成后再单次关闭资源。
4. **诚实门禁边界**：工程自检仅产出客观候选证据，绝不自动篡改 `FORMAL_CONTRACT_GATE_PASSED`、`APPLICATION_DEPENDENCY_LOCK_PASSED`、`PLATFORM_INTEGRATION_GATE_PASSED` 或 `PRODUCTION_APPROVED` 等正式治理标志。
