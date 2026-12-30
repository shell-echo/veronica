# Extensions & Governed Skill Catalog Directory (`extensions/`)

This directory holds Veronica's built-in declarative skill catalog alongside upgrade-safe downstream extension zones designed to minimize merge conflicts during upstream upgrades (`git merge upstream/main`).

## Directory Structure

| Subpath | Purpose | Upstream Convention |
| :--- | :--- | :--- |
| `extensions/skills/` | Built-in 5 declarative skill packages (`deep-research`, `frontend-design`, `data-analysis-viz`, `ppt-generation`, `document-export`) indexed by [skills/registry.json](skills/registry.json) | Upstream-managed built-in catalog; do not edit in place for downstream skills |
| `extensions/modules/` | Downstream custom governed extension Python tool modules loaded via `VERONICA_EXTRA_MODULES_DIR=/path/to/extensions/modules` (same SHA-256 manifest admission, cross-root anti-shadowing, subprocess isolation, optional self-describing module schema, and vendor-neutral capability audit trail as built-in `modules/`) | Kept empty (`.gitkeep`) upstream |
| `extensions/policies/` | Organization-managed tenant/platform RBAC, capability entitlement, and routing policy JSON templates | Not committed upstream (create locally downstream as needed) |

## Adding Declarative External Governed Skills

Instead of mutating the built-in 5 skills in `extensions/skills/`, supply downstream declarative skills via an external catalog directory:

1. Place `registry.json` (`format: "veronica-external-skill-catalog-v1"`) and namespaced skill packages (`ext.<namespace>.<name>/{manifest.json,SKILL.md,template.md}`) in your external skills directory.
2. Compute the exact 64-hex SHA-256 digest of `registry.json` and pass **both** environment variables to the Veronica runtime:
   - `VERONICA_EXTRA_SKILLS_DIR=/path/to/your-skills`
   - `VERONICA_EXTRA_SKILLS_CATALOG_DIGEST=<64-hex-sha256-of-registry-json>`
3. Explicitly allowlist each external skill name in tenant/app `allowed_skill_packages` (external skills are default-deny even in compatibility mode).

## Related Documentation

- [Extension SDK Guide](../docs/EXTENSION_SDK_GUIDE.md) ([简体中文](../docs/EXTENSION_SDK_GUIDE.zh-CN.md)) — complete governed extension module and declarative external skill schemas, limits, and revocation runbook
- [Platform Extension Foundation](../docs/PLATFORM_EXTENSION_FOUNDATION.md) — platform extension capability ledger
- [Business Development & Upgrade Guide](../docs/BUSINESS_DEVELOPMENT_GUIDE.md) — downstream customization layout and upstream upgrade SOP
