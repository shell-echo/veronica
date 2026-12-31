import React, { useEffect } from 'react';
import { Route, Routes, useParams } from 'react-router';
import { I18nProvider } from '@/lib/i18n/I18nProvider';
import { ShellConfigProvider } from '@/lib/shellConfig';
import { ThemeProvider } from '@/lib/theme/ThemeProvider';
import { TooltipProvider } from '@/components/ui/tooltip';
import { Toaster } from '@/components/ui/toaster';
import { PublicShareViewer } from '@/components/share/PublicShareViewer';
import { PublicHandoffClient } from '@/components/handoff/PublicHandoffClient';

function PublicShareRoute() {
  const { token = '' } = useParams<{ token: string }>();
  useEffect(() => {
    document.title = 'Veronica Shared Preview';
  }, []);
  return <PublicShareViewer token={token} />;
}

function PublicHandoffRoute() {
  const { token = '' } = useParams<{ token: string }>();
  useEffect(() => {
    document.title = 'Veronica Media Handoff';
  }, []);
  return <PublicHandoffClient token={token} />;
}

function PublicSurfaceUnavailable() {
  return (
    <main className="flex min-h-screen items-center justify-center bg-background p-6 text-center">
      <div className="w-full max-w-md rounded-2xl border bg-card p-6 shadow-xs">
        <h1 className="text-base font-semibold text-foreground">Public Resource Unavailable</h1>
        <p className="mt-2 text-xs text-muted-foreground">
          The requested share or media handoff link is invalid or no longer active.
        </p>
      </div>
    </main>
  );
}

/**
 * Ultra-thin Public Surfaces SPA serving `/share/:token` and `/p/:token`.
 * Zero imports of `WorkspaceClient`, `AdminConsoleClient`, `studio.config`, or `MonacoCodeView`.
 */
export function PublicSurfacesApp() {
  return (
    <ThemeProvider>
      <TooltipProvider delayDuration={250}>
        <I18nProvider>
          <ShellConfigProvider>
            <Routes>
              <Route path="/share/:token" element={<PublicShareRoute />} />
              <Route path="/p/:token" element={<PublicHandoffRoute />} />
              <Route path="*" element={<PublicSurfaceUnavailable />} />
            </Routes>
            <Toaster />
          </ShellConfigProvider>
        </I18nProvider>
      </TooltipProvider>
    </ThemeProvider>
  );
}
