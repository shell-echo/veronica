# AP00 Application Repository 规划（草案 — 待仓库所有者决策与 C7 正式 Gate 前置）

本规划由 [CT599](../CT599_R36_49_REQUIREMENTS_MAP_AND_AP00_PLANNING.md) 按 [CONTRACT_CLOSEOUT.md](CONTRACT_CLOSEOUT.md#application-的进入条件与后继里程碑)（`AP00 Repository 规划：可据本板与 C1 先准备，未知保持可见；不生成 passed lock`）与根 [AGENTS.md](../../AGENTS.md) 外部依赖与协议规则编制，供仓库所有者在推进正式 C7 `ContractArtifactGate` 与 `ApplicationDependencyLockGate` 前审定。

> **成熟度与授权声明**：本文件仅为 **AP00 Repository 规划草案**，所有技术选型与依赖均处于 `candidate_proposed` 状态；**不生成任何 `passed` 依赖锁，不创建生产源码目录，不绕过 C7 正式 `ContractArtifactGate` 与 `ApplicationDependencyLockGate`**。实际依赖锁定、组件基线写入、部署与生产批准须按各自适用 Gate 与仓库所有者明确授权执行。

## 1. 权威上游基线（当前已锁定事实）

- **Accepted Blueprint**：`veronica-blueprint-kernel-v1-revision-0036`（15 成员 / 60 ADR，`sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0`）。
- **Contract 本地规范闭包（CT598 实测基线）**：31 个 `r36_canonical` 包、110 旧候选 `pending = 0`、40 目录旧 r34 待升级 `= 0`，核准工具链（CPython `3.13.16`）下 **31/31 `passed`（1,325/1,325 全绿）/ 0 `failed` / 0 `blocked`**，`manifest_digest = sha256:eee8c7e847aece3c375304fd2a9edb7bb0f5889a398eee7268b6b1bc19450f8c`。
- **正式进入 Application 依赖锁仍需关闭的前置**：
  1. 获授权的正式 C7 `ContractArtifactGate` 执行与有效 `passed` `GateResult`（含 8,600 原父、49 项 r36 新要求及目标环境证据的适用验收安排）；
  2. 仓库所有者审定本 AP00 规划的技术栈、workspace 布局与候选依赖清单。

## 2. 技术栈与语言原生 Workspace 方案对比（遵循 `AGENTS.md` 选型规则）

### 2.1 候选运行语言与框架比较

| 维度 | 方案 A（推荐）：Python 3.13 + SQLite WAL + FastAPI/Uvicorn（Adapter 隔离） | 方案 B：Rust（Tokio + Axum + SQLx/SQLite） | 方案 C：Go（net/http + modernc/sqlite） |
|---|---|---|---|
| **复用既有资产** | **极高**：可直接按严格归一化边界消费/复用已全绿的 31 个 `*_r36` 契约参考逻辑与校验器（CPython `3.13.16` / SQLite `3.53.1` 已在 `tools/contract/requirements.lock` 核准） | 低：需全量重写 31 个规范域的状态机、JCS/SHA256 编码与校验 | 中低：需全量重写 31 个规范域的状态机与校验 |
| **成熟框架与生态** | 成熟（ASGI/FastAPI、Pydantic 仅限 Adapter 边缘 DTO、stdlib `sqlite3` 事务隔离已验证） | 成熟，内存/并发性能优异 | 成熟，部署单二进制简洁 |
| **开发与首个闭环交付周期** | **最短**，且与 C6 Conformance 同运行时，易保持 1:1 契约一致性 | 较长（重写与双实现漂移风险高） | 中等 |
| **边界与升级/退出风险** | 须严格禁止 FastAPI/Starlette/Pydantic 私有对象泄漏进领域事实或公共 Contract；可随时经 HTTP/JSON 协议边界替换单组件语言实现 | 编译型强约束，但初期验证成本高 | 并发模型清晰，但缺少与现有 C6 测试直连优势 |
| **结论** | **推荐作为首个内部 Application 基线（AP01）实现语言**；后续 Kernel Witness 所需的「第二独立真实实现」可选用方案 B（Rust）或方案 C（Go）形成异构双实现 | 推荐作为后续 Kernel Witness 第二独立实现候选 | 备选第二独立实现候选 |

### 2.2 拟议语言原生 Workspace 布局（待 AP00 批准后在独立切片落地）

依据根 `AGENTS.md`（不规定固定 `application/` 目录，由 AP00 在锁定上游输入后决定），拟采用标准 Python `pyproject.toml` + `src/veronica/` 布局，按原 owner 严格分包、**零共享写数据库**：

- `pyproject.toml` & 锁定文件（由正式 `ApplicationDependencyLockGate` 锁定全部版本与 SHA256，不手写未锁依赖）
- `src/veronica/`
  - `adapters/`：仅负责 HTTP/CLI/JSON 传输解析与归一化映射，严禁私有框架对象泄漏至内部领域层
  - `bp01_execution/`：`ExecutionLifecycle`、`ContextHistory`、`WorkspaceMerge`（各自独立 SQLite 文件）
  - `bp02_capability/`：`CapabilityGovernance`、`ArtifactEligibility`、`ModuleLifecycle`、`ProviderLifecycle`（各自独立 SQLite 文件）
  - `bp03_authorization/`：`WorkOrderAdmission`、`TwoTierGrant`、`ApprovalUseReservation`、`OadLocalDisposition`、`DataHandling`/`Privacy`/`Lifecycle`/`Export`、`SafetyGuards`（各自独立 SQLite 文件）
  - `bp03r1_accounting/`：`TechnicalUsage`、`Budget`、`Settlement`（各自独立 SQLite 文件）
  - `bp04_control_plane/`：`ResourceCleanup`、`CleanupDispatch`、`ReliabilityProfile`、`ObservabilityPolicy`、`PlatformOperability`、`FreezePublication`（各自独立 SQLite 文件 + Outbox/Inbox 中继进程）
  - `bp05_governance/`：`EvidenceTrust`、`AssessmentEnvironment`、`WitnessScenario`、`ContractSubject`、`KernelFreeze`、`PostFreezeGovernance`（各自独立 SQLite 文件）
  - `b18_observation/`：只读派生客户端 API / CLI 观察投影器（零本地事实写入）
- `tests/integration/`：首个可运行闭环 8 项固定功能靶子的真实多进程/跨 SQLite 端到端集成套件

## 3. 首个可运行闭环（8 项固定功能靶子）的真实服务拓扑

严格映射 [CONTRACT_CLOSEOUT.md](CONTRACT_CLOSEOUT.md#首个可运行闭环的固定功能靶子) 全部 8 项靶子，每条事实写路径保留唯一 owner 与独立 SQLite 文件（WAL + `PRAGMA synchronous = FULL` + 显式事务），跨 owner 仅通过 typed `Ref` + Outbox/Inbox 异步传递，**零跨 owner 联合事务**：

| 靶子 | 核心真实链路 | 涉及独立 Owner 进程/存储 | 必须实证的负向与故障用例 |
|---|---|---|---|
| **1. 准入与创建** | Business Intent/Grant → BP03 Admission → BP03 TwoTierGrant → BP01 WorkOrder & root AgentRun | `bp03_admission.db`、`bp03_grant.db`、`bp01_exec.db` | 跨 Tenant/Principal 主体输入必须拒绝；过期/撤回 Grant 阻断创建 |
| **2. 受治理操作执行** | BP02 Offering/Selection → BP03 OAD/ApprovalUse/Credential → 受治理内部 Capability 执行 | `bp02_cap.db`、`bp03_oad.db`、`bp03_approval.db` | 禁止私有直连端点旁路；`allowed` DHD 禁绑 `unresolved` DCD |
| **3. Context 与受限 Merge** | B13 DataHandling 门控 → BP01 HistoryCut/ContextRevision → Workspace 唯一 assignment & Lease-use → 受限 merge | `b13_handling.db`、`bp01_context.db`、`bp01_workspace.db` | 缺唯一 assignment/Lease 或 Handling 拒绝时阻断 merge，原 owner 不合并 |
| **4. 产物与独立账务** | BP03R3 ArtifactScan → BP02 ArtifactEligibility → BP01 终态 → BP03R1 Usage/Budget/Settlement | `bp03r3_scan.db`、`bp02_artifact.db`、`bp03r1_*.db` | 任务完成不等于零用量、自动交付或账务封账；未知派发阻断结算释放 |
| **5. 持久化与只派生观察** | 各 owner 独立落盘 + Outbox/Inbox 传播 → B18 只派生 API/CLI 观察视图 | 上述各独立 DB + `b18_observation`（无写库） | 观察器零写入；按 cut 重连检测 gap/reset；客户端 ack 不结算执行 |
| **6. 中断重启与幂等恢复** | 真实进程 `SIGTERM`/`SIGKILL` 重启 → 按持久 history/watermark 恢复 + 重放请求 | 全部受测 owner 进程 | 重复请求返回历史且不产生第二次未授权 effect；未知副作用保持 `unresolved` |
| **7. 取消与撤销收敛** | 工作/effect 前后施加 Cancel/Revoke → 阻断新工作、保留已承诺历史、按合法读读取 | `bp01_exec.db`、`bp03_grant.db`、`b13_handling.db` | 撤回/过期后新消费必拒；历史读取仍须当前合法读取与 Handling 证明 |
| **8. 独立清理与未知阻复用** | 两阶段 BP03 清理授权 → BP04 ResourceCleanup & CleanupDispatch → 独立充分释放证据 | `bp04_resource.db`、`bp04_dispatch.db` | 未知清理持续阻止资源复用与完成；不凭局部 fence 或成功观察关闭 orphan |

## 4. 候选第三方依赖与协议预审表（`candidate_proposed`，非 passed lock）

除已有核准的 `tools/contract/requirements.lock`（CPython `3.13.16` + 8 个 wheel：`attrs`、`cbor2`、`installer`、`jsonschema`、`jsonschema-specifications`、`referencing`、`rfc8785`、`rpds-py`）外，首个内部 Application 拟新增的最小运行时候选依赖如下（均须在正式 `ApplicationDependencyLockGate` 前锁定精确版本、wheel SHA256 与离线复现）：

| 候选依赖 | 用途与角色 | 许可证 | 隔离与 Adapter 边界 | 升级/退出策略 | 当前状态 |
|---|---|---|---|---|---|
| `uvicorn`（含标准 ASGI） | 内部 HTTP 服务进程入口（仅 `adapters/` 层） | BSD-3-Clause | 仅限进程入口；不进入任何领域模块 | 可无痛替换为 Hypercorn/Gunicorn | `candidate_proposed` |
| `starlette`（或 `fastapi`） | 内部 HTTP 路由与参数校验（仅 `adapters/` 层） | BSD-3-Clause / MIT | 仅限路由与请求反序列化；禁止框架对象进入领域事实 | 路由与协议边界薄封装，可随时替换 | `candidate_proposed` |
| `httpx` | 跨进程 Outbox/Inbox HTTP 客户端与集成测试客户端 | BSD-3-Clause | 仅限 Outbox 投递器与 CLI 客户端 Adapter | 可替换为 `urllib`/其他 HTTP 客户端 | `candidate_proposed` |
| `cryptography`（可选，待评估） | 替代合成 HMAC fixture，支持真实 Ed25519/TLS 签名验签 | Apache-2.0 / BSD-3-Clause | 仅限密钥与签名验证 Adapter，私钥由外部密钥托管边界提供 | 通过统一 `verify` 接口抽象，不耦合具体算法实现 | `candidate_proposed` |

## 5. 待仓库所有者决策与授权事项清单

进入下一阶段前，需仓库所有者明确确认以下三项：

1. **技术栈与 Workspace 批准**：是否批准采用 **方案 A（Python 3.13 + 独立 SQLite WAL + 轻量 ASGI Adapter，`src/veronica/` 布局）** 作为首个内部 Application 基线，以及上述 3–4 个最小候选依赖范围？
2. **正式 C7 `ContractArtifactGate` 签发与授权路径（解除 U4）**：明确正式 `ContractArtifactGate` 的独立执行者、目标评估环境与有效 `GateResult` 签发路径（严禁以 Repository review 替代）。
3. **目标运行环境与真实认证源安排（解除 U3/U5）**：明确首个可运行闭环目标部署环境（本机受控多进程容器/沙箱或指定测试环境）与初始受控密钥/信任根供给方式。
