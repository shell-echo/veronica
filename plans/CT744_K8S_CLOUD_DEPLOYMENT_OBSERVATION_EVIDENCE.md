# CT744：阿里云新加坡 `linux/amd64` 真实 Kubernetes（`v1.37.3+k3s1`）生产候选集群部署观测与双语言审计归档

## 1. Scope

- 归档无 `.git` 自包含的真实云端 Kubernetes 生产候选集群实机观测报告 [plans/contract_foundation/K8S_CLOUD_DEPLOYMENT_OBSERVATION_EVIDENCE.md](contract_foundation/K8S_CLOUD_DEPLOYMENT_OBSERVATION_EVIDENCE.md)：
  - 完整记录在阿里云新加坡（`ap-southeast-1`）Ubuntu 24.04 `linux/amd64` 云主机上部署真实 CNCF Kubernetes（`v1.37.3+k3s1`）集群的实机观测结果：
    - 无 `.git` 跨架构可复现核验：`file_count = 488`、`isolated_has_git = false`、`source_tree_digest = sha256:75c0fc3285243e6428493b0eee0d9c0639432fc3290f1ef1aa15c37ac784bf00`（与 macOS `darwin/arm64` 逐字节一致）；
    - `Dockerfile.a3` 在 `linux/amd64` 实机构建不可变 OCI 镜像（manifest 摘要 `sha256:a5beef8729e5ee4ac4ea11a9c4f5d77d5c002ea5b68cf60eba897fd6e21c7ba4`）并导入 `k3s` containerd，连同 `postgres:16-alpine` 部署至独立命名空间 `veronica-prod-candidate`；
    - 完整应用仓库 [deploy/k8s/](../deploy/k8s/) 全部清单（2 副本 `veronica-a3`、`maxUnavailable: 0`、非 root UID `10001`、只读根文件系统实测写入失败、`CAP_DROP ALL`、`RuntimeDefault` Seccomp、`PodDisruptionBudget`、`NetworkPolicy`、`ClusterIP Service`、`Secret` 与只读 `ConfigMap`）；
    - 实机全绿验证 6 大生产运维观测场景：
      1. 探针与入口安全（`/health 200`、`/ready 200` PostgreSQL `SELECT 1` 零密码泄漏、`/ui 200` `nosniff`、未签名与未授权 `k2` 均 `401`）；
      2. 多副本 RBAC + PostgreSQL 16 持久多轮会话与 BP03R2 显式擦除 + OpenAI 网关 `200` + 跨租户 `403` + 并发屏障预算竞态严格 `[200, 403]`（`pg_advisory_lock` fencing）；
      3. `ConfigMap` + `kubectl rollout restart` 3 阶段零停机 Ed25519 公钥环轮换（`k1` → `k1+k2` 双通 `200` → `k2` 接管且 `k1` 即刻吊销 `401`）；
      4. 实时强杀单 Pod（`kubectl delete pod --grace-period=0 --force`）存活副本即刻 `200` 接管与自动拉起补齐 `2/2`；
      5. 实时停服 PostgreSQL（`scale replicas=0`）`/ready` fail-closed 返回 HTTP `503`（`postgres-unreachable`，零 DSN/密码泄漏），恢复 `replicas=1` 后 `/ready` 自动回归 `200`；
      6. 实时执行 `pg_dump --format=custom` → `dropdb` → `createdb` → `pg_restore`，恢复后导出 `GET /v1/tenants/tenant-prod-1/agent/audit` 与备份前摘要逐字节一致（`sha256:3a7f42b0626e65b6166bd3c1ecb164505f1305b19f082b7547f58e52b364289f`，`completed_turn_count: 4`、`total_tokens_used: 15`），并经本地 Apple Python `3.9.6`、Python `3.13.16` 与零外部依赖 Go `1.26.10` Witness 三方离线验真 `verified: true`；同步实测 Ed25519 鉴权抓取 Prometheus `GET /metrics?format=prometheus`（`200`、`veronica_integrity_errors_500_total 0`、诚实指标 `0`、零 PII，未鉴权 `401`）。
  - 严守零凭据/零私钥/零公网 IP/零 Git Commit SHA 与诚实成熟度边界（`prototype_only: true`、`formal_deployment_qualification_passed: false`、`public_activation_created: false`、`production_approved: false`）。

## 2. Non-goals

- 不修改 `src/`、`spec/`、`tools/`、`deploy/`、`.github/`、`plans/contract_foundation/r36_8gate_signoff/` 或任何 subject 级诚实成熟度标志。
- 不将云端实机部署观测归档自动宣称为正式 `DeploymentQualificationGate` 通过或 `ProductionApproval`（正式签批必须由授权负责人另行独立签发）。

## 3. 适用权威输入与所有权边界

- 执行基线：CT743 合入后的 `main` 基线（分支 `codex/ct744-k8s-cloud-deployment-observation-evidence`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`deploy/k8s/`、`plans/contract_foundation/R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md`、`plans/contract_foundation/R36_PRODUCTION_APPROVAL_SIGNOFF_PACKET.md`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT744_K8S_CLOUD_DEPLOYMENT_OBSERVATION_EVIDENCE.md`
  - `plans/contract_foundation/K8S_CLOUD_DEPLOYMENT_OBSERVATION_EVIDENCE.md`
  - `STATUS.md`（仅在验收时更新）

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / 目标生产候选 Kubernetes 集群实机部署观测证据归档（非正式 Gate 签发声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、文档本地 Markdown 链接 100% 有效。
2. 静态核查归档文档零私钥、零密码、零公网 IP、零 Git Commit SHA。
3. 复核脱敏实机审计快照经 Apple Python `3.9.6`、Python `3.13.16` 与零外部依赖 Go `1.26.10` Witness 全部返回 `verified: true`。
4. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：链接失效、存在凭据/敏感信息泄漏、诚实成熟度表述偏移或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **无功能、安全或脱敏偏差**；全仓零遗留 P3。
- **验证与审查结论**：
  - 本地链接核查：`CT744` 计划 **2/2**、`K8S_CLOUD_DEPLOYMENT_OBSERVATION_EVIDENCE.md` **7/7**、`plans/README.md` 索引 **1/1** 全部有效；静态扫描确认零私钥、零数据库密码/DSN、零公网/私网 IP 地址、零裸 Git Commit SHA；`git diff --check` 干净。
  - 云端 `v1.37.3+k3s1`（`linux/amd64`）实机恢复后审计快照（`sha256:3a7f42b0626e65b6166bd3c1ecb164505f1305b19f082b7547f58e52b364289f`，`completed_turn_count = 4`，`total_tokens_used = 15`）已通过 Apple Python `3.9.6`、Python `3.13.16` 与零外部依赖 Go `1.26.10` Witness 三方离线验真 `verified: true`。
  - 独立只读审查首审即获 **`APPROVED (P1=0, P2=0, P3=0)`**。
- **剩余边界（诚实成熟度）**：本云端实机部署观测归档严守非正式 Gate 声明（`prototype_only: true`、`formal_deployment_qualification_passed: false`、`public_activation_created: false`、`production_approved: false`）；正式 `DeploymentQualificationGate`、`ProductionReadiness` 与最终 `ProductionApproval` 须由授权负责人审阅本报告与上游归档后独立签发。
