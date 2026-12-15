# C2/C3当前收口路径

[CT710 多副本 A3 与 Kubernetes 契约接入 GitHub Actions CI 及全仓双版总封板](../CT710_MULTI_REPLICA_K8S_CI_AND_FINAL_SEAL.md)
`accepted`（阶段 AP00/CT707–CT710 收官总封板→将 `veronica verify-k8s-contracts` 与 `veronica verify-a3-multi-replica --contracts-only` 接入 `.github/workflows/veronica-ci.yml` 双版 `verify` 矩阵、将实机 2 副本 `veronica verify-a3-multi-replica` 接入 `a3-container-stack` job，补齐按 job 分区的 CI 断言与 `docs/DEPLOYMENT_PROTOTYPE.md` 第 7 节，并完成 CT707–CT710 全仓多副本与 K8s 就绪总封板，非正式 Gate 声明）。在已合入 `main`（`24bf2961`）的 CT709 基础上完成全量验证：YAML 校验全过，Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版 5 核心 **19/19 OK** + 全 21 套集成 **92/92 OK** + Go Witness 跨语言 **2/2 OK** + A2/A3 双锁（`9/9` 制品）与 `verify-k8s-contracts`（`sha256:8b3edd69...`）、`verify-a3-multi-replica --contracts-only`（`sha256:1c679783...`）、无 `.git` `verify-reproducible`（`475` 文件，`source_tree_digest = sha256:84d06c11...`）跨版本逐字节一致，隔离 A2 **8/8 OK**，Go `1.26.10` Witness **7/7 PASS**，裸宿主机实跑 `veronica verify-a3-multi-replica` 全绿（`a3_multi_replica_digest = sha256:545827af...`，Docker 零残留），独立终审 **`0/0/0`**（全仓零遗留 P3）。

[CT709 真实双副本只读 `Dockerfile.a3` + 共享 `postgres:16-alpine` 一键验真 CLI（`veronica verify-a3-multi-replica`）](../CT709_LIVE_MULTI_REPLICA_A3_VERIFIER.md)
`accepted`（阶段 AP00/`PlatformIntegrationGate` 多副本实机验真→在 `src/veronica/container_verifier.py` 新增 `A3_MULTI_REPLICA_FORMAT = 'veronica-ap00-a3-multi-replica-v1'` 与 `verify_a3_multi_replica_stack` 并在 `src/veronica/cli.py` 暴露 `veronica verify-a3-multi-replica`，同步补齐 `test_container_verifier.py` 与 `docs/DEPLOYMENT_PROTOTYPE.md` 第 11 节，非正式 Gate 声明）。在已合入 `main`（`e7c6dd9b`）的 CT708 基础上，双版 Python `3.9.6`/`3.13.16` `test_container_verifier` **6/6 OK** 且 `--contracts-only` 跨版本逐字节同摘要（`sha256:1c679783...`）；裸宿主机 Apple `3.9.6` 一键实跑 `veronica verify-a3-multi-replica` 全绿（`11s`，`a3_multi_replica_digest = sha256:545827af...`），实证 2 个只读非 root `Dockerfile.a3` 副本共享 `postgres:16-alpine` 通过双副本 `GET /ready`、并发屏障预算竞态严格 `1x200 (completed) + 1x403 (agent-budget-exceeded)`、跨副本应急吊销即时 `403 (agent-grant-revoked)`、双副本完整审计载荷 `ja == jb`、`SIGKILL replica-a` 后 `replica-b` 零停机存活与审计一致，Docker 零残留，独立终审 **`0/0/0`**（全仓零遗留 P3）。

[CT708 生产加固 Kubernetes 方案 A3 清单（`deploy/k8s/`）与静态契约验真 CLI（`veronica verify-k8s-contracts`）](../CT708_K8S_A3_MANIFESTS_AND_CONTRACT_VERIFIER.md)
`accepted`（阶段 AP00/`PlatformIntegrationGate` 多主机 K8s 前置→新增 `deploy/k8s/` 6 份生产加固方案 A3 多副本清单与运维手册（2 副本、`maxUnavailable: 0`、`PodDisruptionBudget`、`podAntiAffinity`、非 root UID/GID `10001`、`readOnlyRootFilesystem: true`、`CAP_DROP ALL`、`RuntimeDefault` Seccomp、`GET /ready` & `GET /health` 探针、`NetworkPolicy`、`secretKeyRef` 零明文凭证），交付纯 stdlib 封闭文件集校验器 `validate_k8s_a3_deployment_contracts`（拒绝未登记文件/符号链接/引号 `Secret`/PEM 私钥/内联 DSN `value:` 并解析校验嵌入式 ConfigMap JSON）与 `veronica verify-k8s-contracts` CLI，同步 `docs/DEPLOYMENT_PROTOTYPE.md` 第 11 节，非正式 Gate 声明）。在已合入 `main`（`240a43fd`）的 CT707 基础上，YAML 6/6 文档合法、双版 Python `3.9.6`/`3.13.16` `test_container_verifier` **5/5 OK**（含 10 项负向守卫与 `--output`）且跨版本逐字节同摘要（`k8s_a3_contracts_digest = sha256:8b3edd69...`），独立终审 **`0/0/0`**（全仓零遗留 P3）。

[CT707 方案 A3 多副本 PostgreSQL 按租户分布式 Fencing（`pg_advisory_lock` + `REPEATABLE READ` 审计快照）](../CT707_POSTGRES_ADVISORY_LOCK_FENCING.md)
`accepted`（阶段 AP00/`PlatformIntegrationGate` 多主机并发前置→在 `src/veronica/adapters/postgres_store_boundary.py` 新增按租户 SHA-256 派生的有界 `pg_try_advisory_lock` 分布式 fencing（可重入、`RLock` 无死锁、unlock 失败或异常 fail-closed 断连并 `conn.terminate()` 兜底）、DDL 冷启 `pg_advisory_xact_lock`、`issue_grant` `sqlstate 23505` 映射与 `export_store_audit_stats` `REPEATABLE READ` 只读事务，在 `SqliteAgentStoreBundle` 与 `GovernedAgentLlmRunner` 对称接入并保持 100% 向后兼容，同步 `docs/DEPLOYMENT_PROTOTYPE.md` 第 11 节，非正式 Gate 声明）。在已合入 `main`（`b57c26ca`）的 CT706 基础上，双版 Python `3.9.6`/`3.13.16` 17/17 OK，本机 Docker `postgres:16-alpine` + Apache-2.0 `asyncpg 0.32.0` **5/5 OK（`0.890s`）** 实证双独立连接并发屏障预算竞态严格 1 成功 / 1 `agent-budget-exceeded`、零 `turn_id` 冲突、确定性 `Event` 跨租户并行及双副本逐字节同摘要审计快照，独立终审 **`0/0/0`**（全仓零遗留 P3）。

[CT706 G1-A（C7 `ContractArtifactGate`）+ G2-A（`ApplicationDependencyLockGate`）全 5 制品双语言复验与正式审签收口记录](../CT706_G1A_G2A_FORMAL_SIGNOFF_RECORD_AND_AUDIT.md)
`accepted`（阶段 D/G1-A + G2-A 正式审签收口→按仓库所有者 2026-12-15 批复在已合入 `main`（`80ed3949`）的 CT705 基线上实机重建并经 Python `3.9.6`/`3.13.16`（跨版本 `cmp -s` 逐字节一致）与独立 Go `1.26.10` Witness 全 5 份审签制品离线复验通过：新加坡 `arm64` 移交包 `sha256:21e28b5e...`、实机 A3 双容器报告 `sha256:c8d2bf4a...`、A2 10 键提交包 `sha256:c2ae9448...`（零漂移）、A2+A3 统一 11 键提交包 `sha256:20427656...` 与 C7 三阻断闭合卷宗 `sha256:ee93adfb...`（`all_three_blockers_ready_for_signoff: true`）；刷新 `C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md` 与 `C7_AND_LOCK_GATE_SUBMISSION_CHECKLIST.md` 对称列明 8 项诚实标志与 11 处完整 64 位 SHA-256，26/26 链接有效，独立只读 Gate 审签终审 **`0/0/0`**（全仓零遗留 P3），严守 `AGENTS.md` 不越权翻绿代码内正式 Gate 标志）。

[CT705 零外部依赖 Go `1.26.10` Witness 扩展第 7 子命令 `verify-c7-blockers`（B1/B2/B3 闭合审计卷宗跨语言验真）](../CT705_GO_WITNESS_C7_BLOCKER_DOSSIER.md)
`accepted`（阶段 D/G1-A + G2-A 正式审签→扩展零外部依赖 `tools/witness_go/main.go` 新增第 7 子命令 `verify-c7-blockers`，与 `src/veronica/c7_blocker_verifier.py` 1-to-1 严检 11 键顶层体、B1/B2/B3 嵌套精确键集与不变量、8 键诚实 `maturity` 与规范 SHA-256，同步补齐 Go 单测、双版 Python 跨语言集成测试与 `docs/DEPLOYMENT_PROTOTYPE.md` 第 9 节，非正式 Gate 声明）。在已合入 `main`（`17dc4c55`）的 CT704 基础上，Go `1.26.10` **7/7 PASS（`0.104s`）** + 双版 Python `3.9.6`/`3.13.16` **4/4 OK** + 独立 Go 二进制实机离线验真新加坡 Linux `arm64` C7 阻断卷宗 `verified: true`（`c7_blocker_dossier_digest = sha256:ee93adfb...`），独立终审 **`0/0/0`**（全仓零遗留 P3）。

[CT704 全 31 包同版本 C5/C6/C7、双版全量回归、Go Witness 与实机 A3 双容器（含 `/ready` 与 RBAC）收官总封板](../CT704_31PKG_21SUITE_A3_GO_FINAL_SEAL.md)
`accepted`（阶段 AP00/CT701–CT704 收官总封板→在 `src/veronica/container_verifier.py` 的 `verify_a3_container_stack()` 中于 `SIGKILL` 空目录冷启前后均实机断言 `GET /ready` 返回 `200`、`status == 'ready'`、`agent_store_backend == 'postgres'`、`rbac_enabled is True` 与 `checks == {'data_dir': 'ok', 'postgres': 'ok'}`（保持 `veronica-ap00-a3-container-stack-v1` 契约与 Go Witness 100% 兼容），并完成全仓 6 维收官总封板，非正式 Gate 声明）。在已合入 `main`（`7864bd14`）的 CT703 基础上完成全仓最高标准实证：核准工具链 **31/31 `passed`（1,355/1,355 全绿，`manifest_digest = sha256:5f8fe471...` 零漂移）**；Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版 5 套核心 **19/19 OK** + 全 21 套集成 **89/89 OK** + Go Witness 跨语言 **2/2 OK** + A2/A3 双候选锁（`9/9` 制品）与无 `.git` `verify-reproducible`（`475` 文件，`source_tree_digest = sha256:07e5c598...`）跨版本逐字节一致；隔离 A2 `tools/runtime/.venv` **8/8 OK**（含实机 `uvicorn` 3 阶段 Ed25519 零停机轮换与 RBAC）；Go `1.26.10` Witness **6/6 PASS**；裸宿主机实跑 `veronica verify-a3-container-stack` → Go Witness 离线验真 `verified: true`（`a3_container_stack_digest = sha256:c8d2bf4a...`，Docker 零残留）；独立终审 **`0/0/0`**（全仓零遗留 P3）。

[CT703 零 PII 就绪探针（`GET /ready`）与 PostgreSQL 16 实时探活](../CT703_READINESS_PROBE_AND_POSTGRES_PING.md)
`accepted`（阶段 AP00/方案 A2 & A3→在 `src/veronica/adapters/postgres_store_boundary.py` 新增惰性导入 `asyncpg` 且支持同步与运行中 asyncio 事件循环的 `ping_postgres_dsn`（严格有限超时、`type(val) is int and val == 1`、异常零密码/零 DSN 泄漏），在 `MultiTenantPlatformRuntime`、HTTP、ASGI 与 OpenAPI 3.1（共 18 条路径）暴露零 PII `GET /ready`（存储目录或 PostgreSQL 不可达/符号链接时 fail-closed 返回 `503`），同步更新 `docs/DEPLOYMENT_PROTOTYPE.md` 第 10 节，非正式 Gate 声明）。在已合入 `main`（`0298a561`）的 CT702 基础上，双版 Python `3.9.6` & `3.13.16` 全部测试通过（含缺失/符号链接目录 `503` 与 mocked `asyncpg` 负向用例），本机 Docker `postgres:16-alpine` + Apache-2.0 `asyncpg 0.32.0` **4/4 OK（`0.757s`）** 实证 ASGI 运行事件循环内 `GET /ready` 返回 `200` 与零密码泄漏，独立终审 **`0/0/0`**（全仓零遗留 P3）。

[CT702 Ed25519 公钥环三阶段零停机轮换验真（`veronica verify-ed25519-rotation`）](../CT702_ED25519_ZERO_DOWNTIME_KEY_ROTATION.md)
`accepted`（阶段 AP00/方案 A2 & A3→在 `src/veronica/adapters/ed25519_boundary.py` 新增惰性导入的 `verify_ed25519_key_rotation`（原子更新公钥环、强校验空目录、`SIGTERM` 超时兜底与管道零泄漏）并在 `cli.py` 暴露 `veronica verify-ed25519-rotation`，补齐 `test_a2_live_uvicorn_ed25519.py` 与 `docs/DEPLOYMENT_PROTOTYPE.md`，非正式 Gate 声明）。在已合入 `main`（`49ffcbdb`）的 CT701 基础上，裸双版零依赖兼容全绿，隔离 A2 `tools/runtime/.venv` **6/6 OK**（零警告）实证真实 `uvicorn` `k1`→`k1+k2`（含防重放 `401`）→`k2`（含 `k1` 吊销 `401`）三阶段零停机轮换与 `SIGTERM [0, 0, 0]`，独立终审 **`0/0/0`**（全仓零遗留 P3）。

[CT701 `veronica verify-a3-container-stack` 实机双容器接入只读 RBAC 职责分离全链验真](../CT701_A3_CONTAINER_STACK_LIVE_RBAC_VERIFY.md)
`accepted`（阶段 AP00/方案 A3 & RBAC→升级 `verify_a3_container_stack()` 自动挂载只读 `rbac_policy.json`（`--rbac-policy-file /etc/veronica/rbac_policy.json`），在真实 `Dockerfile.a3` + `postgres:16-alpine` 只读双容器内闭环实证 `tenant_admin` 委派 Grant、`agent_operator` `/rbac/whoami` 与 `/agent/turns`、`auditor` 只读 `/agent/audit` 与写阻断 `403`、`tenant_admin` 应急吊销与 `SIGKILL` 空目录冷启摘要一致，保持 `veronica-ap00-a3-container-stack-v1` 100% 兼容 Go Witness，非正式 Gate 声明）。在已合入 `main`（`1bded129`）的 CT700 基础上，双版 **4/4 OK** + 裸宿主机 Apple CPython `3.9.6` 一键实跑 `13s` 全绿（`a3_container_stack_digest = sha256:c8d2bf4a...`）+ 独立 Go `1.26.10` Witness 离线验真 `verified: true`，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT700（700 号里程碑封板）：RBAC 委派 Grant 应急吊销闭环、`GET /v1/tenants/<t>/rbac/whoami` 与全 21 套集成双版全量回归](../CT700_RBAC_EMERGENCY_REVOKE_WHOAMI_AND_MILESTONE_SEAL.md)
`accepted`（阶段 AP00/700 号里程碑→在 SQLite/PostgreSQL 双存储与 `GovernedAgentLlmRunner` 新增默认 `False` 的 `allow_tenant_admin_override`（始终强校验 `tenant_id` 一致禁止跨租户吊销，仅启用 RBAC 且通过 `agent:grant:write` 时允许 `tenant_admin` 应急吊销本租户委派 Grant），在 `RbacPolicyPort`/HTTP/ASGI/OpenAPI 3.1（17 路径）新增只读 `GET /v1/tenants/<t>/rbac/whoami` 并同步 `docs/DEPLOYMENT_PROTOTYPE.md` 第 12 节，非正式 Gate 声明）。在已合入 `main`（`3f5cfe09`）的 CT699 基础上完成 700 号里程碑全量封板回归：本机 Docker `postgres:16-alpine` **4/4 OK（`0.727s`）**、双版 Python `3.9.6` & `3.13.16` 5 套核心 **19/19 OK** + 全 21 套集成 **88/88 OK** + A2/A3 双锁与 `verify-reproducible`（`475` 文件）跨版本同摘要 + 隔离 A2 **7/7 OK** + Go `1.26.10` Witness **6/6 PASS + 2/2 OK**，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT699 多租户细粒度 RBAC 职责分离策略层（`tenant_admin` / `module_operator` / `agent_operator` / `workorder_operator` / `auditor`）](../CT699_MULTITENANT_RBAC_SEPARATION_OF_DUTIES.md)
`accepted`（阶段 AP00/多租户安全→在 `src/veronica/adapters/rbac_boundary.py` 新增纯 stdlib 默认拒绝的 `RbacPolicyPort`、`StaticTenantRbacPolicy` 与防符号链接 `load_rbac_policy_file`（PEP 562 惰性导出），接入 `MultiTenantPlatformRuntime` 全部 17 个租户作用域方法、HTTP/ASGI 与 `serve-asgi`/`serve-multitenant`（`--rbac-policy-file` / `VERONICA_RBAC_POLICY_FILE`），纳入双版 CI 第 21 套集成测试并同步 `docs/DEPLOYMENT_PROTOTYPE.md` 第 12 节，未配置时 100% 保持既有兼容行为，非正式 Gate 声明）。在已合入 `main`（`cdd82e39`）的 CT698 基础上，双版 Python `3.9.6` & `3.13.16` 25 项全绿 + 隔离 A2 **7/7 OK（`0.836s`）**，实证五角色最小权限职责分离与未登记主体 `403` 拦截，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT698 `build-gate-submission` 可选绑定 A3 双容器实机证据、Go Witness 对齐与全仓零 P3 总封板复验](../CT698_GATE_SUBMISSION_A3_BINDING_AND_FULL_REGRESSION.md)
`accepted`（阶段 D/AP00 方案 A3 & 总封板→向后兼容扩展 `gate_submission_bundle.py`、`cli.py`（`--a3-container-report`）与 Go `1.26.10` Witness 支持可选绑定并 fail-closed 验真 `veronica-ap00-a3-container-stack-v1` 实机双容器报告，未传入时 100% 保持既有 10 键体零改动，非正式 Gate 声明）。在已合入 `main`（`9dbcf7f6`）的 CT697 基础上完成全仓双版总封板回归（Apple `3.9.6` & `mise` `3.13.16` 5 套核心 **19/19 OK** + 全 20 套集成 **86/86 OK** + A2/A3 双锁与 `verify-reproducible` `474` 文件跨版本同摘要 + 隔离 A2 **5/5 OK** + Go Witness **6/6 PASS + 2/2 OK** + 实机 A3 双容器审签包 Python/Go 双语言验真 `verified: true` + 既有新加坡 Linux `arm64` 10 键审签提交包 `sha256:c2ae9448...` 双语言零漂移兼容），独立终审 **`0/0/0`**（全仓零遗留 P3）。

[CT697 受治理 Agent 只读 Grant 与实时剩余预算查询端点（`GET /v1/tenants/<t>/agent/grants`）](../CT697_AGENT_LIST_GRANTS_DUAL_STORE_AND_OPENAPI.md)
`accepted`（阶段 AP00/受治理 Agent & 方案 A3→在 `AgentStorePort`、`SqliteAgentStoreBundle`、`PostgresAgentStoreBundle` 与 `GovernedAgentLlmRunner` 新增按租户与主体严格隔离的只读 `list_grants`（实时计算 `used_tokens` 与 `remaining_tokens`），在多租户 HTTP / ASGI 与 OpenAPI 3.1 契约同步暴露 `GET /v1/tenants/<t>/agent/grants` 并更新 `docs/DEPLOYMENT_PROTOTYPE.md` 第 8 节，零改动审计快照格式，非正式 Gate 声明）。在已合入 `main`（`338f5a34`）的 CT696 基础上，双版 Python `3.9.6` & `3.13.16` 27 项全绿 + 隔离 A2 **8/8 OK** + 本机 Docker 真实 `postgres:16-alpine` **4/4 OK（`1.971s`）** 实证同租户跨主体零泄漏与跨租户 `403`，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT696 GitHub Actions 新增 `a3-container-stack` 实机双容器 + Go Witness 跨语言 CI 流水线](../CT696_CI_A3_CONTAINER_STACK_AND_GO_WITNESS.md)
`accepted`（阶段 AP00/方案 A3 & CI→在 `.github/workflows/veronica-ci.yml` 新增独立 `a3-container-stack` job，在 `ubuntu-latest` 每次 `push`/`PR` 自动执行 `veronica verify-a3-container-stack` 并由零外部依赖 Go Witness `verify-a3-container-stack` 跨语言离线验真报告，同步补齐 `test_container_verifier.py` CI 契约断言与 `docs/DEPLOYMENT_PROTOTYPE.md` 第 7 节，非正式 Gate 声明）。在已合入 `main`（`3e6ee6f9`）的 CT695 基础上，双版 Python `3.9.6` & `3.13.16` **6/6 OK** + Go `1.26.10` **6/6 PASS** + YAML 语法校验通过，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT695 零外部依赖 Go `1.26.10` Witness 扩展覆盖方案 A3 双容器防篡改报告（`verify-a3-container-stack`）](../CT695_GO_WITNESS_A3_CONTAINER_STACK.md)
`accepted`（阶段 AP00/方向 3 & 方案 A3→扩展零外部依赖 `tools/witness_go/main.go` 新增第 6 子命令 `verify-a3-container-stack` 离线 fail-closed 验真 `veronica-ap00-a3-container-stack-v1`（覆盖 `contracts_only` 与 `live_a3_container_stack` 双模式、14 包锁计数、6 项安全/`SIGKILL` 恢复布尔位、5 项 `contract_digests`、7 键精确 `maturity` 拒绝额外键及规范 SHA-256 摘要逐字节复算），同步补齐 Go 单测、双版 Python 跨语言集成测试与 `docs/DEPLOYMENT_PROTOTYPE.md` 第 9 节，非正式 Gate 声明）。在已合入 `main`（`6cbee96b`）的 CT694 基础上，Go `1.26.10` **6/6 PASS** + 双版 Python `3.9.6`/`3.13.16` `test_go_witness_cross_language` **2/2 OK** + 裸宿主机 `veronica verify-a3-container-stack` 实时报告经独立 Go Witness 离线验真 `verified: true`（`a3_container_stack_digest = sha256:9539b836...`），独立终审 **`0/0/0`**（全仓零遗留 P3）。

[CT694 方案 A3 只读双容器一键验真 CLI（`veronica verify-a3-container-stack`）与防篡改报告](../CT694_VERIFY_A3_CONTAINER_STACK_CLI.md)
`accepted`（阶段 AP00/方案 A3→在 `src/veronica/container_verifier.py` 新增 `A3_CONTAINER_STACK_FORMAT = 'veronica-ap00-a3-container-stack-v1'`、`validate_a3_container_contracts` 与零宿主机第三方依赖的 `verify_a3_container_stack`，在 `src/veronica/cli.py` 暴露 `veronica verify-a3-container-stack`，补齐 `test_container_verifier.py` 并同步 `docs/DEPLOYMENT_PROTOTYPE.md`，非正式 Gate 声明）。在已合入 `main`（`6c4a75cd`）的 CT693 基础上，所有临时密钥均经环境变量 `env_extra` 传递（零 `argv` 暴露）、强校验 `Read-only file system`、支持 `--no-build` 缺 `--image-tag` 快速失败与 `finally` 彻底清理；双版 Python `3.9.6` & `3.13.16` `test_container_verifier` **4/4 OK** 且 `--contracts-only` 摘要逐字节一致（`sha256:0acd1765...`），裸宿主机 Apple CPython `3.9.6` 一键实跑 `veronica verify-a3-container-stack` 全绿（`12s`，`a3_container_stack_digest = sha256:9539b836...`、`agent_audit_snapshot_digest = sha256:524c0dfa...`），独立终审 **`0/0/0`**（全仓零遗留 P3）。

[CT693 方案 A3 三平台 SHA256 候选依赖锁（`requirements.a3.lock.json`）、只读镜像 `Dockerfile.a3` 与双容器实机联调](../CT693_A3_TRIPLATFORM_LOCK_DOCKERFILE_AND_LIVE_COMPOSE_VERIFY.md)
`accepted`（阶段 AP00/方案 A3→生成纳入 Apache-2.0 `asyncpg 0.32.0` 的三平台 14 包 SHA256 候选锁 `tools/runtime/requirements.a3.lock.json`（保留 A2 全部 13 包、零 GPL/LGPL、`pyproject.toml: dependencies = []`），新增多阶段只读非 root 镜像 `Dockerfile.a3` 与 `Dockerfile.a3.dockerignore`，将 `compose.a3.yaml` 指向 `Dockerfile.a3` 并接入双版 CI，同步 `docs/DEPLOYMENT_PROTOTYPE.md` 第 11 节，非正式 Gate 声明）。在已合入 `main`（`3839d674`）的 CT692 基础上，双版 Python `3.9.6` & `3.13.16` `verify-lock-baseline --require-artifacts --runtime-lock tools/runtime/requirements.a3.lock.json` 跨版本摘要逐字节一致（`runtime_lock_summary_digest = sha256:a411551e...`），双版 11 项单测全绿；本机 Docker 实机构建 `Dockerfile.a3`（`25.5s`）并跑通隔离网络 `--read-only --cap-drop=ALL --security-opt=no-new-privileges` `veronica-a3` + `postgres:16-alpine` 双容器 Ed25519 `/agent/{grants,turns,audit}` + 跨租户 `403` + `SIGKILL` 空目录冷启摘要一致（`sha256:3f9bb938...`）+ 独立 Go `1.26.10` Witness 跨语言离线验真 `verified: true`，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT692 方案 A3 运行时环境变量接入（`VERONICA_AGENT_POSTGRES_DSN`）、`compose.a3.yaml` 与全量回归封板](../CT692_A3_RUNTIME_WIRING_COMPOSE_AND_FULL_REGRESSION.md)
`accepted`（阶段 AP00/方案 A3→将 `AGENT_POSTGRES_DSN_ENV_VAR = 'VERONICA_AGENT_POSTGRES_DSN'` 与 `agent_postgres_dsn` 可选参数接入 `MultiTenantPlatformRuntime`，新增只读多租户编排 `compose.a3.yaml`，同步 `docs/DEPLOYMENT_PROTOTYPE.md` 第 11 节并完成双版全量回归与 Go Witness 零 P3 封板，非正式 Gate 声明）。在已合入 `main`（`d113470a`）的 CT691 基础上实现初始化期 fail-closed DSN 校验（零密码泄漏）、未设置时 100% 保持默认 SQLite 行为、设置后自动注入 `PostgresAgentStoreBundle` 并在 `close()` 干净释放；本机 Docker `postgres:16-alpine` + Apache-2.0 `asyncpg` 实跑 **4/4 OK（`0.685s`）** 实证多租户 ASGI `/agent/{grants,turns,audit}`、跨租户 `403`、全新空目录冷启重连与 Go Witness 跨语言验真；双版 Python `3.9.6` & `3.13.16` 全 5 套核心 **19/19 OK** + 全 20 套集成 **85/85 OK** + `verify-reproducible`（`file_count = 474`）与 `verify-lock-baseline --require-artifacts --runtime-lock` 跨版本摘要逐字节一致 + 隔离 A2 **5/5 OK** + Go `1.26.10` Witness **5/5 PASS + 2/2 OK**，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT691 方案 A3 PostgreSQL 隔离适配层（`PostgresAgentStoreBundle`）与本机 Docker PostgreSQL 16 实跑验真](../CT691_POSTGRES_AGENT_STORE_ADAPTER_AND_DOCKER_VERIFY.md)
`accepted`（阶段 AP00/方案 A3→在 `src/veronica/adapters/postgres_store_boundary.py` 新增惰性导入 Apache-2.0 `asyncpg` 的 `PostgresAgentStoreBundle` 实现 `AgentStorePort` 并在 `adapters/__init__.py` PEP 562 惰性导出，接入双版 CI 第 20 套集成测试并同步 `docs/DEPLOYMENT_PROTOTYPE.md` 第 11 节，保持 `pyproject.toml: dependencies = []` 零默认第三方依赖，非正式 Gate 声明）。在已合入 `main`（`0de2305f`）的 CT690 基础上实现严格 `postgres://`/`postgresql://` DSN 校验与零密码泄漏、独立事件循环线程兼容 `uvicorn`、按 `tenant_id` 隔离三逻辑表（`bp03_agent_grants`/`bp03r1_llm_usage_ledger`/`bp01_agent_turn_log`）及规范行快照 SHA-256 摘要；裸双版 Python `3.9.6`/`3.13.16` 零依赖兼容全绿，本机 Docker 真实 `postgres:16-alpine` + Apache-2.0 `asyncpg` **2/2 OK（`1.381s`）** 实证双租户同 `grant_id` 零串扰、超预算/吊销阻断、冷启重连及独立 Go `1.26.10` Witness 跨语言验真 `verified: true`，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT690 方案 A3 存储可移植基座：框架无关 `AgentStorePort` 与纯 stdlib `SqliteAgentStoreBundle` 解耦](../CT690_AGENT_STORE_PORT_ABSTRACTION.md)
`accepted`（阶段 AP00/方案 A3→在 `src/veronica/adapters/store_boundary.py` 抽象框架无关 `@runtime_checkable` `AgentStorePort` 与纯 stdlib 独立三库 WAL+FULL `SqliteAgentStoreBundle`，在 `adapters/__init__.py` PEP 562 惰性导出并将 `GovernedAgentLlmRunner` 彻底与 `sqlite3` 解耦，保持 100% 向后兼容与审计快照逐字节一致，非正式 Gate 声明）。在已合入 `main`（`697653fc`）的 CT689 基础上完成端口解耦与自定义后端注入验证，三环境 + Go Witness 跨语言全绿（双版 15 项 + 隔离 A2 **10/10 OK**），独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT689 登记 G1-A + G2-A 推进顺序与 C7 三项显式阻断机器核验器（`veronica verify-c7-blockers`）](../CT689_G1A_G2A_C7_BLOCKER_CLOSURE_VERIFIER.md)
`accepted`（阶段 D/C7→按授权登记 `G1-A + G2-A` 推进顺序，交付纯 stdlib `src/veronica/c7_blocker_verifier.py` 与 `veronica verify-c7-blockers` CLI 对 B1 8,600 原父、B2 49 项 r36 新要求与 B3 目标环境实机证据进行 fail-closed 机器闭合度审计并接入双版 CI 第 19 套集成测试，不越权签发正式 Gate）。在已合入 `main`（`b40d4fef`）的 CT688 基础上实现逐行不变量、嵌套精确键集与 `target_env_evidence_attached` 强校验，双版 Python `3.9.6` & `3.13.16` 均为 **2/2 OK**，实机绑定新加坡 Linux `arm64` `handoff_packet.json` 产出 `c7_blocker_dossier_digest = sha256:ee93adfb...` 跨版本逐字节一致（`all_three_blockers_ready_for_signoff = true`），独立终审 **`0/0/0`**（全仓零遗留 P3）。

[CT688 正式 C7 `ContractArtifactGate` 与 `ApplicationDependencyLockGate` 独立审签核对报告与所有者签发决议单](../CT688_C7_AND_LOCK_GATE_SIGNOFF_AUDIT_PACKAGE.md)
`accepted`（阶段 D/C7→基于 CT687 零 P3 基线以 Python `3.9.6`/`3.13.16` 与零外部依赖 Go `1.26.10` Witness 双语言离线复验绑定新加坡 Linux `arm64` 实机证据的审签提交包，产出面向仓库所有者的 [C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md](C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md)，不越权签发任何正式 Gate）。7 项密码学摘要与 CT675/D2 零漂移逐字节一致，明确列出四大支柱核验结果、C7 三项显式阻断及 G1/G2 所有者签发决议栏，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT687 机器可读 OpenAPI 3.1 契约端点（`GET /openapi.json`）、CT686 P3 清零与方案 A2 可观测运维封板](../CT687_OPENAPI_CONTRACT_AND_CT686_P3_CLOSURE.md)
`accepted`（阶段 AP00/方案 A2→关闭 CT686 全部 2 项 P3，新增纯 stdlib OpenAPI `3.1.0` §4.7.8 兼容 `build_openapi_schema()` 与零 PII `GET /openapi.json` 端点并同步部署手册第 10 节，完成方案 A2 可观测与运维封装零 P3 封板，非正式 Gate 声明）。在已合入 `main`（`2879a317`）的 CT686 基础上将 `gauge` 指标规范为 `veronica_tenants_count`/`veronica_work_orders_count`（OpenMetrics 1.0 兼容），在 HTTP 与 ASGI 双运行态暴露完整覆盖 16 条路由、路径模板参数、`VeronicaEd25519`/`VeronicaHmacSha256` 鉴权方案及诚实 `x-veronica-maturity` 的 `GET /openapi.json`，三环境全绿（双版 19 项 + 隔离 A2 **17/17 OK**），独立终审 **`0/0/0`**（全仓零遗留 P3）。

