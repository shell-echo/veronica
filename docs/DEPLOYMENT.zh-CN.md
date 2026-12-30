<p align="right"><a href="DEPLOYMENT.md">English</a> · <a href="DEPLOYMENT.zh-CN.md"><strong>简体中文</strong></a></p>

# 部署与运维指南

Veronica 提供面向生产的非 root 只读容器基线、PostgreSQL 18 持久化方案、Kubernetes 部署清单、零停机密钥轮换规程以及备份恢复与监控接入说明。

## 1. Docker Compose 部署（ASGI + PostgreSQL 18）

仓库提供统一的多目标 `Dockerfile`（非 root UID `10001`、只读根文件系统兼容，内置 `core` / `a2` / `a3` 三个构建目标），并将根目录默认 `compose.yaml` 指向主推的生产级 PostgreSQL 18 + Ed25519 容器栈（`Dockerfile` 的 `a3` 目标）。启动前需显式提供数据库口令与宿主机上的 Ed25519 公钥环文件路径：

```bash
export VERONICA_POSTGRES_PASSWORD='<strong-password>'
export VERONICA_ED25519_PUBKEYS_FILE=/path/to/ed25519_pubkeys.json
docker compose up -d --build
docker compose ps
```

其它专用场景编排清单（`five-process.yaml`、`multitenant.yaml`、`a2.yaml` 及 Web Studio 叠加层 `studio.yaml`）统一位于 `deploy/compose/` 目录下。所有清单中的 Veronica 应用容器均统一强制非 root `USER veronica`（`10001`）、`read_only: true`、`cap_drop: [ALL]` 与 `no-new-privileges:true`（`apps/web/Dockerfile` 中的可选 Web Studio 容器构建三套 Vite 8 SPA —— `studio`、`control-plane`、`public-surfaces` —— 并在 `node:26-alpine` 上以非 root UID `10001` 运行零第三方运行时依赖的独立 Node.js 26 BFF `node server/standalone/cli.ts`，提供 `/healthz` 健康探针、构建期 `VITE_VERONICA_PLUGIN_PACKS` 可选插件包白名单及运行期 `VERONICA_ISOLATED_PREVIEW_ORIGIN` / `CONTROL_PLANE_URL` / `BFF_ENABLE_PLATFORM_API` 经 `GET /api/config` 动态下发；`compose.yaml` 中的 `postgres:18-alpine` 仅使用上游数据库镜像配置与独立持久化数据卷）。如需在不修改根目录 `compose.yaml` 的前提下叠加启动 Web Studio，可执行 `docker compose -f compose.yaml -f deploy/compose/studio.yaml up -d --build`。

常用 CLI 参数与环境变量：

| 配置项 | 类型 | 说明 |
|---|---|---|
| `--data-dir` | CLI 参数 | 本地持久化数据目录（如 `/var/lib/veronica`） |
| `--modules-root` | CLI 参数 | 受治理模块目录路径（如 `/app/modules`） |
| `--ed25519-pubkeys-file` | CLI 参数 | Ed25519 多密钥环 JSON 文件路径（进程启动时加载） |
| `--platform-admin-policy-file` | CLI 参数 | 可选平台管理员 RBAC 策略文件（`veronica-platform-admin-policy-v1`），用于开启 `/v1/platform/*` 控制平面（未配置时默认 `403` 拒绝） |
| `--require-registered-tenant` | CLI 参数 | 开启后对未在控制平面租户注册表中登记的 `tenant_id` 直接 fail-closed 返回 HTTP `404` |
| `VERONICA_AGENT_POSTGRES_DSN`（或 `VERONICA_POSTGRES_DSN`） | 环境变量 | PostgreSQL 连接串；启用后 Agent 10 张表、控制平面表（`tenants`、`rbac_policies`、`model_providers`、`platform_audit_log`）、工作单在线备份快照、受治理模块生命周期及分布式防重放 Nonce（默认 WAL 持久表；在启用 Ed25519 或 HMAC 签名认证模式时，`serve-asgi` / `serve-multitenant` 启动即主动校验并建表，且任何开启 PostgreSQL 后端的 `/ready` 探针亦会校验已存在的 `veronica_replay_nonces` 表非 `UNLOGGED`，首次访问保留 fail-closed 保护；存量 `UNLOGGED` 表升级需执行一次性 `ALTER TABLE veronica_replay_nonces SET LOGGED;`，否则将 fail-closed 拒绝并提示迁移；亦可经 `VERONICA_POSTGRES_NONCE_UNLOGGED=1` 显式启用 `UNLOGGED` 模式）统一托管至 PostgreSQL |
| `VERONICA_LLM_BASE_URL` / `VERONICA_LLM_API_KEY` | 环境变量 | 默认外部 OpenAI 兼容推理服务地址与密钥（当控制平面动态 `model_providers` 无匹配路由时作为兜底）；未配置时回退至确定性 Stub 适配器，可通过 `VERONICA_REQUIRE_EXTERNAL_LLM=1` 在生产环境中强制要求外部 Provider（缺失即 fail-closed 拒绝启动）。控制平面动态 Provider 仅保存环境变量名（要求 `VERONICA_LLM_KEY_*`、`*_API_KEY`、`*_LLM_KEY` 或显式 `VERONICA_ALLOWED_PROVIDER_KEY_ENV_VARS` 白名单），严禁明文密钥落库 |
| `VERONICA_MAX_CACHED_AGENT_RUNNERS` | 环境变量 | 每进程按租户缓存的 Agent Runner LRU 上限（默认 `64`），用于控制多租户场景下的数据库连接与后台线程占用 |
| `VERONICA_MODULE_EXECUTION_ISOLATION` | 环境变量 | 受治理模块执行模式：`subprocess`（默认，隔离干净子进程执行并施加超时与进程组回收）或 `in_process`（显式进程内执行，仅面向经审计的内置模块） |
| `VERONICA_WORKSPACE_SEARCH_ROOT` | 环境变量 | 只读工作区检索模块的显式根目录约束（不设置时该模块默认拒绝访问） |
| `VERONICA_POSTGRES_PASSWORD` | Compose 变量 | `compose.yaml` 必填项，用于初始化 PostgreSQL 与拼装 `VERONICA_AGENT_POSTGRES_DSN` |
| `VERONICA_ED25519_PUBKEYS_FILE` | Compose 变量 | `compose.yaml` 必填项，将宿主机公钥环文件以只读方式挂载进容器 |

