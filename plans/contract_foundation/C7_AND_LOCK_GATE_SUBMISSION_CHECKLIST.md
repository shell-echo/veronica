# 正式 C7 `ContractArtifactGate` 与 `ApplicationDependencyLockGate` 独立审签总清单（CT675 / CT706 / CT713）

本清单由 [CT675](../CT675_C7_AND_LOCK_GATE_SUBMISSION_BUNDLE.md) 编制、经 [CT706](../CT706_G1A_G2A_FORMAL_SIGNOFF_RECORD_AND_AUDIT.md) 双语言刷新并由 [CT713](../CT713_OWNER_G1A_G2A_FORMAL_SIGNOFF_RECORD.md) 登记仓库所有者 2026-12-15 正式签批 G1-A + G2-A 与 [CT712 双主机 `linux/amd64` VPC 证据](MULTIHOST_LINUX_AMD64_VPC_EVIDENCE.md)，配套统一审签命令 `veronica build-gate-submission`、`veronica verify-c7-blockers` 与零外部依赖 Go `1.26.10` Witness（[tools/witness_go/](../../tools/witness_go/)），供独立 Gate 审核者与仓库所有者在外部不可变 `GateResult` 链核验时逐项双语言离线复验。

> **成熟度声明**：本清单与提交包本身**不构成已通过的正式 `GateResult`**。所有正式 Gate 均须由获授权的独立签发者完成核验后另行签发；在此之前，以下 8 项诚实标志保持严格不变：`formal_contract_gate_passed = False`、`contract_issued = False`、`application_dependency_lock_passed = False`、`platform_integration_gate_passed = False`、`deployment_qualified = False`、`production_approved = False`、`original_parents_open = 8600`、`r36_49_formal_status = "not_executed"`。

## 1. 四大不可变上游证据支柱（全 5 制品双语言零漂移基线）

| 支柱 | 权威文档 / 制品 | 已实证不可变摘要 |
|---|---|---|
| **1. Blueprint r36 与 C5 规范闭包** | [R36_C6_C7_PREFLIGHT_BASELINE.md](R36_C6_C7_PREFLIGHT_BASELINE.md) | `blueprint_digest = sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0`<br>`manifest_digest = sha256:5f8fe47107439d7b6259c3082d000a450cc2acccb5c7149242d68fd5e811cad8` |
| **2. C6 全 31 包同版本 Conformance 与 C7 阻断卷宗** | [R36_C6_C7_PREFLIGHT_BASELINE.md](R36_C6_C7_PREFLIGHT_BASELINE.md) · [CT704](../CT704_31PKG_21SUITE_A3_GO_FINAL_SEAL.md) | **31/31 `passed`（1,355/1,355 全绿，0 失败，0 阻塞）**<br>`conformance_bundle_digest = sha256:17dcc85dfe5c9890e8a2026cf6a63ab75b2001ae47c1b47c7acf4bf501d049c7`<br>C7 三阻断闭合卷宗：`c7_blocker_dossier_digest = sha256:ee93adfbe940cb01f66c419638d1b8ecf6aec58041cb95f7eaf5f3ee75232e7c`（`all_three_blockers_ready_for_signoff: true`） |
| **3. 依赖锁基线与方案 A2/A3 三平台候选锁** | [requirements.a2.lock.json](../../tools/runtime/requirements.a2.lock.json) · [requirements.a3.lock.json](../../tools/runtime/requirements.a3.lock.json) · [AP00_APPLICATION_PLANNING.md](AP00_APPLICATION_PLANNING.md) | `pyproject.toml`: `dependencies = []`（零未锁运行时依赖；`lock_baseline_digest = sha256:2f1aa99900c4380cb6539536297d59706ebc121bd0307fcc2e210db328f9e0ae`）<br>A2 13 包三平台（零 GPL/LGPL）：`sha256:8e2bdcb9df009fbcbf43fb86212df36872f53c80952b1aef40115668f1931ccf`<br>A3 14 包三平台（含 Apache-2.0 `asyncpg 0.32.0`）：`sha256:a411551e7daf1e474fd3a7af1c7f5d1000ed26038d2ce823a9ede5a07cc29d9b` |
| **4. 独立新加坡 `arm64`（D2）+ 双主机 `linux/amd64` VPC 与 K8s 证据** | [D2_LINUX_ARM64_TARGET_ENV_EVIDENCE.md](D2_LINUX_ARM64_TARGET_ENV_EVIDENCE.md) · [MULTIHOST_LINUX_AMD64_VPC_EVIDENCE.md](MULTIHOST_LINUX_AMD64_VPC_EVIDENCE.md) · [CT704](../CT704_31PKG_21SUITE_A3_GO_FINAL_SEAL.md) | 跨 OS `evidence_bundle_digest = sha256:9f5b303f10cd92507c3d884d251786cf8afe925e5eec339135f60cf004708d5a`（`darwin/arm64` ↔ `linux/arm64` ↔ `linux/amd64` 三架构逐字节一致）<br>三报告移交包：`handoff_packet_digest = sha256:21e28b5e3af7fce53bcaa66de64a30df2a01eb9a1ec086f23ebebbc08c12e03d`<br>A2 只读容器：`a2_docker_report_digest = sha256:7c8bc3e49057966d194fc019e2e54aadb5a9b8044e29ea27090a0c40ca9ddd43`<br>A3 双容器栈（含 `GET /ready` & RBAC）：`a3_container_stack_digest = sha256:c8d2bf4a08b086263f79169c6996fc62ffa909ecd712a438d97fd32c63038fe6`<br>K8s 方案 A3 清单契约：`k8s_a3_contracts_digest = sha256:8b3edd6904c39a1b8c937a3f9450dbe255a9f85c1199bcc0fe8820a030c76baf`<br>新加坡双主机 `linux/amd64` VPC Stage 8A/8B 最终快照：`agent_audit_snapshot_digest = sha256:188c667f7cafd821db825fcd093192c463bbee1f4b9cd8006c4a74b2b2440ba2` |

