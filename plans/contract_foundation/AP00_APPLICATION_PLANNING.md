# AP00 Application Repository 规划与生产运行栈选型（CT664 刷新版 — 待仓库所有者决策与 C7 正式 Gate 前置）

本规划最初由 [CT599](../CT599_R36_49_REQUIREMENTS_MAP_AND_AP00_PLANNING.md) 按 [CONTRACT_CLOSEOUT.md](CONTRACT_CLOSEOUT.md) 与根 [AGENTS.md](../../AGENTS.md) 外部依赖与协议规则编制，并由 [CT664](../CT664_C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md) 同步刷新至 CT663 后实测基线，与 [C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md](C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md) 配套供仓库所有者审定正式 C7 `ContractArtifactGate` 与 `ApplicationDependencyLockGate` 选型路线。

> **成熟度与授权声明**：本文件仅为 **AP00 Repository 规划与选型草案**，所有生产运行态外部候选依赖均处于 `candidate_proposed` 状态；**不生成任何 `passed` 生产依赖锁，不替代正式 C7 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`ApplicationBaselineGate`、`PlatformIntegrationGate`、`ModuleAdmissionGate`、`DeploymentQualificationGate` 或 `ProductionApproval`**。现有 `src/veronica/` 与 `modules/` 为零第三方运行时依赖的 AP00 Option A 原型实现，不构成生产成熟度证明。

## 1. 权威上游基线（CT663 后当前已实证事实）

- **Accepted Blueprint**：`veronica-blueprint-kernel-v1-revision-0036`（15 规范成员 / 60 ADR，`sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0`）。
- **Contract 规范闭包与 C5/C6/C7 同版本预检（[R36_C6_C7_PREFLIGHT_BASELINE.md](R36_C6_C7_PREFLIGHT_BASELINE.md) / CT662 零漂移复验）**：
  - 全部 **31 个 `r36_canonical` 包**、110 旧候选 `101 core / 0 partial / 0 pending / 7 reference_only / 2 excluded`、40 目录旧 r34 待升级 `= 0`；
  - 核准锁定工具链（`tools/contract/.venv`，CPython `3.13.16` + 8 个 SHA256 锁定 wheel）实跑 **31/31 `passed`（1,355/1,355 全绿）/ 0 `failed` / 0 `blocked`**；
  - `manifest_digest = sha256:5f8fe47107439d7b6259c3082d000a450cc2acccb5c7149242d68fd5e811cad8`；
  - `conformance_bundle_digest = sha256:17dcc85dfe5c9890e8a2026cf6a63ab75b2001ae47c1b47c7acf4bf501d049c7`；
  - `preflight_digest = sha256:1471ad1bfb7d10abb224a8e65b9d881ea500ea8871487a875bbb0fdf7e0a3a1b`；
  - `ready_for_formal_gate = false`（本地代码与技术阻断 100% 清零；仅剩 3 项正式验收/目标环境阻断）。
- **现有零依赖 AP00 Option A 原型基线（`pyproject.toml`: `dependencies = []`）**：
  - 源码位于 `src/veronica/`（15 个模块：`__init__.py`、`cli.py`、`container_verifier.py`、`deployment_bundle.py`、`evidence_harness.py`、`first_loop_runtime.py`、`gate_preflight_cli.py`、`handoff_packet.py`、`http_server.py`、`module_host.py`、`multi_process_topology.py`、`reproducible_check.py`、`target_env_runner.py`、`tenant_runtime.py`、`trust_runtime.py`）与 `modules/`（`echo_governed_module`、`audit_summary_module`）；
  - 双版 CPython `3.9.6` & `3.13.16` 全量回归通过（5 套核心 **19/19 OK** + 全 12 套集成 **49/49 OK** + 无 `.git` 全树防篡改 `file_count = 463` 跨版本摘要一致）；
  - 本机 macOS + Docker 一键 `veronica run-full-handoff` 五层全链实跑通过（含 17 独立 SQLite 存储、5 进程/5 容器 `SIGKILL`、只读多租户容器 3 阶段 HMAC 轮换、`/audit`、`/metrics`、受治理双模块全生命周期及 `/modules/audit` 密码学绑定）。
