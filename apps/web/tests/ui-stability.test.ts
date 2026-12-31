import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

const webRoot = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');

function readWebFile(relPath: string): string {
  return fs.readFileSync(path.join(webRoot, relPath), 'utf8');
}

test('globals.css defines stable scroll-gutter utilities and wires pre-paint splitter width vars', () => {
  const css = readWebFile('styles/globals.css');

  assert.match(
    css,
    /\.app-scroll-viewport\s*\{[^}]*scrollbar-gutter:\s*stable\s*;/,
    'globals.css must define .app-scroll-viewport with scrollbar-gutter: stable',
  );
  assert.match(
    css,
    /\.app-scroll-viewport-symmetric\s*\{[^}]*scrollbar-gutter:\s*stable both-edges\s*;/,
    'globals.css must define .app-scroll-viewport-symmetric with scrollbar-gutter: stable both-edges',
  );

  assert.match(
    css,
    /\.workspace-rail\s*\{[^}]*--pane-width:\s*var\(--resized-width,\s*var\(--ws-left-w,\s*264px\)\)\s*;/,
    'globals.css must wire --ws-left-w as fallback for .workspace-rail --resized-width',
  );
  assert.match(
    css,
    /\.workspace-sandbox\s*\{[^}]*--pane-width:\s*var\(--resized-width,\s*var\(--ws-right-w,\s*468px\)\)\s*;/,
    'globals.css must wire --ws-right-w as fallback for .workspace-sandbox --resized-width',
  );
});