## 2. 独立审签复验命令（Python 零第三方依赖 + Go 独立第二语言 Witness）

```bash
# 1. 生成绑定全部上游证据的统一 11 键 A2+A3 审签提交包（去掉 --a3-container-report 并改用 requirements.a2.lock.json 可生成 10 键 A2 提交包）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli build-gate-submission \
  --runtime-lock tools/runtime/requirements.a3.lock.json \
  --handoff-packet <path/to/handoff_packet.json> \
  --a2-docker-report <path/to/a2_docker_linux_arm64.json> \
  --a3-container-report <path/to/a3_container_stack_report.json> \
  --output /tmp/veronica_gate_submission_a2_a3.json

# 2. 生成 C7 三阻断（B1/B2/B3）闭合审计卷宗
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-c7-blockers \
  --handoff-packet <path/to/handoff_packet.json> \
  --output /tmp/veronica_c7_blocker_closure_dossier.json

# 3. Python 离线防篡改验真
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli build-gate-submission \
  --verify-file /tmp/veronica_gate_submission_a2_a3.json
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-c7-blockers \
  --verify-file /tmp/veronica_c7_blocker_closure_dossier.json

# 4. 零外部依赖 Go 第二语言 Witness 离线跨语言复验（全部 4 类审签制品）
cd tools/witness_go
go run . verify-handoff-packet <path/to/handoff_packet.json>
go run . verify-a3-container-stack <path/to/a3_container_stack_report.json>
go run . verify-gate-submission /tmp/veronica_gate_submission_a2_a3.json
go run . verify-c7-blockers /tmp/veronica_c7_blocker_closure_dossier.json
```

## 3. 正式签批核验表（待外部独立 Gate 执行人按适用 Contract 签发）

| Gate | 核验项 | 当前自动化与双语言预检状态 | 独立签发决定（待外部权威填） |
|---|---|---|---|
| **C7 `ContractArtifactGate`** | 1. C5 `manifest_digest` 与 C6 31/31（1,355/1,355）同版本零漂移<br>2. B1 8,600 原父逐行处置矩阵核验（`unmapped == 0`）<br>3. B2 49 项 r36 新增架构要求实机证据核验（48/48 模块）<br>4. B3 独立外部 Linux `arm64` D2 移交包 + 双主机 `linux/amd64` VPC 证据与 A3 双容器报告双语言离线验真 | 全 5 制品 + CT712 双主机快照均经 Python `3.9.6`/`3.13.16` + Go `1.26.10` Witness 验真通过（`all_three_blockers_ready_for_signoff: true`）；严守 r36 非自循环规则保留 subject 代码内 `formal_contract_gate_passed = false` | `owner_signed_off_g2a_pending_external_gate_result_binding`（2026-12-15 仓库所有者已批复签发） |
| **`ApplicationDependencyLockGate`** | 1. 消费有效 C7 通过结果<br>2. 方案 A2（13 包）与方案 A3（14 包）三平台（`darwin/arm64` + `linux/amd64` + `linux/arm64`）完整 SHA256 与零 GPL/LGPL 许可证审查<br>3. `src/veronica/adapters/` 零私有框架对象泄漏与 `Dockerfile.a2`/`Dockerfile.a3` 只读离线构建（含原生 `linux/amd64` 14-wheel 实装）及 `SIGKILL` 恢复实证 | `requirements.a2.lock.json`、`requirements.a3.lock.json` 与双只读镜像在三架构实机均已通过；严守 r36 非自循环规则保留 subject 代码内 `application_dependency_lock_passed = false` | `owner_signed_off_g1a_pending_external_gate_result_binding`（2026-12-15 仓库所有者已批复签发） |
