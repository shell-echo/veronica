# Downstream Extensions Directory

This directory is reserved for **downstream customizations** to minimize merge conflicts during upstream upgrades (`git merge upstream/main`).

- `extensions/modules/`: Custom governed B08 Python tool modules loaded via `VERONICA_EXTRA_MODULES_DIR=/path/to/extensions/modules` (same SHA-256 manifest admission, cross-root anti-shadowing, subprocess isolation, and BP02 audit trail as built-in `modules/`).
- `extensions/policies/`: Tenant/platform RBAC and routing policy JSON templates managed by your organization.

Upstream Veronica keeps `extensions/modules/` and `extensions/policies/` empty by convention.
See `docs/BUSINESS_DEVELOPMENT_GUIDE.md` for full guidelines and upgrade procedures.
