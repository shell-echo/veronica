import React, { useEffect } from 'react';
import { Route, Routes, useLocation } from 'react-router';
import { I18nProvider, useI18n } from '@/lib/i18n/I18nProvider';
import { ThemeProvider } from '@/lib/theme/ThemeProvider';
import { CONTROL_PLANE_BRANDING, ShellConfigProvider, useShellConfig } from '@/lib/shellConfig';
import { handleSpaPlaneAnchorClick } from '@/lib/spaPlaneHost';
import { TooltipProvider } from '@/components/ui/tooltip';
import { Toaster } from '@/components/ui/toaster';
import { StudioShell } from '@/components/navigation/StudioShell';
import { AdminConsoleClient, type AdminTab } from '@/components/admin/AdminConsoleClient';

const LEGACY_TENANT_TAB_PATHS: Readonly<Record<string, string>> = {
  'tenant-grants': '/grants',
  'tenant-modules': '/modules',
  'tenant-capabilities': '/capabilities',
  'tenant-sandboxes': '/sandboxes',
  'tenant-preview': '/preview',
  'tenant-applications': '/applications',
  'tenant-audit': '/snapshots',
  'tenant-api-docs': '/api-docs',
};

function buildTenantRedirectTarget(tenantBase: string, subpath: string, search: string): string {
  const cleanBase = tenantBase.replace(/\/+$/, '') || '/tenant';
  const cleanSub = subpath.startsWith('/') ? subpath : `/${subpath}`;
  const params = new URLSearchParams(search);
  params.delete('tab');
  const qs = params.toString();
  return `${cleanBase}${cleanSub}${qs ? `?${qs}` : ''}`;
}

/**
 * Zero-dependency client redirect preserving legacy `/admin/*` and `/admin?tab=tenant-*`
 * bookmarks after separating Tenant Governance into the dedicated `/tenant/*` SPA.
 */
function LegacyTenantRedirect({ subpath }: { subpath: string }) {
  const location = useLocation();
  const { tenantConsoleUrl } = useShellConfig();
  const { t } = useI18n();
  const targetUrl = buildTenantRedirectTarget(tenantConsoleUrl, subpath, location.search);

  useEffect(() => {
    window.location.replace(targetUrl);
  }, [targetUrl]);

  return (
    <main className="flex min-h-dvh items-center justify-center bg-background p-6 text-foreground">
      <div className="flex max-w-md flex-col items-center gap-3 rounded-xl border bg-card px-6 py-5 text-center shadow-xs">
        <p className="text-sm font-medium text-foreground">{t('admin.redirectingToTenant')}</p>
        <a
          href={targetUrl}
          onClick={(e) => handleSpaPlaneAnchorClick(e, targetUrl, { replace: true })}
          className="font-mono text-xs text-muted-foreground underline underline-offset-4 hover:text-foreground"
        >
          {targetUrl}
        </a>
      </div>
    </main>
  );
}

function AdminConsoleRoute({ initialTab }: { initialTab?: AdminTab }) {
  const location = useLocation();
  const tabParam = new URLSearchParams(location.search).get('tab')?.trim() ?? '';
  const legacySubpath = LEGACY_TENANT_TAB_PATHS[tabParam];
  if (legacySubpath) {
    return <LegacyTenantRedirect subpath={legacySubpath} />;
  }

  return (
    <StudioShell viewportLock hideHeaderAccountMenu insetSidebar>
      {({ sessionInfo, refreshSession, logout }) => (
        <AdminConsoleClient
          sessionInfo={sessionInfo}
          refreshSession={refreshSession}
          onLogout={logout}
          initialTab={initialTab}
        />
      )}
    </StudioShell>
  );
}

/**
 * Independent Platform Operations Control Plane SPA (`/admin/*`).
 * Strictly focused on cross-tenant platform governance (tenants, capability entitlements,
 * model providers/routing, dynamic RBAC, budget recovery, platform audit, and API reference),
 * completely decoupled from tenant console panels, `WorkspaceClient`, `studio.config.ts`,
 * vertical plugin packs, and `MonacoCodeView`.
 */
export function ControlPlaneApp() {
  return (
    <ThemeProvider>
      <TooltipProvider delayDuration={250}>
        <I18nProvider>
          <ShellConfigProvider
            branding={CONTROL_PLANE_BRANDING}
            currentApp="control-plane"
            navigation={[
              { id: 'workspace', href: '/chat', label: 'Workspace', external: true },
              { id: 'tenant', href: '/tenant', label: 'Tenant Console', external: true },
              { id: 'admin', href: '/admin', label: 'Control Plane' },
            ]}
            workspaceUrl="/chat"
          >
            <Routes>
              <Route path="/" element={<AdminConsoleRoute />} />
              <Route path="/tenants" element={<AdminConsoleRoute initialTab="platform-tenants" />} />
              <Route path="/capabilities" element={<AdminConsoleRoute initialTab="platform-capabilities" />} />
              <Route path="/providers" element={<AdminConsoleRoute initialTab="platform-providers" />} />
              <Route path="/rbac" element={<AdminConsoleRoute initialTab="platform-rbac" />} />
              <Route path="/budget" element={<AdminConsoleRoute initialTab="platform-budget" />} />
              <Route path="/audit" element={<AdminConsoleRoute initialTab="platform-audit" />} />
              <Route path="/api-docs" element={<AdminConsoleRoute initialTab="platform-api-docs" />} />

              {/* Legacy tenant bookmark URLs transparently redirect to the dedicated Tenant Console SPA */}
              <Route path="/grants" element={<LegacyTenantRedirect subpath="/grants" />} />
              <Route path="/modules" element={<LegacyTenantRedirect subpath="/modules" />} />
              <Route path="/tenant-capabilities" element={<LegacyTenantRedirect subpath="/capabilities" />} />
              <Route path="/sandboxes" element={<LegacyTenantRedirect subpath="/sandboxes" />} />
              <Route path="/preview" element={<LegacyTenantRedirect subpath="/preview" />} />
              <Route path="/applications" element={<LegacyTenantRedirect subpath="/applications" />} />
              <Route path="/snapshots" element={<LegacyTenantRedirect subpath="/snapshots" />} />

              <Route path="*" element={<AdminConsoleRoute />} />
            </Routes>
            <Toaster />
          </ShellConfigProvider>
        </I18nProvider>
      </TooltipProvider>
    </ThemeProvider>
  );
}
