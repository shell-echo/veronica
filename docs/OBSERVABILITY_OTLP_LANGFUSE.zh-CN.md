<p align="right"><a href="OBSERVABILITY_OTLP_LANGFUSE.md">English</a> · <a href="OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md"><strong>简体中文</strong></a></p>

# Veronica 零依赖 OTLP 链路追踪与 Langfuse 集成指南

> **范围与诚实边界**：本可观测性链路属于应用层内部原型能力（`application_internal_prototype`，在 [平台扩展底座能力台账](PLATFORM_EXTENSION_FOUNDATION.zh-CN.md) 标记为 `CAP-13` `partial`）。它对业务执行保持**非权威**、**尽力投递（队列满时丢弃最新 span）**与 **fail-open**，同时对外部数据导出强制执行 **fail-closed** 授权校验，绝不替代防篡改审计快照、离线 Witness 验真或预算结算账本。

---

## 1. 架构总览（零第三方依赖）

Veronica 完全基于 Python 3.14+ 标准库实现 OpenTelemetry（OTLP/HTTP JSON）采集与导出：

| 模块 | 关键路径 | 核心职责 |
| :--- | :--- | :--- |
| **链路数据模型** | `src/veronica/telemetry/model.py` | 不可变 `TelemetrySpan`、`TraceHandle`、封闭阶段/错误词表以及逻辑阶段代码锚点表。 |
| **并发流上下文隔离** | `src/veronica/telemetry/context.py` | 通过 `IsolatedStreamIterator` 为每条 SSE 流分配独立 `contextvars.Context`，防止并发交错请求发生 Trace 串线。 |
| **隐私与导出策略** | `src/veronica/telemetry/policy.py` | 执行 `TelemetryExportAuthorizer`（带非阻塞超时）、零 PII `prod_zero_pii` 与脱敏 `dev_whitebox`（剥离 URL 凭据与查询串）。所有模式均禁止导出 `reasoning_content`。 |
| **采样与管道** | `src/veronica/telemetry/{ports,pipeline,observers}.py` | 确定性根采样、单次运行 Span 上限、多 Sink 扇出及异常隔离观察者桥接。 |
| **OTLP 编码器** | `src/veronica/adapters/otlp_codec.py` | 编码 OTLP/HTTP JSON v1（`resourceSpans -> scopeSpans -> spans`），严格处理数值与布尔类型。 |
| **Langfuse 与标准投影** | `src/veronica/adapters/langfuse_projection.py` | 经 `VERONICA_OTLP_PROJECTION` 显式选择 `standard`、`langfuse_v3` 或 `langfuse_v4`（自动发送 `x-langfuse-ingestion-version: 4` 启用原生 v4 observations-first 摄入）。 |
| **异步 HTTP 导出器** | `src/veronica/adapters/otlp_http_sink.py` | 基于 `PinnedEgressHttpClient` 的有界导出器，严格区分公网与私网 CIDR、写入前复核授权、内置熔断器并与停机排水集成。 |

---

## 2. 链路树与采集的 Span

每次受追踪执行（同步、SSE、单轮、工具循环或 OpenAI 网关）都会生成层级因果树：

```text
veronica.agent.run
├── veronica.ingress.route_and_policy
├── veronica.context.compaction
├── veronica.budget.fence
├── veronica.llm.generation
├── veronica.tool.exec
│   ├── veronica.vision.review        （可选多模态草稿视觉评审）
│   └── veronica.delegation.run       （可选子代理委托）
│       ├── veronica.llm.generation
│       └── veronica.tool.exec
├── veronica.tool.projection          （发生负载缩减或截断时上报）
└── veronica.completion.gate / veronica.plan.updated / veronica.loop.guard
```

