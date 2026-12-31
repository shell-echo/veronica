<p align="right"><a href="ARCHITECTURE.md">English</a> · <a href="ARCHITECTURE.zh-CN.md"><strong>简体中文</strong></a></p>

# Veronica 架构设计

Veronica 将领域规则、可执行契约、运行时治理与可选基础设施适配器严格分离，遵循单向架构权威顺序：

```text
Blueprint (spec/blueprint/) -> Contract (spec/contract/) -> Application (src/veronica/) -> Module (modules/)
```

上游蓝图与契约定义隔离边界与默认拒绝（fail-closed）安全规则；应用层与内置模块只消费锁定契约，严禁削弱安全门禁或篡改正式治理标志（`prototype_only=true`、`production_approved=false`）。

---

## 五层系统架构图

![Veronica 系统架构总览](assets/architecture.zh-CN.svg)

---

## 受治理执行、崩溃对账与跨语言验证流程

![Veronica 受治理执行、崩溃对账与跨语言验证闭环](assets/lifecycle-and-witness.zh-CN.svg)

---

## 分层与模块职责

| 层次 | 关键源码路径 | 核心职责 |
| :--- | :--- | :--- |
| **接入协议与 Web 套件** | `apps/web/`、`workbench_ui.py`、`cli.py`、`adapters/openai_gateway_boundary.py`、`adapters/mcp_server_boundary.py` | 四 SPA Web 套件（`studio`、`tenant-console`、`control-plane`、`public-surfaces`）+ 零依赖 Node 26 BFF 与内置开发文档；CLI `export-openapi`；零 CDN `/ui` 工作台；OpenAI 网关；MCP HTTP/`stdio` 宿主 |
| **网关与访问边界** | `adapters/http_boundary.py`、`ed25519_boundary.py`、`signature_boundary.py`、`rbac_boundary.py` | HTTP/ASGI/WebSocket 适配、Sig v2 与 HMAC/Ed25519 验签、防重放 Nonce、**用户 → 租户 → 平台** 三级 RBAC、背压限流（`429`）、探针（`/health`、`/ready`）、`/openapi.json` 及零 PII `/metrics` |
| **受治理运行时与控制平面** | `tenant_runtime.py`、`first_loop_runtime.py`、`governed_agent_runner.py`、`adapters/llm_provider_boundary.py`、`module_host.py` | 租户/主体隔离、`/v1/platform/*` 控制平面（租户生命周期、动态 RBAC、模型路由、预算恢复、审计账本）、工作单闭环、原子预算预留、运行取消与模块 SHA-256 生命周期 |
| **持久化适配器** | `adapters/control_plane_boundary.py`、`store_boundary.py`、`platform_state_boundary.py`、`postgres_store_boundary.py` | SQLite 与 PostgreSQL 18 双后端控制平面存储、按领域隔离的本地 SQLite WAL 与可验证擦除，以及支持共享快照、分布式锁与 WAL 持久 Nonce 的 PostgreSQL 18 |
| **契约与双语言见证** | `spec/`、`src/veronica/*verifier*.py`、`tools/witness_go/` | 可执行契约套件、Python 离线校验器与零依赖 Go Witness（13 项子命令，规范 JSON 逐字节对齐） |
| **可观测性层（`partial`）** | `src/veronica/telemetry/`、`adapters/otlp_codec.py`、`langfuse_projection.py`、`otlp_http_sink.py` | 纯标准库 Span 核心、每流上下文隔离、零 PII 生产/脱敏调试模式、业务 fail-open 与导出 fail-closed 授权（[详见指南](OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md)） |

---

## RBAC 角色与权限矩阵

### 租户级 RBAC（`--rbac-policy-file` / `VERONICA_RBAC_POLICY_FILE`）

每次租户请求均先做强制租户边界隔离，再按角色校验细粒度权限：

| 权限项 | `tenant_admin` | `agent_operator` | `workorder_operator` | `module_operator` | `auditor` |
| :--- | :---: | :---: | :---: | :---: | :---: |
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

> **说明**：`agent_operator` 拥有模块调用权限（供 Agent 工具循环与 MCP `tools/call` 使用），但不拥有模块目录枚举权限（`module:read` / MCP `tools/list`），避免越权探测租户模块清单。

### 平台控制平面 RBAC（`/v1/platform/*`）

通过 `--platform-admin-policy-file` 启用且强制要求 `X-Veronica-Sig-Version: 2` 签名（未配置时默认 `403` 拒绝）：