[CT686 零 PII Prometheus 指标导出与方案 A2 只读容器 Agent Tool-Calling / `SIGKILL` 实机验真](../CT686_PROMETHEUS_METRICS_AND_A2_CONTAINER_AGENT_VERIFY.md)
`accepted`（阶段 AP00/方案 A2→在多租户 HTTP 与 ASGI 运行时新增零 PII 标准 Prometheus `0.0.4` 文本指标导出 `GET /metrics?format=prometheus` / `Accept: text/plain`，并在本机 Docker `--read-only` 实跑 `Dockerfile.a2` 验真 Ed25519 `/agent/tool-turns` + `SIGKILL` 恢复 + Go Witness 跨语言验真，非正式 Gate 声明）。在已合入 `main`（`50b9ca07`）的 CT685 基础上新增 `render_prometheus_metrics` 与 `HttpAdapterResponse.text_response`（保持默认 JSON 100% 兼容且强验签 `401`），三环境全绿（隔离 A2 **16/16 OK**），本机 Docker `29.9.2` `--read-only` 容器实测 `SIGKILL` 前后 `/agent/audit` 摘要一致并由独立 Go Witness 验真 `verified: true`，独立首审 **P1=0, P2=0, P3=2**（2 项低风险 P3 转入 CT687 清零）。

[CT685 多租户 HTTP/ASGI 受治理 Agent Tool-Calling 端点、CLI、CT684 P3 清零与真实 DeepSeek + Go Witness 跨语言实跑封板](../CT685_MULTITENANT_AGENT_TOOL_TURNS_CLI_AND_LIVE_DEEPSEEK.md)
`accepted`（阶段 AP00→关闭 CT684 全部 3 项低风险 P3，将 BP03 Grant + B08 Module 双重门控 `POST /v1/tenants/<t>/agent/tool-turns` 接入 `MultiTenantPlatformRuntime`、stdlib HTTP、`MultiTenantAsgiAdapter` 与 `veronica run-agent-tool-demo` CLI，同步部署手册并实跑真实 DeepSeek API 多轮调用 B08 `echo_governed_module` + 独立 Go Witness 跨语言双审计验真，非正式 Gate 声明）。在已合入 `main`（`e9af0733`）的 CT684 基础上，确保 `max_steps` 耗尽前置阻断零工具副作用、`req_digest` 条件纳入工具溯源并补齐累计超预算与 DTO 负向单测；三环境全绿（双版 `3.9.6`/`3.13.16` 16 项 + 隔离 A2 **14/14 OK**），实机 DeepSeek 2 轮调用 `echo_governed_module` 回复 `"VERONICA_DEEPSEEK_TOOL_OK"`（`1,045` tokens）且独立 Go Witness 验真 Agent/Module 双快照全绿、零密钥泄漏，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT684 受治理多轮 Agent Tool-Calling 闭环（归一化工具协议 + BP03 Grant / B08 Module 双重门控）](../CT684_GOVERNED_AGENT_TOOL_CALLING_LOOP.md)
`accepted`（阶段 AP00→扩展框架无关 `LlmProviderPort` / `OpenAICompatibleHttpAdapter` 支持归一化 `LlmToolDefinition`/`LlmToolCall` 与 OpenAI/DeepSeek `tool_calls` 协议，并在 `GovernedAgentLlmRunner` 实现受 BP03 Grant 与外部 B08 `GovernedModuleHost` 双重门控的多轮执行循环 `execute_tool_loop`，非正式 Gate 声明）。在已合入 `main`（`7712dae5`）的 CT683 基础上向后兼容扩展 `llm_provider_boundary.py` 与 `governed_agent_runner.py`，实证真实 B08 `echo_governed_module` 准入调用、吊销阻断（`formal-admission-revoked`）、未授权工具前置拦截、`max_steps` 上限保护与环回 OpenAI `tool_calls` 协议，双版 Python `3.9.6` & `3.13.16` 均为 **13 项 OK**，独立首审 **P1=0, P2=0, P3=3**（3 项低风险 P3 转入 CT685 清零）。

[CT683 方向 3 零 P3 封板：关闭 CT682 剩余 2 项 P3 与 Go Witness 运维手册同步](../CT683_DIRECTION3_GO_WITNESS_ZERO_P3_SEAL.md)
`accepted`（阶段 AP00/方向 3→关闭 CT682 剩余 2 项低风险 P3，同步 `docs/DEPLOYMENT_PROTOTYPE.md` 第 9 节并完成方向 1/2/3 全仓零 P3 封板，非正式 Gate 声明）。在已合入 `main`（`3a6b70ad`）的 CT682 基础上，补齐 `tools/witness_go/main.go` 5 子命令包头注释、`tools/witness_go/main_test.go` 内嵌 A2 Docker 报告摘要篡改与 checklist 附着标志失配单元测试，以及 `docs/DEPLOYMENT_PROTOTYPE.md` 零外部依赖 Go Witness 离线验真文档；Go **5/5 PASS** + 双版 Python `3.9.6` & `3.13.16` 跨语言 **2/2 OK** + `verify-reproducible`（`file_count = 471`，`evidence_bundle_digest = sha256:9f5b303f...`）跨版本同摘要，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT682 方向 3 第二片：Go 第二语言独立 Witness 扩展覆盖 C7 审签提交包与三报告移交包（跨 OS + 跨语言复验新加坡 Linux `arm64` 实机证据）](../CT682_GO_WITNESS_GATE_SUBMISSION_AND_HANDOFF.md)
`accepted`（阶段 AP00/方向 3→扩展零外部依赖 `tools/witness_go/` 新增 `verify-gate-submission` 与 `verify-handoff-packet` 子命令，覆盖全部 5 类 Veronica 防篡改契约并实机跨 OS + 跨语言复验新加坡 Linux `arm64` 实机证据，非正式 Gate 声明）。在已合入 `main`（`e292a009`）的 CT681 基础上，完整对齐 Python `verify_handoff_packet`（含 7 项负向成熟度标志）与 `verify_gate_submission_bundle`（含 10 键体、内嵌 8 键 A2 Docker 报告摘要复算、C7/ADL 阻断与附着清单、8 键诚实成熟度），Go **5/5 PASS** + 双版 Python 跨语言 **2/2 OK**，且独立 Go 二进制离线验真新加坡 Linux `arm64` 实机 `handoff_packet.json`（`sha256:21e28b5e...`）与 `veronica_c7_and_lock_gate_submission.json`（`sha256:c2ae9448...`）全绿，独立首审 **P1=0, P2=0, P3=3**（P3-1 已修正，P3-2/P3-3 转入 CT683 封板清零）。

[CT681 方向 3 首个切片：零外部依赖 Go 第二语言独立 Kernel Witness（跨语言审计契约复算与双语言 CI）](../CT681_GO_SECOND_LANGUAGE_KERNEL_WITNESS.md)
`accepted`（阶段 AP00/方向 3→交付零外部依赖纯 Go 标准库独立第二语言 Kernel Witness `tools/witness_go/`，跨语言逐字节复算与离线验真 Python 运行时产出的三类防篡改审计快照并接入 GitHub Actions `go-witness` job，非正式 Gate 声明）。在已合入 `main`（`719eec93`）的 CT680 基础上，实现与 Python `json.dumps(sort_keys=True, separators=(',', ':'), ensure_ascii=False)` 逐字节对齐的显式 UTF-8 规范序列化器，fail-closed 验真 `veronica-governed-agent-audit-snapshot-v1`（精确 8 键 `maturity`）、`veronica-ap00-module-audit-snapshot-v1`（强校验 `pointer_index_sha256` 键存在）与 `veronica-ap00-workorder-audit-snapshot-v1`（精确 17 库名集合与 `owner_digest` 复算），Go **4/4 PASS** + 双版 Python `3.9.6` & `3.13.16` 跨语言测试 **2/2 OK**，独立终审 **`0/0/0`**（全仓零遗留 P3）。

[CT680 消除 `adapters` 导入环、新增 Agent 运维 CLI 与真实 DeepSeek LLM 端到端实跑验真](../CT680_AGENT_CLI_IMPORT_CYCLE_FIX_AND_LIVE_LLM_VERIFY.md)
`accepted`（阶段 AP00/方向 2→采用 PEP 562 惰性导出消除 `adapters`/`tenant_runtime` 隐式导入环，新增 `veronica verify-agent-audit-snapshot` 与 `veronica run-agent-demo` CLI，同步 `docs/DEPLOYMENT_PROTOTYPE.md` 并实机跑通真实 DeepSeek OpenAI 兼容 HTTPS 端点受治理闭环，非正式 Gate 声明）。在已合入 `main`（`4eb7c07f`）的 CT679 基础上，修复双序导入环、补齐双序子进程导入与 CLI 集成测试（双版 17 项全绿 + 隔离 A2 **12/12 OK**），并以临时环境变量实机完成真实 DeepSeek API 端到端受治理轮次（真实回复 `"VERONICA_DEEPSEEK_OK"`、`total_tokens = 24`、剩余预算 `96`、离线 `verify-agent-audit-snapshot` `verified: true`、零密钥泄漏），独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT679 方向 2 零 P3 封板、实机 `uvicorn` + Ed25519 `/agent/*` 验真与全 18 套双版全量回归](../CT679_DIRECTION2_ZERO_P3_SEAL_AND_FULL_REGRESSION.md)
`accepted`（阶段 AP00/方向 2→关闭 CT678 剩余 2 项低风险 P3，补齐实机 `uvicorn` + `httpx` + Ed25519 `/agent/{grants,turns,audit,revoke}` TCP 全链验真并完成全 18 套集成 / 5 套核心双版全量回归零 P3 封板，非正式 Gate 声明）。在已合入 `main`（`a201d959`）的 CT678 基础上，补齐 `governed_agent_runner.py` `res.response_digest` `sha256:<64-hex>` 格式校验、`tenant_runtime.py` `execute_agent_turn` `maturity` 字段统一返回，以及 `bytes` 入参、`usage_max_seq > turn_max_seq` 恢复、符号链接次库初始化清理和实机 `uvicorn` + Ed25519 `/agent/*` 端到端测试；Apple CPython `3.9.6` & `mise` CPython `3.13.16` 均为 5 套核心 **19/19 OK** + 全 18 套集成 **74/74 OK** + `verify-reproducible`（`file_count = 471`，`evidence_bundle_digest = sha256:9f5b303f...`）与 `verify-lock-baseline --require-artifacts --runtime-lock` 跨版本摘要逐字节一致，隔离 A2 `tools/runtime/.venv` **11/11 OK（`1.58s`）**，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT678 多租户 HTTP/ASGI 受治理 Agent LLM 端点接入与 CT677 P3 清零](../CT678_MULTITENANT_AGENT_LLM_ENDPOINTS_AND_P3_CLOSURE.md)
`accepted`（阶段 AP00/方向 2→关闭 CT677 全部 4 项 P3，并将 `GovernedAgentLlmRunner` 接入 `MultiTenantPlatformRuntime` 与 `MultiTenantAsgiAdapter` 暴露 HMAC/Ed25519 受保护多租户 Agent 端点，非正式 Gate 声明）。在已合入 `main`（`f479023d`）的 CT677 基础上，关闭 `governed_agent_runner.py` 全部 4 项 P3，并在 `tenant_runtime.py` 与 `adapters/http_boundary.py` 同步暴露 `POST /v1/tenants/<t>/agent/grants`、`POST /v1/tenants/<t>/agent/grants/<g>/revoke`、`POST /v1/tenants/<t>/agent/turns`（上游失败映射 `502` 并保留失败溯源）、`GET /v1/tenants/<t>/agent/audit` 及 `/metrics` `agent_turns_total`（零 PII），支持 `VERONICA_LLM_BASE_URL`/`VERONICA_LLM_API_KEY` 环境变量构造真实 OpenAI 兼容适配器；三环境（双版 21 项全绿 + 隔离 A2 **9/9 OK**）全绿，独立首审 **P1=0, P2=0, P3=3**（P3-1 已修正，P3-2/P3-3 转入 CT679 封板清零）。

[CT677 受治理 Agent LLM 执行引擎（Grant/预算门控 + 独立三库落盘 + 防篡改审计快照）](../CT677_GOVERNED_AGENT_LLM_EXECUTION_ENGINE.md)
`accepted`（阶段 AP00/方向 2→交付纯 stdlib `GovernedAgentLlmRunner` 与离线 `verify_agent_audit_snapshot`，将 `LlmProviderPort` 接入每租户独立三库 Grant/预算门控、不可变用量账务与防篡改审计快照，非正式 Gate 声明）。在已合入 `main`（`a0bd9dc0`）的 CT676 基础上新增 `src/veronica/governed_agent_runner.py`（3 个独立 WAL+FULL SQLite 库 `bp03_agent_grant.sqlite` / `bp03r1_llm_usage_ledger.sqlite` / `bp01_agent_turn_log.sqlite`，零跨 owner 联合事务，调用前校验租户/主体/Grant 状态/模型白名单/单次上限/剩余预算并阻断上游调用，调用后落盘不可变用量账务与轮次收据，上游 `LlmProviderError` 落盘失败溯源）并接入双版 CI 第 18 套集成测试；双版 Python `3.9.6` & `3.13.16` 均为 **2/2 OK**，独立首审 **P1=0, P2=0, P3=4**（4 项低风险加固 P3 转入 CT678 清零）。

[CT676 框架无关 `LlmProviderPort` 隔离边界与 OpenAI 兼容 HTTP Provider Adapter](../CT676_LLM_PROVIDER_PORT_AND_OPENAI_COMPAT_ADAPTER.md)
`accepted`（阶段 AP00/方向 2→在 `src/veronica/adapters/` 建立零第三方 SDK 对象泄漏的 `LlmProviderPort` 与 OpenAI 兼容 HTTP 适配器，并归一化 `LlmUsageRecord` 对接 BP03R1 账务，非正式 Gate 声明）。在已合入 `main`（`d33b985e`）的 CT675 基础上新增纯 stdlib `src/veronica/adapters/llm_provider_boundary.py`（不可变 `LlmMessage`/`LlmCompletionRequest`/`LlmUsageRecord`/`LlmCompletionResponse`、`LlmProviderPort`、`OpenAICompatibleHttpAdapter` 拒绝非环回明文 HTTP、拒绝 Bearer 重定向、流式 `max_response_bytes` 限流与零 `api_key` 泄漏，以及离线 `DeterministicStubLlmAdapter`）并接入双版 CI 第 17 套集成测试；双版 Python `3.9.6` & `3.13.16` 均为 **3/3 OK**，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT675 正式 C7 `ContractArtifactGate` 与 `ApplicationDependencyLockGate` 独立审签提交包生成器与离线验真器（`veronica build-gate-submission`）](../CT675_C7_AND_LOCK_GATE_SUBMISSION_BUNDLE.md)
`accepted`（阶段 D→密码学绑定 C5/C6、依赖锁基线、A2 三平台候选锁与独立新加坡 Linux `arm64` D2 实机证据为防篡改审签提交包并产出独立审签总清单，非正式 Gate 签发声明）。在已合入 `main`（`0c48fd0c`）的 CT674 基础上新增纯 stdlib `src/veronica/gate_submission_bundle.py`（`build_gate_submission_bundle` / `verify_gate_submission_bundle`）、`veronica build-gate-submission` CLI（支持 `--handoff-packet`、`--a2-docker-report`、`--output` 与全量互斥 `--verify-file`）、[C7_AND_LOCK_GATE_SUBMISSION_CHECKLIST.md](C7_AND_LOCK_GATE_SUBMISSION_CHECKLIST.md) 及双版 CI 第 16 套集成测试；双版 Python `3.9.6` & `3.13.16` 均为 **2/2 OK** 且实跑绑定新加坡 Linux `arm64` 实机证据生成审签包（`submission_bundle_digest = sha256:c2ae9448...`）跨版本摘要逐字节一致并通过离线验真，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT674 独立新加坡 Linux `arm64` 目标环境（D2）全链实机取证与 Ubuntu 24.04 测试守卫修正](../CT674_D2_LINUX_ARM64_EVIDENCE_AND_UBUNTU_GUARD.md)
`accepted`（阶段 D/D2→归档阿里云新加坡独立 Linux `arm64` 主机 `i-t4ndo5zg7owxw6rydi8f` 实机全链取证并修正 Ubuntu 24.04 `HAS_CRYPTOGRAPHY`/`HAS_UVICORN` 测试守卫，非正式 Gate 签发声明）。在已合入 `main`（`82896309`）的 CT673 基础上，在独立外部 `Ubuntu 24.04.5 LTS` / `Linux 6.8.0-151-generic aarch64` / `Docker 29.1.3` 实机通过 5 套核心 **19/19 OK**、全 15 套集成、`verify-reproducible`（`evidence_bundle_digest = sha256:9f5b303f...` 与 macOS 逐字节一致）、`verify-lock-baseline --runtime-lock`（零漂移）、一键 `run-full-handoff`（`handoff_packet_digest = sha256:21e28b5e...` 回传本机 Mac 离线验真 `verified: true`）与 `Dockerfile.a2` 只读非 root `uvicorn 0.56.0` + `cryptography 51.0.1` Ed25519 + `SIGKILL` 恢复验真（`SIGKILL` 前后 `/audit` 与 `/modules/audit` 摘要一致），归档于 `plans/contract_foundation/D2_LINUX_ARM64_TARGET_ENV_EVIDENCE.md` 并同步更新决策包；独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT673 方案 A2 只读容器镜像（`Dockerfile.a2`）、`compose.a2.yaml` 与本机 Docker 实跑 `uvicorn` + Ed25519 验真](../CT673_A2_READONLY_DOCKER_IMAGE_AND_VERIFY.md)
`accepted`（阶段 AP00/方案 A2→新增多阶段 SHA256 验签离线构建的只读非 root 容器镜像 `Dockerfile.a2`、BuildKit 独立 `Dockerfile.a2.dockerignore`、`compose.a2.yaml` 与 `tools/runtime/install_a2_container_wheels.py`，非正式 Gate 声明）。在已合入 `main`（`b1aae755`）的 CT672 基础上交付方案 A2 容器化运维封装（零改动既有 `Dockerfile`/`compose.multitenant.yaml`/根 `.dockerignore`/`pyproject.toml`），在本机 Docker 实机构建并运行 `--read-only --cap-drop=ALL --security-opt=no-new-privileges` 容器实证 `uvicorn 0.56.0` + `cryptography 51.0.1` Ed25519 全链（`/health`、`401`/`200`/`413`、工单 `/audit`、受治理模块 `admit`/`invoke`/`/modules/audit` 离线验真与只读 `/tmp` 阻断，`LIVE_DOCKER_A2_READONLY_ED25519_VERIFIED_OK`）；双版 `test_container_verifier` + `test_handoff_packet` + `test_a2_live_uvicorn_ed25519`（**12/12 OK**）与隔离 A2（**5/5 OK**）全绿，独立终审 **`0/0/0`**（全仓零遗留 P3）。

[CT672 方案 A2 生产运行入口 `veronica serve-asgi` CLI 与 Ed25519 公钥环加载器](../CT672_SERVE_ASGI_CLI_AND_ED25519_KEYRING.md)
`accepted`（阶段 AP00/方案 A2→新增 `veronica serve-asgi` CLI、防符号链接 Ed25519 公钥环加载器与 `SIGTERM` 退出码 `0` 优雅关闭，非正式 Gate 声明）。在已合入 `main`（`2457cb1b`）的 CT671 基础上新增 `load_ed25519_public_keys_file`、`serve_multitenant_asgi`（与 `--require-hmac` 互斥校验、惰性导入 `uvicorn`、接管 `SIGTERM`/`SIGINT` 优雅退出码 `0`）与 `veronica serve-asgi` CLI；裸双版 Python `3.9.6` & `3.13.16` 及隔离 A2 `tools/runtime/.venv`（**4/4 OK `0.97s`**，实机子进程 Ed25519 + `SIGTERM` `0`）三环境全绿，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT671 关闭 CT670 全部 2 项 P3 与方案 A2 零 P3 封板](../CT671_CLOSE_CT670_P3_AND_A2_ZERO_P3_SEAL.md)
`accepted`（阶段 AP00/方案 A2→关闭 CT670 全部 2 项 P3 并实现方案 A2 全仓零遗留 P3 封板，非正式 Gate 声明）。在已合入 `main`（`981f31ec`）的 CT670 基础上，为 `src/veronica/adapters/ed25519_boundary.py` 补齐 `verify_request` 内部大小写不敏感头查找（支持独立小写 `dict` 直接调用），并在 `tests/integration/test_a2_live_uvicorn_ed25519.py` 实机 TCP 链路补齐 `deprecate`/`revoke` 及时间戳超窗、篡改 body、篡改绑定头负向断言；裸双版 Python `3.9.6` & `3.13.16` 及隔离 A2 `tools/runtime/.venv` 三环境全绿，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT670 真实 `Ed25519SignatureAdapter`、`uvicorn` + `httpx` 实机 TCP 集成验真与 CT669 P3 清零](../CT670_ED25519_AND_LIVE_UVICORN_A2_VERIFY.md)
`accepted`（阶段 AP00/方案 A2→关闭 CT669 3 项 P3，新增 `Ed25519SignatureAdapter` 并在隔离 A2 `tools/runtime/.venv` 实机运行真实 `uvicorn` + `httpx` + Ed25519 TCP 全链集成测试，非正式 Gate 声明）。在已合入 `main`（`fb9da8db`）的 CT669 基础上关闭 `tools/runtime/setup_a2.py` 全部 3 项 P3，新增实现 `SignatureVerifierPort` 的 `src/veronica/adapters/ed25519_boundary.py`（惰性导入 `cryptography`、支持多 `key_id` 零停机轮换与时间戳/nonce 防重放，零私有对象泄漏），并将 `tests/integration/test_a2_live_uvicorn_ed25519.py` 接入双版 CI；裸双版 Python `3.9.6` & `3.13.16` 零依赖兼容全绿，隔离 A2 `tools/runtime/.venv` 实机 `uvicorn 0.56.0` + `httpx 0.29.0` + `cryptography 51.0.1` Ed25519 TCP 全链 `1.85s` 全绿；独立首审 **P1=0, P2=0, P3=2**。

[CT669 隔离 A2 离线运行时环境构建器（`tools/runtime/setup_a2.py`）与三平台 SHA256 验签安装实证](../CT669_A2_ISOLATED_RUNTIME_VENV_SETUP.md)
`accepted`（阶段 AP00/方案 A2→新增纯 stdlib 隔离环境构建器 `tools/runtime/setup_a2.py` 与 `.gitignore`，零 pip 解析器按 SHA256 验签安装 13 个锁定 wheel，非正式 Gate 声明）。在已合入 `main`（`ec449070`）的 CT668 基础上实现 `tools/runtime/setup_a2.py`（先验锁再仅从 `https://files.pythonhosted.org/` 校验体积+SHA256 下载，使用 `--without-pip` + 核准 `installer-1.0.1` 离线安装至 `tools/runtime/.venv`，支持 `--verify-only`），本机 `darwin/arm64` + CPython `3.13.16` 实跑全部 **13/13** wheel 安装与 `uvicorn 0.56.0`/`starlette 1.10.0`/`httpx 0.29.0`/`cryptography 51.0.1` Ed25519 冒烟全绿；独立首审 **P1=0, P2=0, P3=3**（3 项低风险 P3 记入 CT670 一并闭环）。

[CT668 CI 接入依赖锁基线与 ASGI 隔离层测试及全 14 套集成 / 5 套核心双版全量回归封板](../CT668_CI_LOCK_BASELINE_AND_FULL_REGRESSION.md)
`accepted`（阶段 D/AP00/方案 A2→CI 双版流水线接入依赖锁基线预检、A2 三平台候选锁与 ASGI 隔离层测试并完成双版全量回归零 P3 封板，非正式 Gate 声明）。在已合入 `main`（`b2eeb867`）的 CT667 基础上更新 `.github/workflows/veronica-ci.yml`，纳入 `tests.integration.test_dependency_lock_verifier`、`tests.integration.test_asgi_adapter` 与 `veronica verify-lock-baseline --runtime-lock tools/runtime/requirements.a2.lock.json`（CI 安全不强制 `--require-artifacts`），并完成 Apple CPython `3.9.6` & CPython `3.13.16` 双版全量回归（5 套核心 **19/19 OK** + 全 14 套集成 **58/58 OK** + `verify-reproducible` `file_count = 467` 跨版本摘要逐字节一致 + `verify-lock-baseline --require-artifacts --runtime-lock` 跨版本摘要逐字节一致）；独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT667 `src/veronica/adapters/` 严格隔离层、签名端口抽象与原生 ASGI 3.0 协议桥接](../CT667_ADAPTERS_ASGI_ISOLATION_SEAM.md)
`accepted`（阶段 AP00/方案 A2→建立 `src/veronica/adapters/` 严格隔离层、签名端口抽象与原生纯 stdlib ASGI 3.0 多租户桥接，非正式 Gate 声明）。在已合入 `main`（`8dbec7b4`）的 CT666 基础上新增 `src/veronica/adapters/{__init__,signature_boundary,http_boundary}.py`，交付不可变归一化 `HttpAdapterRequest`/`HttpAdapterResponse`、`SignatureVerifierPort`/`HmacSignatureAdapter` 与纯 stdlib ASGI 3.0 `MultiTenantAsgiAdapter`（支持 `lifespan`、`413` 流式请求体上限、中途 `http.disconnect` 提前中止及与 `tenant_runtime.py` 完全对齐的 HMAC/跨租户隔离/受治理模块与 `/metrics` 计数，零私有框架对象泄漏）；双版 CPython `3.9.6` & `3.13.16` 均为 **2/2 OK**，独立终审 **`0/0/0`**（全仓零遗留 P3）。

[CT666 方案 A2 拍板登记与三平台完整传递依赖候选锁（`tools/runtime/requirements.a2.lock.json`）及校验器](../CT666_A2_TRIPLATFORM_CANDIDATE_LOCK.md)
`accepted`（阶段 D/AP00 准备→登记仓库所有者 D1=A2 与 D3=三平台全覆盖拍板决定，生成三平台完整传递依赖候选锁并扩展 `veronica verify-lock-baseline --runtime-lock`，非正式 Gate 声明）。在已合入 `main`（`1cc1ad2f`）的 CT665 基础上，同步更新 `C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md` 与 `AP00_APPLICATION_PLANNING.md`，从 PyPI 解析并锁定 CPython `3.13` 下方案 A2 全部 13 个直接+传递包（`uvicorn`/`starlette`/`httpx`/`cryptography` + 9 个传递依赖，零 GPL/LGPL）在 `linux/amd64`、`linux/arm64`、`darwin/arm64` 三平台的精确 wheel SHA256 与体积至 `tools/runtime/requirements.a2.lock.json`（保持 `pyproject.toml: dependencies = []` 与 `lock_status = candidate_locked_pending_gate`），扩展 `verify_runtime_candidate_lock` fail-closed 校验闭包/许可证/平台覆盖/无孤儿包；双版 Python **7/7 OK** + 跨版本摘要逐字节一致（`runtime_lock_summary_digest = sha256:8e2bdcb9...`），独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT665 自动化依赖锁基线预检器与 CLI（`veronica verify-lock-baseline`）](../CT665_DEPENDENCY_LOCK_BASELINE_VERIFIER.md)
`accepted`（阶段 D/AP00 准备→`ApplicationDependencyLockGate` 自动化只读基线预检器与离线防篡改验真 CLI，非正式 Gate 声明）。在已合入 `main`（`46ed0936`）的 CT664 基础上新增纯 stdlib `src/veronica/dependency_lock_verifier.py` 与 `veronica verify-lock-baseline`（支持 `--require-artifacts`、`--output` 与 `--verify-file` 互斥校验），fail-closed 校验 `pyproject.toml` 零未锁定运行时依赖（含 extras 方括号与空条目防护）、`tools/contract/requirements.lock` 架构/许可证/64-hex SHA256、本地锁定制品防符号链接/体积/SHA256 及实时 C5 `manifest_digest` 绑定；双版 CPython `3.9.6` & `3.13.16` 均为 **6/6 OK** 且实机 9/9 制品跨版本 `lock_baseline_digest = sha256:b58dbb40...` 逐字节一致，独立终审 **`0/0/0`**（全仓零遗留 P3）。

[CT664 正式 C7 `ContractArtifactGate` 与 `ApplicationDependencyLockGate` 准备及生产运行栈对比决策包](../CT664_C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md)
`accepted`（阶段 D/AP00 准备→刷新 `AP00_APPLICATION_PLANNING.md` 并编制 `C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md`，非正式 Gate 声明）。在已合入 `main`（`8b8042ba`）的 CT663 基础上，同步刷新 AP00 规划至最新 31/31 全绿（`1,355/1,355`，`manifest_digest = sha256:5f8fe471...`）与现有 `src/veronica/` 15 模块 + `modules/` 2 模块实测基线，完成 A1（零依赖 stdlib）/ A2（最小审计 ASGI + SQLite WAL）/ A3（审计 ASGI + PostgreSQL 多主机）生产运行栈对比（含 `psycopg` LGPL-3.0 vs `asyncpg` Apache-2.0 许可证合规提示、Adapter 边界与退出策略），并汇总正式 C7 3 项显式阻断关闭路径与 `ApplicationDependencyLockGate` 6 项准入前置；独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT663 移交包多租户容器 `module_audit_verified` 密码学强校验与全链复验](../CT663_HANDOFF_MODULE_AUDIT_VERIFIED_BINDING.md)
`accepted`（阶段 D/AP00/Modules→移交证据包密码学绑定补全多租户容器 `/modules/audit` 验真标志强校验，非正式 Gate 声明）。在已合入 `main`（`c0975b78`）的 CT662 基础上于 `src/veronica/container_verifier.py` 显式输出 `module_audit_verified: true`（纳入 `multitenant_container_digest`），并在 `src/veronica/handoff_packet.py` `_validate_multitenant_container_report` 强校验 `module_audit_verified is True`（缺失或 `False` fail-closed 抛 `handoff-mt-container-report-module-audit-not-verified`）且纳入绑定摘要；双版 Python 11/11 与本机 macOS + Docker 一键 `veronica run-full-handoff` 五层三报告全链（`77s`，`handoff_packet_digest = sha256:88494a05...`）全绿，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT662 全 31 包同版本 C5/C6/C7 核准工具链零漂移复验与全 12 套集成 / 5 套核心双版全量回归封板](../CT662_31PKG_C5_C6_C7_REVERIFY_AND_FULL_REGRESSION.md)
`accepted`（阶段 D/AP00/Modules→全 31 包同版本 C5/C6/C7 核准工具链零漂移复验与双版全量回归零 P3 封板，非正式 Gate 声明）。在已合入 `main`（`28b32518`）的 CT661 基础上使用仓库核准锁定工具链 `tools/contract/.venv/bin/python` 复跑全 31 包 `veronica verify-gate-preflight --max-workers 8`（`4m48s`，退出码 `0`，31/31 `passed` / 0 失败 / 0 阻塞，`manifest_digest = sha256:5f8fe471...` 与 `R36_C6_C7_PREFLIGHT_BASELINE.md` 逐字节零漂移），并完成 CPython `3.9.6` & `3.13.16` 双版全量回归（5 套核心 **19/19 OK** + 全 12 套集成 **49/49 OK** + `veronica verify-reproducible` `file_count = 463` 跨版本摘要逐字节一致）；独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT661 受治理模块审计快照离线验真 CLI（`veronica verify-module-audit-snapshot`）与实机 Docker `/modules/audit` 验真](../CT661_MODULE_AUDIT_CLI_AND_DOCKER_VERIFY.md)
`accepted`（阶段 D/AP00/Modules→租户级受治理模块审计快照 CLI 工具化与实机只读 Docker 容器 `SIGKILL` 前后验真，非正式 Gate 声明）。在已合入 `main`（`6ba7c6ce`）的 CT660 基础上新增 `veronica verify-module-audit-snapshot --file` 离线验真 CLI（正向 `0`、篡改 fail-closed 抛 `module-audit-snapshot-digest-tampered`），并在 `src/veronica/container_verifier.py` `verify_multitenant_container` 接入 `_capture_module_audit`，实证真实只读 Docker 容器内 `SIGKILL` 前后 `tenant-alpha`/`tenant-beta` `/modules/audit` 离线验真通过且 `bp02_store_sha256` 与 `module_audit_snapshot_digest` 逐字节一致、跨租户 `403` 隔离，同步 `docs/DEPLOYMENT_PROTOTYPE.md`；双版 Python 17/17 与本机 macOS + Docker 一键 `veronica run-full-handoff` 五层三报告全链（`46s`，`handoff_packet_digest = sha256:112473e0...`）全绿，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT660 租户级受治理模块防篡改审计快照接口（`GET /v1/tenants/<t>/modules/audit`）与离线验真](../CT660_TENANT_MODULE_AUDIT_SNAPSHOT.md)
`accepted`（阶段 AP00/Modules→多租户受治理模块可审计性与防篡改审计快照导出，非正式 Gate 声明）。在已合入 `main`（`f8c8fbb2`）的 CT659 基础上为 `MultiTenantPlatformRuntime` 与 `serve-multitenant` 新增受 `--require-hmac` + 主体头签名绑定保护的只读 `GET /v1/tenants/<tenant_id>/modules/audit` 端点（在 `_get_or_create_module_host` 冷启路径与热路径均前置拦截 `bp02_formal_admission.sqlite` 与 `module_admission_pointers.json` 符号链接防悬空逃逸建库，在每租户 `op_lock` 下原子绑定库/指针 SHA-256 与模块权威状态，产出 `veronica-ap00-module-audit-snapshot-v1`）及离线防篡改验真器 `verify_module_audit_snapshot`；双版 Python 18/18 全绿，独立首审发现并全部关闭 1 P2 + 2 P3，独立终审 **`0/0/0`**（全仓零遗留 P3）。

