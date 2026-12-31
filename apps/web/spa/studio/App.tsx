import React, { Suspense, lazy, useEffect, useState } from 'react';
import { Link, Navigate, Route, Routes, useParams } from 'react-router';
import studioConfig from '@/studio.config';
import { I18nProvider } from '@/lib/i18n/I18nProvider';
import { ThemeProvider } from '@/lib/theme/ThemeProvider';
import { ShellConfigProvider } from '@/lib/shellConfig';
import { apiJson, type SessionInfoResponse } from '@/lib/studioApi';
import { TooltipProvider } from '@/components/ui/tooltip';
import { Toaster } from '@/components/ui/toaster';
import { StudioShell } from '@/components/navigation/StudioShell';
import { WorkspaceClient } from '@/components/workspace/WorkspaceClient';
import { MonacoCodeView } from '@/components/workspace/MonacoCodeView';
import { PreviewCodeEditorProvider } from '@/components/preview/PreviewCodeEditorContext';

const LazyExtensionSlugClient = lazy(() => import('@/components/extensions/ExtensionSlugClient'));

const SESSION_ID_RE = /^[A-Za-z0-9._-]{1,128}$/;
const PROJECT_ID_RE = /^[A-Za-z0-9._:-]{1,96}$/;

function sanitizeParam(raw: string | undefined, pattern: RegExp): string {
  if (typeof raw !== 'string') return '';
  try {
    const decoded = decodeURIComponent(raw).trim();
    return pattern.test(decoded) ? decoded : '';
  } catch {
    return '';
  }
}

function ChatRouteView() {
  const { sessionId } = useParams<{ sessionId?: string }>();
  const initialSessionId = sanitizeParam(sessionId, SESSION_ID_RE);

  return (
    <StudioShell viewportLock hideHeaderAccountMenu insetSidebar>
      {({ sessionInfo, refreshSession, logout }) => (
        <WorkspaceClient
          sessionInfo={sessionInfo}
          onRefreshSession={refreshSession}
          onLogout={logout}
          initialSessionId={initialSessionId}
        />
      )}
    </StudioShell>
  );
}

function ProjectsRouteView() {
  const { projectId } = useParams<{ projectId?: string }>();
  const initialProjectId = sanitizeParam(projectId, PROJECT_ID_RE);

  return (
    <StudioShell viewportLock hideHeaderAccountMenu insetSidebar>
      {({ sessionInfo, refreshSession, logout }) => (
        <WorkspaceClient
          initialView="projects"
          initialProjectId={initialProjectId}
          sessionInfo={sessionInfo}
          onRefreshSession={refreshSession}
          onLogout={logout}
        />
      )}
    </StudioShell>
  );
}

function CapabilitiesRouteView() {
  return (
    <StudioShell viewportLock hideHeaderAccountMenu insetSidebar>
      {({ sessionInfo, refreshSession, logout }) => (
        <WorkspaceClient
          initialView="capabilities"
          sessionInfo={sessionInfo}
          onRefreshSession={refreshSession}
          onLogout={logout}
        />
      )}
    </StudioShell>
  );
}

function LibraryRouteView() {
  return (
    <StudioShell viewportLock hideHeaderAccountMenu insetSidebar>
      {({ sessionInfo, refreshSession, logout }) => (
        <WorkspaceClient
          initialView="library"
          sessionInfo={sessionInfo}
          onRefreshSession={refreshSession}
          onLogout={logout}
        />
      )}
    </StudioShell>
  );
}

type ExtensionGuardState =
  | { status: 'checking' }
  | { status: 'not-found'; slug: string }
  | { status: 'unauthenticated' }
  | { status: 'denied'; permission: string }
  | { status: 'allowed'; slug: string };

/**
 * Fail-closed client route guard for governed `/ext/:slug` pages.
 * Verifies `/api/auth/session` authentication AND required RBAC permission BEFORE
 * lazy-importing or mounting any extension page component.
 */
