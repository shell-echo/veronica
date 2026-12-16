# Veronica AP00 原型打包、本地运行与无 `.git` 部署包验真手册

> **诚实成熟度声明**：本文档覆盖 AP00 方案 A 本地可运行闭环原型（零未锁第三方运行时依赖、17 个按原 owner 分离的独立 SQLite 权威库）的打包、启动与自检操作。执行本文档全部命令**不构成**正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`ModuleAdmissionGate`、`DeploymentQualificationGate` 或 `ProductionApproval`；8,600 个原父仍为 `open`，49 项 r36 新增架构要求仍为 `not_executed`。

## 1. 运行前提

- Python `>= 3.9`（已在 CPython `3.9.6` 与 `3.13.16` 双版本实测通过）；
- 零未锁第三方运行时依赖（`pyproject.toml` 中 `dependencies = []`）；
- 若需运行全 31 个 `r36_canonical` 契约包同版本 C6 Conformance，请按 `tools/contract/README.md` 使用仓库核准且全量 SHA256 锁定的 `tools/contract/.venv/bin/python`。

## 2. 生成并验真无 `.git` 自包含部署包

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-deploy-bundle \
  --bundle-dir /tmp/veronica-bundle \
  --output /tmp/veronica-bundle-report.json
```

该命令执行以下检查并输出 JSON 报告：
1. 将最小自包含运行集（`pyproject.toml`、`src/veronica/`、`spec/contract/source_inputs/`、`modules/`、`plans/contract_foundation/R36_49_REQUIREMENTS_COVERAGE_MAP.md`）隔离打包到空目录，剥离 `.git` 与 `__pycache__`；
2. 生成带确定性 `manifest_digest` 与 5 项负向成熟度标志的 `deployment_manifest.json`；
3. 复算文件树 SHA-256 摘要，防篡改校验清单与全部文件；
4. 在隔离部署包内拉起真实子进程 `veronica serve`，依次执行 `/health`、全 8 靶 6 步 HTTP 接口（生成 17 个独立 SQLite 权威库）、发送 `SIGTERM` 优雅停机、冷启重开并校验观察摘要 `observation_digest` 跨重启一致。

## 3. 直接启动本地原型 HTTP 服务

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli serve \
  --data-dir /tmp/veronica-data \
  --host 127.0.0.1 \
  --port 8080
```

健康检查：

```bash
curl -s http://127.0.0.1:8080/health
```

多租户 / 多工单动态服务与跨租户并发隔离一键自检（每工单物理隔离 17 独立 SQLite 库、跨租户/跨主体 `403`、冷启自动重发现）：

```bash
export VERONICA_INTERSERVICE_SECRET="$(python3 -c 'import secrets; print(secrets.token_hex(24))')"
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli serve-multitenant \
  --data-dir /tmp/veronica-mt-data --host 127.0.0.1 --port 8081 --require-hmac

PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-multitenant \
  --data-dir /tmp/veronica-mt-verify

# 受治理可插拔业务模块（modules/echo_governed_module 与 audit_summary_module）B08 FormalAdmissionStore 生命周期与吊销联动自检
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-module-lifecycle \
  --data-dir /tmp/veronica-mod-verify
```

> 多租户 HTTP 服务同时提供受 `--require-hmac` 与 `X-Veronica-Tenant-Id`/`X-Veronica-Principal-Id` 主体头签名绑定的受治理模块端点（每租户物理隔离 `tenants/<tenant_id>/modules/`，覆盖完整 B08 单调生命周期 `admitted -> active -> deprecated -> revoked`）：
> - `GET /v1/tenants/<tenant_id>/modules`（只读查询该租户各受治理模块当前 BP02 生命周期状态）
> - `GET /v1/tenants/<tenant_id>/modules/audit`（导出租户级受治理模块防篡改审计快照，支持 `veronica verify-module-audit-snapshot --file <path>` 离线验真）
> - `POST /v1/tenants/<tenant_id>/modules/<module_dir>/admit`
> - `POST /v1/tenants/<tenant_id>/modules/<module_dir>/invoke`
> - `POST /v1/tenants/<tenant_id>/modules/<module_dir>/deprecate`
> - `POST /v1/tenants/<tenant_id>/modules/<module_dir>/revoke`

## 4. 无 `.git` 字节级可复现验证与全量证据采集