[CT659 受治理模块全生命周期手册对齐与全 12 套集成 / 5 套核心双版全量回归零 P3 封板](../CT659_DOCS_SYNC_AND_FULL_REGRESSION_SEAL.md)
`accepted`（阶段 D/AP00/Modules→受治理模块全生命周期运维手册同步与双版全量回归 + 实机一键五层全链零 P3 封板，非正式 Gate 声明）。在已合入 `main`（`3dbd4ffc`）的 CT658 基础上同步 `docs/DEPLOYMENT_PROTOTYPE.md` 完整记录 B08 单调生命周期（`admitted -> active -> deprecated -> revoked`）及 5 个多租户受治理模块 HTTP 端点（`GET /modules`、`POST /{admit,invoke,deprecate,revoke}`），完成 CPython `3.9.6` & `3.13.16` 双版全量回归（5 套核心 **19/19 OK** + 全 12 套集成 **48/48 OK** + `veronica verify-reproducible` `file_count = 463` 跨版本摘要逐字节一致）与本机 macOS + Docker 一键 `veronica run-full-handoff` 五层三报告全链（`46s`，`handoff_packet_digest = sha256:635286d4...`）全绿，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT658 受治理模块 `deprecated` 生命周期阶段与优雅下线支持（`POST /v1/tenants/<t>/modules/<m>/deprecate`）](../CT658_GOVERNED_MODULE_DEPRECATION_LIFECYCLE.md)
`accepted`（阶段 AP00/Modules→补齐真实 B08 `FormalAdmissionStore` `active -> deprecated -> revoked` 全单调生命周期阶段，非正式 Gate 声明）。在已合入 `main`（`e002bce6`）的 CT657 基础上新增 `GovernedModuleHost.deprecate_module`（强校验 `current.module_ref == _module_ref` 防指针篡改、在 `FormalAdmissionStore` 提交 `target_state='deprecated'` 并原子落盘指针）与仅限 `POST` 且受 `--require-hmac` + 主体头签名绑定的 `POST /v1/tenants/<tenant_id>/modules/<module_dir>/deprecate` 端点；实证 `unadmitted -> active -> deprecated -> revoked` 全单调状态机、`deprecated` 阻断新依赖准入（`403`）与直接/级联调用（`400`）、允许有序迁移至 `revoked` 并阻断 `revoked -> deprecated` 逆向回退；双版 Python 17/17 全绿，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT657 实机 Docker 多租户容器 `GET /v1/tenants/<t>/modules` 状态核验、部署手册对齐与五层全链复验](../CT657_DOCKER_MODULE_LIST_VERIFY_AND_DOCS.md)
`accepted`（阶段 D/AP00/Modules→实机只读 Docker 多租户容器验真器接入受治理模块只读状态列表端点核验与部署手册对齐，非正式 Gate 声明）。在已合入 `main`（`089f3355`）的 CT656 基础上于 `src/veronica/container_verifier.py` `verify_multitenant_container` 接入 `_assert_module_list_states`，实证真实只读 Docker 容器内 `SIGKILL` 硬杀前后 `GET /v1/tenants/tenant-alpha/modules`（`revoked`/`active`）、`GET /v1/tenants/tenant-beta/modules`（`active`/`active`）与跨租户 `403` 隔离保持一致，同步 `docs/DEPLOYMENT_PROTOTYPE.md`；双版 Python 11/11 与本机 macOS + Docker 一键 `veronica run-full-handoff` 五层三报告全链（`61s`，`handoff_packet_digest = sha256:14dd6a5f...`）全绿，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT656 多租户只读受治理模块状态查询端点（`GET /v1/tenants/<t>/modules`）与并发调用压测](../CT656_MULTITENANT_MODULE_LIST_AND_CONCURRENCY.md)
`accepted`（阶段 AP00/Modules→多租户只读受治理模块状态查询端点与多线程并发安全实证，非正式 Gate 声明）。在已合入 `main`（`7b8d1c20`）的 CT655 基础上新增严格只读 `GovernedModuleHost.list_modules`（拒绝符号链接、`load_manifest` 防篡改校验、BP02 权威状态读取与 `current.module_ref == _module_ref` 强校验）与受 `--require-hmac` + 主体头签名绑定保护的 `GET /v1/tenants/<tenant_id>/modules` 端点；实证未签名/伪造主体头 `401`、跨租户 `403`、双租户不同模块生命周期状态零污染（Tenant A `revoked`/`active` vs Tenant B `active`/`active`）以及 8 线程 `Barrier` 并发混合 `POST /invoke` + `GET /modules` 全部 `200` 收敛同一摘要零竞态；双版 Python 16/16 全绿，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT655 移交包多租户容器 `governed_modules_verified` 强校验、CT654 P3-1 清零与实机全链零 P3 封板](../CT655_HANDOFF_MT_GOVERNED_MODULES_AND_P3_CLOSURE.md)
`accepted`（阶段 D/AP00/Modules→移交证据包强校验多租户容器受治理模块、关闭 CT654 P3-1 并完成实机五层全链复验，非正式 Gate 声明）。在已合入 `main`（`5f7d97f6`）的 CT654 基础上关闭 CT654 P3-1（`docs/DEPLOYMENT_PROTOTYPE.md:3` 顶部诚实成熟度声明补齐 `ModuleAdmissionGate`），并在 `src/veronica/handoff_packet.py` `_validate_multitenant_container_report` 强校验 `governed_modules_verified is True`（缺失或 `False` fail-closed 抛 `handoff-mt-container-report-governed-modules-not-verified`）且纳入 `attached_runtime_evidence['multitenant_container']` 密码学绑定；双版 Python 11/11 与本机 macOS + Docker 一键 `veronica run-full-handoff` 五层三报告全链（`43s`，`handoff_packet_digest = sha256:6c5cf5bf...`）全绿，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT654 无 `.git` 部署包与可复现运行集纳入 `modules/` 及原型部署手册五层对齐](../CT654_DEPLOY_BUNDLE_MODULES_AND_DOCS.md)
`accepted`（阶段 AP00/Modules→无 `.git` 部署包与可复现运行集纳入 `modules/` 防篡改覆盖及原型运维手册五层对齐，非正式 Gate 声明）。在已合入 `main`（`1d2d3d31`）的 CT653 基础上将 `modules` 纳入 `src/veronica/reproducible_check.py` `_REQUIRED_RELATIVE_DIRS`，使 `veronica verify-reproducible` 与 `stage_deployment_bundle`/`verify_deployment_bundle` 自动完整打包并对 `modules/` 全树 SHA-256 防篡改验真（`file_count = 463`、`source_tree_digest = sha256:acdc0b9b...` 跨版本逐字节一致）；补齐 `test_deployment_bundle.py`（`modules/` 存在性与篡改 `deploy-bundle-tree-tampered` 拦截）与 `test_reproducible_no_git.py` 夹具，并同步 `docs/DEPLOYMENT_PROTOTYPE.md` 五层验真与受治理模块 HTTP 运维说明；双版 Python 10/10 + `verify-reproducible` 全绿，独立首审 **P1=0, P2=0, P3=1**。

[CT653 实机 Docker 多租户容器受治理模块隔离/吊销/`SIGKILL` 实证与 `run-full-handoff` 五层全链复验](../CT653_DOCKER_MULTITENANT_GOVERNED_MODULES.md)
`accepted`（阶段 D/AP00/Modules→容器镜像只读打包 `modules/`、实机 Docker 多租户容器接入受治理模块隔离/吊销/`SIGKILL` 校验及一键五层移交链复验，非正式 Gate 声明）。在已合入 `main`（`a25cdea5`）的 CT652 基础上于 `Dockerfile` 新增只读 `COPY modules /app/modules`（并由 `validate_container_packaging_contracts` 与 `test_container_verifier.py` 静态强校验），在 `verify_multitenant_container` 接入真实只读 Docker 容器内多租户受治理双模块（`echo_governed_module` + `audit_summary_module`）准入/调用/跨租户 `403`/吊销联动 `400`/`SIGKILL` 恢复/轮换密钥 `secret_b` 调用与 `/metrics` `module_invocations_total == 1` 零 PII 校验（报告产出 `governed_modules_verified: true`）；本机 macOS + Docker 实跑一键 `veronica run-full-handoff` 五层三报告全链通过（`48s`，`mode = full_cross_os`、`cross_report_observation_digest_matched = true`、`handoff_packet_digest = sha256:d5c347fb...`）；双版 Python 11/11 全绿，独立首审 **P1=0, P2=0, P3=1**（计划文案偏差已于验收同步闭环）。

[CT652 目标环境五层证据链接入受治理多模块生命周期与全量双版回归封板](../CT652_TARGET_ENV_GOVERNED_MODULE_LAYER.md)
`accepted`（阶段 D/AP00/Modules→目标环境证据采集器与移交包升级五层并完成全量双版回归，非正式 Gate 声明）。在已合入 `main`（`761f16f1`）的 CT651 基础上扩展 `verify_module_lifecycle_prototype` 覆盖 `echo_governed_module` + `audit_summary_module` 双模块缺依赖拒准入、有序激活调用、冷启复核与下游吊销联动阻断，并将该受治理多模块生命周期作为第五层接入 `target_env_runner.py`（纳入 `all_checks_passed` 与 `deterministic_evidence_digest`）与 `handoff_packet.py`（`_validate_target_env_report` 强校验并绑定 `governed_module_lifecycle_report_digest`，篡改/缺失 fail-closed 抛 `handoff-target-env-report-governed-module-invalid`）；完成 CPython `3.9.6` 与 `3.13.16` 全量双版回归（5 套核心 **19/19 OK** + 全 12 套集成 **46/46 OK**，跨版本 `module_lifecycle_report_digest = sha256:fb2d86b8...` 逐字节一致），独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT651 多租户 HTTP 运行时集成受治理模块调用端点（`POST /v1/tenants/<t>/modules/<m>/{admit,invoke,revoke}`）](../CT651_MULTITENANT_GOVERNED_MODULE_ENDPOINT.md)
`accepted`（阶段 AP00/Modules→多租户 HTTP 运行时接入 B08 受治理模块生命周期与跨租户隔离实证，非正式 Gate 声明）。在已合入 `main`（`2b43deb0`）的 CT650 基础上将 `GovernedModuleHost` 按租户物理隔离目录（`tenants/<tenant_id>/modules/`，绑定真实 `tenant_identity`）集成至 `MultiTenantPlatformRuntime` 与 `serve-multitenant`，新增仅限 `POST` 且受 `--require-hmac` + 租户/主体头签名绑定的 `/v1/tenants/<t>/modules/<m>/{admit,invoke,revoke}` 端点、每租户串行化操作锁与持久化单调逻辑时钟（损坏 fail-closed 返回 HTTP `500`）及零 PII `module_invocations_total` 指标；实证 `GET` 拒收 `404`、未签名/伪造主体头 `401`、跨租户 `403`、缺失模块 `404`、未准入/缺依赖 `403`、吊销 `echo_governed_module` 仅阻断 Tenant A（`formal-admission-revoked` / `formal-lifecycle-state-blocked` `400`）而 Tenant B 全程不受影响（`200`）及冷启恢复；双版 Python 15/15 全绿，独立首审发现并全部关闭 1 P1 + 2 P2 + 2 P3，独立终审 **`0/0/0`**（全仓零遗留 P3）。

[CT650 多模块依赖闭包与激活集吊销联动阻断实证（`modules/audit_summary_module/`）及 CT649 P3 清零](../CT650_MULTI_MODULE_DEPENDENCY_CLOSURE.md)
`accepted`（阶段 AP00/Modules→多模块 B08 激活集依赖闭包实证与低风险 P3 清零，非正式 Gate 声明）。在已合入 `main`（`945e0355`）的 CT649 基础上关闭 CT649 全部 2 项 P3（`load_manifest` 强校验去重合法 `dependency_ids` 与禁止自依赖、`admit_and_activate` 按 BP02 权威记录校验依赖处于 `active` 态并写入真实 `dependency_refs`、`revoke_module` 强校验 `current.module_ref == _module_ref` 防止指针篡改跨模块误吊销），新增第二个受治理原型模块 `modules/audit_summary_module/`（声明依赖 `echo-governed-module`），在 `invoke_module` 通过 BFS 传递闭包收集全部依赖权威记录并整体送入 B08 `verify_formal_activation_set_consumption` 实证吊销 `echo-governed-module` 后 `audit-summary-module` 立即 fail-closed 阻断；双版 Python 7/7 全绿，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT649 `modules/` 首个受治理可插拔业务模块原型（`echo_governed_module`）与 B08 `FormalAdmissionStore` 生命周期闭环](../CT649_FIRST_GOVERNED_MODULE_PROTOTYPE.md)
`accepted`（阶段 AP00/Modules→首个受治理可插拔模块原型与真实 B08 准入/激活/吊销闭环，非正式 Gate 声明）。在已合入 `main`（`f2cdd8d4`）的 CT648 基础上按根 `AGENTS.md` 建立顶层 `modules/` 生命周期资产与首个零外部依赖确定性原型模块 `modules/echo_governed_module/`（带 `manifest_digest` 与 `entrypoint_sha256` 完整性绑定），交付 `src/veronica/module_host.py`（直接消费真实 r36 B08 `FormalAdmissionStore` 独立 SQLite 库 `bp02_formal_admission.sqlite`、`LocalHmacTrustRuntime` `frame_scope()` 及全部三项 B08 零 writer 消费守卫）与 `veronica verify-module-lifecycle` CLI 并接入双版 CI；实证未准入阻断、准入激活调用、冷启恢复一致、吊销即阻断及 manifest/entrypoint 篡改与符号链接 fail-closed；双版 Python 6/6 全绿（跨版本 `module_lifecycle_report_digest = sha256:63658902...` 逐字节一致），独立首审 **P1=0, P2=0, P3=2**。

[CT648 CT647 P3-1 清零、全 11 套双版全量回归与一键移交链最终零 P3 封板](../CT648_P3_CLOSURE_AND_FINAL_ZERO_P3_SEAL.md)
`accepted`（阶段 D/AP00→低风险 P3 全量清零、双版全量回归与实机一键移交链最终封板，非正式 Gate 声明）。在已合入 `main`（`40830697`）的 CT647 基础上关闭唯一遗留 P3-1（`container_verifier.py` `/metrics` 零 PII 校验改为遍历全部 `specs` 租户/主体/工单标识），并完成 CPython `3.9.6` 与 `3.13.16` 双版全量回归（5 套核心 **19/19 OK** + 全 11 套集成 **42/42 OK**，跨版本摘要逐字节一致）与本机 macOS + Docker `29.9.2` 一键 `veronica run-full-handoff` 实跑全绿（`51s`，`handoff_packet_digest = sha256:4f5be53c...`）；独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT647 多租户 Docker 容器内 3 阶段零停机 HMAC 双密钥滚动轮换实证与 CT646 P3 清零](../CT647_DOCKER_MULTITENANT_ROTATION_AND_P3_CLOSURE.md)
`accepted`（阶段 AP00→容器编排层零停机密钥滚动轮换实证与低风险 P3 清零，非正式 Gate 声明）。在已合入 `main`（`b18c29e2`）的 CT646 基础上关闭 CT646 全部 2 项 P3（`run_full_handoff_pipeline` 回读磁盘 `handoff_packet.json` 验真、`test_handoff_packet.py` 补齐悬空符号链接与非目录 `work_dir` fail-closed 单测）；在 `verify_multitenant_container` 新增 Step 5 容器编排层实时 3 阶段零停机 HMAC 双密钥滚动轮换（重叠双键 `200` + 重放 `401` + 切主旧键吊销 `401`）与 `/metrics` 零 PII 校验，本机 Docker `29.9.2` 18 秒实跑全绿；双版 Python 11/11 全绿，独立首审 **P1=0, P2=0, P3=1**。

[CT646 端到端移交包一键采集 CLI（`veronica run-full-handoff`）、实机跨 OS 全链验证与 CT645 P3 清零](../CT646_RUN_FULL_HANDOFF_CLI_AND_P3_CLOSURE.md)
`accepted`（阶段 D/AP00→正式 Gate 移交证据一键流水线化与低风险 P3 清零，非正式 Gate 声明）。在已合入 `main`（`5f051c17`）的 CT645 基础上关闭 CT645 全部 2 项 P3（`_RoleMetrics` 改为实时落盘库数回调、`test_multiprocess_topology.py` 补齐后端 `bp03` 未签名 `401`/健康与降级 `latency_ms >= 0`/全部 5 项负向成熟度标志）；新增 `run_full_handoff_pipeline` 与 `veronica run-full-handoff` CLI（严格 `work_dir` 隔离校验、一键串联 `verify-target-env` + 实时 5 容器 + 实时多租户容器 → 三报告绑定 `build-handoff-packet` → `verify_handoff_packet`，支持 `--skip-docker`），本机 macOS + Docker `29.9.2` 一键实跑全绿（`mode = full_cross_os`、`cross_report_observation_digest_matched = true`、`handoff_packet_digest = sha256:9c942a41...`）；双版 Python 14/14 全绿，独立首审 **P1=0, P2=0, P3=2**。

[CT645 5 进程拓扑各角色 `/metrics` 与 `gateway` 聚合降级观测（`GET /v1/topology/metrics`）](../CT645_MULTIPROCESS_TOPOLOGY_METRICS.md)
`accepted`（阶段 AP00→多进程拓扑可观测性与单角色故障降级透明暴露，非正式 Gate 声明）。在已合入 `main`（`233613b0`）的 CT644 基础上为 5 进程按 owner 物理分库拓扑新增线程安全 `_RoleMetrics`、各角色 HMAC 保护只读 `GET /metrics` 与 `gateway` 聚合 `GET /v1/topology/metrics`（逐一签名探测 4 后端并测算 `latency_ms`，全部健康返回 HTTP `200` / `status: ok`，单角色 `SIGKILL` 后返回 HTTP `503` / `status: degraded` 并显式列出 `degraded_roles` 与 `healthy_roles`）；双版 Python 10/10 全绿，独立首审 **P1=0, P2=0, P3=2**。

[CT644 多租户只读结构化运维指标接口（`GET /metrics`）与零跨租户 PII 泄漏双版验真](../CT644_MULTITENANT_METRICS_ENDPOINT.md)
`accepted`（阶段 AP00→多租户运行时可观测性与零敏感信息泄漏运维指标，非正式 Gate 声明）。在已合入 `main`（`595ca041`）的 CT643 基础上为 `MultiTenantPlatformRuntime` 与 `serve-multitenant` 新增只读 `runtime_counts()`、线程安全 `_MultiTenantMetrics` 计数器与 `GET /metrics` 端点（`--require-hmac` 下以 `bind_caller_headers=False` 强制 HMAC-SHA256 验签与防重放 `401`，不暴露任何租户/主体/工单 PII，嵌入诚实成熟度标志）；双版 Python 11/11 全绿，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT643 CT642 P3-1 清零、全 11 套集成 / C4–C6 核心双版全量回归与跨 OS 三报告实跑链复验](../CT643_P3_CLOSURE_FULL_REGRESSION_AND_LIVE_CHAIN.md)
`accepted`（阶段 AP00→低风险 P3 清零、双版全量回归与跨 OS 三报告移交链复验，非正式 Gate 声明）。在已合入 `main`（`6a54068b`）的 CT642 基础上关闭唯一遗留 P3-1（`test_multitenant_runtime.py` 补齐磁盘缺失 `.sqlite` 返回 HTTP `500` `workorder-store-set-invalid` 及篡改快照文件经 `veronica verify-audit-snapshot --file` 抛出 `audit-snapshot-digest-tampered`），并完成 CPython `3.9.6` 与 `3.13.16` 双版全量回归（5 套核心 **19/19 OK** + 全 11 套集成 **39/39 OK**，跨版本摘要逐字节一致）与本机 macOS + Docker `29.9.2` 三报告完整移交链复验（`43s`，`handoff_packet_digest = sha256:311eaf6a...`）；独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT642 工单审计快照原子锁与精确 17 库校验硬化、`veronica verify-audit-snapshot` CLI 与实时容器 `/audit` 验真](../CT642_AUDIT_SNAPSHOT_HARDENING_CLI_AND_CONTAINER.md)
`accepted`（阶段 AP00→工单审计快照并发一致性硬化、离线验真 CLI 与实机容器端到端接入，非正式 Gate 声明）。在已合入 `main`（`96b1934f`）的 CT641 基础上关闭 CT641 全部 2 项 P3（`get_audit_snapshot` 以 `rt._lock` `RLock` 原子包裹元数据复核/B18 派生/17 库哈希并校验精确 `FirstLoopPlatformRuntime.STORE_FILES` 集合与 `principal_id` 一致性，`verify_audit_snapshot` 强化精确 17 库集合/`type(original_parents_open) is int`/`owner_digest` 复算，单测补齐 `8600.0`/换库名/伪造归属摘要与符号链接 HTTP `500`）；新增 `veronica verify-audit-snapshot --file` CLI，并在 `verify_multitenant_container` 接入 `SIGKILL` 前后 `/audit` 快照验真及跨租户 `/audit` `403`（本机 Docker `29.9.2` 11 秒实跑全绿）；双版 Python 16/16 全绿，独立首审 **P1=0, P2=0, P3=1**。

[CT641 多租户工单级防篡改审计快照接口（`GET /v1/tenants/<t>/workorders/<w>/audit`）与离线验真](../CT641_WORKORDER_AUDIT_SNAPSHOT_ENDPOINT.md)
`accepted`（阶段 AP00→多租户运行时可审计性与防篡改快照导出，非正式 Gate 声明）。在已合入 `main`（`a8ddd423`）的 CT640 基础上为 `MultiTenantPlatformRuntime` 与 `serve-multitenant` 新增只读工单级防篡改审计快照接口 `GET /v1/tenants/<tenant_id>/workorders/<wo_id>/audit`（受 `--require-hmac` 与主体头绑定保护，逐库计算 17 个独立 SQLite 权威库 SHA256 并拒绝符号链接、绑定 `owner_digest` 与 B18 `observation_digest` 产出 canonical `audit_snapshot_digest`）与离线防篡改验真函数 `verify_audit_snapshot`；实证重复读确定性、未签名/伪造主体头 `401`、跨租户/跨主体 `403`、缺失工单 `404` 与离线篡改/伪造成熟度 fail-closed；双版 Python 10/10 全绿，独立首审 **P1=0, P2=0, P3=2**。

[CT640 CT639 P3-1 清零与全 31 包同版本 C5/C6/C7 零漂移核准工具链复验](../CT640_P3_CLOSURE_AND_C6_C7_REVERIFY.md)
`accepted`（阶段 D/AP00→低风险 P3 清零与全 31 包同版本 C5/C6/C7 核准工具链零漂移复验，非正式 Gate 声明）。在已合入 `main`（`54945ec2`）的 CT639 基础上关闭唯一遗留 P3-1（`test_handoff_packet.py` 补齐 `--verify-file` + `--multitenant-container-report` CLI 互斥及 `sigkill`/`auth_and_isolation`/`maturity`/`2.0`/`True` 共 7 项细粒度负向 `subTest`），并使用仓库核准锁定工具链 `tools/contract/.venv/bin/python` 复跑全部 **31 个 `r36_canonical` 包** `veronica verify-gate-preflight --max-workers 8`（`4m16s`，退出码 `0`，31/31 `passed` / 0 失败 / 0 阻塞，`manifest_digest = sha256:5f8fe471...` 与 `R36_C6_C7_PREFLIGHT_BASELINE.md` 逐字节零漂移）；双版 Python 10/10 全绿，独立首审 **`0/0/0`**（全仓零遗留 P3）。

[CT639 移交证据包多租户容器实跑绑定（`--multitenant-container-report`）、三报告跨 OS 实跑链与 CT638 P3 清零](../CT639_HANDOFF_MT_CONTAINER_BINDING_AND_P3_CLOSURE.md)
`accepted`（阶段 D/AP00→移交包三报告密码学绑定、CI 全链路升级与低风险 P3 清零，非正式 Gate 声明）。在已合入 `main`（`c05cc6b9`）的 CT638 基础上关闭 CT638 全部 2 项 P3（`verify_multitenant_container` 增加前置 `docker compose version` 预检及 `up` 带 `stderr` 诊断，`test_container_verifier.py` 补齐全部 5 项负向成熟度标志与 `8600`/`not_executed` 对称断言）；在 `handoff_packet.py` 静态证据区纳入 `multitenant_container_contracts` 并新增 `_validate_multitenant_container_report` 与 CLI `--multitenant-container-report`（与 `--verify-file` 互斥），将三报告绑定全链路接入 `.github/workflows/veronica-ci.yml` `container-stack` 任务；本机 macOS + Docker `29.9.2` 37 秒端到端实跑三报告全链路通过（`cross_report_observation_digest_matched = True`，`multitenant_total_sqlite_stores = 68`，`handoff_packet_digest = sha256:7aedcbb1...`）；双版 Python 10/10 全绿，独立首审 **P1=0, P2=0, P3=1**。

[CT638 多租户只读容器化编排模板（`compose.multitenant.yaml`）与实时 Docker 容器验真（`veronica verify-multitenant-container`）](../CT638_MULTITENANT_CONTAINER_STACK.md)
`accepted`（阶段 AP00→多租户只读容器化编排与实机 Docker 隔离/恢复实证，非正式 Gate 声明）。在已合入 `main`（`9de7ae4c`）的 CT637 基础上新增非 root `read_only: true` 多租户容器编排模板 `compose.multitenant.yaml`（复用根 `Dockerfile` 零漂移）、静态契约校验 `validate_multitenant_container_contracts`、实机 Docker 验真器 `verify_multitenant_container` 与 `veronica verify-multitenant-container` CLI 并接入双版单测与 `container-stack` CI；在本机 Docker `29.9.2` 12 秒实跑通过（强制 HMAC、伪造 `X-Veronica-Principal-Id` `401`、跨租户 `403`、`SIGKILL` 冷启全量恢复与 `/tmp/ro_probe.txt` 只读根文件系统强校验全绿，`multitenant_container_digest = sha256:b5f197f1...`）；双版 Python 10/10 全绿，独立首审 **P1=0, P2=0, P3=2**。

[CT637 CT636 P3 全量清零与全 11 套集成套件 / C4–C6 核心双版全量回归](../CT637_P3_CLOSURE_AND_FULL_11_SUITE_REGRESSION.md)
`accepted`（阶段 AP00→低风险 P3 清零与全量集成/核心契约双版回归基线固化，非正式 Gate 声明）。在已合入 `main`（`04589e2c`）的 CT636 基础上关闭 CT636 全部 2 项 P3（`verify_multitenant_fault_isolation` 与单测增加 `sigkill_rc == -int(signal.SIGKILL)` 显式断言、更新 `WorkOrderMetadataCorruptedError` docstring 覆盖冷启 SQLite 存储完整性错误），并完成 CPython `3.9.6` 与 `3.13.16` 双版全量回归：5 套 C4/C5/C6 核心单测 **19/19 OK**、全部 11 套 `tests/integration/test_*.py` **37/37 OK**、无 `.git` `veronica verify-reproducible` 跨版本 `source_tree_digest`/`evidence_bundle_digest`/`manifest_digest`/`observation_digest` 逐字节一致；独立首审 **`0/0/0`**（全仓无遗留 P3）。

[CT636 多租户 `SIGKILL` 崩溃恢复与单租户落盘篡改爆炸半径隔离实证（`verify-multitenant-fault-isolation`）及 CT635 P3 清零](../CT636_MULTITENANT_FAULT_ISOLATION_AND_P3_CLOSURE.md)
`accepted`（阶段 AP00→多租户故障注入、爆炸半径隔离实证与低风险 P3 清零，非正式 Gate 声明）。在已合入 `main`（`e25fb0f7`）的 CT635 基础上关闭 CT635 全部 2 项 P3（`verify_multitenant_secret_rotation` Phase 1 增加跨租户摘要互异断言、`test_multitenant_runtime.py` 增加宿主环境变量注入 `VERONICA_INTERSERVICE_PREVIOUS_SECRET` 防泄漏回归）；修复 `MultiTenantPlatformRuntime._get_or_create_runtime` 既有工单冷启损坏 SQLite 包裹为 `WorkOrderMetadataCorruptedError` 正确返回 HTTP `500`；新增 `verify_multitenant_fault_isolation` 与 `veronica verify-multitenant-fault-isolation` CLI，实证强制 HMAC 下 `SIGKILL`（`-9`）冷启全量恢复、以及篡改 Tenant A `bp01_execution.sqlite` 后 Tenant A fail-closed HTTP `500`（含 `execution-record-content`）而 Tenant B 仍返回 HTTP `200` 且摘要逐字节一致的物理爆炸半径隔离；双版 Python 9/9 全绿，独立首审 **P1=0, P2=0, P3=2**。

[CT635 多租户强制 HMAC 双密钥零停机滚动轮换实证（`verify-multitenant-rotation`）与 CT634 P3 全量清零](../CT635_MULTITENANT_HMAC_ROTATION_AND_P3_CLOSURE.md)
`accepted`（阶段 AP00→多租户零停机密钥轮换安全实证与低风险 P3 清零，非正式 Gate 声明）。在已合入 `main`（`1afc8d1b`）的 CT634 基础上关闭 CT634 全部 2 项 P3（`handoff_packet.py` `_validate_target_env_report` 对 `total_sqlite_stores == 68` 与 `work_orders_verified == 4` 改用严格 `type(...) is int` 校验，`test_handoff_packet.py` 补齐 9 项细粒度负例 `subTest`）；新增 `verify_multitenant_secret_rotation` 与 `veronica verify-multitenant-rotation` CLI，通过真实 `serve-multitenant --require-hmac` 子进程实证三阶段零停机双密钥滚动轮换（Phase 1 单密钥 A + 未签名/主体头篡改 `401` + 跨租户 `403`；Phase 2 主 B + 前置 A 双密钥重叠 + 重放 `401` + B 下伪造主体头 `401`；Phase 3 切主 B + 摘要一致 + 旧密钥 A 吊销 `401`；34 独立 SQLite 库与三阶段 `SIGTERM` `[0, 0, 0]`）；双版 Python 11/11 全绿，独立首审 **P1=0, P2=0, P3=2**。

