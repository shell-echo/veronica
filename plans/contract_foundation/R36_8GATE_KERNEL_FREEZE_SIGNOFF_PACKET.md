# Veronica r36 8-Gate 正式审签操作总包（`KernelFreezeGate` 外部签发准备清单）

> [!IMPORTANT]
> **诚实边界与非自循环声明（r36 `11_ARCHITECTURE_ACCEPTANCE.md` & `12_EXTENSION_AND_KERNEL_FREEZE.md`）**
> 本操作总包为仓库所有者与独立 Gate 审签方提供的**可复现、可离线双语言验真**的候选准备材料。
> 总包内所有自动验真制品均强制保留 `prototype_only: true`、`formal_kernel_freeze_passed: false`、`public_activation_created: false`、`production_approved: false` 及全部 8 项 subject 诚实成熟度标志；**任何本地/CI 候选证据均不构成正式 `GateResult`、`KernelFreezeGate` 通过、公开激活或生产批准**。所有正式 `GateResult` 必须由独立授权签发方在外部产生并通过 `veronica verify-kernel-freeze-chain --gate-results-file <path>` 与 Go Witness 双语言核验。

---

## 1. 不可变非自循环 `KernelBaselineRevision` 锁定基线

以下摘要均由纯 stdlib [kernel_freeze_chain.py](../../src/veronica/kernel_freeze_chain.py) 与 [freeze_readiness_dossier.py](../../src/veronica/freeze_readiness_dossier.py) 离线复算（不依赖 `.git` 目录，跨 Apple CPython `3.9.6` 与 Python `3.13.16` 逐字节一致）：

| 基线字段 | 规范内容摘要 / 值 |
|---|---|
| `format` | `veronica-r36-kernel-baseline-revision-v1` |
| `blueprint_revision` | `veronica-blueprint-kernel-v1-revision-0036`（[R36_BLUEPRINT_ACCEPTANCE.md](R36_BLUEPRINT_ACCEPTANCE.md)） |
| `blueprint_digest` | `sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0` |
| `contract_manifest_digest` | `sha256:5f8fe47107439d7b6259c3082d000a450cc2acccb5c7149242d68fd5e811cad8`（31 个 `r36_canonical` 包） |
| `lock_baseline_digest` | `sha256:2f1aa99900c4380cb6539536297d59706ebc121bd0307fcc2e210db328f9e0ae`（`pyproject.toml` 零第三方依赖） |
| `runtime_lock_digests.A2` | `sha256:8e2bdcb9df009fbcbf43fb86212df36872f53c80952b1aef40115668f1931ccf`（[requirements.a2.lock.json](../../tools/runtime/requirements.a2.lock.json)） |
| `runtime_lock_digests.A3` | `sha256:a411551e7daf1e474fd3a7af1c7f5d1000ed26038d2ce823a9ede5a07cc29d9b`（[requirements.a3.lock.json](../../tools/runtime/requirements.a3.lock.json)） |
| `k8s_a3_contracts_digest` | `sha256:8b3edd6904c39a1b8c937a3f9450dbe255a9f85c1199bcc0fe8820a030c76baf`（[deploy/k8s/](../../deploy/k8s/)） |
| `supported_platforms` | `darwin/arm64`, `linux/amd64`, `linux/arm64` |
| `first_baseline_rule` | `true`（`supported_predecessor_digests: []`, `public_extension_targets: []`） |
| **`kernel_baseline_digest`** | **`sha256:162e4fe2f4d15626843fe86bd45ff02bae0d31fc81396da35b6bf20613acf85c`** |

---

## 2. 3 份后置 Gate 自动化候选证据包与总包聚合摘要

全部 26 项实时探测均在隔离环境变量与临时目录中执行，并绑定上述精确 `kernel_baseline_digest`：