```bash
# 无 .git 隔离副本跨目录字节级可复现验证
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-reproducible

# 49 项 r36 要求路径/测试 + 全 8 靶 17 库证据采集（--run-contract-tests 需核准工具链）
PYTHONPATH=src:spec/contract/source_inputs tools/contract/.venv/bin/python -B -m veronica.cli verify-evidence \
  --data-dir /tmp/veronica-evidence-data \
  --run-contract-tests

# 统一 C5 ContractManifest + 全 31 包 C6 Conformance + C7 ContractArtifactGate 预检
PYTHONPATH=src:spec/contract/source_inputs tools/contract/.venv/bin/python -B -m veronica.cli verify-gate-preflight \
  --max-workers 8 \
  --output /tmp/veronica-gate-preflight.json

# 生成并防篡改校验正式 Gate 移交证据包（支持可选密码学挂载 target-env 与 5 容器实跑报告并校验跨 OS 摘要一致）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli build-handoff-packet \
  --target-env-report /tmp/veronica-target-env-report.json \
  --container-stack-report /tmp/veronica-container-report.json \
  --output /tmp/veronica-handoff-packet.json
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli build-handoff-packet \
  --verify-file /tmp/veronica-handoff-packet.json

# 或单条一键执行完整三报告采集 + 绑定 + 防篡改验真（可追加 --skip-docker 仅跑宿主五层模式）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli run-full-handoff \
  --work-dir /tmp/veronica-full-handoff-work
```

## 5. 5 进程按 Owner 物理分库拓扑与容器编排

本地无容器一键实证 5 进程全 8 靶、跨进程 HMAC `401` 与 `bp01` 单进程 `SIGKILL` 独立重启恢复：

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-multiprocess \
  --data-dir /tmp/veronica-mp-data
```

容器化 5 服务编排（见仓库根 [compose.yaml](../compose.yaml)、[Dockerfile](../Dockerfile) 与 [.dockerignore](../.dockerignore)，`/app` 对非 root 用户只读，4 个后端角色各自挂载独立数据卷，`gateway` 零卷）：

```bash
export VERONICA_INTERSERVICE_SECRET="$(python3 -c 'import secrets; print(secrets.token_hex(24))')"
docker compose up --build

# 零停机密钥轮换（滚动更新窗口内同时接受新旧密钥，旧密钥仍受 ±60s 时间窗与 nonce 防重放约束）：
# 1. 设置 VERONICA_INTERSERVICE_PREVIOUS_SECRET=<旧密钥>、VERONICA_INTERSERVICE_SECRET=<新密钥>，
#    先滚动重启 bp03/bp02/bp01/bp04 4 个后端，再重启 gateway（避免短暂 401 窗口）；
# 2. 全部进程切换完毕后清空 VERONICA_INTERSERVICE_PREVIOUS_SECRET，同样先重启 4 后端再重启 gateway 完成旧密钥吊销；
#    也可通过 `PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-secret-rotation --data-dir /tmp/veronica-rot-data` 本地一键自检 4 阶段轮换；
#    也可通过 `PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-multitenant-rotation --data-dir /tmp/veronica-mt-rot-data` 本地一键实证多租户 `--require-hmac` 3 阶段零停机密钥轮换与主体头防篡改；
#    也可通过 `PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-multitenant-fault-isolation --data-dir /tmp/veronica-mt-fault-data` 本地一键实证多租户 `SIGKILL` 冷启恢复与单租户落盘篡改爆炸半径隔离；
#    或通过 `PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-burst --data-dir /tmp/veronica-burst-data --concurrency 16` 本地实证 5 进程 16 并发签名爆发。

# 或一键执行 5 容器全自动验真（构建 + HMAC 401 + 全 8 靶 + 全 5/5 容器 SIGKILL 恢复 + /tmp Read-only 探针 + down -v 清理）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-container-stack \
  --output /tmp/veronica-container-report.json

# 或启动/验真只读多租户容器编排（compose.multitenant.yaml，强制 HMAC + 主体头绑定 + 受治理双模块隔离/吊销联动 + SIGKILL 恢复 + 3 阶段密钥轮换 + /tmp Read-only 探针；运行中支持 `GET /v1/tenants/<tenant_id>/workorders/<wo_id>/audit` 导出 17 库防篡改审计快照及 `GET /metrics` 只读聚合运维指标）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-multitenant-container \
  --output /tmp/veronica-multitenant-container-report.json
```

## 6. 一体化目标环境验收证据采集（`veronica verify-target-env`）

在任一目标宿主或容器中单命令串联五层验真：单进程 49 项 r36 映射与全 8 靶、5 进程物理分库与全 5 角色 `SIGKILL` 独立恢复、多租户 68 库并发隔离、无 `.git` 部署包生成与 HTTP/`SIGTERM` 烟雾、以及受治理双模块 B08 依赖闭包与吊销联动，输出带 `deterministic_evidence_digest` 与 `target_evidence_bundle_digest` 的统一 JSON 报告：

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-target-env \
  --work-dir /tmp/veronica-target-env-work \
  --output /tmp/veronica-target-env-report.json
```

> 说明：`--work-dir` 必须位于仓库目录之外且为空目录；默认不运行 48 个全量契约测试模块，如需一并执行请追加 `--run-contract-tests` 并使用核准的 `tools/contract/.venv/bin/python`。

## 7. 持续集成（GitHub Actions）

