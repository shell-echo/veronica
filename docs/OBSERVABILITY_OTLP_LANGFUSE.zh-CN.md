<p align="right"><a href="OBSERVABILITY_OTLP_LANGFUSE.md">English</a> · <a href="OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md"><strong>简体中文</strong></a></p>

# Veronica 零依赖 OTLP 链路追踪与 Langfuse 集成指南

**适用范围与诚实边界**：本可观测性链路属于应用层内部原型能力（`application_internal_prototype`，在[平台扩展底座能力台账](PLATFORM_EXTENSION_FOUNDATION.zh-CN.md)中标记为 `partial`）。它对受治理业务执行严格保持**非权威**、**尽力投递（best-effort，不做批次无限重试，队列满时丢弃最新 span）**与 **fail-open**，同时对外部遥测数据导出强制执行 **fail-closed** 授权校验。它**不能**替代工作单、受治理模块与 Agent 执行的防篡改审计快照、离线 Witness 验真、技术用量结算账本或可验证会话擦除完成证明。

## 架构总览

Veronica 仅基于 Python 3.14+ 标准库完成结构化执行链路采集与导出，零第三方强制依赖：

- **内部 Trace 核心（`src/veronica/telemetry/`）**：
  - `model.py`：深不可变 `TelemetrySpan`、`TraceHandle`、`SpanEvent`、`SpanLink`、封闭词表（涵盖同步与流式入口面）以及逻辑阶段到源码符号的静态 `ANCHOR_REGISTRY`。
  - `context.py`：帧级 `ContextVar` 绑定与 `IsolatedStreamIterator`，为每条 SSE 流提供独占 `contextvars.Context`，防止同租户非 LIFO 并发交错流之间发生 Trace、路由固定状态或执行回执串线。
  - `policy.py`：`TelemetryExportAuthorizer` 端口（绑定导出资格、数据处理决策与最终操作授权，并对自定义授权器强制非阻塞有界超时）、`prod_zero_pii` 闭集投影，以及 `dev_whitebox` 有界 fail-closed 脱敏（剥离 URL userinfo、全部 URL 查询参数/片段以及控制字符混淆凭据）。`reasoning_content` 与 `thinking_delta` 在所有模式下均严格禁止导出。
  - `ports.py`、`pipeline.py`、`observers.py`：非阻塞 `TelemetrySinkPort` 接口、保留租户身份的 `CompositeTelemetrySink` 组合扇出、确定性根采样、带根节点预留的运行级 Span 上限，以及异常隔离的观察者桥接（`compose_telemetry_observer` 将原业务回调置于遥测 `try/except` 之外，不吞掉业务异常）。
- **受控 OTLP 适配器（`src/veronica/adapters/`）**：
  - `otlp_codec.py`：OTLP/HTTP JSON v1 线协议编码器（`resourceSpans -> scopeSpans -> spans`、`uint64` 纳秒字符串、`bool` 优先于 `int` 的 `AnyValue` 编码、严格 ASCII `int64` `partialSuccess.rejectedSpans` 解析）。
  - `langfuse_projection.py`：显式 `StandardOtlpProjection`、`LangfuseV3Projection` 与 `LangfuseV4Projection`（通过 `VERONICA_OTLP_PROJECTION` 显式指定，绝不从 URL 子串猜测）。`langfuse_v4` 自动附带 `x-langfuse-ingestion-version: 4` 以启用原生 v4 observations-first 摄入，同时保留 `langfuse_v3` 向后兼容。
  - `otlp_http_sink.py`：基于 `PinnedEgressHttpClient` 的异步有界导出器，强制区分全球可路由公网 IP 与显式声明私网 CIDR、支持停机排水可中断的 DNS/TCP/TLS 与多 IP 容灾切换、在 TLS 握手完成后且首个 HTTP 字节写出前再次复核授权、内置 `CLOSED -> OPEN -> HALF_OPEN` 熔断器，并与 `RuntimeLifecycleManager` 优雅排水无缝集成。

## 采集的内部链路 Span

每次受追踪执行（覆盖同步会话、SSE 会话、直接单轮执行、工具循环以及 OpenAI Chat/Responses 同步与流式网关）都会生成层级因果链路树：

