# 正式 C7 `ContractArtifactGate` 与 `ApplicationDependencyLockGate` 独立审签总清单（CT675）

本清单由 [CT675](../CT675_C7_AND_LOCK_GATE_SUBMISSION_BUNDLE.md) 编制，配套统一提交包命令 `veronica build-gate-submission`，供独立 Gate 审核者与仓库所有者在签批正式 **C7 `ContractArtifactGate`** 与 **`ApplicationDependencyLockGate`** 时逐项核验。

> **成熟度声明**：本清单与提交包本身**不构成已通过的正式 `GateResult`**。所有正式 Gate 均须由获授权的独立签发者完成核验后另行签发。

## 1. 四大不可变上游证据支柱

| 支柱 | 权威文档 / 制品 | 已实证不可变摘要 |
|---|---|---|
| **1. Blueprint r36 与 C5 规范闭包** | [R36_C6_C7_PREFLIGHT_BASELINE.md](R36_C6_C7_PREFLIGHT_BASELINE.md) | `blueprint_digest = sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0`<br>`manifest_digest = sha256:5f8fe47107439d7b6259c3082d000a450cc2acccb5c7149242d68fd5e811cad8` |
| **2. C6 全 31 包同版本 Conformance** | [R36_C6_C7_PREFLIGHT_BASELINE.md](R36_C6_C7_PREFLIGHT_BASELINE.md) | **31/31 `passed`（1,355/1,355 全绿，0 失败，0 阻塞）**<br>`conformance_bundle_digest = sha256:17dcc85dfe5c9890e8a2026cf6a63ab75b2001ae47c1b47c7acf4bf501d049c7` |
| **3. 依赖锁基线与方案 A2 三平台候选锁** | [tools/runtime/requirements.a2.lock.json](../../tools/runtime/requirements.a2.lock.json) · [AP00_APPLICATION_PLANNING.md](AP00_APPLICATION_PLANNING.md) | `pyproject.toml`: `dependencies = []`（零未锁运行时依赖）<br>A2 13 包三平台（`darwin/arm64` + `linux/amd64` + `linux/arm64`、零 GPL/LGPL）<br>`runtime_lock_summary_digest = sha256:8e2bdcb9df009fbcbf43fb86212df36872f53c80952b1aef40115668f1931ccf` |
| **4. 独立新加坡 Linux `arm64` 实机 D2 证据** | [D2_LINUX_ARM64_TARGET_ENV_EVIDENCE.md](D2_LINUX_ARM64_TARGET_ENV_EVIDENCE.md) | 跨 OS `evidence_bundle_digest = sha256:9f5b303f10cd92507c3d884d251786cf8afe925e5eec339135f60cf004708d5a`（macOS ↔ Linux 逐字节一致）<br>三报告移交包 `handoff_packet_digest = sha256:21e28b5e3af7fce53bcaa66de64a30df2a01eb9a1ec086f23ebebbc08c12e03d`（离线验真通过）<br>`Dockerfile.a2` 只读容器 `uvicorn`+Ed25519+`SIGKILL` 恢复全绿 |

## 2. 独立审签复验命令（零第三方依赖）

```bash
# 1. 生成绑定全部 4 份不可变证据的审签提交包
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli build-gate-submission \
  --handoff-packet <path/to/handoff_packet.json> \
  --a2-docker-report <path/to/a2_docker_linux_arm64.json> \
  --output /tmp/veronica_gate_submission.json

# 2. 独立离线防篡改验真
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli build-gate-submission \
  --verify-file /tmp/veronica_gate_submission.json
```

## 3. 正式签批核验表（待独立审核人与仓库所有者签批）

| Gate | 核验项 | 当前自动化预检状态 | 独立签发决定（待填） |
|---|---|---|---|
| **C7 `ContractArtifactGate`** | 1. C5 `manifest_digest` 与 C6 31/31（1,355/1,355）同版本零漂移<br>2. 8,600 原父逐行处置矩阵核验<br>3. 49 项 r36 新增架构要求实机证据核验<br>4. 独立外部 Linux `arm64` D2 移交包离线验真 | 本地+远端 Linux 实机证据均已就绪；`formal_contract_gate_passed = false` | `pending_independent_signoff` |
| **`ApplicationDependencyLockGate`** | 1. 消费有效 C7 通过结果<br>2. 方案 A2 13 包三平台（`darwin/arm64` + `linux/amd64` + `linux/arm64`）完整 SHA256 与零 GPL/LGPL 许可证审查<br>3. `src/veronica/adapters/` 零私有框架对象泄漏与 `Dockerfile.a2` 只读离线构建实证 | `tools/runtime/requirements.a2.lock.json` 与 `Dockerfile.a2` 实机均已通过；`application_dependency_lock_passed = false` | `pending_independent_signoff` |
