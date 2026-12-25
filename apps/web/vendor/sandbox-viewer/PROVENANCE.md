# Vendored `@shell-echo/sandbox-viewer` Provenance & Third-Party Notices

This directory contains the pre-built, zero-CDN browser bundle of the official
`sandbox-viewer` Web Component from the sibling `shell-echo/sandbox` repository
(`packages/sandbox-viewer`), vendored locally to satisfy Veronica Web Studio's
air-gapped / zero-CDN runtime policy.

## Bundled Files & Third-Party Notices

- `index.js`, `*.d.ts`: Official `<sandbox-viewer>` Web Component entrypoint and TypeScript declarations (includes WebRTC/RFB/Terminal transport glue).
- `chunks/rfb-4VMRJCJ2.js`: Bundled RFB / VNC canvas driver (`@novnc/novnc` — MPL-2.0, `pako` — MIT).
- `chunks/xterm-RT7A44QW.js`: Bundled PTY terminal emulator (`@xterm/xterm` — MIT).
- `chunks/addon-fit-FO6RTFBU.js`: Terminal viewport resize addon (`@xterm/addon-fit` — MIT).

## Reproducibility

Rebuild from `shell-echo/sandbox` (`packages/sandbox-viewer`) via its package build script
and copy the generated `dist/` bundle into `apps/web/vendor/sandbox-viewer/`.

## Local Patches

- `chunks/rfb-4VMRJCJ2.js`:
  - Drain the remaining ExtendedClipboard payload bytes in `_handleServerCutText()` before returning early in `viewOnly` or non-text format branches so zlib clipboard payloads (`0x78 0x9c ...`) never desynchronize subsequent RFB server messages.
  - Return `false` on unknown server messages in `_normalMsg()` and stop `_handleMessage()` once `_rfbConnectionState !== "connected"` to prevent cascading per-byte error storms.
