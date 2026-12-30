<p align="right"><a href="PLATFORM_REQUIREMENT_INTAKE.md">English</a> · <a href="PLATFORM_REQUIREMENT_INTAKE.zh-CN.md"><strong>简体中文</strong></a></p>

# Veronica 平台底座需求准入与跨团队协同协议

在 Veronica 平台上设计或实现任何垂直业务插件、技能、受治理模块或全屏工作台页面前，各研发团队或调研会话**必须**遵循本准入流程，确保平台底座保持统一、领域无关且不产生重复基础设施。

## 第一步：先核查现有平台底座能力

1. 查阅 [PLATFORM_EXTENSION_FOUNDATION.zh-CN.md](PLATFORM_EXTENSION_FOUNDATION.zh-CN.md)（[English](PLATFORM_EXTENSION_FOUNDATION.md)）与机器台账 [platform_foundation_registry.py](../tools/platform_foundation_registry.py)（`CAP-01` – `CAP-14`）。
2. 查阅 [EXTENSION_SDK_GUIDE.zh-CN.md](EXTENSION_SDK_GUIDE.zh-CN.md)（[English](EXTENSION_SDK_GUIDE.md)）确认可复用原语：
   - 需要官方可选插件包或下游业务扩展区？使用 `CAP-01`（`apps/web/plugins/packs/` 或 `apps/web/extensions/`）。
   - 需要作用域隔离视图、会话文档 CAS 持久化、发起方 Action 请求或 `/ext/<slug>` 全屏工作台？使用 `CAP-02` + `CAP-03`（`StudioPluginHost`、`host.workspace`、`host.actions`、`layout: 'fullscreen-studio'`、`searchParams`、`sessionSummary`）。
   - 需要服务端 HITL 审批、SoD 职责分离、一次性 `approval_token` 与 `turn.execute`/`handoff.create` 严格绑定？使用 `CAP-03`（`.../documents`、`.../actions`）。
   - 需要增量结构化流式解析与 CoW 版本归约？使用 `CAP-04`（`StructuredStreamParser` + `reduceStructuredDocumentSnapshots` + `liveArtifacts`）。
   - 需要编译器产出的无脚本 HTML/SVG 预览、双 MIME 复制、全屏演示放映舞台或本地离线二维码交接弹窗？使用 `CAP-05`（`CompilerOnlyScriptlessFrame` + `LiveCanvasShell` + `PresentationStageChrome` + `qrSvg` + `LocalQrHandoffModal`）。
   - 需要会话中交付进度对账、多产物受控 ZIP 导出或隔离公开手机端 PNG/JPEG 媒体交接？使用 `CAP-06` + `CAP-14`（`liveDeliveries`、`POST .../artifacts/bundle.zip`、`/v1/public/handoff/*`、`/p/[token]`）。
   - 需要同时暴露给 MCP 与 Agent 会话的受治理后端工具？使用 `CAP-07`（B08 自描述 `manifest.json`）。
   - 需要按需加载、带摘要钉扎与吊销机制的外部声明式技能目录？使用 `CAP-08`（`VERONICA_EXTRA_SKILLS_DIR` + `VERONICA_EXTRA_SKILLS_CATALOG_DIGEST`）。
   - 需要原生 Office 预览/编辑或面向人类查看的受控文档分享？使用 `CAP-09`。
   - 需要隔离执行环境、沙箱文件或桌面/浏览器观测？使用 `CAP-10`。
   - 需要适配器原生 `stream_mode` 或 OTLP 链路遥测？使用 `CAP-11` / `CAP-13`。

## 第二步：核对部分完成与规划中能力（严禁插件内私造轮子）

若业务需要以下尚未完全定型的能力，**严禁**在业务插件内自行拼装私下绕过方案：

- **`CAP-03` / `CAP-14` 真实 PG18 多副本与 UI 审批全面切换（`partial`）**：不得在插件内自建绕过服务端 `action_approval` 令牌的私下审批框或独立外发配额计数器；应直接扩展平台底座的 `CAP-03`/`CAP-14`。
- **`CAP-08` 正式外部权威签名（`partial`）**：不得 monkey-patch 内置技能发现逻辑、绕过 `VERONICA_EXTRA_SKILLS_CATALOG_DIGEST` 校验或跳过 `SkillPackageRevision` 授权。
- **`CAP-12`（交互式视觉叠加层 / 页面契约面，`planned`）**：引入跨页面视觉叠加契约前，必须先提交具体消费方设计提案。

## 第三步：提交领域无关的平台能力缺口提案

确属现有底座无法覆盖的通用缺口时，先按以下模板提交提案并在底座层沉淀，再由业务插件消费：

```markdown
### 平台能力缺口提案（Platform Capability Gap Proposal）
- **需求来源业务**：（至少列出 1 个主消费业务，若属通用能力请标明第 2 个潜在消费方）
- **目标 CAP 编号**：（扩展已有 `CAP-XX` 或提议新增 `CAP-XX`）
- **现有原语无法满足的原因**：（引用已核对的具体文件与契约）
- **领域无关契约设计**：（输入、输出、状态机、失败语义——不得包含垂直业务名词）
- **安全、RBAC 与权限边界**：（所需权限、租户/应用收窄、CSRF/沙箱/CSP/BP03R2 擦除影响）
- **诚实性与兼容性影响**：（对既有测试、内置清单与零外部依赖内核的兼容影响）
- **验收标准**：（单测、集成测试及必要时的浏览器/端到端验证步骤）
```

## 自动拒绝红线

- 向 `src/veronica/`、`apps/web/studio.config.ts` 的 `corePlugins`、`apps/web/lib/workspace/` 或 `apps/web/components/workspace/` 注入垂直业务逻辑或行业术语。
- 在核心工作台组件中硬编码特定插件的 `op` 名称、制品 Schema 或特定平台的 HTML/CSS 转换规则。
- 削弱 fail-closed 授权裁剪、B08 准入/吊销门禁、RBAC 校验、BP03R2 擦除屏障或 Track 2 无脚本 CSP 隔离。
- 在 [PLATFORM_EXTENSION_FOUNDATION.zh-CN.md](PLATFORM_EXTENSION_FOUNDATION.zh-CN.md)（[English](PLATFORM_EXTENSION_FOUNDATION.md)）或 [platform_foundation_registry.py](../tools/platform_foundation_registry.py) 中写入未经实证的能力宣称。
