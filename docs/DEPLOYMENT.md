# 部署与运维指南

本指南涵盖 Veronica 的容器化运行、PostgreSQL 持久化接入、Kubernetes 生产清单部署、零停机 Ed25519 密钥轮换、备份恢复及可观测性配置。

## 部署形态概览

| 形态 | 适用场景 | 入口文件 |
|---|---|---|
| 本地标准库单进程 | 开发调试、离线验证、演示工作台 | `veronica serve-multitenant` / `veronica demo-workbench` |
| 5 进程 / 5 容器拓扑 | 独立控制面角色隔离验证 | `Dockerfile`、`compose.yaml` |
| 单体多租户容器栈 | 轻量级测试与集成环境 | `compose.multitenant.yaml` |
| ASGI + Ed25519 + PostgreSQL 容器栈 | 推荐生产运行形态 | `Dockerfile.a3`、`compose.a3.yaml` |
| Kubernetes 清单 | 云原生多副本集群部署 | `deploy/k8s/` |

## 1. Docker Compose 部署（ASGI + PostgreSQL）

仓库内置 `Dockerfile.a3`（非 root UID `10001`、只读根文件系统兼容）与 `compose.a3.yaml`。启动前需显式提供数据库口令与宿主机上的 Ed25519 公钥环文件路径：

```bash
VERONICA_POSTGRES_PASSWORD='<strong-password>' \
VERONICA_ED25519_PUBKEYS_FILE=/path/to/ed25519_pubkeys.json \
docker compose -f compose.a3.yaml up -d --build
docker compose -f compose.a3.yaml ps
```

常用 CLI 参数与环境变量：

| 配置项 | 类型 | 说明 |
|---|---|---|
| `--data-dir` | CLI 参数 | 本地持久化数据目录（如 `/var/lib/veronica`） |
| `--modules-root` | CLI 参数 | 受治理模块目录路径（如 `/app/modules`） |
| `--ed25519-pubkeys-file` | CLI 参数 | Ed25519 多密钥环 JSON 文件路径（进程启动时加载） |
| `VERONICA_AGENT_POSTGRES_DSN`（或 `VERONICA_POSTGRES_DSN`） | 环境变量 | PostgreSQL 连接串；启用后 Agent 表、工作单、受治理模块生命周期及分布式防重放 Nonce（UNLOGGED 表）统一托管至 PostgreSQL |
| `VERONICA_WORKSPACE_SEARCH_ROOT` | 环境变量 | 只读工作区检索模块的显式根目录约束（不设置时该模块默认拒绝访问） |
| `VERONICA_POSTGRES_PASSWORD` | Compose 变量 | `compose.a3.yaml` 必填项，用于初始化 PostgreSQL 与拼装 `VERONICA_AGENT_POSTGRES_DSN` |
| `VERONICA_ED25519_PUBKEYS_FILE` | Compose 变量 | `compose.a3.yaml` 必填项，将宿主机公钥环文件以只读方式挂载进容器 |

> 生产环境严禁使用全零占位 Ed25519 公钥；密钥加载器会对全零公钥、非 64 位小写十六进制及符号链接文件执行 fail-closed 拒绝。

## 2. Kubernetes 部署（`deploy/k8s/`）

`deploy/k8s/` 目录提供了完整的生产基线清单，包含 Namespace、ConfigMap（Ed25519 公钥环）、Secret 模板、Deployment（非 root、只读根文件系统、禁止提权、存活与就绪探针）、Service、PDB 与 NetworkPolicy。

部署前检查：

1. 将真实 Ed25519 公钥写入公钥环 ConfigMap 或外部密钥管理系统（替换示例占位值）。
2. 通过 Secret 注入真实 `VERONICA_AGENT_POSTGRES_DSN`，确保容器可访问受保护的 PostgreSQL 实例。
3. 按目标环境镜像仓库地址更新 `Deployment` 中的容器镜像标签与拉取策略。

> **多副本共享状态说明**：启用 `VERONICA_AGENT_POSTGRES_DSN`（或 `VERONICA_POSTGRES_DSN`）后，Agent 授权/会话/审计、工作单状态、受治理模块生命周期与分布式防重放 Nonce 均自动统一同步至共享 PostgreSQL，并经由 `pg_advisory_lock` 实现跨副本序列化，可直接支撑 Kubernetes 多副本无状态部署。

## 3. 零停机 Ed25519 密钥轮换

`serve-asgi` 在进程启动时从 `--ed25519-pubkeys-file` 加载公钥环并校验格式。为确保平滑切换且旧密钥生效吊销，应按以下三阶段配合滚动重启完成零停机轮换：

1. **阶段一（单密钥运行）**：公钥环仅包含当前活跃密钥 `k1`，所有客户端使用 `k1` 签发请求。
2. **阶段二（双密钥并存与滚动重启）**：原子更新公钥环（或 Kubernetes `ConfigMap`）同时包含 `k1` 与 `k2`，随后执行滚动重启（如 `kubectl rollout restart deployment/veronica-a3` 或重启 ASGI 进程）使新进程同时接受 `k1` 与 `k2` 签名，再平滑切换全部客户端改用 `k2`。
3. **阶段三（移除旧密钥并再次滚动重启）**：确认全部流量切换至 `k2` 后，原子更新公钥环仅保留 `k2` 并再次执行滚动重启；重启完成后，任何继续使用旧密钥 `k1` 的请求将立即被拒绝（返回 `401`）。

## 4. 备份与恢复

### PostgreSQL（Agent 持久化数据）

使用标准逻辑备份与恢复即可保持审计快照逐字节一致：

```bash
# 导出一致备份
pg_dump --format=custom --file=veronica-agent.dump "$VERONICA_AGENT_POSTGRES_DSN"

# 恢复至目标数据库
pg_restore --clean --if-exists --dbname="$TARGET_POSTGRES_DSN" veronica-agent.dump
```

恢复后可调用 `GET /v1/tenants/{tenant}/agent/audit` 导出审计快照，并使用 Python CLI 或 Go Witness 离线验签确认零数据篡改与零丢失（见 [离线验证与审计指南](VERIFICATION.md)）。

### SQLite（本地数据目录）

对本地 SQLite 卷执行在线安全热备（使用 SQLite backup API 或停写快照），严禁在并发写入期间直接 `cp` 正在使用的数据库文件或复制符号链接。

## 5. 健康探针与可观测性

- **存活探针**：`GET /health`（支持带查询参数如 `/health?probe=1`），正常返回 HTTP `200`。
- **就绪探针**：`GET /ready`（支持带查询参数如 `/ready?probe=1`），会实时检查本地存储目录与 PostgreSQL 连通性；任一依赖不可用时立即返回 HTTP `503`，便于负载均衡自动摘除故障实例。
- **指标监控**：`GET /metrics?format=prometheus`（需签名认证）暴露请求状态码计数、鉴权拒绝（`401`）、租户隔离拦截（`403`）、工作单执行、模块调用、Agent 轮次与审计导出指标，且**不包含任何租户 ID、主体 ID 或敏感负载（零 PII）**。
