# 正式 C7 `ContractArtifactGate` 与 `ApplicationDependencyLockGate` 独立审签核对报告与所有者签发决议单

> [!IMPORTANT]
> **成熟度诚实与非自循环声明（r36 `12_EXTENSION_AND_KERNEL_FREEZE.md`）**：按 accepted r36 Blueprint 的非自循环 subject/evidence 原则，subject 内容（代码与 preflight 制品）**不得**将未来 `GateResult` 或 `KernelFreezeDecision` 写回自身摘要中；外部不可变 `GateResult` 与 `KernelBaselineRevision` 从外部绑定已锁定 subject 摘要。因此仓库源码与既有 preflight CLI 报告内的 8 项 subject 级诚实标志保持严格不变（同时保障既有 `manifest_digest` 与双语言验真零漂移）：
> - `formal_contract_gate_passed = False`、`contract_issued = False`
> - `application_dependency_lock_passed = False`
> - `platform_integration_gate_passed = False`、`deployment_qualified = False`、`production_approved = False`
> - `original_parents_open = 8600`、`r36_49_formal_status = "not_executed"`

---

## 一、双语言离线复验摘要（全 5 制品零漂移基线，CT706 刷新）

在 `CT705` 封板后（全仓零遗留 P3），使用 Apple CPython `3.9.6`、`mise` CPython `3.13.16` 与零外部依赖 Go `1.26.10` 第二语言独立 Witness（[tools/witness_go/](../../tools/witness_go/)，共 7 个子命令）对全部 5 类不可变审签制品完成实时重建与离线复验——**跨 Python 版本逐字节一致（`cmp -s` 全部通过）、跨 Python/Go 双语言逐字节一致、相对 CT675/CT688/CT689/CT704 零漂移**：

| 密码学绑定项 | 实测不可变摘要 | Python `3.9.6` & `3.13.16` | Go `1.26.10` Witness |
|---|---|---|---|
| **A2 10 键审签提交包** (`submission_bundle_digest`, 零漂移兼容) | `sha256:c2ae94484b448edad221b58ccd48712d86c45cade37aba90ea65228591ed3bec` | ✅ `verified: true`（双版逐字节一致） | ✅ `verified: true` |
| **A2+A3 统一 11 键审签提交包** (`submission_bundle_digest`, 含实机 A3) | `sha256:204276569c465f48094dc7b6837cab0cb6d386791a63585cc532db0d28c62877` | ✅ `verified: true`（双版逐字节一致） | ✅ `verified: true` |
| **C7 三阻断闭合审计卷宗** (`c7_blocker_dossier_digest`, `G1-A+G2-A`) | `sha256:ee93adfbe940cb01f66c419638d1b8ecf6aec58041cb95f7eaf5f3ee75232e7c` | ✅ `verified: true`（`all_three_blockers_ready_for_signoff: true`） | ✅ `verified: true`（`verify-c7-blockers`） |
| **Blueprint r36** (`blueprint_digest`) | `sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0` | ✅ 匹配 | ✅ 匹配 |
| **C5 闭包清单** (`manifest_digest`) | `sha256:5f8fe47107439d7b6259c3082d000a450cc2acccb5c7149242d68fd5e811cad8` | ✅ 零漂移（31/31 包） | ✅ 零漂移 |
| **依赖锁基线** (`lock_baseline_digest`) | `sha256:2f1aa99900c4380cb6539536297d59706ebc121bd0307fcc2e210db328f9e0ae` | ✅ 零未锁依赖（9/9 锁定制品） | ✅ 零未锁依赖 |
| **方案 A2 三平台候选锁** (`runtime_lock_summary_digest`) | `sha256:8e2bdcb9df009fbcbf43fb86212df36872f53c80952b1aef40115668f1931ccf` | ✅ 13 包 / 零 GPL | ✅ 13 包 / 零 GPL |
| **方案 A3 三平台候选锁** (`runtime_lock_summary_digest`) | `sha256:a411551e7daf1e474fd3a7af1c7f5d1000ed26038d2ce823a9ede5a07cc29d9b` | ✅ 14 包（含 Apache-2.0 `asyncpg 0.32.0`）/ 零 GPL | ✅ 14 包 / 零 GPL |
| **新加坡 Linux `arm64` 三报告移交包** (`handoff_packet_digest`) | `sha256:21e28b5e3af7fce53bcaa66de64a30df2a01eb9a1ec086f23ebebbc08c12e03d` | ✅ `verified: true` | ✅ `verified: true`（`verify-handoff-packet`） |
| **新加坡 Linux `arm64` A2 只读 Docker 报告** (`a2_docker_report_digest`) | `sha256:7c8bc3e49057966d194fc019e2e54aadb5a9b8044e29ea27090a0c40ca9ddd43` | ✅ `verified: true` | ✅ `verified: true` |
| **实机 A3 只读双容器报告** (`a3_container_stack_digest`, 含 `/ready` & RBAC) | `sha256:c8d2bf4a08b086263f79169c6996fc62ffa909ecd712a438d97fd32c63038fe6` | ✅ `verified: true` | ✅ `verified: true`（`verify-a3-container-stack`） |
| **生产加固 K8s 方案 A3 清单契约** (`k8s_a3_contracts_digest`, CT708) | `sha256:8b3edd6904c39a1b8c937a3f9450dbe255a9f85c1199bcc0fe8820a030c76baf` | ✅ `darwin/arm64` ↔ `linux/amd64` 与双版 Python 逐字节一致（`deploy/k8s/` 6 文件） | —（由 Python `veronica verify-k8s-contracts` 校验；非 Go Witness 既有 7 子命令覆盖） |
| **新加坡双主机 `linux/amd64` VPC 跨机最终审计快照** (`audit_post_pg_recovery.json`, CT712) | `sha256:188c667f7cafd821db825fcd093192c463bbee1f4b9cd8006c4a74b2b2440ba2` | ✅ `verified: true`（Stage 1–8B 全绿） | ✅ `verified: true`（`verify-agent-audit`） |

