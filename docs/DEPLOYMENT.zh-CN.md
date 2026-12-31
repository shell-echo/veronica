<p align="right"><a href="DEPLOYMENT.md">English</a> · <a href="DEPLOYMENT.zh-CN.md"><strong>简体中文</strong></a></p>

# 部署与运维指南

本指南说明如何通过 Docker Compose 和 Kubernetes 部署 Veronica，并涵盖零停机 Ed25519 密钥轮换、备份恢复、数据擦除语义以及健康探针与监控接入。

---

## 1. Docker Compose 部署（ASGI + Ed25519 + PostgreSQL 18）

根目录默认 `compose.yaml` 启动生产形态的 **PostgreSQL 18 + Ed25519** 容器栈（基于 `Dockerfile` `--target a3`）。启动前需准备强数据库口令与宿主机 Ed25519 公钥环路径：

```bash
export VERONICA_POSTGRES_PASSWORD='<strong-password>'
export VERONICA_ED25519_PUBKEYS_FILE=/path/to/ed25519_pubkeys.json
docker compose up -d --build
docker compose ps
```

### 容器安全基线与叠加编排
- **多目标 `Dockerfile`**：内置 `core`（零依赖标准库）、`a2`（ASGI + Ed25519）和 `a3`（ASGI + Ed25519 + PostgreSQL 18）三个目标。所有 Veronica 应用容器均强制非 root `USER veronica`（`10001`）、`read_only: true`、`cap_drop: [ALL]` 与 `no-new-privileges:true`。
- **专用 Compose 编排（`deploy/compose/`）**：提供 `five-process.yaml`、`multitenant.yaml`、`a2.yaml` 及四 SPA Web Studio 叠加层 `studio.yaml`。
- **不改根目录 `compose.yaml` 叠加启动 Web Studio**：
  ```bash
  docker compose -f compose.yaml -f deploy/compose/studio.yaml up -d --build
  ```
  `apps/web/Dockerfile` 构建全部**四套 Vite 8 SPA**（`studio`、`tenant-console`、`control-plane`、`public-surfaces`），并以非 root UID `10001` 运行零第三方依赖的独立 Node 26 BFF（`node server/standalone/cli.ts`，探针 `GET /healthz`）。可选插件包通过构建期 `VITE_VERONICA_PLUGIN_PACKS` 开启；预览源站与平台开关（`VERONICA_ISOLATED_PREVIEW_ORIGIN`、`CONTROL_PLANE_URL`、`BFF_ENABLE_PLATFORM_API`）均在运行期经 `GET /api/config` 下发。

### 常用 CLI 参数与环境变量

| 配置项 | 类型 | 用途说明 |
| :--- | :--- | :--- |
| `--data-dir` | CLI 参数 | 本地持久化数据目录（如 `/var/lib/veronica`） |
| `--modules-root` | CLI 参数 | 内置受治理模块目录（如 `/app/modules`） |
| `--ed25519-pubkeys-file` | CLI 参数 | 进程启动时加载的 Ed25519 多密钥环 JSON 文件 |
| `--platform-admin-policy-file` | CLI 参数 | 平台管理员 RBAC 策略文件，用于启用 `/v1/platform/*`（未配置默认 `403` 拒绝） |
| `--require-registered-tenant` | CLI 参数 | 开启后对未在租户注册表登记的 `tenant_id` 直接返回 `404` |
| `VERONICA_AGENT_POSTGRES_DSN`（或 `VERONICA_POSTGRES_DSN`） | 环境变量 | PostgreSQL 18 连接串，统一托管 Agent、控制平面、工作单快照、模块生命周期与 WAL 持久防重放 Nonce |
| `VERONICA_LLM_BASE_URL` / `VERONICA_LLM_API_KEY` | 环境变量 | 兜底外部 OpenAI 兼容服务地址与密钥（未配时回退至确定性 Stub；生产请设 `VERONICA_REQUIRE_EXTERNAL_LLM=1` 强制启动校验） |
| `VERONICA_MAX_CACHED_AGENT_RUNNERS` | 环境变量 | 每进程租户 Agent Runner LRU 缓存上限（默认 `64`） |
| `VERONICA_MODULE_EXECUTION_ISOLATION` | 环境变量 | `subprocess`（默认：剥离环境、超时、输出限额与进程组回收）或 `in_process`（仅限审计过的内置模块） |
| `VERONICA_WORKSPACE_SEARCH_ROOT` | 环境变量 | 只读工作区检索模块的显式根目录约束（未设时默认拒绝） |
| `VERONICA_POSTGRES_PASSWORD` / `VERONICA_ED25519_PUBKEYS_FILE` | Compose 变量 | `compose.yaml` 必填项，用于初始化数据库与只读挂载公钥环 |

> **关键运维安全护栏**
> - **防重放表持久性**：PostgreSQL 模式下 `veronica_replay_nonces` 默认为 WAL 持久表（`LOGGED`），并在签名启动与 `/ready` 时主动校验。升级历史 `UNLOGGED` 表需执行一次 `ALTER TABLE veronica_replay_nonces SET LOGGED;`（或显式设置 `VERONICA_POSTGRES_NONCE_UNLOGGED=1`）。
> - **严禁明文模型密钥落库**：控制平面动态 Provider 仅保存环境变量名（`VERONICA_LLM_KEY_*`、`*_API_KEY`、`*_LLM_KEY` 或 `VERONICA_ALLOWED_PROVIDER_KEY_ENV_VARS`），不存明文密钥。
> - **拒绝占位公钥**：全零 Ed25519 公钥、非 64 位小写十六进制格式或符号链接文件均在启动阶段直接拒绝。
> - **流式与 WebSocket 范围**：标准库 HTTP 与 ASGI 均支持 HTTP + SSE（含有界并发限流 `429` 与停机排水）。`MultiTenantAsgiAdapter` 同步支持 ASGI WebSocket，但锁定可选依赖不含 `websockets`/`wsproto`，生产网络 WS 需外配支持该协议的 ASGI 服务器。