function ExtensionRouteGuard() {
  const { slug: rawSlug } = useParams<{ slug?: string }>();
  const slug = typeof rawSlug === 'string' ? rawSlug.trim().toLowerCase() : '';
  const page = studioConfig.extensionPages.find((p) => p.slug === slug) ?? null;

  const [guard, setGuard] = useState<ExtensionGuardState>(() =>
    page ? { status: 'checking' } : { status: 'not-found', slug },
  );

  useEffect(() => {
    if (!page) {
      setGuard({ status: 'not-found', slug });
      return;
    }
    let cancelled = false;
    setGuard({ status: 'checking' });

    void apiJson<SessionInfoResponse>('/api/auth/session').then((res) => {
      if (cancelled) return;
      if (!res.ok || !res.data.authenticated) {
        setGuard({ status: 'unauthenticated' });
        return;
      }
      const allPerms = new Set<string>([
        ...(res.data.tenantPermissions ?? []),
        ...(res.data.platformPermissions ?? []),
      ]);
      if (!allPerms.has(page.permission)) {
        setGuard({ status: 'denied', permission: page.permission });
        return;
      }
      setGuard({ status: 'allowed', slug: page.slug });
    });

    return () => {
      cancelled = true;
    };
  }, [page, slug]);

  if (guard.status === 'checking') {
    return (
      <main
        role="status"
        aria-live="polite"
        className="mx-auto flex min-h-[60vh] max-w-xl flex-col items-center justify-center p-8"
      >
        <div className="w-full space-y-3 rounded-lg border bg-card p-6">
          <div className="h-4 w-44 animate-pulse rounded bg-muted/70" />
          <div className="h-3 w-64 animate-pulse rounded bg-muted/50" />
        </div>
      </main>
    );
  }

  if (guard.status === 'not-found') {
    return (
      <main className="mx-auto flex min-h-[60vh] max-w-xl flex-col items-center justify-center p-8 text-center">
        <div className="w-full rounded-lg border border-destructive/40 bg-destructive/5 p-6">
          <h1 className="text-base font-semibold text-foreground">Extension Page Not Found</h1>
          <p className="mt-2 font-mono text-xs text-muted-foreground">/ext/{guard.slug || '--'}</p>
          <Link
            to="/workspace"
            className="mt-4 inline-flex h-8 items-center rounded-md border px-3 text-xs font-medium hover:bg-accent"
          >
            Return to Workspace
          </Link>
        </div>
      </main>
    );
  }

  if (guard.status === 'unauthenticated') {
    return (
      <main className="mx-auto flex min-h-[60vh] max-w-xl flex-col items-center justify-center p-8 text-center">
        <div className="w-full rounded-lg border bg-card p-6 shadow-xs">
          <h1 className="text-base font-semibold text-foreground">Authentication Required</h1>
          <p className="mt-2 text-xs text-muted-foreground">
            Sign in through Veronica Studio before accessing governed extension routes.
          </p>
          <Link
            to="/workspace"
            className="mt-4 inline-flex h-8 items-center rounded-md bg-primary px-3 text-xs font-medium text-primary-foreground"
          >
            Sign In
          </Link>
        </div>
      </main>
    );
  }

  if (guard.status === 'denied') {
    return (
      <main className="mx-auto flex min-h-[60vh] max-w-xl flex-col items-center justify-center p-8 text-center">
        <div className="w-full rounded-lg border border-destructive/40 bg-destructive/5 p-6">
          <h1 className="text-base font-semibold text-foreground">Access Denied (Fail-Closed)</h1>
          <p className="mt-2 font-mono text-xs text-muted-foreground">
            required_permission={guard.permission}
          </p>
          <Link
            to="/workspace"
            className="mt-4 inline-flex h-8 items-center rounded-md border px-3 text-xs font-medium hover:bg-accent"
          >
            Return to Workspace
          </Link>
        </div>
      </main>
    );
  }

  return (
    <Suspense fallback={null}>
      <LazyExtensionSlugClient slug={guard.slug} />
    </Suspense>
  );
}

export function StudioApp() {
  useEffect(() => {
    document.title = studioConfig.branding.productName;
    const rootStyle = document.documentElement.style;
    for (const [k, v] of Object.entries(studioConfig.themeTokens ?? {})) {
      if (typeof v === 'string') {
        rootStyle.setProperty(k, v);
      }
    }
  }, []);

  const studioNavigation = (() => {
    const mapped = studioConfig.navigation.map((item) => ({
      ...item,
      external: item.id === 'admin' || item.id === 'tenant',
    }));
    if (!mapped.some((item) => item.id === 'tenant')) {
      const adminIdx = mapped.findIndex((item) => item.id === 'admin');
      const tenantEntry = {
        id: 'tenant',
        href: '/tenant',
        label: 'Tenant Console',
        external: true,
      };
      if (adminIdx >= 0) {
        mapped.splice(adminIdx, 0, tenantEntry);
      } else {
        mapped.push(tenantEntry);
      }
    }
    return mapped;
  })();

  return (
    <ThemeProvider>
      <TooltipProvider delayDuration={250}>
        <I18nProvider overrides={studioConfig.i18nOverrides}>
          <ShellConfigProvider
            branding={studioConfig.branding}
            navigation={studioNavigation}
            currentApp="studio"
            workspaceUrl="/chat"
          >
            <PreviewCodeEditorProvider component={MonacoCodeView}>
              <Routes>
                <Route path="/" element={<Navigate to="/chat" replace />} />
                <Route path="/chat" element={<ChatRouteView />} />
                <Route path="/chat/:sessionId" element={<ChatRouteView />} />
                <Route path="/workspace" element={<ChatRouteView />} />
                <Route path="/projects" element={<ProjectsRouteView />} />
                <Route path="/projects/:projectId" element={<ProjectsRouteView />} />
                <Route path="/capabilities" element={<CapabilitiesRouteView />} />
                <Route path="/library" element={<LibraryRouteView />} />
                <Route path="/ext/:slug" element={<ExtensionRouteGuard />} />
                <Route path="*" element={<Navigate to="/chat" replace />} />
              </Routes>
              <Toaster />
            </PreviewCodeEditorProvider>
          </ShellConfigProvider>
        </I18nProvider>
      </TooltipProvider>
    </ThemeProvider>
  );
}
