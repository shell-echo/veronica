# Veronica r36 云端真实 Kubernetes（`v1.37.3+k3s1`）生产候选集群部署观测报告

> [!IMPORTANT]
> **诚实成熟度边界（r36 `12_EXTENSION_AND_KERNEL_FREEZE.md`）**
> 本报告为真实云端 `linux/amd64` Kubernetes 生产候选集群按 [deploy/k8s/](../../deploy/k8s/)、[R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md](R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md) 与 [R36_PRODUCTION_APPROVAL_SIGNOFF_PACKET.md](R36_PRODUCTION_APPROVAL_SIGNOFF_PACKET.md) 执行上线、密钥轮换、故障切换、备份恢复与 SLO 观测后归档的脱敏客观技术证据（零私钥、零数据库密码、零公网 IP、零 Git Commit SHA）。
> 报告本身**不自动等同于**正式 `DeploymentQualificationGate`、`ProductionReadiness` 或 `ProductionApproval`；最终生产批准仍须由授权负责人审阅本证据与上游锚点后独立签批。

---

## 1. 目标云端集群环境与不可变构建锚点

| 观测维度 | 实测记录 |
|---|---|
| 观测日期 | `2026-12-16`（UTC+8） |
| 云环境与架构 | 阿里云新加坡（`ap-southeast-1`）`ecs.e-c1m2.large`（`2 vCPU / 4 GiB`、`Ubuntu 24.04`、`linux/amd64`） |
| Kubernetes 发行版 | CNCF 认证 `k3s` — Server / Client **`v1.37.3+k3s1`**（Kustomize `v5.8.1`） |
| 命名空间与编排资产 | `veronica-prod-candidate`；完整应用 [deploy/k8s/](../../deploy/k8s/) 全部清单（`deployment.yaml`、`service.yaml`、`pdb.yaml`、`networkpolicy.yaml` + `Secret`/`ConfigMap`） |
| 无 `.git` 跨架构可复现核验 | `veronica verify-reproducible` 在云端 `linux/amd64` 实测 `file_count = 488`、`isolated_has_git = false`、`source_tree_digest = sha256:75c0fc3285243e6428493b0eee0d9c0639432fc3290f1ef1aa15c37ac784bf00`（与 macOS `darwin/arm64` 逐字节一致） |
| 不可变应用镜像（`Dockerfile.a3`） | 本机 `linux/amd64` 实机构建并导入 `k3s` containerd，OCI manifest 摘要 `sha256:a5beef8729e5ee4ac4ea11a9c4f5d77d5c002ea5b68cf60eba897fd6e21c7ba4`（`51.8 MiB`） |
| PostgreSQL 16 镜像 | `docker.io/library/postgres:16-alpine`（OCI index 摘要 `sha256:38fc304aa5b136f221507ef048367b45c83eb46f171b72bb944de128966a79d6`） |
| 上游不可变锚点 | `kernel_baseline_digest = sha256:162e4fe2f4d15626843fe86bd45ff02bae0d31fc81396da35b6bf20613acf85c`；`k8s_a3_contracts_digest = sha256:8b3edd6904c39a1b8c937a3f9450dbe255a9f85c1199bcc0fe8820a030c76baf`；`deployment_qualification_digest = sha256:9a51dd9df280f3e344ad3d2ca4318b85a74e8d3de4690b98391cd4961615e6d4`；`production_readiness_digest = sha256:fe8bb2d6096f28e6468b8c94f412ece78cf7c8fe925bc54717ebad0c79fc07bf` |

---

## 2. Pod 安全加固与 6 阶段实机观测结果