- `veronica.agent.run`（根节点，所有入口面均记录规范化后的 `veronica.harvest.task_outcome`，会话与同步入口汇总 `veronica.harvest.total_tokens`；会话回合在主循环 `prompt_tokens > 0` 时原子附加主循环缓存三元组 `veronica.harvest.main_loop_prompt_tokens`、`veronica.harvest.cached_prompt_tokens` 与 `veronica.harvest.cache_hit_ratio`；OpenAI Chat/Responses SSE 流则在 `veronica.llm.generation` 子节点记录逐次尝试的 Token 用量）
  - `veronica.ingress.route_and_policy`（入口面、暴露/延迟工具数、沙箱/规划/外部 MCP/长期记忆开关、外部 MCP 发现与错误数（无活跃工具时仍可上报）、过滤截断后的实际记忆注入数、恢复回执注入标志与容灾候选数）
  - `veronica.context.compaction`（L1/L2/L3 压缩层级、模式、触发原因、前后 Token 与紧急溢出标志）
  - `veronica.budget.fence`（请求与生效 `max_tokens`、约束来源、运行时截断告警）
  - `veronica.llm.generation`（每次尝试的 Provider/模型、线协议含 `openai_chat`/`openai_responses`/`anthropic_messages`/`gemini_generate`、容灾标志、跳过的熔断通道、客户端可观测 TTFE、耗时、包含缓存的完整 `gen_ai.usage.input_tokens`、命中缓存时的 `gen_ai.usage.cache_read.input_tokens`、面向 Langfuse v3/v4 计费互斥拆分的 `usage_details`（`input` 与 `input_cache_read`）、结束原因及结构化输出校验状态；注：Anthropic `cache_creation_input_tokens` 当前在非权威遥测中仍归入未命中缓存的 `input`）
  - `veronica.tool.exec`（串行与并行只读工具批次的精确耗时与 `veronica.parallel_batch_size`、基于真实运行时绑定的 `veronica.tool.source`（`builtin` | `external_mcp` | `module`）、`sandbox_verify_artifact` 确定性验证状态与缺陷计数，并作为嵌套 `veronica.vision.review`（含进入 `_execute_vision_review` 后的 `veronica.vision.is_draft` 标识）与 `veronica.delegation.run` 的父节点；仅 `dev_whitebox` 下为外部 MCP 附加脱敏的 `veronica.mcp.server_id` 与 `veronica.mcp.remote_tool_name`）
  - `veronica.delegation.run`（闭集 `veronica.delegation.mode`（`isolated` | `snapshot` | `explorer` | `reviewer`）、`steps_used`、`tools_attempted_count`、`tools_completed_count` 与 `total_tokens`，并作为子代理内部 `veronica.llm.generation` 与只读 `veronica.tool.exec`（`veronica.delegation.is_subagent_tool=true`）的父节点）
  - `veronica.tool.projection`（在发生负载缩减或源截断时记录 `raw_utf8_bytes`、`slimmed_utf8_bytes`、`projected_utf8_bytes`、`result_ref` 与破坏性截断标记；或在 `veronica.tool.exec` 成功后发生严格序列化失败时互斥记录单次错误）
  - `veronica.completion.gate`（循环中 `phase=nudge` 与终态 `phase=final` 的闭集 `unmet_reasons`）、`veronica.plan.updated`、`veronica.tool.claim_reconciliation`（有界 `orphan_count`，严禁外发原始 `call_id`）、`veronica.loop.guard`（独立闭集 `veronica.guard.reason` 词表）、`veronica.llm.tool_call_recovery`、`veronica.loop.fallback_summary`

## 导出模式与授权边界

外部导出**默认关闭**（`VERONICA_OTLP_EXPORT_ENABLED=false`）。

