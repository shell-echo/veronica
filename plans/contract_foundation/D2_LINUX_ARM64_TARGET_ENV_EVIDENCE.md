# D2 独立新加坡 Linux `arm64` 目标环境实机取证报告（CT674）

本报告记录 [CT674](../CT674_D2_LINUX_ARM64_EVIDENCE_AND_UBUNTU_GUARD.md) 在独立外部 Linux `arm64` 目标评估主机上对 `main`（`82896309`，无 `.git` 目录归档部署）执行的完整目标环境实机取证结果，供仓库所有者与独立 Gate 审核者作为正式 C7 `ContractArtifactGate` 与 `PlatformIntegrationGate` 的独立目标环境证据输入。

> **成熟度与诚实边界声明**：本报告为独立外部 Linux `arm64` 主机采集的真实运行证据与防篡改摘要，**本身不构成正式 `GateResult` 签发**。正式 C7 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`ApplicationBaselineGate`、`PlatformIntegrationGate`、`ModuleAdmissionGate`、`DeploymentQualificationGate` 与 `ProductionApproval` 仍保持 `not_executed`；8,600 原父仍为 `open`，49 项 r36 新增架构要求仍为 `not_executed`。

## 1. 独立目标评估环境元数据

| 字段 | 实测值 |
|---|---|
| 云平台与地域 | 阿里云新加坡（`ap-southeast-1` / 可用区 B） |
| 实例 ID 与规格 | `i-t4ndo5zg7owxw6rydi8f`（`ecs.c6r.xlarge`，4 vCPU / 8 GiB ARM64） |
| 操作系统与内核 | `Ubuntu 24.04.5 LTS` · `Linux 6.8.0-151-generic aarch64` |
| 容器与运行时 | `Docker 29.1.3` · `Docker Compose 2.40.3` · `Python 3.12.3`（容器内 `Python 3.13-slim`） |
| 被测源码基线 | `main` `82896309`（通过 `git archive` 无 `.git` 部署至 `/opt/veronica`） |

## 2. 跨 OS（macOS `darwin/arm64` ↔ Linux `aarch64`）确定性实证与全链摘要

| 验证项 | 独立 Linux `arm64` 实测结果 | 跨 OS / 离线复验结论 |
|---|---|---|
| **5 套核心 C4/C5/C6/C7 单元测试** | **19/19 OK**（`44.75s`） | 全绿 |
| **全部 15 套集成测试** | 前 14 套 100% 全绿；捕获 Ubuntu 24.04 预装系统 `python3-cryptography` 场景并在 CT674 细化守卫后 **15/15 全绿** | 全绿 |
| **无 `.git` 可复现运行集（`verify-reproducible`）** | `file_count = 468`；`source_tree_digest = sha256:47123e66...`；`evidence_bundle_digest = sha256:9f5b303f10cd92507c3d884d251786cf8afe925e5eec339135f60cf004708d5a` | **`evidence_bundle_digest` 与本机 macOS 逐字节完全一致** |
| **依赖锁基线 + A2 三平台候选锁（`verify-lock-baseline --runtime-lock`）** | `manifest_digest = sha256:5f8fe47107439d7b6259c3082d000a450cc2acccb5c7149242d68fd5e811cad8`；`runtime_lock_summary_digest = sha256:8e2bdcb9df009fbcbf43fb86212df36872f53c80952b1aef40115668f1931ccf` | **与本机 macOS C5/A2 摘要逐字节零漂移** |
| **一键三报告移交链（`veronica run-full-handoff`）** | `mode = full_cross_os`（Linux 五层宿主 + 5 容器只读 `SIGKILL` 栈 + 多租户只读容器含受治理模块与 `/modules/audit`）；`handoff_packet_digest = sha256:21e28b5e3af7fce53bcaa66de64a30df2a01eb9a1ec086f23ebebbc08c12e03d` | **已回传本机 Mac 通过 `build-handoff-packet --verify-file` 离线验真（`verified: true`）** |
| **方案 A2 只读容器镜像（`Dockerfile.a2`）+ `SIGKILL` 恢复** | Stage 1 按 SHA256 验签安装 13/13 `linux/arm64` wheel 并卸载运行时 `pip`；Stage 2 以 `--read-only --cap-drop=ALL --security-opt=no-new-privileges` 非 root 运行 `uvicorn 0.56.0` + `cryptography 51.0.1` Ed25519；`/tmp` 写入阻断、`401`/`200`/`413` 全绿；`SIGKILL` 重启前后 `/audit`（`sha256:d2ee9d00...`）与 `/modules/audit`（`sha256:c666acbf...`）摘要逐字节一致 | **`verified: true`（`platform = linux/aarch64`）** |

## 3. 对正式 C7 `ContractArtifactGate` 剩余阻断的推进说明

- 独立外部 Linux `arm64` 目标环境的运行、容器只读硬化、Ed25519 鉴权、`SIGKILL` 恢复与跨 OS 摘要一致性证据均已采集并回传本机离线复验。
- 正式关闭 C7 剩余 3 项阻断（`original_parents_open:8600`、`r36_new_architecture_requirements_unexecuted:49`、`target_environment_evidence_missing`）仍须由经仓库所有者授权的独立 Gate 签发者按适用规程正式签发 `GateResult`，不得以本报告自动替代。