| 阶段 | 观测项目 | 实测结果 |
|---|---|---|
| **Stage 1–2** | `deploy/k8s/` 上线与安全加固 | `deployment/veronica-a3` 滚动上线 **2/2 Ready**（`maxUnavailable: 0`、`PodDisruptionBudget minAvailable: 1`、`NetworkPolicy` 已生效）；`kubectl exec` 实测 `id -u == 10001`（非 root），`touch /app/should_fail` 写入失败（只读根文件系统生效） |
| **Stage 3A** | 探针、入口头与未鉴权阻断 | `GET /health` → `200`（`status: "ok"`）；`GET /ready` → `200`（PostgreSQL `SELECT 1` 实时通过、零密码泄漏）；`GET /ui` → `200`（`X-Content-Type-Options: nosniff`）；未签名请求与阶段 1 未入环 `k2` 签名均返回 **`401`** |
| **Stage 3B** | 多副本 PG16 会话、OpenAI、RBAC 与并发 Fencing | `admin-1` 委派 BP03 Grant → `agent-op-1` 在共享 PostgreSQL 16 执行 2 轮持久多轮会话并完成 BP03R2 显式删除（`state: "deleted"`）；OpenAI `/openai/v1/chat/completions` 返回 `200`；`auditor-1` 只读审计 `200`、写 Grant 返回 **`403`**；`tenant-prod-2` 跨租户访问返回 **`403`**；双线程并发屏障预算竞态严格返回 **`[200, 403]`**（验证 `pg_advisory_lock` 多副本分布式 fencing） |
| **Stage 4** | 3 阶段零停机 Ed25519 公钥环轮换 | 通过更新只读 `ConfigMap/veronica-ed25519-pubkeys` + `kubectl rollout restart deployment/veronica-a3`：阶段 2（`k1 + k2` 重叠）双钥均返回 **`200`**；阶段 3（移除 `k1` 仅留 `k2`）`k2` 返回 **`200`** 且旧 `k1` 即刻拒绝 **`401`**，全程零停机 |
| **Stage 5A** | 单 Pod 强杀零停机故障切换 | 对 1 个运行中 Pod 执行 `kubectl delete pod --grace-period=0 --force`，存活副本即刻响应 `/ready` **`200`**，Service 收敛响应 `200`，Deployment 自动拉起新副本恢复 **2/2 Ready** |
| **Stage 5B** | PostgreSQL 停服 fail-closed 与自愈 | 将 `deployment/postgres` 缩容至 `0` 后，直探 Pod `GET /ready` fail-closed 返回 HTTP **`503`**（`status: "not_ready"`, `checks.postgres: "postgres-unreachable"`, 零 DSN/密码/路径泄漏）；恢复 `replicas=1` 后 `/ready` 自动回归 **`200`** |
| **Stage 6A** | `pg_dump` 自定义格式备份与 `pg_restore` 恢复连续性 | 实机在 PostgreSQL 16 Pod 执行 `pg_dump --format=custom` → 断开会话 + `dropdb` + `createdb` → `pg_restore --no-owner`，恢复后以 `k2` 拉取 `GET /v1/tenants/tenant-prod-1/agent/audit`，确认 `completed_turn_count = 4`、`total_tokens_used = 15`，且恢复前后审计快照摘要**逐字节一致**（`sha256:3a7f42b0626e65b6166bd3c1ecb164505f1305b19f082b7547f58e52b364289f`） |
| **Stage 6B** | Prometheus `/metrics` SLO 与零 PII 核查 | Ed25519 `k2` 签名抓取 `GET /metrics?format=prometheus` 返回 **`200`**（`veronica_integrity_errors_500_total 0`、`veronica_formal_gate_passed{gate="deployment_qualified"} 0`、`veronica_formal_gate_passed{gate="production_approved"} 0`，零密码/租户/主体 PII）；未鉴权请求被拒 **`401`** |

---

## 3. 实机恢复后审计快照的双语言三环境离线复验

将云端集群 `pg_restore` 恢复后导出的脱敏审计快照（`tenant_id: "tenant-prod-1"`, `completed_turn_count: 4`, `total_tokens_used: 15`, `agent_audit_snapshot_digest: "sha256:3a7f42b0626e65b6166bd3c1ecb164505f1305b19f082b7547f58e52b364289f"`）拉回本地后，分别使用 3 套独立工具离线复验，结果全部一致通过：

| 离线验真工具 | 执行命令 | 验真结论 |
|---|---|---|
| Apple CPython `3.9.6` | `veronica verify-agent-audit-snapshot --file <snapshot>` | `verified: true`，摘要匹配 `sha256:3a7f42b0...` |
| Python `3.13.16` | `veronica verify-agent-audit-snapshot --file <snapshot>` | `verified: true`，摘要匹配 `sha256:3a7f42b0...` |
| 零外部依赖 Go `1.26.10` Witness | `go run . verify-agent-audit <snapshot>` | `verified: true`（`witness_language: "go"`），摘要匹配 `sha256:3a7f42b0...` |

---

## 4. 凭据清理与后续签批入口

- 本次实机观测所用临时 Ed25519 私钥（`k1`、`k2`）仅存在于云端临时目录（`0700`/`0600`），观测结束后已立即从云端彻底销毁（`rm -rf`），从未写入仓库或任何归档文件。
- 授权负责人可结合本云端实机部署观测证据、[R36_8GATE_OWNER_FORMAL_SIGNOFF_RECORD.md](R36_8GATE_OWNER_FORMAL_SIGNOFF_RECORD.md)、[R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md](R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md) 与 [R36_PRODUCTION_APPROVAL_SIGNOFF_PACKET.md](R36_PRODUCTION_APPROVAL_SIGNOFF_PACKET.md)，按需独立签发正式 `DeploymentQualificationGate`、`ProductionReadiness` 与最终 `ProductionApproval`。
