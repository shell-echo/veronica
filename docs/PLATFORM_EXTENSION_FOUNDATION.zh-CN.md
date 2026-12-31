<p align="right"><a href="PLATFORM_EXTENSION_FOUNDATION.md">English</a> · <a href="PLATFORM_EXTENSION_FOUNDATION.zh-CN.md"><strong>简体中文</strong></a></p>

# Veronica 平台扩展底座能力台账（唯一事实源）

> **范围与成熟度边界**：本文档及机器可校验台账（[platform_foundation_registry.py](../tools/platform_foundation_registry.py)）描述 Veronica 的**应用层内部扩展基础设施**（`application_internal_prototype`），**不构成**正式内核冻结或通用生产批准（正式治理标志保持 `prototype_only=true`、`production_approved=false`）。

**核心原则**：所有垂直业务应用（如公众号图文排版、小红书图文笔记、PPT 创作台等）**必须**作为薄业务外壳复用以下平台底座能力，严禁在业务插件内重复实现流式解析、预览安全框、权限裁剪、CoW 状态归约、文档 CAS 持久化、审批状态机、离线二维码生成或外发交接链路。

---

## 权威能力台账（`CAP-01` – `CAP-14`）

下表状态列由 [test_platform_foundation_sync.py](../tests/integration/test_platform_foundation_sync.py) 在 CI 中自动与 [platform_foundation_registry.py](../tools/platform_foundation_registry.py) 强制对齐校验。

