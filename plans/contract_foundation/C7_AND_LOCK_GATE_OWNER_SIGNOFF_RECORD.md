# 正式 C7 `ContractArtifactGate` 与 `ApplicationDependencyLockGate` 独立审签核对报告与所有者签发决议单

> [!IMPORTANT]
> **成熟度诚实声明**：本文件是面向仓库所有者与独立 Gate 审签人的审签核对报告与签发决议模板，**不构成任何正式 Gate 的自动签发**。在仓库所有者与授权 Gate 执行人按适用 Contract 规则正式签署前，以下状态保持严格不变：
> - `formal_contract_gate_passed = False`、`contract_issued = False`
> - `application_dependency_lock_passed = False`
> - `platform_integration_gate_passed = False`、`deployment_qualified = False`、`production_approved = False`
> - `original_parents_open = 8600`、`r36_49_formal_status = "not_executed"`

---

## 一、双语言离线复验摘要（零漂移基线）

在 `CT687` 封板后（全仓零遗留 P3），使用 Apple CPython `3.9.6`、`mise` CPython `3.13.16` 与零外部依赖 Go `1.26.10` 第二语言独立 Witness（[tools/witness_go/](../../tools/witness_go/)）对绑定阿里云新加坡独立 Linux `arm64` 实机证据的审签提交包进行实时重建与离线复验，**跨 Python 版本逐字节一致、跨 Python/Go 双语言逐字节一致、相对 CT675 零漂移**：

| 密码学绑定项 | 实测不可变摘要 | Python `3.9.6` & `3.13.16` | Go `1.26.10` Witness |
|---|---|---|---|
| **审签提交包总摘要** (`submission_bundle_digest`) | `sha256:c2ae94484b448edad221b58ccd48712d86c45cade37aba90ea65228591ed3bec` | ✅ `verified: true` | ✅ `verified: true` |
| **Blueprint r36** (`blueprint_digest`) | `sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0` | ✅ 匹配 | ✅ 匹配 |
| **C5 闭包清单** (`manifest_digest`) | `sha256:5f8fe47107439d7b6259c3082d000a450cc2acccb5c7149242d68fd5e811cad8` | ✅ 零漂移 | ✅ 零漂移 |
| **依赖锁基线** (`lock_baseline_digest`) | `sha256:2f1aa99900c4380cb6539536297d59706ebc121bd0307fcc2e210db328f9e0ae` | ✅ 零未锁依赖 | ✅ 零未锁依赖 |
| **方案 A2 三平台候选锁** (`runtime_lock_summary_digest`) | `sha256:8e2bdcb9df009fbcbf43fb86212df36872f53c80952b1aef40115668f1931ccf` | ✅ 13 包 / 零 GPL | ✅ 13 包 / 零 GPL |
| **新加坡 Linux `arm64` 三报告移交包** (`handoff_packet_digest`) | `sha256:21e28b5e3af7fce53bcaa66de64a30df2a01eb9a1ec086f23ebebbc08c12e03d` | ✅ `verified: true` | ✅ `verified: true` |
| **新加坡 Linux `arm64` A2 只读 Docker 报告** (`a2_docker_report_digest`) | `sha256:7c8bc3e49057966d194fc019e2e54aadb5a9b8044e29ea27090a0c40ca9ddd43` | ✅ `verified: true` | ✅ `verified: true` |

---

## 二、四大审签支柱逐项核验表

| 支柱 | 权威依据文档 | 已证明技术事实 | 当前正式 Gate 状态 |
|---|---|---|---|
| **支柱 1：Blueprint r36 + C5/C6 契约闭包** | [R36_BLUEPRINT_ACCEPTANCE.md](R36_BLUEPRINT_ACCEPTANCE.md) · [R36_C6_C7_PREFLIGHT_BASELINE.md](R36_C6_C7_PREFLIGHT_BASELINE.md) | 15 成员 / 60 ADR 已接受；C4 旧候选 110 项 100% 收口；锁定工具链同版 C6 Conformance **31/31 `passed`（1,355/1,355 全绿）**，`manifest_digest` 零漂移 | 技术前置已就绪；C7 尚有下方 3 项显式阻断待正式处置 |
| **支柱 2：依赖锁基线 + 方案 A2 三平台候选锁** | [C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md](C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md) · [requirements.a2.lock.json](../../tools/runtime/requirements.a2.lock.json) | `pyproject.toml: dependencies = []`；工具链 9/9 锁定制品 SHA256 验真；方案 A2 全部 13 个直接+传递包（`uvicorn`/`starlette`/`httpx`/`cryptography` + 9 传递）在 `linux/amd64`、`linux/arm64`、`darwin/arm64` 全覆盖、零 GPL/LGPL；严格隔离于 `src/veronica/adapters/` | **6/6 技术准入项全部就绪**；待所有者对依赖锁门控与 C7 前置策略正式签发 |
| **支柱 3：独立外部 Linux `arm64` 目标环境实机证据（D2）** | [D2_LINUX_ARM64_TARGET_ENV_EVIDENCE.md](D2_LINUX_ARM64_TARGET_ENV_EVIDENCE.md) | 阿里云新加坡 `ecs.c6r.xlarge`（`Ubuntu 24.04.5 LTS` / `aarch64` / `Docker 29.1.3`）全链实跑通过：无 `.git` 摘要与 macOS 逐字节一致、一键 `run-full-handoff` 离线双语言验真、`Dockerfile.a2` 只读非 root `uvicorn`+Ed25519+`SIGKILL` 恢复（主机已释放清零） | 单机/容器外部 Linux 目标环境实证已归档；跨主机多节点目标环境留待 `PlatformIntegrationGate` |
| **支柱 4：全栈可观测性、真实 LLM 与跨语言独立 Witness** | [C7_AND_LOCK_GATE_SUBMISSION_CHECKLIST.md](C7_AND_LOCK_GATE_SUBMISSION_CHECKLIST.md) · [DEPLOYMENT_PROTOTYPE.md](../../docs/DEPLOYMENT_PROTOTYPE.md) | 双版 Python 5 套核心 + 全 18 套集成 + Go `go-witness` CI 全绿；实机 DeepSeek API 多轮 BP03/B08 Agent Tool-Calling 与本机 Docker `--read-only` `SIGKILL` 恢复均由独立 Go Witness 离线验真；全仓零遗留 P3 | 已全部就绪，作为审签支撑证据附着 |

