# Veronica r36 `ProductionApproval` 最终审签总包（模块准入、场景评估与生产就绪核查清单）

> [!IMPORTANT]
> **诚实成熟度边界（r36 `12_EXTENSION_AND_KERNEL_FREEZE.md`）**
> 本最终审签总包及自动化 `veronica verify-production-readiness`（[production_readiness_verifier.py](../../src/veronica/production_readiness_verifier.py)）面向授权负责人提供可复现、可离线双语言验真的技术证据汇总与审签操作规程。
> 所有自动化候选卷宗均强制保持 `prototype_only: true`、`formal_module_admission_passed: false`、`formal_scenario_evaluation_passed: false`、`formal_production_readiness_passed: false`、`public_activation_created: false`、`production_approved: false` 及全部 8 项 subject 诚实成熟度标志；**任何本地/CI 自动化输出均不自动等同于正式 `ModuleAdmissionGate`、`ScenarioEvaluation`、`ProductionReadiness` 通过或 `ProductionApproval`，最终生产批准必须由授权负责人在目标生产环境独立签批**。

---

## 1. 上游不可变规范锚点与自动化生产就绪卷宗摘要

以下 6 项规范摘要均经 Apple CPython `3.9.6`、Python `3.13.16` 与零外部依赖 Go `1.26.10` Witness（[tools/witness_go/](../../tools/witness_go/)）跨版本/跨语言复算一致（零 `.git` 依赖）：

| 锚定项 | 规范不可变摘要 | 来源 |
|---|---|---|
| `KernelBaselineRevision` (`kernel_baseline_digest`) | `sha256:162e4fe2f4d15626843fe86bd45ff02bae0d31fc81396da35b6bf20613acf85c` | [R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md](R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md) |
| 已归档 9 方 SoD 公钥环 (`archived_keyring_digest`) | `sha256:88bc7f6c53e7b043938841233d052492c5fffd6125c7c123af21ee8daf860fd7` | [trusted_keyring.json](r36_8gate_signoff/trusted_keyring.json) |
| 已归档 8+1 签名总包 (`archived_signed_bundle_digest`) | `sha256:3216beaafe678a385399f4adf8df7d9abcf6b36cdab44fd18a41ec5d0fb4b935` | [signed_gate_bundle.json](r36_8gate_signoff/signed_gate_bundle.json) |
| 部署资格候选报告 (`deployment_qualification_digest`) | `sha256:9a51dd9df280f3e344ad3d2ca4318b85a74e8d3de4690b98391cd4961615e6d4` | [R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md](R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md) |
| 4 规范受治理模块目录 (`module_catalog_digest`) | `sha256:1ca8994ba578f89624130c5b6565fda4b995e0b0f06791d10284f110a769dd86` | [modules/](../../modules/)（4 模块清单 + 入口 SHA256） |
| **`veronica-r36-production-readiness-v1`** (`PR-01`..`PR-08` `8/8`) | **`sha256:fe8bb2d6096f28e6468b8c94f412ece78cf7c8fe925bc54717ebad0c79fc07bf`** | `veronica verify-production-readiness` |

---

## 2. r36 完整成熟度阶梯与证据入口总览

| 阶段 | 范围与核心验证内容 | 机器可复验入口 | 当前正式状态 |
|---|---|---|---|
| **Blueprint r36** | 15 个规范成员、60 项有效 ADR 接受基线 | [R36_BLUEPRINT_ACCEPTANCE.md](R36_BLUEPRINT_ACCEPTANCE.md) | 已接受（上游输入） |
| **C4–C7 契约与依赖锁** | 31 个 `r36_canonical` 包（1,355/1,355 全绿）、`pyproject.toml` 零默认依赖、A2/A3 三平台 SHA256 锁 | [C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md](C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md) | 已归档所有者签发记录 |
| **8+1 Kernel Freeze 签名链** | 9 方职责分离离线 Ed25519 签发（仓库外 `0600` 密钥），Python `cryptography` + Go `crypto/ed25519` 双语言验真 | [R36_8GATE_OWNER_FORMAL_SIGNOFF_RECORD.md](R36_8GATE_OWNER_FORMAL_SIGNOFF_RECORD.md) | 已归档 8+1 签名总包（`public_activation_created: false`） |
| **部署资格（`DQ-01`..`DQ-08`）** | K8s A3 加固、安全头/`413`、3 阶段轮换、SQLite 防符号链接热备、Prometheus 零 PII、`SIGKILL`+`/ready` `503` | [R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md](R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md) | 自动化双语言候选 `8/8`（待目标集群观测后正式签批） |
| **模块准入 + 场景评估 + 生产就绪（`PR-01`..`PR-08`）** | 4 模块准入与级联吊销、多轮会话 B08 工具调用与 BP03R2 字节擦除、OpenAI+MCP 治理、`/ui`+RBAC、上游 8+1 与 `DQ-01`..`DQ-08` 聚合锚定 | `veronica verify-production-readiness` + Go Witness 第 13 子命令 | 自动化双语言候选 `8/8`（`formal_production_readiness_passed: false`） |
| **`ProductionApproval`** | 真实目标生产集群完成上线观测、外部独立授权人签署最终生产批准 | 外部授权负责人独立签发 | **`production_approved: false`（待最终独立签批）** |

