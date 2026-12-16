# CT737：仓库所有者授权 r36 8+1 Gate 离线 Ed25519 正式签发、双语言验真与公开制品归档

## 1. Scope

- 依据仓库所有者 2026-12-16 正式授权，在仓库外部隔离目录 `~/.veronica-governance/r36-ed25519-keys/`（目录 `0700`、私钥文件 `0600`、`O_EXCL` 创建，绝不进入仓库且绝不写入日志/标准输出）生成 9 组完全独立的 CSPRNG Ed25519 密钥，严格执行 1-Gate-1-Key 职责分离。
- 全程以零手工 Python 胶水的纯 CLI 工具链（`veronica build-gate-keyring` → 9× `veronica issue-gate-result` → `veronica build-signed-gate-bundle` → `veronica verify-signed-gate-bundle --keyring-file ... --enforce-separation-of-duties` → Go `1.26.10` Witness `verify-signed-gate-bundle --keyring ...`）绑定真实已归档/已复算的不可变证据摘要（CT706/CT713 C7 卷宗与 A2+A3 11 键审签包、D2 新加坡 `linux/arm64` 移交包、CT712 新加坡双主机 `linux/amd64` VPC Stage 8A/8B 审计快照、`modules/` 生命周期与审计快照、CT736 实测 26/26 三份后置 Gate 证据与准备总包），签发完整 8 项前驱 + `KernelFreezeGate` 外部 Ed25519 签名链。
- 仅将公开可验证制品归档至仓库：
  - [plans/contract_foundation/r36_8gate_signoff/trusted_keyring.json](contract_foundation/r36_8gate_signoff/trusted_keyring.json)（`veronica-r36-gate-keyring-v1`，仅含 9 组公钥与职责分离白名单，零私钥）；
  - [plans/contract_foundation/r36_8gate_signoff/signed_gate_bundle.json](contract_foundation/r36_8gate_signoff/signed_gate_bundle.json)（`veronica-r36-signed-gate-bundle-v1`，含 9 条 Ed25519 签名信封与 `eligible_for_freeze_decision: true`、`public_activation_created: false`、`production_approved: false`）；
  - [plans/contract_foundation/R36_8GATE_OWNER_FORMAL_SIGNOFF_RECORD.md](contract_foundation/R36_8GATE_OWNER_FORMAL_SIGNOFF_RECORD.md)（无 `.git` 自包含的正式签发归档记录、全 9 Gate 证据绑定明细、Python + Go 双语言离线复验命令、私钥托管边界及诚实成熟度披露）。
- 在 [plans/contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md](contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md) 补充已归档正式签发记录与公开制品入口（保持既有全部 11/11 规范摘要逐字零漂移）。

## 2. Non-goals

- 绝不将任何 Ed25519 私钥写入仓库、Git 历史、文档、stdout 或 stderr。
- 严格遵守 r36 `12_EXTENSION_AND_KERNEL_FREEZE.md` 非自循环与分离原则：不修改 `src/`、`spec/contract/source_inputs/`、`pyproject.toml`、`tools/witness_go/` 或 8 项 subject 诚实成熟度标志；`public_activation_created: false` 与 `production_approved: false` 保持不变。
- 如实披露全部 9 组离线密钥由仓库所有者在本地隔离目录单方托管用于本次授权签发归档（跨组织硬件 HSM / 独立第三方审计委员会密钥托管属于后续生产治理演进事项），绝不冒充外部第三方机构签章或生产批准。

## 3. 适用权威输入与所有权边界