---

## 三、正式 C7 三项显式阻断与可选正式处置路径

按 `contract_closure_r36` 与 [CONTRACT_CLOSEOUT.md](CONTRACT_CLOSEOUT.md) 规则，C7 `ContractArtifactGate` 存在以下 **3 项显式阻断**，不可静默跳过：

| 阻断项 | 当前机器状态 | 已具备支撑证据 | 正式关闭所需决定 |
|---|---|---|---|
| **B1：`original_parents_open:8600`** | `open`（原案例 `not_executed`） | 8,600/8,600 原父已有逐行处置与 69 张 accepted 矩阵行，31/31 规范包同版 Conformance 1,355 项全绿 | 需按正式 Contract 评估规则由独立 Gate 审签人核定：是将 8,600 原父随 31 包同版 Conformance 逐行迁移关闭，还是按领域分批在正式目标环境签发关闭 |
| **B2：`r36_new_architecture_requirements_unexecuted:49`** | `not_executed` | 49 项（`M1–M7`/`P1–P7`/`A1–A15`/`S1–S20`）已建立 97 处路径映射，本地及新加坡 Linux `arm64` `verify-evidence` 48/48 测试模块全绿 | 需独立 Gate 执行人在正式受控目标环境运行并签发 49 项正式通过记录 |
| **B3：`target_environment_evidence_missing`** | `not_executed` | 已采集独立新加坡 Linux `arm64` 单机/容器实机证据并经 Python + Go 双语言复验 | 需仓库所有者明确：当前里程碑目标环境范围是**单机只读容器方案 A2**（已具备独立 Linux `arm64` 实机证据），还是必须等待**多主机集群方案 A3** 后再签发 C7 |

---

## 四、仓库所有者与独立 Gate 审签人签发决议栏（待签署）

> [!NOTE]
> 请仓库所有者审阅以上核验表后，对以下两项决议给出明确批示；在收到您的明确签署指令前，仓库内任何正式 Gate 状态标志均不会被修改。

### 决议 G1：`ApplicationDependencyLockGate`（方案 A2 三平台 13 包候选锁）

- **审签标的**：`tools/runtime/requirements.a2.lock.json`（`runtime_lock_summary_digest = sha256:8e2bdcb9...`）与 `tools/contract/requirements.lock`（`lock_baseline_digest = sha256:2f1aa999...`）
- **可选决议**：
  - [x] **选项 G1-A（已选定，条件核准 / 保持等 C7）**：技术面 6/6 项核准无异议，保持 `lock_status = candidate_locked_pending_gate`，待 C7 正式通过后一键签发 `ApplicationDependencyLockGate`（**最严格遵守 `Blueprint -> Contract -> Application` 顺序**）。
  - [ ] **选项 G1-B（退回修改依赖锁）**：要求调整方案 A2 包集合、版本或平台覆盖范围。

### 决议 G2：C7 `ContractArtifactGate` 正式推进路径

- **审签标的**：C5 `manifest_digest = sha256:5f8fe471...` + C6 31/31（1,355/1,355）+ 新加坡 Linux `arm64` 审签包 `submission_bundle_digest = sha256:c2ae9448...`
- **可选决议**：
  - [x] **选项 G2-A（已选定，启动受控独立 Gate 执行与 49 项 + 8,600 原父逐项关闭计划）**：明确定义当前首版目标环境为方案 A2 Linux `arm64`/`amd64` 只读容器，交付 `veronica verify-c7-blockers`（CT689）对 B1/B2/B3 生成机器可复验闭合审计卷宗供独立审签人逐项签收。
  - [ ] **选项 G2-B（先建设多主机方案 A3 PostgreSQL 存储层，再统一进行 C7 与 `PlatformIntegrationGate` 正式签发）**：保持当前所有正式 Gate 为 `not_executed`，转入工程面推进方案 A3。

- **当前决议状态**：`sequence_locked_g1a_g2a_pending_formal_gate_signoff`
- **仓库所有者批示**：2026-12-15 授权按合理顺序推进，选定 **`G1-A + G2-A`**（严守 `Blueprint -> Contract -> Application` 顺序，全部正式 Gate 标志仍保持 `False` / `not_executed` 直至独立 Gate 权威正式签发）。
- **独立审签人核验**：`（待独立 Gate 执行人复核 B1/B2/B3 审计卷宗后正式签发）`