[CT634 移交包四层多租户证据链绑定、实跑跨 OS 复验与 CT633 P3 清零](../CT634_HANDOFF_4LAYER_MULTITENANT_BINDING_AND_P3_CLOSURE.md)
`accepted`（阶段 D/AP00→移交包四层多租户隔离证据绑定、跨 OS 实跑复验与低风险 P3 清零，非正式 Gate 声明）。在已合入 `main`（`e0181d97`）的 CT633 基础上关闭 CT633 全部 2 项 P3（`target_env_runner.py` 顶部 docstring 同步 4 层说明、`test_multitenant_runtime.py` 补齐 `/steps/step2` 缺调用方头且非法布尔参数优先返回 `401` 而非 `400` 单测）；升级 `src/veronica/handoff_packet.py` `_validate_target_env_report` 强校验并绑定第四层 `multitenant_isolation`（`verified is True`、`total_sqlite_stores == 68`、`cold_restart_recovery_verified is True`），在本机真实 macOS + Docker `29.9.2` 5 容器端到端复跑完整四层跨 OS 移交链（`36s`，`cross_report_observation_digest_matched = true`，`multitenant_work_orders_verified = 4`，`multitenant_total_sqlite_stores = 68`，`handoff_packet_digest = sha256:f9b69875...`）；双版 Python 10/10 全绿，独立首审 **P1=0, P2=0, P3=2**。

[CT633 多租户 HMAC 主体头防篡改绑定、一体化目标环境多租户接入与 CT632 P3 清零](../CT633_HMAC_PRINCIPAL_BINDING_AND_TARGET_ENV_MT.md)
`accepted`（阶段 AP00→多租户 HMAC 主体绑定防篡改硬化、目标环境证据采集器集成多租户层与 CT632 P3 清零，非正式 Gate 声明）。在已合入 `main`（`eb7ec3f4`）的 CT632 基础上关闭 CT632 全部 2 项 P3：`multi_process_topology.py` 为 `_canonical_sig_input`/`sign_interservice_headers`/`InterserviceAuthVerifier.verify` 增加向后兼容 `extra_signed_headers`（默认 `()`），`tenant_runtime.py` 将 `('X-Veronica-Tenant-Id', 'X-Veronica-Principal-Id')` 纳入 `--require-hmac` 签名覆盖（篡改主体头直接 `401`）并将 `steps` 路由调整为先验调用方头再验布尔标志，`DEPLOYMENT_PROTOTYPE.md` 补全 `VERONICA_INTERSERVICE_SECRET` 前置导出；同时将 `verify_multitenant_isolation`（68 独立 SQLite 库）集成进 `target_env_runner.py`，使 `veronica verify-target-env` 升级为四层合一确定性验收包；双版 Python 14/14 全绿，独立首审 **P1=0, P2=0, P3=2**。

[CT632 多租户动态服务分步生命周期、HMAC-SHA256 强制验签模式与 CT631 P3 全量清零](../CT632_MULTITENANT_HMAC_STEPS_AND_P3_CLOSURE.md)
`accepted`（阶段 AP00→多租户运行时安全鉴权、分步交错隔离与低风险 P3 清零，非正式 Gate 声明）。在已合入 `main`（`b8cbe07c`）的 CT631 基础上关闭 CT631 全部 3 项 P3（`_discover_existing()` 与元数据读取拒绝符号链接、新增 `WorkOrderMetadataCorruptedError` 映射 HTTP `500`、`verify_multitenant_isolation` 清理改用 `except BaseException:`）；为 `MultiTenantPlatformRuntime` 与 `veronica serve-multitenant` 新增分步工单生命周期接口（`POST /v1/tenants/<tenant_id>/workorders/<wo_id>/steps/<step>`）与 `--require-hmac` 强制双密钥 HMAC-SHA256 验签模式，实证 Tenant A `step6-7` 取消/收敛与 Tenant B `step2->step8` 活跃执行交错互不干扰、跨租户 `403`、未签名/重放 `401`；双版 Python 7/7 全绿，独立首审 **P1=0, P2=0, P3=2**。

[CT631 参数化多租户 / 多工单动态运行时（`MultiTenantPlatformRuntime`）与跨租户并发隔离/冷启恢复实证](../CT631_MULTITENANT_DYNAMIC_RUNTIME.md)
`accepted`（阶段 AP00→多租户/多工单真实参数化运行时演进，非正式 Gate 声明）。在已合入 `main`（`c12a3f08`）的 CT630 基础上扩展 `FirstLoopPlatformRuntime` 支持向后兼容的参数化 `(tenant_identity, principal_identity, work_order_identity)`，交付零未锁第三方依赖的 `src/veronica/tenant_runtime.py` 与 `veronica serve-multitenant`/`verify-multitenant` CLI 并接入双版 CI：每工单物理分目录独立维护 17 个 SQLite 权威库与原子防篡改 `workorder_owner.json`，实证 2 租户 × 2 工单 `Barrier` 并发交错执行（68 独立 SQLite 库、4 个独立 `observation_digest`）、缺头 `401`、跨租户/跨主体 `403`、非法标识 `400`、元数据篡改 fail-closed 与 `SIGTERM` 冷启全量摘要一致恢复；双版 Python 9/9 全绿，独立首审 **P1=0, P2=0, P3=3**。

[CT630 顶层文档导航修正（`README.md` r36 链接对齐）、CT629 P3-2 清零与全 10 套集成测试双版回归](../CT630_DOCS_NAV_ALIGNMENT_P3_AND_FULL_REGRESSION.md)
`accepted`（阶段 AP00→文档导航卫生、低风险 P3 清零与全量集成套件双版回归，非正式 Gate 声明）。在已合入 `main`（`19f06b89`）的 CT629 基础上修正根 `README.md` 过期 `r34` 链接为 `r36` 并补齐 `R36_C6_C7_PREFLIGHT_BASELINE.md` 与 `DEPLOYMENT_PROTOTYPE.md` 导航、补齐 `docs/README.md` 索引行，关闭 CT629 P3-2（`cur.rowcount == 1` 显式断言与非空 `tamper_dir` 负例测试），并完成全部 10 套 `tests/integration/test_*.py` 的 CPython `3.9.6` 与 `3.13.16` 双版全量回归（**32/32 OK**，跨版本 `manifest_digest`/`source_tree_digest`/`observation_digest` 逐字节一致）；独立首审 **`0/0/0`**。

[CT629 5 进程按 Owner 分库落盘篡改 Fail-Closed 实证、`veronica verify-burst` CLI 与 CT628 P3 清零](../CT629_MULTIPROCESS_DISK_TAMPER_AND_BURST_CLI.md)
`accepted`（阶段 AP00→多进程持久化完整性防篡改实证、并发压测 CLI 与低风险 P3 清零，非正式 Gate 声明）。在已合入 `main`（`e25f540c`）的 CT628 基础上关闭 CT628 全部 2 项 P3（清理未使用导入、补齐 `verify_multiprocess_concurrent_burst` 越界并发与非空目录负例断言、补全 `DEPLOYMENT_PROTOTYPE.md` `PYTHONPATH` 前缀）；新增 `veronica verify-burst` CLI，并新增 `verify_multiprocess_disk_tamper_fail_closed` 实证直接篡改 `bp01/bp01_execution.sqlite` 后 `bp01` 在冷启验真阶段即以非零退出码及 `execution-record-content` 拒绝启动、其余 4 角色保持存活、`gateway` 路由 fail-closed 返回非 `200`；双版 Python 9/9 全绿，独立首审 **P1=0, P2=0, P3=2**。

[CT628 5 进程拓扑 16 并发签名爆发压测、`veronica verify-secret-rotation` CLI 与 CT627 P3 清零](../CT628_MULTIPROCESS_16THREAD_BURST_AND_ROTATION_CLI.md)
`accepted`（阶段 AP00→多进程拓扑高并发可靠性实证、零停机轮换 CLI 与低风险 P3 清零，非正式 Gate 声明）。在已合入 `main`（`1afa4c4c`）的 CT627 基础上关闭 CT627 全部 2 项 P3（`container_verifier.py` 清理宿主 `VERONICA_INTERSERVICE_PREVIOUS_SECRET` 并同步全 5 容器 docstring、`DEPLOYMENT_PROTOTYPE.md` 同步全 5/5 容器注释）；新增 `veronica verify-secret-rotation` CLI，并新增 `verify_multiprocess_concurrent_burst` 在 5 进程物理分库拓扑上实证 16 线程 `Barrier` 并发签名 HTTP 爆发（16/16 HTTP `200`、零 `500`/连接重置、16 路收敛同一 `observation_digest`、17 库隔离与 5 进程 `SIGTERM` 退出码 `0`）；双版 Python 10/10 全绿，独立首审 **P1=0, P2=0, P3=2**。

[CT627 5 进程实时零停机密钥滚动轮换实证、全 5/5 容器 `SIGKILL` 恢复与 CT626 P3 清零](../CT627_LIVE_SECRET_ROTATION_AND_5_CONTAINER_SIGKILL.md)
`accepted`（阶段 AP00→跨进程零停机密钥滚动轮换端到端实证、全 5/5 容器故障恢复与低风险 P3 清零，非正式 Gate 声明）。在已合入 `main`（`09de2e76`）的 CT626 基础上关闭 CT626 全部 2 项 P3（`verify_multiprocess_topology` 清理宿主 `VERONICA_INTERSERVICE_PREVIOUS_SECRET` 环境变量、`DEPLOYMENT_PROTOTYPE.md` 明确先 4 后端后 `gateway` 的滚动重启顺序）；新增 `verify_live_secret_rotation_multiprocess` 实测 5 进程完整 4 阶段零停机密钥滚动轮换与旧密钥吊销 `401`；并将 `container_verifier.py` 实时 5 容器硬杀恢复扩展覆盖 `gateway` 容器（全 5/5 容器 `bp01`/`bp03`/`bp02`/`bp04`/`gateway` 实跑全绿，耗时 `31s`）；双版 Python 9/9 全绿，独立首审 **P1=0, P2=0, P3=2**。

[CT626 跨进程 HMAC 双密钥零停机轮换、`gateway` `SIGKILL` 全 5 进程恢复与 CT625 P3 清零](../CT626_HMAC_SECRET_ROTATION_AND_P3_CLOSURE.md)
`accepted`（阶段 AP00→跨进程安全运维零停机密钥轮换、全 5 进程故障恢复与低风险 P3 清零，非正式 Gate 声明）。在已合入 `main`（`bc44973d`）的 CT625 基础上关闭 CT625 全部 2 项 P3（`handoff_packet.py` `_HEX64_RE` 使用 `\Z` 锚点拒收末尾 `\n`、Python 3.9/3.10 兜底拆分为独立 `[table]` 与 `[[array]]` 表头严格拒收 `[[project]]`）；为 `InterserviceAuthVerifier` 与 `serve_role` 增加 `VERONICA_INTERSERVICE_PREVIOUS_SECRET` 零停机双密钥轮换（全键恒定时间 `hmac.compare_digest`、共享 `±60s` 与 nonce 防重放缓存，并透传至 `compose.yaml` 全部 5 服务），同时将 `verify_multiprocess_topology` 硬杀恢复扩展覆盖 `gateway`（达成全 5/5 进程 `bp01`/`bp03`/`bp02`/`bp04`/`gateway` 逐一 `SIGKILL` 恢复）；双版 Python 11/11 全绿，独立首审 **P1=0, P2=0, P3=2**。

[CT625 跨 OS 实跑移交证据链全链路实证（macOS + Docker 5 容器）、CI 端到端闭环与 CT624 P3 清零](../CT625_LIVE_HANDOFF_CHAIN_CI_AND_P3_CLOSURE.md)
`accepted`（阶段 D/AP00→跨 OS 实跑移交包端到端实证、CI 闭环与低风险 P3 清零，非正式 Gate 声明）。在已合入 `main`（`ed5f7f4a`）的 CT624 基础上关闭 CT624 全部 2 项 P3（Python 3.9/3.10 TOML 兜底支持 `[[...]]` 数组表头切节、挂载报告 `observation_digest` 严格 64-hex 校验及 `original_parents_open == 8600` / `r36_49_formal_status == 'not_executed'` 断言）；将完整实跑链（`verify-target-env` + `verify-container-stack` → `build-handoff-packet` → `--verify-file`）接入 `.github/workflows/veronica-ci.yml` `container-stack` CI，并在本机真实 macOS + Docker `29.9.2` 5 容器端到端实跑通过（`45s`，`cross_report_observation_digest_matched = true`，跨 OS `observation_digest = sha256:8839bd60...`，`handoff_packet_digest = sha256:571d5810...`）；双版 Python 7/7 全绿，独立首审 **P1=0, P2=0, P3=2**。

[CT624 移交证据包实跑证据链绑定（`--target-env-report`/`--container-stack-report` 跨 OS 摘要防伪对账）与 CT623 P3 全量清零](../CT624_HANDOFF_EVIDENCE_BINDING_AND_P3_CLOSURE.md)
`accepted`（阶段 D/AP00→正式 Gate 移交证据包实跑证据密码学链式绑定与 CT623 P3 全量清零，非正式 Gate 声明）。在已合入 `main`（`34fcdb45`）的 CT623 基础上关闭 CT623 全部 3 项 P3（`pyproject.toml` `[project]` 节限定 `tomllib`/3.9 按节兜底解析与 `runtime.name`/`version` 非空校验、`--verify-file` 与构建参数互斥报错、`handoff-baseline-manifest-digest-drift` 显式漂移单测）；为 `handoff_packet.py` 与 `veronica build-handoff-packet` 增加 `--target-env-report` 与 `--container-stack-report` 密码学挂载复算、容器 `contract_digests` 零漂移对账及跨 OS `observation_digest` 逐字节一致校验；双版 Python 7/7 全绿，独立首审 **P1=0, P2=0, P3=2**。

[CT623 正式 Gate 移交证据包生成器（`veronica build-handoff-packet`）与 CT622 P3-2 互斥参数硬化](../CT623_HANDOFF_PACKET_AND_P3_CLOSURE.md)
`accepted`（阶段 D/AP00→正式 Gate 移交证据包机器汇总与防漂移校验，非正式 Gate 声明）。在已合入 `main`（`01c4ebfd`）的 CT622 基础上关闭 CT622 P3-2（`verify-gate-preflight` `--manifest-only` 与 `--packages` 互斥 fail-closed 抛 `manifest-only-cannot-combine-with-packages`）；新增零未锁第三方依赖的 `src/veronica/handoff_packet.py` 与 `veronica build-handoff-packet` CLI（一次性核验 `tools/contract/requirements.lock` 全量 64-hex SHA256 与许可证、`pyproject.toml` 零未锁依赖、实时 C5 `manifest_digest` 与 `R36_C6_C7_PREFLIGHT_BASELINE.md` 零漂移对账、49 项 r36 映射、5 服务只读容器契约，产出防篡改 `veronica-handoff-packet-v1` 及显式未执行正式 Gate 清单，支持 `--verify-file` 验真）并接入双版 CI；双版 Python 8/8 全绿，独立首审 **P1=0, P2=0, P3=3**。

[CT622 统一 C5/C6/C7 同版本预检 CLI（`veronica verify-gate-preflight`）与全 31 包 C6/C7 基线刷新](../CT622_GATE_PREFLIGHT_CLI_AND_C6_REFRESH.md)
`accepted`（阶段 D→C7 预检自动化与同版本基线刷新，非正式 Gate 声明）。在已合入 `main`（`88de0424`）的 CT621 基础上，新增零未锁第三方依赖的 `src/veronica/gate_preflight_cli.py` 与 `veronica verify-gate-preflight` CLI（单命令串联 C5 `build_closure_manifest` + C6 `run_conformance` + C7 `evaluate_gate_preflight`，支持 `--manifest-only`、子集 `--packages` 与全量 31 包模式）并接入双版 CI；在不改动 `spec/contract/source_inputs/` 前提下使用核准工具链 `tools/contract/.venv/bin/python` 实跑全 31 包（`3m32s`）达成 **31/31 `passed`（1,355/1,355 全绿）/ 0 `failed` / 0 `blocked`**，刷新 [R36_C6_C7_PREFLIGHT_BASELINE.md](R36_C6_C7_PREFLIGHT_BASELINE.md) 至 CT616/CT619 迁移后的最新同版本 `manifest_digest`（`sha256:5f8fe471...`），C7 显式阻断保持 3 项；双版 Python 6/6 全绿，独立首审 **P1=0, P2=0, P3=2**。

[CT621 全 4 有状态 Owner（`bp01`/`bp03`/`bp02`/`bp04`）独立 `SIGKILL` 恢复、5 容器 CI 与 CT620 P3 清零](../CT621_ALL_OWNER_SIGKILL_AND_CONTAINER_CI.md)
`accepted`（阶段 AP00→全角色故障注入可靠性实证、容器 CI 与低风险 P3 清零，非正式 Gate 声明）。在已合入 `main`（`c37bb3dd`）的 CT620 基础上关闭 CT620 全部 2 项 P3（同步 `container_verifier.py` docstring，并将 `gateway` 只读根文件系统探针升级为写 `/tmp/ro_probe.txt` 且显式断言 `Read-only file system`）；将多进程拓扑与 5 容器编排验证器的硬杀恢复扩展至全部 **4 个有状态 owner（`bp01` 2 库、`bp03` 8 库、`bp02` 1 库、`bp04` 6 库）** 逐一独立 `SIGKILL` + 其余 4 角色存活校验 + 单角色独立重启全 8 靶幂等重放，并在 `.github/workflows/veronica-ci.yml` 新增 `container-stack` 实时 5 容器验证任务；双版 Python 10/10 全绿，本机 Docker `29.9.2` 全 4 容器 `SIGKILL` 实跑全绿（`observation_digest = sha256:8839bd60...` 跨 OS 逐字节一致），独立首审 **P1=0, P2=0, P3=1**（文案偏差已记明闭环）。

[CT620 5 服务只读容器编排实证验证器（`veronica verify-container-stack`）、`.dockerignore` 与 CT619 P3 清零](../CT620_CONTAINER_STACK_VERIFIER_AND_P3_CLOSURE.md)
`accepted`（阶段 AP00→容器化 5 服务物理隔离编排实证与低风险 P3 清零，非正式 Gate 声明）。在已合入 `main`（`a2dec3ad`）的 CT619 基础上关闭 CT619 全部 2 项 P3（`target_env_runner.py` 悬空符号链接 `target-env-work-dir-broken-symlink` fail-closed 拦截、`test_multiprocess_topology.py` 真实 HTTP `bp02` `/v1/bp02/evaluate` 缺键签名 JSON 返回 `400` 端到端单测）；新增 `.dockerignore`、优化 `Dockerfile`/`compose.yaml`（5s 健康检查与可配置 `VERONICA_GATEWAY_PORT`），交付零未锁第三方依赖的 `src/veronica/container_verifier.py` 与 `veronica verify-container-stack` CLI 并接入双版 CI；双版 Python 10/10 全绿，本机 Docker `29.9.2` 实时 5 容器只读编排全 8 靶 + HMAC `401` + `bp01` `SIGKILL` 独立重启恢复实跑通过（Linux 容器 `observation_digest = sha256:8839bd60...` 与 macOS 宿主逐字节一致），独立首审 **P1=0, P2=0, P3=2**。

[CT619 目标环境一体化验收证据采集器（`veronica verify-target-env`）与 CT616/CT618 遗留 P3 清零](../CT619_TARGET_ENV_EVIDENCE_RUNNER_AND_P3_CLOSURE.md)
`accepted`（阶段 AP00→目标环境证据采集自动化与低风险 P3 清零，非正式 Gate 声明）。在已合入 `main`（`d2e7b465`）的 CT618 基础上关闭 CT618 全部 3 项 P3（`multi_process_topology.py` 三处解码器 `(KeyError, TypeError) -> ValueError` 归一化映射 HTTP `400`、空库 `404` 同步断言 `bp01-no-execution-history`、`MAX_NONCE_CACHE` 满载 `auth-nonce-cache-full` 单测与 docstring 更新）与 CT616 P3-1（`context_source_store.py` 显式 `isolation_reason='workspace-context-source-isolation'`）；新增零未锁第三方依赖、零 `test_*`/`unittest` 导入的 `src/veronica/target_env_runner.py` 与 `veronica verify-target-env` CLI，单命令在隔离目录串联单进程 49 项/全 8 靶、5 进程全 8 靶物理分库与 `bp01` `SIGKILL` 独立恢复、无 `.git` 部署包全树防篡改与 HTTP/`SIGTERM` 烟雾，产出跨目录字节级一致的 `deterministic_evidence_digest` 与绑定宿主指纹的 `target_evidence_bundle_digest`，固化 5 项诚实负向成熟度标志并接入双版 CI；双版 Python 21/21 全绿，独立首审 **P1=0, P2=0, P3=2**。

[CT618 5 进程拓扑全 8 靶完整拉通、`compose.yaml` 5 服务编排与 CT617 P3 全量硬化](../CT618_MULTIPROCESS_FULL_8_TARGETS_AND_COMPOSE.md)
`accepted`（阶段 AP00→多进程全 8 靶闭环与容器编排准备，非正式 Gate 声明）。在已合入 `main`（`7826883d`）的 CT617 基础上关闭全部 3 项 P3（`Dockerfile` `/app` 只读、`InterserviceAuthVerifier` `MAX_NONCE_CACHE=4096`、`bp01_observation` 空历史显式 `404` 及 `SIGKILL` 期间 4 进程存活显式断言），并将 5 进程物理分库拓扑扩展至全部 **8 项固定功能靶子**（跨进程签名 HTTP 贯通 Target 1–8，含 Target 2 跨租户 `400` 与 Target 8 `cleanup-unknown-blocks-reuse` `400`，`bp01` `SIGKILL` 独立重启后全 8 靶幂等重放），新增 5 服务 `read_only: true` 分卷编排 `compose.yaml` 并更新部署手册；双版 Python 16/16 全绿，独立首审 **P1=0, P2=0, P3=3**。

[CT617 多进程按 Owner 拆分服务拓扑（BP01/BP02/BP03/BP04 + B18 只读 Gateway）、跨进程 HMAC 鉴权与 `Dockerfile`](../CT617_MULTIPROCESS_OWNER_TOPOLOGY_AND_DOCKERFILE.md)
`accepted`（阶段 AP00→多进程按 owner 边界隔离拓扑与容器化部署准备，非正式 Gate 声明）。在已合入 `main`（`8d4339cf`）的 CT615+CT616 基础上切出 `codex/ct617-multiprocess-owner-topology`：新增 `src/veronica/multi_process_topology.py` 与 `veronica serve-role`/`verify-multiprocess` CLI，将原型拆分为 5 个可独立启停的 OS 进程（`bp03` 8 库、`bp01` 2 库、`bp02` 1 库、`bp04` 6 库、无状态 `gateway` 0 库，合计 17 库物理目录完全隔离），实现跨进程 HTTP HMAC-SHA256 签名+时间窗+nonce 防重放（未签名/篡改/重放全部 `401`），实证 `bp01` 单进程 `SIGKILL` 硬杀后独立重启恢复且跨版本 `observation_digest` 一致，配套零 `pip install` 非 root `Dockerfile` 并接入 GitHub Actions 双版 CI；双版 Python 16/16 全绿，独立首审 **P1=0, P2=0, P3=3**。

[CT616 HTTP 服务并发队列硬化（`request_queue_size=64`）与 `context_source_store.py` 共享 SQLite 事务迁移](../CT616_HTTP_CONCURRENCY_AND_SHARED_SQLITE_MIGRATION.md)
`accepted`（阶段 AP00 可靠性硬化 + F-12 结构收债，非正式 Gate 声明）。在 `src/veronica/http_server.py` 定义 `_VeronicaThreadingHTTPServer(ThreadingHTTPServer)`（`request_queue_size=64`、`daemon_threads=True`、`allow_reuse_address=True`），在 `tests/integration/test_concurrency_and_fault_injection.py` 实证 16 线程并发写爆发精确收敛 `(1 fresh, 15 replays)` 且零 `ConnectionResetError`；并将 `workspace_writer_r36/context_source_store.py` 迁移至 `shared_store_r36.sqlite_tx.open_uri_transaction(write=False, create=False)`；双版 Python（3.9.6 / 3.13.16）39/39 + `workspace_writer_r36` 185/185 全绿，独立首审 **P1=0, P2=0, P3=1**。

[CT615 GitHub Actions 双版 Python CI、无 `.git` 部署包生成/验真 CLI（`verify-deploy-bundle`）与原型部署手册](../CT615_CI_PACKAGING_AND_DEPLOY_BUNDLE.md)
`accepted`（阶段 AP00→持续集成与可部署原型打包验证，非正式 Gate/部署资格/生产批准声明）。在 PR #123 合入 `main`（`8f731988`）基础上切出 `codex/ct615-ci-packaging-and-deploy-readiness`：新增 `.github/workflows/veronica-ci.yml`（最小 `contents: read` 权限、Python 3.9/3.13 双版矩阵、零 `pip install`），新增 `src/veronica/deployment_bundle.py` 与 `veronica verify-deploy-bundle` CLI（无 `.git`/无 `__pycache__` 自包含打包、防嵌套仓库目录、全树严格等集防额外文件劫持、5 项诚实负向成熟度标志强校验、真实子进程 HTTP 全 8 靶 17 SQLite 库 + `SIGTERM` 退出码 `0` 重启幂等实证）及 [DEPLOYMENT_PROTOTYPE.md](../../docs/DEPLOYMENT_PROTOTYPE.md)；双版 Python 22/22 + 7/7 全绿（跨版本 `manifest_digest` 逐字节一致），独立终审 **`0/0/0`**。

[CT614 B04 最后 10 项 `partial` → `core` 收口（达成 101/101 全仓 C4 零 `partial`）与全 31 包 C6 基线刷新](../CT614_B04_EXECUTION_CONTINUATION_AND_WORKSPACE_BRIDGE_CORE.md)
`accepted`（阶段 C/D `partial → core` 全仓收口与 C6 基线刷新，非正式 Gate/冻结声明）。在 `execution_lifecycle_r36/` 新增严格只派生、零写入的 `continuation_bridge.py`（覆盖 8 项 B04 候选：终端/子运行结果消费与 B13 fail-closed、父继续矩阵 `fail_fast`/`collect_all`、父自有结果、单调撤销/暂停桥接、B15 资源围栏证据门控与检查点回放恢复），在 `workspace_writer_r36/` 新增严格只派生、零写入的 `execution_bridge.py`（覆盖 `workspace_work_v1` 与 `execution_completion_v1`），一次性将全仓最后 10 项 B04 `partial` 推进至 `migrated_r36_core`——达成全仓 110 项旧候选 **`101 core / 0 partial / 0 pending / 7 reference_only / 2 excluded`**（B00–B20 全域 C4 零 `partial`）；双版 Python 全绿（33/33 + 8/8 OK），独立终审 **`0/0/0`**；并经核准本地工具链 `tools/contract/.venv/bin/python` 刷新全 31 包同版本 C6 Conformance 与 C7 预检基线至 **31/31 `passed`（1,355/1,355 全绿）/ 0 `failed` / 0 `blocked`**（C7 显式阻断仅余 3 项正式/目标环境项）。

[CT613 B15 `recovery_bridge_v1` 与 `workspace_allocation_v1`/`workspace_resource_scope_v1`/`workspace_use_v1`（4 项剩余 `partial` → `core`）](../CT613_B15_RECOVERY_BRIDGE_AND_WORKSPACE_LEASE_CORE.md)
`accepted`（阶段 C/D `partial → core` 收敛，非正式 Gate/冻结声明）。在 `provider_convergence_r36/` 新增严格只派生、零写入的 BP01↔BP04 恢复桥接评估器 `recovery_bridge.py`（`pending_evidence` 无条件阻断复用、`cancelling`/`cancelled` 强制控制联动、单调 fence token、终态不可逆及 `_validate_decision` 内部一致性守卫）；在 `workspace_writer_r36/` 新增基于 `shared_store_r36.sqlite_tx.open_uri_transaction`（零裸写 `BEGIN`、只读路径严格 `mode=ro`）的独立 SQLite 权威存储 `workspace_lease_store.py`（逻辑身份槽位单活跃持有者与单调递增代次、段边界安全与控制字符/代理项拒绝的资源作用域校验、单次 Lease 使用防二次消费、未结算使用阻断释放与落盘篡改归一化检测），一次性将 B15 剩余全部 4 项 `partial` 推进至 `migrated_r36_core`（110 项旧候选总账更新为 **`91 core / 10 partial / 0 pending`**，B15 清零 `partial`，全仓仅余 B04 10 项）；双版 Python 全绿（26/26 + 11/11 OK），独立终审 **`0/0/0`**。

[CT612 B18 `observation_r36` 跨 owner 结果投影与按 Cut 恢复（5 项剩余 `partial` → `core`）](../CT612_B18_RESULT_OBSERVATION_AND_CUT_RESOLUTION_CORE.md)
`accepted`（阶段 C/D `partial → core` 收敛，非正式 Gate/冻结声明）。在 `observation_r36/` 新增严格只派生、零 SQLite 写入且零循环依赖（不导入 `data_handling_r36`）的 `result_projector.py` 与双版测试 `test_result_projector.py`：实现带自包含摘要与 5 项 `init=False` 负向成熟度标志的 `CrossOwnerResultRecord`、`project_result_observation`（`allowed`/`redacted`/`denied`/`unresolved` fail-closed 脱敏与清空）、`project_tree_result_observation`（整树/子树收敛状态机、防伪造 `is_current_cut` 与整树连通性环守卫）及 `resolve_result_cut_reconnect`（按 `prior_seen_runs` 保障晚到跨 owner 结果不漏收、并 fail-closed 拦截缺口/回退/同位分叉/历史结果篡改/检查点篡改），一次性将 B18 剩余全部 5 项 `partial`（`result_observation_v1`/`tree_result_observation_v1`/`tree_workorder_result_v1`/`joint_tree_result_observation_v1`/`result_cut_resolution_v1`）推进至 `migrated_r36_core`（110 项旧候选总账更新为 **`87 core / 14 partial / 0 pending`**，B18 清零 `partial`）；双版 Python 全绿（33/33 + 13/13 OK），独立终审 **`0/0/0`**。

[CT611 B08 `module_lifecycle_r36` 独立 `FormalAdmissionStore` 与三消费校验器（4 项 `formal_*` → `core`）及 CT610 P3 关闭](../CT611_B08_FORMAL_ADMISSION_AND_CONSUMPTION_CORE.md)
`accepted`（阶段 C/D `partial → core` 收敛，非正式 Gate/冻结声明）。关闭 CT610 P3-1（`execution_store.py` `_tick(now)` 防御校验与 `test_execution_store.py` 负向断言），并在 `module_lifecycle_r36/` 新增 `BP02 Formal Admission Authority` 独立 SQLite 存储 `formal_admission_store.py`（零裸写 `BEGIN`、`outcome <-> state` 强耦合不变量、单调不可逆正式生命周期、全入口 `lineage_ref` 与 `_tick(now)` 校验及 4 项 `init=False` 负向标志）与三项零 writer 消费校验器（准入消费、生命周期消费、激活集非空/单冻结/闭合无环 3-color DFS 环检测），一次性将 B08 全部 4 项 `partial`（`formal_admission_v1`/`formal_admission_consumption_v1`/`formal_lifecycle_consumption_v1`/`formal_activation_set_consumption_v1`）推进至 `migrated_r36_core`（110 项旧候选总账更新为 **`82 core / 19 partial / 0 pending`**，B08 清零 `partial`）；双版 Python 4/4 + 2/2 + 19/19 全绿，独立终审 **`0/0/0`**。

[CT610 B19 `witness_scenario_r36` 独立 `WitnessExecutionStore`（`witness_applicability_v1`/`witness_execution_v1` → `core`）与 CT609 P3 关闭](../CT610_B19_WITNESS_EXECUTION_STORE_CORE.md)
`accepted`（阶段 C/D `partial → core` 收敛，非正式 Gate 声明）。关闭 CT609 P3 负向单测缺口（`acknowledged` 终态再次 ack 被拒、路由/字段错配与 `completion_fact_ref` 非法 owner 断言），并在 `witness_scenario_r36/` 新增零循环依赖（仅依赖标准库、`shared_store_r36` 与 `evidence_trust_r36`）、零裸写 `BEGIN` 的 `BP05 Witness Execution Authority` 独立 SQLite 存储 `execution_store.py`（三值适用性、`latest`/`head`/`current`/`*` 别名拒收、过期与阶段环阻断执行、不可逆终态、全入口 `lineage_ref` 强绑定与 4 项 `init=False` 负向标志），将 B19 全部 2 项 `partial`（`witness_applicability_v1`/`witness_execution_v1`）推进至 `migrated_r36_core`（110 项旧候选总账更新为 **`78 core / 23 partial / 0 pending`**，B19 清零 `partial`）；核准工具链 `witness_scenario_r36` 142/142、双版核心回归 19/19 全绿，独立首审 **P1=0, P2=0, P3=1**。

