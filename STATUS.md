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
| PostgreSQL 持久化与备份恢复 | 已就绪 | Agent 会话/授权/审计表支持 PostgreSQL 后端，已验证故障时 `/ready` 降级 `503` 与 `pg_dump`/`pg_restore` 零损恢复 |
| 容器与 Kubernetes 部署 | 已就绪 | 提供非 root 只读容器镜像、`compose.a3.yaml` 与 `deploy/k8s/` 清单，已在真实云端 K8s 集群完成 6 阶段实测 |
| Python / Go 跨语言离线审计 | 已就绪 | 零依赖 Go Witness 覆盖全部 13 类离线防篡改校验，与 Python 双版本实现逐项对齐 |
| 治理签批归档 | 已归档 | 内核冻结签批记录、部署资格演练手册、云端观测证据与生产批准记录已归档于 [plans/README.md](plans/README.md) |

## 测试与持续集成基线

- **Python 双版本验证**：Apple Python 3.9 与 Python 3.13 核心测试、全量集成测试及跨语言测试全部通过，核心运行零第三方强制依赖。
- **隔离运行栈验证**：包含 `uvicorn`、`cryptography`、`httpx` 与 `asyncpg` 的可选 ASGI/Ed25519/PostgreSQL 运行栈测试通过。
- **Go 离线校验器**：Go 1.22+ 零外部依赖构建、`go vet` 与 13 项离线测试全部通过。

## 已知待改进项（后续工程规划）

以下架构级增强项已在深度审查中识别，当前尚未改造，规划在后续版本中分步推进：

1. **多副本共享存储统一**：当前 `VERONICA_AGENT_POSTGRES_DSN` 仅接管 Agent 相关 4 张表，工作单与模块生命周期状态在 Kubernetes 多副本默认配置下仍依赖 Pod 本地存储；多副本无状态部署需要将工作单与模块状态统一迁移至共享 PostgreSQL。
2. **分布式防重放存储**：当前请求 Nonce 缓存为进程内有界内存字典，多副本负载均衡场景下需引入共享 Nonce 存储（如 Redis 或 PostgreSQL Unlogged 表）以实现跨副本严格防重放。
3. **高并发限流与预算预检完善**：将 HMAC 验签器的固定容量拒收机制演进为滑动窗口清理，并在 Agent 令牌预算预检中同时计入输入提示词估算量（Prompt Tokens），进一步收紧单次调用超额风险。
4. **独立打包与 CI 深度覆盖**：完善 `pyproject.toml` 打包声明使安装包不依赖额外 `PYTHONPATH`，并在 CI 中增加 PostgreSQL 与 ASGI 真服务联调流水线。
