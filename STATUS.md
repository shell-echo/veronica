# 项目当前状态

本文件记录 Veronica 当前已验证的功能基线、环境覆盖情况以及已知的后续工程优化项，面向人类读者保持简洁可读。

## 已完成并验证的能力

| 领域 | 当前状态 | 说明 |
|---|---|---|
| 核心运行时与多租户隔离 | 已就绪 | 纯 Python 3.9+ / 3.13 标准库实现，支持租户/主体隔离、RBAC 权限分级与工作单持久化 |
| ASGI 与 Ed25519 认证 | 已就绪 | 支持 Uvicorn/ASGI 运行、多密钥 ID Ed25519 请求验签、零停机密钥轮换与防重放保护 |
| 受治理 Agent 与工作台 | 已就绪 | 支持模型白名单授权、调用前 Prompt+输出联合预算预检与调用后超额硬熔断、BP01/BP03R1 崩溃对账、多轮会话、会话擦除墓碑（SQLite `secure_delete`+WAL 校验 / PostgreSQL 逻辑删除）及零 CDN 内置 `/ui` 工作台 |
| OpenAI 网关与 MCP 宿主 | 已就绪 | 兼容带租户前缀的 `/v1/tenants/{tenant}/openai/v1/chat/completions` 与 `/v1/tenants/{tenant}/openai/v1/models`（非流式受治理子集），支持 MCP HTTP/`stdio` 双传输工具调用 |
| 受治理模块体系 | 已就绪 | 内置 4 个纯标准库受治理模块，覆盖准入、依赖闭包校验、完整性校验调用（默认可信内置模块进程内执行，支持可选子进程隔离）、弃用与即时吊销 |
| PostgreSQL 持久化与多副本共享状态 | 已就绪 | 配置 PostgreSQL 连接串后，Agent 5 张表（Grant、用量账本、轮次日志、会话与会话消息）、工作单在线备份快照、受治理模块生命周期与分布式防重放 Nonce（默认 WAL 持久表，可选 `UNLOGGED` 模式）统一由 PostgreSQL 托管，支持多副本无状态扩展及 `pg_dump`/`pg_restore` 至备份时间点的一致恢复 |
| 容器与 Kubernetes 部署 | 已就绪 | 提供非 root 只读容器镜像、`compose.a3.yaml` 与 `deploy/k8s/` 清单，已在真实云端 K8s 集群完成 6 阶段实测 |
| Python / Go 跨语言离线审计 | 已就绪 | 零依赖 Go Witness 覆盖全部 13 类离线防篡改校验，与 Python 双版本实现逐项对齐 |
| 治理签批归档 | 已归档 | 内核冻结签批记录、部署资格演练手册、云端观测证据与生产批准记录已归档于 [plans/README.md](plans/README.md) |

## 测试与持续集成基线

- **Python 双版本验证**：Apple Python 3.9 与 Python 3.13 核心测试、全量集成测试及跨语言测试全部通过，核心运行零第三方强制依赖。
- **隔离运行栈验证**：包含 `uvicorn`、`cryptography`、`httpx` 与 `asyncpg` 的可选 ASGI/Ed25519/PostgreSQL 运行栈测试通过。
- **Go 离线校验器**：Go 1.22+ 零外部依赖构建、`go vet` 与 13 项离线测试全部通过。

## 已知待改进项（后续工程规划）

以下方向可在后续版本中按业务需求持续演进：

1. **多后端防重放扩展**：当前已支持内存有界滑动窗口、本地共享 SQLite WAL 与分布式 PostgreSQL 防重放（默认 WAL 持久表，可通过环境变量切至 `UNLOGGED` 模式）；超大规模场景可按需追加 Redis `NonceStorePort` 适配器。
2. **第三方不可信模块隔离**：当前宿主面向经审计的内置模块提供默认进程内执行与可选 `subprocess` 隔离；未来引入第三方不可信代码前，应结合独立容器或微虚拟机建立完整 OS 级资源与网络隔离边界。
3. **正式发版独立分发包**：在后续新版本契约周期中将 `spec/contract/source_inputs` 同步纳入独立发布 wheel（当前仓库内运行已支持自动路径发现，只需 `PYTHONPATH=src`，亦可通过 `VERONICA_CONTRACT_ROOT` 覆盖或设置 `VERONICA_DISABLE_CONTRACT_PATH_BOOTSTRAP=1` 禁用自动注入）。