[CT609 B16 `operability_reliability_r36` 独立 `PublicationStore`（`publication_v1`/`completion_publication_v1` → `core`）](../CT609_B16_PUBLICATION_STORE_CORE.md)
`accepted`（阶段 C/D `partial → core` 收敛，非正式 Gate 声明）。在 `operability_reliability_r36/` 新增 `BP04 Publication Authority` 独立 SQLite 存储 `publication_store.py`（零裸写 `BEGIN`、强校验 `sha256:` 64 hex 摘要、拒绝派生视图/缓存/索引充当源事实、`domain_event`/`completion_publication` 路由强约束、`published -> dead_lettered -> published -> acknowledged` 单调不可逆状态机、全入口 `lineage_ref` 强绑定、回放帧一致性校验及 4 项 `init=False` 负向标志），将 B16 全部 2 项 `partial`（`publication_v1`/`completion_publication_v1`）推进至 `migrated_r36_core`（110 项旧候选总账更新为 **`76 core / 25 partial / 0 pending`**，B16 清零 `partial`）；双版 Python 5/5 + 19/19 回归全绿，独立首审 **P1=0, P2=0, P3=1**。

[CT608 B06 `memory_r36` 独立 `ConversationStore`（`conversation_v1`/`conversation_governance_v1` → `core`）与 CT607 P3 关闭](../CT608_B06_CONVERSATION_STORE_AND_CT607_P3_CLOSURE.md)
`accepted`（阶段 C/D `partial → core` 收敛 + AP00 P3 硬化，非正式 Gate 声明）。关闭 CT607 全部 2 项 P3（`reproducible_check.py` 相对路径 `__pycache__` 过滤、`test_reproducible_no_git.py` 缓存忽略与缺失文件/目录 fail-closed 单测），并在 `memory_r36/` 新增 `BP01 Conversation Authority` 独立 SQLite 存储 `conversation_store.py`（零裸写 `BEGIN`、拒绝 `Vector Store`/`Search Index`/`Search Projection` 替代 `source_cut_ref`、消费受保护 B13 `PrivacyAccessDecision` 且强制校验跨主体 `subject_ref` 与全入口 `lineage_ref`、`init=False` 固化 4 项负向边界标志），将 B06 全部 2 项 `partial`（`conversation_v1`/`conversation_governance_v1`）推进至 `migrated_r36_core`（110 项旧候选总账更新为 **`74 core / 27 partial / 0 pending`**，B06 清零 `partial`）；核准工具链 `memory_r36` 107/107、核心回归 19/19、双版 Python 集成测试 15/15 全绿，独立终审 **`0/0/0`**。

[CT607 无 `.git` 隔离副本可复现运行验证（`verify-reproducible`）与 CT606 P3 全量关闭](../CT607_AP00_REPRODUCIBLE_NO_GIT_AND_P3_CLOSURE.md)
`accepted`（阶段 AP00→可复现构建与无 Git 自包含运行验证，非正式 Gate/部署声明）。关闭 CT606 全部 3 项 P3（`evidence_harness.py` 复用 `data_root`、`_close_pipes`/`_stop_gracefully` 安全兜底、`test_evidence_harness.py` 补齐额外 ID / `./` 规范去重计数 / CLI 失败退出码 `1` 传播），并新增 `src/veronica/reproducible_check.py` 与 `veronica verify-reproducible` CLI：在完全剥离 `.git` 的隔离副本中独立子进程运行 `veronica.cli verify-evidence`，实证 `source_tree_digest` 与全 8 靶/49 项 `bundle_digest` 跨目录 byte-for-byte 一致，固化诚实负向成熟度标志（`deployment_qualified=False`）；双版 Python（3.9.6 / 3.13.16）全套 14/14 集成测试全绿，独立首审 **P1=0, P2=0, P3=2**。

[CT606 证据采集器 P3 闭环硬化与跨进程并发/`SIGKILL` 崩溃恢复压测套件](../CT606_AP00_CONCURRENCY_SIGKILL_AND_HARNESS_HARDENING.md)
`accepted`（阶段 AP00→可靠性/故障注入实证与工具链硬化，非正式 Gate 声明）。关闭 CT605 全部 3 项 P3（`evidence_harness.py` 规范化 `norm_rel` 去重与 `.py` 提前校验、非空 `data_dir` fail-closed 抛 `evidence-data-dir-not-empty`、`cli.py` 增加 `--python` 透传），新增 `tests/integration/test_concurrency_and_fault_injection.py` 实证 8 线程 HTTP 并发写爆发精确收敛 `(1 fresh, 7 replays)`、真实子进程 `SIGKILL` 硬杀（`-9`）后 17 独立 SQLite WAL 权威库完整重放恢复与 B18 摘要一致、以及落盘 `bp01_execution.sqlite` 篡改冷启 fail-closed 抛 `execution-record-content`；双版 Python（3.9.6 / 3.13.16）全部 12/12 集成测试全绿，独立首审 **P1=0, P2=0, P3=3**。

[CT605 49 项 r36 新要求与全 8 靶机器可执行证据采集器（`evidence_harness.py` + `veronica verify-evidence`）](../CT605_AP00_EVIDENCE_HARNESS_AND_49_REQ_RUNNER.md)
`accepted`（阶段 AP00→C7/目标环境证据采集准备，非正式 Gate 声明）。交付零未锁第三方依赖、零 `test_*`/`unittest` 导入的 `src/veronica/evidence_harness.py` 与 `veronica verify-evidence` CLI 子命令：机器解析并校验 `R36_49_REQUIREMENTS_COVERAGE_MAP.md` 全部 **49 项 r36 新增架构要求**（`M1–M7`/`P1–P7`/`A1–A15`/`S1–S20`，97 处路径 / 48 个唯一测试模块，防路径穿越/符号链接逃逸），端到端执行 `FirstLoopPlatformRuntime` 全 8 靶（17 独立 SQLite 库 + 跨租户拒绝 + `cleanup-unknown-blocks-reuse` + `frame_scope` 零泄漏），产出确定性 `bundle_digest` 并固化 7 项诚实负向成熟度标志；双版 Python（3.9.6 / 3.13.16）9/9 集成测试全绿（含升级为 `rglob('*.py')` 的 AST 守卫），核准工具链 `tools/contract/.venv` 实跑全量 `verify-evidence --run-contract-tests` 达成 **48/48 唯一测试模块全绿（0 失败）**；独立首审 **P1=0, P2=0, P3=3**。

[CT604 运行时去测试耦合硬化、专用 `cleanup-unknown-blocks-reuse` 分支与标准库 `pyproject.toml` 打包准备](../CT604_AP00_RUNTIME_HARDENING_AND_PACKAGING.md)
`accepted`（阶段 AP00→首个可运行闭环原型工程硬化，非正式 Gate 声明）。在 `src/veronica/trust_runtime.py` 与 `src/veronica/first_loop_runtime.py` 彻底移除全部 `test_*` 与 `unittest` 导入（直接基于 `evidence_trust_r36` 正式非测试模块构造真实 HMAC-SHA256 `VerificationFrame` 并经 `frame_scope()` 零泄漏回收，新增 AST 静态守卫断言零测试导入）；Target 8 在 `timeout` 观测后显式 `reconcile_cleanup(outcome='unknown')` 推进至 `cleanup_unknown` 态，精准触发 `cleanup-unknown-blocks-reuse` 专用守卫并支持 `physical_succeeded` 后恢复放行至 `reused`；扫描存储对齐为 `bp03r3_artifact_scan.sqlite`；仓库根新增零未锁第三方依赖的 PEP 621 `pyproject.toml`（`dependencies = []`、`veronica = "veronica.cli:main"`）；双版 Python 4/4 集成测试 + 19/19 核心回归全绿，独立首审 **P1=0, P2=0, P3=2**。至此 AP00 本地可运行原型工程面全部闭环，后续进入待仓库所有者审定/授权的正式 C7 `ContractArtifactGate`、`ApplicationDependencyLockGate` 与目标环境实证路径（见 [AP00_APPLICATION_PLANNING.md](AP00_APPLICATION_PLANNING.md)）。

[CT603 AP00 方案 A 补全全部 8 项固定功能靶子（17 独立 SQLite 库）与全 31 包 C6 基线刷新](../CT603_AP00_COMPLETE_8_TARGETS_AND_C6_REFRESH.md)
`accepted`（阶段 AP00→首个可运行闭环原型全 8 靶补齐 + C6 基线刷新，非正式 Gate 声明）。在 `src/veronica/` 按原 owner 分库补齐 7 个独立 SQLite 权威存储（合计 **17 个独立 SQLite 权威文件**，零共享写库、零跨 owner 联合事务、零未锁第三方依赖），完成 Target 4（`ArtifactScanStore`→`ArtifactEligibilityStore` 与 `UsageLedgerStore`→`BudgetLedgerStore`→`SettlementStore`）与 Target 8（`ResourceHandoffStore` + `ResourceLifecycleCleanupStore` + `CleanupDispatchStore` 含未知清理结果 fail-closed 阻断资源复用及释放后放行），双版 Python（3.9.6 / 3.13.16）全 8 靶集成测试与真实子进程 `SIGTERM` 重启后 `step1`/`step2`/`step3`/`step4`/`step6-7`/`step8` 全步骤幂等回放 3/3 全绿；同步以核准工具链刷新 [R36_C6_C7_PREFLIGHT_BASELINE.md](R36_C6_C7_PREFLIGHT_BASELINE.md) 至 **31/31 `passed`（1,333/1,333 全绿，纳入 CT600/CT601 新增测试）/ 0 失败 / 0 阻塞**（C7 显式阻断保持 3 项，`ready_for_formal_gate=false`）；独立首审 **P1=0, P2=0, P3=2**。下一步可推进 **CT604（运行时硬化与工程打包准备：解耦 `src/veronica/` 对 `r36_canonical` 内部 `test_*` 模块依赖、补齐 `cleanup-unknown-blocks-reuse` 专用分支与 `bp03r3_artifact_scan.sqlite` 命名对齐，并准备 `pyproject.toml` 与可复现构建脚本）**，同时等待仓库所有者确认正式 C7 `ContractArtifactGate` 与 `ApplicationDependencyLockGate` 授权执行路径。

[CT602 AP00 方案 A 首个可运行业务闭环原型（`src/veronica/` 10 库骨架真实持久化与多进程重启恢复）](../CT602_AP00_FIRST_RUNNABLE_LOOP_PROTOTYPE.md)
`accepted`（阶段 AP00→首个可运行闭环原型，非正式 Gate 声明）。按已获批 AP00 方案 A 建立 `src/veronica/` 原生工作区（零未锁第三方依赖），按原 owner 分库集成 10 个独立 SQLite 权威存储（`bp03_admission`/`bp03_grants`/`bp01_execution`/`bp03_credential`/`bp03r2_handling`/`bp01_context`/`bp04_capacity`/`bp04_dispatch`/`bp04_convergence`/`bp04_handoff`）与 B18 只读派生观测，配套真实 HMAC-SHA256 `frame_scope()` 零泄漏验签、标准库 `ThreadingHTTPServer`（严格输入校验与 `SIGTERM` 优雅停机）及 CLI（`serve`/`demo-first-loop`）；实证 Target 1/2/3/5/6/7 + Target 8 Handoff、跨租户拒绝、HMAC 篡改 fail-closed 与真实子进程 `SIGTERM` 重启恢复及全步骤幂等回放（双版 Python 3/3 OK，`shared_store_r36`+`contract_closure_r36` 19/19 OK，独立终审 **P1=0, P2=0, P3=2**）。下一步推进 **CT603（在 `src/veronica/` 补齐 Target 4 产物准入/技术计费结算与 Target 8 未知清理阻复用，并刷新全 31 包 C6 Conformance 基线以纳入 CT600/CT601 新增测试）**。

[CT601 C4 B09 `dispatch_r36` 与 B15 `provider_convergence_r36` 独立 SQLite 权威存储补齐](../CT601_R36_C4_DISPATCH_AND_CONVERGENCE_STORES.md)
`accepted`（阶段 C/D / 首个闭环直连持久化存储补齐 2/2）。为 `dispatch_r36`（`DispatchKnowledgeStore`，BP04 Dispatch Reliability Authority，迟到观察粘性 `pending_evidence` 使未消费 `retry` 失效、仅明确 `not_dispatched` 允许多重对账 `retry`）与 `provider_convergence_r36`（`ProviderConvergenceStore`，BP04 Provider Convergence Authority，同 `(source, seq)` 冲突拒收、终态分歧保持 `unknown`、控制施加后迟到 `succeeded` 绝不恢复权限）补齐独立 SQLite 权威存储，推进 `dispatch_v1`、`provider_convergence_v1` 至 `migrated_r36_core`（总账 `72 core / 29 partial / 0 pending`）；双版 Python 60/60 OK，独立终审 **0/0/0**。至此首个可运行闭环直连的全部核心 owner 持久化存储 100% 就绪，下一步按已获批 **AP00 方案 A** 进入 **CT602（`src/veronica/` 首个可运行业务闭环 8 项靶子真实持久化与多进程重启恢复原型）**。

[CT600 C4 B03 `credential_r36` 与 B12 `capacity_r36` 独立 SQLite 权威存储补齐](../CT600_R36_C4_CREDENTIAL_AND_CAPACITY_STORES.md)
`accepted`（阶段 C/D / 首个闭环直连持久化存储补齐 1/2）。为 `credential_r36`（`CredentialGrantStore`，BP03 Credential Authority，支持 `issue`/`reserve`/`resolve`/`reconcile_unknown`/`revoke`、隔离态防再预留、零密钥明文）与 `capacity_r36`（`CapacityReservationStore`，BP04 Capacity Authority，支持原子扣减与持久 `denied`、撤销/过期保留额度直至受保护 `release` 归还）补齐独立 SQLite 权威存储，推进 `credential_v1`、`capacity_v1` 至 `migrated_r36_core`（总账 `70 core / 31 partial / 0 pending`）；双版 Python 69/69 OK，独立首审 P1/P2=0/0。下一步推进 **CT601（为 `dispatch_r36` 与 `provider_convergence_r36` 补齐独立 SQLite 权威存储）**，随后按已获批 AP00 方案 A 进入首个真实多进程可运行业务闭环实施。

[CT599 r36 49 项新增架构要求映射总账与 AP00 Application Repository 规划](../CT599_R36_49_REQUIREMENTS_MAP_AND_AP00_PLANNING.md)
`accepted`（阶段 D→AP00 规划衔接）。产出 [R36_49_REQUIREMENTS_COVERAGE_MAP.md](R36_49_REQUIREMENTS_COVERAGE_MAP.md)（逐条映射 `M1–M7`/`P1–P7`/`A1–A15`/`S1–S20` 共 49 项至 31 个规范包的 97 处已全绿本地单测，并逐条列明目标环境执行缺口，严守 `not_executed` 口径）与 [AP00_APPLICATION_PLANNING.md](AP00_APPLICATION_PLANNING.md)（按 `AGENTS.md` 与 `CONTRACT_CLOSEOUT.md` 完成三技术栈对比、拟议 `src/veronica/` 独立 owner 分库布局、首个可运行闭环 8 项靶子真实服务拓扑、最小候选依赖预审表与 3 项待仓库所有者决策/授权清单，不伪造 passed lock）。下一步等待仓库所有者审定 AP00 规划与正式 C7 `ContractArtifactGate` 签发/目标环境路径，或按授权进入正式依赖锁与首个业务闭环实施。

[CT598 恢复核准本地工具链并达成全 31 个 `r36_canonical` 包 C6 零失败零阻塞基线](../CT598_R36_C6_C7_31_PACKAGE_FULL_PASS_BASELINE.md)
`accepted`（阶段 D / C6 全绿收口里程碑）。按 `tools/contract/README.md` 在 Darwin arm64 恢复仓库核准且全量 SHA256 锁定的 `tools/contract/.venv`（CPython `3.13.16` + 8 个核准 wheel），实跑全部 **31 个 `r36_canonical` 包** 同版本 C6 并发分片 Conformance 与 C7 预检（耗时 `334.87s`）：达成 **31/31 `passed`（1,325/1,325 项全绿）/ 0 `failed` / 0 `blocked_host_dependency`**，`conformance_overall_status = 'passed'`（`memory_r36` 105/105、`witness_scenario_r36` 140/140 全绿），C7 显式阻断由 4 项降至 **3 项**（本地技术与代码阻断 100% 清零），刷新 [R36_C6_C7_PREFLIGHT_BASELINE.md](R36_C6_C7_PREFLIGHT_BASELINE.md)。下一步进入 **CT599（49 项 r36 新增架构要求执行矩阵与首个真实业务闭环 / Application AP00 预备）**。

[CT597 C4 B03/B13 OAD 本地处置与操作 Payload/Handling/DCD 绑定升级（`oad_handling_binding_r36`）](../CT597_R36_C4_B03_B13_OAD_HANDLING_BINDING.md)
`accepted`（阶段 C/D / 清零全仓旧 r34 待升级里程碑）。新建第 31 个 `r36_canonical` 包 `spec/contract/source_inputs/oad_handling_binding_r36/`，按原 owner 严格分离实现 `OadLocalDispositionStore`（BP03 独立 SQLite 存储：`register`/`restrict`/`supersede` 单调不可逆、防自继/成环/竞争双后继/限制洗白）与零 writer `content_binding.py`（payload/OAD/DHD/DCD 全链路绑定、强制拒绝 `allowed`/`authorized` 绑 `unresolved` DCD、`coverage_refs`/`classification_refs` 唯一性与 `target_ref` 覆盖校验），将最后 3 个 B03/B13 旧 r34 模块转为 `r34_superseded_reference`，实现 **全仓 `r34_unique_pending_r36_upgrade` 归零（3→0）**（连同 CT594 达成 `pending_c4_r36_migration=0` 与 `r34_unique_pending_r36_upgrade=0` 双清零，共 31 个 `r36_canonical` 包）；双版 Python 21/21 OK，独立终审 **0/0/0**。下一步推进 **CT598（全 31 包同版本 C6 并发分片基线刷新与锁定依赖环境 / AP00 准备，清零 `conformance_blocked_host_dependencies:2`）**。

[CT596 C4 B01 有限首次安装委任与 Owner-Local 服务账号映射升级（`lineage_commissioning_r36`）](../CT596_R36_C4_B01_LINEAGE_COMMISSIONING_AND_MAPPING.md)
`accepted`（阶段 C/D / B01 r34 升级收口）。新建第 30 个 `r36_canonical` 包 `spec/contract/source_inputs/lineage_commissioning_r36/`，按原 owner 分离建立 `LineageCommissioningStore`、`Bp03CommissioningSeedStore`、`ServiceAccountMappingStore` 三个独立 SQLite 存储（复用 `shared_store_r36.sqlite_tx`、零裸 `BEGIN`、独立分库无联合事务、精确外部选择器与单调状态机、固化 5 项负向标志），将 B01 2 个旧 r34 模块（`commissioning_mandate`、`service_account_mapping`）升级并转为 `r34_superseded_reference`（`r34_unique_pending_r36_upgrade` 5→3，B01 清零）；双版 Python 21/21 OK，独立首审 P1/P2=0/0。下一步推进 **CT597（升级最后 3 个 B03/B13 `r34_unique_pending_r36_upgrade` 模块，实现全仓旧 r34 待升级归零）**。

[CT595 全 29 个 `r36_canonical` 包同版本 C6 并发分片实跑与 C7 预检基线刷新](../CT595_R36_C6_C7_29_PACKAGE_BASELINE_REFRESH.md)
`accepted`（阶段 D / C6–C7 基线刷新）。在 CPython `3.13.16`（`max_workers=6`，总耗时 `217.6s`）下完成全部 **29 个 `r36_canonical` 包** 同版本 C6 并发分片 Conformance 与 C7 预检实跑，达成 **27/29 `passed`（1,076 项全绿）/ 0 `failed` / 2 `blocked_host_dependency`（77 项，总计 1,153 项）**，确认 `pending_c4_migrations = 0` 且 C7 显式阻断由 5 项降至 **4 项**（`ready_for_formal_gate = false`），刷新 [R36_C6_C7_PREFLIGHT_BASELINE.md](R36_C6_C7_PREFLIGHT_BASELINE.md)。下一步推进剩余 5 个 `r34_unique_pending_r36_upgrade` 目录（优先 B01 `commissioning_mandate` + `service_account_mapping`）升级至 r36 规范包，并准备 AP00 依赖锁以解除 2 个宿主第三方依赖阻断。

[CT594 C4 B20 兼容演进、场景评估与生产治理独立存储（`post_freeze_governance_r36`）](../CT594_R36_C4_B20_POST_FREEZE_GOVERNANCE.md)
`accepted`（阶段 C/D / B20 补齐，清零全仓 C4 `pending`）。新建第 29 个 `r36_canonical` 包 `spec/contract/source_inputs/post_freeze_governance_r36/`，严格按原 owner 分离建立 `CompatibilityEvolutionStore`、`ScenarioEvaluationStore`、`ProductionGovernanceStore` 三个独立 SQLite 存储（与 `BP05 Kernel Freeze Authority` 严格分离，固化 `kernel_frozen=False`/`formal_gate_executed=False`/`deployment_executed=False`/`production_ready=False`/`production_approved=False`，复用 `shared_store_r36.sqlite_tx`、自包含摘要验真与跨 store 消费校验），一次性迁移 B20 最后 3 项旧候选，实现全仓 110 项旧候选 `pending_c4_r36_migration` **清零（3→0，总账 `68 core / 33 partial / 0 pending / 7 reference_only / 2 excluded`）**；双版 Python 21/21 OK，独立首审 P1/P2=0/0。下一步推进 **CT595（全 29 包同版本 C6 Conformance 并发分片实跑与 C7 预检基线刷新，验证 `c4_pending_candidates` 阻断清零）**。

[CT593 C4 B15/B16/B17 资源交接、可靠性 Profile、观测策略与平台可运维存储（`operability_reliability_r36`）](../CT593_R36_C4_B15_B16_B17_OPERABILITY_AND_RELIABILITY.md)
`accepted`（阶段 C/D / B15–B17 补齐）。新建第 28 个 `r36_canonical` 包 `spec/contract/source_inputs/operability_reliability_r36/`，严格按原 owner 分离建立 `ResourceHandoffStore`、`ReliabilityProfileStore`、`ObservabilityPolicyStore`、`PlatformOperabilityStore` 四个独立 SQLite 存储（复用 `shared_store_r36.sqlite_tx`、自包含摘要验真、全入口强绑定 `lineage_ref`、终态不可逆、单调序号与不可变负向标志），一次性迁移 B15/B16/B17 剩余全部 4 项旧候选（`pending_c4_r36_migration` 7→3，总账 `65 core / 33 partial / 3 pending / 7 reference / 2 excluded`，B15/B16/B17 全部清零）；双版 Python 22/22 OK，独立首审 P1/P2=0/0。下一步推进 **CT594（B20 后置阶段规则 3 项，实现全仓 C4 `pending` 归零）**，随后执行 **CT595（全 29 包 C6/C7 基线刷新）**。

[CT592 C4 B14 内容解释安全与 Skill 安全独立存储（`safety_guards_r36`）](../CT592_R36_C4_B14_INTERPRETATION_AND_SKILL_SAFETY.md)
`accepted`（阶段 C/D / B14 补齐）。新建第 27 个 `r36_canonical` 包 `spec/contract/source_inputs/safety_guards_r36/`，严格按原 owner 分离建立 `ContentInterpretationSafetyStore` 与 `SkillSafetyStore` 两个独立 SQLite 存储（复用 `shared_store_r36.sqlite_tx`、自包含摘要验真、`risk_flags` 非空禁止 `safe`、禁止自发扫描证据、消费受保护 B07 `SkillDefinition` 且不替代 B03/B13），一次性迁移 B14 剩余全部 2 项旧候选（`pending_c4_r36_migration` 9→7，总账 `61 core / 33 partial / 7 pending / 7 reference / 2 excluded`，B14 清零）；双版 Python 21/21 OK，独立首审 P1/P2=0/0。下一步推进 **CT593（B15/B16/B17 运维与可靠性 4 项）** 与 **CT594（B20 后置阶段规则 3 项，将 `pending` 清零）**。

[CT591 C4 B08 Module/Skill 生命周期与受限测试准入资格存储（`module_lifecycle_r36`）](../CT591_R36_C4_B08_MODULE_SKILL_LIFECYCLE_AND_TEST_QUALIFICATION.md)
`accepted`（阶段 C/D / B08 补齐）。新建第 26 个 `r36_canonical` 包 `spec/contract/source_inputs/module_lifecycle_r36/`，严格按原 owner 分离建立 `ModuleLifecycleStore`、`SkillLifecycleStore`、`TestAdmissionQualificationStore` 三个独立 SQLite 存储（复用 `shared_store_r36.sqlite_tx`、自包含摘要验真、零公开扩展目标基线、无提前正式激活），一次性迁移 B08 剩余全部 3 项旧候选（`pending_c4_r36_migration` 12→9，总账 `59 core / 33 partial / 9 pending / 7 reference / 2 excluded`，B08 清零）；双版 Python 21/21 OK，独立首审 P1/P2=0/0。下一步继续清零最后 9 项 `pending`（B14 2 项、B15/B16/B17 4 项、B20 3 项），随后刷新全量 C6/C7 基线。

[CT590 C4 B07 Capability/Offering/Selection/Skill/Transformation 规范治理存储（`capability_governance_r36`）](../CT590_R36_C4_B07_CAPABILITY_OFFERING_SELECTION_SKILL_TRANSFORMATION.md)
`accepted`（阶段 C/D / B07 补齐）。新建第 25 个 `r36_canonical` 包 `spec/contract/source_inputs/capability_governance_r36/`，严格按原 owner 分离建立 `CapabilityRegistryStore`、`TransformationAuthorityStore`、`OfferingStore`、`SelectionStore`、`CapabilityOperationStore` 五个独立 SQLite 存储（复用 `shared_store_r36.sqlite_tx`、自包含摘要验真、确定性 `(priority, offering_identity)` 选择、消费端 `verify_selection_consumption` 与声明操作校验），一次性迁移 B07 剩余全部 6 项旧候选（`pending_c4_r36_migration` 18→12，总账 `56 core / 33 partial / 12 pending / 7 reference / 2 excluded`，B07 清零）；双版 Python 22/22 OK，独立终审 0/0/0。下一步继续清零最后 12 项 `pending`（优先 B08 3 项 + B14 2 项 + B15/B16/B17 4 项 + B20 3 项）。

[CT589 C4 B05 Context 修订、History Cut 发行与父子联合源绑定存储（`context_r36`）](../CT589_R36_C4_B05_CONTEXT_AND_HISTORY_CUT_STORE.md)
`accepted`（阶段 C/D / B05 补齐）。新建第 24 个 `r36_canonical` 包 `spec/contract/source_inputs/context_r36/`，在 `BP01 Context Authority` 唯一事实写入边界下实现 `ContextHistoryStore` 本地 SQLite 存储（复用 `shared_store_r36.sqlite_tx`、消费 B13 `DataHandlingDecision` 受保护当前决策、强校验 `HistoryCut` 写路径有效期窗与 `ParentJointBinding` 同工单联合绑定），一次性迁移 B05 剩余全部 7 项旧候选（`pending_c4_r36_migration` 25→18，总账 `50 core / 33 partial / 18 pending / 7 reference / 2 excluded`，B05 零 `pending`）；双版 Python 27/27 OK，独立终审 0/0/0。下一步可推进 **CT590（B07 Capability/Offering/Selection/Skill/Transformation 6 项 `pending`）** 或刷新全 24 包 C6/C7 基线。

[CT588 C4 B00 规范身份、Lineage、表面声明、适用性与跨边界组合原语（`foundation_r36`）](../CT588_R36_C4_B00_FOUNDATION_PRIMITIVES_AND_SURFACES.md)
`accepted`（阶段 C/D / B00 补齐）。新建第 23 个 `r36_canonical` 零事实 writer 共享原语包 `spec/contract/source_inputs/foundation_r36/`，一次性迁移 B00 全部 5 项旧候选（`identity_v1`、`lineage_v1`、`surface_v1`、`applicability_v1`、`composition_v1`，`pending_c4_r36_migration` 30→25，总账 `43 core / 33 partial / 25 pending / 7 reference / 2 excluded`），固化无通配符 `Ref`、双边界按 `.identity` 隔离、`A01–A08` 90 天弃用窗口与零 `public_extension_stable` 目标、三值适用性与显式跨 owner 边界包自包含摘要校验；双版 Python 25/25 OK，独立终审 0/0/0。下一步继续按首个业务闭环推进剩余 C4 缺失域（优先 `B05` Context/History cut 7 项或刷新全 23 包 C6/C7 基线）。

[CT587 C4 B13 数据处理、隐私访问、数据生命周期与导出治理规范实现（`data_handling_r36`）](../CT587_R36_C4_B13_DATA_HANDLING_PRIVACY_LIFECYCLE_EXPORT.md)
`accepted`（阶段 C/D / B13 补齐）。新建第 22 个 `r36_canonical` 包 `spec/contract/source_inputs/data_handling_r36/`，严格按原 owner 分离建立 `DataHandlingStore`、`PrivacyAccessStore`、`DataLifecycleStore`、`ExportGovernanceStore` 四个独立 SQLite 权威存储（全部复用 `shared_store_r36.sqlite_tx`、自包含摘要封存验真与 `lineage_ref` 强绑定），迁移 B13 全部 4 项旧候选（`pending_c4_r36_migration` 34→30，总账 `38 core / 33 partial / 30 pending / 7 reference / 2 excluded`），并实证四权威协作及与 `observation_r36` 脱敏字段合流；双版 Python 28/28 OK，独立终审 0/0/0。下一步继续按首个业务闭环推进剩余 C4 缺失域（优先 `B00` 基础原语 / `B01` Lineage 升级 / `B05` Context）。

[CT586 C4 B18 客户端执行观察与恢复派生视图（`observation_r36`）与四阶段首个业务闭环贯通](../CT586_R36_C4_B18_CLIENT_OBSERVATION_PROJECTOR.md)
`accepted`（阶段 C/D / B18 补齐与四阶段闭环贯通）。新建第 21 个 `r36_canonical` 包 `spec/contract/source_inputs/observation_r36/`（只派生、零 SQLite 写入），将 B18 全部 10 项旧候选迁入规范 `r36`（`pending_c4_r36_migration` 44→34，总账 `34 core / 33 partial / 34 pending / 7 reference / 2 excluded`），基于 BP01 `_apply_step` 只读确定性重放实现整树观察、cut 重连、保护意图投影、可见性过滤与非结算 `ClientAckRecord`，端到端串联 `Admission → TwoTierGrant → ExecutionLifecycle → ClientObservation`；双版 Python 40/40 OK，独立终审 0/0/0。下一步继续按首个业务闭环推进剩余 C4 缺失域（优先 `B13` DataHandling / `B00` 基础原语 / `B05` Context）。

[CT585 C6 大包按模块并发分片执行与清零 `conformance_failed_packages:1`](../CT585_R36_C6_SHARDED_CONFORMANCE_AND_ZERO_FAIL.md)
`accepted`（阶段 D / C6 性能收口与阻断 #1 清零）。为 `conformance_runner.py` 增加顶层多模块并发分片执行并吸收 CT584 两项 P3，实跑全 20 包 CPython 3.13.16 同版本基线（总耗时 `2m46s`）：`contract_subject_r36` 245/245 全绿，全仓达成 **18/20 `passed`（1,046 项全绿）/ 0 `failed` / 2 `blocked_host_dependency`（77 项，总计 1,123 项）**，C7 显式阻断由 6 项降至 **5 项**；双版 Python 19/19 OK，独立首审 P1/P2=0/0。下一步按剩余 5 项阻断推进首个业务闭环缺失 C4 域（`B00/B01/B13/B18`）与 AP00 工作区/依赖锁预备。