| 权限项 | `platform_admin` | `platform_auditor` |
| :--- | :---: | :---: |
| 查看平台概览、租户列表、RBAC 策略与审计账本 | ✓ | ✓ |
| 创建 / 更新 / 冻结（`423`） / 恢复 / 归档（`410`）租户 | ✓ | — |
| 修改平台与租户动态 RBAC 策略（乐观锁 CAS + 防锁死） | ✓ | — |
| 查看与健康探测 Provider、模型定位/供给与模拟路由（`platform:provider:read`） | ✓ | ✓ |
| 管理 Provider、模型定位、供给目录与自动路由规则（`platform:provider:write`） | ✓ | — |
| 诊断与恢复 / 冻结令牌预算（`platform:budget:recover`） | ✓ | — |

---

## 持久化与一致性模型

### 按领域隔离的工作单存储
- 每个工作单按逻辑权威域维护独立 SQLite 库，并通过 `workorder_owner.json` 校验归属完整性。
- 共享快照读取时校验非空 SQLite 载荷，遇并发写入自动回退 SQLite 在线备份（`Online Backup`）并运行 `PRAGMA quick_check`。

### Agent 预算安全与崩溃自动对账
- 调用模型前先写入原子预算预留（`agent_budget_reservations`）、分配单调递增 `turn_id`（`agent_turn_seq`），并通过工具幂等表（`agent_tool_call_claims`）防止重复执行工具。
- 并发租约与纪元编号防止卡顿或崩溃后滞后的旧工作进程覆盖新轮次或绕过硬预算熔断。
- 若在用量记账与完成回执之间发生进程崩溃，重启后会自动对照待决轮次与用量账本完成幂等对账，不重复扣费。

### 分叉会话、推理隔离与可验证擦除
- **树形会话**：会话条目以仅追加树结构保存（`agent_session_entries`、`parent_entry_id`、`active_leaf_id`），配合乐观锁版本号（CAS）保证并发分支切换安全。
- **推理过程隔离**：模型思考过程（`reasoning_content`）严格隔离，绝不进入日志、监控指标、审计快照或未显式请求的客户端响应。
- **可验证会话擦除**：
  - **SQLite**：经 `deleting -> deleted` 状态转换，开启 `PRAGMA secure_delete = ON` 覆写释放页，清空整棵会话树并落盘防篡改墓碑，最后核验 `PRAGMA wal_checkpoint(TRUNCATE)`。若活跃读事务阻塞 WAL 截断，则拒绝返回完成并标记 `checkpoint-pending`，待释放后重试即可完成。
  - **PostgreSQL**：在事务内清空提示词、推理内容与树节点，并写入防篡改逻辑墓碑（`postgresql-logical-delete-tombstone`）。

### 实时流式与外置交互媒体边界
- **SSE 与 ASGI WebSocket**：Chat Completions、Responses API 与会话轮次均支持纯标准库 SSE 流式传输（有界队列背压与断连取消联动）。`MultiTenantAsgiAdapter` 同步提供纯标准库 ASGI WebSocket（校验 `Origin`、禁止查询串传密与 Sig v2 签名；生产网络传输需外配支持 WS 的 ASGI 服务器）。
- **规划中的外置交互边界**：未来低延迟语音/WebRTC 留在外部 **Realtime Session Broker**，桌面截屏与键鼠操作留在外部 **Desktop Control Sandbox**（本地立即急停）。Veronica 保持零依赖治理控制面，负责租约、连续预算检查点、接管屏障与原始媒体零落盘。

### PostgreSQL 18 多副本高可用
- 通过租户/工作单与授权粒度的 PostgreSQL 建议锁（`pg_advisory_lock` / `pg_advisory_xact_lock`）实现跨副本互斥，使用乐观锁（CAS）控制共享状态快照，并在签名启动与 `/ready` 探针中校验 WAL 持久防重放 Nonce 表。

---

## 核心安全不变量

1. **双栈零强制依赖**：Python 核心运行时（`pyproject.toml`）与 Go 离线校验器（`tools/witness_go/go.mod`）不依赖任何第三方包；`uvicorn`、`cryptography`、`httpx`、`asyncpg` 严格隔离在适配器边界之后。
2. **启动与探针默认拒绝（Fail-Closed）**：非法 HMAC 密钥、全零或符号链接 Ed25519 公钥环、签名模式下未迁移的 `UNLOGGED` Nonce 表，或启用 `VERONICA_REQUIRE_EXTERNAL_LLM=1` 却缺失外部模型地址时，均直接拒绝启动或就绪且不泄漏线程与连接。
3. **优雅停机排水（`RUNNING -> DRAINING -> CLOSED`）**：调用 `MultiTenantPlatformRuntime.close()` 后立即拒绝新请求，在有界超时内等待在途请求与 SSE 流自然结束，确认排水完成后再关闭底层存储。
4. **诚实门禁边界**：工程自检仅产出客观候选证据，绝不自动改写 `FORMAL_CONTRACT_GATE_PASSED`、`PRODUCTION_APPROVED`、`prototype_only` 等正式治理标志。
