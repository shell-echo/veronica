<p align="right"><a href="README.md">English</a> · <a href="README.zh-CN.md"><strong>简体中文</strong></a></p>

# 小红书互动图文笔记工作室插件包（`xiaohongshu-note`）

Veronica Web Studio 官方可选垂直插件包，用于实时流式创作、规范校验、独立 3:4 矢量卡片导出，并提供高保真**小红书手机 App（`375px`）**与**小红书 PC 网页端双栏弹窗**双模式实时预览。

本插件严格遵循**薄领域插件原则**，独立位于 `corePlugins` 与 `src/veronica/` 之外；所有通用结构化流解析、CoW 状态归约、画布外壳、本地离线二维码生成、无脚本安全校验、只读宿主联动与治理型 ZIP 交付能力均直接消费 Veronica 平台扩展底座（见 [PLATFORM_EXTENSION_FOUNDATION.zh-CN.md](../../../../docs/PLATFORM_EXTENSION_FOUNDATION.zh-CN.md)）。

## 基本信息

| 属性 | 取值 |
| :--- | :--- |
| 官方可选包 ID | `xiaohongshu-note`（[selection.ts](../packs/selection.ts)、[catalog.ts](../packs/catalog.ts)） |
| 插件 ID | `plugin.xiaohongshu-note`（[plugin.tsx](plugin.tsx)） |
| 工作台技能 / 斜杠指令 | `skill.xiaohongshu.note`（`/xhs`） |
| 右侧工作区面板 | `xiaohongshu.live-studio`（`permission: "agent:grant:read"`，`keepAlive: true`） |
| 制品渲染器 | `xiaohongshu.note-renderer` |
| 结构化流语言标识 | `xiaohongshu-note`（围栏 NDJSON/JSONL） |
| 模型路由提示 | `preferAutoRoute: false`（尊重用户显式选择的实时模型） |
| 上游默认状态 | **默认关闭**（需构建期显式启用） |

## 消费的平台底座能力

| 能力编号 | 复用的平台基础设施 |
| :--- | :--- |
| `CAP-01` | 官方可选插件包注册机制（[catalog.ts](../packs/catalog.ts)）与集中 fail-closed 权限解析（[pluginAuthorization.ts](../../lib/workspace/pluginAuthorization.ts)） |
| `CAP-02` | 作用域隔离的 `StudioPluginHost`（`host.view` 会话/交付视图与 `host.actions.prefillComposer`），支持单张卡片定点回填改稿 |
| `CAP-04` | 增量结构化流解析器（[structuredStream.ts](../../lib/workspace/structuredStream.ts)）、通用 CoW 归约器与单次遍历 `computeStructuredDocumentScopeKey`（[structuredDocumentReducer.ts](../../lib/workspace/structuredDocumentReducer.ts)）、有界 `veronica-followup` 清洗（[followups.ts](../../lib/workspace/followups.ts)）与多会话/分支隔离存储（[liveArtifacts.ts](../../lib/workspace/liveArtifacts.ts)） |
| `CAP-05` | 共享画布外壳（[LiveCanvasShell.tsx](../../components/workspace/LiveCanvasShell.tsx)）、实时源码与响应式分屏（[LiveCodeStreamPane.tsx](../../components/workspace/LiveCodeStreamPane.tsx)、[LiveStudioSplitPane.tsx](../../components/workspace/LiveStudioSplitPane.tsx)、[liveJsonlView.ts](../../lib/workspace/liveJsonlView.ts)）、异步导出代次守卫（[useStudioTransientState.ts](../../components/workspace/useStudioTransientState.ts)）、共享 Unicode/中文 SVG 排版（[svgTextLayout.ts](../../lib/workspace/svgTextLayout.ts)）、不可放宽静态 SVG 栅格化与 Store ZIP（[staticSvgPolicy.ts](../../lib/workspace/staticSvgPolicy.ts)、[svgRasterize.browser.ts](../../lib/workspace/svgRasterize.browser.ts)、[storeZip.ts](../../lib/workspace/storeZip.ts)）、本地离线二维码交接弹窗（[LocalQrHandoffModal.tsx](../../components/workspace/LocalQrHandoffModal.tsx)、[qrSvg.ts](../../lib/workspace/qrSvg.ts)）、无脚本安全守卫（[compilerOutputGuard.ts](../../lib/workspace/compilerOutputGuard.ts)）与剪贴板/安全下载工具（[htmlCompileUtils.ts](../../lib/workspace/htmlCompileUtils.ts)） |
| `CAP-14` | 仅当调用方显式传入与当前会话已确认交付物匹配的 `boundDeliveryRevisionIds` 时，才调用受治理服务端 ZIP 接口（`POST /api/tenant/agent/sessions/{sid}/artifacts/bundle.zip`；绝不通过文件名字串猜测归属，受控拒绝绝不静默降级为本地下载）；未绑定时直接打包本地校验 `1080×1440` PNG + 文案 ZIP |

