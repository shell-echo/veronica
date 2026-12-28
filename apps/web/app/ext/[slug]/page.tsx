import React from 'react';
import Link from 'next/link';
import { cookies } from 'next/headers';
import studioConfig from '@/studio.config';
import {
  SESSION_COOKIE_NAME,
  evaluateSessionPolicyEviction,
  revokeSession,
  verifySignedSessionToken,
} from '@/server/auth/session';
import { bindTenantIdentityFromSession } from '@/server/veronica/identityBinding';
import { veronicaPlatformRequest, veronicaTenantRequest } from '@/server/veronica/client';
import { ExtensionSlugClient } from './ExtensionSlugClient';

export const dynamic = 'force-dynamic';

type PageProps = {
  params: Promise<{ slug: string }>;
};

export default async function ExtensionSlugServerPage({ params }: PageProps) {
  const { slug: rawSlug } = await params;
  const slug = typeof rawSlug === 'string' ? rawSlug.trim().toLowerCase() : '';
  const page = studioConfig.extensionPages.find((p) => p.slug === slug) ?? null;

  if (!page) {
    return (
      <main className="mx-auto flex min-h-[60vh] max-w-xl flex-col items-center justify-center p-8 text-center">
        <div className="w-full rounded-lg border border-destructive/40 bg-destructive/5 p-6">
          <h1 className="text-base font-semibold text-foreground">Extension Page Not Found</h1>
          <p className="mt-2 font-mono text-xs text-muted-foreground">/ext/{slug || '--'}</p>
          <Link
            href="/workspace"
            className="mt-4 inline-flex h-8 items-center rounded-md border px-3 text-xs font-medium hover:bg-accent"
          >
            Return to Workspace
          </Link>
        </div>
      </main>
    );
  }

  // Server-side fail-closed authentication & RBAC check before rendering the extension page.
  const cookieStore = await cookies();
  const rawToken = cookieStore.get(SESSION_COOKIE_NAME)?.value;
  const session = verifySignedSessionToken(rawToken);
  if (!session) {
    return (
      <main className="mx-auto flex min-h-[60vh] max-w-xl flex-col items-center justify-center p-8 text-center">
        <div className="w-full rounded-lg border bg-card p-6 shadow-xs">
          <h1 className="text-base font-semibold text-foreground">Authentication Required</h1>
          <p className="mt-2 text-xs text-muted-foreground">
            Sign in through Veronica Studio before accessing governed extension routes.
          </p>
          <Link
            href="/workspace"
            className="mt-4 inline-flex h-8 items-center rounded-md bg-primary px-3 text-xs font-medium text-primary-foreground"
          >
            Sign In
          </Link>
        </div>
      </main>
    );
  }

  let allowed = false;
  let sessionEvicted = false;
  try {
    const identity = bindTenantIdentityFromSession(session);
    const [tRes, pRes] = await Promise.all([
      veronicaTenantRequest<Record<string, unknown>>(identity, 'GET', '/rbac/whoami'),
      veronicaPlatformRequest<Record<string, unknown>>(identity.principalId, 'GET', '/whoami'),
    ]);
    const tenantArchived = tRes.status === 410;
    const tenantWhoami = !tenantArchived && tRes.ok ? tRes.data : null;
    const platformWhoami = pRes.ok ? pRes.data : null;
    const policyEval = evaluateSessionPolicyEviction(session, tenantWhoami, platformWhoami, {
      tenantArchived,
    });
    if (policyEval.shouldEvict) {
      revokeSession(session.sessionId, session.expiresAt);
      sessionEvicted = true;
      allowed = false;
    } else if (!tenantArchived) {
      const tenantPerms = Array.isArray(tenantWhoami?.permissions) ? tenantWhoami.permissions : [];
      const platformPerms = Array.isArray(platformWhoami?.permissions) ? platformWhoami.permissions : [];
      const allPerms = new Set<string>([
        ...tenantPerms.filter((p): p is string => typeof p === 'string'),
        ...platformPerms.filter((p): p is string => typeof p === 'string'),
      ]);
      allowed = allPerms.has(page.permission);
    }
  } catch {
    allowed = false;
  }

  if (sessionEvicted) {
    return (
      <main className="mx-auto flex min-h-[60vh] max-w-xl flex-col items-center justify-center p-8 text-center">
        <div className="w-full rounded-lg border bg-card p-6 shadow-xs">
          <h1 className="text-base font-semibold text-foreground">Session Expired or Policy Updated</h1>
          <p className="mt-2 text-xs text-muted-foreground">
            Sign in again to refresh your workspace permissions before accessing governed extension routes.
          </p>
          <Link
            href="/workspace"
            className="mt-4 inline-flex h-8 items-center rounded-md bg-primary px-3 text-xs font-medium text-primary-foreground"
          >
            Sign In
          </Link>
        </div>
      </main>
    );
  }

  if (!allowed) {
    return (
      <main className="mx-auto flex min-h-[60vh] max-w-xl flex-col items-center justify-center p-8 text-center">
        <div className="w-full rounded-lg border border-destructive/40 bg-destructive/5 p-6">
          <h1 className="text-base font-semibold text-foreground">Access Denied (Fail-Closed)</h1>
          <p className="mt-2 font-mono text-xs text-muted-foreground">
            required_permission={page.permission}
          </p>
          <Link
            href="/workspace"
            className="mt-4 inline-flex h-8 items-center rounded-md border px-3 text-xs font-medium hover:bg-accent"
          >
            Return to Workspace
          </Link>
        </div>
      </main>
    );
  }

  return <ExtensionSlugClient slug={page.slug} />;
}
