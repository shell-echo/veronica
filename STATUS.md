<p align="right"><a href="STATUS.md"><strong>English</strong></a> · <a href="STATUS.zh-CN.md">简体中文</a></p>

# Project Status

This page gives a quick overview of Veronica's verified capabilities, CI baseline, and open engineering follow-ups.

---

## Capability Overview

| Area | Status | Summary |
| :--- | :--- | :--- |
| Core Runtime & Multi-Tenant Isolation | Ready | Pure Python 3.14+ stdlib runtime with three-tier **User → Tenant → Platform** isolation, RBAC, bounded stream backpressure (`429`), and graceful shutdown draining |
| ASGI & Ed25519 Authentication | Ready | Optional Uvicorn/ASGI hosting, rotatable Ed25519 & `X-Veronica-Sig-Version: 2` signing, anti-replay nonces, and pure-stdlib ASGI WebSocket (`websockets`/`wsproto` supplied externally) |
| Governed Agent & Built-In Workbench | Ready | Model allowlists, pre-call budget reservations + hard circuit breaking, crash reconciliation, branching sessions with verifiable erasure, reasoning-trace isolation, and zero-CDN `/ui` console |
| Enterprise Control Plane & Web Studio | Ready | Fail-closed `/v1/platform/*` APIs (190 OpenAPI paths exported by `build_openapi_schema()`) + decoupled Node 26 / Vite 8 Four-SPA Web Suite (`studio`, `tenant-console`, `control-plane`, `public-surfaces`) and zero-dep standalone BFF |
| Projects Space, Sandbox & Workspace UX | Ready | Multi-tenant `/projects` workspace, minimal-start composable sandbox (`coding` + on-demand `office` plugin), concurrent multi-session SSE streaming, structured decision cards, and `⌘K` command palette |
| Dedicated Preview, Office Studio & Sharing | Ready | Three-boundary 20-format preview service (15 editable incl. OOXML & ODF, 5 read-only with help tooltips), themed Collabora Office Studio + pure-Python OOXML fallback, 4 GiB streaming ingest, watermarks, and governed sharing |
| OpenAI Gateway & MCP Host | Ready | Tenant-scoped OpenAI Chat Completions, Responses API (sync, SSE & ASGI WebSocket), `/models`, and multi-revision MCP (`2025-11-25`..`2024-11-05`) over HTTP and `stdio` |
| Governed Module System | Ready | Four audited pure-stdlib built-in modules with SHA-256 admission, dependency closure, default subprocess isolation (`killpg` reaping), instant `403` revocation, and self-describing manifests |
| Platform Extension Foundation | Ready (Internal Application Layer; `CAP-01`/`02`/`03`/`08`/`10`/`13`/`14` `partial`, `CAP-12` `planned`) | Domain-neutral `corePlugins`, opt-in official plugin packs (`VITE_VERONICA_PLUGIN_PACKS`), scoped `StudioPluginHost`, server actions/HITL, CoW streams, scriptless preview/QR kit, external skills, OTLP telemetry, and ZIP/media handoff |
| PostgreSQL 18 & Multi-Replica State | Ready | Shared PostgreSQL 18 backend for Agent, WorkOrder, Control Plane, Projects, Delivery, Preview, Modules, and WAL-logged anti-replay nonces verified under two-process concurrency suites |
| Container & Kubernetes Deployment | Ready | Multi-target non-root read-only `Dockerfile` (`core`/`a2`/`a3`), root `compose.yaml` (PostgreSQL + Ed25519 default), `deploy/compose/` overlays, frozen `deploy/k8s/`, and separate `deploy/k8s-preview/` overlay |
| Python / Go Cross-Language Witness | Ready | Zero-dependency Go Witness (`tools/witness_go/`) with 13 offline verifiers matching Python canonical JSON rules byte-for-byte |
| Governance Sign-Off Archive | Archived | Kernel freeze sign-off packet, deployment qualification runbook, and production approval archive indexed in [plans/README.md](plans/README.md) |

---

## Subsystem Highlights

### Enterprise Control Plane & Four-SPA Web Suite
- **Control Plane (`/v1/platform/*`, SQLite & PostgreSQL 18 parity)**:
  - Tenant lifecycle (`active` / `suspended` `423` / `archived` `410`) and dynamic RBAC with optimistic version checks (CAS) and anti-lockout.
  - Multi-provider registry (env-var-only secrets, SSRF/IMDS guards, keyless Ollama/vLLM, live `/models` probes, durable passive circuit breaker with audited reset).
  - Extensible model roles (`text_chat`, `vision_understand`, `image_generation`, `judge_arbiter`, `video_generation`, `realtime_interactive` + custom roles), offerings catalog with sliding-window P50/P95 telemetry, deterministic auto-routing rules (`model="auto"` / `task_tag`), tenant zero-secret route preview, and zero-PII routing analytics.
  - Budget freeze/recovery and hash-chained platform audit logging.