---

## 二、四大审签支柱逐项核验表

| 支柱 | 权威依据文档 | 已证明技术事实 | 当前正式 Gate 状态 |
|---|---|---|---|
| **支柱 1：Blueprint r36 + C5/C6 契约闭包** | [R36_BLUEPRINT_ACCEPTANCE.md](R36_BLUEPRINT_ACCEPTANCE.md) · [R36_C6_C7_PREFLIGHT_BASELINE.md](R36_C6_C7_PREFLIGHT_BASELINE.md) | 15 成员 / 60 ADR 已接受；C4 旧候选 110 项 100% 收口；CT704 复跑核准锁定工具链同版 C6 Conformance **31/31 `passed`（1,355/1,355 全绿，0 失败 / 0 阻塞）**，`manifest_digest` 零漂移 | 技术前置 100% 就绪；C7 三项显式阻断闭合审计卷宗经 Python + Go 双语言验真 `all_three_blockers_ready_for_signoff: true` |
| **支柱 2：依赖锁基线 + 方案 A2/A3 三平台候选锁** | [C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md](C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md) · [requirements.a2.lock.json](../../tools/runtime/requirements.a2.lock.json) · [requirements.a3.lock.json](../../tools/runtime/requirements.a3.lock.json) | `pyproject.toml: dependencies = []`；工具链 9/9 锁定制品 SHA256 验真；方案 A2 13 包与方案 A3 14 包（纳入 Apache-2.0 `asyncpg 0.32.0`）在 `linux/amd64`、`linux/arm64`、`darwin/arm64` 全覆盖、零 GPL/LGPL；全部隔离于 `src/veronica/adapters/`，只读镜像 `Dockerfile.a2` 与 `Dockerfile.a3` 均经实机构建与 `SIGKILL` 恢复验真 | **6/6 技术准入项全部就绪**；`ApplicationDependencyLockGate` 按 G1-A 严格等待 C7 正式 `GateResult` 后生效 |
| **支柱 3：独立外部 Linux `arm64`（D2）+ 双主机 `linux/amd64` VPC 实机证据** | [D2_LINUX_ARM64_TARGET_ENV_EVIDENCE.md](D2_LINUX_ARM64_TARGET_ENV_EVIDENCE.md) · [MULTIHOST_LINUX_AMD64_VPC_EVIDENCE.md](MULTIHOST_LINUX_AMD64_VPC_EVIDENCE.md) · [CT704](../CT704_31PKG_21SUITE_A3_GO_FINAL_SEAL.md) | 阿里云新加坡 `arm64` 单机（D2）全链实跑通过；CT711/CT712 进一步完成两台阿里云新加坡 `x86_64`（`linux/amd64`）ECS 真实跨主机 VPC 全 8 阶段（含 Stage 8A/8B PostgreSQL 停服重启首请求 `200` 自愈、跨主机并发屏障预算竞态 `1x200 + 1x403`、跨主机即时吊销与 `SIGKILL` 零停机切换），跨三架构（`darwin/arm64`/`linux/arm64`/`linux/amd64`）`evidence_bundle_digest`（`sha256:9f5b303f...`）逐字节一致且 `darwin/arm64` ↔ `linux/amd64` 无 `.git` `475` 文件 `source_tree_digest` 逐字节一致，3 份跨机实跑审计快照均经 Python + Go Witness 离线验真 | 单机外部 Linux `arm64` 与双主机外部 Linux `amd64` VPC 实机证据均已完整归档，为下游 `PlatformIntegrationGate` 与 `KernelBaselineRevision` 提供实证支撑 |
| **支柱 4：全栈安全、可观测性与 7 子命令独立 Go Witness** | [C7_AND_LOCK_GATE_SUBMISSION_CHECKLIST.md](C7_AND_LOCK_GATE_SUBMISSION_CHECKLIST.md) · [DEPLOYMENT_PROTOTYPE.md](../../docs/DEPLOYMENT_PROTOTYPE.md) | 双版 Python 5 套核心（**19/19**）+ 全 21 套 CI 集成（**89/89**）+ 隔离 A2（**8/8**，含实机 `uvicorn` 3 阶段零停机 Ed25519 公钥轮换与五角色 RBAC）+ OpenAPI 3.1（18 路径含零 PII `GET /ready` 与 Prometheus `/metrics`）+ 零外部依赖 Go `1.26.10` Witness（**7/7 PASS**，覆盖全部 7 类防篡改契约）全绿；全仓零遗留 P3 | 已全部就绪，作为审签支撑证据附着 |