仓库根 [.github/workflows/veronica-ci.yml](../.github/workflows/veronica-ci.yml) 在每次 `push`（`main`）与 `pull_request` 自动运行 4 个独立任务：
- `verify`：Python `3.9` 与 `3.13` 双版本矩阵（零 `pip install`，覆盖 `git diff --check`、5 套核心、全部 30 套集成含 `test_signed_gate_bundle`、`test_deployment_qualification_verifier` 与 `test_production_readiness_verifier`、`verify-lock-baseline` A2/A3 三平台候选锁、`verify-k8s-contracts`、`verify-a3-multi-replica --contracts-only`、`verify-kernel-freeze-chain`、`verify-security-gate` / `verify-reliability-gate` / `verify-compatibility-gate`、`build-freeze-readiness-dossier`、`verify-deployment-qualification`、`verify-production-readiness` 与 `verify-reproducible`）。
- `container-stack`：依次执行 `verify-target-env` + 实时 5 容器 `verify-container-stack` + 实时多租户 `verify-multitenant-container` → `build-handoff-packet` 跨报告摘要绑定 → `--verify-file` 防篡改验真。
- `go-witness`：纯 Go 标准库 `tools/witness_go` `go vet` + 单元测试（13/13，含原生 `crypto/ed25519` 8+1 签名总包、部署资格报告与生产就绪卷宗正负测）与 Python→Go 跨语言集成验真（全 13 类制品含 3 份 r36 后置 Gate 候选证据包、8-Gate 准备总包、Ed25519 签名总包、部署资格候选报告与生产就绪候选卷宗）。
- `a3-container-stack`：自动实跑 `veronica verify-a3-container-stack`（`Dockerfile.a3` + `postgres:16-alpine` 只读双容器 Ed25519 / RBAC / `GET /ready` / `SIGKILL` 恢复）→ Go Witness `verify-a3-container-stack` 离线跨语言验真 → 实跑 `veronica verify-a3-multi-replica`（2 个只读副本并发预算竞态、跨副本应急吊销与 `SIGKILL` 零停机切换）。

## 8. 受治理 Agent LLM 端点与运维 CLI（CT676–CT680）

多租户 HTTP（`serve-multitenant`）与 ASGI 3.0（`serve-asgi`，支持 Ed25519 或 HMAC）均暴露每租户独立三库（`bp03_agent_grant.sqlite` / `bp03r1_llm_usage_ledger.sqlite` / `bp01_agent_turn_log.sqlite`）受保护端点：

- `POST /v1/tenants/<tenant_id>/agent/grants`：为调用主体签发受治理模型白名单与 Token 预算 Grant。
- `GET /v1/tenants/<tenant_id>/agent/grants`：只读查询当前调用主体的全部 Grant、状态、已用 Token 与实时剩余预算（严格按租户与 `X-Veronica-Principal-Id` 隔离，兼容 SQLite / PostgreSQL 双存储）。
- `POST /v1/tenants/<tenant_id>/agent/grants/<grant_id>/revoke`：立即吊销 Grant（后续调用零上游触发并阻断 `403`）。
- `POST /v1/tenants/<tenant_id>/agent/turns`：调用前校验租户/主体/Grant/模型/预算，调用后落盘不可变用量账务与轮次收据（上游失败返回 `502` 并保留失败溯源）。
- `POST /v1/tenants/<tenant_id>/agent/tool-turns`：多轮受治理 Agent Tool-Calling 端点，同时受 BP03 Grant（预算/模型/工具白名单）与 B08 `FormalAdmissionStore`（模块准入/吊销）双重门控，绑定 `loop_receipt_digest`。
- `GET /v1/tenants/<tenant_id>/agent/audit`：导出防篡改三库审计快照，可离线验真。

外部真实 OpenAI 兼容 LLM 接入通过环境变量配置（未设置时自动使用离线确定性 stub，且 API Key 绝不写入审计快照或日志）：

```bash
export VERONICA_LLM_BASE_URL=https://api.deepseek.com/v1
export VERONICA_LLM_API_KEY=<your-api-key>
PYTHONPATH=src python3 -B -m veronica.cli run-agent-demo \
  --data-dir /tmp/veronica-agent-demo \
  --model deepseek-chat \
  --audit-output /tmp/veronica-agent-demo/agent_audit.json
PYTHONPATH=src python3 -B -m veronica.cli verify-agent-audit-snapshot \
  --file /tmp/veronica-agent-demo/agent_audit.json
PYTHONPATH=src python3 -B -m veronica.cli run-agent-tool-demo \
  --data-dir /tmp/veronica-agent-tool-demo \
  --model deepseek-chat \
  --agent-audit-output /tmp/veronica-agent-tool-demo/agent_audit.json \
  --module-audit-output /tmp/veronica-agent-tool-demo/module_audit.json
```

## 9. 零外部依赖 Go 第二语言独立 Kernel Witness（CT681–CT683 / CT695 / CT705 / CT715 / CT727 / CT729 / CT732 / CT739 / CT742）

