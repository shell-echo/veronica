# CT745：仓库所有者授权 r36 `DeploymentQualification`、`ModuleAdmission`、`ProductionReadiness` 与最终 `ProductionApproval` 正式签批归档

## 1. Scope

- 基于仓库所有者于 `2026-12-16 12:26 Asia/Shanghai`（`2026-12-16T04:26:53Z`）的明确授权，新增无 `.git` 自包含正式签批归档记录 [plans/contract_foundation/R36_OWNER_PRODUCTION_APPROVAL_RECORD.md](contract_foundation/R36_OWNER_PRODUCTION_APPROVAL_RECORD.md)：
  - 正式登记仓库所有者对以下 5 项 r36 后继治理决定（绑定已归档不可变锚点与双语言实机证据）的独立签批：
    1. `DeploymentQualificationGate`（绑定 `deployment_qualification_digest = sha256:9a51dd9d...` + CT744 阿里云新加坡 `linux/amd64` 真实 `k3s v1.37.3+k3s1` 集群全 6 阶段实机观测证据与三方离线复验审计摘要 `sha256:3a7f42b0...`）；
    2. `ModuleAdmissionGate`（覆盖 4 个规范 `modules/` 资产，`module_catalog_digest = sha256:1ca8994b...`，含依赖闭包、沙箱隔离与级联吊销实证）；
    3. `ScenarioEvaluation`（覆盖多轮会话 B08 工具调用与 BP03R2 字节擦除、OpenAI 网关、MCP JSON-RPC 2.0、零 CDN `/ui` + RBAC 职责分离与跨租户 `403`）；
    4. `ProductionReadiness`（绑定 `production_readiness_digest = sha256:fe8bb2d6...`、`PR-01`..`PR-08` `8/8`、双版 Python 5 核心 `19/19` + 全 `30` 集成与 Go 跨语言 `124/124` + Go `1.26.10` Witness `13/13 PASS`）；
    5. **`ProductionApproval`**（针对本次锁定 r36 基线 `kernel_baseline_digest = sha256:162e4fe2...` 与 `488` 文件无 `.git` 运行树 `sha256:75c0fc32...` 的仓库所有者生产批准决定）。
  - 严格遵守 r36 `12_EXTENSION_AND_KERNEL_FREEZE.md` 非自循环 subject/evidence 分离原则：不篡改任何 `src/`、`spec/`、`tools/`、`deploy/`、`plans/contract_foundation/r36_8gate_signoff/` 历史制品及代码内 8 项 subject 诚实成熟度标志；同时如实披露单方所有者治理口径（不冒充独立第三方监管机构审计或跨组织 HSM 托管），并保留公开激活决定与外部托管升级的独立治理边界。

## 2. Non-goals

- 不修改 `src/`、`spec/`、`tools/`、`deploy/`、`.github/`、`plans/contract_foundation/r36_8gate_signoff/` 或任何代码内诚实标志（保持所有自动化 CLI 报告与既有 11/11、5/5、6/6 规范摘要零漂移）。
- 不写入任何私钥、数据库密码、公网/私网 IP 地址或裸 Git Commit SHA。

## 3. 适用权威输入与所有权边界

- 执行基线：CT744 合入后的 `main` 基线（分支 `codex/ct745-owner-production-approval-signoff-record`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`plans/contract_foundation/R36_8GATE_OWNER_FORMAL_SIGNOFF_RECORD.md`、`plans/contract_foundation/R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md`、`plans/contract_foundation/R36_PRODUCTION_APPROVAL_SIGNOFF_PACKET.md`、`plans/contract_foundation/K8S_CLOUD_DEPLOYMENT_OBSERVATION_EVIDENCE.md`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT745_OWNER_PRODUCTION_APPROVAL_SIGNOFF_RECORD.md`
  - `plans/contract_foundation/R36_OWNER_PRODUCTION_APPROVAL_RECORD.md`
  - `STATUS.md`（仅在验收时更新）

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：阶段 D / 仓库所有者最终 `ProductionApproval` 治理签批归档

## 5. 验证计划

1. `git diff --check`、白名单核对、文档全部本地 Markdown 链接 100% 有效。
2. 静态核查零私钥、零密码、零公网/私网 IP、零裸 Git Commit SHA；核对全部 10 项不可变规范摘要与上游已归档文件逐字节一致。
3. 独立复跑 `veronica verify-production-readiness` 与 `veronica verify-reproducible` 确认代码与所有既有摘要零漂移。
4. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：摘要漂移、链接失效、越界修改 subject 代码或诚实标志、存在凭据泄漏或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **无功能、安全或治理口径偏差**；全仓零遗留 P3。
- **验证与审查结论**：
  - 本地链接核查：`CT745` 计划 **1/1**、`R36_OWNER_PRODUCTION_APPROVAL_RECORD.md` **13/13**、`plans/README.md` 索引 **1/1** 全部有效；静态扫描零私钥、零密码、零公网/私网 IP、零裸 Git Commit SHA；`git diff --check` 干净。
  - 独立双语言复验：`verify-signed-gate-bundle`（隔离 A2 `cryptography` + Go `1.26.10` `crypto/ed25519`）、`verify-deployment-qualification`（`8/8`）、`verify-production-readiness`（`8/8`）、`verify-reproducible`（`488` 文件零漂移）与 Go Witness `13/13 PASS` 全部通过；全部 **10/10** 不可变规范锚点逐字节匹配。
  - 独立只读审查首审即获 **`APPROVED (P1=0, P2=0, P3=0)`**。
- **剩余边界（诚实治理口径）**：严守 r36 非自循环原则，subject 代码内 8 项诚实成熟度标志保持不变；本记录如实披露单方仓库所有者签批口径，跨组织外部第三方监管审计、硬件 HSM 分权托管及后续代码变更后的再签批仍按独立治理流程执行。
