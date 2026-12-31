<p align="right"><a href="README.md"><strong>English</strong></a> · <a href="README.zh-CN.md">简体中文</a></p>

# WeChat Interactive Article Studio (`wechat-article`)

Official optional Veronica Web Studio plugin pack for composing, previewing, validating, and exporting WeChat Official Account ("服务号" / "订阅号") interactive articles.

This plugin is designed as a **thin vertical domain shell** strictly outside `corePlugins` and `src/veronica/`. All generic streaming, copy-on-write state reduction, isolated scriptless preview framing, offline QR matrix encoding, host navigation/prefill, and authorization checks are consumed from the Veronica platform extension foundation ([PLATFORM_EXTENSION_FOUNDATION.md](../../../../docs/PLATFORM_EXTENSION_FOUNDATION.md)).

## Quick Reference

| Property | Value |
| :--- | :--- |
| Official Pack ID | `wechat-article` ([selection.ts](../packs/selection.ts), [catalog.ts](../packs/catalog.ts)) |
| Plugin ID | `plugin.wechat-article` ([plugin.tsx](plugin.tsx)) |
| Workspace Skill / Slash Command | `skill.wechat.article` (`/wechat`, respects selected model via `preferAutoRoute: false`) |
| Right-Rail Inspector Panel | `wechat.live-studio` (`permission: "agent:grant:read"`, `keepAlive: true`) |
| Artifact Renderer | `wechat.article-renderer` |
| Structured Stream Language | `wechat-article` (fenced NDJSON/JSONL) |
| Default Upstream State | **Default-off** (opt-in at build time) |

## Platform Capabilities Consumed

| CAP ID | Platform Primitive Used |
| :--- | :--- |
| `CAP-01` | Opt-in official plugin pack registry ([catalog.ts](../packs/catalog.ts)) and centralized fail-closed UI authorization ([pluginAuthorization.ts](../../lib/workspace/pluginAuthorization.ts)) |
| `CAP-02` | Read-only `StudioPluginHost` (`host.view` session/branch scope + `host.actions.prefillComposer`) for block-level revision prompts |
| `CAP-04` | Incremental structured stream parsing ([structuredStream.ts](../../lib/workspace/structuredStream.ts)), generic CoW op-log reducer & single-pass `computeStructuredDocumentScopeKey` ([structuredDocumentReducer.ts](../../lib/workspace/structuredDocumentReducer.ts)), bounded `veronica-followup` stripping ([followups.ts](../../lib/workspace/followups.ts)), and scoped live artifact isolation ([liveArtifacts.ts](../../lib/workspace/liveArtifacts.ts)) |
| `CAP-05` | Compiler-scoped scriptless HTML/SVG preview frame ([CompilerOnlyScriptlessFrame.tsx](../../components/workspace/CompilerOnlyScriptlessFrame.tsx)), `CompilerOutputPolicy.validateElement` hook, `LiveCanvasShell`, `LiveCodeStreamPane`, `LiveStudioSplitPane`, `useStudioTransientState`, shared Unicode/CJK SVG typography ([svgTextLayout.ts](../../lib/workspace/svgTextLayout.ts)), live JSONL projector ([liveJsonlView.ts](../../lib/workspace/liveJsonlView.ts)), offline `encodeQrMatrix` ([qrSvg.ts](../../lib/workspace/qrSvg.ts)), and dual-MIME clipboard / safe HTML download utilities |

## Authentic WeChat Layouts & Live Streaming Modes

The studio canvas supports instant switching across viewports, Light/Dark WeChat simulation, and 5 authoring modes:

- **Mobile Layout (`手机`, 375px)**: authentic iOS/Android WeChat in-app browser chrome with top status bar, `<` / `···` article header bar, `22px` bold title (`line-height: 1.4`), `原创` pill, `#576b95` (dark `#7d90a9`) official account link, publish date & IP region, `16px`/`17px` body typography (`#191919` light / `#d6d6d6` dark on `#191919` canvas), and bottom `阅读 10万+` + preview interaction bar (`赞 / 分享 / 收藏 / 在看`).
- **PC Layout (`PC`, 677px `mp.weixin.qq.com`)**: authentic `#f5f5f5` (light) / `#111111` (dark) outer page canvas, centered `677px` white (`#ffffff` / `#191919`) article sheet (`32px 40px` padding, hairline border), authentic `mp.weixin.qq.com` meta header and bottom read/like bar, plus a responsive right-side floating "微信扫一扫关注该公众号" preview widget rendered locally with `CAP-05` `encodeQrMatrix` (zero external URLs or images).
- **Five Studio Modes (`实时互动 / SVG互动核验 / 静态粘贴版 / 实时源码 / 分屏施工`)**:
  - `实时互动` (`Live`): authentic Mobile/PC React preview with SMIL-aligned one-way reveal semantics, smooth block entrance motion during streaming, live `0 / 20,000` character budget bar, and per-block composer edit prefill.
  - `SVG互动核验` (`SVG Check`): Compiler-scoped scriptless sandboxed iframe verifying compiled SVG SMIL under `WECHAT_TRACK2_POLICY`.
  - `静态粘贴版` (`Static`): lossless static degradation preview matching `staticHtml`.
  - `实时源码` (`Source`): live sticky-scrolling code inspector with `JSONL 实时流` / `编译 HTML` switcher and live `0 / 20,000` budget meter.
  - `分屏施工` (`Split`): side-by-side (or stacked on narrow panes) live JSONL/compiled HTML stream paired with the real-time growing authentic Mobile/PC WeChat article.