| CAP ID | 能力名称 | 状态 | 层次 | 主要代码入口 |
| :--- | :--- | :--- | :--- | :--- |
| `CAP-01` | 官方可选插件包与集中式工作台授权裁剪 | `partial` | frontend | [selection.ts](../apps/web/plugins/packs/selection.ts), [catalog.ts](../apps/web/plugins/packs/catalog.ts), [pluginAuthorization.ts](../apps/web/lib/workspace/pluginAuthorization.ts), [uiCapabilityManifest.ts](../apps/web/lib/capabilities/uiCapabilityManifest.ts), [sdk/index.ts](../apps/web/sdk/index.ts), [studio.config.ts](../apps/web/studio.config.ts) |
| `CAP-02` | 插件工作台 Host SDK（只读视图、CAS 文档、发起方 Action 与全屏 `/ext`） | `partial` | frontend | [studioPluginHost.ts](../apps/web/lib/workspace/studioPluginHost.ts), [PluginPanelHost.tsx](../apps/web/components/workspace/PluginPanelHost.tsx), [InspectorPanelHost.tsx](../apps/web/components/workspace/InspectorPanelHost.tsx), [ExtensionSlugClient.tsx](../apps/web/components/extensions/ExtensionSlugClient.tsx), [stability.tsx](../apps/web/components/ui/stability.tsx), [minimal-app](../apps/web/templates/minimal-app/README.zh-CN.md) |
| `CAP-03` | 会话结构化文档 CAS 与服务端 Action/HITL 审批协议 | `partial` | cross_stack | [session_actions.py](../src/veronica/session_actions.py), [session_action_store.py](../src/veronica/adapters/session_action_store.py), [session_action_http_router.py](../src/veronica/session_action_http_router.py), [wave2_runtime_mixin.py](../src/veronica/wave2_runtime_mixin.py), [router.ts](../apps/web/server/standalone/router.ts) |
| `CAP-04` | 结构化增量文档流与通用 CoW Op-Log 归约器 | `ready` | frontend | [structuredStream.ts](../apps/web/lib/workspace/structuredStream.ts), [structuredDocumentReducer.ts](../apps/web/lib/workspace/structuredDocumentReducer.ts), [followups.ts](../apps/web/lib/workspace/followups.ts), [liveArtifacts.ts](../apps/web/lib/workspace/liveArtifacts.ts), [inspectorArbitration.ts](../apps/web/lib/workspace/inspectorArbitration.ts), [skillPromptDisplay.ts](../apps/web/lib/workspace/skillPromptDisplay.ts), [deliveryAutoRepair.ts](../apps/web/lib/workspace/deliveryAutoRepair.ts) |
| `CAP-05` | 编译器级无脚本 HTML/SVG 隔离预览框与共享画布/放映/二维码套件 | `ready` | frontend | [compilerOutputGuard.ts](../apps/web/lib/workspace/compilerOutputGuard.ts), [CompilerOnlyScriptlessFrame.tsx](../apps/web/components/workspace/CompilerOnlyScriptlessFrame.tsx), [LiveCanvasShell.tsx](../apps/web/components/workspace/LiveCanvasShell.tsx), [LiveCodeStreamPane.tsx](../apps/web/components/workspace/LiveCodeStreamPane.tsx), [LiveStudioSplitPane.tsx](../apps/web/components/workspace/LiveStudioSplitPane.tsx), [PreviewDeviceFrames.tsx](../apps/web/components/workspace/PreviewDeviceFrames.tsx)（`AutoFitDeviceViewport`）, [svgTextLayout.ts](../apps/web/lib/workspace/svgTextLayout.ts), [staticSvgPolicy.ts](../apps/web/lib/workspace/staticSvgPolicy.ts), [storeZip.ts](../apps/web/lib/workspace/storeZip.ts), [PresentationStageChrome.tsx](../apps/web/components/workspace/PresentationStageChrome.tsx), [qrSvg.ts](../apps/web/lib/workspace/qrSvg.ts), [LocalQrHandoffModal.tsx](../apps/web/components/workspace/LocalQrHandoffModal.tsx) |
| `CAP-06` | 受治理交付生命周期与会话中临时交付对账 | `ready` | cross_stack | [artifact_delivery.py](../src/veronica/artifact_delivery.py), [artifacts.ts](../apps/web/lib/workspace/artifacts.ts), [liveDeliveries.ts](../apps/web/lib/workspace/liveDeliveries.ts) |
| `CAP-07` | 受治理扩展模块自描述清单与跨执行面工具描述一致性 | `ready` | backend | [module_host.py](../src/veronica/module_host.py), [mcp_server_boundary.py](../src/veronica/adapters/mcp_server_boundary.py), [tenant_runtime.py](../src/veronica/tenant_runtime.py) |
| `CAP-08` | 外部受控声明式技能目录与发布/吊销生命周期 | `partial` | backend | [external_skills.py](../src/veronica/external_skills.py), [skills.py](../src/veronica/skills.py), [tenant_runtime.py](../src/veronica/tenant_runtime.py) |
| `CAP-09` | 三边界独立预览、原生 Office 套件与受控对外分享 | `ready` | cross_stack | [preview_service.py](../src/veronica/preview_service.py), [office_ooxml_patch.py](../src/veronica/office_ooxml_patch.py), [preview_office_facade.py](../src/veronica/preview_office_facade.py), [officeSessionState.ts](../apps/web/lib/preview/officeSessionState.ts) |
| `CAP-10` | 可组合多能力沙箱与桌面/浏览器观测 | `partial` | cross_stack | [sandbox_contract.py](../src/veronica/sandbox_contract.py), [sandbox_boundary.py](../src/veronica/adapters/sandbox_boundary.py), [sandbox_tools.py](../src/veronica/adapters/sandbox_tools.py), [postgres_computer_store.py](../src/veronica/adapters/postgres_computer_store.py), [connectorChannel.ts](../apps/web/server/standalone/connectorChannel.ts) |
| `CAP-11` | 适配器原生流式模式观测（`stream_mode`） | `ready` | cross_stack | [llm_provider_boundary.py](../src/veronica/adapters/llm_provider_boundary.py), [agent_stream_orchestrator.py](../src/veronica/agent_stream_orchestrator.py), [WorkspaceClient.tsx](../apps/web/components/workspace/WorkspaceClient.tsx) |
| `CAP-12` | 交互式视觉叠加层与页面契约面 | `planned` | frontend | 待具体消费方明确运行时契约后再立项 |
| `CAP-13` | 零外部依赖内部 Trace 核心与受控 OTLP 导出 | `partial` | backend | [pipeline.py](../src/veronica/telemetry/pipeline.py), [policy.py](../src/veronica/telemetry/policy.py), [ports.py](../src/veronica/telemetry/ports.py), [observers.py](../src/veronica/telemetry/observers.py), [otlp_codec.py](../src/veronica/adapters/otlp_codec.py), [otlp_http_sink.py](../src/veronica/adapters/otlp_http_sink.py), [OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md](OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md) |
| `CAP-14` | 受控多产物 ZIP 打包与隔离公开外发媒体交接 | `partial` | cross_stack | [artifact_bundle.py](../src/veronica/artifact_bundle.py), [media_handoff.py](../src/veronica/media_handoff.py), [media_handoff_store.py](../src/veronica/adapters/media_handoff_store.py), [handoff_http_router.py](../src/veronica/handoff_http_router.py), [PublicHandoffClient.tsx](../apps/web/components/handoff/PublicHandoffClient.tsx), [App.tsx](../apps/web/spa/public-surfaces/App.tsx) |