[tools/witness_go/](../tools/witness_go/) 仅依赖 Go 标准库（`go.mod` 零 `require` 且无 `go.sum`，原生使用 `crypto/ed25519`），内置严格防重复 JSON 键/深度上限/`utf8.Valid` 解析器，可脱离 Python 独立离线复算并验真全部 13 类 Veronica 防篡改契约（工单 17 库审计、模块 B08 审计、Agent 3 库审计、C7 & 依赖锁审签提交包、三报告移交包、方案 A3 双容器栈报告 `verify-a3-container-stack`、C7 三阻断闭合审计卷宗 `verify-c7-blockers`、r36 非自循环 `KernelBaselineRevision` 与 8 项 Kernel Freeze 前置 Gate 链报告 `verify-kernel-freeze-chain`、r36 后置 Gate 候选证据包 `verify-gate-evidence`、r36 8-Gate 正式审签准备总包 `verify-freeze-readiness-dossier`、r36 外部 8-Gate Ed25519 签名总包 `verify-signed-gate-bundle`、r36 受治理部署资格候选报告 `verify-deployment-qualification`、以及 r36 生产就绪候选卷宗 `verify-production-readiness`），并已接入 CI `go-witness` job：

```bash
cd tools/witness_go
go vet ./...
go test -v ./...
go run . verify-agent-audit /path/to/agent_audit.json
go run . verify-module-audit /path/to/module_audit.json
go run . verify-workorder-audit /path/to/workorder_audit.json
go run . verify-handoff-packet /path/to/handoff_packet.json
go run . verify-gate-submission /path/to/veronica_c7_and_lock_gate_submission.json
go run . verify-a3-container-stack /path/to/a3_container_stack_report.json
go run . verify-c7-blockers /path/to/veronica_c7_blocker_closure_dossier.json
go run . verify-kernel-freeze-chain /path/to/veronica_kernel_freeze_chain.json
go run . verify-gate-evidence --expected-gate SecurityGate /path/to/security_gate_evidence.json
go run . verify-freeze-readiness-dossier /path/to/freeze_readiness_dossier.json
go run . verify-signed-gate-bundle --keyring /path/to/trusted_keyring.json /path/to/signed_gate_bundle.json
go run . verify-deployment-qualification /path/to/deployment_qualification.json
go run . verify-production-readiness /path/to/production_readiness.json
```

## 10. 方案 A2 可观测性与 OpenAPI 3.1 契约（CT686–CT687、CT703）

- `GET /ready`（零 PII 就绪探针，无需鉴权头）：校验非符号链接数据目录并在启用方案 A3 PostgreSQL 时通过惰性导入 `asyncpg` 实时执行 `SELECT 1` 探活；全部就绪返回 HTTP `200`（`status: "ready"`），存储或 PostgreSQL 不可达时 fail-closed 返回 HTTP `503`（`status: "not_ready"`），严禁泄漏任何 DSN/密码/路径或租户 PII。
- `GET /metrics?format=prometheus`（或 `GET /metrics` 附带 `Accept: text/plain`）：输出零 PII 的标准 Prometheus `0.0.4` / OpenMetrics 1.0 兼容文本指标（含请求状态码、401/403/500、工单/模块/Agent 轮次计数及诚实 `veronica_formal_gate_passed{gate="..."} 0`），受与 JSON `/metrics` 同等的 HMAC/Ed25519 验签保护。
- `GET /openapi.json`：返回零 PII 的机器可读 OpenAPI `3.1.0` 契约文档（共 25 条路径，完整列出全部健康、就绪探针、内置工作台 `/ui`、指标、工单、B08 模块、Agent 多轮会话与 Tool-Calling、OpenAI 兼容受治理网关、MCP JSON-RPC 2.0 宿主及 RBAC 自省端点、鉴权头规范与 `x-veronica-maturity` 诚实成熟度声明）。
- **Ed25519 三阶段零停机公钥轮换验真**：在隔离 A2 环境（`tools/runtime/.venv/bin/python`）运行 `PYTHONPATH=src:spec/contract/source_inputs tools/runtime/.venv/bin/python -B -m veronica.cli verify-ed25519-rotation --data-dir /tmp/veronica-ed-rot` 即可实机验证 `k1` 基线 → `k1+k2` 重叠与防重放 → `k2` 切流且 `k1` 吊销 `401` 三阶段零停机轮换与 `SIGTERM` 退出码 `[0, 0, 0]`。

## 11. 方案 A3 多主机存储可移植层（`AgentStorePort` + `PostgresAgentStoreBundle`，CT690–CT691）

