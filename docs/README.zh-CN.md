<p align="right"><a href="README.md">English</a> · <a href="README.zh-CN.md"><strong>简体中文</strong></a></p>

# Veronica 文档索引

本目录提供面向开发者、架构师、审计方与运维人员的长期文档。

| 文档 | 内容说明 | English |
| :--- | :--- | :--- |
| [实机演示与示例](EXAMPLES.zh-CN.md) | Web Studio 实机截图、零依赖可运行 Python 示例脚本、`apps/web/extensions/` 定制配方与离线审计示例 | [Live Demos & Examples](EXAMPLES.md) |
| [Web 应用模板开发指南](WEB_DEVELOPER_GUIDE.zh-CN.md) | 将 Veronica Web 作为应用模板进行二次开发的完整手册：定制分层、四 SPA 解耦（`studio`、`tenant-console`、`control-plane`、`public-surfaces`）、BFF 与 SSE 及 `/api/dev/openapi` 线协议、内置 API 参考与 CLI OpenAPI 导出、平台扩展底座复用、UI 布局稳定性不变量、分源部署拓扑与上游升级 SOP | [Web Developer Guide](WEB_DEVELOPER_GUIDE.md) |
| [统一双模式浏览器与本地浏览器连接器架构规范](BROWSER_CONNECTOR_ARCHITECTURE.zh-CN.md) | 模式 1 云端沙箱浏览器与模式 2 本地 MV3 用户浏览器连接器提案：可选 `/api/connector/*` 与 Native Messaging MCP 拓扑、双门禁 HITL、`outcome_unknown` 围栏及底座需求准入提案 | [Browser Connector Architecture](BROWSER_CONNECTOR_ARCHITECTURE.md) |
| [平台扩展底座能力台账](PLATFORM_EXTENSION_FOUNDATION.zh-CN.md) | 平台级扩展底座能力唯一事实源，涵盖官方可选插件包、可写 Host SDK、服务端动作与 HITL、CoW 流式画布、编译器级无脚本 HTML/SVG 隔离预览与通用画布套件、自描述受治理扩展模块、外部声明式技能目录、OTLP 遥测及受治理 ZIP/媒体交接 | [Platform Extension Foundation](PLATFORM_EXTENSION_FOUNDATION.md) |
| [扩展开发 SDK 指南](EXTENSION_SDK_GUIDE.zh-CN.md) | 含 TypeScript/HTTP/JSON 实战配方的开发者参考手册，详述 `StudioPluginHost`、CAS 文档与 HITL 动作、CoW 流式归约、编译器级无脚本 HTML/SVG 隔离预览与 `PresentationStageChrome`/本地二维码弹窗、受治理扩展模块、外部声明式技能与 ZIP/公开媒体交接 | [Extension SDK Guide](EXTENSION_SDK_GUIDE.md) |
| [平台底座需求准入与协同协议](PLATFORM_REQUIREMENT_INTAKE.zh-CN.md) | 跨团队评估现有能力与提出领域无关平台底座缺口的标准流程与红线约束 | [Platform Requirement Intake](PLATFORM_REQUIREMENT_INTAKE.md) |
| [业务二次开发与升级规范](BUSINESS_DEVELOPMENT_GUIDE.md) | 零冲突业务扩展架构（`apps/web/extensions/`、`VERONICA_EXTRA_MODULES_DIR`）、`/ext/<slug>` 扩展页面、服务端 HITL 扩展策略与上游升级 SOP | [Business Development & Upgrade Guide](BUSINESS_DEVELOPMENT_GUIDE.md) |
| [工作台插件与安全沙箱指南](PLUGIN_AND_SANDBOX_GUIDE.md) | `StudioPlugin` 技能与制品渲染器协议、`shell-echo/sandbox` 集成与自主沙箱执行闭环 | [Workspace Plugins & Security Sandbox](PLUGIN_AND_SANDBOX_GUIDE.md) |
| [OTLP 遥测与 Langfuse 集成指南](OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md) | 零依赖 OTLP/HTTP 链路采集、fail-closed 导出授权、Langfuse v4/v3 投影、外部 Langfuse Cloud / 远程自建接入与非权威观测边界 | [OTLP Telemetry & Langfuse Integration](OBSERVABILITY_OTLP_LANGFUSE.md) |
| [独立预览与原生 Office 架构指南](PREVIEW_SYSTEM_ARCHITECTURE.zh-CN.md) | 三信任边界 20 格式预览服务、Collabora Online Office Studio、流式摄入、动态水印与受控对外分享 | — |
| [能力中心与意图驱动侧边栏](CAPABILITY_HUB.zh-CN.md) | 能力中心（`/capabilities`）与意图驱动保活侧边栏架构设计 | — |
| [自定义沙箱接入与独立升级方案](SANDBOX_PROVIDERS.zh-CN.md) | 设计提案，涵盖第三方沙箱接入、会话绑定、兼容迁移与验收 | — |
| [架构设计](ARCHITECTURE.zh-CN.md) | 五层系统架构图、执行与崩溃对账生命周期图、RBAC 权限矩阵与持久化边界 | [Architecture](ARCHITECTURE.md) |
| [快速入门](QUICKSTART.zh-CN.md) | 本地零依赖工作台（`/ui`）、四 SPA 工作区/租户台/平台控制面快速体验、HTTP/ASGI 启动、`export-openapi` CLI、接口概览、OpenAI 网关与 MCP `stdio` | [Quickstart](QUICKSTART.md) |
| [部署与运维指南](DEPLOYMENT.zh-CN.md) | Docker Compose（PostgreSQL 18 + Ed25519）、PostgreSQL 持久性与 Nonce 持久性、Kubernetes 清单、Ed25519 轮换、备份擦除与探针 | [Deployment](DEPLOYMENT.md) |
| [离线验证与审计指南](VERIFICATION.zh-CN.md) | 审计快照防篡改校验、Go Witness 13 项子命令、干净检出基线还原与诚实边界 | [Verification](VERIFICATION.md) |
| [项目术语表](TERMINOLOGY.zh-CN.md) | 核心领域词汇、命名规则与信息四层分离模型 | [Terminology](TERMINOLOGY.md) |
| [路线图](ROADMAP.zh-CN.md) | 已交付里程碑、下一阶段工程重点与演进原则 | [Roadmap](ROADMAP.md) |
| [参考标准与技术资料](REFERENCES.zh-CN.md) | 采用与兼容的开放协议标准、底层组件与设计参考 | [References](REFERENCES.md) |