> **实时流式、WebSocket 与背压边界说明**：纯标准库 HTTP（`serve-multitenant`）与可选 ASGI（`serve-asgi`）支持 HTTP + SSE 传输、单租户/全局流式并发背压限流（`429`）以及有界超时停机排水（`RUNNING -> DRAINING -> CLOSED`）。`MultiTenantAsgiAdapter` 同理实现纯标准库 ASGI WebSocket（`scope['type'] == 'websocket'`，握手前校验 `Origin`、禁止查询串传密与 `X-Veronica-Sig-Version: 2` 签名），但可选 ASGI/PostgreSQL 锁定依赖清单（`tools/runtime/requirements.*.lock.json`）尚未包含 `websockets`/`wsproto`，开启真实网络 WebSocket 监听需外配支持 WebSocket 的 ASGI 服务器组件；WebRTC 媒体与 DataChannel 始终收敛在外部 **Realtime Session Broker** 边界之后。

> 生产环境严禁使用全零占位 Ed25519 公钥；密钥加载器会对全零公钥、非 64 位小写十六进制及符号链接文件执行 fail-closed 拒绝。

## 2. Kubernetes 部署（`deploy/k8s/`）

`deploy/k8s/` 目录提供了 5 个核心生产基线清单与部署说明：`configmap.example.yaml`（Ed25519 公钥环与 RBAC 示例）、`deployment.yaml`（非 root、只读根文件系统、禁止提权、存活与就绪探针）、`service.yaml`、`pdb.yaml` 与 `networkpolicy.yaml`。Namespace 与包含真实数据库凭据的 Secret（`veronica-a3-secrets`）由集群运维按目标环境独立创建，不直接内联在仓库清单中。

部署前检查：

1. 将真实 Ed25519 公钥写入公钥环 ConfigMap 或外部密钥管理系统（替换示例占位值）。
2. 通过 Secret 注入真实 `VERONICA_AGENT_POSTGRES_DSN`，确保容器可访问受保护的 PostgreSQL 实例。
3. 按目标环境镜像仓库地址更新 `Deployment` 中的容器镜像标签与拉取策略（镜像统一通过 `docker build --target a3 -f Dockerfile .` 构建；`deploy/k8s/README.md` 为满足已归档 `k8s_a3_contracts_digest` 摘要绑定保留历史 `Dockerfile.a3` 称谓）。

> **多副本共享状态说明**：启用 `VERONICA_AGENT_POSTGRES_DSN`（或 `VERONICA_POSTGRES_DSN`）后，Agent 授权/会话/审计、工作单状态、受治理模块生命周期与分布式防重放 Nonce 均自动统一同步至共享 PostgreSQL，并经由 `pg_advisory_lock` 实现跨副本序列化，可直接支撑 Kubernetes 多副本无状态部署。

## 3. 零停机 Ed25519 密钥轮换

`serve-asgi` 在进程启动时从 `--ed25519-pubkeys-file` 加载公钥环并校验格式。为确保平滑切换且旧密钥生效吊销，应按以下三阶段配合滚动重启完成零停机轮换：

1. **阶段一（单密钥运行）**：公钥环仅包含当前活跃密钥 `k1`，所有客户端使用 `k1` 签发请求。
2. **阶段二（双密钥并存与滚动重启）**：原子更新公钥环（或 Kubernetes `ConfigMap`）同时包含 `k1` 与 `k2`，随后执行滚动重启（如 `kubectl rollout restart deployment/veronica-a3` 或重启 ASGI 进程）使新进程同时接受 `k1` 与 `k2` 签名，再平滑切换全部客户端改用 `k2`。
3. **阶段三（移除旧密钥并再次滚动重启）**：确认全部流量切换至 `k2` 后，原子更新公钥环仅保留 `k2` 并再次执行滚动重启；重启完成后，任何继续使用旧密钥 `k1` 的请求将立即被拒绝（返回 `401`）。

