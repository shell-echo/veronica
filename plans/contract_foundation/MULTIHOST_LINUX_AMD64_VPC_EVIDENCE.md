# 阿里云新加坡双主机 `linux/amd64` VPC 方案 A3 跨机实机取证报告（CT712）

> [!IMPORTANT]
> **诚实成熟度边界**：本报告记录在独立双节点 `linux/amd64` 云主机 VPC 环境中对 Veronica AP00 方案 A3（只读 ASGI + Ed25519 + RBAC + PostgreSQL 16 分布式 Fencing + CT711 故障自愈重连）的实机工程验证证据。本证据**不构成**正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 签发结论；8 项代码内诚实标志均保持未通过口径（`formal_contract_gate_passed = false`、`contract_issued = false`、`application_dependency_lock_passed = false`、`platform_integration_gate_passed = false`、`deployment_qualified = false`、`production_approved = false`、`original_parents_open = 8600`、`r36_49_formal_status = "not_executed"`）。

## 1. 目标环境与拓扑

| 维度 | 节点 1（PostgreSQL 16 + Replica A） | 节点 2（Replica B + 跨机验证端） |
|---|---|---|
| 云区域 / 可用区 | 阿里云新加坡 `ap-southeast-1` / `ap-southeast-1b` | 阿里云新加坡 `ap-southeast-1` / `ap-southeast-1b` |
| 实例 ID / 规格 | `i-t4n43shbb53oge38lr0n`（`ecs.e-c1m2.large`, 2 vCPU / 4 GiB, `x86_64`） | `i-t4n43shbb53oge38lr0m`（`ecs.e-c1m2.large`, 2 vCPU / 4 GiB, `x86_64`） |
| VPC / 交换机 | `vpc-t4nn7hwtza19tjvjyeh39` / `vsw-t4n3s3j4b6gsw3dq7i9e9` | 同 VPC / 同交换机 |
| 私网地址 | `172.24.16.1`（`5432` & `8080` 仅绑定私网） | `172.24.16.2`（`8080` 仅绑定私网） |
| 安全组隔离 | `sg-t4nje5oucxvro2mg6yq8`：TCP `5432`/`8080` 仅允许 `172.24.16.0/20`（零公网暴露） | 同安全组 |
| 操作系统与内核 | Ubuntu 24.04.5 LTS（`Linux 6.8.0-151-generic x86_64`） | Ubuntu 24.04.5 LTS（`Linux 6.8.0-151-generic x86_64`） |
| Docker / 宿主机 Python | Docker `29.1.3`（BuildKit `docker-buildx`） / Python `3.12.3` | Docker `29.1.3` / Python `3.12.3` |
| 运行容器加固 | `--read-only`、`--cap-drop=ALL`、`--security-opt=no-new-privileges`、非 root `uid=10001(veronica)` | 同加固配置 |

## 2. 跨架构无 `.git` 可复现构建与原生 `linux/amd64` 锁定镜像验证

通过无 `.git` 源码归档上传至节点 1 执行校验，并与本机 macOS `darwin/arm64` 逐字节对比（结合既有 [D2 新加坡 `linux/arm64` 实机证据](D2_LINUX_ARM64_TARGET_ENV_EVIDENCE.md)，现已覆盖三架构 `darwin/arm64` / `linux/arm64` / `linux/amd64`）：

