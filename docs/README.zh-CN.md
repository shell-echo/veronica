<p align="right"><a href="README.md">English</a> · <a href="README.zh-CN.md"><strong>简体中文</strong></a></p>

# Veronica 文档导航

按你的角色和目标快速找到对应指南——无论是 3 分钟上手体验、基于模板开发业务应用，还是部署运维与离线审计。

---

## 1. 新手起步与概览

| 文档 | 内容说明 | English |
| :--- | :--- | :--- |
| [项目总览](../README.zh-CN.md) | Veronica 定位、四 SPA 实机截图、架构总览与 3 分钟快速启动 | [Project Overview](../README.md) |
| [快速入门](QUICKSTART.zh-CN.md) | 启动零依赖工作台（`/ui`）、四 SPA Web Studio、HTTP/ASGI 服务与 OpenAI/MCP 接口 | [Quickstart](QUICKSTART.md) |
| [实机演示与示例](EXAMPLES.zh-CN.md) | 四平面界面导览、零依赖可运行 Python 示例、CLI OpenAPI 导出与扩展区代码配方 | [Live Demos & Examples](EXAMPLES.md) |
| [项目术语表](TERMINOLOGY.zh-CN.md) | 常见工程术语白话对照（CAS、HITL、SoD、BFF、Sig v2 等）与核心领域词汇 | [Terminology](TERMINOLOGY.md) |
| [当前状态](../STATUS.zh-CN.md) | 各子系统已验证能力基线、CI 覆盖情况与后续工程规划 | [Project Status](../STATUS.md) |

---

## 2. Web 二次开发、插件与扩展 SDK

| 文档 | 内容说明 | English |
| :--- | :--- | :--- |
| [Web 应用模板开发指南](WEB_DEVELOPER_GUIDE.zh-CN.md) | 将 `apps/web/` 作为应用模板定制：四 SPA 边界、BFF/SSE 协议、内置开发文档、防抖动规范与升级流程 | [Web Developer Guide](WEB_DEVELOPER_GUIDE.md) |
| [扩展开发 SDK 指南](EXTENSION_SDK_GUIDE.zh-CN.md) | `StudioPluginHost`、CAS 文档与 HITL 审批、CoW 流式画布、无脚本预览、受治理模块、外部技能与 ZIP/媒体交接实战配方 | [Extension SDK Guide](EXTENSION_SDK_GUIDE.md) |
| [平台扩展底座能力台账](PLATFORM_EXTENSION_FOUNDATION.zh-CN.md) | 平台底座能力唯一事实源（`CAP-01`–`CAP-14`），查清已有底座能力避免重复造轮子 | [Platform Extension Foundation](PLATFORM_EXTENSION_FOUNDATION.md) |
| [平台底座需求准入与协同协议](PLATFORM_REQUIREMENT_INTAKE.zh-CN.md) | 发现通用能力缺口时，如何提出领域无关底座提案而非在插件内私建基础设施 | [Platform Requirement Intake](PLATFORM_REQUIREMENT_INTAKE.md) |
| [业务二次开发与升级规范](BUSINESS_DEVELOPMENT_GUIDE.md) | 零冲突业务扩展目录（`apps/web/extensions/`、`VERONICA_EXTRA_MODULES_DIR`）与上游升级 SOP | [Business Development & Upgrade Guide](BUSINESS_DEVELOPMENT_GUIDE.md) |
| [工作台插件与安全沙箱指南](PLUGIN_AND_SANDBOX_GUIDE.md) | 编写 `StudioPlugin` 技能/渲染器以及对接 `shell-echo/sandbox` 安全沙箱 | [Workspace Plugins & Security Sandbox](PLUGIN_AND_SANDBOX_GUIDE.md) |

---

## 3. 系统架构与核心子系统