## 启用方式与权限治理

1. **构建期按需启用**：上游默认不注册该插件包；在构建或启动 `apps/web` 时设置 `VITE_VERONICA_PLUGIN_PACKS=xiaohongshu-note`（或同时启用多个官方包：`VITE_VERONICA_PLUGIN_PACKS=wechat-article,xiaohongshu-note`；兼容旧变量 `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS`）。未知或非法包名严格 fail-closed 抛错。
2. **运行期权限判定**（见 [pluginAuthorization.ts](../../lib/workspace/pluginAuthorization.ts)）：
   - 当 `capabilityUiPolicy` 处于加载中、错误或结构非法状态时，技能、面板、渲染器与结构化流一律 fail-closed 隐藏。
   - 当 `capabilityUiPolicy.enforced === true` 时：技能 `skill.xiaohongshu.note` 须同时命中 `allowed_ui_skills` 与 `allowed_ui_extensions`；右栏面板 `xiaohongshu.live-studio` 须命中 `allowed_ui_extensions` 且在启用 RBAC 时具备 `agent:grant:read`；制品渲染器与结构化流语言须命中 `allowed_ui_extensions`。
   - 当 `capabilityUiPolicy.enforced === false` 时：技能、渲染器与结构化流开放，右栏面板在启用 RBAC 时仍受 `agent:grant:read` 校验。

## 目录与模块说明

| 文件 | 职责 |
| :--- | :--- |
| [plugin.tsx](plugin.tsx) | `StudioPlugin` 装配入口，注册 `/xhs` 技能、`xiaohongshu.live-studio` 面板、`xiaohongshu.note-renderer` 与消息内摘要卡片 |
| [noteSchema.ts](noteSchema.ts) | 封闭笔记 AST Schema（`XIAOHONGSHU_LIMITS`）、4 套视觉主题、7 类卡片结构、Unicode 字素计数、话题归一化与纯文本粘贴格式化 |
| [reducer.ts](reducer.ts) | 基于 `reduceStructuredDocumentSnapshots`（`CAP-04`）的薄适配层、单次遍历 `computeXiaohongshuNoteScopeKey` 与计数偏差完整重放校准提示（`buildXiaohongshuReconcileCommitPrompt`） |
| [svgCardExporter.ts](svgCardExporter.ts) | 确定性无脚本 3:4（`900x1200`）独立 SVG 导出引擎（复用 `CAP-05` `svgTextLayout.ts` 避头尾换行）、确定性扁平文件名、`1080×1440` PNG 导出规格与离线图文卡片包构建器 |
| [cardRenderer.tsx](cardRenderer.tsx) | 3:4 竖版卡片 React 实时视图（`XiaohongshuCardLiveView`），完整覆盖 7 类卡片与 4 套主题，并重导出独立 SVG 工具 |
| [validator.ts](validator.ts) | 小红书平台规范校验器（标题 `<= 20` 字、正文 `<= 1000` 字、`1..18` 张卡片、`<= 10` 个话题、禁用 `<script>`/裸 HTML 拦截）与 `CAP-05` 无脚本导出门禁 |
| [XiaohongshuNoteStudio.tsx](XiaohongshuNoteStudio.tsx) | 实时流式工作室：高保真手机 App（`375px`）与 PC 网页双栏布局、卡片缩略图条、共享 `LiveStudioSplitPane` / `LiveCodeStreamPane`、深浅色切换、`1080×1440` 单页 PNG 与全套 PNG+文案本地 ZIP 导出（带异步导出代次守卫）、SVG/离线包导出与 `LocalQrHandoffModal` 手机扫码交接 |
| [xiaohongshu-plugin.test.ts](../../tests/xiaohongshu-plugin.test.ts) | 插件包选择、流分块不变性、CoW 多轮局部修改、7 类卡片 SVG 安全校验、规范边界与本地二维码交接回归测试 |