- 执行基线：CT736 合入后的 `main` 基线（分支 `codex/ct737-owner-8gate-ed25519-formal-signoff-archive`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`plans/contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md`、`plans/contract_foundation/C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md`、`plans/contract_foundation/MULTIHOST_LINUX_AMD64_VPC_EVIDENCE.md`、`plans/contract_foundation/D2_LINUX_ARM64_TARGET_ENV_EVIDENCE.md`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT737_OWNER_8GATE_ED25519_FORMAL_SIGNOFF_ARCHIVE.md`
  - `plans/contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md`
  - `plans/contract_foundation/R36_8GATE_OWNER_FORMAL_SIGNOFF_RECORD.md`
  - `plans/contract_foundation/r36_8gate_signoff/trusted_keyring.json`
  - `plans/contract_foundation/r36_8gate_signoff/signed_gate_bundle.json`
  - `STATUS.md`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：D / r36 仓库所有者外部 8+1 Gate Ed25519 正式签发归档（非公开激活 / 非生产批准声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、全仓扫描确认 9 组私钥零字节泄漏至仓库任意文件、文档本地链接 100% 有效、零 Git Commit SHA。
2. 裸双版 Python（`3.9.6` & `3.13.16`）执行 `veronica build-gate-keyring --verify-file plans/contract_foundation/r36_8gate_signoff/trusted_keyring.json --enforce-separation-of-duties` 返回 `verified: true, separation_of_duties_verified: true, active_authority_count: 9`。
3. 隔离 Option A2（`tools/runtime/.venv/bin/python`）执行 `veronica verify-signed-gate-bundle --file plans/contract_foundation/r36_8gate_signoff/signed_gate_bundle.json --keyring-file plans/contract_foundation/r36_8gate_signoff/trusted_keyring.json --enforce-separation-of-duties` 返回 `verified: true, crypto_verified: true, eligible_for_freeze_decision: true, separation_of_duties_verified: true, public_activation_created: false, production_approved: false`。
4. 零外部依赖 Go `1.26.10` Witness 执行 `go run . verify-signed-gate-bundle --keyring ... ...` 返回一致 `verified: true, crypto_verified: true, witness_language: "go", eligible_for_freeze_decision: true, public_activation_created: false, production_approved: false`。
5. 复验 `build-freeze-readiness-dossier`、`verify-reproducible`（`486` 文件）与 `verify-security-gate` 零漂移全绿。
6. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：任一私钥字节落入仓库或输出、双语言验签不一致、任一既有规范摘要发生漂移、链接失效或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚（不重写共享历史）。

## 7. 偏差与剩余风险

- **偏差**：无（所有修改严格落入白名单 7 个文件；未修改 `src/`、`spec/contract/source_inputs/`、`pyproject.toml`、`tools/witness_go/` 或 8 项诚实成熟度标志；全仓 7,936 文件扫描确认 9 组离线私钥零字节泄漏）。
- **验证与独立审查结论**：
  - 本地链接 100% 有效（本计划 **4/4**、`R36_8GATE_OWNER_FORMAL_SIGNOFF_RECORD.md` **10/10**、`R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md` **20/20**），零 Git Commit SHA。
  - 裸双版 Python（`3.9.6` & `3.13.16`）`build-gate-keyring --verify-file --enforce-separation-of-duties` 验真通过（9 密钥 / 9 机构，`keyring_digest = sha256:88bc7f6c...`）。
  - 隔离 Option A2（`tools/runtime/.venv/bin/python`）`verify-signed-gate-bundle --keyring-file ... --enforce-separation-of-duties` 与零外部依赖 Go `1.26.10` Witness `verify-signed-gate-bundle --keyring ...` 双语言一致返回 `verified: true, crypto_verified: true, eligible_for_freeze_decision: true, passed_predecessor_count: 8, signed_result_count: 9, public_activation_created: false, production_approved: false`（`signed_gate_bundle_digest = sha256:3216beaa...`）。
  - 既有 `build-freeze-readiness-dossier`（`sha256:8188523a...`）与 `verify-reproducible`（`486` 文件，`sha256:d7534d1e...`）完全零漂移。
  - 独立只读审查首审即 **`P1=0, P2=0, P3=0` APPROVED**，全仓零遗留 P3。
- **剩余风险与诚实边界**：全部 9 组离线私钥由仓库所有者在仓库外部 `~/.veronica-governance/r36-ed25519-keys/`（`0700`/`0600`）单方离线托管，跨组织硬件 HSM / 独立第三方审计委员会分权托管属于后续生产治理演进事项；`public_activation_created: false` 与 `production_approved: false` 及全部 8 项诚实成熟度标志保持不变，公开激活、`modules/` 正式准入、部署资格验证与生产批准仍须后续独立决策。
