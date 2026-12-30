<p align="right"><a href="PLATFORM_REQUIREMENT_INTAKE.md"><strong>English</strong></a> · <a href="PLATFORM_REQUIREMENT_INTAKE.zh-CN.md">简体中文</a></p>

# Veronica Platform Requirement Intake & Cross-Team Sync Protocol

Before designing or implementing any new vertical plugin, skill, module, or custom studio page in Veronica, every engineering team or research track **must** follow this intake workflow so platform infrastructure stays unified, domain-neutral, and non-redundant.

## Step 1: Audit Existing Platform Capabilities First

1. Check [PLATFORM_EXTENSION_FOUNDATION.md](PLATFORM_EXTENSION_FOUNDATION.md) ([简体中文](PLATFORM_EXTENSION_FOUNDATION.zh-CN.md)) and [platform_foundation_registry.py](../tools/platform_foundation_registry.py) (`CAP-01` – `CAP-14`).
2. Check [EXTENSION_SDK_GUIDE.md](EXTENSION_SDK_GUIDE.md) ([简体中文](EXTENSION_SDK_GUIDE.zh-CN.md)) for existing primitives:
   - Need an optional official pack or downstream extension? Use `CAP-01` (`apps/web/plugins/packs/` or `apps/web/extensions/`).
   - Need scoped read-only workspace views, session CAS document persistence, requester-only action requests, or fullscreen `/ext/<slug>` layout? Use `CAP-02` + `CAP-03` (`StudioPluginHost`, `host.workspace`, `host.actions`, `layout: 'fullscreen-studio'`, `searchParams`, `sessionSummary`).
   - Need server-side HITL approval with SoD, one-time `approval_token`, and exact `turn.execute` / `handoff.create` payload binding? Use `CAP-03` (`.../documents`, `.../actions`).
   - Need incremental structured streaming + CoW revision state? Use `CAP-04` (`StructuredStreamParser` + `reduceStructuredDocumentSnapshots` + `liveArtifacts`).
   - Need deterministic compiler HTML/SVG preview, dual-MIME copy, fullscreen presentation stage chrome, or local offline QR handoff UI? Use `CAP-05` (`CompilerOnlyScriptlessFrame` + `LiveCanvasShell` + `PresentationStageChrome` + `qrSvg` + `LocalQrHandoffModal`).
   - Need governed active-branch delivery progress or verified multi-artifact ZIP / isolated mobile PNG/JPEG handoff? Use `CAP-06` + `CAP-14` (`liveDeliveries`, `POST .../artifacts/bundle.zip`, `/v1/public/handoff/*`, `/p/[token]`).
   - Need a governed backend tool visible identically in MCP and Agent sessions? Use `CAP-07` (governed extension module self-describing `manifest.json`).
   - Need opt-in external declarative skill packages with digest pinning and revocation? Use `CAP-08` (`VERONICA_EXTRA_SKILLS_DIR` + `VERONICA_EXTRA_SKILLS_CATALOG_DIGEST`).
   - Need Office preview/edit or governed human document sharing? Use `CAP-09`.
   - Need isolated execution, files, or browser observation? Use `CAP-10`.
   - Need adapter-reported `stream_mode` or OTLP trace telemetry? Use `CAP-11` / `CAP-13`.

## Step 2: Check What Is Explicitly Deferred or Partial (Do Not Re-Invent Privately)

If your domain needs any of the following, **do not** build a private workaround inside a plugin:

- **`CAP-03` / `CAP-14` Live Multi-Replica PG18 & UI HITL Cutover (`partial`)**: Do not build plugin-local approval dialogs that bypass server `action_approval` tokens or duplicate outbound quota counters. Extend the shared `CAP-03`/`CAP-14` platform layer instead.
- **`CAP-08` Formal External Authority Signing (`partial`)**: Do not monkey-patch built-in skill discovery, bypass `VERONICA_EXTRA_SKILLS_CATALOG_DIGEST`, or skip `SkillPackageRevision` authorization.
- **`CAP-12` (Interactive Visual Overlay / Page Contract — `planned`)**: Submit a concrete consumer design proposal before introducing cross-page overlay contracts.

## Step 3: Submit a Domain-Neutral Platform Gap Proposal

When a genuine platform gap exists, document the requirement using this template before writing platform code:

```markdown
### Platform Capability Gap Proposal
- **Requesting Domain(s)**: (List at least 1 primary consumer and identify a 2nd likely consumer if generic)
- **Target CAP ID**: (Existing `CAP-XX` extension or proposed new `CAP-XX`)
- **Why Existing Primitives Cannot Serve It**: (Cite specific files/contracts checked)
- **Domain-Neutral Contract**: (Describe inputs, outputs, state machine, failure modes — zero domain nouns)
- **Security, RBAC & Entitlement Boundary**: (Required permissions, tenant/app narrowing, CSRF/sandbox/CSP/verified session erasure implications)
- **Honesty & Compatibility Impact**: (Backwards compatibility with existing tests, built-in manifests, and zero-dependency core)
- **Acceptance Criteria**: (Unit tests, integration tests, and real browser/E2E verification steps)
```

## Red Lines (Automatic Rejection)

- Importing vertical business logic or domain nouns into `src/veronica/`, `apps/web/studio.config.ts` `corePlugins`, `apps/web/lib/workspace/`, or `apps/web/components/workspace/`.
- Hardcoding plugin-specific `op` names, artifact schemas, or CSS/HTML transforms inside core workspace components.
- Weakening fail-closed authorization, governed module admission/revocation guards, RBAC checks, verified session erasure barriers, or compiler-scoped scriptless CSP isolation.
- Shipping unverified capability claims in [PLATFORM_EXTENSION_FOUNDATION.md](PLATFORM_EXTENSION_FOUNDATION.md) ([简体中文](PLATFORM_EXTENSION_FOUNDATION.zh-CN.md)) or [platform_foundation_registry.py](../tools/platform_foundation_registry.py).
