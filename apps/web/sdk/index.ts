/**
 * Veronica Web Platform Foundation SDK (`apps/web/sdk/index.ts`).
 *
 * Pure-TypeScript, domain-neutral developer entry barrel with ZERO React, ZERO Next.js,
 * ZERO `studio.config.ts`, and ZERO vertical domain plugin imports.
 *
 * Covers platform foundation primitives:
 * - CAP-01: Official plugin pack selection & centralized Studio UI authorization
 * - CAP-02: Scoped plugin host view/actions/workspace CAS & requester action clients
 * - CAP-04: Structured incremental stream parser, CoW reducer, live artifact store & inspector arbitration
 * - CAP-05: Compiler-scoped scriptless preview guard, HTML compile utilities & offline QR SVG encoder
 * - CAP-06: Governed delivery catalog & provisional pending-delivery reconciliation
 * - CAP-11: Adapter-originated `stream_mode` types (`ProviderStreamMode`)
 * - CAP-14: Offline QR handoff & local-host validation helpers
 * - Streaming continuation (`streamingArtifacts`, `autoContinue`, `skillIntentRouting`)
 * - Pure-JSON UI capability manifest (`uiCapabilityManifest`), 4-tier catalog i18n (`catalogLabels`) & BFF clients (`studioApi`, `runtimeConfigClient`)
 */

// CAP-01: Official Plugin Pack Selection & Centralized Authorization
export * from '../plugins/packs/selection.ts';
export * from '../lib/workspace/pluginAuthorization.ts';

// CAP-02 & CAP-11: Plugin Workspace Host SDK & Stream Mode Types
export * from '../lib/workspace/studioPluginHost.ts';

// CAP-04: Structured Incremental Stream, CoW Reducer, Follow-Up Fence Stripper, Live Artifacts, Inspector Arbitration, Skill Prompt Display & Delivery Auto-Repair
export * from '../lib/workspace/structuredStream.ts';
export * from '../lib/workspace/structuredDocumentReducer.ts';
export * from '../lib/workspace/followups.ts';
export * from '../lib/workspace/liveArtifacts.ts';
export * from '../lib/workspace/inspectorArbitration.ts';
export * from '../lib/workspace/skillPromptDisplay.ts';
export * from '../lib/workspace/deliveryAutoRepair.ts';

// CAP-05 & CAP-14: Compiler Output Guard, HTML Compile Utilities, SVG Layout/Policy, Live JSONL Projector, Store ZIP, Export Guard & Offline QR Encoder
export * from '../lib/workspace/compilerOutputGuard.ts';
export * from '../lib/workspace/htmlCompileUtils.ts';
export * from '../lib/workspace/svgTextLayout.ts';
export * from '../lib/workspace/liveJsonlView.ts';
export * from '../lib/workspace/staticSvgPolicy.ts';
export * from '../lib/workspace/storeZip.ts';
export * from '../lib/workspace/asyncExportGuard.ts';
export * from '../lib/workspace/qrSvg.ts';

// CAP-06: Governed Deliveries & Provisional Pending-Delivery State Machine
export * from '../lib/workspace/artifacts.ts';
export * from '../lib/workspace/liveDeliveries.ts';

// Streaming Continuation, Progressive Artifacts & Skill Intent Routing
export * from '../lib/workspace/streamingArtifacts.ts';
export * from '../lib/workspace/autoContinue.ts';
export * from '../lib/workspace/skillIntentRouting.ts';

// App UI Capability Manifest, 4-Tier Catalog i18n & Pure BFF HTTP/SSE Clients
export * from '../lib/capabilities/uiCapabilityManifest.ts';
export * from '../lib/i18n/catalogLabels.ts';
export * from '../lib/studioApi.ts';
export * from '../lib/runtimeConfigClient.ts';