---

## 2. Kubernetes 部署（`deploy/k8s/`）

`deploy/k8s/` 提供 5 个加固生产基线清单（`configmap.example.yaml`、`deployment.yaml`、`service.yaml`、`pdb.yaml`、`networkpolicy.yaml`）。`Namespace` 与真实凭据 `Secret`（`veronica-a3-secrets`）由集群运维按环境独立创建。

### 部署前核查清单
1. 在公钥环 `ConfigMap`（或 KMS/Vault 映射）中填入真实 Ed25519 公钥。
2. 通过 Kubernetes `Secret` 注入真实 `VERONICA_AGENT_POSTGRES_DSN`。
3. 按目标镜像仓库更新 `Deployment` 镜像地址（镜像统一由 `docker build --target a3 -f Dockerfile .` 构建；`deploy/k8s/README.md` 为保持已归档 Kubernetes 契约摘要不变，保留了历史 `Dockerfile.a3` 称谓）。

> **多副本共享状态**：配置 `VERONICA_AGENT_POSTGRES_DSN` 后，Agent 状态、工作单、模块与防重放 Nonce 均自动经 PostgreSQL 与建议锁（`pg_advisory_lock`）跨副本同步，支持无状态多副本部署。三边界预览服务的独立 Kubernetes 叠加层见 [deploy/k8s-preview/README.md](../deploy/k8s-preview/README.md)。

---

## 3. 零停机三阶段 Ed25519 密钥轮换

由于 `serve-asgi` 在进程启动时加载 `--ed25519-pubkeys-file`，建议按以下三阶段平滑轮换：

1. **阶段一（单密钥运行）**：公钥环仅含当前活跃密钥 `k1`，所有客户端用 `k1` 签名。
2. **阶段二（双密钥并存 + 滚动重启）**：原子更新公钥环或 `ConfigMap` 同时包含 `k1` 与 `k2`，执行滚动重启（`kubectl rollout restart deployment/veronica-a3`），再将客户端逐步切至 `k2`。
3. **阶段三（移除旧密钥 + 再次滚动重启）**：确认全部客户端已切至 `k2` 后移除 `k1` 并再次滚动重启，此后旧密钥请求立即返回 `401`。

---

## 4. 备份、恢复与数据擦除

### PostgreSQL 备份与恢复

```bash
# 导出一致备份
pg_dump --format=custom --file=veronica-agent.dump "$VERONICA_AGENT_POSTGRES_DSN"

# 恢复至目标数据库
pg_restore --clean --if-exists --dbname="$TARGET_POSTGRES_DSN" veronica-agent.dump
```

恢复后可调用 `GET /v1/tenants/{tenant}/agent/audit` 导出审计快照，并用 Python 或 Go Witness 离线验真（见 [离线验证与审计指南](VERIFICATION.zh-CN.md)）。

### SQLite 本地数据目录
- 备份单库请使用 SQLite `Connection.backup()` API 配合 `PRAGMA quick_check`——**严禁在写入期间直接 `cp` 正在使用的数据库文件**。
- 如需多个领域库之间时间点一致，请先停写/摘流后再做目录或卷快照。

### 数据擦除保证
- **SQLite**：会话删除时开启 `PRAGMA secure_delete = ON` 覆写释放页，清空整棵分叉会话树、写入防篡改墓碑，并核验 `PRAGMA wal_checkpoint(TRUNCATE)`。若外部读事务阻塞 WAL 截断，接口会 fail-closed 报错并标记 `sqlite-logical-delete-checkpoint-pending`，待读事务释放后重试即可完成。
- **PostgreSQL**：在事务内清空提示词、推理内容与树节点并写入防篡改逻辑墓碑（`postgresql-logical-delete-tombstone`）；历史 MVCC 死元组与历史备份的物理回收需配合数据库 `VACUUM` 与备份保留周期策略一并治理。

---

## 5. 健康探针与可观测性

- **存活探针（`GET /health`）**：标准库 HTTP 与 ASGI 均返回 `200`（支持 `/health?probe=1` 等查询参数）。
- **就绪探针（`GET /ready`）**：实时检查本地存储可写性、SQLite/PostgreSQL 连通性（含 `veronica_replay_nonces` 持久性）与 `llm_provider_mode`（`stub` / `external`），依赖异常时返回 `503`。
- **指标监控（`GET /metrics?format=prometheus`）**：认证模式下需验签；导出 HTTP、鉴权拒绝（`401`/`403`）、工作单、模块、Agent、流并发与 OTLP 遥测计数，**严格零 PII**（不含租户、主体、提示词或推理内容）。
- **可选 OTLP 与 Langfuse v4 链路导出（`partial`）**：默认关闭（`VERONICA_OTLP_EXPORT_ENABLED=false`）且严格非权威。本地调试可叠加 `deploy/compose/observability.langfuse.yaml`（Langfuse v4 `4.107.0` + ClickHouse `26.3.87.14`），对接外部 Langfuse Cloud / OTel Collector 可叠加 `deploy/compose/observability.otlp.yaml`（详见 [OTLP 遥测与 Langfuse 集成指南](OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md)）。