| Span 名称 | 记录的关键信号 |
| :--- | :--- |
| `veronica.agent.run` | 规范化任务结果 `task_outcome`、总 Token（会话与同步入口）及主循环提示词缓存三元组（`main_loop_prompt_tokens`、`cached_prompt_tokens`、`cache_hit_ratio`）。 |
| `veronica.ingress.route_and_policy` | 入口面、暴露/延迟工具数、沙箱/规划/外部 MCP/记忆开关、实际注入记忆数与容灾候选数。 |
| `veronica.context.compaction` | 压缩层级（L1/L2/L3）、模式、触发原因、前后 Token 与紧急溢出标记。 |
| `veronica.budget.fence` | 请求与生效 `max_tokens`、约束来源与运行时截断告警。 |
| `veronica.llm.generation` | Provider/模型、线协议（`openai_chat`/`openai_responses`/`anthropic_messages`/`gemini_generate`）、容灾与跳过熔断、TTFE、耗时、`gen_ai.usage.input_tokens`、缓存读取 Token、Langfuse 互斥拆分的 `usage_details`（`input` 与 `input_cache_read`）及结束原因。 |
| `veronica.tool.exec` | 串/并行耗时（`parallel_batch_size`）、工具来源（`builtin` \| `external_mcp` \| `module`）、`sandbox_verify_artifact` 验证结果，以及脱敏的外部 MCP 名称（仅 `dev_whitebox`）。 |
| `veronica.delegation.run` | 委托模式（`isolated` \| `snapshot` \| `explorer` \| `reviewer`）、步数/工具数、总 Token 与子代理子 Span（`is_subagent_tool=true`）。 |
| `veronica.tool.projection` | 原始/瘦身/投影字节数、`result_ref` 标记、截断标记或执行后序列化异常。 |
| `veronica.completion.gate` 等守卫 | 未满足完成原因（`nudge`/`final`）、计划更新、孤儿工具声明计数（`claim_reconciliation`）、防死循环原因、工具调用恢复与降级汇总。 |

---

## 3. 导出模式与授权边界

外部导出**默认关闭**（`VERONICA_OTLP_EXPORT_ENABLED=false`）。

| 模式（Profile） | 适用场景 | 导出内容 | 授权要求 |
| :--- | :--- | :--- | :--- |
| `prod_zero_pii`（默认） | 预发 / 受控生产观测 | 闭集阶段名、耗时、数值统计、错误码及白名单模型/Provider 名（`VERONICA_OTLP_KNOWN_SAFE_*`）。**严禁导出提示词、回复、原始 ID 或 `reasoning_content`。** | 须注入权威 `TelemetryExportAuthorizer`（或显式启用本地合成原型选项）。 |
| `dev_whitebox` | 本地 / 受批准内网排障 | 附加有界脱敏摘要（`<= 1024` 字节）与会话/运行 ID；剥离 URL 凭据与查询参数，禁止任何密钥与 `reasoning_content`。 | 默认拒绝公网端点；须获授权器批准且显式开启 `VERONICA_OTLP_ALLOW_REMOTE_DEV_WHITEBOX=true`。 |

> **生产治理红线**：内置 `PrototypeDeploymentExportAuthorizer` 仅放行合成前缀（`proto:`、`dev:`、`test:`）发往本机/私网。普通业务流量（`runtime:`）在注入正式 `TelemetryExportAuthorizer`（`MultiTenantPlatformRuntime(..., telemetry_authorizer=...)`）前保持 **fail-closed 零字节外发**（`DenyAllExportAuthorizer`）。严禁将业务流量伪装为合成前缀。

---

## 4. 接入方案

### 方案 A：本地可选自建 Langfuse v4（Docker Compose）

叠加启动隔离的本地 Langfuse v4（`4.107.0`）+ ClickHouse（`26.3.87.14`）。仅 Langfuse Web 绑定 `127.0.0.1:3000`，其余数据库与对象存储均不暴露宿主机端口（`LANGFUSE_POSTGRES_PASSWORD` 请使用 URL 安全字母数字）。

```sh
export VERONICA_INTERSERVICE_SECRET="<generate-random-secret>"
export LANGFUSE_NEXTAUTH_SECRET="<generate-random-secret>"
export LANGFUSE_SALT="<generate-random-secret>"
export LANGFUSE_ENCRYPTION_KEY="<generate-64-hex-chars>"
export LANGFUSE_POSTGRES_PASSWORD="<generate-url-safe-password>"
export LANGFUSE_CLICKHOUSE_PASSWORD="<generate-random-password>"
export LANGFUSE_REDIS_PASSWORD="<generate-random-password>"
export LANGFUSE_MINIO_ROOT_USER="langfuse-minio"
export LANGFUSE_MINIO_ROOT_PASSWORD="<generate-random-password>"

docker compose -f deploy/compose/multitenant.yaml \
               -f deploy/compose/observability.langfuse.yaml up -d --build
```