`GovernedAgentLlmRunner` 仅依赖框架无关的 `AgentStorePort`（[store_boundary.py](../src/veronica/adapters/store_boundary.py)），零 `sqlite3` 直接导入：
- **单机方案 A2**：默认使用纯 stdlib `SqliteAgentStoreBundle`（3 个独立 WAL+FULL SQLite 文件）。
- **多主机方案 A3**：可注入惰性导入 Apache-2.0 `asyncpg`（零 GPL/LGPL、`pyproject.toml` 保持零默认依赖）的 `PostgresAgentStoreBundle`（[postgres_store_boundary.py](../src/veronica/adapters/postgres_store_boundary.py)），每租户按 `tenant_id` 严格隔离查询三逻辑表，通过按租户 SHA-256 键派生的 `pg_advisory_lock` 实现多副本分布式 fencing（防跨副本预算超支与 `turn_id` 冲突、冷启 DDL `pg_advisory_xact_lock` 互斥、节点 `SIGKILL` 后由 PostgreSQL 自动释放会话锁），并以 `REPEATABLE READ` 只读事务输出与 SQLite / Go Witness 100% 兼容的防篡改审计快照。
  - **运行时一键切换**：为 `veronica serve-asgi` 或 `veronica serve-multitenant` 设置环境变量 `VERONICA_AGENT_POSTGRES_DSN=postgresql://<user>:<pass>@<host>:5432/<db>`（或在代码中传入 `MultiTenantPlatformRuntime(..., agent_postgres_dsn=...)`）即可将受治理 Agent 存储从本地 SQLite 无缝切换至 PostgreSQL；未设置时 100% 保持默认 SQLite 行为。
  - **只读编排与 SHA256 候选锁**：仓库根目录提供 [compose.a3.yaml](../compose.a3.yaml)、多阶段只读非 root 镜像 [Dockerfile.a3](../Dockerfile.a3)（[Dockerfile.a3.dockerignore](../Dockerfile.a3.dockerignore)）与三平台 14 包 SHA256 候选锁 [tools/runtime/requirements.a3.lock.json](../tools/runtime/requirements.a3.lock.json)（纳入 Apache-2.0 `asyncpg`，零 GPL/LGPL，`pyproject.toml` 保持零默认依赖），开箱即可启动 `veronica-a3` + `postgres:16-alpine` 双容器只读栈。
  - **一键双容器验真 CLI**：运行 `PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-a3-container-stack`（零宿主机第三方依赖，支持 `--contracts-only` 与 `--output <path>`）即可自动构建 `Dockerfile.a3` 并执行 `postgres:16-alpine` + 只读 `veronica-a3` Ed25519 / 只读 RBAC 职责分离与应急吊销 / 跨租户 `403` / `SIGKILL` 空目录冷启恢复与离线审计验真，输出带 `a3_container_stack_digest` 的防篡改报告并自动清理临时资源。
  - **生产加固 Kubernetes 多副本清单（CT708）**：[deploy/k8s/](../deploy/k8s/) 提供 2 副本零停机滚动更新（`maxUnavailable: 0`、`PodDisruptionBudget`、`podAntiAffinity`）、非 root UID `10001`、只读根文件系统、`CAP_DROP ALL`、`RuntimeDefault` Seccomp、`GET /ready`（PostgreSQL `SELECT 1`）与 `GET /health` 探针、`NetworkPolicy`（仅放行入站 `8080` 与出站 DNS `53`/PostgreSQL `5432`/HTTPS `443`）及 `Secret` 引用清单；运行 `PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-k8s-contracts` 即可零依赖校验全部安全与高可用契约并输出 `k8s_a3_contracts_digest`。
  - **一键双副本并发与故障切换验真 CLI（CT709）**：运行 `PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-a3-multi-replica`（零宿主机第三方依赖，支持 `--contracts-only` 与 `--output <path>`）即可在隔离网络同时拉起 2 个只读 `Dockerfile.a3` 副本与共享 `postgres:16-alpine`，实机验证双副本 `GET /ready`、并发屏障预算竞态严格 `1x200 + 1x403` 防超支、跨副本即时应急吊销、双副本同摘要审计与 `SIGKILL replica-a` 后 `replica-b` 零停机存活。

## 12. 可选多租户细粒度 RBAC 职责分离（CT699）

- 为 `veronica serve-asgi` 或 `veronica serve-multitenant` 指定 `--rbac-policy-file <path>`（或设置环境变量 `VERONICA_RBAC_POLICY_FILE=<path>`，防符号链接加载 `veronica-rbac-policy-v1` JSON）即可启用按 `(tenant_id, principal_id) -> roles` 的默认拒绝最小权限门控（[rbac_boundary.py](../src/veronica/adapters/rbac_boundary.py)）：
  - `tenant_admin`：租户全权限（含向 `agent_operator` 委派预算 Grant）。
  - `module_operator`：B08 受治理模块准入/下线/吊销/调用与模块审计，不可签发 Agent Grant 或执行 Agent 轮次。
  - `agent_operator`：查看自身 Grant、执行受治理 Agent 轮次与工具调用，不可签发/吊销 Grant 或变更 B08 模块状态。
  - `workorder_operator`：工单读写与工单审计。
  - `auditor`：全局只读（工单/模块/Agent 审计快照与只读列表），禁止任何写入或执行操作。