[CT584 C7 `ContractArtifactGate` 预检评估器与全 20 包 C6 实跑基线报告](../CT584_R36_C7_GATE_PREFLIGHT_AND_FULL_C6_BASELINE.md)
`accepted`（阶段 D / C7 预检桥接与 C6 全量基线）。在 `contract_closure_r36/` 新增 `gate_preflight.py` 与 `test_gate_preflight.py`，实现 fail-closed 的 C7 `ContractArtifactGate` 预检评估器，并在 CPython 3.13.16 下完成全 20 个 `r36_canonical` 包同版本 C6 实跑，沉淀 [R36_C6_C7_PREFLIGHT_BASELINE.md](R36_C6_C7_PREFLIGHT_BASELINE.md)（17 `passed` / 2 `blocked_host_dependency` / 1 `failed` 超时，共 878 测试，6 项显式 C7 阻断，`ready_for_formal_gate=false`）；双版 Python 18/18 OK，独立首审 P1/P2=0/0（7 组红队绕过零穿透）。下一步推进 **CT585（优化 `conformance_runner.py` 支持按模块分片执行以清零 `contract_subject_r36` 单进程超时，并同步推进首个业务闭环缺失 C4 域 `B00/B01/B13/B18`）**。

[CT583 C6 同版本 Conformance 运行器与结构化证据汇总（`contract_closure_r36`）](../CT583_R36_C6_CONFORMANCE_RUNNER_AND_EVIDENCE.md)
`accepted`（阶段 D / C6 同版本 Conformance 引擎）。在 `contract_closure_r36/` 新增 `conformance_runner.py` 与 `test_conformance_runner.py`，执行前后双重锁验同一 `manifest_digest`，从 `stderr` 末尾精确解析 `tests_run`/`failures`/`errors`/`skipped`，仅在零断言失败且全部错误均为外部第三方 `ModuleNotFoundError` 时归类 `blocked_host_dependency`，强制拒绝全跳过伪报 `passed` 与子集伪造 `overall_status='passed'`；双版 Python 16/16 OK，独立终审 0/0/0。下一步可推进 **CT584（C7 `ContractArtifactGate` 评估输入桥接与全 20 包双版 C6 实跑基线报告）** 或继续按首个业务闭环补齐剩余 C4 缺失域（`B00/B01/B13/B18`）。

[CT582 C5 自包含内容闭包与无 Git `ContractManifest` 生成/校验器（`contract_closure_r36`）](../CT582_R36_C5_SELF_CONTAINED_CLOSURE_MANIFEST.md)
`accepted`（阶段 D / C5 自包含内容闭包引擎）。新建第 20 个 `r36_canonical` 包 `spec/contract/source_inputs/contract_closure_r36/`，基于 `contract_subject_r36.subject.accepted_blueprint` 与 20 个规范包构建无 Git 确定性 `ContractManifest` 候选生成/校验器（强制精确键集、规范升序、严格 `int` 类型、逐级祖先符号链接防逃逸、C4 台账强校验及不可变负向成熟度标志）；实证在无 `.git` 且无 `candidates/` 的隔离副本中解析出与主仓逐字节一致的 `manifest_digest`，双版 Python 13/13 OK，独立终审 0/0/0。下一步推进 **CT583（C6 同版本 Conformance 运行器与结构化证据汇总）**，并持续推进剩余 C4 缺口与 C7 正式 Gate 前置。

[CT581 C4 B02 BP03 `WorkOrderAdmissionStore`（`admission_r36`）与首个业务闭环前置链贯通](../CT581_R36_C4_BP03_WORKORDER_ADMISSION_STORE.md)
`accepted`（阶段 C→D / C4 B02 补齐）。新建第 19 个规范 `r36_canonical` 包 `spec/contract/source_inputs/admission_r36/`（迁移旧 `admission_v1`，B02 闭合，总账更新为 `29 core / 28 partial / 44 pending / 7 reference / 2 excluded`），基于 `shared_store_r36.sqlite_tx` 实现 BP03 `WorkOrderAdmissionStore`（`admitted/rejected/unresolved` 三值封闭、三方边界收缩、激活窗校验、幂等/预期缺失/撤回与提交前 `_history` 复验），端到端贯通 `WorkOrderAdmissionStore → TwoTierGrantStore → ExecutionLifecycleStore` 3 独立 SQLite 存储；双版 Python 30/30 OK，独立终审 0/0/0。下一步转入阶段 D（C5 自包含内容闭包与无 Git `ContractManifest` → C6 同版 Conformance → C7 正式 Gate）。

[CT580 C4 全仓 18 个规范 `*_r36` 包 SQLite 事务层 100% 统一与裸事务禁止护栏（收尾 F-12）](../CT580_R36_C4_COMPLETE_SQLITE_TX_UNIFICATION.md)
`accepted`（阶段 C / C4 结构收债收尾）。将剩余 6 个 `r36_canonical` SQLite 模块（`approval_use_r36`、`assessment_environment_r36`、`evidence_trust_r36`、`memory_r36`、`provider_r36`、`witness_scenario_r36`）全部迁至 `shared_store_r36.sqlite_tx.existing_conn_transaction`（新增 `error_factory` 完整保留 `ReservationRejected` 与 `s.Rejection` 领域异常），并在 `test_c4_selection_integrity.py` 固化全仓 18 个规范包零裸写 `BEGIN`/`executescript` 护栏；受影响套件双版 Python 实跑全绿（`shared_store_r36` 9/9、`assessment_environment_r36` 122/122、`evidence_trust_r36` 61/61、`approval_use_r36` 128/128、`provider_r36` 178/178、`memory_r36/tests/test_memory_tx.py` Py3.13 19/19），独立终审 P1/P2=0/0（本机缺 `cbor2` 致 `witness_scenario_r36/tests/` 未实跑已记入剩余风险）。阶段 C 结构收债（F-12 事务层）已 100% 收口，下一步进入阶段 D（C5 自包含内容闭包与无 Git `ContractManifest` → C6 同版 Conformance → C7 正式 Gate）或按首个业务闭环优先补齐 `B00/B01/B02/B13/B18`。

[CT579 C4 110 个旧候选与 27 个 `source_inputs/` 唯一现行实现选定与机器自检](../CT579_R36_C4_CANDIDATE_CONSOLIDATION_AND_SELECTION.md)
`accepted`（阶段 C / C4 唯一现行实现选定）。建立 [110 候选选定总账](traceability/r36_c4_candidate_selection.csv)（`28 core / 28 partial / 45 pending / 7 reference / 2 excluded`）、[27 目录分层清单](traceability/r36_c4_source_inputs_inventory.csv)（`18 r36_canonical / 1 r36_superseded / 3 r34_superseded / 5 r34_pending`）与 [C4 选定报告](R36_C4_IMPLEMENTATION_SELECTION.md)；双版 Python 自检 8/8 OK（验证零反向导入旧目录、零导入 `candidates` 与零 Python 3.10+ 语法不兼容），独立审查 P1/P2=0/0（2 项 P3 已吸收复测）。下一步收尾剩余 6 个 SQLite 模块迁入 `shared_store_r36` 或按首个业务闭环优先推进剩余 C4/C5 闭包。

[CT578 C4 抽取全仓共享受控 SQLite 事务与规范 JSON/摘要层（收债 F-12）](../CT578_R36_C4_SHARED_SQLITE_TRANSACTION_LAYER.md)
`accepted`（阶段 C / C4 结构收债）。新建 `spec/contract/source_inputs/shared_store_r36/sqlite_tx.py` 并迁移 7 个核心 r36 SQLite 存储模块（联动 CT572–CT575 全部 4 个包），同时补齐 `test_content_safety_store.py` WAL 显式 `PRAGMA main.synchronous = FULL`；受影响套件双版 Python（3.9.6 / 3.13.16）各 250/250 全绿（核心 10 套件 68/68 + `workspace_writer_r36` 182/182），独立审查 P1/P2=0/0（4 项 P3 建议已吸收并复测）。下一步继续阶段 C 剩余结构收债与 110 候选归并，随后推进 C5–C7 收口。

[CT577 C4 全仓 `source_inputs/` Python 3.9 与 3.13 双版本运行基线统一](../CT577_R36_C4_PYTHON_BASELINE_UNIFICATION.md)
`accepted`（阶段 C / C4 运行时基线统一）。为 12 个模块补齐 `from __future__ import annotations` 并改造 3 处 `zip(strict=True)`，全仓 26 目录 310 个 `.py` 文件 Python 3.10+ AST 不兼容清零；`approval_use_r36`（128/128）与 `provider_r36`（178/178）双版全绿，`workspace_writer_r36`（Py3.13 182/182）全绿，独立终审 P1/P2=0/0（3 项宿主环境/旧 libsqlite3 差异已记录）。下一步推进 CT578（抽取共享 SQLite/规范 JSON 层，关闭 F-12）。

[CT576 r36 全域 15 成员 / 60 ADR 双向 C2 收口核验与 125 条引文差集清零](../CT576_R36_C2_FULL_DOMAIN_BIDIRECTIONAL_AUDIT.md)
`accepted`（Repository C2 收口核验）。独立机器复算 15 成员 8,113 非空行与 19 张 `r36*_sources.csv` 精确分区，清零 CT459 125 条引文差集（95 结构 + 30 已路由，0 未路由），确认 60/60 有效 ADR 全覆盖与 5 项 R1→R2 传递影响闭环，独立终审 P1/P2=0/0。下一步转入阶段 C（C4 实现归并与结构收债）。 [C2 全域收口核验报告](R36_C2_FULL_DOMAIN_CLOSEOUT_AUDIT.md)

[CT575 r36 Artifact 安全扫描谓词与资格消费门控](../CT575_R36_ARTIFACT_SCAN_AND_ELIGIBILITY.md)
`accepted`（有限 C3）。建 BP03R3 `ArtifactScanStore` 与 BP02 `ArtifactEligibilityStore` 双独立 SQLite 存储，关闭 G3 产物侧；覆盖 F5–F8 自验证扫描摘要、完整 `ArtifactRevision` 槽位键、受保护 BP03R2 DataHandling 帧验签、输出/策略漂移阻断与跨主体隔离；双版 Python 12/12 OK，独立终审 0/0/0。至此阶段 A 全部 5 片（CT571–CT575）完成，下一步转入阶段 B（C2 全域双向收口）与阶段 C（C4 实现归并）。

[CT574 r36 BP03 两级 Grant（WorkOrder → AgentRun）发行、单调收缩与撤销](../CT574_R36_TWO_TIER_CAPABILITY_GRANT.md)
`accepted`（有限 C3）。建 BP03 `TwoTierGrantStore`，关闭 G1 的 BP03 侧；覆盖全维度严格单调收缩、同键槽位原子认领、整条祖先链逐层无漂移校验与商业来源逻辑身份绑定、父撤销阻断子消费及受保护历史恢复；双版 Python 13/13 OK，独立终审 0/0/0。后继推进阶段 A 最后一项子片 CT575（Artifact 资格消费与安全门控）。

[CT573 r36 F07 资源清理、受授权执行、独立释放证据与未知清理阻复用](../CT573_R36_RESOURCE_CLEANUP_AND_RELEASE_PROOF.md)
`accepted`（有限 C3）。建 BP04 Resource Lifecycle 与 Dispatch Reliability 双独立 SQLite 存储，关闭 `member08` 清理执行空白；覆盖两阶段 BP03 授权、Binding/Admission 分离事务、单次派发与 `admission_ref` 唯一认领、冲突物理观察粘性保留、充分释放证据对账与未知清理阻复用；双版 Python 12/12 OK，独立终审 0/0/0。后继补齐阶段 A 剩余两项专项子片（r36 BP03 两级 Grant 发行/收缩与 Artifact 资格消费）后转入阶段 B/C。

[CT572 r36 F04 技术用量、冲正、Budget 与 Settlement 独立存储](../CT572_R36_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md)
`accepted`（有限 C3）。建 BP03R1 Usage/Budget/Settlement 三个独立 SQLite 存储与 BP04 原子应用边界，覆盖 `member05` 全部 15 项必测失败义务、未知派发阻断释放、等待窗到期不将未知转零及非商业写边界；双版 Python 14/14 OK，独立终审 0/0/0。后继按阶段 A 推进 CT573（F07 资源清理与释放证据）。

[CT571 r36 F01 WorkOrder 与 AgentRun 创建、终态及取消控制收敛](../CT571_R36_EXECUTION_LIFECYCLE_AND_CONTROL.md)
`accepted`（有限 C3）。建 BP01 本地 SQLite `ExecutionLifecycleStore`，覆盖 `WorkOrder`/`AgentRun` 独立边界、单归属隔离、子树派生、持久单调取消标记与 `root -> WorkOrder` 同步、暂停/恢复受控跃迁、显式 `unresolved` 阻断伪终态与受保护恢复；双版 Python 17/17 OK，独立终审 0/0/0。后继按阶段 A 推进 CT572（F04 用量/预算/结算）与 CT573（F07 资源清理）。

[CT570 r36 C2/C3 全域收口缺口总账与后续切片路线](../CT570_R36_C2_C3_CLOSEOUT_GAP_LEDGER.md)
`accepted`（Repository 收口规划）。核 15 成员/60 ADR、21 模块（148 生产/26,798 行/150 测试/13 写事务/4 个 Py3.10+ 目录）与首个业务闭环 8 项靶子缺口；按阶段 A 优先推进 CT571（F01 WorkOrder/AgentRun）、CT572（F04 用量账务）与 CT573（F07 资源清理）。 [收口缺口总账](R36_C2_C3_CLOSEOUT_GAP_LEDGER.md)

[CT569 r36 冻结决定的 BP04 受保护发布与 BP02 消费](../CT569_R36_KERNEL_FREEZE_PUBLICATION_AND_CONSUMPTION.md)
`accepted`（有限 C3）。核 BP05 受保护发布意图读取、BP04 独立发布流与 BP02 精确空目标消费、幂等、撤回及回滚恢复。后继核冻结后正式 Module 准入、部署资格与生产批准链。

[CT568 r36 内容安全 WAL 快照隔离与 Outbox 读取结算隔离修复](../CT568_R36_SAFETY_WAL_AND_OUTBOX_ISOLATION.md)
`accepted`（有限 C3 缺陷修复）。修复 `ContentSafetyStore` 文件库 WAL 旧快照钉死与表集合校验，阻断 `history()` 绕过 `outbox_history` 与 `settle()` 复用 outbox 授权。

[CT567 r36 内联证据验证的准入前置与跨帧引用唯一性修复](../CT567_R36_INLINE_EVIDENCE_FRAME_ISOLATION.md)
`accepted`（有限 C3 缺陷修复）。收紧 `verify_inline` 目标身份去重、跨帧读取引用唯一性与全帧准入前置校验。

[CT566 r36 共享底层授权与证据信任存储 P2 缺陷修复](../CT566_R36_SHARED_LAYER_P2_FIXES.md)
`accepted`（有限 C3 缺陷修复）。修复 SQLite 异常穿透、跨 allocation 错配错误码与 `PolicyStore` 持久化/表集合校验。

[CT565 r36 Workspace 事务回滚与交付授权决策隔离修复](../CT565_R36_WORKSPACE_TX_AND_DECISION_ISOLATION.md)
`accepted`（有限 C3 缺陷修复）。补齐 `_sqlite_transaction` 显式回滚与隔离校验，阻断发布/收件跨尝试复用授权决策。

[CT564 r36 冻结决定存储的历史引用一致性与事务回滚修复](../CT564_R36_KERNEL_FREEZE_HISTORY_CONSISTENCY.md)
`accepted`（有限 C3 缺陷修复）。修复 `commit`/`revoke`/`recover` 历史引用版本冲突漏检、补齐显式回滚与隔离校验并关闭 CT563 README P3。

[CT563 r36 冻结决定的撤回与当前消费](../CT563_R36_KERNEL_FREEZE_REVOCATION.md)
`accepted`（有限 C3）。核冻结决定当次使用、撤回、同事务通知和历史保持。
后继核 BP04 的受保护发布与 BP02 消费。

[CT562 r36 独立冻结决定的本地提交](../CT562_R36_KERNEL_FREEZE_DECISION_COMMIT.md)
`accepted`（有限 C3）。核授权提交、原子发布意图和历史读取。
后继核撤回后续消费及 BP04 投递。

[CT561 r36 独立冻结决定的 Gate 输入](../CT561_R36_KERNEL_FREEZE_DECISION_GATE_INPUTS.md)
`accepted`（有限 C3）。以独立决定读取目的核八项前置、KernelFreezeGate 结果和证据。
后继核独立决定授权、提交与重放。

[CT560 r36 首个 Kernel 基线的迁移适用性](../CT560_R36_FIRST_KERNEL_BASELINE.md)
`accepted`（有限 C3）。核首版排除证明、剩余义务与八项前置。
后继核完整主体内容和独立冻结决定的精确消费。

[CT559 r36 KernelFreezeGate 的八项前置结果](../CT559_R36_KERNEL_FREEZE_PREDECESSORS.md)
`accepted`（有限 C3）。核同一 Kernel 的八项前置、当次 head 与逐义务证据。
后继核完整主体内容、非空资格与独立冻结决定的精确消费。

[CT558 r36 Workspace 传输和收件的受保护观察](../CT558_R36_WORKSPACE_DELIVERY_OBSERVATIONS.md)
`accepted`（有限 C3）。核传输、确认和收件的精确观察，以及本机丢响应恢复。
后继核选定目标环境的发行方、传输、合法读取和恢复证据。

[CT557 r36 同一次 Workspace 合并的双路发布](../CT557_R36_WORKSPACE_OUTBOX_DESTINATIONS.md)
`accepted`（有限 C3）。核两路随同一次合并持久提交及一路离线时的独立结算。
后继核目标环境传输、恢复和原 owner 生命周期。

[CT556 r36 Workspace Context 的事务 Outbox](../CT556_R36_WORKSPACE_CONTEXT_OUTBOX.md)
`accepted`（有限 C3）。核选定 Outbox 随 Context 合并提交及发布方精确消费。
后继核同源双路发布规则、实际传输及接收方原生命周期。

[CT555 r36 Workspace 发布日志的独立恢复检查点](../CT555_R36_WORKSPACE_DELIVERY_CHECKPOINT.md)
`accepted`（有限 C3）。核已记录派发的日志不能被同身份旧快照重置。
后继核目标环境的传输、恢复和接收方原生命周期。

[CT554 r36 Workspace 发布确认与响应丢失恢复](../CT554_R36_WORKSPACE_PUBLICATION_RECEIPTS.md)
`accepted`（有限 C3）。核独立发布确认、冲突及本地交付和恢复。
后继核真实传输、备份恢复和原 owner 生命周期。

[CT553 r36 Workspace 完成消息的发布与接收证据](../CT553_R36_WORKSPACE_DELIVERY_EVIDENCE.md)
`accepted`（有限 C3）。核消息、发布和接收尝试以及最终结算的绑定。
后继接发布确认和真实传输证据，并核原 owner 生命周期。

[CT552 r36 Workspace 合并发布与两方本地结算](../CT552_R36_WORKSPACE_COMPLETION_SETTLEMENT.md)
`accepted`（有限 C3）。核 Context 持久完成信息分别被两个独立 owner 拉取与结算。
后继核原生发布尝试、受保护接收和两方原生命周期。

[CT551 r36 Workspace 端点安装与本地写入顺序](../CT551_R36_WORKSPACE_LOCAL_FENCE_ORDER.md)
`accepted`（有限 C3）。核一个端点的持久水位与 Context 写入在同一事务序列生效。
后继核 Context 提交意图与 Execution、Resource 的独立收件及结算。

[CT550 r36 Workspace 合并的 Context 本地提交](../CT550_R36_WORKSPACE_CONTEXT_MERGE_COMMIT.md)
`accepted`（有限 C3）。核一个合并的 Context 自有事务、撤回次序、故障回滚和历史恢复。
后继核作用域安装与写入顺序，以及实际发布和原 owner 结算。

[CT549 r36 Workspace 合并端点的权威输入复验](../CT549_R36_WORKSPACE_ENDPOINT_AUTHORITY_CHECKS.md)
`accepted`（有限 C3）。在合并前置后核当前 assignment、两类准入、holder Binding 和端点的原观察签名。
后继核受保护提交边界的当前输入、同键撤销、端点水位、写入与恢复次序。

[CT548 r36 Workspace 合并的双来源当前性复验](../CT548_R36_WORKSPACE_SOURCE_CURRENT_RECHECK.md)
`accepted`（有限 C3）。扩展披露比较在两次读后分别核原来源当前记录及新签名。
后继核端点的原当前 assignment、两类准入和端点顺序。

[CT547 r36 Workspace 合并的 BP01 持久来源读取](../CT547_R36_WORKSPACE_CONTEXT_SOURCE_STORE.md)
`accepted`（有限 C3）。使用 SQLite 一次读当前披露切点与其贡献记录。
后继在合并消费边界独立复验原输入及实际端点证据。

[CT546 r36 Workspace 合并的 Context 贡献披露](../CT546_R36_WORKSPACE_CONTEXT_DISCLOSURE.md)
`accepted`（有限 C3）。核同一次受保护 BP01 查询的贡献治理头、声明角色和优先级。
后继核 BP01 原服务的原来源、当前状态与合并动作前的真实复核。

[CT545 r36 Workspace 合并的 Context 来源追溯](../CT545_R36_WORKSPACE_CONTEXT_SOURCE_TRACE.md)
`accepted`（有限 C2）。核 BP01 原切点、治理头、声明角色及优先级。
后继把同一次 BP01 受保护披露接入治理头比较和 CT543 角色／优先级比较。

[CT544 r36 Workspace 内容安全决定的持久当前头](../CT544_R36_WORKSPACE_SAFETY_DECISION_HISTORY.md)
`accepted`（有限 C3）。核内容安全决定的本地提交、历史回放和受保护当前读取。
后继核 Context 来源实际查询、目标环境中原服务和信任配置及实际动作边界。

[CT543 r36 Workspace 内容安全观察的受保护读取](../CT543_R36_WORKSPACE_SAFETY_SOURCE_READS.md)
`accepted`（有限 C3）。分开核对两条读取准入、原披露和证据字节。
后继核原 owner 当前查询及目标环境信任配置和动作边界。

[CT542 r36 Workspace 内容安全的内容角色与当次有效性](../CT542_R36_WORKSPACE_CONTENT_SAFETY_CURRENT.md)
`accepted`（有限 C3）。核原角色、优先级、动作时间与唯一当前头。
后继核 BP01 原观察和 Content Safety 当前头的可信来源与合法读取。

[CT541 r36 Workspace 合并的 ContentSafetyDecision](../CT541_R36_WORKSPACE_CONTENT_SAFETY.md)
`accepted`（有限 C3）。核同一次 Workspace 合并的原生内容安全决定和三项独立前驱。
后继核该决定的原内容角色、优先级及当次有效性、可信来源和合法读取。

[CT540 r36 Workspace 合并的 Handling 谓词](../CT540_R36_WORKSPACE_HANDLING_PREDICATES.md)
`accepted`（有限 C3）。核各适用原谓词、同一分类覆盖及拒绝与未知分支。
后继核原生 ContentSafetyDecision 的 `satisfied` 与适用 privacy、lifecycle、export 原引用，
并核原规则和谓词证据的可信来源、实际适用性及合法读取。

[CT539 r36 Workspace 合并的 Handling 分类覆盖](../CT539_R36_WORKSPACE_HANDLING_COVERAGE.md)
`accepted`（有限 C3）。核同一次合并的 Handling 内容、范围和逐贡献当前分类观察。
后继把适用的 privacy、lifecycle、export 及 content-safety 谓词核到相同分类覆盖，
并验证内容不一致的拒绝和未知分支。分类原证据、来源认证和合法读取按原 owner 验收。

[CT538 r36 Workspace 合并动作前置](../CT538_R36_WORKSPACE_MERGE_PRECONDITIONS.md)
`accepted`（有限 C3）。组合当次授权、Context 前置和端点顺序。
后继核原 Handling 表示、环境及分类覆盖，并核各观察的可信来源与合法读取。

[CT537 r36 Workspace 端点顺序与 fencing 覆盖](../CT537_R36_WORKSPACE_ENDPOINT_ORDER.md)
`accepted`（有限 C3）。核逐端点确认、单端点动作顺序和较早提交回执。
后继核实际动作处的原当前授权与 Workspace 前置，以及各端点的可信顺序来源。

[CT536 r36 Workspace 单次合并的准入引用](../CT536_R36_WORKSPACE_MERGE_ADMISSIONS.md)
`accepted`（有限 C3）。比较三个原 owner 的合并引用及精确历史回放。
后继核合并动作所需的原当前输入、精确端点的顺序证据及其失败路径。

[CT535 r36 Workspace 单次合并验收追溯](../CT535_R36_WORKSPACE_WRITER_CASE_TRACE.md)
`accepted`（有限 C2）。核 18 项架构案例、共同前置、owner 提交和旧候选迁移。
后继核同一 merge 的精确 assignment、work admission 与 Lease-use 引用及失败关系。

[CT534 r36 派发证据的受保护读取](../CT534_R36_DISPATCH_SOURCE_DISCLOSURE.md)
`accepted`（有限 C3）。准入认证后逐次核对两个合成来源的返回字节。
后继沿原签发与派发边界核实际披露和动作前置。精确来源授信、实际动作和执行证据按相应阶段验收。

[CT533 r36 派发读取准入的独立认证](../CT533_R36_DISPATCH_READ_ATTESTATIONS.md)
`accepted`（有限 C3）。分别核两条读取准入各四项的合成证明。
后继核实际披露及动作边界所需的选择、来源与证据。

[CT532 r36 派发证据的普通读取准入](../CT532_R36_DISPATCH_SOURCE_READ_ADMISSION.md)
`accepted`（有限 C3）。两份合成观察分别绑定读取前置和同一次派发请求。
下一步核独立认证的准入证据、原 owner 实际披露及动作边界。

[CT531 r36 派发证明的当前签发信任](../CT531_R36_DISPATCH_SOURCE_TRUST.md)
`accepted`（有限 C3）。分别绑定和复读政策与 Handling 的当前签发信任。
后继核原来源的合法读取和实际动作前置。

[CT530 r36 派发准备的原观察证明](../CT530_R36_DISPATCH_SOURCE_PROOFS.md)
`accepted`（有限 C3）。两份合成观察分别验证并绑定一次派发请求，随后复读本地 OAD cut。
后继沿原 owner 核当前 trust、合法读取及实际动作前置。

[CT529 r36 派发准备的 Handling 适用性](../CT529_R36_OAD_HANDLING_APPLICABILITY.md)
`accepted`（有限 C3）。核普通派发的选定政策、当次适用性及 Handling 引用。
后继核政策和 Handling 的原来源证据，以及消费边界的当次核验。

[CT528 r36 OAD 消费的 Handling 判定](../CT528_R36_OAD_HANDLING_OUTCOME.md)
`accepted`（有限 C3）。核独立选定的 Handling、同一用途及当次 `allowed` 判定。
适用性出处、真实 DHA 来源和跨 owner 当前性继续各自验收。

[CT527 r36 OAD 必需当前输入复核](../CT527_R36_OAD_REQUIRED_CURRENT_INPUTS.md)
`accepted`（有限 C3）。本地 OAD 比较及派发准备核独立选定的必需原输入。

[CT526 r36 BP03 职责分派与跨阶段授权追溯](../CT526_R36_BP03_AUTHORITY_BOUNDARY_TRACE.md)
`accepted`（有限 C2）。核 member04 六项职责分派和五个 F5 案例，关联 core 与 OAD/use 原表。

[CT525 r36 直接前置观察有效期回归](../CT525_R36_PREDECESSOR_EXPIRY_REGRESSION.md)
`accepted`（有限 C3）。核两个直接前置的过期且过时使用观察拒绝，两版定向各 7/7。

[CT524 r36 Witness 混合判定回归](../CT524_R36_WITNESS_VERDICT_REGRESSION.md)
`accepted`（有限 C3）。核 CT522 合成聚合在失败与未知同时存在时的拒绝关系。

[CT523 r36 Witness 执行证据完整性追溯](../CT523_R36_WITNESS_EXECUTION_INTEGRITY_TRACE.md)
`accepted`（有限 C2）。核逐分支判定、历史完整性、执行前政策和权限边界的 32 项直接工作。

[CT522 r36 integration 前置与 Witness 组合](../CT522_R36_INTEGRATION_ASSESSMENT.md)
`accepted`（有限 C3）。聚合 B5-W0559–0563，核三个独立前置和选定 Kernel Witness、跨 owner 观察及候选。
实际 Witness 全部分支、真实 owner 关系和正式结果仍待相应验收。

[CT521 r36 baseline 结果历史与集成前置](../CT521_R36_BASELINE_RESULT_USE.md)
`accepted`（有限 C3）。核本地历史与精确 integration baseline 前置。
后继聚合 B5-W0559–0563 的独立 lock/Contract 前置、Kernel Witness、跨 owner 组合及结果边界。

[CT520 r36 baseline 组件验收组合](../CT520_R36_BASELINE_ASSESSMENT.md)
`accepted`（有限 C3）。聚合 B5-W0551–0556，核组件闭包、五类判据与双前置。
CT521 已核 baseline 候选的本地历史及 integration 消费。

[CT519 r36 baseline 的双前置消费](../CT519_R36_BASELINE_PREDECESSORS.md)
`accepted`（有限 C3）。核 baseline 的独立 Contract 与精确 lock 前置、同版及各自证明。
CT520 已聚合 B5-W0551–0556 的五项判据及 baseline 结果边界。

[CT518 r36 依赖锁结果的后继消费复核](../CT518_R36_DEPENDENCY_LOCK_RESULT_USE.md)
`accepted`（有限 C3）。核 baseline 的精确 lock 前置、原结果及当次来源。
CT519 已核 baseline 精确 Contract 前置和两个前置的组合。

[CT517 r36 依赖锁结果的本地历史](../CT517_R36_DEPENDENCY_LOCK_RESULT_HISTORY.md)
`accepted`（有限 C3）。核完整 CT516 候选、本地日志的头和历史。

[CT516 r36 GateResult 的逐义务判定与有效边界](../CT516_R36_GATE_RESULT_VERDICTS.md)
`accepted`（有限 C3）。核同一依赖锁候选的逐项判定与有效区间。

[CT515 r36 GateResult 的前置结果与内联证据](../CT515_R36_GATE_RESULT_CLOSURE.md)
`accepted`（有限 C3）。核一个依赖锁候选的本地前置、Manifest 和 Bundle。

[CT514 r36 GateResult 的定义、主体与执行绑定](../CT514_R36_GATE_RESULT_BINDING.md)
`accepted`（有限 C3）。核同一精确定义、主体、用途、作用域、适用性和执行政策。

[CT513 r36 Gate 适用性与当前规则](../CT513_R36_GATE_APPLICABILITY.md)
`accepted`（有限 C3）。比较精确主体、后冻结用途、适用性权威和当次规则。

[CT512 r36 Gate 策略的执行前选定](../CT512_R36_GATE_POLICY_PREEXECUTION.md)
`accepted`（有限 C3）。核原策略权威、执行前选定和消费时当前观察。

[CT511 r36 Gate 定义与封闭目录](../CT511_R36_GATE_DEFINITION_CATALOG.md)
`accepted`（有限 C3）。核 13 项目录、选定规则及精确共享输入。

[CT510 环境变化后的消费者重评](../CT510_R36_ENVIRONMENT_CHANGE_REASSESSMENT.md)
`accepted`（有限 C3）。核变更后原消费者和就绪侧精确前置。

[CT509 Gate 证据用途与环境绑定](../CT509_R36_GATE_EVIDENCE_ENVIRONMENT_USE.md)
`accepted`（有限 C3）。核定义指定的证据用途、精确环境与原观察。

[CT508 部署资格与评估的环境绑定](../CT508_R36_DEPLOYMENT_ENVIRONMENT_BINDING.md)
`accepted`（有限 C3）。核同一部署的资格、评估、正式激活集合和执行覆盖。

[CT507 资格认证实现对的环境绑定](../CT507_R36_QUALIFICATION_ENVIRONMENT_PAIR.md)
`accepted`（有限 C3）。核两个实现各自的准入环境及共同条件、差异和覆盖。

[CT506 受限测试环境当前读](../CT506_R36_RESTRICTED_TEST_ENVIRONMENT_CURRENT.md)
`accepted`（有限 C3）。连接精确本地 BP05 当前头、原准入和执行比较。

[CT505 环境修订本地生命周期](../CT505_R36_ASSESSMENT_ENVIRONMENT_LIFECYCLE.md)
`accepted`（有限 C3）。核一个 BP05 作用域的首发、替换、撤回和本地原子提交。

[CT504 受限测试已声明来源复核](../CT504_R36_RESTRICTED_TEST_DECLARED_SOURCES.md)
`accepted`（有限 C3）。准入与执行分别核同一声明所列各来源及完整原切点。

[CT503 环境声明字段与已声明来源闭包](../CT503_R36_ASSESSMENT_ENVIRONMENT_DECLARATION.md)
`accepted`（有限 C3）。核类型化环境声明的精确内容与已声明直接来源闭包。