打开 `http://127.0.0.1:3000` 创建项目并复制 Public/Secret Key，随后重建 `multitenant`（`VERONICA_OTLP_ALLOWED_PRIVATE_CIDRS` 自动继承 `${LANGFUSE_EGRESS_SUBNET:-172.30.240.0/24}`）：

```sh
export VERONICA_OTLP_EXPORT_ENABLED="true"
export VERONICA_OTLP_PROJECTION="langfuse_v4"
export VERONICA_OTLP_PROFILE="dev_whitebox"
export VERONICA_OTLP_PROTOTYPE_LOCAL_OPT_IN="true"
export VERONICA_OTLP_KNOWN_SAFE_MODELS="veronica-stub-v1"
export VERONICA_OTLP_KNOWN_SAFE_PROVIDERS="stub"
export VERONICA_LANGFUSE_PUBLIC_KEY="pk-lf-..."
export VERONICA_LANGFUSE_SECRET_KEY="sk-lf-..."

docker compose -f deploy/compose/multitenant.yaml \
               -f deploy/compose/observability.langfuse.yaml up -d --force-recreate multitenant
```

> **Langfuse v4 接口提示**：全新部署的 Langfuse v4 运行在 `events_only` 模式（旧版 `/api/public/traces/{id}` 返回 `404`），请使用 `GET /api/public/v2/observations?traceId=<trace_id>&fields=core,basic,time,io,metadata,model,usage` 回读。

### 方案 B：对接外部 Langfuse（Langfuse Cloud 或远程自建）

无需本地容器。使用无后端叠加层 `deploy/compose/observability.otlp.yaml` 直接指向欧盟云（`https://cloud.langfuse.com/api/public/otel/v1/traces`）、美国云（`https://us.cloud.langfuse.com/api/public/otel/v1/traces`）或远程 HTTPS 自建实例：

```sh
export VERONICA_OTLP_EXPORT_ENABLED="true"
export VERONICA_OTLP_ENDPOINT="https://cloud.langfuse.com/api/public/otel/v1/traces"
export VERONICA_OTLP_PROJECTION="langfuse_v4"         # 外部为 v3 时改为 "langfuse_v3"
export VERONICA_OTLP_PROFILE="prod_zero_pii"          # 外部 SaaS 推荐默认零 PII
export VERONICA_OTLP_KNOWN_SAFE_MODELS="gpt-4.1-mini,deepseek-chat"
export VERONICA_OTLP_KNOWN_SAFE_PROVIDERS="openai_compat,anthropic"
export VERONICA_LANGFUSE_PUBLIC_KEY="pk-lf-..."
export VERONICA_LANGFUSE_SECRET_KEY="sk-lf-..."

docker compose -f deploy/compose/multitenant.yaml \
               -f deploy/compose/observability.otlp.yaml up -d --build
```

**外部接入安全规则**：
- **授权器必填**：普通 `runtime:` 业务流量仍需注入正式 `TelemetryExportAuthorizer`。
- **公私网出站隔离**：公网 HTTPS 仅放行全球可路由 IP（拦截 RFC 1918、回环、链路本地、IMDS 与 CGNAT）；私有 VPC 目标须显式配置 `VERONICA_OTLP_ALLOWED_PRIVATE_CIDRS="<vpc-subnet>"` 并提供受信任 CA 证书。
- **凭据优先级**：设置 `VERONICA_OTLP_BASIC_USER` / `_PASSWORD` 时仅使用该对（不与 `VERONICA_LANGFUSE_*` 混拼）；Langfuse 密钥仅在 `langfuse_v4` / `langfuse_v3` 模式下生效。

### 方案 C：切换至其他标准 OTLP 后端（Phoenix、Jaeger、Tempo、OTel Collector）

```sh
export VERONICA_OTLP_EXPORT_ENABLED="true"
export VERONICA_OTLP_ENDPOINT="http://127.0.0.1:4318/v1/traces"
export VERONICA_OTLP_PROJECTION="standard"
export VERONICA_OTLP_ALLOW_INSECURE_LOCAL_HTTP="true"
export VERONICA_OTLP_ALLOW_LOOPBACK="true"
```