| 候选证据制品 | 检查项数 | 规范摘要（Python `3.9.6 == 3.13.16` 逐字节一致） | 诚实状态 |
|---|---|---|---|
| `SecurityGate`（`SEC-01`..`SEC-10`） | `10/10` | `sha256:487a6e51ca820909641d2f207216944784b0be66cc10bedd1a8d84448165f479` | `prototype_only: true`, `formal_gate_passed: false` |
| `ReliabilityGate`（`REL-01`..`REL-08`） | `8/8` | `sha256:4616fe63bffe921ac098f9e5d959e8ec0fffd023a479c3fcdb6aefed3b1d2ac6` | `prototype_only: true`, `formal_gate_passed: false` |
| `CompatibilityEvolutionGate`（`CMP-01`..`CMP-08`） | `8/8` | `sha256:a9d9803026da4ad1eecd575ebb985ba39e4c95ad87f342875d9dad06570c9ff8` | `prototype_only: true`, `formal_gate_passed: false` |
| **`veronica-r36-freeze-readiness-dossier-v1`** | **`26/26`** | **`sha256:8188523acabdbc1df04fb55747a79be2b44427e65a7c4b9148265c6aebab6041`** | **`formal_kernel_freeze_passed: false`, `public_activation_created: false`, `production_approved: false`** |

---

## 3. 有序 8+1 Gate 外部独立签发矩阵

严格对应 `ALL_KERNEL_FREEZE_CHAIN_GATES` 与 Go Witness `r36GateCatalog` 拓扑；任意上游 Gate 缺失、过期、被吊销、失败或跨分支伪造，都将导致 `KernelFreezeGate` 判定 `eligible_for_freeze_decision: false`：

| 序号 | Gate 名称 | `subject_branch` | 必需前驱 Gate | 绑定 `subject_digest` | 已有参考 / 候选证据入口 | 当前正式 `GateResult` 状态 |
|---:|---|---|---|---|---|---|
| 1 | `ContractArtifactGate` | `ContractRevision` | 无 | `contract_manifest_digest`（`sha256:5f8fe471...`） | [C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md](C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md) · [CONTRACT_CLOSEOUT.md](CONTRACT_CLOSEOUT.md) | `not_issued`（待外部 `veronica-r36-gate-result-v1`） |
| 2 | `ApplicationDependencyLockGate` | `ApplicationDependencyLockRevision` | `ContractArtifactGate` | `lock_baseline_digest`（`sha256:2f1aa999...`） | [C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md](C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md) · [tools/runtime/](../../tools/runtime/) | `not_issued`（待外部 `veronica-r36-gate-result-v1`） |
| 3 | `ApplicationBaselineGate` | `ApplicationBaselineRevision` | `ContractArtifactGate`, `ApplicationDependencyLockGate` | 外部目标应用基线摘要 | [D2_LINUX_ARM64_TARGET_ENV_EVIDENCE.md](D2_LINUX_ARM64_TARGET_ENV_EVIDENCE.md) | `not_issued`（待外部目标环境签发） |
| 4 | `PlatformIntegrationGate` | `PlatformIntegrationRevision` | `ContractArtifactGate`, `ApplicationDependencyLockGate`, `ApplicationBaselineGate` | 外部目标平台集成摘要 | [MULTIHOST_LINUX_AMD64_VPC_EVIDENCE.md](MULTIHOST_LINUX_AMD64_VPC_EVIDENCE.md) · [deploy/k8s/](../../deploy/k8s/) | `not_issued`（待外部目标环境签发） |
| 5 | `ExtensionFreezeGate` | `ExtensionQualificationSubjectRevision` | `ApplicationBaselineGate`, `PlatformIntegrationGate` | 外部扩展资格主体摘要 | `public_extension_targets: []`（[modules/](../../modules/)） | `not_issued`（即使 `public_extension_targets: []` 仍须外部以 `applicability: "required"`、`outcome: "passed"` 显式签发，不支持 `not-applicable` 豁免） |
| 6 | `ReliabilityGate` | `KernelBaselineRevision` | `PlatformIntegrationGate` | `kernel_baseline_digest`（`sha256:162e4fe2...`） | `veronica verify-reliability-gate`（`REL-01`..`REL-08` `8/8`） | `not_issued`（待独立审签方签发） |
| 7 | `SecurityGate` | `KernelBaselineRevision` | `PlatformIntegrationGate` | `kernel_baseline_digest`（`sha256:162e4fe2...`） | `veronica verify-security-gate`（`SEC-01`..`SEC-10` `10/10`） | `not_issued`（待独立审签方签发） |
| 8 | `CompatibilityEvolutionGate` | `KernelBaselineRevision` | `PlatformIntegrationGate` | `kernel_baseline_digest`（`sha256:162e4fe2...`） | `veronica verify-compatibility-gate`（`CMP-01`..`CMP-08` `8/8`） | `not_issued`（待独立审签方签发） |
| 9 | **`KernelFreezeGate`** | `KernelBaselineRevision` | 上述全部 8 项前驱 | `kernel_baseline_digest`（`sha256:162e4fe2...`） | `veronica build-freeze-readiness-dossier` + `veronica verify-kernel-freeze-chain` | `not_issued`（仅在 8 前驱全有效且独立授权人签批后产出） |