- **正式进入生产依赖锁与后续阶段仍需关闭的前置**：
  1. 获授权的正式 C7 `ContractArtifactGate` 执行与有效 `passed` `GateResult`（覆盖 3 项显式阻断的正式验收安排）；
  2. 仓库所有者审定下方 **生产运行栈（方案 A1 / A2 / A3）** 与候选依赖范围，并经 `ApplicationDependencyLockGate` 锁定全部版本与 SHA256。

## 2. 生产运行态技术栈对比（遵循 `AGENTS.md` 外部依赖与协议规则）

在已验证 Python 3.13 作为首个内部 Application 语言（与 31 个 `*_r36` 契约参考实现同运行时；后续 Kernel Witness 第二独立实现继续保留 Rust / Go 异构候选）的前提下，围绕生产并发、TLS/认证边界、多主机高可用与供应链攻击面，对比三条具体生产运行栈路线：

| 维度 | 方案 A1：零第三方依赖 Stdlib 加固栈（Python 3.13 `http.server` + `sqlite3` WAL + `hmac`） | 方案 A2：最小审计 ASGI + 独立 SQLite WAL 栈（`uvicorn` + `starlette` + `httpx` + `cryptography`） | 方案 A3：审计 ASGI + PostgreSQL 多主机生产栈（A2 + `psycopg` + 独立 PostgreSQL DB/Schema） |
|---|---|---|---|
| **当前就绪度** | **最高**：现有 `src/veronica/` 已 100% 落地且双版全绿、`dependencies = []` | **高**：仅替换 `http_server.py` / `trust_runtime.py` 传输与签名 Adapter，保留全部 17 独立 SQLite owner 库 | **中**：除替换 HTTP/签名 Adapter 外，需为 17 个独立 owner 存储实现 PostgreSQL 存储 Adapter 与独立库/schema 隔离 |
| **第三方供应链攻击面** | **极低（零外部运行时依赖）**：只需锁定 Python 3.13 与已有 8 个工具链 wheel，可最快闭合 `ApplicationDependencyLockGate` | **低（4 个最小成熟包）**：全部为 MIT/BSD/Apache-2.0 成熟生态包，须逐一锁定 wheel SHA256 与传递依赖 | **中（5+ 个成熟包 + PostgreSQL 服务端）**：需同时锁定 Python 依赖与数据库服务端镜像/版本及 TLS 配置 |
| **并发、连接管理与抗慢速攻击** | **存在缺口**：`ThreadingHTTPServer` 缺少成熟 HTTP/1.1 限流、异步背压、连接池与原生现代 TLS/HTTP2 硬化，适合单机/内网/受控边车，不适合公网高并发直接暴露 | **满足单节点高并发**：成熟 ASGI 事件循环、连接/超时/请求体限制与真实 Ed25519/mTLS 验签 | **满足多主机生产 HA**：无状态多副本横向扩展、外部集中持久化、连接池与高可用故障切换 |
| **多主机高可用与 `PlatformIntegrationGate`** | **受限**：本地 SQLite 文件绑定单节点磁盘，跨主机水平扩展受限（需单主冷备/卷挂载） | **受限（单节点/边缘 HA）**：适合单机/边缘节点部署，不解决跨主机共享持久化 | **完整满足**：天然契合 `docs/REFERENCES.md` 中 PostgreSQL 独立 Authoritative Store 定位（零跨 owner 联合事务）与多主机 `PlatformIntegrationGate` / `DeploymentQualificationGate` |
| **Adapter 隔离与退出成本** | 无外部框架耦合；但自建 HTTP/TLS 硬化维护成本随生产需求上升 | **严格隔离在 `src/veronica/adapters/`**：框架对象（ASGI Request/Response）不进入领域层；随时可替换 Hypercorn/Gunicorn 或切回标准库 | **严格隔离在 `adapters/http/` 与 `adapters/storage/`**：保持 17 个独立 owner repository 协议接口，不将 ORM/DB 驱动对象泄漏进领域契约 |
| **缺口与取舍结论** | 仅建议用于**离线/单机受控验证节点、极简安全合规环境或首期零依赖基线冻结** | 适合**单节点/轻量生产部署**或作为 A1→A3 的**平滑过渡里程碑**（先硬化 HTTP/Ed25519 边界，再切换 PostgreSQL） | 适合**正式多主机生产环境**（与 `docs/REFERENCES.md` 基础设施候选一致），但需前置多主机 PostgreSQL 目标环境与更广的供应链锁定 |