| 模式（Profile） | 适用场景 | 导出内容 | 授权要求 |
| :--- | :--- | :--- | :--- |
| `prod_zero_pii`（默认） | 预发 / 受控生产观测 | 闭集阶段名、耗时、数值型 Token/字节统计、闭集错误码、白名单模型/Provider/Offering 名称（`VERONICA_OTLP_KNOWN_SAFE_*`）、逻辑代码锚点。不含 Prompt、输出内容、原始 ID 或 `reasoning_content`。 | 须注入权威导出授权器 `TelemetryExportAuthorizer`（或显式启用本地合成原型选项）。 |
| `dev_whitebox` | 本地 / 受批准内网排障 | 在显式提供诊断属性时附加有界脱敏摘要（`<= 1024` UTF-8 字节）与会话/运行关联 ID；统一剥离 URL userinfo 与全部查询串/片段，禁止任何密钥与 `reasoning_content`。 | 默认拒绝公网端点；须指向本机/已放行私网，或同时获得授权器批准并显式开启 `VERONICA_OTLP_ALLOW_REMOTE_DEV_WHITEBOX=true`。 |

> **生产治理红线**：内置的 `PrototypeDeploymentExportAuthorizer` 同时校验**合成来源前缀**（`proto:`、`dev:`、`test:`）**且**目标为**本机/私有内网**。普通业务流量（`runtime:`）在未通过 `MultiTenantPlatformRuntime(..., telemetry_authorizer=...)` 或 `build_telemetry_pipeline_from_env(..., authorizer=...)` 注入正式导出授权器及逐次执行治理引用之前，将保持 **fail-closed 拒绝外发**（`DenyAllExportAuthorizer`，导出字节数为 0）。严禁把真实业务流量伪装为合成测试前缀。

## 方案 A：本地可选自建 Langfuse v4 套件（Docker Compose）

将 Veronica 与隔离部署的本地 Langfuse v4 栈（`4.107.0` + ClickHouse `26.3.87.14`）叠加启动。仅 Langfuse Web 绑定在 `127.0.0.1:3000`，Postgres、ClickHouse、Redis 与 MinIO 均留在 Docker 内部网络且不暴露宿主机端口。由于 `DATABASE_URL` 直接拼接密码，`LANGFUSE_POSTGRES_PASSWORD` 请使用 URL 安全的字母数字字符：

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

打开 `http://127.0.0.1:3000`（锁定 Langfuse `4.107.0`）创建项目并复制 Public/Secret API Key，然后重建 `multitenant` 容器加载环境变量（`VERONICA_OTLP_ALLOWED_PRIVATE_CIDRS` 默认复用 `${LANGFUSE_EGRESS_SUBNET:-172.30.240.0/24}`，自定义子网时自动保持一致）：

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

> **Langfuse v4 接口说明**：全新部署的 Langfuse v4 运行在 `events_only`（observations-first）模式，旧版 `/api/public/traces/{id}` 会返回 HTTP `404`。程序化回读请使用 `GET /api/public/v2/observations?traceId=<trace_id>&fields=core,basic,time,io,metadata,model,usage`。

## 方案 B：对接外部 Langfuse 服务（Langfuse Cloud 或远程自建）

Veronica **完全不需要在本地运行 Langfuse 容器**。得益于标准 OTLP/HTTP JSON 协议与 `PinnedEgressHttpClient`（完整保留固定 IP 拨号、TLS SNI、证书主机名校验与原始 `Host` 头），你可以直接对接：

- **Langfuse Cloud（欧盟区）**：`https://cloud.langfuse.com/api/public/otel/v1/traces`
- **Langfuse Cloud（美国区）**：`https://us.cloud.langfuse.com/api/public/otel/v1/traces`
- **团队/公司公网或私网 VPC 自建 Langfuse（v4 / v3）**：`https://langfuse.example.com/api/public/otel/v1/traces`

容器化部署可直接叠加无本地后端容器的 `deploy/compose/observability.otlp.yaml` overlay，或直接在宿主进程设置环境变量：

