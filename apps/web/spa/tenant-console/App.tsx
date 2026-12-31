import React from 'react';
import { Route, Routes } from 'react-router';
import { I18nProvider } from '@/lib/i18n/I18nProvider';
import { ThemeProvider } from '@/lib/theme/ThemeProvider';
import { TENANT_CONSOLE_BRANDING, ShellConfigProvider } from '@/lib/shellConfig';
import { TooltipProvider } from '@/components/ui/tooltip';
import { Toaster } from '@/components/ui/toaster';
import { StudioShell } from '@/components/navigation/StudioShell';
import { TenantConsoleClient, type TenantTab } from '@/components/tenant/TenantConsoleClient';

function TenantConsoleRoute({ initialTab }: { initialTab?: TenantTab }) {
  return (
    <StudioShell viewportLock hideHeaderAccountMenu insetSidebar>
      {({ sessionInfo, refreshSession, logout }) => (
        <TenantConsoleClient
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
 * Independent Tenant Governance Console SPA (`/tenant/*`).
 * Strictly isolated from platform operations, `AdminConsoleClient`, `CapabilityGovernancePanel`,
 * `ModelOfferingsPanel`, `WorkspaceClient`, `studio.config.ts`, vertical plugin packs, and
 * `MonacoCodeView` so customer-facing deployments can run safely with `BFF_ENABLE_PLATFORM_API=0`.
 */
export function TenantConsoleApp() {
  return (
    <ThemeProvider>
      <TooltipProvider delayDuration={250}>
        <I18nProvider>
          <ShellConfigProvider
            branding={TENANT_CONSOLE_BRANDING}
            currentApp="tenant-console"
            navigation={[
              { id: 'workspace', href: '/chat', label: 'Workspace', external: true },
              { id: 'tenant', href: '/tenant', label: 'Tenant Console' },
              { id: 'admin', href: '/admin', label: 'Control Plane', external: true },
            ]}
            workspaceUrl="/chat"
          >
            <Routes>
              <Route path="/" element={<TenantConsoleRoute />} />
              <Route path="/grants" element={<TenantConsoleRoute initialTab="tenant-grants" />} />
              <Route path="/modules" element={<TenantConsoleRoute initialTab="tenant-modules" />} />
              <Route path="/capabilities" element={<TenantConsoleRoute initialTab="tenant-capabilities" />} />
              <Route path="/sandboxes" element={<TenantConsoleRoute initialTab="tenant-sandboxes" />} />
              <Route path="/preview" element={<TenantConsoleRoute initialTab="tenant-preview" />} />
              <Route path="/applications" element={<TenantConsoleRoute initialTab="tenant-applications" />} />
              <Route path="/snapshots" element={<TenantConsoleRoute initialTab="tenant-audit" />} />
              <Route path="/api-docs" element={<TenantConsoleRoute initialTab="tenant-api-docs" />} />
              <Route path="*" element={<TenantConsoleRoute />} />
            </Routes>
            <Toaster />
          </ShellConfigProvider>
        </I18nProvider>
      </TooltipProvider>
    </ThemeProvider>
  );
}