---

## 4. 独立审签方一键复算与双语言离线验真命令

### 4.1 生成并双语言验真 3 份候选证据与准备总包

```bash
OUT_DIR=/tmp/veronica-r36-signoff
mkdir -p "$OUT_DIR"

# 1. 生成 3 份候选证据包并由 Python 严格离线复验
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-security-gate \
  --output "$OUT_DIR/security_gate_evidence.json" >/dev/null
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-security-gate \
  --verify-file "$OUT_DIR/security_gate_evidence.json"

PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-reliability-gate \
  --output "$OUT_DIR/reliability_gate_evidence.json" >/dev/null
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-reliability-gate \
  --verify-file "$OUT_DIR/reliability_gate_evidence.json"

PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-compatibility-gate \
  --output "$OUT_DIR/compatibility_gate_evidence.json" >/dev/null
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-compatibility-gate \
  --verify-file "$OUT_DIR/compatibility_gate_evidence.json"

# 2. 聚合生成 r36 8-Gate 准备总包并由 Python 离线复验
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli build-freeze-readiness-dossier \
  --security-evidence "$OUT_DIR/security_gate_evidence.json" \
  --reliability-evidence "$OUT_DIR/reliability_gate_evidence.json" \
  --compatibility-evidence "$OUT_DIR/compatibility_gate_evidence.json" \
  --output "$OUT_DIR/freeze_readiness_dossier.json" >/dev/null
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli build-freeze-readiness-dossier \
  --verify-file "$OUT_DIR/freeze_readiness_dossier.json"

# 3. 零外部依赖 Go 第二语言 Witness 独立离线验真（防篡改、防跨 Gate 替换、防重复 JSON 键）
(
  cd tools/witness_go
  go test -v ./...
  go run . verify-gate-evidence --expected-gate SecurityGate "$OUT_DIR/security_gate_evidence.json"
  go run . verify-gate-evidence --expected-gate ReliabilityGate "$OUT_DIR/reliability_gate_evidence.json"
  go run . verify-gate-evidence --expected-gate CompatibilityEvolutionGate "$OUT_DIR/compatibility_gate_evidence.json"
  go run . verify-freeze-readiness-dossier "$OUT_DIR/freeze_readiness_dossier.json"
)
```

### 4.2 外部正式 `veronica-r36-gate-result-v1` 签发后执行 8-Gate 冻结链核验

当各独立 Gate 授权方完成目标环境验收并按 [kernel_freeze_chain.py](../../src/veronica/kernel_freeze_chain.py) 中 `build_gate_result(...)` 规范外部出具 8 项前驱 + `KernelFreezeGate` 的 `veronica-r36-gate-result-v1` 对象数组（写入 `<external_gate_results.json>`）后，执行双语言冻结链核验：

```bash
OUT_DIR="${OUT_DIR:-/tmp/veronica-r36-signoff}"
mkdir -p "$OUT_DIR"

PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-kernel-freeze-chain \
  --gate-results-file /path/to/external_gate_results.json \
  --as-of-utc "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
  --output "$OUT_DIR/kernel_freeze_chain_report.json"

PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-kernel-freeze-chain \
  --verify-file "$OUT_DIR/kernel_freeze_chain_report.json"

(cd tools/witness_go && go run . verify-kernel-freeze-chain "$OUT_DIR/kernel_freeze_chain_report.json")
```