---

## 3. 一键双语言自动化生产就绪验真（审签前必跑）

```bash
OUT_DIR="${OUT_DIR:-/tmp/veronica-r36-pr}"
mkdir -p "$OUT_DIR"

# 1. 全隔离运行 PR-01..PR-08（4 模块准入与级联吊销 / 多轮会话工具调用与 BP03R2 擦除 / OpenAI+MCP / UI+RBAC / 上游 8+1 与 DQ-01..DQ-08 锚定 / 治理手册与零依赖诚实边界）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-production-readiness \
  --output "$OUT_DIR/production_readiness.json" >/dev/null

# 2. Python 严格 RFC 8259 离线复验
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-production-readiness \
  --verify-file "$OUT_DIR/production_readiness.json"

# 3. 零外部依赖 Go Witness 第 13 子命令离线跨语言复验（同时复核全部 13/13 Go 单测）
(
  cd tools/witness_go
  go vet ./...
  go test -count=1 ./...
  go run . verify-production-readiness "$OUT_DIR/production_readiness.json"
)
```

---

## 4. 授权负责人最终 `ProductionApproval` 签批核查项

在签署正式 `DeploymentQualificationGate`、`ModuleAdmissionGate`、`ProductionReadiness` 与最终 `ProductionApproval` 前，授权负责人应逐项确认：

1. **双语言技术卷宗一致**：Python CLI `veronica verify-production-readiness --verify-file` 与 Go Witness `verify-production-readiness` 均返回 `verified: true`、`passed_count: 8`、`all_checks_passed: true`，且 `production_readiness_digest` 与第 1 节锚点逐字节一致。
2. **上游 8+1 Ed25519 签名总包有效**：使用锁定 `cryptography` 环境执行 `veronica verify-signed-gate-bundle --file plans/contract_foundation/r36_8gate_signoff/signed_gate_bundle.json --keyring-file plans/contract_foundation/r36_8gate_signoff/trusted_keyring.json --enforce-separation-of-duties`，并经 Go Witness `verify-signed-gate-bundle --keyring ...` 独立验签通过（9 方 SoD 完整、零私钥入仓）。
3. **目标生产集群实机观测完成**：按 [R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md](R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md) 与 [deploy/k8s/](../../deploy/k8s/) 完成目标集群镜像摘要固定（`@sha256:...`）、TLS 1.3 入口边界、`GET /ready`（PostgreSQL `SELECT 1`）、3 阶段零停机密钥轮换、备份恢复与三域审计快照双语言验真（Python CLI `verify-audit-snapshot` / `verify-module-audit-snapshot` / `verify-agent-audit-snapshot` 与 Go Witness `verify-workorder-audit` / `verify-module-audit` / `verify-agent-audit`），并确认 Prometheus `/metrics?format=prometheus` 告警基线就绪且零 PII 泄漏。
4. **独立签批与职责留痕**：由授权负责人在外部治理系统独立签发 `ProductionApproval`，并保留与本次 `kernel_baseline_digest`、`archived_signed_bundle_digest`、`deployment_qualification_digest`、`module_catalog_digest` 及 `production_readiness_digest` 的不可变绑定记录（完整运维与 CLI 手册另见 [DEPLOYMENT_PROTOTYPE.md](../../docs/DEPLOYMENT_PROTOTYPE.md)）。