```sh
export VERONICA_OTLP_EXPORT_ENABLED="true"
export VERONICA_OTLP_ENDPOINT="https://cloud.langfuse.com/api/public/otel/v1/traces"
export VERONICA_OTLP_PROJECTION="langfuse_v4"         # 外部为旧版 v3 时改为 "langfuse_v3"
export VERONICA_OTLP_PROFILE="prod_zero_pii"          # 对接外部 SaaS 强烈建议保持默认零 PII 模式
export VERONICA_OTLP_KNOWN_SAFE_MODELS="gpt-4.1-mini,deepseek-chat"
export VERONICA_OTLP_KNOWN_SAFE_PROVIDERS="openai_compat,anthropic"
export VERONICA_LANGFUSE_PUBLIC_KEY="pk-lf-..."
export VERONICA_LANGFUSE_SECRET_KEY="sk-lf-..."

docker compose -f deploy/compose/multitenant.yaml \
               -f deploy/compose/observability.otlp.yaml up -d --build
```

对接外部服务时请务必确认以下安全规则：

1. **正式业务仍需授权器**：上述环境变量负责打通外部网络与协议参数；普通 `runtime:` 流量在注入正式导出授权器 `TelemetryExportAuthorizer`（`MultiTenantPlatformRuntime(..., telemetry_authorizer=...)`）之前仍会被 `DenyAllExportAuthorizer` 拦截。
2. **公网与私网 VPC 出站隔离**：
   - 公网 HTTPS 目标（`VERONICA_OTLP_ALLOW_PUBLIC_HTTPS`，在 `https` 且未配置私网 CIDR 时默认为 `true`）**严格只放行全球可路由公网 IP**；RFC 1918、回环、链路本地、云元数据 IMDS、运营商共享地址 `100.64.0.0/10` 及公私网混合 DNS 解析结果均 fail-closed 拒绝。
   - 私有 VPC HTTPS 目标须显式设置 `VERONICA_OTLP_ALLOWED_PRIVATE_CIDRS="<vpc-subnet>"`（此时默认关闭公网放行），且服务端证书须受运行环境 CA 信任。
3. **凭据优先级与原子配对**：若设置了 `VERONICA_OTLP_BASIC_USER` 或 `VERONICA_OTLP_BASIC_PASSWORD` 中任意一项，则仅使用该显式 OTLP 凭据对（缺省一半时拒绝，绝不与 `VERONICA_LANGFUSE_*` 混拼）；`VERONICA_LANGFUSE_PUBLIC_KEY` / `VERONICA_LANGFUSE_SECRET_KEY` 仅在 `VERONICA_OTLP_PROJECTION` 为 `langfuse_v4` 或 `langfuse_v3` 时生效。
4. **远程白盒守卫**：面向非私网端点启用 `dev_whitebox` 默认被拒绝，必须同时获得授权器批准并显式设置 `VERONICA_OTLP_ALLOW_REMOTE_DEV_WHITEBOX=true`。

## 方案 C：切换至其他标准 OTLP 后端

在已具备导出授权的前提下，切换到 Arize Phoenix、Jaeger、Grafana Tempo 或 OpenTelemetry Collector 仅需调整环境变量（`VERONICA_OTLP_PROJECTION=standard` 时不会继承 `VERONICA_LANGFUSE_*` 密钥或版本头）：

```sh
export VERONICA_OTLP_EXPORT_ENABLED="true"
export VERONICA_OTLP_ENDPOINT="http://127.0.0.1:4318/v1/traces"
export VERONICA_OTLP_PROJECTION="standard"
export VERONICA_OTLP_ALLOW_INSECURE_LOCAL_HTTP="true"
export VERONICA_OTLP_ALLOW_LOOPBACK="true"
```

## 核心环境变量与零 PII 运维指标

