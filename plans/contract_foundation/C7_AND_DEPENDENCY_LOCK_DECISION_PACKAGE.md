# 正式 C7 `ContractArtifactGate` 与 `ApplicationDependencyLockGate` 决策包

本决策包由 [CT664](../CT664_C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md) 编制，与 [AP00_APPLICATION_PLANNING.md](AP00_APPLICATION_PLANNING.md) 及 [R36_C6_C7_PREFLIGHT_BASELINE.md](R36_C6_C7_PREFLIGHT_BASELINE.md) 配套，汇总启动正式 **C7 `ContractArtifactGate`** 与 **`ApplicationDependencyLockGate`** 所需的全部已锁基线、显式阻断关闭路径、依赖锁准入清单与仓库所有者决策表。

> **成熟度与诚实边界声明**：本决策包**不是** `GateResult` 或 `EvidenceBundle`。当前 `formal_gate_passed = false`、`contract_issued = false`，正式 C7 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`ApplicationBaselineGate`、`PlatformIntegrationGate`、`ModuleAdmissionGate`、`DeploymentQualificationGate` 与 `ProductionApproval` 均为 `not_executed`；8,600 原父仍为 `open`，49 项 r36 新增架构要求仍为 `not_executed`。

## 1. 当前不可变权威输入与已实证基线（冻结候选快照）

| 锚点 | 当前实测值 | 来源与复验依据 |
|---|---|---|
| `blueprint_revision` | `veronica-blueprint-kernel-v1-revision-0036` | [R36_C6_C7_PREFLIGHT_BASELINE.md](R36_C6_C7_PREFLIGHT_BASELINE.md) |
| `blueprint_digest` | `sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0` | 15 规范成员 / 60 ADR |
| `manifest_digest`（C5） | `sha256:5f8fe47107439d7b6259c3082d000a450cc2acccb5c7149242d68fd5e811cad8` | 全 31 个 `r36_canonical` 包零漂移（CT662 复验） |
| `conformance_bundle_digest`（C6） | `sha256:17dcc85dfe5c9890e8a2026cf6a63ab75b2001ae47c1b47c7acf4bf501d049c7` | 31/31 `passed`，1,355/1,355 全绿，0 失败，0 阻塞 |
| `preflight_digest`（C7 预检） | `sha256:1471ad1bfb7d10abb224a8e65b9d881ea500ea8871487a875bbb0fdf7e0a3a1b` | 本地技术阻断 0 项，剩余显式阻断 3 项 |
| 无 `.git` 可复现运行集 | `file_count = 463`（双版 CPython `3.9.6` & `3.13.16` 摘要逐字节一致） | `veronica verify-reproducible`（覆盖 `src/`、`modules/`、`spec/`、`pyproject.toml`） |
| 当前运行时依赖宣言 | `pyproject.toml`: `dependencies = []`（零未锁定第三方运行时依赖） | [pyproject.toml](../../pyproject.toml) |
| 已锁定契约工具链 | `tools/contract/requirements.lock`（CPython `3.13.16` + 8 个 SHA256 锁定 wheel） | [tools/contract/requirements.lock](../../tools/contract/requirements.lock) |

## 2. 正式 C7 `ContractArtifactGate` 3 项显式阻断与关闭路径

依据 [gate_preflight.py](../../spec/contract/source_inputs/contract_closure_r36/gate_preflight.py)，当前全部本地代码/迁移/宿主依赖阻断均已清零，仅剩以下 **3 项显式阻断** 决定能否签发正式 `ContractArtifactGate`：

| # | 阻断标识 | 当前状态 | 为什么不能由本地原型绕过 | 正式关闭所需动作 |
|---|---|---|---|---|
| **1** | `original_parents_open:8600` | `open`（原案例 `not_executed`） | 本地 31 包参考实现与逐行处置表仅证明设计闭合，不等于在正式评估环境中按 C7 规则签发关闭 | 由获授权的独立 Gate 执行者在目标评估环境中复核 13 张原 obligations 表与对应 C6 证据映射并签发正式处置结论 |
| **2** | `r36_new_architecture_requirements_unexecuted:49` | `not_executed`（本地 48/48 测试模块与 97 处路径已全绿实证） | `veronica verify-evidence` 为本机单机实证，不替代独立目标环境上的正式 r36 架构验收 | 在指定目标评估环境运行 `veronica run-full-handoff`（含 49 项证据层与受治理模块层）并由独立审核者核验移交包签名与摘要 |
| **3** | `target_environment_evidence_missing` | `missing` | 正式 `ContractArtifactGate` 要求非本机开发机的独立目标环境证据包与独立执行者签发 | 在独立目标评估环境（CI Runner / 独立 Linux 主机 / 隔离容器集群）采集并验真三报告移交包，经独立审核后签发有效 `GateResult` |

