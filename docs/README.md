<p align="right"><a href="README.md"><strong>English</strong></a> · <a href="README.zh-CN.md">简体中文</a></p>

# Veronica Documentation

This directory maintains long-lived human documentation for developers, architects, auditors, and platform operators.

| Document | Description | Chinese |
| :--- | :--- | :--- |
| [Live Demos & Examples](EXAMPLES.md) | Real Web Studio screenshots, zero-dependency runnable Python demos, `apps/web/extensions/` customization recipes, and offline audit examples | [实机演示与示例](EXAMPLES.zh-CN.md) |
| [Web Developer Guide](WEB_DEVELOPER_GUIDE.md) | Comprehensive guide for customizing Veronica Web as an application template: customization layers, four-SPA separation (`studio`, `tenant-console`, `control-plane`, `public-surfaces`), BFF + SSE + `/api/dev/openapi` wire contract, built-in Developer Docs & CLI OpenAPI export, platform extension foundation reuse, UI layout stability invariants, split-origin topologies, and upstream upgrade SOP | [Web 应用模板开发指南](WEB_DEVELOPER_GUIDE.zh-CN.md) |
| [Browser Connector Architecture](BROWSER_CONNECTOR_ARCHITECTURE.md) | Unified Two-Mode Browser architecture (Mode 1 cloud sandbox browser vs. Mode 2 proposed local MV3 user-browser connector), opt-in `/api/connector/*` & Native Messaging MCP topologies, dual-gate HITL, `outcome_unknown` fencing, and platform intake proposal | [统一双模式浏览器与本地浏览器连接器架构规范](BROWSER_CONNECTOR_ARCHITECTURE.zh-CN.md) |
| [Platform Extension Foundation](PLATFORM_EXTENSION_FOUNDATION.md) | Single source of truth for platform extension foundation capabilities: optional plugin packs, writable Host SDK, server actions/HITL, CoW streaming, compiler-scoped scriptless HTML/SVG preview & shared canvas kit, self-describing governed extension modules, declarative external skill catalogs, OTLP telemetry, and governed ZIP/media handoff | [平台扩展底座能力台账](PLATFORM_EXTENSION_FOUNDATION.zh-CN.md) |
| [Extension SDK Guide](EXTENSION_SDK_GUIDE.md) | Detailed developer reference with TypeScript/HTTP/JSON recipes for `StudioPluginHost`, CAS documents & HITL actions, CoW streams, compiler-scoped scriptless HTML/SVG preview & `PresentationStageChrome` / QR modal, governed extension modules, declarative external skills, and ZIP/media handoff | [扩展开发 SDK 指南](EXTENSION_SDK_GUIDE.zh-CN.md) |
| [Platform Requirement Intake](PLATFORM_REQUIREMENT_INTAKE.md) | Cross-team workflow and domain-neutral proposal template for requesting new platform primitives without duplicating infrastructure | [平台底座需求准入与协同协议](PLATFORM_REQUIREMENT_INTAKE.zh-CN.md) |
| [Business Development & Upgrade Guide](BUSINESS_DEVELOPMENT_GUIDE.md) | Zero-conflict downstream business extension architecture (`apps/web/extensions/`, `VERONICA_EXTRA_MODULES_DIR`), `/ext/<slug>` pages, server-enforced HITL policy hooks, and upstream upgrade SOP | — |
| [Workspace Plugins & Security Sandbox](PLUGIN_AND_SANDBOX_GUIDE.md) | `StudioPlugin` skill & artifact renderer protocol, `shell-echo/sandbox` integration, and autonomous sandbox execution loop | — |
| [OTLP Telemetry & Langfuse Integration](OBSERVABILITY_OTLP_LANGFUSE.md) | Zero-dependency OTLP/HTTP trace collection, fail-closed export authorization, Langfuse v4/v3 projection, external Langfuse Cloud / self-hosted setup, and non-authoritative observability boundaries | [OTLP 遥测与 Langfuse 集成指南](OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md) |
| [Preview & Native Office Architecture](PREVIEW_SYSTEM_ARCHITECTURE.zh-CN.md) | Three-boundary 20-format preview service, Collabora Online Office Studio, streaming ingestion, dynamic watermarks, and governed sharing (Chinese) | [独立预览与原生 Office 架构](PREVIEW_SYSTEM_ARCHITECTURE.zh-CN.md) |
| [Capability Hub Design](CAPABILITY_HUB.zh-CN.md) | Capability Hub (`/capabilities`) and intent-driven keep-alive inspector panel design (Chinese) | [能力中心与意图驱动侧边栏](CAPABILITY_HUB.zh-CN.md) |
| [Custom Sandbox Providers Proposal](SANDBOX_PROVIDERS.zh-CN.md) | Design proposal for third-party sandbox provider onboarding, session binding, and compatibility migration (Chinese) | [自定义沙箱接入与独立升级方案](SANDBOX_PROVIDERS.zh-CN.md) |
| [Architecture](ARCHITECTURE.md) | System layers, architecture diagrams, execution & reconciliation lifecycle, RBAC matrix, and storage invariants | [架构设计](ARCHITECTURE.zh-CN.md) |
| [Quickstart](QUICKSTART.md) | Local zero-dependency Workbench (`/ui`), 4-SPA Web Studio / Tenant Console / Control Plane quickstart, HTTP/ASGI server CLI, `export-openapi` CLI, HTTP APIs, OpenAI proxy, MCP `stdio`, and test suites | [快速入门](QUICKSTART.zh-CN.md) |
| [Deployment & Operations](DEPLOYMENT.md) | Docker Compose (PostgreSQL 18 + Ed25519), PostgreSQL persistence & Nonce durability, Kubernetes manifests, 3-phase Ed25519 rotation, backup & erasure semantics, probes | [部署与运维指南](DEPLOYMENT.zh-CN.md) |
| [Verification & Audit](VERIFICATION.md) | Dual-language tamper-evident audit verification, Go Witness 13 subcommands, clean-checkout artifact hydration, and honesty boundaries | [离线验证与审计指南](VERIFICATION.zh-CN.md) |
| [Terminology](TERMINOLOGY.md) | Core domain glossary, naming rules, and four-layer information separation | [项目术语表](TERMINOLOGY.zh-CN.md) |
| [Roadmap](ROADMAP.md) | Delivered milestones, ongoing engineering priorities, and evolution rules | [路线图](ROADMAP.zh-CN.md) |
| [References](REFERENCES.md) | Open protocol standards, runtime foundations, and architectural design references | [参考标准与技术资料](REFERENCES.zh-CN.md) |