[CT502 受限测试准入环境复核](../CT502_R36_RESTRICTED_TEST_ADMISSION_ENVIRONMENT.md)
`accepted`（有限 C3）。合成准入和执行分别核各自的环境与同一原来源切点。

[CT501 受限测试环境支撑来源复核](../CT501_R36_RESTRICTED_TEST_ENVIRONMENT_SOURCE.md)
`accepted`（有限 C3）。核一组精确声明下的支撑来源漂移、撤回、缺失、未知和历史重放。

[CT500 受限测试执行环境复核](../CT500_R36_RESTRICTED_TEST_ENVIRONMENT.md)
`accepted`（有限 C3）。核同一准入、EnvironmentRevision 与执行时的独立观察。

[CT499 Gate 必需案例原子追溯](../CT499_R36_REQUIRED_GATE_CASE_TRACE.md)
`accepted`（有限 C2）。核 member11 的必需拒绝项、正向结果边界及当前证据。

[CT498 Grant 与 OAD 架构案例追溯](../CT498_R36_GRANT_OAD_CASE_TRACE.md)
`accepted`（有限 C2）。核原文、原案例、原父、当前工作和各行行为边界。

[CT497 依赖锁的 ContractArtifactGate 前置消费](../CT497_R36_ARTIFACT_PREDECESSOR_USE.md)
`accepted`（有限 C3）。核精确依赖锁主体与原结果，在消费时重验当前和原评估证据。

[CT496 ContractArtifactGate 结果本地历史](../CT496_R36_ARTIFACT_RESULT_HISTORY.md)
`accepted`（有限 C3）。把 CT495 复核接入单日志首发与替换，验证唯一当前版本、撤回和历史恢复。
后继核按精确用途消费结果时的 authority、效期及其证据组合。

[CT495 ContractArtifactGate 结果候选一致性](../CT495_R36_ARTIFACT_RESULT_COMPARISON.md)
`accepted`（有限 C3）。以重新验证的证据核候选内容、逐项理由与精确 issuer。
后继核结果的单一当前版本、历史与撤回。

[CT494 ContractArtifactGate 有界评估证据组合](../CT494_R36_CONTRACT_ARTIFACT_ASSESSMENT.md)
`accepted`（有限 C3）。把选定定义、内容、适用性和同一评估的六项判定接合。
后继核结果签发 authority、不可变内容、历史和受限的当前消费。

[CT493 ContractArtifactGate 定义与适用性输入](../CT493_R36_CONTRACT_ARTIFACT_GATE_INPUTS.md)
`accepted`（有限 C3）。比较选定 Gate 输入、合成 Contract checkpoint 和 required 适用性。
后继核精确执行输入、各必需判定的有据处置和证据组合。

[CT492 Gate 定义与适用性原子追溯](../CT492_R36_GATE_DEFINITION_APPLICABILITY_TRACE.md)
`accepted`（有限 C2）。核定义组件、独立适用性、预选 policy 与来源缺口。
后继核精确选定的 ContractArtifactGate 定义、适用性及其 Contract 内容输入。

[CT491 删节证据与保留证明](../CT491_R36_REDACTED_EVIDENCE_PROOF.md)
`accepted`（有限 C3）。保留原处置，核删除后证明闭包及消费权限前置。
后继核 Gate 定义、适用性及具体的 evaluator 和 issuer 输入。

[CT490 受保护证据引用解析](../CT490_R36_PROTECTED_EVIDENCE_RESOLUTION.md)
`accepted`（有限 C3）。比较保护引用闭包，逐项检查授权及返回字节。
后继验证允许保留或删节时必需证明的确切覆盖和失败处置。

[CT489 内联证据的逐项验证](../CT489_R36_AUTHENTICATED_INLINE_EVIDENCE.md)
`accepted`（有限 C3）。校验内容闭包后分别核同一消费方的精确证据帧，结束时重读各本地政策。
后继核受保护引用的精确解析及当前读取前置。

[CT488 EvidenceManifest 与内联 Bundle 闭包](../CT488_R36_EVIDENCE_INLINE_CLOSURE.md)
`accepted`（有限 C3）。比较有界清单、Bundle 和精确内联成员的完整性。
后继接清单、包和各成员各自的精确信任验证，再接受保护解析与真实来源。

[CT487 EvidenceManifest 与 EvidenceBundle 原子追溯](../CT487_R36_EVIDENCE_MANIFEST_BUNDLE_TRACE.md)
`accepted`（有限 C2）。逐项核身份、成员闭包、来源、权限和删节或删除约束。
后继比较一个有界 Manifest、Bundle 和选定成员的精确内容关系。

[CT486 Evidence Trust 的当前验证消费](../CT486_R36_EVIDENCE_TRUST_CURRENT_CONSUMPTION.md)
`accepted`（有限 C3）。精确绑定两项访问观察，比较前后本地政策 head。
后继核 Manifest、Bundle 和成员各自内容闭包与来源，从当前证据关系推进完整同版验收。

[CT485 Evidence Trust 政策的当前版本与历史](../CT485_R36_EVIDENCE_TRUST_POLICY_LIFECYCLE.md)
`accepted`（有限 C3）。核本地单 head、幂等历史及当前有效读取。
后继将读取结果接到精确验证请求，并核单次读取范围和已观测撤回。

[CT484 Evidence Trust 政策和发行者绑定](../CT484_R36_EVIDENCE_TRUST_BINDING.md)
`accepted`（有限 C3）。核选定证据类、issuer、方法、受保护验证引用和失败分支。
后继核政策发行与当前读取、证据装配来源和 BP03 单次读取边界。

[CT483 Evidence Trust 原子追溯](../CT483_R36_EVIDENCE_TRUST_ATOMIC_TRACE.md)
`accepted`（有限 C2）。逐项核证据、政策、装配和结果消费的权威输入。
后继核精确 artifact class 和政策允许的 issuer、方法、有效性、撤回及受保护验证引用。

[CT482 Contract 成员文件解析](../CT482_R36_CONTRACT_FILE_RESOLUTION.md)
`accepted`（有限 C3）。从两层合成布局读取选定成员并接 CT481 内容比较。
后继核正式来源和证据的精确权威输入，最终内容闭包及同版 Conformance 按原阶段验收。

[CT481 Contract 成员内部引用](../CT481_R36_CONTRACT_MEMBER_REFERENCES.md)
`accepted`（有限 C3）。在 CT480 比较后的同一字节中核选定成员的内部引用。
后继验证选定内容的实际文件解析，完整 Contract 内容及同版 Conformance 按阶段验收。

[CT480 ContractRevision 内容闭合比较](../CT480_R36_CONTRACT_SUBJECT_CONTENT.md)
`accepted`（有限 C3）。用本次 accepted r36 核精确主题和有限成员的字节闭合。
后继核机器成员的内部引用及完整闭包、实际来源和同版 Conformance 输入。

[CT479 ContractArtifactGate 输入、证据与消费追溯](../CT479_R36_CONTRACT_ARTIFACT_GATE_TRACE.md)
`accepted`（有限 C2）。沿精确 ContractRevision 连接语义输入、Gate 结果与依赖锁消费。

[CT478 支持承诺、正式部署与生产批准追溯](../CT478_R36_KERNEL_SUPPORT_PRODUCTION_TRACE.md)
`accepted`（有限 C2）。核 member12 正式激活、部署就绪、生产批准与兼容承诺。

[CT477 Kernel 冻结前置、决定与公共激活追溯](../CT477_R36_KERNEL_FREEZE_TRACE.md)
`accepted`（有限 C2）。逐槽核八前置，再核独立决定、公共激活及失效要求。

[CT476 Binding 使用时的当前决定读取](../CT476_R36_PROVIDER_BINDING_DECISION_CONSUMER.md)
`accepted`（有限 C3）。把决定日志读取接到 Binding 和投影使用检查。
决定生产者授权、受保护读取和跨 owner 当前性待验。

[CT475 Binding 生命周期决定的本地提交与读取](../CT475_R36_PROVIDER_BINDING_DECISION_STORE.md)
`accepted`（有限 C3）。接预选决定及其当前状态和待发布义务，核历史与当前读取。
后继核实际决定授权输入、受保护读取、来源认证与跨 owner 时序。

[CT474 Binding 使用或撤销决定的原子追溯](../CT474_R36_PROVIDER_BINDING_DECISION_TRACE.md)
`accepted`（有限 C2）。核独立决定、共同治理规则、撤销和真正动作关口的适用边界。
原决定的直接要求是生命周期决定、应用时的唯一状态 revision/current slot 和发布义务。

[CT473 Binding 使用时的外部投影复核](../CT473_R36_PROVIDER_BINDING_PROJECTION_USE.md)
`accepted`（有限 C3）。比对已发行投影及其读检查点与使用决定的精确投影观察。
后续核真实原源、跨 owner 时序、BP02 原决定的独立来源和各原读取约束。

[CT472 外部服务投影的本地当前性与原源复核](../CT472_R36_PROVIDER_PROJECTION_LOCAL_CURRENT.md)
`accepted`（有限 C3）。在已发行投影的只读切点复核原源及本次读观察。
后续比较这份投影和原源检查点与 Binding 使用时的精确投影前置。

[CT471 Provider Binding 使用决定复核](../CT471_R36_PROVIDER_BINDING_USE_CHECK.md)
`accepted`（有限 C3）。在本地 Binding 切点比较独立选定的适用使用或撤销决定。
原 BP02 决定的产生与读取、原源独立认证和跨 owner 当前性待验。

[CT470 Provider Binding 本地当前性复核](../CT470_R36_PROVIDER_BINDING_LOCAL_CURRENT.md)
`accepted`（有限 C3）。对已发行的精确 Binding 核单 key 的只读当前切点。
后续核原来源和合法读取、跨 owner 当前性及独立 BP02 使用或撤销决定。

[CT469 Provider Binding 本地发行](../CT469_R36_PROVIDER_BINDING_ISSUANCE.md)
`accepted`（有限 C3）。核独立 key 的五成员事务、后继与历史恢复。可信原当前输入与使用决定待后继。

[CT468 Provider Binding 发行前置](../CT468_R36_PROVIDER_BINDING_PREREQUISITES.md)
`accepted`（有限 C3）。比较 definition、投影、profiles、scope 与 basis 的精确前置，后继接本地发行。

[CT467 Grant 发行与实际消费原子追溯](../CT467_R36_GRANT_ISSUANCE_CONSUMPTION_TRACE.md)
`accepted`（有限 C2）。核两级 Grant 发行、计划目标、限制与实际消费，后继须核自身前驱与当前上游界限。

[CT466 Provider 外部服务投影发行关系](../CT466_R36_PROVIDER_PROJECTION_ISSUANCE.md)
`accepted`（有限 C3）。组合精确原来源观察和单投影 key 的本地发行，后继继续核 binding。

[CT465 BP04 派发准备消费本地 OAD](../CT465_R36_BP04_LOCAL_OAD_PREPARATION.md)
`accepted`（有限 C3）。在本地派发知识的尝试准备入口复核精确 OAD，真实动作关口仍待验。

[CT464 OAD 实际消费原子追溯](../CT464_R36_OAD_DISPATCH_BOUNDARY_TRACE.md)
`accepted`（有限 C2）。9 行关联 42 个既有工作，核普通操作前置、实际副作用关口、重试及独立的 approval-use 历史。

[CT463 BP00 OAD 读取与 Grant 写入权威](../CT463_R36_BP00_OAD_READ_GRANT_OWNERSHIP_TRACE.md)
`accepted`（有限 C2）。9 行关联 49 个既有工作，反查有限读取、Grant 与执行隔离、approval-use key。

[CT462 cleanup 执行者与授权追溯](../CT462_R36_CLEANUP_AUTHORIZATION_TRACE.md)
`accepted`（有限 C2）。核身份、技术 Binding、最终授权、endpoint 与迟到读取。

[CT461 Credential 发行与使用原子追溯](../CT461_R36_CREDENTIAL_ATOMIC_TRACE.md)
`accepted`（有限 C2）。核发行与受保护解析的独立职责和适用前置，
后继继续核 cleanup、原 use writer/key 和实际消费。

[CT460 有限额度与安全干预原子追溯](../CT460_R36_APPROVAL_CONTROL_ATOMIC_TRACE.md)
`accepted`（有限 C2）。核额度发行与恢复、BP01 控制和 BP03 干预的原边界，
后继继续核 BP03 Credential/cleanup 及强制 C3 关系。

[CT459 C2 原文定位核对](../CT459_R36_C2_SOURCE_LOCATION_AUDIT.md)
`accepted`（有限 C2）。核 15 成员、60 项有效 ADR 与 19 张来源表，
登记 C2 原文定位差集及后继。 [定位核对](R36_C2_SOURCE_LOCATION_AUDIT.md)

[CT458 OAD 消费前置的本地复核](../CT458_R36_OAD_LOCAL_CONSUMER_CHECK.md)
`accepted`（有限 C3）。在完整本地日志的一个只读快照核原决定与每项
适用的有界输入。BP04 实际消费还需完整可信来源和操作边界绑定。

[CT457 OAD 同键后继关系](../CT457_R36_OAD_LOCAL_SUCCESSOR.md)
`accepted`（有限 C3）。校验同域已发行的后继、两侧水位和本地义务。
CT458 接续消费前的本地复核。

[CT456 BP00 初始身份与委任边界](../CT456_R36_BP00_INITIAL_IDENTITY_TRACE.md)
`accepted`（有限 C2）。对照 member00 及其直接依赖，核初始发行、外部委任、
写入边界和普通操作交接条件。安装、原真实来源和实际消费继续按各自前置核验。

[CT455 OAD 同键限制与本地读取](../CT455_R36_OAD_LOCAL_RESTRICTION.md)
`accepted`（有限 C3）。比较 exact OAD 水位并追加自身限制。CT457 记录
后继关系，独立原来源和真实消费待验。

[CT454 无有限额度的非正向 OAD](../CT454_R36_STANDALONE_NONPOSITIVE_OAD.md)
`accepted`（有限 C3）。在选定分配比较适用性和 outcome/reason，
与正向 OAD 共用本地 claim 和恢复。CT455 接续同键本地限制。

[CT453 无有限额度批准的 OAD 同键记录](../CT453_R36_OAD_WITHOUT_FINITE_APPROVAL.md)
`accepted`（有限 C3）。核选定的适用性、policy/current、同一 OAD claim
及原结果与义务恢复。CT454 接续非正向无有限额度分支。

[CT452 非正向 OAD 本地记录](../CT452_R36_NONPOSITIVE_OAD_LOCAL_COMMIT.md)
`accepted`（有限 C3）。核同键非正向结果、幂等、发布和随后显式 release。

[CT451 approval release 本地原子提交](../CT451_R36_APPROVAL_RELEASE_LOCAL_COMMIT.md)
`accepted`（有限 C3）。追加显式 release、终态互斥及原回执恢复，覆盖同一
reservation 的两连接竞争。后继补原非正向 OAD、实际来源及外部传播关系。

[CT450 有限额度 OAD 与消费同提交](../CT450_R36_FINITE_OAD_LOCAL_CONSUMPTION.md)
`accepted`（有限 C3）。继续 K07/K08/K11，在同一 key 验证正向 OAD 与
reservation 消费同提交，阻断 unknown、旧水位及双消费。release 和真实来源待验。

[CT449 approval reservation 本地原子提交](../CT449_R36_APPROVAL_RESERVATION_LOCAL_COMMIT.md)
`accepted`（有限 C3）。复用 CT448 的同键验证，维护独立 grant 与 reservation
current slots，覆盖末额度竞争、回滚与只读历史恢复。授权消费和 release 仍待实现。

[CT448 OAD 与 approval-use 分配绑定](../CT448_R36_OAD_APPROVAL_USE_ALLOCATION_BINDING.md)
`accepted`（有限 C3）。补 CT443 的分配错配关系，核两次同 grant 选不同
allocation 及 reservation 或 OAD 单独错 key 的情况。下一步核 reservation 容量与同键提交。

[CT447 BP00 包选择与接受原子追溯](../CT447_R36_BP00_PACKAGE_SELECTION_ATOMIC_TRACE.md)
`accepted`（有限 C2）。32 行关联 35 个工作，区分 r36 实际声明
与旧 r29 义务值。适用现有包验证和独立接受证据，继续核全域分解。

[CT446 Provider 原源披露观察校验](../CT446_R36_PROVIDER_SOURCE_OBSERVED_DISCLOSURE.md)
`accepted`（有限 C3）。将 CT445 的非布尔披露拒绝移到共用 source 校验，
验证 source/current 两处观察位置均停止后继 current 关系。真实披露待独立验收。

[CT445 Provider 外部服务投影原源绑定](../CT445_R36_PROVIDER_PROJECTION_SOURCE_BINDING.md)
`accepted`（有限 C3）。核一个 exact 原 source 与投影内容、独立读取关口和
完整四段 lineage 的关系。为后续投影发行提供局部输入验证，原源信任和持久提交待验。

[CT444 Provider definition 发行关系](../CT444_R36_PROVIDER_DEFINITION_ISSUANCE.md)
`accepted`（有限 C3）。接续 CT442 的 definition 发行关系，覆盖 owner-local
SQLite 创建、successor、回滚及只读历史恢复。真实 issuer/current、合法读取、
外源投影、binding 和实际发布继续按各自前置核定。

[CT443 BP00 OAD/use 原子追溯](../CT443_R36_BP00_OAD_USE_ATOMIC_TRACE.md)
`accepted`（有限 C2）。50 行关联 24 个工作，定位 finite approval 的
reserve/consume/release 关系与已存在的本地 journal 边界。完整 C3 发行和实际消费待验。

[CT442 BP00 Provider 原子追溯](../CT442_R36_BP00_PROVIDER_ATOMIC_TRACE.md)
`accepted`（有限 C2）。39 行追溯关联 39 个工作，核三种原事实、配置无环顺序及各自的 C3 缺口。
后继按 scope 派发 Provider 发行机器关系，继续核 BP00 OAD/use 原子分配及其传递影响。

[CT441 Memory cut 发布连续性](../CT441_R36_MEMORY_CUT_PUBLICATION_CONTINUITY.md)
`accepted`（有限 C3）。覆盖本地重放、发布意图缺失与写入失败后的整体回滚。
事务测试 19/19 通过，独立双审各 0/0/0。完整 Outbox 与实际投递另有验收条件。

[CT440 BP00 Memory 原子追溯](../CT440_R36_BP00_MEMORY_ATOMIC_TRACE.md)
`accepted`（有限 C2）。17 行追溯关联 CT313 的 40 个工作，区分 record 与 cut
的发行、提交、恢复和消费条件。双审各 0/0/0。后继 CT441 已验证本地 cut 发布意图与失败回滚。

[CT439 Scenario 待发布义务恢复](../CT439_R36_SCENARIO_PUBLICATION_RECOVERY.md)
`accepted`（有限 C3）。继续 SC36-K03/K05 的发布义务恢复，按独立检查点、
事件与回执 Digest 查询本地历史。实际 Outbox、传输和审计结果待后继验证。

[CT438 BP00 Witness Scenario 原子追溯](../CT438_R36_BP00_SCENARIO_ATOMIC_TRACE.md)
`accepted`（有限 C2）。按 member01 两处规范核对 24 行适用条件、原 owner、消费阶段及
C3 缺口，关联 15 个既有工作项。两路复审各 0/0/0。

[CT437 Scenario 注册结果恢复](../CT437_R36_SCENARIO_REGISTRATION_RECOVERY.md)
`accepted`（有限 C3）。继续 SC36-K05 的恢复语义，复用 CT321 完整历史校验。在同一只读事务
中核独立检查点与原请求载荷后返回历史回执。实际外部检查点信任、合法读取、物理事务、
发布交付与运行 Gate 仍需独立证据。

[CT352 Capacity admission](../CT352_R36_CAPACITY_ADMISSION_COMPOSITION.md) 与
[CT353 continuity correction](../CT353_R36_COMPOSITION_CONTINUITY_CORRECTION.md)
accepted 有限 C3：explicit current authorization、immutable denial/replay、无歧义 reservation
identity、blocked-bucket attach/renew、Credential 历史缺失拒绝重新初始化、迟到 evidence
阻断旧 retry 与完整新 reconciliation cut。当前定向测试 Credential20、Dispatch23、
Convergence14、Capacity26 通过，内存编译、diff-check 与精确 candidate 独立边界/语义
复核各 P1/P2/P3=0/0/0。真实 source/current/合法读取、物理事务、runtime/Gate 与全域 C2/C3 均未闭。
CT354 集合盘点经独立 review 0/0/0 接受；CT355 已建立 BP04 原818父的当前语义、
来源/consumer/phase、guard 与 C3 缺规范关系，818行仍开放且原数不代 r36 原子总数。

[CT354 已接受的有限原父盘点](../CT354_R36_C2_PARENT_DISPOSITION_INVENTORY.md)保留旧集合快照：
[当前盘点表](R36_C2_PARENT_DISPOSITION_INVENTORY.md)曾随 CT355 更新为20张、CT356 为21张、CT357 为22张，现已由 CT367 更新为32张处置表，
不把局部 C3 suite/切片数提升为全域进度；原父数不是 r36 当前原子总数。

[CT355 BP04 当前父语义](../CT355_R36_BP04_CURRENT_DISPOSITION.md)含当前 source/work/disposition/guard 表，
不关闭 BP04 的 C3 source proof、物理事务或 endpoint fencing。

[CT351 Provider convergence observation composition](../CT351_R36_PROVIDER_CONVERGENCE_OBSERVATION_COMPOSITION.md)
已接受有限 C3：在 CT350 后重建 BP04 callback/poll observation owner，绑定 Provider/binding/configuration/
identity、locator/authentication、payload/sequence/observed_at 与 Lease；13 项定向测试、编译、diff-check
及独立双审各 P1/P2/P3=0/0/0通过。真实 Provider source/authentication、physical delivery/migration、
runtime/Gate 与全域 C2/C3 仍未闭。

[CT350 Dispatch attempt and reconciliation composition](../CT350_R36_DISPATCH_KNOWLEDGE_COMPOSITION.md)
已接受有限 C3：BP04 Dispatch Reliability Authority 绑定 CT346 runtime、CT337 OAD、CT349
Credential 与 Lease 的 exact typed inputs，记录 attempt/observation/normalized outcome 与显式
reconciliation successor；22 项定向测试、编译、diff-check及独立双审各 P1/P2/P3=0/0/0通过。
真实 Provider source/current/authentication、transport/physical transaction、semantic completion、
runtime/Gate 与全域 C2/C3 仍未闭。

[CT349 Credential grant/use composition](../CT349_R36_CREDENTIAL_GRANT_USE_COMPOSITION.md)
已接受有限 C3：绑定 accepted r36 BP03 OAD/approval/current、CredentialRevision 与 protected Ref、
authority allocation/identity、one-use reservation、受保护 release observation、unknown quarantine
和 BP04 reconciliation。credential launcher 19/19、py_compile、diff-check及独立边界与语义复核各
P1/P2/P3=0/0/0通过；缺失共享 authority claims 时 unresolved，所有 synthetic grant/use/material/
effect flags 保持 false。真实 Credential/secret store、跨进程 physical transaction、BP04
dispatch/runtime/Gate 与全域 C2/C3 仍未闭。

[CT348 Provider source trust/read binding checkpoint](../CT348_R36_PROVIDER_SOURCE_TRUST_READ_BINDING.md)
已接受有限 C3：按 accepted r36 Blueprint member04/member06 绑定 BP03 trust policy、Lineage
reader authentication、original-owner source mapping/currentness、lawful disclosure 与同一
scope/target/action/purpose/representation/destination/environment。Provider launcher 93/93、定向
测试11/11、py_compile、diff-check及独立边界与语义复核各 P1/P2/P3=0/0/0通过；结果只返回
unresolved checkpoint，所有 trust/source/reader/read/effect flags 保持 false。真实 issuer/key authentication、
ordinary lawful read、Credential/BP04 physical transaction、runtime/Gate 与全域 C2/C3 仍未闭。

[CT347 Memory process durability profile](../CT347_R36_MEMORY_PROCESS_DURABILITY_PROFILE.md)已接受有限C3：
file-backed SQLite 显式 WAL、`synchronous=FULL` 与 bounded checkpoint，busy/空结果/异常均
fail closed；writer 关闭或 `os._exit` 后新进程可恢复已提交 record 的 exact replay identity/revision。
Memory launcher 102/102、定向测试16/16、编译、diff-check及独立边界与语义复核各 P1/P2/P3=0/0/0
通过。证据仅覆盖进程级 SQLite profile，不证明 fsync、介质/文件系统、跨主机或生产 durability；
真实 source/current/read/use、runtime/Gate 与全域 C2/C3 仍未闭。

[CT346 Provider runtime checkpoint composition](../CT346_R36_PROVIDER_RUNTIME_CHECKPOINT_COMPOSITION.md)已接受有限C3：
组合 CT334 activation、CT335 dispatchability、CT337 OAD 与 CT345 source/current，按
activation→active gate→dispatchability→dispatchable gate→OAD/source-current→runtime binding
顺序执行；activation/configuration/binding/operation/port-profile/scope/purpose/current refs
必须 exact 一致，denied/unresolved、stale/drift、source/current failure 均 fail closed。Provider
launcher 82/82、定向测试6/6、编译、diff-check及独立边界与语义复核各 P1/P2/P3=0/0/0通过。
成功只返回 unresolved checkpoint，不授 activation/dispatch、Credential、BP04 attempt 或 effect；
真实 runtime/Gate 与全域 C2/C3 仍未闭。

[CT345 Provider OAD/source-current composition](../CT345_R36_PROVIDER_OAD_SOURCE_CURRENT_COMPOSITION.md)已接受有限C3：
组合 CT337 OAD content 与 CT344 source/current checkpoint，先 exact 校验 OAD content，仅
authorized outcome 可进入；binding/configuration/lineage/purpose/source-cut/expected-current
必须与同一 request/current observation exact 一致，OAD/source/current failure 均 fail closed。
Provider launcher 76/76、定向测试6/6、编译、diff-check及独立边界与语义复核各 P1/P2/P3=0/0/0
通过。成功只返回 checkpoint，不发行 Credential、不创建 BP04 attempt、不授 effect；真实认证、
ordinary read、activation/dispatch/runtime、physical transaction、runtime/Gate 与全域 C2/C3 仍未闭。

[CT344 Provider source/current composition](../CT344_R36_PROVIDER_SOURCE_CURRENT_COMPOSITION.md)已接受有限C3：
组合 CT331 source verification 与 CT332 current revalidation，强制 source refs、每条 source
evidence lineage、current request/observation lineage 及 binding/configuration/scope/purpose
exact 绑定；source failure 先于跨层与 current failure，typed/cardinality/watermark/stale/
revoked/unknown/lawful-disclosure 均 fail closed。Provider launcher 70/70、定向测试6/6、编译、
diff-check及独立边界与语义复核各 P1/P2/P3=0/0/0通过。成功只返回 checkpoint，不授真实
source/current/read/use/activation；真实 issuer/source-head authentication、physical transaction、
runtime/Gate 与全域 C2/C3 仍未闭。

[CT343 Memory read admission composition](../CT343_R36_MEMORY_READ_ADMISSION_COMPOSITION.md)已接受有限C3：
组合 CT340 read-admission、CT339 evidence 与 consumer revalidation，强制 admission 的 target
cut/purpose/representation/request/consumer 与 declared consumer 字段 exact 绑定；仅 allowed
admission 可进入，admission/evidence/consumer failure precedence、malformed/cache/heartbeat/
stale/revoked/lawful-read 与 no-disclosure flags 均闭合。Memory launcher 100/100、定向测试
7/7、编译、diff-check及独立边界与语义复核各 P1/P2/P3=0/0/0通过。成功只返回 checkpoint，
不授真实 read/use/bytes；真实 source/current/authentication、physical durability、runtime/Gate
与全域 C2/C3 仍未闭。

[CT342 Memory cross-product import seam] 已接受有限C3：M7 import checkpoint 精确绑定 source
allocation/identity/revision/ref/lineage/provenance 与新 destination allocation/identity，
独立要求 source current、lawful disclosure、explicit authorization；same allocation/identity、
drift、malformed、wildcard、unknown 均 fail closed。Memory launcher 93/93、定向 import 测试
5/5、编译、diff-check及独立边界与语义复核各0/0/0通过；不执行真实导入/read/use，真实
source/current 与全域 C2/C3 仍未闭。

[CT341 Memory file-backed transaction recovery seam] 已接受有限C3：Registry 显式 file-backed
SQLite 在 close/reopen 后保留 record/revision/cut/request/outbox，pending/published intent
只可原请求重试；typed malformed、stale/CAS、changed-payload、duplicate/unknown 均 fail
closed。Memory launcher 88/88、定向事务测试14/14、编译、diff-check及独立边界与语义复核各
0/0/0通过。该片仍是 synthetic SQLite seam，不证明 fsync、崩溃、跨进程/生产 durability、
真实 source/current/read/use 或全域 C2/C3。

[CT328 Memory新消费重验](R36_MEMORY_USE_REVALIDATION.md)已接受有限C3：每次新消费重验
source current、BP03 predicates、lawful read、exact cut/manifest 与 consumer binding；
Memory launcher 64/64、编译、diff-check及独立双审各0/0/0通过。结果不授 read/use，
真实source/current、合法读取、物理 durability 与全域 C2/C3 仍未闭。
[CT327 Memory事务与幂等](R36_MEMORY_TRANSACTIONS.md)已接受有限C3：record/cut原子成员、
absence/CAS、target-only merge、幂等/发布意图/未知恢复；当前 launcher 64/64、编译、
diff-check及独立双审各0/0/0通过。物理durability与真实source/current/use、全域 C2/C3
仍未闭。
[CT330 Provider三原事实与两配置角色](R36_PROVIDER_CONTENT.md)的 role/ref candidate 已由
CT330 correction2 successor 重建并接受；CT331 已接受 ExternalProviderServiceRef 的
有限 source tuple/coverage；CT332 已接受有限 current revalidation，真实issuer/source/current/
activation仍未闭；CT333 已接受 configuration decision 的有限 role/outcome/ref 绑定。
CT334 已接受 activation decision 的有限 identity/current-input 绑定，不改变真实 resource/
Lease/fence、Dispatchability 与 final authorization 的未闭状态。
CT335 已接受 BP02 Dispatchability 的有限 surface/operation/activation/resolution 与
current-input 绑定；51项定向测试、全套 launcher、编译、diff-check及独立双审各0/0/0
通过，不创建 BP04 attempt 或 final authorization。真实 source/current、认证、读取、
physical transaction、runtime/Gate 与完整 C2/C3 退出条件仍未闭。
CT336 计划继续验证 BP03 OperationAuthorizationDecision 对 Provider exact refs、
Dispatchability 与 current inputs 的有限消费；该片已以58项测试、launcher、编译、
diff-check及独立双审各0/0/0接受；不创建 Credential、BP04 attempt 或 physical effect。
完整 OAD actor/lineage/purpose/time/use/idempotency/source-cut/expected-current、真实
认证与全域 C2/C3 仍未闭。
CT337 计划补上述 OAD 内容字段的有限 typed/exact 关系；不创建 Credential、BP04 attempt
或 physical effect，完整真实 OAD issuance/use 仍保持未闭。
CT337 已接受：64项 Provider 测试、launcher、编译、diff-check及独立双审各0/0/0
通过；malformed/stale/revoked/unknown/conflicting 均 fail closed。完整真实 OAD
issuance/use、Credential、BP04 attempt/physical effect、runtime/Gate 与全域 C2/C3
仍未闭。
CT338 计划重建 CT329 source evidence successor，绑定 ordered source/cut evidence 的
typed/exact/current/lawful 边界；旧候选保持 immutable rejected，不授 read/use 或运行权限。
CT338 已接受有限C3：Memory launcher 71/71、编译、diff-check及独立双审各0/0/0
通过；malformed/duplicate/foreign/reordered/non-current/unlawful/drift 均 fail closed，
不授 read/use 或运行权限。真实 source/issuer authentication、普通读取、物理 durability
与全域 C2/C3 仍未闭。
CT339 计划组合 CT338 evidence 与 CT328 consumer revalidation，要求 evidence/consumer
任一失败都 fail closed；success 仍不授 read/use 或运行权限。
CT339 已接受有限C3：Memory launcher 77/77、编译、diff-check及独立双审各0/0/0通过，
evidence refs 与 consumer record/cut refs exact 绑定；真实 source/issuer authentication、
普通读取、physical effect、runtime/Gate 与全域 C2/C3 仍未闭。
CT340 计划补 Blueprint independent trust/read boundary 的有限 read-admission seam；不返回
数据、不授真实 read，真实 Lineage/source/policy authentication 与 ordinary read 仍未闭。
CT340 已接受有限C3：Memory launcher 83/83、编译、diff-check及独立边界与语义复核各0/0/0
通过；exact reader/target/action/purpose/representation/destination/environment/request、
policy/source-mapping/disclosure refs、六类 current inputs 与 malformed/duplicate/cache/
heartbeat/no-disclosure 边界闭合。真实 source/current/authentication、物理读取与全域
C2/C3 仍未闭。
[CT326 Memory原生内容](R36_MEMORY_CONTENT.md)已接受，补两概念完整声明/有序record闭包和
独立whole bytes/Ref/allocation-key选择；36项current/noGit合成测试通过，独立双审各0/0/0。
全部unresolved/不可usable，原source/current/合法read/事务/use及全域退出继续。

