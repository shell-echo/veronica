<p align="right"><a href="README.md">English</a> · <a href="README.zh-CN.md"><strong>简体中文</strong></a></p>

# 微信公众号互动推文工作室插件包（`wechat-article`）

Veronica Web Studio 官方可选垂直插件包，用于实时流式创作、高保真公众号排版预览、合规体检与一键复制导出微信公众号（服务号/订阅号）互动图文。

本插件严格遵循**薄领域插件原则**，独立位于 `corePlugins` 与 `src/veronica/` 之外；所有通用流解析、CoW 状态归约、无脚本安全预览帧、本地矢量二维码编码、只读宿主联动与集中权限门禁均直接消费 Veronica 平台扩展底座（见 [PLATFORM_EXTENSION_FOUNDATION.zh-CN.md](../../../../docs/PLATFORM_EXTENSION_FOUNDATION.zh-CN.md)）。

## 基本信息

| 属性 | 取值 |
| :--- | :--- |
| 官方可选包 ID | `wechat-article`（[selection.ts](../packs/selection.ts)、[catalog.ts](../packs/catalog.ts)） |
| 插件 ID | `plugin.wechat-article`（[plugin.tsx](plugin.tsx)） |
| 工作台技能 / 斜杠指令 | `skill.wechat.article`（`/wechat`，`preferAutoRoute: false` 尊重用户当前选定模型） |
| 右侧工作区面板 | `wechat.live-studio`（`permission: "agent:grant:read"`，`keepAlive: true`） |
| 制品渲染器 | `wechat.article-renderer` |
| 结构化流语言标识 | `wechat-article`（围栏 NDJSON/JSONL） |
| 上游默认状态 | **默认关闭**（需构建期显式启用） |

## 消费的平台底座能力

| 能力编号 | 复用的平台基础设施 |
| :--- | :--- |
| `CAP-01` | 官方可选插件包注册机制（[catalog.ts](../packs/catalog.ts)）与集中 fail-closed 权限解析（[pluginAuthorization.ts](../../lib/workspace/pluginAuthorization.ts)） |
| `CAP-02` | 只读 `StudioPluginHost`（`host.view` 会话/分支作用域与 `host.actions.prefillComposer`），支持模块级一键填入改稿提示 |
| `CAP-04` | 增量结构化流解析器（[structuredStream.ts](../../lib/workspace/structuredStream.ts)）、通用 CoW 归约器与单次遍历 `computeStructuredDocumentScopeKey`（[structuredDocumentReducer.ts](../../lib/workspace/structuredDocumentReducer.ts)）、有界 `veronica-followup` 清洗（[followups.ts](../../lib/workspace/followups.ts)）与多会话/分支隔离存储（[liveArtifacts.ts](../../lib/workspace/liveArtifacts.ts)） |
| `CAP-05` | 编译器级无脚本 HTML/SVG 安全预览帧（[CompilerOnlyScriptlessFrame.tsx](../../components/workspace/CompilerOnlyScriptlessFrame.tsx)）、`CompilerOutputPolicy.validateElement` 单调校验钩子、`LiveCanvasShell`、`LiveCodeStreamPane`、`LiveStudioSplitPane`、`useStudioTransientState`、共享 Unicode/中文 SVG 排版引擎（[svgTextLayout.ts](../../lib/workspace/svgTextLayout.ts)）、实时 JSONL 投影器（[liveJsonlView.ts](../../lib/workspace/liveJsonlView.ts)）、离线 `encodeQrMatrix`（[qrSvg.ts](../../lib/workspace/qrSvg.ts)）与双 MIME 剪贴板/安全 HTML 下载工具 |

## 仿真公众号手机/PC 布局与实时流式施工模式

画布支持一键切换 **手机 / PC** 视口、**浅色 / 微信暗黑模式** 以及 5 种工作模式：

- **手机预览（`手机`，375px 微信内置浏览器）**：还原顶部状态栏、`<` 返回 / `···` 更多标题栏、`22px` 粗体标题（`line-height: 1.4`）、`原创` 胶囊标签、微信蓝 `#576b95`（暗黑 `#7d90a9`）公众号名、发文日期与 IP 属地（如 `2026年12月30日 · 上海`）、`16px`/`17px` 正文字号（浅色 `#191919` / 暗黑 `#d6d6d6` 配 `#191919` 画布），以及底部 `修改于...`、`阅读 10万+` 与 `赞 / 分享 / 收藏 / 在看` 预览交互栏。
- **PC 预览（`PC`，677px `mp.weixin.qq.com` 网页排版）**：还原 `#f5f5f5`（浅色）/ `#111111`（暗黑）外层页面画布、居中 `677px` 白底（`#ffffff` / `#191919`）正文卡片（`32px 40px` 内边距与细描边阴影）、`mp.weixin.qq.com` 标题元信息区与底部阅读互动栏，并在宽度充足时在右侧展示「微信扫一扫关注该公众号」悬浮示意卡片（通过 `CAP-05` `encodeQrMatrix` 100% 本地矢量 SVG 生成，零外部 URL/图片）。
- **五种画布模式（`实时互动 / SVG互动核验 / 静态粘贴版 / 实时源码 / 分屏施工`）**：
  - `实时互动`：仿真手机/PC 实时预览，流式生成时带柔和模块入场动效与 `0 / 20,000` 实时字符预算进度条，提交后支持模块级定点改稿回填。
  - `SVG互动核验`：在编译器级无脚本沙箱 iframe 内验证编译后 SVG SMIL 动画。
  - `静态粘贴版`：展示与 `staticHtml` 一致的无损静态降级排版。
  - `实时源码`：支持在 `JSONL 实时流` 与 `编译 HTML` 间切换，内置吸底自动跟随与实时 `0 / 20,000` 字符预算条。
  - `分屏施工`：左侧（窄屏顶部）实时滚动展示 JSONL / 编译 HTML 源码施工，右侧（窄屏底部）同步生长仿真公众号手机/PC 推文。