| 验证项 | 节点 1（`linux/amd64`） | 本机（`darwin/arm64`） | 一致性 |
|---|---|---|---|
| `veronica verify-reproducible`（`file_count = 475`, `isolated_has_git = false`） | `source_tree_digest`: `sha256:a4a1ff4ec9091f77911187b2fcb192127942e26c5fc4d642acec6c6ec923f1a8`<br>`evidence_bundle_digest`: `sha256:9f5b303f10cd92507c3d884d251786cf8afe925e5eec339135f60cf004708d5a` | 完全相同（`diff -u` 零字节差异） | **逐字节一致** |
| `veronica verify-lock-baseline --runtime-lock tools/runtime/requirements.a3.lock.json` | `stack_option = "A3"`, `total_package_count = 14`<br>`runtime_lock_summary_digest`: `sha256:a411551e7daf1e474fd3a7af1c7f5d1000ed26038d2ce823a9ede5a07cc29d9b` | 完全相同 | **逐字节一致** |
| `veronica verify-k8s-contracts` | `k8s_a3_contracts_digest`: `sha256:8b3edd6904c39a1b8c937a3f9450dbe255a9f85c1199bcc0fe8820a030c76baf` | 完全相同 | **逐字节一致** |
| 原生 `linux/amd64` BuildKit `Dockerfile.a3` 构建与跨主机同步 | 节点 1 验签安装全部 14 个 `linux/amd64` SHA256 锁定 wheel（零 PyPI resolver、零运行期 `pip`），镜像 ID `sha256:30e612b90d2378de32ad3341bd9e6899768f044302f52066ac45dfd1df04d537`（`amd64 linux`） | 通过 SSH 管道逐字节流式同步至节点 2，节点 2 镜像 ID 完全一致 | **双节点同镜像** |

## 3. 完整 8 阶段（含 Stage 8A / 8B）真实跨主机 VPC 实测结果

两个独立云主机上的只读副本（节点 1 `172.24.16.1:8080`、节点 2 `172.24.16.2:8080`）共同连接节点 1 私网 PostgreSQL 16（`172.24.16.1:5432`），全程开启 Ed25519 签名鉴权与只读 RBAC 职责分离策略（`principal-admin=tenant_admin`、`principal-agent=agent_operator`、`principal-audit=auditor`）：

| 阶段 | 验证场景 | 实测观测结果 | 状态 |
|---|---|---|---|
| **Stage 1** | 双节点容器加固、就绪探针与 OpenAPI 契约 | 节点 1 与节点 2 均返回 `touch /app/ro-test: Read-only file system` 与 `uid=10001(veronica)`；两节点 `GET /ready` 均返回 `200`（`checks: {data_dir: ok, postgres: ok}`, `rbac_enabled: true`, 零密码泄漏）；`GET /openapi.json` 均为 18 路径 | **PASSED** |
| **Stage 2** | 跨主机 Ed25519 鉴权与 RBAC 职责分离 | 无签名请求 `401`；跨租户请求 `403`；节点 2 `GET /rbac/whoami` 返回 `200`（`rbac_enabled: true`, 含 `agent:audit`, 不含 `agent:grant:write`）；`auditor` 写 Grant 返回 `403` | **PASSED** |
| **Stage 3** | 真实跨主机 VPC 并发屏障预算竞态 | `g-cloud-race`（`budget=34`, `max_tokens=30`）双线程屏障同时向 `172.24.16.1:8080` 与 `172.24.16.2:8080` 发起 `POST /agent/turns`，PostgreSQL `pg_try_advisory_lock` 按租户分布式 Fencing 严格串行化：严格 **`1x200 (completed, node2) + 1x403 (agent-budget-exceeded, node1)`**，零超支与零 `turn_id` 冲突 | **PASSED** |
| **Stage 4** | 跨主机即时应急吊销 | 节点 2 签发 `g-cloud-rev` → 节点 1 完成第 2 轮调用（`200`）→ 节点 2 `tenant_admin` 立即吊销（`state: revoked`）→ 节点 1 下一次调用立即被阻断返回 **`403 (agent-grant-revoked)`** | **PASSED** |
| **Stage 5** | 跨主机审计快照一致性 | 节点 1 与节点 2 各自导出 `/agent/audit`，两份 JSON 逐字节完全一致（`j1 == j2`, `completed_turn_count = 2`, `total_tokens_used = 18`） | **PASSED** |
| **Stage 6** | 节点 1 副本 `SIGKILL` 零停机切换 | 向节点 1 `veronica-a3-rep-a` 发送 `SIGKILL` 后，节点 2 `veronica-a3-rep-b` 零中断返回与 Stage 5 逐字节一致的审计快照，并继续完成 `g-cloud-postkill` 第 3 轮受治理调用（`completed_turn_count = 3`, `total_tokens_used = 25`） | **PASSED** |
| **Stage 7** | PostgreSQL 停服 fail-closed 降级与零密钥泄漏 | 节点 1 `docker stop veronica-pg` 后，节点 2 `GET /ready` 立即返回 **`503`**（`status: not_ready`, `checks.postgres: postgres-unreachable`, 响应体不含密码/DSN/私网 IP）；停服窗口内向节点 2 发送受认证业务请求返回 `500` 且零密码泄漏（同时验证 CT711 不将实例永久锁死为 `_closed=True`） | **PASSED** |
| **Stage 8A** | PostgreSQL 重启后（经历停服窗口请求）透明自愈恢复（CT711 实证 1） | 节点 1 `docker start veronica-pg` 且 `pg_isready` 就绪后，节点 2 `/ready` 恢复 `200`；节点 2 收到恢复后的**首个** `GET /agent/audit` 即直接返回 **`200`** 且与 Stage 6 快照逐字节一致（零瞬时 `500`），并继续完成 `g-cloud-postpg` 第 4 轮受治理调用（`completed_turn_count = 4`, `total_tokens_used = 34`） | **PASSED** |
| **Stage 8B** | PostgreSQL 热连接直接重启（停服期间无请求）透明自愈（CT711 实证 2） | 节点 1 `docker restart veronica-pg` 直接切断节点 2 存活的 `asyncpg` 长连接后，节点 2 收到重启后的**首个** `GET /agent/audit` 经 `is_closed()` / 锁外重连自愈直接返回 **`200`** 且与 Stage 8A 快照逐字节一致 | **PASSED** |

