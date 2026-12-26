<p align="right"><a href="STATUS.md">English</a> · <a href="STATUS.zh-CN.md"><strong>简体中文</strong></a></p>

# 项目当前状态

本文件记录 Veronica 当前已验证的功能基线、环境覆盖情况以及后续工程演进方向，面向人类读者保持简洁可读。

## 已完成并验证的能力

| 领域 | 当前状态 | 说明 |
|---|---|---|
| 核心运行时与多租户隔离 | 已就绪 | 纯 Python 3.14+ 标准库实现，支持租户/主体隔离、RBAC 权限分级、工作单持久化、有界流式背压限流（`429`）与 `RUNNING -> DRAINING -> CLOSED` 停机排水 |
| ASGI 与 Ed25519 认证 | 已就绪 | 支持 Uvicorn/ASGI 运行、多密钥 ID Ed25519 验签、三阶段零停机密钥轮换、流式/树/取消/WebSocket 接口 `X-Veronica-Sig-Version: 2` 规范签名、纯标准库 ASGI WebSocket（`scope['type'] == 'websocket'`；锁定 A2/A3 轮子暂不含 `websockets`/`wsproto`）、防重放保护与启动失败零泄漏回收 |
| 受治理 Agent 与工作台 | 已就绪 | 支持模型白名单、原子 `BP03R1` 预算预留与租约/纪元防脑裂、调用后硬熔断、`BP01`/`BP03R1` 崩溃对账、工具调用幂等声明、协作式运行取消、分叉树形会话与 `BP03R2` v2 全树擦除墓碑、`reasoning_content` 三重隔离，以及支持 SSE 流式、中断与分支切换的零 CDN `/ui` 工作台 |
| 企业控制平面与 Web Studio 模板 | 已就绪 | 提供强制 `X-Veronica-Sig-Version: 2` 且默认拒绝的 `/v1/platform/*` 控制平面 API（共 62 个 OpenAPI 路径，SQLite + PostgreSQL 双存储对等），支持租户生命周期（`active`/`suspended` 423/`archived` 410）、带跨副本持久化被动熔断器（`closed`/`open`/`half_open` 及带审计的 `/circuit/reset` 手动复位）的租户感知多模型 Provider 注册、可扩展模型定位注册表（内置 `text_chat`/`vision_understand`/`image_generation`/`judge_arbiter`/`video_generation`/`realtime_interactive` 6 类预设并支持动态扩展自定义定位）、含 `tier`/成本/延迟与跨副本持久化滑窗 P50/P95 遥测收敛闭环（`offering_telemetry_snapshots`）的模型供给目录及 CT42 多维选型策略（`priority`/`lowest_cost`/`lowest_latency`/`highest_capacity`）、治理型确定性自动路由规则（`/v1/platform/routing-rules`、`/evaluate`、`auto_route`/`task_tag` 与 OpenAI SDK `model="auto"` / `X-Veronica-*` Header 路由）、租户级零密钥路由目录发现与发前预演（`/v1/tenants/{tenant_id}/routing/catalog`、`/explain`）、带环形保留的零 PII 路由决策流水与聚合统计分析（`/v1/platform/routing-decisions`、`/routing-analytics`、`/v1/tenants/{tenant_id}/routing/decisions`、`/analytics`）与 fail-closed 工具/模态/结构化输出护栏（仅存环境变量名、IMDS/SSRF 防护、无密钥本地 Ollama/vLLM 与 `/models` 健康探测）、带版本 CAS 与防锁死的动态 RBAC、`BP03R1` 预算恢复与哈希链审计账本；配套独立解耦的 Node.js 26 Active LTS + Next.js 16 + TypeScript 7 Web Studio 模板（`apps/web/`、`deploy/compose/studio.yaml`），具备 OIDC PKCE + 纯 Node 原生 JWKS 验签、RBAC `policy_version` 实时会话驱逐、Markdown/CSP 沙箱 Artifacts/分支树图、服务端 HITL 工具审批门禁、`/workspace` 动态场景标签发现与发前路由预览条，以及 `/admin` 可扩展定位、模型供给、跨副本实测遥测徽章、一键重置熔断、行内可编辑自动路由规则、路由 KPI 统计与决策流水、以及路由模拟器 |
| 项目空间、沙箱止损与工作台体验 | 已就绪 | 多租户项目空间（`/projects`，SQLite 原子 CAS 与墓碑防重建），支持项目级指令、参考资料、默认技能配置与跨会话产物聚合；`O(n)` 线性 Shell 词法沙箱快败止损与休眠唤醒/合规擦除/WAL 生命周期对齐；首轮对话自动语义标题生成、会话置顶/归档/重命名、`⌘K` 全局命令面板、统一 Toast 提示与移动端抽屉自适应 |
| 独立预览、原生 Office 套件与对外分享 | 已就绪 | 三信任边界 20 种全格式独立预览服务，内置零依赖纯 Python OOXML 无损快速编辑（`office_ooxml_patch.py`，保留动效/过渡/表格并与 WOPI 共享源级互斥锁）及按需主题化 Boundary-4 Collabora/ONLYOFFICE 引擎；支持最高 `4 GiB` 流式加密分块摄入（`256 KiB`/`1 MiB` 自适应块 + 分段密封索引 + 有状态 BP03R3 扫描 + 独立 `stream_copy` 分享与总字节配额）、`VPWG01` 二进制窗口 Worker 渲染（默认 Worker 输入上限 `256 MiB`）与两阶段 `derived_pages`（PG 侧以 `pg_advisory_xact_lock` 栅栏保护，多副本实压待预发验证）、三重预算 LRU PDF 阅读器、服务端 UTF-8 `text-window` / 可续扫 `POST /search` / 带作用域加密持久化检查点的流式 CSV 分页阅读器、事务分片原子沙箱写回（浏览器内联编辑 `<= 2 MiB` / API 写回 `4 MiB` / 内部交付暂存 `16 MiB`），以及 BP03R2/BP03R3 受控对外只读分享（`/share/[token]`） |
| OpenAI 网关与 MCP 宿主 | 已就绪 | 兼容带租户前缀的 Chat Completions（同步与 SSE）、Responses API（`/v1/tenants/{tenant}/openai/v1/responses`，同步/SSE/ASGI WS）、`/v1/tenants/{tenant}/openai/v1/models`，以及支持 `2025-11-25` 至 `2024-11-05` 协商矩阵的 MCP HTTP/`stdio` 双传输工具调用 |
| 受治理模块体系 | 已就绪 | 内置 4 个纯标准库受治理模块，覆盖 SHA-256 准入、依赖闭包校验、默认 `subprocess` 子进程隔离（全退出路径 `killpg` 进程组回收）、弃用与级联 `403` 吊销 |
| PostgreSQL 18 与多副本共享状态 | 已就绪 | 配置 PostgreSQL 后，Agent 10 张表（Grant、用量账本、预算预留、轮次日志、轮次序列、会话、会话消息、树形会话条目、运行意图、工具幂等声明）、工作单在线快照、模块生命周期、分布式防重放 Nonce（默认 WAL 持久表，认证服务启动与 `/ready` 均校验存量表非 `UNLOGGED`）统一托管并经 `pg_advisory_lock` 序列化，支持 `pg_dump`/`pg_restore` 至备份时间点恢复 |
| 容器与 Kubernetes 部署 | 已就绪 | 统一多目标非 root 只读 `Dockerfile`（`core`/`a2`/`a3`）、默认 Option A3 `compose.yaml`、`deploy/compose/` 专用编排与 `deploy/k8s/` 清单，并通过多副本与 SIGKILL 故障转移验证 |
| Python / Go 跨语言离线审计 | 已就绪 | 零外部依赖 Go Witness（`tools/witness_go/`）覆盖 13 类离线防篡改校验，与 Python 双版本实现严格对齐（含孤立代理码位拒绝与 4300 位整数统一上界） |
| 治理签批归档 | 已归档 | 内核冻结签批记录、部署资格演练手册、云端观测证据与生产批准记录已归档于 [plans/README.zh-CN.md](plans/README.zh-CN.md) |