## 启用方式与权限治理

1. **构建期按需启用**：上游默认不注册该插件包；在构建或启动 `apps/web` 时设置 `VITE_VERONICA_PLUGIN_PACKS=wechat-article`（兼容旧变量 `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS`）即可启用。未知或非法包名在解析阶段严格 fail-closed 抛错。
2. **运行期权限判定**（见 [pluginAuthorization.ts](../../lib/workspace/pluginAuthorization.ts)）：
   - 当 `capabilityUiPolicy` 处于加载中、错误或结构非法状态时，技能、面板、渲染器与结构化流一律 fail-closed 隐藏。
   - 当 `capabilityUiPolicy.enforced === true` 时：技能 `skill.wechat.article` 须同时命中 `allowed_ui_skills` 与所属插件 `allowed_ui_extensions`；右栏面板 `wechat.live-studio` 须命中 `allowed_ui_extensions` 且在启用 RBAC 时具备 `agent:grant:read`；制品渲染器与结构化流语言须命中 `allowed_ui_extensions`。
   - 当 `capabilityUiPolicy.enforced === false` 时：技能、渲染器与结构化流开放，右栏面板 `wechat.live-studio` 在启用 RBAC 时仍受 `agent:grant:read` 校验。

## 目录与模块说明

| 文件 | 职责 |
| :--- | :--- |
| [plugin.tsx](plugin.tsx) | `StudioPlugin` 装配入口，注册 `/wechat` 技能、`wechat.live-studio` 面板、`wechat.article-renderer` 与消息内摘要卡片 |
| [skillConfig.ts](skillConfig.ts) | 升级后的 `WECHAT_OUTPUT_HINT`（零 `<script>`/`on*`/外链 CSS/CDN、6–10 个高质感模块控体量在 8,000–15,000 字符内、断点续写协议）与 `WECHAT_SKILL_ROUTING_HINT`（`preferAutoRoute: false`） |
| [articleSchema.ts](articleSchema.ts) | 封闭推文 AST Schema（`WECHAT_LIMITS`）、4 套视觉主题、图表/问答严格数据校验与共享条形比例计算 |
| [reducer.ts](reducer.ts) | 基于 `reduceStructuredDocumentSnapshots` 的薄适配层、单次遍历 `computeWeChatArticleScopeKey` 与计数偏差完整重放校准提示（`buildWeChatReconcileCommitPrompt`） |
| [svgTextLayout.ts](svgTextLayout.ts) | 兼容重导出 Veronica 共享 `CAP-05` Unicode/中文 SVG 排版引擎（[svgTextLayout.ts](../../lib/workspace/svgTextLayout.ts)） |
| [compiler.ts](compiler.ts) | 确定性 HTML + SVG/SMIL 编译器、WCAG AA 深浅色图表样式、超长互动模块无损静态降级与剪贴板纯文本 Markdown 触发净化 |
| [validator.ts](validator.ts) | 微信规范静态校验器（`#1.3 line-height`、SMIL 安全、孤立代理对检测、渐变容器标签栈检测）与编译器级无脚本全链路导出门禁 |
| [previewChromeModel.ts](previewChromeModel.ts) | 纯 TypeScript 仿真手机/PC 配色与尺寸契约、日期与 IP 属地格式化、实时 `0 / 20,000` 字符预算计算、离线二维码负载与 `projectActiveJsonlSource` 适配 |
| [WeChatArticleChrome.tsx](WeChatArticleChrome.tsx) | 高保真手机（375px）与 PC（677px）公众号壳组件、本地矢量二维码悬浮卡片、实时预算条、模块入场动效与薄 `LiveCodeStreamPane` 适配 |
| [WeChatArticleStudio.tsx](WeChatArticleStudio.tsx) | 实时互动预览工作室（仿真手机/PC 切换、浅/暗模式模拟、五种预览与 `LiveStudioSplitPane` 分屏施工模式、主按钮「复制互动富文本」、校准请求回填与模块级改稿回填） |
| [WeChatSmilPreview.tsx](WeChatSmilPreview.tsx) | 基于 `CompilerOnlyScriptlessFrame` 与 `WECHAT_TRACK2_POLICY` 的 SMIL 隔离预览帧 |
| [wechat-live-studio.test.ts](../../tests/wechat-live-studio.test.ts) | 排版、Unicode、问答/图表、对比度、导出门禁与文章作用域隔离专项回归测试 |
| [wechat-plugin.test.ts](../../tests/wechat-plugin.test.ts) | 仿真手机/PC 布局模型、实时源码与预算进度条、技能提示词与路由策略、续写闭环与无脚本安全单测 |