## 声明式流协议（`xiaohongshu-note`）

模型通过 ```` ```xiaohongshu-note ```` 围栏输出 NDJSON 增量操作流（禁止输出裸 HTML/CSS/SVG/JS）：

- **生命周期操作**：`begin`（`schema: 1`、`noteId`、`baseRevision`、`theme`）、`meta`（`title`、`body`、`hashtags`、`author`、`location`、`publishDate`）、`insert`、`replace`、`appendText`、`remove`、`move` 与终结 `commit`（`expectedBlocks`）。
- **支持的 7 类 3:4 卡片**：`cover_poster`（封面海报）、`list_card`（清单卡片）、`comparison_card`（对比卡片）、`quote_card`（金句卡片）、`steps_card`（步骤卡片）、`stat_card`（数据卡片）、`checklist_card`（核对清单）。
- **内置 4 套视觉主题**：`cream-editorial`（奶油杂志）、`red-magazine`（小红书红刊）、`minimal-clean`（极简清冷）、`dark-aesthetic`（暗调氛围）。

## 合规与安全不变量

- **真实小红书平台限制**：校验标题 `<= 20` 字、正文 `<= 1000` 字、`1..18` 张 3:4 卡片与 `<= 10` 个合规 `#话题标签`（含去重与非法字符检查）。
- **无脚本与裸 HTML fail-closed**：全面拦截元信息、话题标签及卡片字段中的 `<script>`、`on*` 事件、`javascript:` URI 与裸 HTML 标签；每张导出 SVG 及离线包均通过 `CAP-05` `verifyCompiledScriptlessHtml` 校验。
- **诚实的本地二维码与 ZIP 交接**：100% 通过 `qrSvg.ts` 与 `LocalQrHandoffModal` 本地生成离线二维码（零第三方二维码 API，绝不伪造外链），自动识别本地/私网地址并提示使用 `CAP-14` ZIP 降级下载。
- **仅已提交版本允许导出与 `1080×1440` PNG/ZIP**：单页 PNG/SVG、本地校验全套 PNG+文案 ZIP 与离线网页包均严格要求无冲突 `committed` 状态、安全门禁通过以及有效单调异步导出代次（文档谱系/revision/主题/导出资格变更、`A → B → A` 往返或卸载时自动取消旧任务）；受治理 `CAP-14` 服务端 ZIP 仅在显式提供 `boundDeliveryRevisionIds` 时发起，鉴权或策略拒绝绝不静默切换本地下载。

## 本地验证命令与诚实边界

在 `apps/web/` 目录下运行默认关闭与启用插件包双模式回归与构建：

```bash
VERONICA_ASSERT_EMPTY_EXTENSION_STUBS=1 pnpm test
pnpm typecheck
VITE_VERONICA_PLUGIN_PACKS= pnpm build
VERONICA_ASSERT_EMPTY_EXTENSION_STUBS=1 VITE_VERONICA_PLUGIN_PACKS=wechat-article,xiaohongshu-note pnpm test
VITE_VERONICA_PLUGIN_PACKS=wechat-article,xiaohongshu-note pnpm build
```

在仓库根目录运行平台底座与插件文档同步门禁：

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest tests.integration.test_platform_foundation_sync
```

**验证边界**：自动化测试覆盖插件包解析、流分块不变性、CoW 多轮局部修改与带摘要校验的计数校准、7 类卡片无脚本 SVG 渲染、纯 TS Store ZIP 跨语言解包（Node + Python `zipfile`）、SVG 栅格化生命周期/超时/中止清理模拟测试、合规边界与双模式构建；真实浏览器 `<canvas>` PNG 渲染、真机小红书客户端导入后的最终观感仍需发布前人工确认。

## 相关文档

- [Veronica 平台扩展底座能力台账](../../../../docs/PLATFORM_EXTENSION_FOUNDATION.zh-CN.md)
- [扩展开发 SDK 指南](../../../../docs/EXTENSION_SDK_GUIDE.zh-CN.md)
- [官方可选插件包目录](../packs/README.zh-CN.md)
- [平台底座需求准入与协同协议](../../../../docs/PLATFORM_REQUIREMENT_INTAKE.zh-CN.md)
