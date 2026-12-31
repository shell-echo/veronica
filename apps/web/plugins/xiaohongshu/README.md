<p align="right"><a href="README.md"><strong>English</strong></a> · <a href="README.zh-CN.md">简体中文</a></p>

# Xiaohongshu Interactive Note Studio (`xiaohongshu-note`)

Official optional Veronica Web Studio plugin pack for composing, previewing, validating, and exporting Xiaohongshu 3:4 carousel graphic notes with authentic **Mobile App (`375px`)** and **PC Web (`xiaohongshu.com` two-column modal)** previews.

This plugin is engineered as a **thin vertical domain shell** strictly outside `corePlugins` and `src/veronica/`. All generic structured streaming, copy-on-write state reduction, live canvas chrome, offline QR generation, scriptless HTML/SVG verification, host scoping, and governed ZIP handoff plumbing are consumed directly from Veronica's platform extension foundation ([PLATFORM_EXTENSION_FOUNDATION.md](../../../../docs/PLATFORM_EXTENSION_FOUNDATION.md)).

## Quick Reference

| Property | Value |
| :--- | :--- |
| Official Pack ID | `xiaohongshu-note` ([selection.ts](../packs/selection.ts), [catalog.ts](../packs/catalog.ts)) |
| Plugin ID | `plugin.xiaohongshu-note` ([plugin.tsx](plugin.tsx)) |
| Workspace Skill / Slash Command | `skill.xiaohongshu.note` (`/xhs`) |
| Right-Rail Inspector Panel | `xiaohongshu.live-studio` (`permission: "agent:grant:read"`, `keepAlive: true`) |
| Artifact Renderer | `xiaohongshu.note-renderer` |
| Structured Stream Language | `xiaohongshu-note` (fenced NDJSON/JSONL) |
| Model Routing Hint | `preferAutoRoute: false` (always respects explicitly chosen live model) |
| Default Upstream State | **Default-off** (opt-in at build time) |

## Platform Capabilities Consumed

| CAP ID | Platform Primitive Used |
| :--- | :--- |
| `CAP-01` | Opt-in official plugin pack registry ([catalog.ts](../packs/catalog.ts)) and centralized fail-closed UI authorization ([pluginAuthorization.ts](../../lib/workspace/pluginAuthorization.ts)) |
| `CAP-02` | Scope-fenced `StudioPluginHost` (`host.view` session/deliveries scope + `host.actions.prefillComposer`) for per-card revision prompts |
| `CAP-04` | Incremental structured stream parsing ([structuredStream.ts](../../lib/workspace/structuredStream.ts)), generic CoW op-log reducer & single-pass `computeStructuredDocumentScopeKey` ([structuredDocumentReducer.ts](../../lib/workspace/structuredDocumentReducer.ts)), bounded `veronica-followup` stripping ([followups.ts](../../lib/workspace/followups.ts)), and scoped live artifact isolation ([liveArtifacts.ts](../../lib/workspace/liveArtifacts.ts)) |
| `CAP-05` | Shared studio chrome ([LiveCanvasShell.tsx](../../components/workspace/LiveCanvasShell.tsx)), live JSONL & split workspace ([LiveCodeStreamPane.tsx](../../components/workspace/LiveCodeStreamPane.tsx), [LiveStudioSplitPane.tsx](../../components/workspace/LiveStudioSplitPane.tsx), [liveJsonlView.ts](../../lib/workspace/liveJsonlView.ts)), async export generation guard ([useStudioTransientState.ts](../../components/workspace/useStudioTransientState.ts)), shared Unicode/CJK SVG typography ([svgTextLayout.ts](../../lib/workspace/svgTextLayout.ts)), non-relaxable static SVG rasterizer & Store ZIP ([staticSvgPolicy.ts](../../lib/workspace/staticSvgPolicy.ts), [svgRasterize.browser.ts](../../lib/workspace/svgRasterize.browser.ts), [storeZip.ts](../../lib/workspace/storeZip.ts)), offline ISO/IEC 18004 QR modal ([LocalQrHandoffModal.tsx](../../components/workspace/LocalQrHandoffModal.tsx), [qrSvg.ts](../../lib/workspace/qrSvg.ts)), scriptless compiler guard ([compilerOutputGuard.ts](../../lib/workspace/compilerOutputGuard.ts)), and safe clipboard/download utilities ([htmlCompileUtils.ts](../../lib/workspace/htmlCompileUtils.ts)) |
| `CAP-14` | Optional governed server session ZIP bundle (`POST /api/tenant/agent/sessions/{sid}/artifacts/bundle.zip`) invoked **only** when a caller supplies explicit `boundDeliveryRevisionIds` matching verified session deliveries (never inferred via filename substrings, and never silently falling back on auth/policy denials); otherwise ZIP download builds a local validated `1080×1440` PNG + caption archive |

