<p align="right"><a href="ROADMAP.md">English</a> · <a href="ROADMAP.zh-CN.md"><strong>简体中文</strong></a></p>

# Veronica 路线图

本文档记录 Veronica 已经落地的核心能力阶段，以及面向生产规模化演进的下一阶段工程重点。当前详细实现状态请参阅 [当前状态](../STATUS.zh-CN.md)。

## 已完成里程碑

1. **架构蓝图与契约基线**：完成领域边界、多租户隔离、能力模块生命周期、安全数据治理与可靠性不变量的蓝图与机器契约定义。
2. **零依赖核心运行时**：实现纯 Python 标准库多租户运行时、工作单调度、RBAC 分级授权、SQLite WAL 持久化及单进程/多进程拓扑，并在平台关闭阶段安全排水在途操作。
3. **ASGI、Ed25519 与 PostgreSQL 适配**：在独立适配器边界内接入 Uvicorn ASGI、多密钥三阶段零停机 Ed25519 请求验签及 PostgreSQL Agent 持久化后端。
4. **受治理 Agent 与开放实时协议闭环**：交付模型授权与 `BP03R1` 原子预算预留 + 租约/纪元防脑裂 + 调用后硬熔断、独立存储崩溃对账、工具调用幂等声明、协作式运行取消、分叉树形会话与 `BP03R2` v2 全树擦除墓碑、`reasoning_content` 三重隔离、支持 SSE 流式与分支切换的零 CDN `/ui` 工作台、Chat Completions SSE 与 Responses API（同步/SSE/ASGI WebSocket）以及 `2025-11-25` 至 `2024-11-05` MCP 多版本工具宿主。
5. **跨语言离线审计与云原生多副本验证**：完成零依赖 Go Witness 13 项离线防篡改校验器、非 root 只读 Kubernetes 清单、基于共享 PostgreSQL 18 的多副本统一状态同步、`X-Veronica-Sig-Version: 2` 规范请求签名、有界背压（`429`）与 `DRAINING` 停机排水，并通过多副本与故障转移验证。
6. **企业多租户控制平面与可定制 Web Studio 模板**：交付默认拒绝的 `/v1/platform/*` 企业控制平面 API（SQLite 与 PostgreSQL 18 双后端对等，覆盖租户生命周期 `active`/`suspended`/`archived`、带版本 CAS 与防锁死的动态 RBAC、租户感知多模型 Provider 注册与路由——仅存环境变量名与 `/models` 实时探测、`BP03R1` 预算恢复与哈希链审计账本），以及完全解耦的 **Node.js 26 Active LTS + Next.js 16 + TypeScript 7** Web Studio 模板（`apps/web/`、`deploy/compose/studio.yaml`），内置服务端 Sig v2 BFF、OIDC PKCE + 纯 Node 原生 JWKS 验签、RBAC `policy_version` 实时会话驱逐、Markdown/CSP 沙箱 Artifacts/分支树图、服务端强制 HITL 工具审批门禁及单文件品牌/插件定制入口。

## 下一阶段工程重点

| 优先级 | 方向 | 目标 |
|---|---|---|
| 中 | 受治理交互会话控制面（Interactive Control Plane） | 在独立原型契约与零依赖内核中演进有界会话租约、与普通请求共享 `BP03R1` 权威的连续预算窗口/检查点、`ControlEpoch` 人类接管屏障、一次性 `ActionPermit`、分离观察/引导/输入权限的 RBAC 约束、`BP03R2` 原始媒体零落盘边界及独立版本化 Go Witness 离线证据校验 |
| 中 | 外部 Realtime Broker 与桌面沙箱参考接入 | 实现解耦的外部 **Realtime Session Broker**（先落地有界 Server-to-Server WebSocket 实时传输，再按需评估可选 WebRTC 客户端协商）与 **Desktop Control Sandbox** 适配器（沿“只读观察 → 非交互式 Overlay 视觉引导 → 可中断有限键鼠输入”路线演进，并明确要求具备本地立即停止与可强制执行的预算上限） |
| 中 | 可选 Redis 防重放与流租约适配器 | 在现有 `NonceStorePort`（内存 / SQLite WAL / PostgreSQL）与进程内背压计数基础上，为超高 QPS 网关提供可选 Redis 适配器 |
| 中 | 独立分发包与版本演进 | 在下一契约基线周期中打包独立发布 wheel（当前仓库运行已支持自动路径发现、`VERONICA_CONTRACT_ROOT` 覆盖与 `VERONICA_DISABLE_CONTRACT_PATH_BOOTSTRAP=1` 显式关闭） |
| 中 | 扩展协议与第三方模块容器沙箱 | 按需扩展更多受治理模块、为第三方不可信模块提供容器/微虚拟机级强隔离，并在未来依赖锁集评估按需纳入 `websockets`/`wsproto` 网络协议包 |

## 演进原则

- **先内核稳固，再生态扩展**：任何新增适配器或外部协议都不能削弱租户隔离、预算熔断、模块吊销和离线审计不变量。
- **核心保持极简**：核心运行时与 Go 离线校验器长期保持零强制第三方依赖，可选外部组件严格收敛于适配器边界。
- **问题原地修复**：持续迭代直接在既有模块与文档原地演进，不堆积版本号副本文件。