| 文档 | 内容说明 | English |
| :--- | :--- | :--- |
| [架构设计](ARCHITECTURE.zh-CN.md) | 五层架构图、执行与对账流程图、RBAC 权限矩阵、持久化模型与安全不变量 | [Architecture](ARCHITECTURE.md) |
| [统一双模式浏览器与本地浏览器连接器架构规范](BROWSER_CONNECTOR_ARCHITECTURE.zh-CN.md) | 模式 1 云端沙箱浏览器与模式 2 本地 MV3 用户浏览器连接器设计及双门禁 HITL | [Browser Connector Architecture](BROWSER_CONNECTOR_ARCHITECTURE.md) |
| [OTLP 遥测与 Langfuse 集成指南](OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md) | 零依赖 OTLP 链路追踪、fail-closed 导出授权、Langfuse v4/v3 投影与 Compose 叠加层 | [OTLP Telemetry & Langfuse Integration](OBSERVABILITY_OTLP_LANGFUSE.md) |
| [独立预览与原生 Office 架构指南](PREVIEW_SYSTEM_ARCHITECTURE.zh-CN.md) | 三信任边界 20 格式预览服务、Collabora Online 套件、超大文件流式处理与受控对外分享 | — |
| [能力中心与意图驱动侧边栏](CAPABILITY_HUB.zh-CN.md) | 能力中心（`/capabilities`）与意图驱动保活侧边栏架构设计 | — |
| [自定义沙箱接入与独立升级方案](SANDBOX_PROVIDERS.zh-CN.md) | 第三方沙箱接入、会话绑定、三层信任边界与兼容迁移设计提案 | — |

---

## 4. 部署运维、安全与离线审计

| 文档 | 内容说明 | English |
| :--- | :--- | :--- |
| [部署与运维指南](DEPLOYMENT.zh-CN.md) | Docker Compose（PostgreSQL 18 + Ed25519）、Kubernetes 清单、三阶段密钥轮换、备份擦除与探针 | [Deployment](DEPLOYMENT.md) |
| [离线验证与审计指南](VERIFICATION.zh-CN.md) | Python 与 Go Witness（13 项子命令）跨语言离线验真与干净检出基线还原 | [Verification](VERIFICATION.md) |
| [安全策略](../SECURITY.zh-CN.md) | 支持的信任边界、负责任漏洞私密披露流程与生产安全加固核查清单 | [Security Policy](../SECURITY.md) |
| [路线图](ROADMAP.zh-CN.md) | 已完成里程碑、下一阶段工程重点与架构演进原则 | [Roadmap](ROADMAP.md) |
| [参考标准与技术资料](REFERENCES.zh-CN.md) | 采用与兼容的开放协议（OpenAI、MCP、OpenAPI、Ed25519、ASGI）与技术上下文 | [References](REFERENCES.md) |

---

## 子目录与工具手册

- **Web 套件与插件**：[Web Studio 与独立 BFF](../apps/web/README.md) · [极简自定义应用模板](../apps/web/templates/minimal-app/README.zh-CN.md) · [下游扩展区](../apps/web/extensions/README.md) · [官方可选插件包](../apps/web/plugins/packs/README.zh-CN.md)（[微信公众号排版](../apps/web/plugins/wechat/README.zh-CN.md) / [English](../apps/web/plugins/wechat/README.md)、[小红书图文笔记](../apps/web/plugins/xiaohongshu/README.zh-CN.md) / [English](../apps/web/plugins/xiaohongshu/README.md)）
- **运行时与扩展**：[受治理模块说明](../modules/README.zh-CN.md)（[English](../modules/README.md)） · [扩展与声明式技能](../extensions/README.md) · [可选锁定运行栈安装说明](../tools/runtime/README.md)
- **审计与治理**：[Go Witness 工具手册](../tools/witness_go/README.zh-CN.md)（[English](../tools/witness_go/README.md)） · [治理归档索引](../plans/README.zh-CN.md)（[English](../plans/README.md)） · [仓库协作规范](../AGENTS.md) · [开源协议](../LICENSE)