> **关键顺序约束**：`ApplicationDependencyLockGate` 必须消费**有效且未漂移的 C7 正式 `ContractArtifactGate` 通过结果**（或按所有者明确授权先完成候选依赖锁预检，但保持 Gate 状态为 `not_executed` 直至 C7 签发）。

## 3. `ApplicationDependencyLockGate` 准入前置清单

无论所有者最终选择 **方案 A1**、**方案 A2** 还是 **方案 A3**（详细对比见 [AP00_APPLICATION_PLANNING.md](AP00_APPLICATION_PLANNING.md#2-生产运行态技术栈对比遵循-agentsmd-外部依赖与协议规则)），进入正式 `ApplicationDependencyLockGate` 前均须满足以下 6 项硬性准入条件：

1. **上游锚点零漂移**：`manifest_digest` 与 `blueprint_digest` 同版本绑定无漂移。
2. **精确版本与完整传递依赖锁定**：所有运行时直接依赖与传递依赖均锁定精确版本号、wheel 文件名、来源 URL、许可证与 SHA256（若选 A1 则显式锁定空运行时集合 `dependencies = []` + 目标 Python 运行时版本/镜像摘要）。
3. **目标平台矩阵覆盖**：明确并锁定全部目标平台（如 `linux/amd64`、`linux/arm64`、`darwin/arm64`）对应的 wheel 与基础容器镜像不可变 digest（`@sha256:...`）。
4. **许可证与供应链审查闭环**：无未审查的 copyleft/未知许可证；所有源码仓库与发布制品可追溯（特别注意 A3 中 `psycopg` 的 `LGPL-3.0-only` 与 `asyncpg` 的 `Apache-2.0` 取舍）。
5. **Adapter 隔离与零私有对象泄漏**：任何外部框架对象（ASGI Request/Response、HTTP 客户端异常、数据库驱动对象）不得进入领域事实、权威存储 Schema 或公共 Contract。
6. **离线可复现安装与回归复验**：在断网环境仅凭锁定制品完成安装，并全绿通过双版/锁定版核心 + 全量集成 + 无 `.git` 复现检查。

## 4. 待仓库所有者签批决策表

| 决策项 | 可选方案 | 推荐选项 | 所有者决定（待填） |
|---|---|---|---|
| **D1. 生产运行栈路线** | `A1`（零依赖 stdlib 加固）/ `A2`（最小审计 ASGI + SQLite WAL）/ `A3`（审计 ASGI + PostgreSQL 多主机） | 若以**最快合规闭环单节点/受控上线**为目标选 **`A2`**（或 **`A1`** 零依赖首版）；若直接面向**多主机高可用生产**选 **`A3`**（优先 `asyncpg`） | **已拍板：`A2`**（最小审计 ASGI + 独立 SQLite WAL：`uvicorn` + `starlette` + `httpx` + `cryptography`，隔离于 `src/veronica/adapters/`；候选锁见 [requirements.a2.lock.json](../../tools/runtime/requirements.a2.lock.json)） |
| **D2. 正式 C7 执行与目标环境** | 指定独立评估环境（如 GitHub Actions 隔离 Runner / 独立 Linux 服务器 / 内部集群）与独立 Gate 签发人 | 指定独立 Linux 目标评估主机/集群执行 `veronica run-full-handoff` + `verify-gate-preflight` 并由独立审核者签发 | **已完成独立新加坡 Linux `arm64` 实机取证**（[D2_LINUX_ARM64_TARGET_ENV_EVIDENCE.md](D2_LINUX_ARM64_TARGET_ENV_EVIDENCE.md)，跨 OS 摘要一致、移交包本机离线验真通过；正式 Gate 签发仍待独立签发人签批） |
| **D3. 依赖锁目标平台矩阵** | 单平台（如 `linux/amd64`）/ 双平台（`linux/amd64` + `darwin/arm64`）/ 全三平台（`linux/amd64` + `linux/arm64` + `darwin/arm64`） | **`linux/amd64` + `linux/arm64` + `darwin/arm64`**（兼顾本机 Apple Silicon 验真与 Linux 生产容器部署） | **已拍板：三平台全覆盖**（`linux/amd64` + `linux/arm64` + `darwin/arm64`） |
