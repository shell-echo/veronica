<p align="right"><a href="SECURITY.md">English</a> · <a href="SECURITY.zh-CN.md"><strong>简体中文</strong></a></p>

# 安全策略（Security Policy）

## 支持范围与信任边界

本安全策略适用于当前 `main` 分支覆盖的以下核心组件：

- **核心运行时与 CLI**（`src/veronica/`）：租户与主体（Tenant / Principal）强隔离、RBAC 权限校验、工作单生命周期、受治理 Agent 联合预算熔断与崩溃对账、OpenAI 受治理代理子集、MCP HTTP / `stdio` 宿主，以及零外部 CDN 的 Web 工作台（`GET /ui`）。
- **认证与防重放适配器**（`src/veronica/adapters/`）：HMAC-SHA256 请求验签、支持三阶段零停机轮换的 Ed25519 公钥环验签，以及有界内存 / SQLite WAL / PostgreSQL Nonce 防重放存储。
- **内置受治理模块**（`modules/`）：基于 SHA-256 摘要验证的声明式准入、上游依赖闭包校验、秒级联动 `403` 吊销阻断，以及可选 `subprocess` 独立进程组隔离。
- **容器基线与离线校验器**（`Dockerfile*`、`compose*.yaml`、`deploy/k8s/`、`tools/witness_go/`）：最小权限容器/Kubernetes 清单与 Go Witness 跨语言离线防篡改校验器。

### 明确边界与诚实声明

- **内置模块与不可信第三方代码**：内置模块属于经过审计的可信模块；即使开启 `VERONICA_MODULE_EXECUTION_ISOLATION=subprocess`（提供环境剥离、超时终止、输出体积限制与 `killpg` 进程组回收），运行不受信任的第三方代码仍需依赖外部容器、沙箱或微虚拟机作为强隔离边界。
- **正式治理标志边界**：工程自检输出客观可复验的候选证据，并保持正式治理边界标志诚实（`prototype_only=true`、`production_approved=false`，详见 [plans/README.zh-CN.md](plans/README.zh-CN.md)）。
- **PostgreSQL 擦除语义**：SQLite 模式下依赖 `PRAGMA secure_delete = ON`、WAL 截断检查点校验（`sqlite-secure-delete-and-wal-checkpoint`）及 `erasure_proof_version` 证明版本返回擦除回执；PostgreSQL 模式下执行消息与提示词原子清空并留存防篡改逻辑墓碑（`postgresql-logical-delete-tombstone`），历史 MVCC 多版本元组及备份快照回收须配合数据库 `VACUUM` 与备份保留策略治理。

---

## 漏洞报告方式

**请勿在公开 Issue、Pull Request 或公开讨论区直接披露尚未修复的安全漏洞细节。**

如发现潜在安全问题，请按以下流程负责任地披露：

1. **私密提交**：通过仓库的私有安全公告渠道（Private Security Advisory）或经授权的维护者私有沟通渠道提交报告。
2. **附带可复现信息**（使用脱敏测试数据，切勿包含真实生产凭据、私钥或用户敏感数据）：
   - 受影响的组件、文件路径、CLI 子命令或 HTTP/MCP 接口，以及对应分支/版本。
   - 跨越的信任边界（如跨租户/跨主体越权、RBAC 提权、验签或防重放绕过、快照完整性损坏、重定向/SSRF、路径穿越或资源耗尽等）。
   - 最小化复现步骤、验证环境及建议的修复思路（如有）。

维护团队将在收到私密报告后核实复现，在严格遵守 `Blueprint -> Contract -> Application -> Module` 单向架构约束的前提下完成修复与双栈回归验证，并在补丁就绪后协调披露。

---

## 生产安全加固核查清单

部署多租户或容器化实例前，建议逐项确认以下 fail-closed 安全配置：

1. **强身份认证与最小权限授权**：
   - 启用 Ed25519（`serve-asgi --ed25519-pubkeys-file`）或 HMAC-SHA256 签名认证（`--require-hmac`），并配合显式 RBAC 策略文件（`--rbac-policy-file` / `VERONICA_RBAC_POLICY_FILE`）。
   - 严禁配置全零占位公钥或符号链接公钥文件（启动校验会直接拒绝）；按三阶段滚动流程轮换密钥（见 [docs/DEPLOYMENT.zh-CN.md](docs/DEPLOYMENT.zh-CN.md)）。
2. **持久化防重放表**：
   - 在 PostgreSQL 多副本模式（`VERONICA_AGENT_POSTGRES_DSN`）下保持 `veronica_replay_nonces` 为默认的 `LOGGED`（WAL 持久）表；未迁移的存量 `UNLOGGED` 表会在签名启动阶段和 `/ready` 探针中被主动拒绝（除非显式设置 `VERONICA_POSTGRES_NONCE_UNLOGGED=1`）。
3. **外部 LLM 与模块运行边界**：
   - 生产环境设置 `VERONICA_REQUIRE_EXTERNAL_LLM=1` 并配置 `VERONICA_LLM_BASE_URL` / `VERONICA_LLM_API_KEY`，避免静默回退至本地 Stub 适配器。
   - 需要进程级隔离时设置 `VERONICA_MODULE_EXECUTION_ISOLATION=subprocess`，启用 `workspace_search_module` 时显式限定 `VERONICA_WORKSPACE_SEARCH_ROOT` 根目录。
4. **容器与 Kubernetes 最小权限上下文**：
   - 保持非 root UID、只读根文件系统、`cap-drop=ALL`、`no-new-privileges`、`seccomp` 默认策略以及 Kubernetes `NetworkPolicy` 与外部 `Secret` 注入（`deploy/k8s/`）。
5. **离线防篡改复核**：
   - 定期通过 `veronica.cli` 与零依赖 Go Witness 离线校验依赖锁基线、部署安全契约与审计快照完整性（见 [docs/VERIFICATION.zh-CN.md](docs/VERIFICATION.zh-CN.md)）。
