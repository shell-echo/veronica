<p align="right"><a href="PLATFORM_EXTENSION_FOUNDATION.md">English</a> · <a href="PLATFORM_EXTENSION_FOUNDATION.zh-CN.md"><strong>简体中文</strong></a></p>

# Veronica 平台扩展底座能力台账（唯一事实源）

**范围与诚实边界**：本文档及其机器可校验台账（[platform_foundation_registry.py](../tools/platform_foundation_registry.py)）描述 Veronica 的**应用层内部扩展基础设施**（`application_internal_prototype`）。它们**不构成**正式的 BP05 公共扩展面冻结、ContractArtifactGate 审批、Kernel Freeze、DeploymentQualificationGate 审批或 ProductionApproval。

所有垂直业务应用（例如公众号图文排版、小红书图文交接、PPT 创作工作台、Flutter 工具链或交互式页面工作流）**必须**作为轻量业务外壳构建在以下平台底座能力之上，严禁在业务插件内重复实现流式解析器、预览安全框、权限裁剪、CoW 状态归约、文档 CAS 持久化、审批状态机、离线二维码生成或外发交接链路。

## 权威能力台账（`CAP-01` – `CAP-14`）

下表状态列由 [test_platform_foundation_sync.py](../tests/integration/test_platform_foundation_sync.py) 在 CI 中自动与 [platform_foundation_registry.py](../tools/platform_foundation_registry.py) 强制对齐校验。