- 未配置策略文件时 100% 保持既有租户/主体隔离行为；配置后越权或未登记主体一律 fail-closed 返回 HTTP `403`。
- 启用 RBAC 后支持 `tenant_admin` 跨主体应急吊销本租户内已委派给 `agent_operator` 的任意 Grant（覆盖 SQLite / PostgreSQL 双存储），并提供只读 `GET /v1/tenants/<tenant_id>/rbac/whoami` 查询当前主体有效权限集合（零跨主体 PII）。

## 13. 受治理 Agent 产品闭环：持久化多轮会话、沙箱 B08 模块与零 CDN 工作台 UI（CT716–CT719）

- **持久化多轮 Agent 会话与 BP03R2 显式擦除（CT716）**：
  - `GET/POST /v1/tenants/<t>/agent/sessions`、`GET/DELETE /v1/tenants/<t>/agent/sessions/<s>` 与 `POST /v1/tenants/<t>/agent/sessions/<s>/turns` 同时覆盖 SQLite A2（独立第 4 WAL+FULL 库 `bp01_agent_sessions.sqlite`，启用 `PRAGMA secure_delete = ON` 并在擦除后执行 `wal_checkpoint(TRUNCATE)` 字节级物理覆写，保持既有 3 库审计快照与 Go Witness 100% 兼容）与 PostgreSQL A3（`bp01_agent_sessions` / `bp01_agent_session_messages` 表）。
  - 执行 `DELETE .../agent/sessions/<s>` 后立即擦除全部消息并写入不可变 `tombstone_digest`，后续轮次 fail-closed 返回 HTTP `403`（`agent-session-deleted`）；RBAC 模式下 `auditor` 仅读取零 PII 元数据/墓碑，`tenant_admin` 可执行跨主体应急擦除。
- **实用沙箱受治理 B08 工具模块集（CT717）**：
  - [modules/workspace_search_module/](../modules/workspace_search_module/)（`workspace-search-module`，能力 `workspace.readonly_search`）：支持 `list` / `read` / `search`，严格限制于运维显式注入的非符号链接绝对路径环境变量 `VERONICA_WORKSPACE_SEARCH_ROOT` 内，采用 POSIX `dir_fd` + `O_DIRECTORY | O_NOFOLLOW` + `O_NONBLOCK` + `fstat` `S_ISREG` 防止路径穿越、符号链接 TOCTOU 逃逸、FIFO 死锁与敏感文件（`.git`、`.ssh`、`.env*`、`*.pem`、`*.key`、`*secret*` 等）泄漏。
  - [modules/json_policy_eval_module/](../modules/json_policy_eval_module/)（`json-policy-eval-module`，能力 `policy.json_check`）：零磁盘零网络的纯内存严格 JSON 摘要（`digest`）、必填/禁用键检查（`check_required_keys`）与规范字节级键差集（`diff_keys`），受 32 KiB / 深度 16 / 4096 节点上限保护。
- **零 CDN 内置受治理工作台 UI（CT718）**：
  - 启动 `veronica serve-multitenant` 或 `veronica serve-asgi` 后直接访问 `GET /ui`（[workbench_ui.py](../src/veronica/workbench_ui.py)），零外部 CDN、零构建依赖、零 `localStorage`/`sessionStorage`/`cookie` 持久化、全 DOM `textContent` 防 XSS 并强制返回严格 CSP（`default-src 'none'`、`frame-ancestors 'none'`、`X-Content-Type-Options: nosniff`、`Cache-Control: no-store`），在安全上下文（`localhost` / HTTPS）支持纯内存 WebCrypto HMAC-SHA256 签名，一站式操作健康/就绪探针、诚实 r36 成熟度披露、RBAC 权限、B08 模块治理、BP03 Grant 预算与一键吊销、多轮工具会话、BP03R2 一键擦除、防篡改审计导出及外部生态客户端接入配置。

## 14. 开放生态受治理网关：OpenAI 兼容代理、MCP JSON-RPC 2.0 宿主与一键启动（CT720–CT723）

- **OpenAI 兼容受治理代理网关（CT720）**：
  - [openai_gateway_boundary.py](../src/veronica/adapters/openai_gateway_boundary.py) 暴露 `GET /v1/tenants/<t>/openai/v1/models`（仅返回调用主体当前活跃 BP03 Grant 允许的模型）与 `POST /v1/tenants/<t>/openai/v1/chat/completions`（通过 `Authorization: Bearer <grant_id>`、`X-Veronica-Grant-Id` 或请求体 `grant_id` 显式绑定 BP03 Grant，冲突/缺失/重复 `Authorization` 头、`stream: true`、`n != 1` 一律 fail-closed 返回 `400`），完整继承 HMAC/Ed25519 验签、RBAC 门控、BP03 硬预算熔断、应急吊销与 Go Witness 兼容的 3 库防篡改审计。
