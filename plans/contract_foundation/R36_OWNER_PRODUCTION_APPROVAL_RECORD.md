# Veronica r36 仓库所有者正式生产批准归档记录（`DeploymentQualification` → `ProductionApproval`，CT745）

> [!IMPORTANT]
> **非自循环与诚实治理口径声明（r36 `12_EXTENSION_AND_KERNEL_FREEZE.md`）**
> 1. **非自循环 subject/evidence 隔离**：本归档正式登记仓库所有者于 `2026-12-16 12:26 Asia/Shanghai`（`2026-12-16T04:26:53Z`）作出的外部治理签批决议。依据 r36 非自循环原则，本决议**严禁反向改写**仓库运行态源码（`src/`、`spec/`、`tools/`）及自动化验真 CLI 报告中的 8 项 subject 诚实成熟度标志；所有自动化 CLI 仍保持客观技术探针口径（`prototype_only: true`、`production_approved: false`），所有历史已归档 8+1 Ed25519 签名总包保持不可变。
> 2. **所有者单方签批口径如实披露**：本次签批系**仓库所有者授权批准**，并完整锚定本地/CI 双语言自动化验真（Python `3.9.6`/`3.13.16` + 零外部依赖 Go `1.26.10` Witness）与阿里云新加坡 `linux/amd64` 真实 CNCF Kubernetes（`v1.37.3+k3s1`）集群全 6 阶段实机部署观测证据；如实披露目前未引入外部第三方监管审计机构或跨组织硬件 HSM 分权托管，本记录绝不冒充外部第三方机构背书。

---

## 1. 签批决议摘要

| 治理维度 | 签批内容 |
|---|---|
| 签批主体 | Veronica 仓库所有者（Repository Owner） |
| 授权签批时间 | `2026-12-16 12:26 Asia/Shanghai`（`2026-12-16T04:26:53Z`） |
| 适用规范基线 | Accepted Blueprint `veronica-blueprint-kernel-v1-revision-0036`（[R36_BLUEPRINT_ACCEPTANCE.md](R36_BLUEPRINT_ACCEPTANCE.md)） |
| 本次正式签批决定 | `DeploymentQualificationGate: APPROVED` · `ModuleAdmissionGate (4 canonical modules): APPROVED` · `ScenarioEvaluation: APPROVED` · `ProductionReadiness: APPROVED` · **`ProductionApproval: APPROVED`（针对下表锁定基线）** |
| 独立保留边界 | Subject 代码内 8 项诚实标志保持不变；跨组织外部第三方审计、硬件 HSM 分权托管与对外公开激活发布按需另行独立治理 |

---

## 2. 密码学绑定不可变上游与实机证据锚点全集

本次 `ProductionApproval` 严格绑定以下全部 10 项不可变摘要（任何一项漂移即自动失效，须重新复核并另行签批）：

