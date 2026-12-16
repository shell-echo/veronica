# Veronica r36 仓库所有者 8+1 Gate 离线 Ed25519 正式签发归档记录（CT737）

> [!IMPORTANT]
> **非自循环与诚实成熟度边界（r36 `12_EXTENSION_AND_KERNEL_FREEZE.md`）**
> 1. **非公开激活、非生产批准**：尽管全部 8 项前驱 Gate 与 `KernelFreezeGate` 已由仓库所有者离线 Ed25519 签名并经 Python `cryptography` + Go `1.26.10` `crypto/ed25519` 双语言离线验真（`eligible_for_freeze_decision: true`），本归档严格保持 **`public_activation_created: false`**、**`production_approved: false`** 以及仓库代码与 preflight 制品中全部 8 项 subject 诚实成熟度标志不变。公开激活、`modules/` 正式准入、部署资格验证与最终生产批准仍须后续独立签批。
> 2. **密钥托管口径如实披露**：本次签发使用的 9 组 CSPRNG Ed25519 私钥按 1-Gate-1-Key 职责分离规则保存在仓库外部、仅所有者可读的离线目录（`~/.veronica-governance/r36-ed25519-keys/`，目录 `0700`、文件 `0600`），**零私钥进入仓库或 Git 历史**；如实说明全部 9 组密钥目前处于仓库所有者单机离线单方托管状态，跨组织硬件 HSM / 独立第三方审计委员会分权托管属于后续生产治理升级事项，本归档绝不冒充外部第三方机构背书。

---

## 1. 不可变签名总包与可信公钥环摘要

| 公开归档制品 | 格式 | 规范不可变摘要 | Python `cryptography` | Go `1.26.10` `crypto/ed25519` |
|---|---|---|---|---|
| [trusted_keyring.json](r36_8gate_signoff/trusted_keyring.json) | `veronica-r36-gate-keyring-v1` | `sha256:88bc7f6c53e7b043938841233d052492c5fffd6125c7c123af21ee8daf860fd7` | ✅ `verified: true`（9 密钥 / 9 机构 SoD） | ✅ 外部 `--keyring` 锚定一致 |
| [signed_gate_bundle.json](r36_8gate_signoff/signed_gate_bundle.json) | `veronica-r36-signed-gate-bundle-v1` | `sha256:3216beaafe678a385399f4adf8df7d9abcf6b36cdab44fd18a41ec5d0fb4b935` | ✅ `verified: true`, `crypto_verified: true`, `eligible_for_freeze_decision: true` | ✅ `verified: true`, `crypto_verified: true`, `eligible_for_freeze_decision: true` |
| `chain_evaluation`（嵌入总包） | `veronica-r36-kernel-freeze-chain-v1` | `sha256:37f75fcb9e2c147fd84f5532a4efe9f43356ef6973f9de7d9e2bbc9a7aac417c` | ✅ `passed_predecessor_count: 8` | ✅ 脱离 Python 独立重算逐字节一致 |
| `KernelBaselineRevision` | `veronica-r36-kernel-baseline-revision-v1` | `sha256:162e4fe2f4d15626843fe86bd45ff02bae0d31fc81396da35b6bf20613acf85c` | ✅ 零漂移 | ✅ 零漂移 |

- **授权签发时间窗口**：`valid_from_utc = 2026-12-16T00:00:00Z`、`valid_until_utc = 2027-06-16T00:00:00Z`、`as_of_utc = 2026-12-16T01:35:00Z`（对应 `2026-12-16 09:35 Asia/Shanghai` 仓库所有者正式授权）。
- **诚实分离状态**：`public_activation_created: false`、`production_approved: false`。

---

## 2. 全部 8+1 Gate 签发与真实证据绑定明细

