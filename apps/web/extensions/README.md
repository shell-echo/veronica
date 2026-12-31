# Downstream Web Studio Extensions (`apps/web/extensions/`)

This directory is the **upgrade-safe downstream customization zone** for Veronica Web Studio. Upstream Veronica intentionally keeps `index.ts` and `policy.ts` as CI-verified empty stubs so downstream organizations can add branding, custom plugins, `/ext/<slug>` pages, starter-skill overrides, and HITL tool policies without routine merge conflicts when pulling upstream updates.

## Ownership Contract

| File | Role | Upstream Rule |
| :--- | :--- | :--- |
| [index.ts](index.ts) | Exports `studioExtension = defineStudioExtension({ ... })` for custom `plugins`, `/ext/<slug>` `pages`, `disabledStarterSkillIds`, branding, and copy overrides | Kept empty (`plugins: []`, `pages: []`) upstream; enforced by CI |
| [policy.ts](policy.ts) | Exports `EXTENSION_HITL_APPROVAL_TOOLS` (server-safe string array, **strictly free of React/JSX/DOM imports**) merged additively into `studio.policy.ts` | Kept empty (`[]`) upstream; enforced by CI |

## Quick Usage

1. Place your organization's plugins, React panels, and custom `/ext/<slug>` pages in subfolders under `apps/web/extensions/`.
2. Register them in [index.ts](index.ts) (for example, hiding the built-in `/deck` starter template via `disabledStarterSkillIds: ['skill.template.deck']` when supplying your own deck plugin).
3. Add any custom governed extension module or tool names requiring BFF + UI HITL confirmation to `EXTENSION_HITL_APPROVAL_TOOLS` in [policy.ts](policy.ts).
4. Do **not** inject vertical domain logic into `apps/web/studio.config.ts` (`corePlugins`) or `apps/web/lib/workspace/`; reuse the platform primitives documented in the SDK guide instead.

## Related Documentation

- [Business Development & Upgrade Guide](../../../docs/BUSINESS_DEVELOPMENT_GUIDE.md) — downstream branching, custom pages, and upstream rebase/merge SOP
- [Extension SDK Guide](../../../docs/EXTENSION_SDK_GUIDE.md) ([简体中文](../../../docs/EXTENSION_SDK_GUIDE.zh-CN.md)) — `StudioPluginHost`, CAS documents, server actions, CoW streaming, and compiler-scoped scriptless HTML/SVG preview primitives
- [Platform Extension Foundation](../../../docs/PLATFORM_EXTENSION_FOUNDATION.md) — platform extension capability ledger
- [Official Optional Plugin Packs](../plugins/packs/README.md) — opt-in first-party packs controlled by `VITE_VERONICA_PLUGIN_PACKS` (legacy `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS` fallback)
