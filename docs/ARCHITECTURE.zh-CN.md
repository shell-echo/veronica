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
| **接入协议与工作台** | `src/veronica/workbench_ui.py`、`src/veronica/adapters/openai_gateway_boundary.py`、`src/veronica/adapters/mcp_server_boundary.py` | 零 CDN 与严格 CSP `/ui` 工作台、OpenAI 非流式受治理代理子集、MCP HTTP/`stdio` 双传输宿主 |
| **网关与访问边界** | `src/veronica/adapters/http_boundary.py`、`src/veronica/adapters/ed25519_boundary.py`、`src/veronica/adapters/signature_boundary.py`、`src/veronica/adapters/rbac_boundary.py` | HTTP/ASGI 适配、HMAC-SHA256 与三阶段 Ed25519 请求验签、防重放 Nonce、RBAC 鉴权、`/health`、`/ready`、`/openapi.json` 及零 PII `/metrics` |
| **受治理运行时** | `src/veronica/tenant_runtime.py`、`src/veronica/first_loop_runtime.py`、`src/veronica/governed_agent_runner.py`、`src/veronica/module_host.py` | 租户/主体隔离、8 步工作单闭环、有界 Agent LRU 缓存与可重入关闭排水、组合令牌预算熔断、崩溃对账、模块 SHA-256 准入与生命周期 |
| **持久化适配器** | `src/veronica/adapters/store_boundary.py`、`src/veronica/adapters/platform_state_boundary.py`、`src/veronica/adapters/postgres_store_boundary.py` | 本地 SQLite WAL（17 个工作单库 + 4 个 Agent 库 + `secure_delete` 与证明版本）与分布式 PostgreSQL 16（Agent 5 张表、共享 CAS 快照、`pg_advisory_lock`、WAL 持久 Nonce） |
| **契约与双语言见证** | `spec/`、`src/veronica/*verifier*.py`、`tools/witness_go/` | 可执行契约套件、Python 离线校验器与零依赖 Go Witness（13 项子命令、孤立代理码位拒绝及 4300 位整数严格跨语言一致性） |

---

## RBAC 角色与权限矩阵

配置 `--rbac-policy-file` / `VERONICA_RBAC_POLICY_FILE` 后，系统在租户隔离之上按角色严格鉴权：

| 权限项 | `tenant_admin` | `agent_operator` | `auditor` |
|---|:---:|:---:|:---:|
| 工作单读取 | ✓ | — | ✓ |
| 工作单执行 | ✓ | — | — |
| 工作单审计 | ✓ | — | ✓ |
| 模块发现与读取 | ✓ | — | ✓ |
| 模块准入 / 弃用 / 吊销 | ✓ | — | — |
| 模块调用 | ✓ | ✓ | — |
| 模块审计 | ✓ | — | ✓ |
| Agent 授权读取 | ✓ | ✓ | ✓ |
| Agent 授权管理 | ✓ | — | — |
| Agent 轮次执行与会话擦除 | ✓ | ✓ | — |
| Agent 账本与擦除审计 | ✓ | ✓ | ✓ |

注意：`agent_operator` 具备模块调用权限（供 Agent 工具循环与 MCP `tools/call` 使用），但不具备通用模块枚举权限（`module:read` / MCP `tools/list`）。

---

## 持久化与一致性模型

- **17 个独立工作单存储**：单个工作单按各自逻辑权威域维护独立 SQLite 库并绑定 `workorder_owner.json` 完整性校验。共享快照拒绝 0 字节 SQLite 载荷，并在快速路径全程持 `SHARED` 读事务核验前后的文件与 WAL 变化，遇并发修改自动回退 SQLite `Online Backup` 与 `PRAGMA quick_check`。
- **Agent 跨独立库崩溃对账（`BP03R1` ↔ `BP01`）**：用量账本（`BP03R1`）与轮次回执（`BP01`）分别提交于独立存储；调用前先落盘待决（Pending）意图，若在用量记账后与完成回执写入之间进程中断，系统会在后续轮次或审计导出时自动完成幂等对账与超额结算。
- **证明版本化会话擦除**：SQLite 会话删除开启 `PRAGMA secure_delete = ON`，先写入待确认墓碑（`erasure_checkpoint_verified=0`、`erasure_proof_version=0`），若遇旧读事务阻塞 `PRAGMA wal_checkpoint(TRUNCATE)` 则 fail-closed 报错并保留 `sqlite-logical-delete-checkpoint-pending`；从早期或中间未带证明版本的数据库升级后，历史已删除墓碑同样安全重设为 pending，待读事务释放并重试完成截断检查点后才写入证明版本 `1` 并返回完整擦除回执。PostgreSQL 模式则执行记录清除与防篡改逻辑墓碑（`postgresql-logical-delete-tombstone`）。
- **PostgreSQL 16 多副本（Option A3）**：使用租户/工作单粒度的 `pg_advisory_lock` 实现跨副本互斥，使用乐观 CAS 版本控制共享状态快照，并在 `pg_advisory_xact_lock` 下保证 Nonce 有界容量约束与启动/就绪持久表校验。

---

## 核心安全不变量

1. **双栈零强制依赖**：核心 Python 运行时（`pyproject.toml`）与 Go 离线校验器（`tools/witness_go/go.mod`）不依赖任何第三方包；`uvicorn`、`cryptography`、`httpx` 与 `asyncpg` 严格隔离在可选适配器中。
2. **启动与探针 Fail-Closed**：HMAC 密钥校验先于 PostgreSQL Nonce 线程创建；全零 Ed25519 公钥、符号链接、认证模式下的存量 `UNLOGGED` Nonce 表、开启 `VERONICA_REQUIRE_EXTERNAL_LLM=1` 时缺失外置 LLM 地址以及就绪探针临时文件删除失败均直接拒绝并无泄漏清理后台资源。
3. **在途操作平滑排水关闭**：`MultitenantPlatformRuntime.close()` 立即拦截新请求，同时通过线程可重入租约保护已进入的调用（包括工具循环跨模块调用）安全执行完毕，并在最后一个租约退出后单次关闭运行期缓存资源与共享存储。
4. **诚实门禁边界**：工程自检仅产出客观候选证据，绝不自动篡改 `FORMAL_CONTRACT_GATE_PASSED`、`APPLICATION_DEPENDENCY_LOCK_PASSED`、`PLATFORM_INTEGRATION_GATE_PASSED` 或 `PRODUCTION_APPROVED` 等正式治理标志。