## Enabling & Governance

Official optional plugin packs are **disabled by default** in upstream Veronica builds.

1. **Build-time opt-in**: set `VITE_VERONICA_PLUGIN_PACKS=wechat-article` (legacy `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS` fallback also supported) when building or starting `apps/web`. Unknown or malformed pack tokens fail closed at build/startup time.
2. **Runtime authorization** ([pluginAuthorization.ts](../../lib/workspace/pluginAuthorization.ts)):
   - While `capabilityUiPolicy` is loading, errored, or structurally invalid, all skills, panels, renderers, and structured streams fail closed.
   - When `capabilityUiPolicy.enforced === true`: skill `skill.wechat.article` requires both `allowed_ui_skills` and `allowed_ui_extensions` (because the owning plugin declares structured streams and a panel); panel `wechat.live-studio` requires `allowed_ui_extensions` plus RBAC `agent:grant:read` (when RBAC is enabled); artifact renderer and structured stream language require `allowed_ui_extensions`.
   - When `capabilityUiPolicy.enforced === false`: skills, renderers, and structured streams are enabled, while panel `wechat.live-studio` remains gated by RBAC `agent:grant:read` when RBAC is enabled.

## Directory Layout

| File | Responsibility |
| :--- | :--- |
| [plugin.tsx](plugin.tsx) | `StudioPlugin` definition wiring `/wechat` skill, `wechat.live-studio` panel, `wechat.article-renderer`, and chat summary card |
| [skillConfig.ts](skillConfig.ts) | Upgraded `WECHAT_OUTPUT_HINT` (zero `<script>`/`on*`/CDN, 6–10 high-craft blocks targeting 8,000–15,000 compiled chars, partial-turn continuation rules) and `WECHAT_SKILL_ROUTING_HINT` (`preferAutoRoute: false`) |
| [articleSchema.ts](articleSchema.ts) | Closed AST schema (`WECHAT_LIMITS`), 4 visual themes, strict numeric/quiz parsing, and shared chart bar metrics |
| [reducer.ts](reducer.ts) | Thin adapter over `reduceStructuredDocumentSnapshots` (`CAP-04`), single-pass `computeWeChatArticleScopeKey`, and full-replay `buildWeChatReconcileCommitPrompt` for count mismatches |
| [svgTextLayout.ts](svgTextLayout.ts) | Compatibility re-export of Veronica's shared `CAP-05` Unicode/CJK SVG typography engine ([svgTextLayout.ts](../../lib/workspace/svgTextLayout.ts)) |
| [compiler.ts](compiler.ts) | Deterministic HTML + SVG/SMIL compiler, WCAG AA dark/light chart styling, lossless static degradation for oversized interactive blocks, and clipboard `text/plain` Markdown neutralization |
| [validator.ts](validator.ts) | Domain static compliance validator (WeChat `#1.3 line-height`, SMIL safety, lone-surrogate checks, gradient-text tag-stack checks) and compiler-scoped scriptless export gates (`interactive_rich_copy`, `static_copy`, `interactive_copy`, `download_html`) |
| [previewChromeModel.ts](previewChromeModel.ts) | Pure-TypeScript Mobile/PC authentic chrome color tokens, publish/IP metadata formatter, live `0 / 20,000` budget meter, offline QR payload helper, and `projectActiveJsonlSource` adapter |
| [WeChatArticleChrome.tsx](WeChatArticleChrome.tsx) | Pixel-faithful Mobile (375px) & PC (677px) WeChat article frames, local SVG QR preview widget, live budget strip, block entrance motion, and thin `LiveCodeStreamPane` wrapper |
| [WeChatArticleStudio.tsx](WeChatArticleStudio.tsx) | Live studio canvas integrating authentic Mobile/PC layouts, Light/Dark simulator, 5 preview/split/source modes (`LiveStudioSplitPane`), primary dual-MIME interactive copy, full-replay calibration prompt, and per-block composer prefill |
| [WeChatSmilPreview.tsx](WeChatSmilPreview.tsx) | Sandboxed compiler-scoped scriptless SMIL preview wrapping `CompilerOnlyScriptlessFrame` with `WECHAT_TRACK2_POLICY` |
| [wechat-live-studio.test.ts](../../tests/wechat-live-studio.test.ts) | Core regression suite covering layout, Unicode, chart/quiz integrity, AA contrast, export gates, and scope-key lineage isolation |
| [wechat-plugin.test.ts](../../tests/wechat-plugin.test.ts) | Unit tests covering authentic Mobile/PC chrome models, live JSONL/budget projection, prompt/routing rules, continuation flow, and scriptless hygiene |