- **纯 stdlib MCP（`2025-03-26`）JSON-RPC 2.0 受治理工具宿主（CT721）**：
  - [mcp_server_boundary.py](../src/veronica/adapters/mcp_server_boundary.py) 同时提供 HTTP/ASGI `POST /v1/tenants/<t>/mcp` 与本地 stdio 子命令 `veronica serve-mcp --data-dir <dir> --tenant-id <t> --principal-id <p> [--admit <module>]`（冷启幂等、吊销不可重准入、帧长受 `MAX_BODY_BYTES` 限制、严格 RFC 8259 JSON）；严格先置鉴权、`tools/list` 仅暴露活跃 B08 模块、`tools/call` 强制执行 RBAC（`module:invoke`）与 B08 准入/吊销门控并落盘不可变模块审计。
- **一键本地工作台体验命令（CT722）**：
  - 运行 `PYTHONPATH=src python3 -B -m veronica.cli demo-workbench --work-dir /tmp/veronica-demo --port 8080`（默认绑定环回 `127.0.0.1`，支持 `--print-config-only`）自动初始化原子 `O_EXCL|O_NOFOLLOW` 安全沙箱目录、幂等准入 3 个 B08 模块并签发初始 BP03 Grant，一次性启动 `/ui` 工作台、OpenAI 兼容网关与 MCP HTTP 宿主。

## 15. r36 后置 Gate 自动化候选证据验真套件、8-Gate 准备总包与 Ed25519 纯 CLI 双语言签名链（CT724–CT736）

[gate_evidence_verifiers.py](../src/veronica/gate_evidence_verifiers.py)、[freeze_readiness_dossier.py](../src/veronica/freeze_readiness_dossier.py) 与 [signed_gate_bundle.py](../src/veronica/signed_gate_bundle.py) 面向 r36 Kernel Freeze 提供 3 项后置 Gate（`SecurityGate`、`ReliabilityGate`、`CompatibilityEvolutionGate`）纯 stdlib 全隔离自动化候选证据包（`veronica-r36-gate-evidence-v1`）、8-Gate 准备总包（`veronica-r36-freeze-readiness-dossier-v1`）以及外部职责分离 Ed25519 签发信封与签名总包（`veronica-r36-signed-gate-bundle-v1`），全部支持 Python CLI 与零外部依赖 Go `1.26.10` Witness（原生 `crypto/ed25519`）双语言离线验真：

```bash
# 1. SecurityGate（SEC-01..SEC-10：多租户/HMAC 轮换/RBAC/B08 沙箱/OpenAI/MCP/UI CSP/BP03R2 字节擦除/零密钥泄漏）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-security-gate \
  --output /tmp/veronica-security-gate.json
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-security-gate \
  --verify-file /tmp/veronica-security-gate.json

# 2. ReliabilityGate（REL-01..REL-08：并发屏障预算竞态/多租户突发/冷重启/真实进程 SIGKILL 恢复/篡改隔离//ready 503/PostgreSQL 锁恢复/审计确定性）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-reliability-gate \
  --output /tmp/veronica-reliability-gate.json
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-reliability-gate \
  --verify-file /tmp/veronica-reliability-gate.json

# 3. CompatibilityEvolutionGate（CMP-01..CMP-08：OpenAPI 3.1/OpenAI/MCP 协商/3 库审计/4 模块依赖闭包/A2+A3 锁与 go.mod 零依赖/无 .git 复现/8-Gate 冻结链）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-compatibility-gate \
  --output /tmp/veronica-compatibility-gate.json
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-compatibility-gate \
  --verify-file /tmp/veronica-compatibility-gate.json

# 4. 一键聚合生成 r36 8-Gate 正式审签准备总包（CT728–CT730）并离线复验
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli build-freeze-readiness-dossier \
  --security-evidence /tmp/veronica-security-gate.json \
  --reliability-evidence /tmp/veronica-reliability-gate.json \
  --compatibility-evidence /tmp/veronica-compatibility-gate.json \
  --output /tmp/veronica-freeze-readiness-dossier.json
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli build-freeze-readiness-dossier \
  --verify-file /tmp/veronica-freeze-readiness-dossier.json

# 5. 独立 Go Witness 跨语言离线验真（防篡改、防跨 Gate 替换、防重复 JSON 键）
(
  cd tools/witness_go
  go run . verify-gate-evidence --expected-gate SecurityGate /tmp/veronica-security-gate.json
  go run . verify-gate-evidence --expected-gate ReliabilityGate /tmp/veronica-reliability-gate.json
  go run . verify-gate-evidence --expected-gate CompatibilityEvolutionGate /tmp/veronica-compatibility-gate.json
  go run . verify-freeze-readiness-dossier /tmp/veronica-freeze-readiness-dossier.json
)

# 6. 外部 Ed25519 职责分离纯 CLI 签发、双语言离线验签与一键沙箱演练（CT731–CT736）
# （build-gate-keyring 与 --verify-file 为纯 stdlib；签发/聚合/演练需带锁定 cryptography 的隔离环境如 tools/runtime/.venv/bin/python；Go Witness 零外部依赖）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli build-gate-keyring \
  --spec-file /path/to/keyring_spec.json --enforce-separation-of-duties --output /tmp/trusted_keyring.json
PYTHONPATH=src:spec/contract/source_inputs tools/runtime/.venv/bin/python -B -m veronica.cli verify-signed-gate-bundle \
  --file /path/to/signed_gate_bundle.json \
  --keyring-file /tmp/trusted_keyring.json \
  --enforce-separation-of-duties
(cd tools/witness_go && go run . verify-signed-gate-bundle --keyring /tmp/trusted_keyring.json /path/to/signed_gate_bundle.json)
PYTHONPATH=src:spec/contract/source_inputs tools/runtime/.venv/bin/python -B -m veronica.cli rehearse-8gate-signoff \
  --require-go-witness --output /tmp/veronica-8gate-rehearsal.json
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli rehearse-8gate-signoff \
  --verify-file /tmp/veronica-8gate-rehearsal.json
```