## 声明式流协议（`wechat-article`）

模型通过 ```` ```wechat-article ```` 围栏输出 NDJSON 增量操作流（禁止输出裸 HTML/CSS/SVG、`<script>` 或 `on*` 事件处理器）：

- **生命周期操作**：`begin`（`schema: 1`、`articleId`、`baseRevision`、`theme`）、`meta`（`title`、`author`、`digest`、`issueLabel`）、`insert`、`replace`、`appendText`、`remove`、`move` 与终结 `commit`（`expectedBlocks`）。
- **推荐单轮体量**：6–10 个高质感模块，使编译后 HTML 稳定控制在 8,000–15,000 字符（安全低于 20,000 字符草稿箱红线）。
- **支持的 13 类内容模块**：`hero`、`heading`、`paragraph`、`callout`、`stat_grid`、`svg_chart`、`flip_card`、`expand_drawer`、`quiz_card`、`swipe_deck`、`timeline`、`divider`、`cta`。
- **内置 4 套主题**：`editorial-indigo`（编辑部靛蓝）、`minimal-paper`（极简白纸）、`tech-obsidian`（科技极客）、`warm-magazine`（人文暖刊）。

## 微信公众平台合规与安全不变量

- **杜绝 `#1.3 line-height` 异常**：不在 `<svg>` 或 `<br/>` 外层使用 `line-height:0` 包裹，并由 `spec.1.3.line_height` 规则兜底拦截。
- **经实测验证的线性 SMIL 基线**：点击交互模块输出双触发 `begin="touchstart; click"` 透明度动画并配合 `<set attributeName="visibility" to="hidden" begin="touchstart+<dur>; click+<dur>" fill="freeze"/>`（`flip_card` 为 `0.45s`、`expand_drawer` 为 `0.4s`、`quiz_card` 为 `0.3s`），确保粘贴到新版公众号后台并保存草稿后保留真实点击翻卡/展开交互。
- **消除“检测到 markdown 语法”误报**：仅在剪贴板 `text/plain` 层净化行首 Markdown 触发符（`- `、`---`、`# `、`1. `、代码围栏），`text/html` 正文内容 100% 原样保留。
- **超长互动模块无损降级**：超出 SVG 视口承载上限的 `flip_card`、`expand_drawer`、`quiz_card`、`svg_chart` 自动降级为静态 HTML 卡片，完整保留标题、正文与实质性多行自定义提示。
- **仅已提交状态允许导出**：所有复制与 HTML 下载动作均严格要求无冲突 `committed` 状态并通过编译器级无脚本结构/DOM 与 Unicode 完好性门禁；其中双 MIME 富文本复制（`interactive_rich_copy`、`static_copy`）额外检测 `ClipboardItem` 与 `navigator.clipboard.write` 能力（纯 HTML 源码复制与 `.html` 文件下载不依赖 `ClipboardItem`）。

## 本地验证命令与诚实边界

在 `apps/web/` 目录下运行默认关闭与启用插件包双模式回归与构建：

```bash
VERONICA_ASSERT_EMPTY_EXTENSION_STUBS=1 pnpm test
pnpm typecheck
VITE_VERONICA_PLUGIN_PACKS= pnpm build
VERONICA_ASSERT_EMPTY_EXTENSION_STUBS=1 VITE_VERONICA_PLUGIN_PACKS=wechat-article pnpm test
VITE_VERONICA_PLUGIN_PACKS=wechat-article pnpm build
```

在仓库根目录运行平台底座与插件文档同步门禁：

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest tests.integration.test_platform_foundation_sync
```

**验证边界**：自动化测试覆盖 Schema 完整性、手机/PC 仿真布局模型、技能提示词与路由契约、Unicode 与中文排版、对比度计算、编译器级无脚本结构/DOM 门禁、文章作用域隔离与双模式构建；涉及编译模板视觉调整时，仍需在公众号后台草稿箱及微信 iOS/Android 真机深浅色模式下做最终人工验收。

## 相关文档

- [Veronica 平台扩展底座能力台账](../../../../docs/PLATFORM_EXTENSION_FOUNDATION.zh-CN.md)
- [扩展开发 SDK 指南](../../../../docs/EXTENSION_SDK_GUIDE.zh-CN.md)
- [官方可选插件包目录](../packs/README.zh-CN.md)
- [平台底座需求准入与协同协议](../../../../docs/PLATFORM_REQUIREMENT_INTAKE.zh-CN.md)