## Declarative Stream Protocol (`wechat-article`)

Models emit fenced ```` ```wechat-article ```` NDJSON lines (never raw HTML, CSS, SVG, `<script>`, or `on*` handlers):

- **Lifecycle ops**: `begin` (`schema: 1`, `articleId`, `baseRevision`, `theme`), `meta` (`title`, `author`, `digest`, `issueLabel`), `insert`, `replace`, `appendText`, `remove`, `move`, and terminal `commit` (`expectedBlocks`).
- **Recommended single-turn budget**: 6–10 crisp blocks targeting 8,000–15,000 compiled HTML characters (safely below WeChat's 20,000-character draft limit).
- **Block types (13)**: `hero`, `heading`, `paragraph`, `callout`, `stat_grid`, `svg_chart`, `flip_card`, `expand_drawer`, `quiz_card`, `swipe_deck`, `timeline`, `divider`, `cta`.
- **Themes (4)**: `editorial-indigo`, `minimal-paper`, `tech-obsidian`, `warm-magazine`.

## WeChat Compliance & Safety Invariants

- **No `#1.3 line-height` hazards**: avoids `line-height:0` wrappers around `<svg>` or `<br/>` elements; validated by `spec.1.3.line_height`.
- **Verified linear SMIL baseline**: click-triggered blocks emit dual `begin="touchstart; click"` opacity animations paired with `<set attributeName="visibility" to="hidden" begin="touchstart+<dur>; click+<dur>" fill="freeze"/>` (`0.45s` for `flip_card`, `0.4s` for `expand_drawer`, `0.3s` for `quiz_card`), preserving interactive reveals across paste and WeChat draft save.
- **No false Markdown paste banners**: line-start Markdown syntax (`- `, `---`, `# `, `1. `, fences) is neutralized only in clipboard `text/plain`, leaving `text/html` prose verbatim.
- **Lossless static fallback**: oversized `flip_card`, `expand_drawer`, `quiz_card`, and `svg_chart` blocks degrade automatically into static HTML cards without dropping titles, prompts, bodies, or substantive custom multi-line hints.
- **Committed-only fail-closed export**: all copy and HTML download actions require a conflict-free `committed` state plus compiler-scoped scriptless structural/DOM and Unicode well-formedness verification; dual-MIME rich-text clipboard copy (`interactive_rich_copy` and `static_copy`) additionally requires `ClipboardItem` + `navigator.clipboard.write` support (plain HTML source copy and `.html` file download do not depend on `ClipboardItem`).

## Verification & Honest Boundaries

Run the automated test and dual-mode build checks from `apps/web/`:

```bash
VERONICA_ASSERT_EMPTY_EXTENSION_STUBS=1 pnpm test
pnpm typecheck
VITE_VERONICA_PLUGIN_PACKS= pnpm build
VERONICA_ASSERT_EMPTY_EXTENSION_STUBS=1 VITE_VERONICA_PLUGIN_PACKS=wechat-article pnpm test
VITE_VERONICA_PLUGIN_PACKS=wechat-article pnpm build
```

Run the repository governance and README sync gate from the repository root:

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest tests.integration.test_platform_foundation_sync
```

**Verification boundary**: automated suites verify schema integrity, Mobile/PC preview chrome models, prompt/routing contracts, Unicode/typography layout, contrast math, compiler-scoped scriptless structural/DOM gates, scope isolation, and dual-mode builds. Final visual rendering and touch/click behavior inside WeChat MP Editor and iOS/Android WeChat clients remain operator QA checks after publishing layout changes.

## Related Documentation

- [Veronica Platform Extension Foundation](../../../../docs/PLATFORM_EXTENSION_FOUNDATION.md)
- [Extension SDK Guide](../../../../docs/EXTENSION_SDK_GUIDE.md)
- [Platform Requirement Intake](../../../../docs/PLATFORM_REQUIREMENT_INTAKE.md)