## 测试与持续集成基线

- **Python 双版本验证**：Python 3.14 与 Python 3.15 核心契约测试与全量集成测试全部通过，核心运行时零第三方强制依赖。
- **PostgreSQL 18 与隔离运行栈验证**：启用 `uvicorn`、`cryptography`、`httpx` 与 `asyncpg` 锁定轮子的 PostgreSQL 18 专项与可选依赖组合均实现零跳过全通过。
- **Go 离线校验器**：Go 1.26+ 零外部依赖构建、`go vet`、单元测试与跨语言签名包复验全部通过。
- **Web Studio 模板**：Node 26 Active LTS + pnpm 12 CI 任务自动校验原生 `node --test` BFF 安全/Sig v2/OIDC JWKS/HITL 单元测试、TypeScript 7 类型检查、standalone 生产构建及真机 BFF ↔ Veronica SSE 与租户生命周期端到端联调。

## 后续工程规划

1. **多后端防重放扩展**：当前已支持内存有界滑动窗口、本地共享 SQLite WAL 与默认 WAL 持久的 PostgreSQL 防重放（可通过 `VERONICA_POSTGRES_NONCE_UNLOGGED=1` 显式关闭持久表要求）；超高吞吐场景可按需追加 Redis `NonceStorePort` 适配器。
2. **第三方不可信模块强隔离**：当前宿主面向仓库审计的内置模块提供进程内或干净 `subprocess` 隔离；接入第三方不可信代码前需在外层构建容器或微虚拟机级的 OS 资源与网络隔离边界。
3. **独立分发包演进**：在后续契约版本周期将 `spec/contract/source_inputs` 同步纳入独立发布 wheel（当前支持自动路径发现、`VERONICA_CONTRACT_ROOT` 覆盖及 `VERONICA_DISABLE_CONTRACT_PATH_BOOTSTRAP=1`）。
4. **可选实时 Range 直通与引用计数分享**：流式分块摄入、独立 `stream_copy` 分享、`VPWG01` 按页窗口渲染、文本/CSV 切片与事务分片沙箱写回已落地；`enable_live_range_passthrough` 与 `allow_share_pinned_ref` 保持显式关闭（fail-closed），待后续上游不透明传输与共享块擦除语义 ADR 审批后独立推进。