### 4.3 外部 Ed25519 密码学签发与 Python / Go `crypto/ed25519` 双语言离线验签（纯 CLI，零 Python 胶水）

对于需要密码学不可否认性与按 Gate 职责分离（Separation of Duties）的外部签发流程，使用 [signed_gate_bundle.py](../../src/veronica/signed_gate_bundle.py) 与 [cli.py](../../src/veronica/cli.py) 提供的纯 CLI 工具链操作 3 类防篡改制品（`veronica-r36-gate-keyring-v1`、`veronica-r36-signed-gate-result-v1`、`veronica-r36-signed-gate-bundle-v1`）：

1. **治理方离线构建并验真职责分离可信公钥环（`trusted_keyring.json`）**：准备仅含公钥的 JSON 规范文件 `keyring_spec.json`（`{"keys": {"<key_id>": {"public_key_hex": "...", "issuer_authority": "...", "allowed_gates": [...], "revoked": false}}}`，严禁包含私钥），通过 `--enforce-separation-of-duties` 强制校验至少 2 个独立机构、禁止单钥/单机构合并 `KernelFreezeGate` 与前驱 Gate、禁止同公钥多别名与 Unicode 隐形/控制字符伪造：

```bash
OUT_DIR="${OUT_DIR:-/tmp/veronica-r36-signoff}"
mkdir -p "$OUT_DIR"

PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli build-gate-keyring \
  --spec-file /path/to/keyring_spec.json \
  --enforce-separation-of-duties \
  --output "$OUT_DIR/trusted_keyring.json"

PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli build-gate-keyring \
  --verify-file "$OUT_DIR/trusted_keyring.json" \
  --enforce-separation-of-duties
```

2. **各独立 Gate 签发方离线签发单条 `veronica-r36-signed-gate-result-v1`**（使用安装锁定 `cryptography` 的隔离环境如 `tools/runtime/.venv/bin/python`；私钥文件必须为非符号链接普通文件、内容为 64 位十六进制 raw 32 字节 Ed25519 私钥，解析错误与输出绝不回显私钥内容）：

```bash
OUT_DIR="${OUT_DIR:-/tmp/veronica-r36-signoff}"
mkdir -p "$OUT_DIR"

# 示例：SecurityGate 独立签发方签发绑定 KernelBaselineRevision 与候选证据摘要的 Ed25519 信封
PYTHONPATH=src:spec/contract/source_inputs tools/runtime/.venv/bin/python -B -m veronica.cli issue-gate-result \
  --gate-name SecurityGate \
  --kernel-baseline-digest sha256:162e4fe2f4d15626843fe86bd45ff02bae0d31fc81396da35b6bf20613acf85c \
  --subject-digest sha256:162e4fe2f4d15626843fe86bd45ff02bae0d31fc81396da35b6bf20613acf85c \
  --issuer-authority veronica-independent-security-board \
  --issuer-key-id sec-board-ed25519-01 \
  --private-key-file /secure/offline/sec-board-ed25519-01.hex \
  --evidence-manifest-digest sha256:487a6e51ca820909641d2f207216944784b0be66cc10bedd1a8d84448165f479 \
  --valid-from-utc 2026-12-15T00:00:00Z \
  --valid-until-utc 2027-06-15T00:00:00Z \
  --predecessor PlatformIntegrationGate=sha256:<platform_integration_gate_result_digest> \
  --output "$OUT_DIR/signed_security_gate.json"
```

3. **汇总生成 `veronica-r36-signed-gate-bundle-v1` 并使用外部可信公钥环执行 Python + Go 双语言离线真签名验真**（强制携带 `--keyring-file` / `--keyring` 锚定外部公钥环，阻断攻击者自签公钥环替换；零外部依赖 Go Witness 直接使用 Go 标准库 `crypto/ed25519` 验签并脱离 Python 独立重算完整 8+1 冻结链）：