## 4. 备份、恢复与数据擦除语义

### PostgreSQL（共享与 Agent 持久化数据）

使用标准逻辑备份与恢复即可保持审计快照至备份时间点一致：

```bash
# 导出一致备份
pg_dump --format=custom --file=veronica-agent.dump "$VERONICA_AGENT_POSTGRES_DSN"

# 恢复至目标数据库
pg_restore --clean --if-exists --dbname="$TARGET_POSTGRES_DSN" veronica-agent.dump
```

恢复后可调用 `GET /v1/tenants/{tenant}/agent/audit` 导出审计快照，并使用 Python CLI 或 Go Witness 离线验签确认恢复结果与备份时间点状态一致（见 [离线验证与审计指南](VERIFICATION.zh-CN.md)）。

> **数据擦除语义边界**：SQLite 本地模式下会话删除经 `deleting` -> `deleted` 状态转换，开启 `PRAGMA secure_delete = ON`，清理整棵分叉树与历史条目并写入 `veronica-bp03r2-session-tree-tombstone-v2` 摘要，仅在 `PRAGMA wal_checkpoint(TRUNCATE)` 校验通过并落盘确认标志（含 `erasure_proof_version` 证明版本）后才返回 `sqlite-secure-delete-and-wal-checkpoint`；若删除时因外部旧读事务导致 WAL 检查点未完成，调用将 fail-closed 报错，后续查询返回 `sqlite-logical-delete-checkpoint-pending`，待读事务释放后重试删除即可恢复完成检查点（无论直接从早期版本升级，还是经中间未带证明版本的数据库连续升级，缺少可验证证明版本的历史墓碑在升级后均会重置为 `pending`，待重跑删除确认检查点后方可返回完整擦除回执）。PostgreSQL 模式下删除操作执行表记录、分叉节点与 `reasoning_content` 清除，并写入防篡改 v2 逻辑墓碑（返回 `postgresql-logical-delete-tombstone`），历史 MVCC 死元组、WAL 归档与历史备份的物理清除需结合数据库 `VACUUM` 与备份保留周期策略一并治理。

### SQLite（本地数据目录）

对单个本地 SQLite 文件可执行在线热备（使用 SQLite `Connection.backup()` API 并执行 `PRAGMA quick_check`），严禁在并发写入期间直接 `cp` 正在使用的数据库文件或复制符号链接。由于工作单与 Agent 采用多库独立存储，如需跨库统一逻辑时间点一致性，应在备份前暂停写入（停写/摘流后执行目录级备份或卷快照），并在恢复后运行离线审计校验确认跨库状态一致。

## 5. 健康探针与可观测性

- **存活探针**：`GET /health`（标准库 HTTP 与 ASGI 均支持带查询参数如 `/health?probe=1`），正常返回 HTTP `200`。
- **就绪探针**：`GET /ready`（标准库 HTTP 与 ASGI 均支持带查询参数如 `/ready?probe=1`），会实时检查本地存储目录可写性、SQLite 引擎或 PostgreSQL 连通性（含存量 `veronica_replay_nonces` 持久性核验）并报告当前 `llm_provider_mode`（`stub` / `external`）；任一存储依赖不可用时立即返回 HTTP `503`，便于负载均衡自动摘除故障实例。
- **指标监控**：`GET /metrics?format=prometheus`（在启用认证模式下需签名认证）暴露请求状态码计数、鉴权拒绝（`401`）、租户隔离拦截（`403`）、工作单执行、模块调用、Agent 轮次、流式并发/限流/取消计数、LRU 缓存 Agent Runner 数、审计导出指标以及零 PII OTLP 遥测诊断指标（`veronica_telemetry_enabled`、`veronica_telemetry_config_valid`、`veronica_telemetry_authorizer_configured`、`veronica_telemetry_config_errors_total` 及导出/鉴权/超时/丢弃细分计数），且**不包含任何租户 ID、主体 ID、`reasoning_content` 或敏感负载（零 PII）**。
- **可选 OTLP 与 Langfuse v4 链路导出（可观测性遥测底座，`partial`）**：默认关闭（`VERONICA_OTLP_EXPORT_ENABLED=false`）且严格非权威。本地调试可叠加 `deploy/compose/observability.langfuse.yaml` 启动隔离自建 Langfuse v4（`4.107.0`）+ ClickHouse（`26.3.87.14`）；对接外部 Langfuse Cloud、远程自建 Langfuse v4/v3 或标准 OTel Collector 可叠加无后端覆盖层 `deploy/compose/observability.otlp.yaml`。普通 `runtime:` 业务流量在注入正式导出授权器 `TelemetryExportAuthorizer` 之前保持 fail-closed 拦截，详见 [OTLP 遥测与 Langfuse 集成指南](OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md)。
