<p align="right"><a href="README.md"><strong>English</strong></a> · <a href="README.zh-CN.md">简体中文</a></p>

# Veronica Documentation

This directory maintains long-lived human documentation for developers, architects, auditors, and platform operators.

| Document | Description | Chinese |
| :--- | :--- | :--- |
| [Live Demos & Examples](EXAMPLES.md) | Real Web Studio screenshots, zero-dependency runnable Python demos, `studio.config.ts` customization recipes, and offline audit examples | [实机演示与示例](EXAMPLES.zh-CN.md) |
| [Platform Extension Foundation](PLATFORM_EXTENSION_FOUNDATION.md) | Single source of truth for `CAP-01`–`CAP-13` platform extension capabilities, optional plugin packs, read-only Host SDK, Track 2 preview, B08 self-description, and OTLP telemetry | — |
| [Extension SDK Guide](EXTENSION_SDK_GUIDE.md) | Concrete recipes for thin vertical plugins, CoW structured document streams, Track 2 scriptless previews, `/ext/<slug>` fullscreen studios, and self-describing B08 modules | — |
| [Platform Requirement Intake](PLATFORM_REQUIREMENT_INTAKE.md) | Cross-team workflow and domain-neutral proposal template for requesting new platform primitives without duplicating infrastructure | — |
| [Business Development & Upgrade Guide](BUSINESS_DEVELOPMENT_GUIDE.md) | Zero-conflict downstream business extension architecture (`apps/web/extensions/`, `VERONICA_EXTRA_MODULES_DIR`), `/ext/<slug>` pages, server-enforced HITL policy hooks, and upstream upgrade SOP | — |
| [Workspace Plugins & Security Sandbox](PLUGIN_AND_SANDBOX_GUIDE.md) | `StudioPlugin` skill & artifact renderer protocol, `shell-echo/sandbox` integration, and autonomous sandbox execution loop | — |
| [Architecture](ARCHITECTURE.md) | System layers, architecture diagrams, execution & reconciliation lifecycle, RBAC matrix, and storage invariants | [架构设计](ARCHITECTURE.zh-CN.md) |
| [Quickstart](QUICKSTART.md) | Local zero-dependency Workbench (`/ui`), HTTP/ASGI server CLI, HTTP APIs, OpenAI proxy, MCP `stdio`, and test suites | [快速入门](QUICKSTART.zh-CN.md) |
| [Deployment & Operations](DEPLOYMENT.md) | Docker Compose A3, PostgreSQL 18 persistence & Nonce durability, Kubernetes manifests, 3-phase Ed25519 rotation, backup & erasure semantics, probes | [部署与运维指南](DEPLOYMENT.zh-CN.md) |
| [Verification & Audit](VERIFICATION.md) | Dual-language tamper-evident audit verification, Go Witness 13 subcommands, clean-checkout artifact hydration, and honesty boundaries | [离线验证与审计指南](VERIFICATION.zh-CN.md) |
| [Terminology](TERMINOLOGY.md) | Core domain glossary, naming rules, and four-layer information separation | [项目术语表](TERMINOLOGY.zh-CN.md) |
| [Roadmap](ROADMAP.md) | Delivered milestones, ongoing engineering priorities, and evolution rules | [路线图](ROADMAP.zh-CN.md) |
| [References](REFERENCES.md) | Open protocol standards, runtime foundations, and architectural design references | [参考标准与技术资料](REFERENCES.zh-CN.md) |

## Other Repository Entrypoints

- [Project Overview](../README.md) ([中文](../README.zh-CN.md)) — capabilities, architecture diagram, and 3-minute quickstart
- [Project Status](../STATUS.md) ([中文](../STATUS.zh-CN.md)) — verified subsystem baseline and known follow-ups
- [Security Policy](../SECURITY.md) ([中文](../SECURITY.zh-CN.md)) — supported trust boundaries, private vulnerability disclosure, and hardening checklist
- [License](../LICENSE) — MIT License
- [Governed Modules](../modules/README.md) ([中文](../modules/README.zh-CN.md)) — built-in module catalog, SHA-256 admission, and isolation rules
- [Go Witness Manual](../tools/witness_go/README.md) ([中文](../tools/witness_go/README.zh-CN.md)) — zero-dependency offline verifier build & CLI guide
- [Collaboration Rules](../AGENTS.md) — engineering, verification, and commit standards
- [Governance Archive Index](../plans/README.md) ([中文](../plans/README.zh-CN.md)) — formal freeze packets, runbooks, and traceability records
