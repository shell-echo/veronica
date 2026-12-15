# CT713：正式登记仓库所有者 G1-A（`ApplicationDependencyLockGate`）+ G2-A（C7 `ContractArtifactGate`）签发决议并绑定 CT712 双主机 `linux/amd64` 实机证据

## 1. Scope

- 在 `plans/contract_foundation/C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md` 与 `plans/contract_foundation/C7_AND_LOCK_GATE_SUBMISSION_CHECKLIST.md` 正式登记仓库所有者于 **2026-12-15 15:04 Asia/Shanghai** 对 **G1-A（`ApplicationDependencyLockGate`）+ G2-A（C7 `ContractArtifactGate`）** 决议单的正式签发批准（`owner_signed_off_g1a_g2a`）。
- 同步将 CT711（PostgreSQL 故障自愈重连）与 CT712（阿里云新加坡双主机 `linux/amd64` VPC 全 8 阶段跨机实机取证与 Python/Go 双语言离线验真）纳入审签证据总表，形成三架构（`darwin/arm64` / `linux/arm64` / `linux/amd64`）完整支撑。
- 严格遵循 r36 `12_EXTENSION_AND_KERNEL_FREEZE.md` 的**非自循环 subject/evidence 原则**：不在 subject 源码与 preflight 报告内反向改写 8 项诚实成熟度标志（`formal_contract_gate_passed = False`、`contract_issued = False`、`application_dependency_lock_passed = False`、`platform_integration_gate_passed = False`、`deployment_qualified = False`、`production_approved = False`、`original_parents_open = 8600`、`r36_49_formal_status = "not_executed"`），而是明确后续通过外部不可变 `GateResult` 与 `KernelBaselineRevision`（CT714/CT715）从外部绑定已锁定 subject 摘要。
- 同步更新 `plans/README.md` 与 `STATUS.md`。

## 2. Non-goals

- 不修改 `src/veronica/`、`spec/contract/source_inputs/`、`tools/` 或任何既有多语言验真契约。
- 不伪造或提前声称 8 项 Kernel Freeze 前置 Gate、`KernelFreezeDecision` 或 `ProductionApproval` 已全部通过。
- 不写入任何临时密码或私钥。

## 3. 适用权威输入与所有权边界

- 执行基线：CT712 合入后的 `main` 基线（分支 `codex/ct713-owner-g1a-g2a-formal-signoff-record`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/11_ARCHITECTURE_ACCEPTANCE.md`、`12_EXTENSION_AND_KERNEL_FREEZE.md`、`plans/contract_foundation/C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md`、`plans/contract_foundation/MULTIHOST_LINUX_AMD64_VPC_EVIDENCE.md`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT713_OWNER_G1A_G2A_FORMAL_SIGNOFF_RECORD.md`
  - `plans/contract_foundation/C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md`
  - `plans/contract_foundation/C7_AND_LOCK_GATE_SUBMISSION_CHECKLIST.md`
  - `STATUS.md`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：阶段 D / G1-A + G2-A 所有者正式签发登记与 `KernelBaselineRevision` 准入衔接

## 5. 验证计划

1. `git diff --check` 与白名单核对。
2. 校验两份审签文档全部相对路径链接有效。
3. 核验 8 项诚实成熟度标志口径与全部 64 位 SHA256 摘要零漂移。
4. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：链接失效、摘要不一致、违反非自循环 subject/evidence 诚实边界或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则以显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **验证结论**：
  - 两份审签文档全部 28/28 相对路径链接有效，`git diff --check` 无告警，零凭据泄漏，8 项 subject 级诚实标志严格保持不变（遵守 r36 `12_EXTENSION_AND_KERNEL_FREEZE.md` 非自循环 subject/evidence 原则）。
  - 独立只读审查首轮提出 1 项 P2（`k8s_a3_contracts_digest` 校验归属与架构范围精确化）与 2 项 P3（标题顺序与三架构/双架构措辞区分），修正后二轮复审通过 **`P1=0, P2=0, P3=0`**。
- **剩余风险**：下游外部不可变 `KernelBaselineRevision` 与 8 项 Kernel Freeze 前置 Gate 链的纯 stdlib Python 与 Go Witness 双语言机器验真由后续切片 CT714 / CT715 交付。
