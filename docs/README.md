<p align="right"><a href="README.md"><strong>English</strong></a> · <a href="README.zh-CN.md">简体中文</a></p>

# Veronica Documentation

Find the right guide by your goal — whether you are trying Veronica for the first time, customizing the Web Studio and plugins, or operating a multi-tenant deployment.

---

## 1. Start Here

| Guide | What You Will Learn | Chinese |
| :--- | :--- | :--- |
| [Project Overview](../README.md) | What Veronica is, live 4-SPA screenshots, architecture overview, and 3-minute quickstart | [项目总览](../README.zh-CN.md) |
| [Quickstart](QUICKSTART.md) | Run the local workbench (`/ui`), launch the 4-SPA Web Studio, start HTTP/ASGI servers, and call OpenAI/MCP APIs | [快速入门](QUICKSTART.zh-CN.md) |
| [Live Demos & Examples](EXAMPLES.md) | Visual UI tour, copy-pasteable zero-dep Python demos, CLI OpenAPI export, and customization snippets | [实机演示与示例](EXAMPLES.zh-CN.md) |
| [Terminology](TERMINOLOGY.md) | Plain-language glossary of Veronica's domain concepts and engineering terms (CAS, HITL, SoD, BFF, Sig v2, etc.) | [项目术语表](TERMINOLOGY.zh-CN.md) |
| [Project Status](../STATUS.md) | Current verified capabilities, CI test baseline, and open follow-ups | [当前状态](../STATUS.zh-CN.md) |

---

## 2. Web Customization, Plugins & Extension SDK

| Guide | What You Will Learn | Chinese |
| :--- | :--- | :--- |
| [Web Developer Guide](WEB_DEVELOPER_GUIDE.md) | Customize `apps/web/` as an app template: 4-SPA boundaries, BFF & SSE protocol, built-in Developer Docs, layout stability rules, and upgrades | [Web 应用模板开发指南](WEB_DEVELOPER_GUIDE.zh-CN.md) |
| [Extension SDK Guide](EXTENSION_SDK_GUIDE.md) | Hands-on TypeScript/HTTP recipes for `StudioPluginHost`, CAS documents & HITL actions, CoW streams, scriptless previews, governed modules, external skills, and ZIP/media handoff | [扩展开发 SDK 指南](EXTENSION_SDK_GUIDE.zh-CN.md) |
| [Platform Extension Foundation](PLATFORM_EXTENSION_FOUNDATION.md) | Authoritative capability ledger (`CAP-01`–`CAP-14`) showing what platform primitives already exist and must be reused | [平台扩展底座能力台账](PLATFORM_EXTENSION_FOUNDATION.zh-CN.md) |
| [Platform Requirement Intake](PLATFORM_REQUIREMENT_INTAKE.md) | How to propose a new domain-neutral platform capability instead of duplicating infrastructure inside a vertical plugin | [平台底座需求准入与协同协议](PLATFORM_REQUIREMENT_INTAKE.zh-CN.md) |
| [Business Development & Upgrade Guide](BUSINESS_DEVELOPMENT_GUIDE.md) | Zero-conflict downstream layout (`apps/web/extensions/`, `VERONICA_EXTRA_MODULES_DIR`) and upstream merge SOP | — |
| [Workspace Plugins & Security Sandbox](PLUGIN_AND_SANDBOX_GUIDE.md) | Authoring `StudioPlugin` skills/renderers and connecting `shell-echo/sandbox` | — |

---

## 3. Architecture & Core Subsystems