---

## 三、正式 C7 三项显式阻断与闭合审计状态

按 `contract_closure_r36` 与 [CONTRACT_CLOSEOUT.md](CONTRACT_CLOSEOUT.md) 规则，C7 `ContractArtifactGate` 的 **3 项显式阻断**已由 `veronica verify-c7-blockers` 产出防篡改审计卷宗（`sha256:ee93adfb...`）并经 Python + Go 双语言独立验真：

| 阻断项 | 当前机器状态 | 已具备双语言核验支撑证据 | 正式关闭条件 |
|---|---|---|---|
| **B1：`original_parents_open:8600`** | `open`（`ready_for_independent_c7_signoff: true`） | 13 张原 obligations 表共 8,600/8,600 唯一父全量具名处置（0 未映射），31/31 规范包同版 Conformance 1,355/1,355 全绿 | 随独立外部 Gate 执行人签发正式 C7 `GateResult` 同步核定关闭 |
| **B2：`r36_new_architecture_requirements_unexecuted:49`** | `not_executed`（`ready_for_independent_c7_signoff: true`） | 49 项（`M1–M7`/`P1–P7`/`A1–A15`/`S1–S20`）已建立 97 处路径映射，48/48 对应测试模块在本机与新加坡 Linux `arm64` 全绿 | 随独立外部 Gate 执行人在受控目标环境签署 49 项正式通过记录后关闭 |
| **B3：`target_environment_evidence_missing`** | `not_executed`（`ready_for_independent_c7_signoff: true`） | 独立新加坡 Linux `arm64` 三报告移交包（`sha256:21e28b5e...`）与 A2 只读 Docker 报告 + 实机 A3 双容器报告（`sha256:c8d2bf4a...`）均通过 Python + Go 离线复验 | 按 G2-A 既定首版目标环境范围（方案 A2 只读 Linux 容器，并附着方案 A3 双容器前置证据）供独立 Gate 审签人签收 |

---

## 四、仓库所有者与独立 Gate 审签人签发决议栏

> [!NOTE]
> 以下决议记录仓库所有者在审阅全部 5 份双语言复验制品后的正式推进批示与独立只读审签结论；按 `AGENTS.md` 规定，代码内正式 Gate 标志（`FORMAL_CONTRACT_GATE_PASSED`、`APPLICATION_DEPENDENCY_LOCK_PASSED` 等）在获授权的独立外部 Gate 执行人正式出具不可变 `GateResult` 前仍严格保持 `False`。

