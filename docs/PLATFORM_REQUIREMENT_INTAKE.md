# Veronica Platform Requirement Intake & Cross-Team Sync Protocol

Before designing or implementing any new vertical plugin, skill, module, or custom studio page in Veronica, every engineering team or research track **must** follow this intake workflow so platform infrastructure stays unified, domain-neutral, and non-redundant.

## Step 1: Audit Existing Platform Capabilities First

1. Check [PLATFORM_EXTENSION_FOUNDATION.md](PLATFORM_EXTENSION_FOUNDATION.md) and [platform_foundation_registry.py](../tools/platform_foundation_registry.py) (`CAP-01` – `CAP-13`).
2. Check [EXTENSION_SDK_GUIDE.md](EXTENSION_SDK_GUIDE.md) for existing primitives:
   - Need an optional official pack or downstream extension? Use `CAP-01` (`optionalPluginPacks` or `apps/web/extensions/`).
   - Need incremental structured streaming + CoW revision state? Use `CAP-04` (`StructuredStreamParser` + `reduceStructuredDocumentSnapshots` + `liveArtifacts`).
   - Need deterministic compiler HTML/SVG preview + dual-MIME copy + safe HTML download + studio chrome? Use `CAP-05` (`CompilerOnlyScriptlessFrame` + `LiveCanvasShell` + `htmlCompileUtils`).
   - Need a governed backend tool visible identically in MCP and Agent sessions? Use `CAP-07` (B08 self-describing `manifest.json`).
   - Need full-screen studio layout under `/ext/<slug>`? Use `CAP-02` (`layout: 'fullscreen-studio'`, `searchParams`, `sessionSummary`).
   - Need Office preview/edit or governed sharing? Use `CAP-09`.
   - Need isolated execution, files, or browser observation? Use `CAP-10`.

## Step 2: Check What Is Explicitly Deferred (Do Not Re-Invent Privately)

If your domain needs any of the following, **do not** build a private workaround inside a plugin:

- **`CAP-03` (Writable Host Actions / Server-Issued HITL / CAS Action Persistence)**: Do not invent ad-hoc client-side action mutation queues or fake idempotency headers.
- **`CAP-08` (External Filesystem Governed Skill Catalog)**: Do not monkey-patch built-in skill discovery or bypass `SkillPackageRevision` authorization.
- **`CAP-12` (Visual Overlay / Page Contract)**: Submit a concrete consumer design proposal before introducing cross-page overlay contracts.

## Step 3: Submit a Domain-Neutral Platform Gap Proposal

When a genuine platform gap exists, document the requirement using this template before writing platform code:

```markdown
### Platform Capability Gap Proposal
- **Requesting Domain(s)**: (List at least 1 primary consumer and identify a 2nd likely consumer if generic)
- **Target CAP ID**: (Existing `CAP-XX` extension or proposed new `CAP-XX`)
- **Why Existing Primitives Cannot Serve It**: (Cite specific files/contracts checked)
- **Domain-Neutral Contract**: (Describe inputs, outputs, state machine, failure modes — zero domain nouns)
- **Security, RBAC & Entitlement Boundary**: (Required permissions, tenant/app narrowing, CSRF/sandbox/CSP implications)
- **Honesty & Compatibility Impact**: (Backwards compatibility with existing tests, built-in manifests, and zero-dependency core)
- **Acceptance Criteria**: (Unit tests, integration tests, and real browser/E2E verification steps)
```

## Red Lines (Automatic Rejection)

- Importing vertical business logic or domain nouns into `src/veronica/`, `apps/web/studio.config.ts` `corePlugins`, `apps/web/lib/workspace/`, or `apps/web/components/workspace/`.
- Hardcoding plugin-specific `op` names, artifact schemas, or CSS/HTML transforms inside core workspace components.
- Weakening fail-closed authorization, B08 admission/revocation guards, RBAC checks, or Track 2 scriptless CSP isolation.
- Shipping unverified capability claims in [PLATFORM_EXTENSION_FOUNDATION.md](PLATFORM_EXTENSION_FOUNDATION.md) or [platform_foundation_registry.py](../tools/platform_foundation_registry.py).
