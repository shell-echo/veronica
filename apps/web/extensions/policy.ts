/**
 * Downstream Server-Safe Policy Extension Hook (CI-Verified Empty Stub Upstream).
 *
 * OWNERSHIP CONTRACT:
 * - Upstream Veronica keeps this additive hook empty (verified by upstream CI tests)
 *   so `git merge upstream/main` avoids routine merge conflicts in `studio.policy.ts`.
 * - Keep this file strictly free of React, JSX, or DOM imports because it is imported by
 *   both the server-side BFF stream proxy (`apps/web/server/api/stream/[...path]/route.ts`)
 *   and the client UI (`studio.config.ts`).
 *
 * Add any custom governed extension module or tool names that MUST require server-enforced
 * Human-in-the-Loop (HITL) approval before execution. Upstream default HITL tools in
 * `studio.policy.ts` are always preserved additively.
 */
export const EXTENSION_HITL_APPROVAL_TOOLS: readonly string[] = [];
