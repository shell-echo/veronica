# `office` Sandbox Capability Plugin

On-demand headless Office and document rendering slot conforming to `sandbox.capability/v1` (`adapter: exec`).

## Included Capabilities

- **Headless LibreOffice** (`soffice` for Impress/Calc/Writer conversions and formula recalculation, zero X11 dependencies via `-nogui` + `SAL_USE_VCLPLUGIN=svp`)
- **Poppler** (`pdftoppm`, `pdfinfo`, `pdftotext`) for slide/page rasterization and PDF inspection
- **CJK + Latin Fonts** (`WenQuanYi Zen Hei`, `WenQuanYi Micro Hei`, `Liberation`, `DejaVu`) pre-cached via `fc-cache`
- **Python Office & Charting Stack** (`python-pptx`, `python-docx`, `openpyxl`, `Pillow`, `pypdf`, `matplotlib`, `pandas`, `numpy`, `lxml`)

## Usage

1. Validate manifest with `shell-echo/sandbox`:
   ```bash
   sandbox capability validate ./deploy/sandbox/plugins --workload-user 1000:1000
   sandbox capability validate ./deploy/sandbox/plugins --workload-user 1001:1001
   ```
2. Build local image:
   ```bash
   docker build -t sandbox/office:local deploy/sandbox/plugins/office
   ```
3. Enable in sandbox config (append `"office"` to `enabled_plugins`; avoid overriding `enabled`, `user`, `env`, or `tmpfs` under `[capabilities.office]`):
   ```toml
   [composable]
   plugins_dir = "/path/to/deploy/sandbox/plugins"
   enabled_plugins = ["office"]
   ```

The plugin runs with `working_directory: "/mnt/user-data"`, `warm_min_ready: 0`, and private tmpfs mounts for `/home/sandbox/.config` and `/home/sandbox/.cache`, so idle sessions incur zero container overhead until Office generation or rendering is explicitly requested.