| 序号 | Gate 名称 | 签发密钥 `key_id` | 签发机构 `issuer_authority` | 绑定 `subject_digest` | 绑定 `evidence_manifest_digest`（证据来源） | 不可变 `gate_result_digest` |
|---:|---|---|---|---|---|---|
| 1 | `ContractArtifactGate` | `r36-contract-gate-k1` | `veronica-owner-contract-artifact-board` | `sha256:5f8fe471...`（C5 31 包闭包） | `sha256:ee93adfb...`（[C7 审签记录](C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md) B1/B2/B3 卷宗） | `sha256:5350109692aeb5ec075fde39383e5cbae116d4fa529f53b60741e54dbf9c38dd` |
| 2 | `ApplicationDependencyLockGate` | `r36-deplock-gate-k1` | `veronica-owner-dependency-lock-board` | `sha256:2f1aa999...`（依赖锁基线） | `sha256:20427656...`（[C7 审签记录](C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md) A2+A3 11 键包） | `sha256:97bab4defcdb18f85b4b15b0280680c5f5a6e92cae2e5d1bb2b9f31807574ca0` |
| 3 | `ApplicationBaselineGate` | `r36-appbase-gate-k1` | `veronica-owner-application-baseline-board` | `sha256:d7534d1e...`（无 `.git` 486 文件运行树） | `sha256:21e28b5e...`（[D2 新加坡 `arm64` 实机移交包](D2_LINUX_ARM64_TARGET_ENV_EVIDENCE.md)） | `sha256:e3f1cc57c7fd5dc833e7cf5b5721202cb186a1a2b60ff24bfc0c8434904b0e48` |
| 4 | `PlatformIntegrationGate` | `r36-platint-gate-k1` | `veronica-owner-platform-integration-board` | `sha256:8b3edd69...`（[deploy/k8s/](../../deploy/k8s/) A3 契约） | `sha256:188c667f...`（[CT712 新加坡双主机 `amd64` VPC Stage 8A/8B](MULTIHOST_LINUX_AMD64_VPC_EVIDENCE.md)） | `sha256:06efee4e30182250a6281629abe198cfe7319b52207d8eeb3c09cdc84b9a0f4a` |
| 5 | `ExtensionFreezeGate` | `r36-extfrz-gate-k1` | `veronica-owner-extension-freeze-board` | `sha256:fb2d86b8...`（`modules/` 生命周期报告，`public_extension_targets: []`，显式 `applicability: "required"`） | `sha256:0575424c...`（[modules/](../../modules/) B08 审计快照） | `sha256:ec38306df80eb03cfcb25c2166a74bf29a321c4c59097eec782c441db51b8336` |
| 6 | `ReliabilityGate` | `r36-rel-gate-k1` | `veronica-owner-reliability-board` | `sha256:162e4fe2...`（`KernelBaselineRevision`） | `sha256:4616fe63...`（`verify-reliability-gate` `REL-01`..`REL-08` `8/8`） | `sha256:0d48441c51e5fb2cf437e06b5888ad2c13812035233652e6548192866d41c7e9` |
| 7 | `SecurityGate` | `r36-sec-gate-k1` | `veronica-owner-security-board` | `sha256:162e4fe2...`（`KernelBaselineRevision`） | `sha256:487a6e51...`（`verify-security-gate` `SEC-01`..`SEC-10` `10/10`） | `sha256:bf7b184730747ae6f095649a4ad523225c0fa4a1d03f7a4ec3a4a34b0866d879` |
| 8 | `CompatibilityEvolutionGate` | `r36-compat-gate-k1` | `veronica-owner-compatibility-board` | `sha256:162e4fe2...`（`KernelBaselineRevision`） | `sha256:a9d98030...`（`verify-compatibility-gate` `CMP-01`..`CMP-08` `8/8`） | `sha256:cc2c5ee2c27a0ca92a600ed81c6e86cc78ea77f3df968bdc526e2f3aa465f7e5` |
| 9 | **`KernelFreezeGate`** | `r36-freeze-owner-k1` | `veronica-repository-owner-kernel-freeze-authority` | `sha256:162e4fe2...`（`KernelBaselineRevision`） | `sha256:8188523a...`（[操作总包](R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md) 准备总包 `26/26`） | `sha256:374a27c9ca7a19cba0a032eb9249d7fc1fa35c3eb67bc732c503012cdaaa4727` |

---

## 3. 任意审签方一键离线双语言复验命令

无需访问任何私钥文件，任何人均可使用仓库内公开归档文件执行双语言离线验签：

```bash
# 1. 裸 stdlib Python 验真可信公钥环与 9 方职责分离（零第三方依赖）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli build-gate-keyring \
  --verify-file plans/contract_foundation/r36_8gate_signoff/trusted_keyring.json \
  --enforce-separation-of-duties

# 2. 隔离 Option A2（cryptography）离线真 Ed25519 验签 + 外部公钥环锚定 + 9 方职责分离 + 8+1 链独立复算
PYTHONPATH=src:spec/contract/source_inputs tools/runtime/.venv/bin/python -B -m veronica.cli verify-signed-gate-bundle \
  --file plans/contract_foundation/r36_8gate_signoff/signed_gate_bundle.json \
  --keyring-file plans/contract_foundation/r36_8gate_signoff/trusted_keyring.json \
  --enforce-separation-of-duties

# 3. 零外部依赖 Go Witness 原生 crypto/ed25519 脱离 Python 独立离线验签
(
  cd tools/witness_go
  go run . verify-signed-gate-bundle \
    --keyring ../../plans/contract_foundation/r36_8gate_signoff/trusted_keyring.json \
    ../../plans/contract_foundation/r36_8gate_signoff/signed_gate_bundle.json
)
```

---

## 4. 后续独立治理阶段（尚未激活）

依据 accepted r36 Blueprint 与 [ROADMAP.md](../../docs/ROADMAP.md)：
- 本归档产出受密码学保护、可双语言离线复验的外部 `KernelFreezeGate` 签发链记录；
- 以下阶段仍保持显式未完成状态，须另行独立决策与签发：
  1. **公开激活决定**（`public_activation_created: false`）；
  2. **跨组织独立外部第三方审计与硬件 HSM 分权密钥托管**（如后续进入受监管生产发布）；
  3. **可选业务模块正式准入（`modules/`）与场景/产品 Evaluation**；
  4. **目标生产集群 `DeploymentQualificationGate`、`ProductionReadiness` 与授权负责人最终 `ProductionApproval`**（`production_approved: false`）。