[CT325 BP01其余原父](R36_BP01_REMAINING.md)已接受793父/793工作/150来源和12条件guard
有限C2，10文档拒绝/有限无Git及修正独立双审各0/0/0，两组P2闭；与CT309/Memory只组成原1105父的当前有限处置，不升全域/C3。
所有原case未执行、C3 open；原source/current/实际producer/物理持久化及运行仍待。

[CT309当前执行/控制/Recovery处置](R36_EXECUTION_DISPOSITION.md)已接受有限C2，
297原父/309工作/127来源及[四域条件传递](R36_EXECUTION_IMPACT.md)通过定向文档核查，
最终精确独立双审各0/0/0，两P2闭；原case未执行/C3 open，有限无Git不等完整Contract。
原表/机器与全域退出保持；其它808父/强制C3和真实source/current/运行前置仍开放。

[CT324三域同树接入](R36_C2_INTEGRATION.md)已把原Provider/OAD-use/Scenario有限C2
的20资产原样纳入当前内容树；原case未执行/C3 open与后继有限C3子覆盖分开。
不做PR合并、不宣全域完成；CT309现已更新完整r36输入/条件传递并恢复，强制C3和全域退出继续。

[CT323原current与实际consumer](R36_SCENARIO_CURRENT_USE.md)实际连接完整read与native
window/use，分别绑定原DHD/OAD owner current view的验证任务；修正current/42文件noGit各17项、独立双审各0/0/0，原P2闭。
没有Scenario own-current/认证/current准入；其它原current、完整信任/合法read/use与全域退出继续。

[CT322普通读取内容链](R36_SCENARIO_READ_BINDING.md)接完整native选择到独立完整DCD/
predicate coverage/Handling/finalOAD及原Scenario disclosure声明；修正current/40文件noGit各24项、默认组件118项通过，独立双审各0/0/0，两P2闭。
只有限native-content representation，声明相等不证明真实source/current/合法读或原predicate；
ref/metadata及完整实际actor/grants/approval/Credential/actualboundary与全域退出继续。

[CT321原子注册与恢复](R36_SCENARIO_REGISTRATION.md)编码完整native fact/member、永久
version claim、独立request disposition、publication unsent及expected-audit pending同一
合成SQLite事务；修正当前/38文件无Git各22项通过，双独立复核各0/0/0，原P2闭。历史retry不刷新权限，不造current/
head；外部checkpoint authenticity/唯一writer/防全库回滚及物理持久性仍未闭。
ordinary合法Handling/finalOAD/A-B/disclosure、原current/actualconsumer与全域原退出继续。

[CT320来源角色/验证载荷](R36_SCENARIO_SOURCE_VERIFICATION.md)接CT319实际编码独立
source/role/material/机制及query/consumer/representation/cut/epoch的完整待验证消息。
current/noGit各13项新合成测试及双独立审查各0/0/0，有限规范验证输入关系已接受；
真实机制批准/密码执行和source/current/读/use不提升，完整退出继续。

[CT319原生Scenario闭包](R36_NATIVE_SCENARIO.md)已恢复当前lock/bootstrap验证的私有
精确工具供给；外部旧工作区仅候选字节来源。独立r36 root/branch/coverage和完整expected
及native profile/window提取已完成有限验证：当前/noGit各59项，replacement定向补测各1项，
修正独立双审各0/0/0；不以旧r34通过或opaque比较代原生闭包。
后继仍须source可信角色/机制、ordinary合法Handling/finalOAD/A-B/disclosure、原current/
actualconsumer、注册atomicclaim/idempotency/publication/audit/recovery及完整C2/C3原退出。
真实安装执行关闭。

[CT318条件window/time/use内容关系](R36_SCENARIO_WINDOW.md)接CT317实际编码四种新使用
与历史/在途不同phase；当前/五文件noGit各28项新合成测试与独立双审各0/0/0通过。native迁移仍优先，
原片因成熟工具/runtime供给缺失先做独立关系并明确调序；后由CT319限域恢复，不换旧r34 pin冒通过。
真实profile/时间/native提取/source/读/current/actual-use与全域退出仍未闭，安装执行关闭。

[CT317 r36精确选择内容关系](R36_SCENARIO_SELECTION.md)已开始实际有限C3编码：full Ref/独立whole bytes/logical key/已知claim。原r34codec保持，source/native闭包/ordinary读/条件window/actual-use与注册事务必须继续编码，不能用未部署代替；当前/noGit各29项内容测试与独立双审各0/0/0已闭，安装执行关闭。

[CT313 r36 Memory当前处置](R36_MEMORY_DISPOSITION.md)已接受有限C2：15父、
50工作/48精确源、149direct415context源边核对通过，独立双审各0/0/0，原16列不改。
owner已明不等C3闭合；全部case未执行，Provider/OAD/Scenario有限C2现已同树接入；
强制C3、其余父迁移仍待，CT309有限传递核查/实体见当前页首。


[CT312完整r36 C1改选](../CT312_R36_CONTRACT_INPUT_SELECTION.md)已完成定向验证与独立双审，作为C1设计改选交付接受。
当前设计三实质已显式选择完整r36，五项包外预期不变；[完整差异](R36_INPUT_DELTA.md)
覆盖15成员/60ADR、五R2及55保留载荷，并路由新增49个未执行架构要求。
r34全部父义务、32原CSV和各有限处置仍保原输入/证据范围，不回填旧pass。
下文旧r34/原待决措辞限于原输入或原阶段；r36已明确Memory/Provider/approval-use
和Scenario四项架构方向，相关C2/C3迁移尚待完成，不能再当缺owner决定或自动闭合。
C2/C3持续目标仍in_progress，原退出条件不缩减；真实source/current/独立信任/
合法读、物理事务、OS/kernel/资源硬界及运行/Gate前置未闭，安装执行关闭。
相关有限C2现按CT324同树接入；CT309已先更新r36输入/条件传递并恢复，继续强制C3，
不累计局部通过当全域完成。

[CT300 Core原528父当前语义](R34_AUTHORIZATION_CORE_DISPOSITION.md)形成38新29scoped、
615direct104context/227源；当前Grantowner-key已明，Approval原子及Credential Revision/use
原source-key缺口分别保留，54case未执行/C3open，静态核查/修正双审各0/0/0，原P2关闭，完整退出保持。

[CT299 R1原579父当前语义](R34_TECHNICAL_ACCOUNTING_DISPOSITION.md)形成53新3scoped、
619direct5context/185源及45父应用补充；sharedrequest未闭分支与已明决定/应用分别，
静态核查/修正双审各0/0/0，28case未执行/C3open，原退出和安装执行保持。

[CT298原R3 890父当前语义](R34_CONTENT_SECURITY_DISPOSITION.md)形成98新/8scoped、
989direct/694context/247导航源；四authority/实际phase及9来源4proof1DAG分开，静态核查/修正双审各0/0/0。
原30case未执行、C3open，不能由旧r27或商业projection内容接口升全域C2C3退出。

[CT297原R2 680父当前语义](R34_DATA_GOVERNANCE_DISPOSITION.md)分50新/18scoped工作，
696direct/383context、151当前导航已核，修正双审各0/0/0；精确记内容子覆盖和真实剩余，
4producer/2sourceproof/5phase不混新owner需求或未部署，原37/scoped4仍未执行，完整退出保持。

[CT296完整原投影内容连接](SOURCE_CONTENT_BINDING.md)补nativewholeRef/完整独立选择与
DCD数据lineage，原source状态/适用性gap保留，当前/noGit各76组合测试通过，实质独立双审各0/0/0。
不把reader变数据owner或套spawn祖先/配对，原source/current/实际use与完整退出保持。

[CT295完整DCD内容连接](CLASSIFICATION_CONTENT_BINDING.md)补native完整字段/evidence声明
与独立完整期望、双coverage source/outputs边；显式DHD v2承载unresolved空输出。
当前/noGit各46新测试通过，修正独立双审各0/0/0，原P2关闭，不关真实数据侧映射、原源/current/原predicate或全域退出。

[CT294完整DHD声明内容连接](OPERATION_PAYLOAD_BINDING.md)补原HandlingRef到wholebody/
完整独立期望及实际请求的内容边，当前/noGit各49测试及实质独立双审各0/0/0；classification
仍Ref-output而非完整原证明，不把inapplicable或内容match当准入，原退出保持。

[CT293 有限C3原payload声明绑定](OPERATION_PAYLOAD_BINDING.md)定义六业务字段与十二
独立授权context，复用nativeOADcodec，补actualconsumer/独立选择/原bytes内容
边；当前/noGit各24新测试及实质独立双审各0/0/0，不把内容match升源认证或无approval准入。

[CT292 原授权事务11父](R34_AUTHORIZATION_TRANSACTION_DISPOSITION.md)区分原Approval
issuer、OAD评价/完整内容和actual重验，19source/30work已核且实质独立双审各0/0/0；只需finite
approval的三个父分支保未定writer/key，不扩大ordinary无approval前置，原退出保持。

[CT291 BP00包/声明/历史适用](R34_PACKAGE_DISPOSITION.md)已核206父/252源/35规范
工作，定向验证及实质独立双审各0/0/0；固定r34已有机械保真实能力，不另造trust/store服务；完整
当前原子/最终Contract绑定/同输入Conformance及C2C3原退出保持。

[CT290 OAD379叶当前语义](R34_OAD_DISPOSITION.md)验证及实质独立双审各0/0/0：162源/431要求，
DCD/Handling细字段/完整同序coverage/原predicate、source响应及OADowncut分别
分派，A验证已有control不触发新issue，B需自身完整Handling但无第二OAD。
actualA/B/drift/effect不同边界，PR/GR只实际交集，U2与完整C2/C3保持。

[CT289 两级Grant268叶当前r34语义](R34_GRANT_DISPOSITION.md)验证及实质独立双审各0/0/0：保102源/320
原要求，38新工作+16 PR-G只实际子关系；ordinary读与exactOAD A/B区别，
Grantowncut/currentproof不由一般source关系替代，首发/spawn/合法successor/
postcreate不同phase。完整OAD379与R6保留依赖另处置，不缩完整C2/C3。

[CT288 原供给190叶当前r34语义](R34_PROVISIONING_DISPOSITION.md)验证及实质独立双审各0/0/0：priorroot
route与显式外部commissioning各自己的前置，缺根不自动fallback；source/
actor/治理/原披露/BP03本地事务及laterA-B分phase，34工作、215direct/
70context。旧119源/218case与CT215scope保持，真实原源/current/claim/writer/
handoff仍缺；已有CT216–218内容不能代实际初始化，完整C2/C3不缩减。

[CT287有限freeze/support/production迁移](FREEZE_SUPPORT_DISPOSITION.md)覆盖旧剩余107
入口，三前片753与之组成旧860；原旧表/当前r34增量各保真实scope。
34新工作、49复用子关系，八typed前序与独立KF Gate、KF本地三输出、
BP04/BP02后继、support原carrier、formalset/readiness与独立Approval已分派；
定向验证及修正独立双审各0/0/0，全部C3open/五类case未执行，不替完整C2/C3退出条件。

## 目标、输入和当前事实

[Gate subject/Environment/Result/Evidence当前处置](GATE_INPUT_DISPOSITION.md)
补428旧入口的当前解释/owner/phase与57新工作/19 scoped引用，实际Result
仍direct需要原Evidence/Applicability/typedpredecessor；subject/Definition不
预存未来结果，TrustPolicy exactGateclass不泛化原source认证。其余旧M12/
当前增量/传递语义及完整C2/C3保原退出条件，不由引用数量代真实验证。

[当前Witness覆盖/独立性/Evaluation处置](WITNESS_COVERAGE_DISPOSITION.md)将
272旧入口按当前r34逐项解释，分43具体新工作并scoped复用31 WD子项；
保原domain事实/执行/观察/evaluator、当前条件U2、negative每effect、六metric
原source和readiness/Approval/商业/BP03独立边。仅C2有限分派，原表及全部
C3/完整当前原子穷尽和传递依赖退出不由此完成。

[当前Witness设计与phase处置](WITNESS_DESIGN_DISPOSITION.md)推进真正的局部
语义迁移：53旧入口逐项对应r34含义/已有覆盖，39缺项有主要源、反向父项、
责任及五类预期。具体缺口仍open；原32表/860 BP05旧行不改标。旧CT46的
自造Scenario journal/current与owner摘要不作为当前实现，CT281/282只复用
确有内容关系；C2全域、C3及待决Blueprint选择不由本片自动退出。

目标是满足[既定C2/C3退出条件](CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)，
不是增加定位切片数或把原计数改名。C2、C3当前均in_progress；完整当前
原子分解/双向覆盖与所有强制规范边尚未交付，不能估算完成百分比。

C1当前设计三实质已由CT312选择[完整accepted r36](BLUEPRINT_INPUT_SCOPE.md)的
15规范成员/60有效ADR及[独立接受预期](R36_BLUEPRINT_ACCEPTANCE.md)，已完成独立双审并接受该设计交付。
下列三组owner专项核查是原r34阶段的诊断，使用原包全文/有效ADR，不是当前r36缺口判定。旧32CSV保留
原r29/r30/r31/r33/r34锚点；十份member00–09定位及CT161/183/209/215增量
可按已证明范围复用，既有定位不等当前语义、领域case或C2/C3完成。

根[协作规则](../../AGENTS.md)和既有closeout规定Blueprint分配架构authority，
Contract忠实编码，Application实现服务；Repository审查不签发领域事实或
Gate。新架构分配必须走独立索引Blueprint revision，accepted r34保持不改。

## 原r34的Scenario来源诊断与当前r36恢复

[CT283具体提案](SCENARIO_SOURCE_SEMANTICS_PROPOSAL.md)核定member10及
BP05-001的原immutable owner/设计与执行含义，未发现Scenario自身的mutable
current/replacement/revocation决定。member01通则、Environment专属current
及OAD A/B不能填补；现有内容文档的待办文字也不能反向授权。

提案比较exact immutable selection、每revision可消费性fact及family/latest
head，推荐第一路，明确作者没有独立撤销已发行revision的控制能力；原
owner当前输入、设计有效期、合法普通读取、Applicability和执行条件仍独立。
r36已独立接受该选择，C1已由CT312独立改选并完成双审；r34中不能默补该含义，也不能省略
原输入的当前性检查或新增Scenario current store。

整合私有r36直接从r34构造，原样复用四个CT279 draft，再加BP05 R2；不是
对旧r35问题的默认回答。两个16文件导出内容通过、49架构要求未执行，
原预览阶段C1仍r34；当前r36的C1改选见CT312。已有exact内容绑定及普通读取义务
保原有限范围；r36已明确Scenario自身语义，具体source认证/可信角色/payload/cut/失败
关系仍须后继C3，
不能仅写归App。服务未部署或密码机制未准入不自动等同Blueprint缺口。

## 原r34三组owner缺口核定（历史诊断，非当前待决定）

下列13原行是定位入口，仍按各自原输入解释；本节核的是其对应实质问题
在当时完整r34源中是否解决；当前r36恢复见[R36差异](R36_INPUT_DELTA.md)，不产生13条新的r34义务，也不证明全域仅有13缺口。

### 原r34 Memory六维：当时BP01原事实分配仍缺

原入口是[bp01_obligations.csv](traceability/bp01_obligations.csv)的
O-01-0103至0108。当前[member02](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md)
第79–83行与[有效ADR-BP01-004-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/DECISIONS.md)
第774–779行要求保留/合并/改名/延期/移除的Memory concept具备明确fact
authority、scope、provenance、execution/Context role、source-cut use和
cross-session reuse meaning，不能仅把六个任意非空字段加入payload。

[member01](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md)
第25行具体列出Context Authority的Conversation/Workspace projection、
source cut、ExecutionContext和assignment等事实，未显式选择全部Memory
原事实writer。[member06](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md)
第29–34、206–208行及有效ADR-BP03R2-002-R2保留BP01执行/source-cut语义。
BP01领域归属与具体concept/fact的唯一logical writer不是同一个结论。

已明确的MemoryPrivacyUseDecision仍由Privacy Access Authority写入，
其独立链/current/事务见member06第164–167、199–216行。此writer不取得
Memory原事实发行权，BP01也不复制BP03隐私、授权与生命周期predicate。
旧聚合subject写法MemoryFact/SourceCut不自行成为完整canonical type。

可继续：逐项分解六维及BP01/BP03消费边界，忠实编码已明确的privacy
decision/current/outcome。受阻：未决定Memory原fact的正面发行、身份/
后继链/current/key和实际writer实现。恢复须由BP01的新accepted决定
逐concept明确保留含义、唯一fact authority、scope/source-cut/reuse和
足以应用单writer规则的事实/竞争边界，不能默认全部归Context Authority。

### 原r34 Provider三原fact：当时具体issuer与source seam仍缺

原入口是[bp02_obligations.csv](traceability/bp02_obligations.csv)的
O-02-0759至0761。[member03](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md)
第157–184行及有效ADR-BP02-004-R1（DECISIONS第1114–1141行）分别定义
ProviderDefinitionRef、ExternalProviderServiceRef、ProviderBindingRef。
定义revision、外部服务边界的受治理projection及精确immutable binding
身份不同；binding精确关联definition、external service、Port/Profile、
scope与配置引用，不能由Provider私有对象或成功调用代替。

[member09](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md)
第71–77行明确Provider Lifecycle Authority的configuration revision/
decision、activation decision、normalized instance；对三原Ref只保留
member03含义。member01第29行的Lifecycle聚合边界与member09通用
身份/current/幂等/原子规则，没有唯一补定三种原fact的初始发行者。
有效ADR-BP02R3-001-R1的配置/激活范围也不补此分配。

可继续：编码三Ref的结构/精确绑定和stale/revoked/cross-scope等拒绝，
以及已经点名的configuration/activation/instance规则。受阻：三原fact
正面初发producer；不是整个Provider Lifecycle都未定义。恢复须BP02
accepted决定逐项明确issuer与事实边界，并区分外部原source、Veronica
projection writer及适用Lineage identity/mapping seam；不能因projection
一词让Lineage自动拥有全部Provider事实，也不能把source owner变为投影writer。

### 原r34 approval-use：当时writer/key与原子OAD边界未决

原入口是[bp03_core_obligations.csv](traceability/bp03_core_obligations.csv)
的O-03C-0249至0252。当前[member04](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md)
第119–125行明确OAD issuer为Authorization Authority；第717–722行及
有效ADR-BP03-002-R1明确ApprovalDecision由Approval/Control Authority
签发，只有granted可产生ApprovalGrant。

member04第724–745行及该ADR第1650–1670行要求精确reservation、最后
一次use竞争、expected-current、幂等和不恢复规则。同一成功授权事务
必须发行exact authorized OAD、消费一个current reservation并创建其
immutable consumed successor。Dispatch/effect成功不是use producer；
后续失败/超时/取消不能恢复已消费use；未成功授权才允许合法release。

**未决有当前规范的显式依据**：member01第74–83行、member04第656–659行
以及当前有效ADR-BP03-001-R6第1469–1471行明确Grant key分配没有解决
独立approval-use writer/key或其atomic OAD use boundary。不能从OAD
writer已知推导整条reservation/released/consumed链已经归它，也不能用
相同BP03标签、同host/数据库、Grant WorkOrder key或异步consume补缺。

可继续：编码已明确的三个原子成员、whole-commit、绑定、竞争、重试、
release与失败不恢复要求及待执行case。受阻只覆盖相关finite approval
producer/co-commit分支，无approval依赖分支可继续。恢复须BP03新accepted
决定精确use-chain logical writer、authority/current key及满足OAD+
consume+successor同一合法本地事务的边界；不是纯数据库实现选择。

## 剩余五成员与有效ADR的具体复用范围

以下为完整r34相对原锚点的有界源比较；当前行号均指r34，原表版本不改。
本次没有重新作全域原子语义裁决，也未运行原领域case。

| 当前成员 | 原入口与当前定位事实 | 仍需处理 |
|---|---|---|
| member10 | [bp05_sources.csv](traceability/bp05_sources.csv) M10-U0001至0036；两版全文155行相同 | 当前位置关联及当前consumer/适用性；四增量表空选择不是N/A |
| member12 | 同表M12-U0001至0043；两版全文141行相同 | 同上，freeze八前置/独立决定不因相同字节豁免 |
| member11 | 同表M11-U0001至0109；旧1–218→现1–218，旧219–314→现280–375，旧315–327→现406–418 | 下列四增量联合；原source正文保留不等当前全域语义完成 |
| README | [bp00_sources.csv](traceability/bp00_sources.csv) MR-U0001至0044，38原单位文本可唯一定位；六替换见下 | 原metadata/context/规范处置逐项关联，不能由摘要或C1选择替代 |
| DECISIONS声明/有效载荷 | 同BP00表MD-U0001至0130的原声明区对应当前1–133；九域表原60份ADR处置可复用 | 声明区与payload分开，58同文及两替换按下述范围处理 |

member11四个新增正文块均有已有有限source入口，没有发现需另从零分解
的新增块；这只是源关联范围结论，不是当前原子义务穷尽：

| 当前行区间 | 原有限追溯 | 必要区别 |
|---|---|---|
| 219–242 Grant验收 | [r30_grant_sources.csv](traceability/r30_grant_sources.csv) G30-S052至S067，CT161 | 16记录可唯一定位，十二case仍是原未执行要求 |
| 244–260 初始安装 | [r34_installation_sources.csv](traceability/r34_installation_sources.csv) IN34-S019至S021、S034，CT215 | 已是r34直接有限追溯，不扩为其它保留义务 |
| 262–278 原供给 | [r33_provisioning_sources.csv](traceability/r33_provisioning_sources.csv) OP33-S064至S066，CT209 | 原244–260正文保留，未证source/current不变 |
| 376–404 OAD读取 | [r31_oad_sources.csv](traceability/r31_oad_sources.csv) OR31-S052至S074，CT183 | 十九case保留；S053原342–346→现378–382且R3引用改R6，不能仅平移行号 |

重复表头/分隔符须以章节和有序区间消歧。README六替换为：

| 原单位/旧范围 | 当前范围 | 变化 |
|---|---|---|
| MR-U0001 / 1 | 1 | cleanup标题转initial installation |
| MR-U0002 / 3–8 | 3–6 | standalone/无旧包输入原则重述 |
| MR-U0003 / 10–17 | 8–12 | cleanup介绍转有限初始Lineage/BP03建立，保原供给/A/B/Grant边界 |
| MR-U0023 / 43–67 | 38–62 | r34身份/路径/Digest/15成员metadata |
| MR-U0041 / 152–157 | 147–154 | 旧58 inherited/追加两项/空replacement改当前60/60及R5→R6唯一原位替换 |
| MR-U0043 / 161–168 | 158–165 | revision-scoped接受record路径变化 |

未发现六替换之外的游离新增README正文区；四增量表均无README记录。
当前README的选择/解析71–92、grammar/Digest94–136、ADR snapshot138–154、
Candidate/接受156–171须按各自规范处理。旧O-00-0869/0870的58/60/append/
empty-replacement值、O-00-1040的旧record locator及MR-U0003的cleanup
义务均不能重标r34。CT214和既有INPUT_DELTA可复用差异证据，不代逐义务映射。

完整60有效ADR相对r29有58个同identity canonical payload逐字相同；
仅BP03-001-R1→R6和BP03R2-001-R1→R2变化。原路由为BP00九份、BP01十份、
BP02七份及BP02R3四份、BP03基础四份、BP03R1三份、BP03R2四份、BP03R3
四份、BP04十一份、BP05四份。现member00–09定位不代这些ADR的当前关联。
BP00原historical_revision_only仍保历史适用性，不能由有效/同文将旧
四成员或base-plus-delta规则套到r34。四份BP05 ADR当前完整块3360–3479，
原各13来源单位共52；其current consumer关系仍须核定。

BP03R2-001-R2当前完整canonical块2055–2192，与CT183原r31块1999–2136
payload逐字相同；OR31-S126至S162共37记录及十条原fixture处置可复用，
未证部分不改通过。BP03-001-R6当前完整块1358–1624的保留/增量联合为：

| 原追溯 | source入口 | 已有覆盖与未闭边界 |
|---|---|---|
| CT161 / R2 | G30-S068至S102 | 完整R2的Grant规则/十二fixture，保原未证来源 |
| CT183 / R3 | OR31-S075至S125 | 完整R3的OAD规则/十九fixture；11条保留Grant接口dependency_open |
| CT209 / R5 | OP33-S067至S119 | 完整R5，原供给两新增段直接映射；38记录dependency_open |
| CT215 / R6 | IN34-S022至S024、S035至S088 | 57记录中3直接/14 metadata/40 dependency_open，不等完整R6语义退出 |

R6三直接段为S022的1475–1483、S023的1485–1493、S024的1495–1505；
S055第1494行仍为保留依赖。原供给route qualifier的当前变化落在
S058的1522–1532保留依赖段中，不能因完整R6扫描或旧R5覆盖而忽略。
其余Grant、A/B、原供给与旧fixture须依各原scope联合核定，不改名旧通过。

BP05原860追溯行/153未执行case仍限原r29/CT150。
[bp05_obligations.csv](traceability/bp05_obligations.csv)的以下待核入口
可直接复用，不是已经裁定须新增19项Blueprint决定：

- O-05-0842至0845四组producer/source：实际restricted test/Witness执行与
  verdict、Evidence装配、evaluator/threshold/repeat-policy具体值、稳定支持载体。
- O-05-0846至0853八项proof：typed subject/resolver、Witness来源/覆盖、两真实
  实现独立性/替换、Environment源/current、Result issuer/trust、Evidence闭包/
  合法投影、freeze发布/消费、Evaluation/production输入。
- O-05-0854至0860七项phase：Scenario/Profile/Definition首发/current、设计与执行、
  Evidence/Result/head、test/formal/environment、Baseline/freeze、Evaluation、production approval。

因此剩余源关联可据M10/M12旧源、M11旧源及四增量、README六变化和DEC声明、
58同文ADR及两替换的增量联合继续；全域语义穷尽、consumer迁移与C3实现/
真实proof仍开放，不报告一个虚假的当前唯一义务总数。

## 从完整当前源到C2/C3退出的工作顺序

[有限Scenario整体内容](WITNESS_SCENARIO_CONTENT.md)在branch基础上补root/
成员/十五行观察关系，给原设计字段与phase当前机器处置；只证明已声明
内容图，不证明domain语义充分、原source/current或全部C2/C3。typed source
合法读取/当前性机器协议及完整实际predicate/coverage仍按原条件补齐。

[Witness branch局部设计关系](WITNESS_BRANCH_BINDING.md)已补原opaque expected/
absence的逐关系机器表达：outcome与禁止effect分别绑定自己的原owner与
authoritative observation，不要求共owner；null gap、真实source/current/
domain predicate及完整Scenario/Applicability范围保持。它是当前语义/机器
增量，不是又一份来源定位或全域完成计数，原退出条件不变。

[固定r34联合入口](R34_TRACE_RECONCILIATION.md)集中核剩余1720原来源及四
增量，与十份已审定位覆盖15成员非空文字；九域旧13479反边一致，309
直接旧义务仅为重审入口。文本关联不替当前原子语义/传递影响或C2/C3退出。

| 工作 | 可复用输入与实际剩余 | 完成判据与停止边界 |
|---|---|---|
| 全域当前源核定 | 原32CSV及十份member00–09定位；完整15/60选择与CT161/183/209/215增量 | 补member10/11/12、README规范区、完整有效ADR当前差异/引用/处置，并对所有改写/新增含义逐义务处理；定位或相同字节不能自动把旧行变当前语义 |
| r36 owner分配的C2/C3迁移 | 已接受r36五R2与[R36差异](R36_INPUT_DELTA.md)，原r34三组诊断仅作比较 | 四方向决定已由CT310/311发行接受，CT312显式改选C1；逐项迁原父及新增义务、核传递影响和全部强制规范边后恢复CT309。不重复请求已明owner决定，不改名旧通过；真实source/current、物理事务及运行前置仍独立未闭 |
| 当前双向原子追溯 | [九域原基线与增量](ATOMIC_TRACE.md)、既有closeout的12审计族及C1 A01–A08/B00–B20 | 从当前源到每项predicate/字段/原子成员/适用性/阶段/owner/consumer/证据要求有对应，逆向每条实现/要求均有当前依据；metadata/context/N/A须有源理由，不以空选择免义务。U2恢复按原退出条件处理 |
| 全部强制规范边 | [现有source接口与缺口](SOURCE_INPUTS.md)；已知writer/接口部分可并行 | 每项定义可验证payload/ref、精确binding、可信issuer/reader角色、source/content/cut和current验证关系、missing/unknown/negative/failure/replay、phase/consumer与App责任；不能以reported/current Boolean或Digest自证真实来源 |
| C2/C3最终验收 | 同一当前声明范围与实际最终内容；有效证据按依赖复用 | C2全域分解/双向覆盖/适用性及owner缺口退出，C3全部选中强制缺规范行关闭，独立复核最终内容；不能累加不同版本局部pass或把本片文档复核当C6/C7 |

剩余源比较如上；尚未核定的语义保留未知，不因相同文字或已有有限增量
推完整剩余五成员等价。上述顺序不是新的
平台Gate、固定切片次数、目标缩小或交付日期承诺。

## C3与Application的可验证边界

每个protected premise都必须明确：谁合法产生原事实、谁认证/读取/披露、
exact immutable identity与content/cut如何绑定、current/revocation/expiry/
absence/unknown由何独立角色和规则证明、在何消费阶段重验、已知负面如何
先于解析阻断、重放/竞争/部分失败如何保持原owner和因果顺序。来源服务
不可达时保持unknown/阻断，不能把fixture、locator或旧receipt当当前来源。

Contract须定义这些完整规范关系和有依据的正常/拒绝输入；实际producer、
受保护reader、密钥/认证服务、持久化、物理作用与运行隔离由App实现并按
适用阶段验证。服务尚未部署本身不必阻塞规范C3；缺少可信角色、可验证
载荷或current/失败关系则仍是C3缺口，不能通过写“归App”移走。
现有未认证候选接口可复用其有效编码/拒绝证据，不能提升为真实source pass。

C4唯一当前实现/迁移、C5内容闭包、C6同输入完整Conformance、C7合法
ContractArtifactGate与Application后继各保原退出条件；完成C2/C3不会
自动完成它们。零public target不免Kernel、独立Witness或有效freeze结果。

## 实际运行停止点与后继派发

[三组owner具体提案](OWNER_ALLOCATION_BLUEPRINT_PROPOSAL.md)由CT279独立
计划准备的原草稿含现有authority内分配、无环配置和共同OAD/use key。
草稿自身不是accepted输入；现已由独立CT310/311发行接受r36，C1改选见CT312，
真实来源/运行的原停止条件保持。

CT267已到独立认证首运行停止点；kernel标签反证、guest源码/维护绑定、
候选独立供给/信任、OS隔离与资源硬界等未知继续阻断受影响安装执行。
不为完成C2/C3递归引入新工具或重试旧失败下载，不重跑无关旧密码/SDK/
VM/全量矩阵。五项准入及既有proof flags保持false，不伪造真实来源或Gate。

三组owner与Scenario语义决定已由r36接受，当前后继按[R36差异](R36_INPUT_DELTA.md)迁移原父与新增义务；当前全域原子语义
及已明确的exact内容/普通读取C3关系可在各自索引计划下继续。提案、候选、accepted输入、
C1改选及下游完成是不同阶段，不能以持续目标授权或Repository合并混同。
遇到真正需要owner选择的架构变化，先完成具体可审查候选与必要验证再
请求其决定；在此之前继续不依赖该决定的有效工作。