完整外部 8-Gate 签发清单与操作步骤见 [R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md](../plans/contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md)。

> 诚实边界：以上 3 份证据包与准备总包均强制携带 `prototype_only: true`、`formal_gate_passed: false` / `formal_kernel_freeze_passed: false` 与全部 8 项诚实成熟度标志，供独立 Gate 审签方作为可复现技术证据消费，绝不自动等同于正式 Gate 签发、公开激活或生产批准。

## 16. r36 受治理部署资格自动化验真套件与生产运维手册（CT738–CT740）

[deployment_qualification_verifier.py](../src/veronica/deployment_qualification_verifier.py) 面向 `DeploymentQualificationGate` 提供纯 stdlib 全隔离 8 项部署资格探测（`DQ-01`..`DQ-08`：K8s 加固契约、入口安全头与 `/health`+`/ready` 零 PII+`413`、3 阶段零停机密钥轮换与防重放、防符号链接 SQLite 在线热备与清空恢复连续性、Prometheus `/metrics` SLO 与零 PII、A2/A3 容器与三平台锁供应链、子进程 `SIGKILL` 恢复与存储异常 `/ready` `503`、以及上游 `KernelBaselineRevision` 与 CT737 归档 9 方 SoD 公钥环/签名总包全量结构锚定），并支持 Python CLI 与零外部依赖 Go Witness 第 12 子命令双语言离线验真：

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-deployment-qualification \
  --output /tmp/veronica-deployment-qualification.json
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-deployment-qualification \
  --verify-file /tmp/veronica-deployment-qualification.json
(cd tools/witness_go && go run . verify-deployment-qualification /tmp/veronica-deployment-qualification.json)
```

完整生产上线核查、零停机密钥轮换、备份恢复与 Prometheus SLO 告警规程见 [R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md](../plans/contract_foundation/R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md)。

> 诚实边界：`veronica-r36-deployment-qualification-v1` 强制保持 `prototype_only: true`、`formal_deployment_qualification_passed: false`、`public_activation_created: false`、`production_approved: false` 及全部 8 项诚实成熟度标志，供真实目标生产环境审签使用，绝不自动替代正式 `DeploymentQualificationGate` 或 `ProductionApproval`。

## 17. r36 生产就绪总控闭环与 `ProductionApproval` 最终审签总包（CT741–CT743）

[production_readiness_verifier.py](../src/veronica/production_readiness_verifier.py) 面向 `ModuleAdmissionGate`、`ScenarioEvaluation` 与 `ProductionReadiness` 提供纯 stdlib 全隔离 8 项生产就绪探测（`PR-01`..`PR-08`：4 规范 `modules/` 准入/沙箱与级联吊销、多轮会话 B08 工具调用与 BP03R2 字节级擦除、OpenAI 硬预算/吊销与 MCP `-32003` 生态治理、零 CDN 工作台 `/ui` 与 RBAC 职责分离、上游 8+1 Ed25519 归档签名总包与 9 方 SoD 锚定、实时 `DQ-01`..`DQ-08` 部署资格锚定、无 `.git` 治理手册自包含与零私钥检查、以及 8 项诚实成熟度与零外部依赖边界），并支持 Python CLI 与零外部依赖 Go Witness 第 13 子命令双语言离线验真：

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-production-readiness \
  --output /tmp/veronica-production-readiness.json
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-production-readiness \
  --verify-file /tmp/veronica-production-readiness.json
(cd tools/witness_go && go run . verify-production-readiness /tmp/veronica-production-readiness.json)
```

完整最终生产批准核查清单、不可变锚点与签批流程见 [R36_PRODUCTION_APPROVAL_SIGNOFF_PACKET.md](../plans/contract_foundation/R36_PRODUCTION_APPROVAL_SIGNOFF_PACKET.md)。

> 诚实边界：`veronica-r36-production-readiness-v1` 强制保持 `prototype_only: true`、`formal_module_admission_passed: false`、`formal_scenario_evaluation_passed: false`、`formal_production_readiness_passed: false`、`public_activation_created: false`、`production_approved: false` 及全部 8 项诚实成熟度标志，最终 `ProductionApproval` 必须由授权负责人在目标生产环境独立签批。