### 2.1 自定义方案与复用成熟框架的判定（`AGENTS.md` 合规记录）

- **HTTP 服务、客户端与现代密码学验签**：Python 标准库 `http.server` 与合成 HMAC 仅足以证明 AP00 原型语义；面向生产并发、慢速连接防护与真实非对称签名（Ed25519 / mTLS），**不应自研 HTTP/TLS/密码学栈**，若进入生产网络暴露则必须复用成熟方案（A2/A3 中的 `uvicorn`、`starlette`、`httpx`、`cryptography`）。
- **权威状态机与 17 独立 Owner 边界**：继续复用已通过 31/31 C6 Conformance 的 Veronica r36 领域状态机与每 owner 独立存储边界，**禁止引入共享大库或框架私有 ORM 对象作为平台事实**。

## 3. 已锁定工具链与候选用依赖清单

### 3.1 当前已锁定工具链（`tools/contract/requirements.lock`，仅用于契约校验，不进入运行时）

| 组件 | 锁定版本 | 许可证 | SHA256 前缀 | 角色 |
|---|---|---|---|---|
| `CPython` (`python-build-standalone`) | `3.13.16` | PSF-2.0 | `ca8aa2715d2c89a2` | 核准契约工具链运行时（`aarch64-apple-darwin`） |
| `jsonschema` | `4.26.0` | MIT | `d489f15263b8d200` | Schema 校验 |
| `cbor2` | `6.1.5` | MIT | `f850860e43d47312` | 规范 CBOR 编码 |
| `rfc8785` | `0.1.4` | Apache-2.0 | `520d690b448ecf07` | JCS 规范 JSON 序列化 |
| `attrs` | `26.1.0` | MIT | `c647aa4a12dfbad9` | `jsonschema` 传递依赖 |
| `jsonschema-specifications` | `2025.9.1` | MIT | `98802fee3a11ee76` | `jsonschema` 传递依赖 |
| `referencing` | `0.37.0` | MIT | `381329a9f99628c9` | `jsonschema` 传递依赖 |
| `rpds-py` | `2026.6.3` | MIT | `f4d78253f6996be4` | `jsonschema` 传递依赖 |
| `installer` | `1.0.1` | MIT | `011d045df8b954ce` | 离线 wheel 安装器 |

### 3.2 生产运行时候选第三方依赖预审表（`candidate_proposed`，非 passed lock）

仅在仓库所有者选定 **方案 A2** 或 **方案 A3** 后，方可在独立切片中按目标平台锁定精确版本、完整传递依赖图与全部 wheel SHA256 并提交 `ApplicationDependencyLockGate`：

| 候选依赖 | 适用方案 | 用途与角色 | 许可证 | 隔离与 Adapter 边界 | 升级 / 退出策略 | 当前状态 |
|---|---|---|---|---|---|---|
| `uvicorn` | A2 / A3 | ASGI 服务进程入口 | BSD-3-Clause | 仅限 `src/veronica/adapters/http/` 入口，不进入领域层 | 可替换为 Hypercorn / Gunicorn | `candidate_proposed` |
| `starlette` | A2 / A3 | 轻量 ASGI 路由与请求/响应解析 | BSD-3-Clause | 仅限路由与 DTO 归一化，禁止 `Request`/`Response` 对象泄漏 | 薄适配层，可替换为其他 ASGI 路由 | `candidate_proposed` |
| `httpx` | A2 / A3 | 跨进程 Outbox/Inbox 与 CLI HTTP 客户端 | BSD-3-Clause | 仅限传输客户端 Adapter | 可替换为 `urllib` 或其他 HTTP 客户端 | `candidate_proposed` |
| `cryptography` | A2 / A3 | 生产 Ed25519 / TLS 签名与证书验签 | Apache-2.0 / BSD-3-Clause | 仅限 `trust_runtime.py` 密码学验签 Adapter；私钥由外部 KMS/挂载注入 | 通过抽象 `verify` 接口隔离算法实现 | `candidate_proposed` |
| `psycopg` | 仅 A3 | PostgreSQL 数据库驱动（独立每 owner 库连接） | LGPL-3.0-only（须法务/许可证确认；备选 Apache-2.0 `asyncpg`） | 仅限 `adapters/storage/postgres/`，严禁跨 owner 联合事务或泄漏驱动对象 | 保持每 owner Repository 抽象，可切换 `asyncpg` 或回退 SQLite WAL | `candidate_proposed` |