- **Four-SPA Web Suite (`apps/web/`, `deploy/compose/studio.yaml`)**:
  - Four isolated Vite 8 SPAs matching **User → Tenant → Platform** (`spa/studio`, `spa/tenant-console`, `spa/control-plane`, `spa/public-surfaces`) behind a zero-external-dep Node 26 BFF (`server/standalone/cli.ts`), decoupled via pure-JSON `ui-capabilities.manifest.json`.
  - Built-in zero-CDN **Developer Docs** (`/tenant/api-docs`, `/admin/api-docs`, plus role-gated Workspace sidebar shortcut) with 4-chapter Customization Guide, scope-clamped `GET /api/dev/openapi`, and `veronica.cli export-openapi`.
  - OIDC PKCE + pure-Node JWKS login, live RBAC `policy_version` session eviction, 4-tier catalog i18n, monochrome icon system, zero-flash cross-SPA switching, copyable `templates/minimal-app/`, and BFF HITL route gating (complemented by opt-in backend `approval_token` enforcement).

### Projects Space, Composable Sandbox & Workspace UX
- **Projects (`/projects`)**: SQLite & PostgreSQL 18 project instructions, reference notes, default skills, cross-session artifact aggregation, and verified erasure tombstones.
- **Composable Sandbox**: Fast-starting `coding` slot plus on-demand `office` plugin (`deploy/sandbox/plugins/office/` with LibreOffice, Poppler, CJK fonts, Python Office tools), linear `O(n)` shell lexer guard, and smarter context compaction preserving active skills and plan state.
- **Workspace Experience**: Multi-session concurrent SSE streaming, structured interactive decision cards, drag/paste uploads, persistent right-panel view state, automatic first-turn titles, pin/archive/rename, `⌘K` command palette, and responsive mobile drawers.

### Dedicated Preview, Office Studio & Governed Sharing
- **20-Format Preview & Editing**: 15 editable formats (including OOXML and ODF `odt`/`ods`/`odp` with pure-stdlib pre-write safety checks) plus 5 read-only formats with help tooltips and unified monochrome file icons.
- **Native Office Studio (`deploy/office/`)**: Veronica Zinc theme for Collabora Online (`docx`/`xlsx`/`pptx`/`odt`/`ods`/`odp`) with zero-reload Dark/Light sync, dark spreadsheet grid vs. WYSIWYG paper, CJK font mapping, deterministic reconnect state machine (`officeSessionState.ts`), and pure-Python lossless OOXML fallback (`office_ooxml_patch.py`).
- **Large Files, Security & Sharing**: Streaming ingest up to `4 GiB` with encrypted caching, binary windowed Worker rendering (`VPWG01`), server-side text slicing, search, and streaming CSV paging, dynamic anti-leak watermarks, encrypted document annotations, and read-only governed sharing (`/share/:token`) with access audit logs and anomaly detection.

### Platform Extension Foundation (`CAP-01` – `CAP-14`)
- Details, exact code references, and verification scope live in the single-source-of-truth ledger [docs/PLATFORM_EXTENSION_FOUNDATION.md](docs/PLATFORM_EXTENSION_FOUNDATION.md) and developer handbook [docs/EXTENSION_SDK_GUIDE.md](docs/EXTENSION_SDK_GUIDE.md).
- Telemetry and Langfuse v4 details live in [docs/OBSERVABILITY_OTLP_LANGFUSE.md](docs/OBSERVABILITY_OTLP_LANGFUSE.md).

---

## Verification & CI Baseline

- **Python 3.14 & 3.15**: Core contract and integration suites pass with zero mandatory third-party dependencies.
- **Optional Runtime Stack**: ASGI, Ed25519, HTTP client, and PostgreSQL 18 concurrency suites (`uvicorn`, `cryptography`, `httpx`, `asyncpg`) pass with zero skips in CI-aligned validation.
- **Go Offline Witness**: Go 1.26+ builds with zero external dependencies; `go vet`, unit tests, and cross-language signed bundle parity tests pass.
- **Web Suite & BFF**: Node 26 + Vite 8 + pnpm 12 CI verifies BFF security/Sig v2/OIDC/HITL/SPA-isolation tests, TypeScript 7 typechecks (including `templates/minimal-app`), multi-SPA builds (default-off and official plugin packs), and live BFF-to-Veronica SSE E2E flows.

---

## Known Planned Improvements

1. **Additional Anti-Replay Backends**: Add an optional Redis `NonceStorePort` adapter alongside in-memory FIFO, SQLite WAL, and WAL-logged PostgreSQL nonces for ultra-high-QPS gateways.
2. **Untrusted Third-Party Module Sandboxing**: Built-in modules run in trusted in-process or stripped-environment subprocesses; hosting hostile third-party code requires dedicated container or microVM isolation.
3. **Standalone Distribution Packaging**: Bundle `spec/contract/source_inputs` inside standalone release wheels in a future contract baseline.
4. **Live Range Pass-Through & Pinned Share References**: `enable_live_range_passthrough` and `allow_share_pinned_ref` stay explicitly disabled (fail-closed) pending formal design approval for opaque transfer and shared-blob erasure semantics.