| Guide | What You Will Learn | Chinese |
| :--- | :--- | :--- |
| [Architecture](ARCHITECTURE.md) | System layers, architecture & lifecycle diagrams, RBAC matrices, persistence model, and core security invariants | [架构设计](ARCHITECTURE.zh-CN.md) |
| [Browser Connector Architecture](BROWSER_CONNECTOR_ARCHITECTURE.md) | Mode 1 cloud sandbox browsing vs. Mode 2 proposed local MV3 user-browser connector and dual-gate HITL | [统一双模式浏览器与本地浏览器连接器架构规范](BROWSER_CONNECTOR_ARCHITECTURE.zh-CN.md) |
| [OTLP Telemetry & Langfuse Integration](OBSERVABILITY_OTLP_LANGFUSE.md) | Zero-dep OTLP trace collection, fail-closed export authorization, Langfuse v4/v3 projection, and Compose overlays | [OTLP 遥测与 Langfuse 集成指南](OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md) |
| [Preview & Native Office Architecture](PREVIEW_SYSTEM_ARCHITECTURE.zh-CN.md) | Three-boundary 20-format preview service, Collabora Online Office Studio, streaming large files, and governed sharing (Chinese) | [独立预览与原生 Office 架构](PREVIEW_SYSTEM_ARCHITECTURE.zh-CN.md) |
| [Capability Hub Design](CAPABILITY_HUB.zh-CN.md) | Capability Hub (`/capabilities`) and intent-driven inspector panel design (Chinese) | [能力中心与意图驱动侧边栏](CAPABILITY_HUB.zh-CN.md) |
| [Custom Sandbox Providers Proposal](SANDBOX_PROVIDERS.zh-CN.md) | Design proposal for third-party sandbox providers, session binding, and trust layers (Chinese) | [自定义沙箱接入与独立升级方案](SANDBOX_PROVIDERS.zh-CN.md) |

---

## 4. Operations, Security, Verification & Governance

| Guide | What You Will Learn | Chinese |
| :--- | :--- | :--- |
| [Deployment & Operations](DEPLOYMENT.md) | Docker Compose (PostgreSQL 18 + Ed25519), Kubernetes manifests, 3-phase key rotation, backup/erasure, and health probes | [部署与运维指南](DEPLOYMENT.zh-CN.md) |
| [Verification & Audit](VERIFICATION.md) | Offline tamper-evident audit checks across Python and Go Witness (13 subcommands) and baseline hydration | [离线验证与审计指南](VERIFICATION.zh-CN.md) |
| [Security Policy](../SECURITY.md) | Supported trust boundaries, private vulnerability disclosure, and production hardening checklist | [安全策略](../SECURITY.zh-CN.md) |
| [Roadmap](ROADMAP.md) | Delivered milestones, upcoming engineering priorities, and evolution rules | [路线图](ROADMAP.zh-CN.md) |
| [References](REFERENCES.md) | Adopted open standards (OpenAI, MCP, OpenAPI, Ed25519, ASGI) and architectural context | [参考标准与技术资料](REFERENCES.zh-CN.md) |

---

## Module & Directory Guides

- **Web Suite**: [apps/web/README.md](../apps/web/README.md) · [Minimal App Starter](../apps/web/templates/minimal-app/README.md) · [Downstream Extensions](../apps/web/extensions/README.md) · [Official Plugin Packs](../apps/web/plugins/packs/README.md) ([WeChat](../apps/web/plugins/wechat/README.md) / [中文](../apps/web/plugins/wechat/README.zh-CN.md), [Xiaohongshu](../apps/web/plugins/xiaohongshu/README.md) / [中文](../apps/web/plugins/xiaohongshu/README.zh-CN.md))
- **Runtime & Extensions**: [Governed Modules](../modules/README.md) ([中文](../modules/README.zh-CN.md)) · [Extensions & Skills](../extensions/README.md) · [Optional Runtime Wheel Stack](../tools/runtime/README.md)
- **Verification & Governance**: [Go Witness Manual](../tools/witness_go/README.md) ([中文](../tools/witness_go/README.zh-CN.md)) · [Governance Archive Index](../plans/README.md) ([中文](../plans/README.zh-CN.md)) · [Collaboration Rules](../AGENTS.md) · [License](../LICENSE)