```bash
OUT_DIR="${OUT_DIR:-/tmp/veronica-r36-signoff}"
mkdir -p "$OUT_DIR"

# 汇总全部 9 份外部签名结果并生成防篡改总包（强制真 Ed25519 验签 + 职责分离）
PYTHONPATH=src:spec/contract/source_inputs tools/runtime/.venv/bin/python -B -m veronica.cli build-signed-gate-bundle \
  --keyring-file "$OUT_DIR/trusted_keyring.json" \
  --signed-result "$OUT_DIR/01_contract_artifact_gate.json" \
  --signed-result "$OUT_DIR/02_application_dependency_lock_gate.json" \
  --signed-result "$OUT_DIR/03_application_baseline_gate.json" \
  --signed-result "$OUT_DIR/04_platform_integration_gate.json" \
  --signed-result "$OUT_DIR/05_extension_freeze_gate.json" \
  --signed-result "$OUT_DIR/06_reliability_gate.json" \
  --signed-result "$OUT_DIR/07_security_gate.json" \
  --signed-result "$OUT_DIR/08_compatibility_evolution_gate.json" \
  --signed-result "$OUT_DIR/09_kernel_freeze_gate.json" \
  --as-of-utc "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
  --enforce-separation-of-duties \
  --output "$OUT_DIR/signed_gate_bundle.json"

# Python 离线验签（外部可信公钥环锚定 + 职责分离 + 强制真 Ed25519 验签）
PYTHONPATH=src:spec/contract/source_inputs tools/runtime/.venv/bin/python -B -m veronica.cli verify-signed-gate-bundle \
  --file "$OUT_DIR/signed_gate_bundle.json" \
  --keyring-file "$OUT_DIR/trusted_keyring.json" \
  --enforce-separation-of-duties

# 零外部依赖 Go Witness 原生 crypto/ed25519 独立离线验签
(
  cd tools/witness_go
  go run . verify-signed-gate-bundle \
    --keyring "$OUT_DIR/trusted_keyring.json" \
    "$OUT_DIR/signed_gate_bundle.json"
)
```

### 4.4 正式签发前一键隔离沙箱演练（`veronica rehearse-8gate-signoff`）

在正式启用离线治理私钥前，可在任意机器上一键演练完整 9 方职责分离纯 CLI 签发、1-bit 篡改/伪造公钥环双负测与 Go Witness `crypto/ed25519` 跨语言验签（演练仅在临时沙箱生成 `0o600` CSPRNG 临时密钥并在退出时销毁，报告强制标注 `rehearsal_only: true`、`formal_kernel_freeze_passed: false`、`public_activation_created: false`、`production_approved: false`）：

```bash
OUT_DIR="${OUT_DIR:-/tmp/veronica-r36-signoff}"
mkdir -p "$OUT_DIR"

PYTHONPATH=src:spec/contract/source_inputs tools/runtime/.venv/bin/python -B -m veronica.cli rehearse-8gate-signoff \
  --require-go-witness \
  --output "$OUT_DIR/rehearsal_report.json"

# 裸 stdlib Python 即可离线验真演练报告（无需 cryptography）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli rehearse-8gate-signoff \
  --verify-file "$OUT_DIR/rehearsal_report.json"
```

> 核验通过且输出 `eligible_for_freeze_decision: true` 后，仍严守 r36 `12_EXTENSION_AND_KERNEL_FREEZE.md` 分离原则：`public_activation_created: false`、`production_approved: false`。后续正式公开激活、模块正式准入、部署资格验证与生产批准必须由授权负责人另行独立签批。
>
> **已归档的仓库所有者离线 Ed25519 8+1 签发记录（CT737）**：见 [R36_8GATE_OWNER_FORMAL_SIGNOFF_RECORD.md](R36_8GATE_OWNER_FORMAL_SIGNOFF_RECORD.md)、公开可信公钥环 [trusted_keyring.json](r36_8gate_signoff/trusted_keyring.json) 与公开签名总包 [signed_gate_bundle.json](r36_8gate_signoff/signed_gate_bundle.json)（零私钥入仓，已通过 Python `cryptography` + Go `1.26.10` `crypto/ed25519` 双语言离线验真）。