> **许可证合规提示**：`psycopg`（v3）采用 `LGPL-3.0-only`，而 `asyncpg` 采用 `Apache-2.0`。若选定方案 A3，须在 `ApplicationDependencyLockGate` 供应链审查中明确许可证策略（优先选择 `Apache-2.0` 的 `asyncpg` 或书面确认 `LGPL-3.0-only` 动态链接合规性）。

## 4. 首个可运行闭环（8 项固定功能靶子）与现有原型映射

当前零依赖原型 `src/veronica/` 已在单机 17 独立 SQLite 库、5 进程/5 容器拓扑与多租户只读容器中覆盖全部 8 项固定功能靶子（详见 [docs/DEPLOYMENT_PROTOTYPE.md](../../docs/DEPLOYMENT_PROTOTYPE.md)）；若切换至 A2/A3 生产栈，全部 8 项靶子及既有 49 项集成测试必须在新 Adapter 上零降级通过：

1. **准入与创建**：BP03 Admission + TwoTierGrant → BP01 WorkOrder / AgentRun（跨租户/过期 Grant 阻断）。
2. **受治理操作执行**：BP02 Offering/Selection → BP03 OAD/ApprovalUse/Credential（禁直连旁路、`allowed` DHD 禁绑 `unresolved` DCD）。
3. **Context 与受限 Merge**：B13 DataHandling → BP01 ContextRevision + Workspace Lease-use → 受限 merge。
4. **产物与独立账务**：BP03R3 ArtifactScan → BP02 ArtifactEligibility → BP03R1 Usage/Budget/Settlement。
5. **持久化与只派生观察**：17 独立库 + B18 只派生观察与 `/audit`、`/modules/audit`、`/metrics`。
6. **中断重启与幂等恢复**：真实 `SIGKILL` 冷启恢复与幂等重放。
7. **取消与撤销收敛**：Cancel/Revoke + 受治理模块 `active -> deprecated -> revoked` 与传递依赖吊销联动。
8. **独立清理与未知阻复用**：BP04 ResourceCleanup / CleanupDispatch，未知清理持续阻断资源复用。

## 5. 仓库所有者决策登记与后续执行项

详见配套决策包 [C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md](C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md)：

1. **生产运行栈选择（D1 — 已拍板）**：已确认采用 **方案 A2（最小审计 ASGI + 独立 SQLite WAL：`uvicorn` + `starlette` + `httpx` + `cryptography`，严格隔离于 `src/veronica/adapters/`）**。全部 13 个直接+传递依赖的三平台候选锁已生成于 [tools/runtime/requirements.a2.lock.json](../../tools/runtime/requirements.a2.lock.json)（`lock_status = "candidate_locked_pending_gate"`，零 GPL/LGPL；`pyproject.toml` 暂保持 `dependencies = []` 直至正式准入）。
2. **正式 C7 `ContractArtifactGate` 签发路径（D2 — 待确定）**：仍须由仓库所有者明确正式 C7 独立执行者、3 项显式阻断（`original_parents_open:8600`、`r36_new_architecture_requirements_unexecuted:49`、`target_environment_evidence_missing`）的关闭验收方式与目标评估环境。
3. **跨平台依赖锁范围（D3 — 已拍板）**：已确认锁定全三平台矩阵 **`linux/amd64` + `linux/arm64` + `darwin/arm64`**，可通过 `veronica verify-lock-baseline --runtime-lock tools/runtime/requirements.a2.lock.json` 自动核验闭包完整性与许可证合规。