## Enabling & Governance

Official optional plugin packs are **disabled by default** in upstream Veronica builds.

1. **Build-time opt-in**: set `VITE_VERONICA_PLUGIN_PACKS=xiaohongshu-note` (or combine with `wechat-article`: `VITE_VERONICA_PLUGIN_PACKS=wechat-article,xiaohongshu-note`; legacy `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS` fallback also supported) when building or starting `apps/web`. Unknown or malformed pack tokens fail closed at startup/build time.
2. **Runtime authorization** ([pluginAuthorization.ts](../../lib/workspace/pluginAuthorization.ts)):
   - While `capabilityUiPolicy` is loading, errored, or malformed, all skills, panels, renderers, and structured streams fail closed.
   - When `capabilityUiPolicy.enforced === true`: skill `skill.xiaohongshu.note` requires both `allowed_ui_skills` and `allowed_ui_extensions`; panel `xiaohongshu.live-studio` requires `allowed_ui_extensions` plus RBAC `agent:grant:read` (when RBAC is enabled); artifact renderer and structured stream language require `allowed_ui_extensions`.
   - When `capabilityUiPolicy.enforced === false`: skills, renderers, and structured streams are visible, while panel `xiaohongshu.live-studio` remains gated by RBAC `agent:grant:read` when RBAC is enabled.

## Directory Layout

| File | Responsibility |
| :--- | :--- |
| [plugin.tsx](plugin.tsx) | `StudioPlugin` assembly wiring `/xhs` skill, `xiaohongshu.live-studio` panel, `xiaohongshu.note-renderer`, and inline chat summary card |
| [noteSchema.ts](noteSchema.ts) | Closed AST schema (`XIAOHONGSHU_LIMITS`), 4 editorial themes, 7 card types, Unicode grapheme character counter, hashtag normalization, and paste-ready plain-text formatter |
| [reducer.ts](reducer.ts) | Thin CoW adapter over `reduceStructuredDocumentSnapshots` (`CAP-04`), single-pass `computeXiaohongshuNoteScopeKey`, and full-replay `buildXiaohongshuReconcileCommitPrompt` for count mismatches |
| [svgCardExporter.ts](svgCardExporter.ts) | Pure zero-script deterministic 3:4 (`900x1200`) standalone SVG card exporter delegating text layout to `CAP-05` `svgTextLayout.ts`, deterministic slide filenames, `1080×1440` PNG export sizing, and offline HTML+SVG bundle builder |
| [cardRenderer.tsx](cardRenderer.tsx) | Crisp 3:4 React live card view (`XiaohongshuCardLiveView`) covering all 7 card types and 4 editorial themes, plus re-exports of standalone SVG helpers |
| [validator.ts](validator.ts) | Authentic Xiaohongshu compliance checker (`<= 20`-char title, `<= 1000`-char body, `1..18` cards, `<= 10` hashtags, banned `<script>`/raw HTML rejection) and `CAP-05` scriptless SVG export gate |
| [XiaohongshuNoteStudio.tsx](XiaohongshuNoteStudio.tsx) | Real-time streaming studio with authentic Mobile App (`375px`) and PC Web two-column layouts, thumbnail strip, shared `LiveStudioSplitPane` / `LiveCodeStreamPane`, Light/Dark toggle, `1080×1440` PNG single-slide & local validated PNG+Caption ZIP export (with async export generation guard), SVG/HTML downloads, and `LocalQrHandoffModal` mobile handoff |
| [xiaohongshu-plugin.test.ts](../../tests/xiaohongshu-plugin.test.ts) | Unit and adversarial test suite covering pack selection, chunk-invariant streaming, CoW reducer multi-turn patching, all 7 card SVGs, compliance boundaries, script rejection, and local QR handoff invariants |