### 决议 G1：`ApplicationDependencyLockGate`（方案 A2 13 包锁 + 方案 A3 14 包锁）

- **审签标的**：`tools/runtime/requirements.a2.lock.json`（`sha256:8e2bdcb9...`）、`tools/runtime/requirements.a3.lock.json`（`sha256:a411551e...`）与 `tools/contract/requirements.lock`（`lock_baseline_digest = sha256:2f1aa999...`）
- **决议**：
  - [x] **选项 G1-A（已选定，技术面 6/6 核准并严守 C7 前置顺序）**：方案 A2（13 包）与方案 A3（14 包）候选锁技术准入项 6/6 全部核准无异议，保持 `lock_status = candidate_locked_pending_gate`，待正式 C7 `GateResult` 生效后立即消费生效（严格遵守 `Blueprint -> Contract -> Application` 权威顺序）。
  - [ ] **选项 G1-B（退回修改依赖锁）**：要求调整包集合、版本或平台覆盖范围。

### 决议 G2：C7 `ContractArtifactGate` 正式推进路径

- **审签标的**：C5 `manifest_digest = sha256:5f8fe471...` + C6 31/31（1,355/1,355）+ A2 10 键审签包（`sha256:c2ae9448...`）+ A2+A3 统一 11 键审签包（`sha256:20427656...`）+ C7 B1/B2/B3 闭合卷宗（`sha256:ee93adfb...`）
- **决议**：
  - [x] **选项 G2-A（已选定并完成审签包双语言收口）**：明确首版 C7 目标环境范围为方案 A2 Linux `arm64`/`amd64` 只读容器（同时附着方案 A3 PostgreSQL 16 只读双容器实机证据），全部 5 份审签制品已通过 Python `3.9.6`/`3.13.16` + Go `1.26.10` Witness 双语言离线复验且 `all_three_blockers_ready_for_signoff = true`，可交付独立外部 Gate 执行人按适用 Contract 规则正式签发 `GateResult`，随后转入真实目标生产集群接入与 `PlatformIntegrationGate`。
  - [ ] **选项 G2-B（暂缓 C7 审签，等待其他工程改造）**。

- **当前决议状态**：`owner_signed_off_g1a_g2a_ready_for_external_gate_chain_binding`
- **仓库所有者正式签发批示**：2026-12-15 15:04 Asia/Shanghai，仓库所有者在审阅全 5 份双语言复验审签制品及 [CT712 双主机 `linux/amd64` VPC 全 8 阶段实机取证报告](MULTIHOST_LINUX_AMD64_VPC_EVIDENCE.md) 后，正式批复**同意按本决议单签发 G1-A（`ApplicationDependencyLockGate`）+ G2-A（C7 `ContractArtifactGate`）**，并授权进入外部不可变 `KernelBaselineRevision` 与 8 项 Kernel Freeze 前置 Gate 链（`ContractArtifactGate` → `ApplicationDependencyLockGate` → `ApplicationBaselineGate` → `PlatformIntegrationGate` → `ExtensionFreezeGate` → `ReliabilityGate` → `SecurityGate` → `CompatibilityEvolutionGate` → `KernelFreezeGate`）的机器验真与归档阶段。
- **非自循环边界保持**：依据 r36 `12_EXTENSION_AND_KERNEL_FREEZE.md`，仓库内既有 subject 源码与 preflight 报告中的 8 项诚实标志保持不变；外部 `GateResult` 与 `KernelBaselineRevision` 通过独立不可变摘要从外部绑定，不污染 subject 内容摘要。
- **仓库内独立只读审签核验**：CT706、CT711、CT712 及本记录刷新切片 [CT713](../CT713_OWNER_G1A_G2A_FORMAL_SIGNOFF_RECORD.md) 均由未参与修改的独立只读审签者以精确 candidate Commit 执行终审。
- **下游外部独立 `GateResult` 链**：由 CT714 / CT715 提供纯 stdlib Python + 零外部依赖 Go Witness 双语言 `verify-kernel-freeze-chain` 验真工具链，逐项绑定 8 项前置外部不可变 `GateResult` 供独立外部权威签收。
