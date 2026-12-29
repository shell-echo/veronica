<p align="right"><a href="README.md">English</a> · <a href="README.zh-CN.md"><strong>简体中文</strong></a></p>

# Veronica 文档索引

本目录提供面向开发者、架构师、审计方与运维人员的长期文档。

| 文档 | 内容说明 | English |
|---|---|---|
| [实机演示与示例](EXAMPLES.zh-CN.md) | Web Studio 实机截图、零依赖可运行 Python 示例脚本、`studio.config.ts` 定制配方与离线审计示例 | [Live Demos & Examples](EXAMPLES.md) |
| [平台扩展底座能力台账](PLATFORM_EXTENSION_FOUNDATION.md) | 平台级扩展底座 `CAP-01`–`CAP-13` 唯一事实源，涵盖官方可选插件包、只读 Host SDK、Track 2 预览、B08 自描述与 OTLP 遥测 | [Platform Extension Foundation](PLATFORM_EXTENSION_FOUNDATION.md) |
| [扩展开发 SDK 指南](EXTENSION_SDK_GUIDE.md) | 轻量垂直业务插件、CoW 结构化流式画布、Track 2 无脚本预览、全屏 `/ext/<slug>` 与自描述 B08 模块开发指南 | [Extension SDK Guide](EXTENSION_SDK_GUIDE.md) |
| [平台底座需求准入与协同协议](PLATFORM_REQUIREMENT_INTAKE.md) | 跨团队评估现有能力与提出领域无关平台底座缺口的标准流程与红线约束 | [Platform Requirement Intake](PLATFORM_REQUIREMENT_INTAKE.md) |
| [业务二次开发与升级规范](BUSINESS_DEVELOPMENT_GUIDE.md) | 零冲突业务扩展架构（`apps/web/extensions/`、`VERONICA_EXTRA_MODULES_DIR`）、`/ext/<slug>` 扩展页面、服务端 HITL 扩展策略与上游升级 SOP | [Business Development & Upgrade Guide](BUSINESS_DEVELOPMENT_GUIDE.md) |
| [工作台插件与安全沙箱指南](PLUGIN_AND_SANDBOX_GUIDE.md) | `StudioPlugin` 技能与制品渲染器协议、`shell-echo/sandbox` 集成与自主沙箱执行闭环 | [Workspace Plugins & Security Sandbox](PLUGIN_AND_SANDBOX_GUIDE.md) |
| [自定义沙箱接入与独立升级方案](SANDBOX_PROVIDERS.zh-CN.md) | 设计提案，涵盖第三方接入、会话绑定、兼容迁移与验收 | — |
| [架构设计](ARCHITECTURE.zh-CN.md) | 五层系统架构图、执行与崩溃对账生命周期图、RBAC 权限矩阵与持久化边界 | [Architecture](ARCHITECTURE.md) |
| [快速入门](QUICKSTART.zh-CN.md) | 本地零依赖工作台（`/ui`）、HTTP/ASGI 启动、接口概览、OpenAI 网关与 MCP `stdio` | [Quickstart](QUICKSTART.md) |
| [部署与运维指南](DEPLOYMENT.zh-CN.md) | Docker Compose A3、PostgreSQL 18 与 Nonce 持久性、Kubernetes 清单、Ed25519 轮换、备份擦除与探针 | [Deployment](DEPLOYMENT.md) |
| [离线验证与审计指南](VERIFICATION.zh-CN.md) | 审计快照防篡改校验、Go Witness 13 项子命令、干净检出基线还原与诚实边界 | [Verification](VERIFICATION.md) |
| [项目术语表](TERMINOLOGY.zh-CN.md) | 核心领域词汇、命名规则与信息四层分离模型 | [Terminology](TERMINOLOGY.md) |
| [路线图](ROADMAP.zh-CN.md) | 已交付里程碑、下一阶段工程重点与演进原则 | [Roadmap](ROADMAP.md) |
| [参考标准与技术资料](REFERENCES.zh-CN.md) | 采用与兼容的开放协议标准、底层组件与设计参考 | [References](REFERENCES.md) |

## 其他核心入口

- [项目总览](../README.zh-CN.md)（[English](../README.md)）：项目定位、架构总览与 3 分钟快速体验
- [当前状态](../STATUS.zh-CN.md)（[English](../STATUS.md)）：各子系统已验证状态与后续规划
- [安全策略](../SECURITY.zh-CN.md)（[English](../SECURITY.md)）：支持范围、漏洞私密披露流程与生产加固核查清单
- [开源协议](../LICENSE)：MIT License
- [受治理模块说明](../modules/README.zh-CN.md)（[English](../modules/README.md)）：内置模块清单、准入校验与隔离规则
- [Go Witness 工具手册](../tools/witness_go/README.zh-CN.md)（[English](../tools/witness_go/README.md)）：独立零依赖离线校验器编译与命令参考
- [协作规范](../AGENTS.md)：仓库开发、验证与提交规则
- [治理归档索引](../plans/README.zh-CN.md)（[English](../plans/README.md)）：正式门禁签批数据包、演练手册与追溯证据索引