test('Hub, Library, Projects, Tenant, Admin, and PublicShare scroll hosts enforce app-scroll-viewport and unified page rails', () => {
  const capabilitySrc = readWebFile('components/capabilities/CapabilityHubClient.tsx');
  const librarySrc = readWebFile('components/library/ArtifactsLibraryClient.tsx');
  const projectsSrc = readWebFile('components/projects/ProjectsHubClient.tsx');
  const tenantSrc = readWebFile('components/tenant/TenantConsoleClient.tsx');
  const adminSrc = readWebFile('components/admin/AdminConsoleClient.tsx');
  const shareSrc = readWebFile('components/share/PublicShareViewer.tsx');

  // Both embedded and standalone scroll hosts in CapabilityHub and ArtifactsLibrary
  const capScrollMatches = capabilitySrc.match(/app-scroll-viewport[^"]*overflow-y-auto overflow-x-hidden/g) ?? [];
  assert.ok(
    capScrollMatches.length >= 2,
    `CapabilityHubClient must apply app-scroll-viewport + overflow-x-hidden on both embedded and standalone hosts (found ${capScrollMatches.length})`,
  );

  const libScrollMatches = librarySrc.match(/app-scroll-viewport[^"]*overflow-y-auto overflow-x-hidden/g) ?? [];
  assert.ok(
    libScrollMatches.length >= 2,
    `ArtifactsLibraryClient must apply app-scroll-viewport + overflow-x-hidden on both embedded and standalone hosts (found ${libScrollMatches.length})`,
  );

  assert.match(
    projectsSrc,
    /app-scroll-viewport[^"]*overflow-y-auto overflow-x-hidden/,
    'ProjectsHubClient scroll host must use app-scroll-viewport and overflow-x-hidden',
  );
  assert.match(
    tenantSrc,
    /app-scroll-viewport[^"]*overflow-y-auto overflow-x-hidden/,
    'TenantConsoleClient scroll host must use app-scroll-viewport and overflow-x-hidden',
  );
  assert.match(
    adminSrc,
    /app-scroll-viewport[^"]*overflow-y-auto overflow-x-hidden/,
    'AdminConsoleClient scroll host must use app-scroll-viewport and overflow-x-hidden',
  );
  assert.match(
    shareSrc,
    /<main className="app-scroll-viewport[^"]*overflow-y-auto overflow-x-hidden/,
    'PublicShareViewer main scroll host must use app-scroll-viewport and overflow-x-hidden',
  );

  // Unified cross-view inner page rail padding and width alignment
  const unifiedRail = 'mx-auto flex w-full min-w-0 max-w-6xl flex-col gap-5 px-4 py-4 sm:gap-6 sm:px-8 sm:py-6';
  for (const [label, src] of [
    ['CapabilityHubClient', capabilitySrc],
    ['ArtifactsLibraryClient', librarySrc],
    ['ProjectsHubClient', projectsSrc],
    ['TenantConsoleClient', tenantSrc],
    ['AdminConsoleClient', adminSrc],
  ] as const) {
    assert.ok(
      src.includes(unifiedRail),
      `${label} must use unified inner rail "${unifiedRail}" to prevent cross-view horizontal/vertical shift`,
    );
  }
});

test('CapabilityHubClient contains all card types with min-w-0 + overflow-hidden, minmax(0,1fr) grids, and skeleton initial load', () => {
  const src = readWebFile('components/capabilities/CapabilityHubClient.tsx');

  // Verify initialLoading skeleton prevents false-empty flash while preserving stale-while-revalidate on refresh
  assert.match(src, /const hasCatalogData = catalog !== null && uiPolicy !== null && !loadFailed;/);
  assert.match(src, /const initialLoading = loading && !hasCatalogData;/);
  assert.match(src, /const catalogReady = hasCatalogData;/);
  assert.match(src, /function CatalogCardGridSkeleton\(/);
  assert.match(
    src,
    /initialLoading \?\s*\(\s*<CatalogCardGridSkeleton cols=\{2\} count=\{4\} \/>\s*\)\s*:/,
    'Tools section must render skeleton instead of capabilities.empty during initial loading',
  );
  assert.match(
    src,
    /initialLoading \?\s*\(\s*<CatalogCardGridSkeleton cols=\{2\} count=\{2\} \/>\s*\)\s*:\s*catalog && !catalog\.sections\.sandboxes\.authorized/,
    'Sandboxes section must render skeleton instead of collapsing to null during initial loading',
  );

  // Verify explicit minmax(0,1fr) tracks on card grids
  assert.match(src, /grid-cols-\[minmax\(0,1fr\)\][^"]*md:grid-cols-\[repeat\(2,minmax\(0,1fr\)\)\]/);
  assert.match(src, /grid-cols-\[minmax\(0,1fr\)\][^"]*lg:grid-cols-\[repeat\(3,minmax\(0,1fr\)\)\]/);

  // Verify filteredTools, filteredConnections, filteredProfiles, and filteredBackendSkills cards all enforce min-w-0 + overflow-hidden
  const cardPatterns: Array<[string, RegExp]> = [
    [
      'filteredTools',
      /filteredTools\.map\(\(tool\) => \([\s\S]{0,650}className="[^"]*min-w-0[^"]*overflow-hidden/,
    ],
    [
      'filteredConnections',
      /filteredConnections\.map\(\(conn\) => \([\s\S]{0,650}className="[^"]*min-w-0[^"]*overflow-hidden/,
    ],
    [
      'filteredProfiles',
      /filteredProfiles\.map\(\(prof\) => \([\s\S]{0,650}className="[^"]*min-w-0[^"]*overflow-hidden/,
    ],
    [
      'filteredBackendSkills',
      /filteredBackendSkills\.map\(\(pkg\) => \([\s\S]{0,650}className="[^"]*min-w-0[^"]*overflow-hidden/,
    ],
  ];
  for (const [section, pattern] of cardPatterns) {
    assert.match(src, pattern, `${section} card must include both min-w-0 and overflow-hidden`);
  }
});

test('Cold-load locale sync, shell skeleton, and fixed-layout table support prevent first-frame and edit reflows', () => {
  const studioHtml = readWebFile('spa/studio/index.html');
  const tenantHtml = readWebFile('spa/tenant-console/index.html');
  const i18nSrc = readWebFile('lib/i18n/I18nProvider.tsx');
  const themeSrc = readWebFile('lib/theme/ThemeProvider.tsx');
  const shellSrc = readWebFile('components/navigation/StudioShell.tsx');
  const tenantSrc = readWebFile('components/tenant/TenantConsoleClient.tsx');
  const adminSrc = readWebFile('components/admin/AdminConsoleClient.tsx');
  const workspaceSrc = readWebFile('components/workspace/WorkspaceClient.tsx');
  const tableSrc = readWebFile('components/ui/table.tsx');

  // Pre-paint inline script populates theme, locale, and splitter CSS variables before mount
  assert.ok(studioHtml.includes('--ws-left-w'), 'spa/studio/index.html init script must populate --ws-left-w');
  assert.ok(studioHtml.includes('--ws-right-w'), 'spa/studio/index.html init script must populate --ws-right-w');
  assert.ok(tenantHtml.includes('--ws-left-w'), 'spa/tenant-console/index.html init script must populate --ws-left-w');

  // Pure SPA resolves initial locale & theme synchronously on initial render (zero EN->ZH or dark-icon flash)
  assert.match(i18nSrc, /resolveInitialClientLocale/);
  assert.match(i18nSrc, /useState<Locale>\(\(\) => resolveInitialClientLocale\(defaultLocale\)\)/);
  assert.match(i18nSrc, /persistLocaleCookie/);
  assert.match(themeSrc, /useState<ThemeMode>\(\(\) => readStoredThemeMode\(\)\)/);
  assert.match(themeSrc, /useState<ResolvedTheme>\(\(\) =>/);

  // Chat stream applies symmetric scrollbar gutter so messages stay aligned with the floating composer
  assert.match(
    workspaceSrc,
    /data-testid="chat-message-stream"[\s\S]{0,200}app-scroll-viewport-symmetric/,
    'WorkspaceClient chat-message-stream must apply app-scroll-viewport-symmetric',
  );

  // StudioShell renders layout-preserving skeleton using pre-paint --ws-left-w instead of bare loading text
  assert.match(shellSrc, /data-testid="studio-shell-skeleton"/);
  assert.match(shellSrc, /var\(--ws-left-w,264px\)/);

  // TenantConsole and AdminConsole use --ws-left-w fallback on sidebar and opt-in fixedLayout tables
  assert.match(tenantSrc, /var\(--resized-width,var\(--ws-left-w,264px\)\)/);
  assert.match(adminSrc, /var\(--resized-width,var\(--ws-left-w,264px\)\)/);
  assert.match(tableSrc, /fixedLayout\?: boolean/);
  assert.match(tableSrc, /fixedLayout && 'table-fixed'/);
  assert.match(tenantSrc, /<Table fixedLayout/);
  assert.match(adminSrc, /<Table fixedLayout/);
});

test('Dynamic counters/timers enforce tabular-nums and owned views eliminate broad transition-all', () => {
  const handoffSrc = readWebFile('components/handoff/PublicHandoffClient.tsx');
  const traceSrc = readWebFile('components/workspace/ToolExecutionTrace.tsx');
  const librarySrc = readWebFile('components/library/ArtifactsLibraryClient.tsx');
  const projectsSrc = readWebFile('components/projects/ProjectsHubClient.tsx');
  const tenantSrc = readWebFile('components/tenant/TenantConsoleClient.tsx');
  const tenantAppsSrc = readWebFile('components/tenant/TenantApplicationsPanel.tsx');
  const tenantSbxSrc = readWebFile('components/tenant/TenantSandboxConnectionsPanel.tsx');
  const adminSrc = readWebFile('components/admin/AdminConsoleClient.tsx');
  const shareSrc = readWebFile('components/share/PublicShareViewer.tsx');
  const capabilitySrc = readWebFile('components/capabilities/CapabilityHubClient.tsx');
  const shellSrc = readWebFile('components/navigation/StudioShell.tsx');
  const brandHeaderSrc = readWebFile('components/navigation/SidebarBrandHeader.tsx');
  const secondaryNavSrc = readWebFile('components/navigation/SidebarSecondaryNav.tsx');

  // tabular-nums on timers & dynamic numeric readouts
  assert.match(handoffSrc, /tabular-nums[\s\S]{0,160}formatCountdown\(/);
  assert.match(traceSrc, /className="tabular-nums">· \{summaryState\.stepCountLabel\}/);
  assert.match(traceSrc, /live && duration && <span className="tabular-nums">/);
  assert.match(librarySrc, /className="font-mono text-\[11px\] tabular-nums"/);
  assert.match(librarySrc, /tabular-nums[\s\S]{0,120}counts\[cat\]/);
  assert.match(projectsSrc, /text-\[11px\] text-muted-foreground tabular-nums/);
  assert.match(tenantSrc, /justify-between font-mono text-\[11px\] tabular-nums/);
  assert.match(adminSrc, /font-mono text-xs tabular-nums/);
  assert.match(shareSrc, /tabular-nums[\s\S]{0,120}formatExpiry\(/);

  // Zero broad transition-all in owned component files
  const ownedComponents: Array<[string, string]> = [
    ['CapabilityHubClient.tsx', capabilitySrc],
    ['ArtifactsLibraryClient.tsx', librarySrc],
    ['ProjectsHubClient.tsx', projectsSrc],
    ['TenantConsoleClient.tsx', tenantSrc],
    ['TenantApplicationsPanel.tsx', tenantAppsSrc],
    ['TenantSandboxConnectionsPanel.tsx', tenantSbxSrc],
    ['AdminConsoleClient.tsx', adminSrc],
    ['PublicShareViewer.tsx', shareSrc],
    ['PublicHandoffClient.tsx', handoffSrc],
    ['ToolExecutionTrace.tsx', traceSrc],
    ['StudioShell.tsx', shellSrc],
    ['SidebarBrandHeader.tsx', brandHeaderSrc],
    ['SidebarSecondaryNav.tsx', secondaryNavSrc],
  ];
  for (const [name, src] of ownedComponents) {
    assert.equal(
      src.includes('transition-all'),
      false,
      `${name} must use narrow property transitions instead of transition-all`,
    );
  }
});

test('InspectorPanelHost renders a no-session guidance card instead of a blank body and uses app-scroll-viewport', () => {
  const inspectorSrc = readWebFile('components/workspace/InspectorPanelHost.tsx');
  assert.match(
    inspectorSrc,
    /if \(isActive && !currentSessionErased && !selectedSessionId\)/,
    'InspectorPanelHost must render a guidance placeholder when an active keepAlive panel has no selected session yet',
  );
  assert.match(
    inspectorSrc,
    /data-testid=\{`plugin-panel-no-session-\$\{panel\.id\}`\}/,
    'InspectorPanelHost must expose stable testid on the no-session guidance state without mounting panel.render',
  );
  const scrollMatches = inspectorSrc.match(/app-scroll-viewport[^"]*overflow-y-auto overflow-x-hidden/g) ?? [];
  assert.ok(
    scrollMatches.length >= 3,
    `InspectorPanelHost scroll containers must apply app-scroll-viewport + overflow-x-hidden (found ${scrollMatches.length})`,
  );
});

test('Button primitive preserves invariant 1px border box across toggleable variants and avoids transition-all', () => {
  const buttonSrc = readWebFile('components/ui/button.tsx');
  assert.equal(
    buttonSrc.includes('transition-all'),
    false,
    'button.tsx must not animate layout geometry with transition-all',
  );
  for (const variant of ['default', 'destructive', 'outline', 'secondary', 'ghost'] as const) {
    assert.match(
      buttonSrc,
      new RegExp(`${variant}:\\s*[\\r\\n\\s]*'[^']*\\bborder\\b`),
      `Button variant "${variant}" must keep a 1px border box so toggling default/outline/secondary/ghost causes zero horizontal jitter`,
    );
  }
});