> 注：本轮联调首跑 Stage 8 时直接捕获了真实生产故障恢复缺陷（`PostgresAgentStoreBundle` 缓存连接未检查 `is_closed()` 且建连失败误置 `_closed=True`），已通过 [CT711](../CT711_POSTGRES_AUTO_RECONNECT_ON_FAILOVER.md) 修复并通过独立审查 `0/0/0` 后，在同套新加坡双主机环境中全量重跑 Stage 1–8B 一次全绿通过。

## 4. 跨 OS + 双语言（Python `3.9.6` / `3.13.16` + Go `1.26.10` Witness）离线验真

全部 3 份来自阿里云新加坡 `linux/amd64` 双主机实跑的防篡改审计快照均已回传本机 macOS `darwin/arm64`，并由三套独立运行环境离线复算通过（`verified: true`）：

| 实机快照 | `completed_turn_count` | `total_tokens_used` | `agent_audit_snapshot_digest` | Python `3.9.6` | Python `3.13.16` | Go `1.26.10` Witness |
|---|---:|---:|---|---|---|---|
| `audit_before_sigkill.json`（Stage 5） | `2` | `18` | `sha256:576fa4c395543bfa97e724c32245ec44f80559eb672693e5a00310868e4f0c9c` | `verified: true` | `verified: true` | `verified: true` |
| `audit_after_sigkill.json`（Stage 6） | `3` | `25` | `sha256:f976d4ccddad617de6c20aa2ecf55e9f18e8679271646dcb3334a8fef03220b1` | `verified: true` | `verified: true` | `verified: true` |
| `audit_post_pg_recovery.json`（Stage 8A/8B） | `4` | `34` | `sha256:188c667f7cafd821db825fcd093192c463bbee1f4b9cd8006c4a74b2b2440ba2` | `verified: true` | `verified: true` | `verified: true` |

## 5. 云端清理与残留边界

- 取证完成后，已从节点 1 与节点 2 删除全部测试容器（`veronica-pg`、`veronica-a3-rep-a`、`veronica-a3-rep-b`）及临时目录/密钥文件（`/tmp/veronica-mh*`、`/tmp/veronica-src*`）。
- 本报告不保存任何临时密码或 Ed25519 私钥。
- 正式 `PlatformIntegrationGate` 与 `C7 ContractArtifactGate` / `ApplicationDependencyLockGate` 仍需由仓库所有者按 [审签记录](C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md) 与 [总清单](C7_AND_LOCK_GATE_SUBMISSION_CHECKLIST.md) 正式签发，不因本实机工程证据自动生效。