## 其他核心入口

- [项目总览](../README.zh-CN.md)（[English](../README.md)）：项目定位、架构总览与 3 分钟快速体验
- [当前状态](../STATUS.zh-CN.md)（[English](../STATUS.md)）：各子系统已验证状态与后续规划
- [安全策略](../SECURITY.zh-CN.md)（[English](../SECURITY.md)）：支持范围、漏洞私密披露流程与生产加固核查清单
- [开源协议](../LICENSE)：MIT License
- [Web Studio 多 SPA 与独立 BFF 说明](../apps/web/README.md)：Node.js 26 + Vite 8 四 SPA 套件（`studio`、`tenant-console`、`control-plane`、`public-surfaces`）、内置零 CDN API 参考（`/tenant/api-docs`、`/admin/api-docs`）与零外部运行时依赖独立 BFF 指南（附可复制 [极简自定义应用模板](../apps/web/templates/minimal-app/README.zh-CN.md)）
- [下游前端扩展区](../apps/web/extensions/README.md) 与 [官方可选插件包目录](../apps/web/plugins/packs/README.md)：上游空桩约束与 `VITE_VERONICA_PLUGIN_PACKS` 启用机制（参考范例：[微信公众号排版插件](../apps/web/plugins/wechat/README.zh-CN.md) / [English](../apps/web/plugins/wechat/README.md)、[小红书图文笔记插件](../apps/web/plugins/xiaohongshu/README.zh-CN.md) / [English](../apps/web/plugins/xiaohongshu/README.md)）
- [扩展与声明式技能目录](../extensions/README.md)：内置 5 项技能、`VERONICA_EXTRA_SKILLS_DIR` 与 `VERONICA_EXTRA_MODULES_DIR` 说明
- [受治理模块说明](../modules/README.zh-CN.md)（[English](../modules/README.md)）：内置模块清单、准入校验与隔离规则
- [可选锁定运行栈安装说明](../tools/runtime/README.md)：可选 ASGI/Ed25519/PostgreSQL 锁定 wheel 清单与纯标准库离线安装工具
- [Go Witness 工具手册](../tools/witness_go/README.zh-CN.md)（[English](../tools/witness_go/README.md)）：独立零依赖离线校验器编译与命令参考
- [协作规范](../AGENTS.md)：仓库开发、验证与提交规则
- [治理归档索引](../plans/README.zh-CN.md)（[English](../plans/README.md)）：正式门禁签批数据包、演练手册与追溯证据索引