| CAP ID | 能力名称 | 状态 | 层次 | 主要代码入口 / 范围 |
| :--- | :--- | :--- | :--- | :--- |
| `CAP-01` | 官方可选插件包与集中式工作台授权裁剪 | `partial` | frontend | [selection.ts](../apps/web/plugins/packs/selection.ts), [catalog.ts](../apps/web/plugins/packs/catalog.ts), [pluginAuthorization.ts](../apps/web/lib/workspace/pluginAuthorization.ts), [studio.config.ts](../apps/web/studio.config.ts) |
| `CAP-02` | 插件工作台 Host SDK（只读视图、CAS 文档工作区、发起方 Action 与全屏 `/ext`） | `partial` | frontend | [studioPluginHost.ts](../apps/web/lib/workspace/studioPluginHost.ts), [PluginPanelHost.tsx](../apps/web/components/workspace/PluginPanelHost.tsx), [InspectorPanelHost.tsx](../apps/web/components/workspace/InspectorPanelHost.tsx), [ExtensionSlugClient.tsx](../apps/web/app/ext/[slug]/ExtensionSlugClient.tsx) |
| `CAP-03` | 会话结构化文档 CAS 与服务端 Action/HITL 审批协议 | `partial` | cross_stack | [session_actions.py](../src/veronica/session_actions.py), [session_action_store.py](../src/veronica/adapters/session_action_store.py), [session_action_http_router.py](../src/veronica/session_action_http_router.py), [wave2_runtime_mixin.py](../src/veronica/wave2_runtime_mixin.py) |
| `CAP-04` | 结构化增量文档流与通用 CoW Op-Log 归约器 | `ready` | frontend | [structuredStream.ts](../apps/web/lib/workspace/structuredStream.ts), [structuredDocumentReducer.ts](../apps/web/lib/workspace/structuredDocumentReducer.ts), [liveArtifacts.ts](../apps/web/lib/workspace/liveArtifacts.ts), [inspectorArbitration.ts](../apps/web/lib/workspace/inspectorArbitration.ts) |
| `CAP-05` | 编译器作用域无脚本预览框（Track 2）与共享画布/放映/二维码套件 | `ready` | frontend | [compilerOutputGuard.ts](../apps/web/lib/workspace/compilerOutputGuard.ts), [CompilerOnlyScriptlessFrame.tsx](../apps/web/components/workspace/CompilerOnlyScriptlessFrame.tsx), [LiveCanvasShell.tsx](../apps/web/components/workspace/LiveCanvasShell.tsx), [PresentationStageChrome.tsx](../apps/web/components/workspace/PresentationStageChrome.tsx), [qrSvg.ts](../apps/web/lib/workspace/qrSvg.ts), [LocalQrHandoffModal.tsx](../apps/web/components/workspace/LocalQrHandoffModal.tsx) |
| `CAP-06` | 受治理交付生命周期与会话中临时交付对账 | `ready` | cross_stack | [artifact_delivery.py](../src/veronica/artifact_delivery.py), [artifacts.ts](../apps/web/lib/workspace/artifacts.ts), [liveDeliveries.ts](../apps/web/lib/workspace/liveDeliveries.ts) |
| `CAP-07` | B08 自描述模块清单与跨执行面工具描述一致性 | `ready` | backend | [module_host.py](../src/veronica/module_host.py), [mcp_server_boundary.py](../src/veronica/adapters/mcp_server_boundary.py), [tenant_runtime.py](../src/veronica/tenant_runtime.py) |
| `CAP-08` | 外部受控声明式技能目录与发布/吊销生命周期 | `partial` | backend | [external_skills.py](../src/veronica/external_skills.py), [skills.py](../src/veronica/skills.py), [tenant_runtime.py](../src/veronica/tenant_runtime.py) |
| `CAP-09` | 三边界独立预览、原生 Office 套件与受控对外分享 | `ready` | cross_stack | [preview_service.py](../src/veronica/preview_service.py), [office_ooxml_patch.py](../src/veronica/office_ooxml_patch.py), [preview_office_facade.py](../src/veronica/preview_office_facade.py), [officeSessionState.ts](../apps/web/lib/preview/officeSessionState.ts) |
| `CAP-10` | 可组合多能力沙箱与桌面/浏览器观测 | `partial` | cross_stack | [sandbox_contract.py](../src/veronica/sandbox_contract.py), [sandbox_boundary.py](../src/veronica/adapters/sandbox_boundary.py), [sandbox_tools.py](../src/veronica/adapters/sandbox_tools.py), [postgres_computer_store.py](../src/veronica/adapters/postgres_computer_store.py) |
| `CAP-11` | 适配器原生流式模式观测（`stream_mode`） | `ready` | cross_stack | [llm_provider_boundary.py](../src/veronica/adapters/llm_provider_boundary.py), [agent_stream_orchestrator.py](../src/veronica/agent_stream_orchestrator.py), [WorkspaceClient.tsx](../apps/web/components/workspace/WorkspaceClient.tsx) |
| `CAP-12` | 交互式视觉叠加层与页面契约面 | `planned` | frontend | 待具体消费方明确运行时契约后再立项 |
| `CAP-13` | 零外部依赖内部 Trace 核心与受控 OTLP 导出 | `partial` | backend | [pipeline.py](../src/veronica/telemetry/pipeline.py), [policy.py](../src/veronica/telemetry/policy.py), [ports.py](../src/veronica/telemetry/ports.py), [observers.py](../src/veronica/telemetry/observers.py), [otlp_codec.py](../src/veronica/adapters/otlp_codec.py), [otlp_http_sink.py](../src/veronica/adapters/otlp_http_sink.py), [OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md](OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md) |
| `CAP-14` | 受控多产物 ZIP 打包与隔离公开外发媒体交接 | `partial` | cross_stack | [artifact_bundle.py](../src/veronica/artifact_bundle.py), [media_handoff.py](../src/veronica/media_handoff.py), [media_handoff_store.py](../src/veronica/adapters/media_handoff_store.py), [handoff_http_router.py](../src/veronica/handoff_http_router.py), [page.tsx](../apps/web/app/p/[token]/page.tsx) |

## 架构边界与不可妥协不变量

