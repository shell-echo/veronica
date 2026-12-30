import React from 'react';
import { Route, Routes } from 'react-router';
import { I18nProvider } from '@/lib/i18n/I18nProvider';
import { ThemeProvider } from '@/lib/theme/ThemeProvider';
import { CONTROL_PLANE_BRANDING, ShellConfigProvider } from '@/lib/shellConfig';
import { TooltipProvider } from '@/components/ui/tooltip';
import { Toaster } from '@/components/ui/toaster';
import { StudioShell } from '@/components/navigation/StudioShell';
import { AdminConsoleClient, type AdminTab } from '@/components/admin/AdminConsoleClient';

function AdminConsoleRoute({ initialTab }: { initialTab?: AdminTab }) {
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
 * Independent Enterprise Control Plane SPA (`/admin/*`).
 * Strictly decoupled from `WorkspaceClient`, `studio.config.ts`, vertical plugin packs,
 * and `MonacoCodeView`; discovers app UI capabilities via `GET /api/config/ui-capabilities`.
 */
export function ControlPlaneApp() {
  return (
    <ThemeProvider>
      <TooltipProvider delayDuration={250}>
        <I18nProvider>
          <ShellConfigProvider
            branding={CONTROL_PLANE_BRANDING}
            navigation={[
              { id: 'workspace', href: '/chat', label: 'Workspace', external: true },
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
              <Route path="/grants" element={<AdminConsoleRoute initialTab="tenant-grants" />} />
              <Route path="/modules" element={<AdminConsoleRoute initialTab="tenant-modules" />} />
              <Route path="/tenant-capabilities" element={<AdminConsoleRoute initialTab="tenant-capabilities" />} />
              <Route path="/sandboxes" element={<AdminConsoleRoute initialTab="tenant-sandboxes" />} />
              <Route path="/preview" element={<AdminConsoleRoute initialTab="tenant-preview" />} />
              <Route path="/applications" element={<AdminConsoleRoute initialTab="tenant-applications" />} />
              <Route path="/snapshots" element={<AdminConsoleRoute initialTab="tenant-audit" />} />
              <Route path="*" element={<AdminConsoleRoute />} />
            </Routes>
            <Toaster />
          </ShellConfigProvider>
        </I18nProvider>
      </TooltipProvider>
    </ThemeProvider>
  );
}