---

## 核心架构边界

### 1. 领域中立内核与四 SPA 解耦
- `apps/web/studio.config.ts` 的 `corePlugins` 仅包含领域无关的 `builtinGovernancePlugin`。官方垂直包（`wechat-article`、`xiaohongshu-note`）默认关闭，按需通过 `VITE_VERONICA_PLUGIN_PACKS` 启用（未知包名 fail-closed）。
- `apps/web/` 独立构建为**四套隔离 Vite 8 SPA**（`spa/studio`、`spa/tenant-console`、`spa/control-plane`、`spa/public-surfaces`），由零依赖独立 Node 26 BFF（`server/standalone/cli.ts`）托管。
- 租户台与平台面经 `GET /api/config/ui-capabilities` 消费纯 JSON 清单 `ui-capabilities.manifest.json`，并内置零 CDN **开发文档**（[ApiReferencePanel.tsx](../apps/web/components/shared/ApiReferencePanel.tsx)），由带视角裁剪的 `GET /api/dev/openapi`（[route.ts](../apps/web/server/api/dev/openapi/route.ts)）驱动。
- 客户侧边缘可安全设置 `BFF_ENABLE_PLATFORM_API=0` 并卸载 `/admin`；下游业务团队在空桩扩展区（`apps/web/extensions/{index,policy}.ts`）定制或直接复制 [templates/minimal-app/](../apps/web/templates/minimal-app/README.zh-CN.md)。

### 2. 集中式默认拒绝授权裁剪（`CAP-01`）
- 所有插件技能、右侧栏面板、制品渲染器与结构化实时流均统一经过 [pluginAuthorization.ts](../apps/web/lib/workspace/pluginAuthorization.ts)。
- 策略未就绪、拉取异常、作用域不匹配或已吊销时，前端同步隐藏所有未授权插件界面。

### 3. 作用域隔离 Host 边界（`CAP-02` + `CAP-03`）
- 工作区面板与制品渲染器通过 `StudioPluginHost` 访问只读 `view`、安全导航/发起方 `actions` 以及带防串写纪元（`scopeEpoch`）的会话文档 CAS 客户端（`workspace`）。
- `StudioPluginHost` 与 `/ext/<slug>` 推荐使用的 `sessionSummary` 均剥离 `csrfToken`、`tenantId` 与一次性 `approval_token`；审批、`approval-view` 与消费动作严格保留在服务端路由和受信任宿主中。

### 4. 编译器级无脚本预览与离线放映/二维码套件（`CAP-05`）
- [CompilerOnlyScriptlessFrame.tsx](../apps/web/components/workspace/CompilerOnlyScriptlessFrame.tsx) 校验确定性编译器产出的无脚本 HTML/SVG，并在 `<iframe sandbox="" referrerPolicy="no-referrer">` 与严格 CSP 下渲染，严禁当作通用不可信 HTML 清洗器。
- [PresentationStageChrome.tsx](../apps/web/components/workspace/PresentationStageChrome.tsx)、[qrSvg.ts](../apps/web/lib/workspace/qrSvg.ts) 与 [LocalQrHandoffModal.tsx](../apps/web/components/workspace/LocalQrHandoffModal.tsx) 提供零外部网络依赖的放映舞台与本地 ISO/IEC 18004 二维码能力。