## Other Repository Entrypoints

- [Project Overview](../README.md) ([中文](../README.zh-CN.md)) — capabilities, architecture diagram, and 3-minute quickstart
- [Project Status](../STATUS.md) ([中文](../STATUS.zh-CN.md)) — verified subsystem baseline and known follow-ups
- [Security Policy](../SECURITY.md) ([中文](../SECURITY.zh-CN.md)) — supported trust boundaries, private vulnerability disclosure, and hardening checklist
- [License](../LICENSE) — MIT License
- [Web Studio Multi-SPA & Standalone BFF](../apps/web/README.md) — Node.js 26 + Vite 8 four-SPA suite (`studio`, `tenant-console`, `control-plane`, `public-surfaces`), built-in zero-CDN Developer Docs (`/tenant/api-docs`, `/admin/api-docs`), & zero-dep standalone BFF guide (plus copyable [Minimal App Starter](../apps/web/templates/minimal-app/README.md))
- [Downstream Web Extensions](../apps/web/extensions/README.md) & [Official Plugin Packs](../apps/web/plugins/packs/README.md) — empty upstream extension stubs and `VITE_VERONICA_PLUGIN_PACKS` opt-in catalog (reference packs: [WeChat Article Plugin](../apps/web/plugins/wechat/README.md) / [中文](../apps/web/plugins/wechat/README.zh-CN.md), [Xiaohongshu Note Plugin](../apps/web/plugins/xiaohongshu/README.md) / [中文](../apps/web/plugins/xiaohongshu/README.zh-CN.md))
- [Extensions & Skill Catalog](../extensions/README.md) — built-in declarative skills, `VERONICA_EXTRA_SKILLS_DIR`, and `VERONICA_EXTRA_MODULES_DIR`
- [Governed Modules](../modules/README.md) ([中文](../modules/README.zh-CN.md)) — built-in module catalog, SHA-256 admission, and isolation rules
- [Optional Runtime Wheel Stack](../tools/runtime/README.md) — locked optional ASGI/Ed25519/PostgreSQL wheel manifests and pure-stdlib offline installers
- [Go Witness Manual](../tools/witness_go/README.md) ([中文](../tools/witness_go/README.zh-CN.md)) — zero-dependency offline verifier build & CLI guide
- [Collaboration Rules](../AGENTS.md) — engineering, verification, and commit standards
- [Governance Archive Index](../plans/README.md) ([中文](../plans/README.zh-CN.md)) — formal freeze packets, runbooks, and traceability records