1. **领域中立内核**：`apps/web/studio.config.ts` 的 `corePlugins` 严格保持领域无关（仅内置 `builtinGovernancePlugin`）。官方可选业务包（如 `wechat-article`）通过 `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS` 编译期按需启用（默认关闭，未知包名 fail-closed）。下游业务仓库继续在 `apps/web/extensions/index.ts` 与 `policy.ts` 扩展，上游保持空桩并由 `VERONICA_ASSERT_EMPTY_EXTENSION_STUBS=1` 守护。
2. **默认拒绝授权裁剪**：所有插件技能、右侧栏面板、制品渲染器与结构化实时流均统一经过 [pluginAuthorization.ts](../apps/web/lib/workspace/pluginAuthorization.ts)。策略未就绪、拉取异常、作用域不匹配或已吊销时，前端同步 fail-closed 隐藏未授权入口。
3. **作用域隔离 Host 边界（`CAP-02` + `CAP-03`）**：工作区面板与制品渲染器通过 `StudioPluginHost` DTO 访问受限只读视图（`view`）、安全导航/预填与仅限发起方的 `listActions`/`requestAction`/`cancelAction`（`actions`），以及带单调 `scopeEpoch` 防 A→B→A ABA 竞态的会话文档 CAS 客户端（`workspace`）。`StudioPluginHost` DTO（及 `/ext/<slug>` 推荐使用的 `sessionSummary` DTO）不暴露 `csrfToken`、`tenantId` 与一次性 `approval_token`，审批（`approve`）、最小化 SoD 审批视图（`approval-view`）与高危执行消费（`consume` / `action_approval`）保留在服务端路由与受信任宿主流程中（注意：`/ext/<slug>` 页面仍作为受信任应用内代码执行，且为向后兼容仍接收旧版 `sessionInfo`）。
4. **Track 2 无脚本预览与共享放映/二维码原语（`CAP-05`）**：[CompilerOnlyScriptlessFrame.tsx](../apps/web/components/workspace/CompilerOnlyScriptlessFrame.tsx) 对确定性编译器产出的无脚本 HTML/SVG 做结构化与 `DOMParser` 双重校验，并在 `<iframe sandbox="" referrerPolicy="no-referrer">` 与严格 CSP（`default-src 'none'; script-src 'none'; connect-src 'none'`）内渲染，严禁将其当作通用不可信 HTML 清洗器使用。[PresentationStageChrome.tsx](../apps/web/components/workspace/PresentationStageChrome.tsx)、[qrSvg.ts](../apps/web/lib/workspace/qrSvg.ts) 与 [LocalQrHandoffModal.tsx](../apps/web/components/workspace/LocalQrHandoffModal.tsx) 提供纯本地、零第三方外联的演示放映舞台与 ISO/IEC 18004 二维码能力。
5. **B08 模块与外部技能目录治理（`CAP-07`、`CAP-08`）**：B08 自描述清单字段（`description`、`input_schema`、`annotations`、`side_effect_level`）有界校验并封入 `manifest_digest`。外部受控声明式技能目录（`VERONICA_EXTRA_SKILLS_DIR`）强制要求部署侧独立钉住 `VERONICA_EXTRA_SKILLS_CATALOG_DIGEST`，采用逐级目录 FD `O_NOFOLLOW | O_DIRECTORY` 与 `O_NONBLOCK` 防止符号链接/FIFO 攻击、强制 `ext.<namespace>.<name>` 防遮蔽内置技能、compat 模式默认拒绝、并在 B07/B14 授权证据中绑定 `catalog_source` 与 `catalog_digest`，内置 5 项技能与原始摘要零改动。
6. **受控导出、默认关闭外发交接与 BP03R2 擦除（`CAP-06`、`CAP-14`）**：多产物 ZIP 导出（`POST .../artifacts/bundle.zip`）与隔离 `/p/<token>` 手机端外发交接均复核活跃分支的 `ArtifactDelivery` 成员资格。外发媒体交接默认关闭并完整继承 `TenantPreviewPolicy` 策略（含实时文件/总量上限、水印阻断无水印原图导出、单节点与 `PreviewShareService` 双向原子共享 `max_active_shares_per_tenant`），仅准入魔数复核通过的 PNG/JPEG，所有 prepare/fetch/egress 预算绑定父级对象；会话擦除时在 SQLite 上先校验 `PRAGMA secure_delete=ON` 与 WAL 模式再执行删除与 `PRAGMA wal_checkpoint(TRUNCATE)`，并与同步删除、后台 outbox 重试及平台合规擦除三条路径统一完成谓词。

## 已验证范围与待完成验收项