### 5. 受治理扩展模块与外部技能目录（`CAP-07`、`CAP-08`）
- 模块自描述清单字段（`description`、`input_schema`、`annotations`、`side_effect_level`）有界校验并封入 `manifest_digest`。
- 外部声明式技能目录（`VERONICA_EXTRA_SKILLS_DIR`）要求独立钉扎 `VERONICA_EXTRA_SKILLS_CATALOG_DIGEST`，逐级防符号链接/管道文件攻击、强制 `ext.<namespace>.<name>` 防遮蔽，且默认拒绝放行直至显式授权。

### 6. 受控导出、公开媒体交接与会话擦除（`CAP-06`、`CAP-14`）
- 多产物 ZIP 打包（`POST .../artifacts/bundle.zip`）与 `/p/<token>` 手机交接均复核活跃分支的 `ArtifactDelivery` 成员资格。
- 外发媒体交接默认关闭并完整继承 `TenantPreviewPolicy`，仅准入魔数验真的 PNG/JPEG，强制单文件/总量/水印/拉取次数/外发流量上限，与 `PreviewShareService` 共享活跃配额，并在会话擦除时经 `PRAGMA secure_delete=ON` + `wal_checkpoint(TRUNCATE)` 原子清除。

---

## 已验证范围与待完成验收项

| 能力编号 | 已自动化验证范围 | 后续待完成 QA / 验收门禁 |
| :--- | :--- | :--- |
| `CAP-01` / `CAP-02`（`partial`） | 编译期插件包隔离、代码层 fail-closed 授权裁剪、防切会话串写（`scopeEpoch`） | 真实浏览器高频切换会话与中途吊销/重新授权竞态测试 |
| `CAP-03` / `CAP-14`（`partial`） | SQLite ASGI、环回 HTTP、OpenAPI 契约与离线 PG 锁序测试（覆盖 CAS、幂等、SoD、`turn.execute`/`handoff.create` 审批与载荷绑定、ZIP 路径净化、`TenantPreviewPolicy` 限额、Range 传输与统一 SQLite 擦除） | 真实 PostgreSQL 18 多副本共享配额压测；Web UI 从 BFF `X-Studio-Hitl-Approved: 1` 全面切至强制服务端 `action_approval` 弹窗 |
| `CAP-05`（`ready`） | 结构守卫、`DOMParser` 校验及 ISO/IEC 18004 二维码 RS 纠错校验（V1/V2/V4/V7/V10） | 多浏览器真机 iframe 渲染、双 MIME 剪贴板与下载交互验收 |
| `CAP-08`（`partial`） | 摘要钉扎、防符号链接/FIFO 读取、命名空间防遮蔽、默认拒绝、版本吊销与封闭输出集校验 | 正式外部权威签名资格认证 |
| `CAP-13`（`partial`） | 单元测试、对抗式隐私/出站/生命周期测试与离线环回 OTLP E2E | 真实 Langfuse v4 容器回读验证（[test_langfuse_live_smoke.py](../tests/integration/test_langfuse_live_smoke.py)）与生产级外部导出授权器 |

---

## 关联开发指南

- [扩展开发 SDK 完整手册](EXTENSION_SDK_GUIDE.zh-CN.md)（[English](EXTENSION_SDK_GUIDE.md)）—— 垂直插件、Host SDK、`CAP-03`、`CAP-04`、`CAP-05`、`CAP-07`、`CAP-08` 与 `CAP-14` 的完整接口与代码示例
- [平台底座需求准入与协同协议](PLATFORM_REQUIREMENT_INTAKE.zh-CN.md)（[English](PLATFORM_REQUIREMENT_INTAKE.md)）—— 提报领域无关平台能力缺口的标准流程与红线
- [官方可选插件包目录](../apps/web/plugins/packs/README.zh-CN.md) 与 [下游前端扩展区](../apps/web/extensions/README.md)（参考范例：[微信公众号排版](../apps/web/plugins/wechat/README.zh-CN.md)、[小红书图文笔记](../apps/web/plugins/xiaohongshu/README.zh-CN.md)）
- [业务二次开发与升级规范](BUSINESS_DEVELOPMENT_GUIDE.md) · [工作台插件与安全沙箱指南](PLUGIN_AND_SANDBOX_GUIDE.md) · [OTLP 遥测与 Langfuse 集成指南](OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md)
