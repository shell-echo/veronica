import { defineStudioExtension } from '../plugins/registry.ts';

/**
 * Downstream Business Extension Entry Point (Upgrade-Safe Zone).
 *
 * OWNERSHIP CONTRACT:
 * - Upstream Veronica keeps this stub empty (verified by upstream CI tests) so
 *   `git merge upstream/main` avoids routine merge conflicts in core studio files.
 * - Place all custom business plugins, skills, artifact renderers, custom pages, branding,
 *   theme tokens, and copy overrides under `apps/web/extensions/**` and register them below.
 * - For server-enforced BFF + UI HITL tool gating, add custom tool names to
 *   `apps/web/extensions/policy.ts` (`EXTENSION_HITL_APPROVAL_TOOLS`).
 *
 * See `docs/BUSINESS_DEVELOPMENT_GUIDE.md` for full examples and upgrade checklists.
 */
export const studioExtension = defineStudioExtension({
  includeStarterTemplates: true,
  plugins: [],
  pages: [],
});