## Declarative Stream Protocol (`xiaohongshu-note`)

Models emit fenced ```` ```xiaohongshu-note ```` NDJSON lines (never raw HTML, CSS, SVG, or JavaScript):

- **Lifecycle ops**: `begin` (`schema: 1`, `noteId`, `baseRevision`, `theme`), `meta` (`title`, `body`, `hashtags`, `author`, `location`, `publishDate`), `insert`, `replace`, `appendText`, `remove`, `move`, and terminal `commit` (`expectedBlocks`).
- **Card types (7)**: `cover_poster`, `list_card`, `comparison_card`, `quote_card`, `steps_card`, `stat_card`, `checklist_card`.
- **Editorial themes (4)**: `cream-editorial`, `red-magazine`, `minimal-clean`, `dark-aesthetic`.

## Compliance & Safety Invariants

- **Authentic platform limits**: enforces title `<= 20` characters, body `<= 1,000` characters, `1..18` 3:4 slide cards, and `<= 10` valid `#hashtags` (duplicate and invalid format checks included).
- **Zero-script & raw-HTML fail-closed**: rejects `<script>`, inline `on*` handlers, `javascript:` URIs, and raw HTML markup across metadata, hashtags, and cards; every exported 3:4 SVG and offline bundle is verified by platform `verifyCompiledScriptlessHtml` (`CAP-05`).
- **Honest local QR & ZIP handoff**: generates QR SVGs 100% locally via `qrSvg.ts` / `LocalQrHandoffModal` (zero external QR image APIs and zero fabricated external links), automatically flags private/local hosts, and supports governed `CAP-14` ZIP bundle fallback alongside validated offline card pack export.
- **Committed-only fail-closed export & `1080×1440` PNG/ZIP**: single-slide PNG/SVG, local validated PNG+Caption ZIP, and offline HTML bundle downloads require a conflict-free `committed` revision, passing compliance/security gates, and an active monotonic export generation guard (aborting stale tasks on lineage/revision/theme/eligibility changes, `A → B → A` toggles, or unmount). Governed `CAP-14` server ZIP requests are issued **only** when explicit `boundDeliveryRevisionIds` are supplied and never silently fall back to local download on auth/policy rejections.

## Verification & Honest Boundaries

Run the automated test, typecheck, and dual-mode build checks from `apps/web/`:

```bash
VERONICA_ASSERT_EMPTY_EXTENSION_STUBS=1 pnpm test
pnpm typecheck
VITE_VERONICA_PLUGIN_PACKS= pnpm build
VERONICA_ASSERT_EMPTY_EXTENSION_STUBS=1 VITE_VERONICA_PLUGIN_PACKS=wechat-article,xiaohongshu-note pnpm test
VITE_VERONICA_PLUGIN_PACKS=wechat-article,xiaohongshu-note pnpm build
```

Run the repository governance and README sync gate from the repository root:

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest tests.integration.test_platform_foundation_sync
```

**Verification boundary**: automated suites verify pack selection, stream chunk invariance, CoW multi-turn reduction & digest-verified count reconciliation, all 7 card layouts and standalone SVG safety, pure-TS Store ZIP round-trip (Node + Python `zipfile`), mocked SVG-to-PNG lifecycle/timeout/abort cleanup, compliance boundaries, and dual-mode builds. Real-browser `<canvas>` PNG rendering, visual appearance on physical mobile devices, and final publishing behavior in the Xiaohongshu app remain operator QA checks.

## Related Documentation

- [Veronica Platform Extension Foundation](../../../../docs/PLATFORM_EXTENSION_FOUNDATION.md)
- [Extension SDK Guide](../../../../docs/EXTENSION_SDK_GUIDE.md)
- [Official Optional Plugin Packs](../packs/README.md)
- [Platform Requirement Intake](../../../../docs/PLATFORM_REQUIREMENT_INTAKE.md)
