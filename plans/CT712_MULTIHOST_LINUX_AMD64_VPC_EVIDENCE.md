# CT712：阿里云新加坡双主机 `linux/amd64` VPC 跨机方案 A3 实机取证归档与双语言（Python + Go）离线复验

## 1. Scope

- 在 `plans/contract_foundation/MULTIHOST_LINUX_AMD64_VPC_EVIDENCE.md` 归档阿里云新加坡可用区 B（`ap-southeast-1b`）两台独立 `x86_64`（`linux/amd64`）ECS 云主机上执行的方案 A3 全 8 阶段（含 Stage 8A 停服窗口受请求后恢复与 Stage 8B 热连接重启直连自愈）跨主机 VPC 实机取证报告。
- 记录无 `.git` 三平台可复现一致性（macOS `darwin/arm64` ↔ 阿里云新加坡 `linux/amd64`，及既有 D2 新加坡 `linux/arm64`）、原生 `linux/amd64` BuildKit 14-wheel SHA256 锁定镜像构建与跨主机流式传输、跨主机并发屏障预算竞态、跨主机即时吊销、`SIGKILL` 零停机切换、PostgreSQL 停服 `503` 零泄漏降级、CT711 首请求 `200` 自动重连自愈，以及 3 份实机审计快照的本地双版 Python（`3.9.6` / `3.13.16`）与零外部依赖 Go `1.26.10` Witness 跨语言离线验真结论。
- 同步更新 `plans/README.md` 与 `STATUS.md`。

## 2. Non-goals

- 不修改任何业务源码（`src/veronica/`、`tools/`、`deploy/`、`spec/`）。
- 不写入任何真实密码、私钥或临时凭据至受跟踪文档。
- 不声明正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已签发通过；全部 8 项诚实成熟度标志保持不变（`original_parents_open = 8600`、`r36_49_formal_status = 'not_executed'`）。

## 3. 适用权威输入与所有权边界

- 执行基线：CT711 合入后的 `main` 基线（分支 `codex/ct712-multihost-linux-amd64-cloud-evidence`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`plans/CT711_POSTGRES_AUTO_RECONNECT_ON_FAILOVER.md`、`plans/CT707_POSTGRES_ADVISORY_LOCK_FENCING.md`、`plans/CT709_LIVE_MULTI_REPLICA_A3_VERIFIER.md`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT712_MULTIHOST_LINUX_AMD64_VPC_EVIDENCE.md`
  - `plans/contract_foundation/MULTIHOST_LINUX_AMD64_VPC_EVIDENCE.md`
  - `STATUS.md`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / `PlatformIntegrationGate` 跨主机 `linux/amd64` VPC 实机取证（非正式 Gate 签发声明）

## 5. 验证计划

1. `git diff --check` 与白名单核对。
2. 零密钥/零私钥扫描（确认受跟踪文档不含任何测试密码或 Ed25519 私钥）。
3. 核验文档内相对路径链接全部有效。
4. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：任何摘要与本地离线 Python/Go 复验不一致、存在凭据泄漏或诚实成熟度边界越界、或独立审查存在未关闭 finding。
- Rollback：未合入前可直接废弃分支；已合入则通过新显式回滚 Commit 恢复。

## 7. 偏差与剩余风险

- **验证结论**：
  - 全部 4 条文档相对链接有效；`git diff --check` 无告警；零凭据/零私钥泄漏；8 项诚实成熟度标志完整保留。
  - `verify-reproducible`（`475` 文件）、`verify-lock-baseline --runtime-lock tools/runtime/requirements.a3.lock.json`（`14` 包）与 `verify-k8s-contracts` 在新加坡 `linux/amd64` 与本机 `darwin/arm64` 逐字节一致；3 份实机审计快照均经 Python `3.9.6`、`3.13.16` 与零外部依赖 Go `1.26.10` Witness 离线验真 `verified: true`。
  - 独立只读首审通过 **`P1=0, P2=0, P3=0`**。
- **剩余风险**：两台阿里云新加坡按量云主机（`i-t4n43shbb53oge38lr0n`、`i-t4n43shbb53oge38lr0m`）已完成容器与临时密钥清理，待仓库所有者确认释放以停止计费；正式 `C7 ContractArtifactGate` / `ApplicationDependencyLockGate` / `PlatformIntegrationGate` / `ProductionApproval` 签发仍由仓库所有者按审签清单执行。
