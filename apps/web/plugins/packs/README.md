<p align="right"><a href="README.md"><strong>English</strong></a> · <a href="README.zh-CN.md">简体中文</a></p>

# Official Optional Plugin Packs (`apps/web/plugins/packs/`)

This directory registers **opt-in first-party vertical plugin packs** outside `corePlugins` (`apps/web/studio.config.ts`), keeping upstream default builds strictly domain-neutral while letting operators enable official vertical capabilities at build time.

## How Pack Selection Works (`CAP-01`)

| File | Responsibility |
| :--- | :--- |
| [selection.ts](selection.ts) | Pure React-free/DOM-free parser for `VITE_VERONICA_PLUGIN_PACKS` (with legacy `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS` fallback) (`OFFICIAL_PLUGIN_PACK_IDS`, `parseOfficialPluginPackSelection`, `resolveEnabledOfficialPluginPackIds`). Rejects unknown or malformed pack IDs fail-closed (`studio-plugin-pack-unknown:<token>`). |
| [catalog.ts](catalog.ts) | Static map (`OFFICIAL_PLUGIN_PACK_CATALOG`) binding every declared pack ID to its `StudioPlugin` module (`resolveEnabledOfficialPluginPacks`). |

- **Default-Off Upstream**: When `VITE_VERONICA_PLUGIN_PACKS` (and legacy `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS`) are unset or empty, zero optional packs are bundled into the active Studio registry.
- **Two-Layer Governance**: Build-time opt-in only registers a pack in the Studio catalog; runtime visibility, skill exposure, and execution remain strictly gated by `capabilityUiPolicy` and RBAC (`resolveAuthorizedStudioCapabilities`).

## Available Official Packs

| Pack ID | Directory & Docs | Description |
| :--- | :--- | :--- |
| `wechat-article` | [apps/web/plugins/wechat/README.md](../wechat/README.md) ([简体中文](../wechat/README.zh-CN.md)) | Governed WeChat Official Account SVG/HTML layout & live CoW preview studio built on `CAP-01` (Plugin Packs & Authorization), `CAP-02` (Workspace Host SDK), `CAP-04` (Structured Streaming & CoW Reducer), and `CAP-05` (Scriptless Preview & Shared Canvas Kit) |
| `xiaohongshu-note` | [apps/web/plugins/xiaohongshu/README.md](../xiaohongshu/README.md) ([简体中文](../xiaohongshu/README.zh-CN.md)) | Xiaohongshu 3:4 carousel slide composer with authentic Mobile App & PC Web live previews, compliance checking, zero-script SVG export, and local QR/ZIP handoff built on `CAP-01` (Plugin Packs & Authorization), `CAP-02` (Workspace Host SDK), `CAP-04` (Structured Streaming & CoW Reducer), `CAP-05` (Scriptless Preview & Shared Canvas Kit), and `CAP-14` (Governed ZIP & Media Handoff) |

Example build-time opt-in:

```bash
VITE_VERONICA_PLUGIN_PACKS=wechat-article,xiaohongshu-note pnpm build
```

## Requirements for Adding a New Official Pack

1. Keep the plugin implementation inside `apps/web/plugins/<pack>/` and consume existing `CAP-01`–`CAP-14` primitives without duplicating streaming, preview, authorization, or export infrastructure.
2. Add the pack ID to `OFFICIAL_PLUGIN_PACK_IDS` in [selection.ts](selection.ts) and map it in [catalog.ts](catalog.ts).
3. Include a companion `apps/web/plugins/<pack>/README.md` (bilingual `README.zh-CN.md` recommended) documenting pack identity, enablement, consumed `CAP-*` capabilities, directory layout, verification commands, and honest boundaries. [test_platform_foundation_sync.py](../../../../tests/integration/test_platform_foundation_sync.py) automatically enforces `README.md` presence, heading/section structure, minimum body length, relative link resolution, and human-doc hygiene in CI; domain content completeness (consumed `CAP-*` accuracy, directory layout, and verification commands) is checked during code review.

## Related Documentation

- [Platform Extension Foundation](../../../../docs/PLATFORM_EXTENSION_FOUNDATION.md)
- [Extension SDK Guide](../../../../docs/EXTENSION_SDK_GUIDE.md) ([简体中文](../../../../docs/EXTENSION_SDK_GUIDE.zh-CN.md))
- [Downstream Extensions Zone](../../extensions/README.md)