---

## 5. 核心环境变量与零 PII 运维指标

| 环境变量 | 默认值 | 说明 |
| :--- | :--- | :--- |
| `VERONICA_OTLP_EXPORT_ENABLED` | `false` | OTLP 管道总开关 |
| `VERONICA_OTLP_ENDPOINT` | `""` | 精确 OTLP/HTTP traces 地址（配置异常时 fail-open 启动并置 `veronica_telemetry_config_valid=0`） |
| `VERONICA_OTLP_PROJECTION` | `standard` | 方言：`standard`、`langfuse_v3` 或 `langfuse_v4` |
| `VERONICA_OTLP_PROFILE` | `prod_zero_pii` | `prod_zero_pii`（闭集零 PII）或 `dev_whitebox`（有界脱敏摘要） |
| `VERONICA_LANGFUSE_INGESTION_VERSION` | `""` | `langfuse_v4` 自动发 `4`；`langfuse_v3` 可选设 `3`；`standard` 模式下忽略 |
| `VERONICA_OTLP_KNOWN_SAFE_MODELS` / `_PROVIDERS` / `_OFFERINGS` | `""` | `prod_zero_pii` 逗号分隔白名单（未登记值投影为 `unregistered_*`） |
| `VERONICA_OTLP_ALLOW_PUBLIC_HTTPS` | 自动（`https` 且无私网 CIDR 时为 `true`） | 是否允许访问公网可路由 HTTPS 端点 |
| `VERONICA_OTLP_ALLOWED_PRIVATE_CIDRS` | `""` | 允许访问的私网/回环网段（逗号分隔） |
| `VERONICA_OTLP_ALLOW_INSECURE_LOCAL_HTTP` | `false` | 仅在放行私网/回环 CIDR 内允许明文 HTTP |
| `VERONICA_OTLP_ALLOW_REMOTE_DEV_WHITEBOX` | `false` | 向非私网端点使用 `dev_whitebox` 所需的显式确认开关 |

**零 PII 诊断指标（`GET /metrics?format=prometheus`）**：
- **配置与授权**：`veronica_telemetry_enabled`、`veronica_telemetry_config_valid`、`veronica_telemetry_authorizer_configured`、`veronica_telemetry_config_errors_total`
- **导出与错误**：`veronica_telemetry_spans_exported_total`、`veronica_telemetry_spans_dropped_total`、`veronica_telemetry_export_failures_total`、`veronica_telemetry_export_auth_errors_total`、`veronica_telemetry_export_timeouts_total`、`veronica_telemetry_export_rejected_4xx_total`、`veronica_telemetry_partial_rejected_total`
- **策略拒绝与背压**：`veronica_telemetry_auth_denied_total`、`veronica_telemetry_dropped_auth_revoked_total`、`veronica_telemetry_dropped_queue_full_total`、`veronica_telemetry_dropped_tenant_quota_total`、`veronica_telemetry_dropped_shutdown_total`、`veronica_telemetry_dropped_circuit_open_total`、`veronica_telemetry_queue_bytes`、`veronica_telemetry_circuit_open`

---

## 6. 可运行示例与实时兼容门禁

运行零依赖离线示例（启动进程内回环 Collector，验证默认拒绝、Langfuse v4 链路树与脱敏边界）：

```sh
PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/governed_otlp_langfuse_demo.py
```

对接已运行的 Langfuse `4.107.0` 实例执行真实摄入与回读门禁（私网 HTTPS 请一并设置 `VERONICA_TEST_LANGFUSE_ALLOWED_PRIVATE_CIDRS`）：

```sh
VERONICA_TEST_LANGFUSE_URL="http://127.0.0.1:3000" \
VERONICA_TEST_LANGFUSE_PUBLIC_KEY="pk-lf-..." \
VERONICA_TEST_LANGFUSE_SECRET_KEY="sk-lf-..." \
PYTHONPATH=src:spec/contract/source_inputs python3.14 -B -m unittest -v tests/integration/test_langfuse_live_smoke.py
```