| 序号 | 锚定项 | 不可变规范摘要 | 权威来源 / 双语言复验入口 |
|---:|---|---|---|
| 1 | `KernelBaselineRevision` (`kernel_baseline_digest`) | `sha256:162e4fe2f4d15626843fe86bd45ff02bae0d31fc81396da35b6bf20613acf85c` | [R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md](R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md) |
| 2 | 已归档 9 方 SoD 可信公钥环 (`archived_keyring_digest`) | `sha256:88bc7f6c53e7b043938841233d052492c5fffd6125c7c123af21ee8daf860fd7` | [trusted_keyring.json](r36_8gate_signoff/trusted_keyring.json) |
| 3 | 已归档 8+1 Ed25519 签名总包 (`archived_signed_bundle_digest`) | `sha256:3216beaafe678a385399f4adf8df7d9abcf6b36cdab44fd18a41ec5d0fb4b935` | [R36_8GATE_OWNER_FORMAL_SIGNOFF_RECORD.md](R36_8GATE_OWNER_FORMAL_SIGNOFF_RECORD.md) · [signed_gate_bundle.json](r36_8gate_signoff/signed_gate_bundle.json) |
| 4 | Kubernetes Option A3 契约 (`k8s_a3_contracts_digest`) | `sha256:8b3edd6904c39a1b8c937a3f9450dbe255a9f85c1199bcc0fe8820a030c76baf` | [deploy/k8s/](../../deploy/k8s/)（6 份清单） |
| 5 | 自动化部署资格报告 (`deployment_qualification_digest`) | `sha256:9a51dd9df280f3e344ad3d2ca4318b85a74e8d3de4690b98391cd4961615e6d4` | [R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md](R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md)（`DQ-01`..`DQ-08` `8/8`） |
| 6 | 4 规范受治理模块目录 (`module_catalog_digest`) | `sha256:1ca8994ba578f89624130c5b6565fda4b995e0b0f06791d10284f110a769dd86` | [modules/](../../modules/)（4 模块清单与入口 SHA256） |
| 7 | 自动化生产就绪卷宗 (`production_readiness_digest`) | `sha256:fe8bb2d6096f28e6468b8c94f412ece78cf7c8fe925bc54717ebad0c79fc07bf` | [R36_PRODUCTION_APPROVAL_SIGNOFF_PACKET.md](R36_PRODUCTION_APPROVAL_SIGNOFF_PACKET.md)（`PR-01`..`PR-08` `8/8`） |
| 8 | 无 `.git` 跨架构运行树 (`source_tree_digest`, `488` 文件) | `sha256:75c0fc3285243e6428493b0eee0d9c0639432fc3290f1ef1aa15c37ac784bf00` | `veronica verify-reproducible`（macOS `darwin/arm64` == 云端 `linux/amd64` 逐字节一致） |
| 9 | 云端 `linux/amd64` 实机构建 `Dockerfile.a3` OCI 镜像 | `sha256:a5beef8729e5ee4ac4ea11a9c4f5d77d5c002ea5b68cf60eba897fd6e21c7ba4` | [K8S_CLOUD_DEPLOYMENT_OBSERVATION_EVIDENCE.md](K8S_CLOUD_DEPLOYMENT_OBSERVATION_EVIDENCE.md)（`v1.37.3+k3s1` 2 副本 UID `10001` 只读实跑） |
| 10 | 云端 K8s `pg_restore` 恢复后审计快照 (`agent_audit_snapshot_digest`) | `sha256:3a7f42b0626e65b6166bd3c1ecb164505f1305b19f082b7547f58e52b364289f` | [K8S_CLOUD_DEPLOYMENT_OBSERVATION_EVIDENCE.md](K8S_CLOUD_DEPLOYMENT_OBSERVATION_EVIDENCE.md)（Python `3.9.6`/`3.13.16` + Go `1.26.10` Witness 三方 `verified: true`） |

---

## 3. 全链路双语言独立复验入口（任一审签方可执行）

无需访问任何云主机或离线私钥，任意审签方均可在隔离环境中逐项复验上述全部核心制品：

```bash
# 1. 双语言复验上游 8+1 Ed25519 归档签名总包与 9 方 SoD
PYTHONPATH=src:spec/contract/source_inputs tools/runtime/.venv/bin/python -B -m veronica.cli verify-signed-gate-bundle \
  --file plans/contract_foundation/r36_8gate_signoff/signed_gate_bundle.json \
  --keyring-file plans/contract_foundation/r36_8gate_signoff/trusted_keyring.json \
  --enforce-separation-of-duties

# 2. 生成并双语言复验部署资格报告与生产就绪卷宗
OUT_DIR="${OUT_DIR:-/tmp/veronica-r36-final-audit}"
mkdir -p "$OUT_DIR"
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-deployment-qualification \
  --output "$OUT_DIR/deployment_qualification.json" >/dev/null
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-production-readiness \
  --output "$OUT_DIR/production_readiness.json" >/dev/null
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-reproducible

# 3. 零外部依赖 Go Witness 独立跨语言验真（含 13/13 单测）
(
  cd tools/witness_go
  go vet ./...
  go test -count=1 ./...
  go run . verify-signed-gate-bundle \
    --keyring ../../plans/contract_foundation/r36_8gate_signoff/trusted_keyring.json \
    ../../plans/contract_foundation/r36_8gate_signoff/signed_gate_bundle.json
  go run . verify-deployment-qualification "$OUT_DIR/deployment_qualification.json"
  go run . verify-production-readiness "$OUT_DIR/production_readiness.json"
)
```

---

## 4. 变更失效与再签批规则

- 任何对 `src/`、`spec/contract/source_inputs/`、`modules/`、`deploy/k8s/`、`tools/runtime/requirements.*.lock.json` 或 `tools/witness_go/` 的后继实质变更，都将产生新的 `source_tree_digest` / `module_catalog_digest` / `kernel_baseline_digest`，不自动继承本签批记录，须按既有变更控制流程重新完成自动化双语言验真与独立再签批。
- 生产上线与运维操作规范继续以 [R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md](R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md) 与 [DEPLOYMENT_PROTOTYPE.md](../../docs/DEPLOYMENT_PROTOTYPE.md) 为准。