| 环境变量 | 默认值 | 说明 |
| :--- | :--- | :--- |
| `VERONICA_OTLP_EXPORT_ENABLED` | `false` | 遥测 OTLP 管道总开关 |
| `VERONICA_OTLP_ENDPOINT` | `""` | 精确 OTLP/HTTP traces 地址（开启导出时必填；配置异常时运行时 fail-open 启动，并在指标暴露 `veronica_telemetry_config_valid=0`） |
| `VERONICA_OTLP_PROJECTION` | `standard` | 显式投影方言：`standard`、`langfuse_v3` 或 `langfuse_v4` |
| `VERONICA_OTLP_PROFILE` | `prod_zero_pii` | `prod_zero_pii`（闭集零 PII）或 `dev_whitebox`（有界脱敏摘要） |
| `VERONICA_LANGFUSE_INGESTION_VERSION` | `""` | `langfuse_v4` 默认自动发送 `4`；`langfuse_v3` 默认省略（仅允许显式设 `3`）；在 `VERONICA_OTLP_PROJECTION=standard` 时环境变量会被忽略（直接构造 `OtlpHttpSinkConfig(projection='standard', ...)` 传入非空值则直接拒绝） |
| `VERONICA_OTLP_KNOWN_SAFE_MODELS` / `_PROVIDERS` / `_OFFERINGS` | `""` | 逗号分隔的部署级可信白名单；在 `prod_zero_pii` 中未登记值将投影为 `unregistered_*` |
| `VERONICA_OTLP_ALLOW_PUBLIC_HTTPS` | 自动（仅 `https` 且无私网 CIDR 时为 `true`） | 是否允许访问全球可路由公网 HTTPS 端点 |
| `VERONICA_OTLP_ALLOWED_PRIVATE_CIDRS` | `""` | 允许访问的私网/回环网段列表（逗号分隔） |
| `VERONICA_OTLP_ALLOW_INSECURE_LOCAL_HTTP` | `false` | 仅在显式私网/回环 CIDR 范围内允许明文 HTTP |
| `VERONICA_OTLP_ALLOW_REMOTE_DEV_WHITEBOX` | `false` | 向非私网目标使用 `dev_whitebox` 所需的显式确认开关 |

`GET /metrics?format=prometheus` 暴露全套零 PII 诊断指标，便于运维清晰区分“未开启”“配置出错”“策略未授权”“远端密钥 401/403”“网络超时”与“队列背压丢弃”：

- **配置与授权状态**：`veronica_telemetry_enabled`、`veronica_telemetry_config_valid`、`veronica_telemetry_authorizer_configured`、`veronica_telemetry_config_errors_total`
- **导出与错误计数**：`veronica_telemetry_spans_exported_total`、`veronica_telemetry_spans_dropped_total`、`veronica_telemetry_export_failures_total`、`veronica_telemetry_export_auth_errors_total`（HTTP 401/403）、`veronica_telemetry_export_timeouts_total`、`veronica_telemetry_export_rejected_4xx_total`、`veronica_telemetry_partial_rejected_total`
- **策略拒绝与背压细分**：`veronica_telemetry_auth_denied_total`、`veronica_telemetry_dropped_auth_revoked_total`、`veronica_telemetry_dropped_queue_full_total`、`veronica_telemetry_dropped_tenant_quota_total`、`veronica_telemetry_dropped_shutdown_total`、`veronica_telemetry_dropped_circuit_open_total`、`veronica_telemetry_queue_bytes`、`veronica_telemetry_circuit_open`

## 可运行示例与实时兼容门禁

零外部依赖、零容器即可直接运行离线示例（自动启动进程内回环 Collector，验证默认 fail-closed 拦截、Langfuse v4 链路树、请求头与 URL 凭据脱敏边界）：

```sh
PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/governed_otlp_langfuse_demo.py
```

对接已运行的本地或私网 VPC Langfuse `4.107.0` 实例执行真实摄入与 `/api/public/v2/observations` 回读门禁（私网 HTTPS 场景请一并设置 `VERONICA_TEST_LANGFUSE_ALLOWED_PRIVATE_CIDRS`）：

```sh
VERONICA_TEST_LANGFUSE_URL="http://127.0.0.1:3000" \
VERONICA_TEST_LANGFUSE_PUBLIC_KEY="pk-lf-..." \
VERONICA_TEST_LANGFUSE_SECRET_KEY="sk-lf-..." \
PYTHONPATH=src:spec/contract/source_inputs python3.14 -B -m unittest -v tests/integration/test_langfuse_live_smoke.py
```

离线单元测试与端到端测试（`tests/unit/test_telemetry_otlp.py`、`tests/integration/test_telemetry_trace_e2e.py`）已纳入 Python 3.14 / 3.15 CI 矩阵；真实容器回读门禁（`test_langfuse_live_smoke.py`）与生产级外部导出授权器仍为待完成门禁，该可观测性遥测底座能力保持诚实的 `partial` 状态。