- **`CAP-01` / `CAP-02`（`partial`）**：编译期插件包隔离、代码层 fail-closed 授权裁剪、以及防 ABA 竞态的 `scopeEpoch` Host DTO 客户端已自动化覆盖；真实浏览器下的高频会话切换与中途吊销/重新授权竞态测试列为后续 QA。
- **`CAP-03` / `CAP-14`（`partial`）**：SQLite ASGI、环回 stdlib HTTP、OpenAPI 响应与参数契约校验、离线 fake-pool PostgreSQL DDL/锁序测试均已自动化覆盖（涵盖 CAS、幂等、BFF 严格 UTF-8 原始 JSON 透传防重复键归一化、SoD、`turn.execute`/`handoff.create` 服务端强制审批与目标/有效工具集摘要绑定、`execution_failed` 失败终态、ZIP 防 zip-slip 与多扩展名 Windows 保留设备名、完整 `TenantPreviewPolicy` 实时大小限制、单节点双向原子共享配额、父级预算、单 Range 206/416、以及 `PRAGMA secure_delete=ON` + `wal_checkpoint(TRUNCATE)` 磁盘字节零残留与统一 outbox 擦除；历史未开启 `secure_delete` 的存量 SQLite 文件迁移时应执行一次离线 `VACUUM` + WAL 截断）。真实 PostgreSQL 18 多副本并发（含跨副本共享配额）与 Studio UI 从 BFF `X-Studio-Hitl-Approved: 1` 全面切换至强制服务端 `action_approval` 令牌仍属待验收项。
- **`CAP-05`（`ready`）**：结构守卫、`DOMParser` 校验及独立 ISO/IEC 18004 Annex C/D 查表 + RS 伴随式校验（V1/V2/V4/V7/V10）已自动化覆盖；真实浏览器多内核 iframe 渲染、跨浏览器双 MIME 剪贴板与下载交互列为后续 QA。
- **`CAP-08`（`partial`）**：独立目录摘要钉扎、单根 FD 逐级 `O_NOFOLLOW | O_NONBLOCK` 防符号链接/FIFO、命名空间防遮蔽、compat 默认拒绝、B07/B14 证据绑定、全链路 `revoked_revisions` 吊销与封闭输出集 `validate_set` 已自动化覆盖；正式外部权威签名资格认证留待后续里程碑。
- **`CAP-13`（`partial`）**：单元测试、对抗式外发/隐私/生命周期测试与离线环回 OTLP E2E 测试已验证；真实 Langfuse v4 容器回读验证（`tests/integration/test_langfuse_live_smoke.py`）与生产级 BP03R2 外部导出授权器仍为待完成门禁。

## 关联开发指南

- [扩展开发 SDK 完整手册](EXTENSION_SDK_GUIDE.zh-CN.md)（[English](EXTENSION_SDK_GUIDE.md)）—— 垂直插件、Host SDK、`CAP-03` HTTP/审批协议、CoW 流式画布、放映/二维码组件、B08 自描述模块、外部技能目录、ZIP/外发交接与 `/ext/<slug>` 全屏工作台的详细接口与代码示例
- [平台底座需求准入与协同协议](PLATFORM_REQUIREMENT_INTAKE.zh-CN.md)（[English](PLATFORM_REQUIREMENT_INTAKE.md)）—— 新业务团队核对现有能力与提报领域无关平台缺口的标准流程与红线
- [官方可选插件包目录规范](../apps/web/plugins/packs/README.md) 与 [下游前端零冲突扩展区](../apps/web/extensions/README.md)
- [微信公众号交互排版插件包说明](../apps/web/plugins/wechat/README.zh-CN.md)（[English](../apps/web/plugins/wechat/README.md)）—— 基于 `CAP-01`/`02`/`04`/`05` 的官方可选插件包参考范例
- [业务二次开发与升级规范](BUSINESS_DEVELOPMENT_GUIDE.md) —— 下游零冲突目录布局与上游升级 SOP
- [工作台插件与安全沙箱指南](PLUGIN_AND_SANDBOX_GUIDE.md) —— `StudioPlugin` 与可组合沙箱基础说明
- [零依赖 OTLP 链路追踪与 Langfuse 集成指南](OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md)（[English](OBSERVABILITY_OTLP_LANGFUSE.md)）—— 内部 Trace 采集、本地自建与外部 Langfuse 接入及受控导出策略
