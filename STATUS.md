# 项目当前状态

本文件记录 Veronica 当前已验证的功能基线、环境覆盖情况以及已知的后续工程优化项，面向人类读者保持简洁可读。

## 已完成并验证的能力

| 领域 | 当前状态 | 说明 |
|---|---|---|
| 核心运行时与多租户隔离 | 已就绪 | 纯 Python 3.9+ / 3.13 标准库实现，支持租户/主体隔离、RBAC 权限分级与工作单持久化 |
| ASGI 与 Ed25519 认证 | 已就绪 | 支持 Uvicorn/ASGI 运行、多密钥 ID Ed25519 请求验签、零停机密钥轮换与防重放保护 |
| 受治理 Agent 与工作台 | 已就绪 | 支持模型白名单授权、令牌预算硬熔断、多轮会话、会话擦除墓碑及零 CDN 内置 `/ui` 工作台 |
| OpenAI 网关与 MCP 宿主 | 已就绪 | 兼容 `/v1/chat/completions` 与 `/v1/models` 代理，支持 MCP HTTP/`stdio` 双传输工具调用 |
| 受治理模块体系 | 已就绪 | 内置 4 个受治理模块，覆盖准入、依赖闭包校验、沙箱调用、弃用与即时吊销 |
| PostgreSQL 持久化与多副本共享状态 | 已就绪 | 配置 PostgreSQL 连接串后，Agent 4 张表、工作单状态、受治理模块生命周期与分布式防重放 Nonce（UNLOGGED 表）统一由 PostgreSQL 托管，支持多副本无状态扩展与 `pg_dump`/`pg_restore` 零损恢复 |
| 容器与 Kubernetes 部署 | 已就绪 | 提供非 root 只读容器镜像、`compose.a3.yaml` 与 `deploy/k8s/` 清单，已在真实云端 K8s 集群完成 6 阶段实测 |
| Python / Go 跨语言离线审计 | 已就绪 | 零依赖 Go Witness 覆盖全部 13 类离线防篡改校验，与 Python 双版本实现逐项对齐 |
| 治理签批归档 | 已归档 | 内核冻结签批记录、部署资格演练手册、云端观测证据与生产批准记录已归档于 [plans/README.md](plans/README.md) |

## 测试与持续集成基线

- **Python 双版本验证**：Apple Python 3.9 与 Python 3.13 核心测试、全量集成测试及跨语言测试全部通过，核心运行零第三方强制依赖。
- **隔离运行栈验证**：包含 `uvicorn`、`cryptography`、`httpx` 与 `asyncpg` 的可选 ASGI/Ed25519/PostgreSQL 运行栈测试通过。
- **Go 离线校验器**：Go 1.22+ 零外部依赖构建、`go vet` 与 13 项离线测试全部通过。

## 已知待改进项（后续工程规划）

以下方向可在后续版本中按业务需求持续演进：

1. **多后端防重放扩展**：当前已支持内存有界滑动窗口、本地共享 SQLite WAL 与分布式 PostgreSQL UNLOGGED 表防重放；超大规模场景可按需追加 Redis `NonceStorePort` 适配器。
2. **协议与模块生态扩展**：按需扩展更多受治理沙箱模块（知识检索、只读代码分析等）与外部协议适配器。
3. **正式发版独立分发包**：在后续新版本契约周期中将 `spec/contract/source_inputs` 同步纳入独立发布 wheel（当前仓库内运行已支持自动路径发现，只需 `PYTHONPATH=src` 或设置 `VERONICA_CONTRACT_ROOT`）。
