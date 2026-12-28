import { resolveAuthProvider } from '@/server/auth/resolveAuthProvider';
import {
  buildClearSessionCookieHeader,
  deriveCsrfToken,
  evaluateSessionPolicyEviction,
  readSessionFromRequest,
  revokeSession,
} from '@/server/auth/session';
import { veronicaPlatformRequest, veronicaPublicFetch, veronicaTenantRequest } from '@/server/veronica/client';
import { bindTenantIdentityFromSession } from '@/server/veronica/identityBinding';
import { resolveHitlApprovalTools } from '@/studio.policy';

export const dynamic = 'force-dynamic';

export async function GET(request: Request) {
  const provider = resolveAuthProvider();
  const session = readSessionFromRequest(request);

  let health: Record<string, unknown> | null = null;
  let ready: Record<string, unknown> | null = null;
  try {
    const [h, r] = await Promise.all([
      veronicaPublicFetch<Record<string, unknown>>('/health'),
      veronicaPublicFetch<Record<string, unknown>>('/ready'),
    ]);
    health = h.ok ? h.data : null;
    ready = r.data;
  } catch {
    health = null;
    ready = null;
  }

  if (!session) {
    return Response.json(
      {
        authenticated: false,
        authProvider: {
          id: provider.id,
          displayName: provider.displayName,
          isDevelopmentMode: provider.isDevelopmentMode,
          personas: provider.listPersonas?.() ?? [],
        },
        health,
        ready,
      },
      { headers: { 'Cache-Control': 'no-store, private' } },
    );
  }

  const identity = bindTenantIdentityFromSession(session);
  const csrfToken = deriveCsrfToken(session);

  let tenantWhoami: Record<string, unknown> | null = null;
  let platformWhoami: Record<string, unknown> | null = null;
  let tenantArchived = false;
  try {
    const [tRes, pRes] = await Promise.all([
      veronicaTenantRequest<Record<string, unknown>>(identity, 'GET', '/rbac/whoami'),
      veronicaPlatformRequest<Record<string, unknown>>(identity.principalId, 'GET', '/whoami'),
    ]);
    if (tRes.status === 410) {
      tenantArchived = true;
    } else if (tRes.ok) {
      tenantWhoami = tRes.data;
    }
    if (pRes.ok) platformWhoami = pRes.data;
  } catch {
    // Upstream unreachable; surface cleanly via health=null
  }

  const tenantPermissions = Array.isArray(tenantWhoami?.permissions) ? tenantWhoami.permissions : [];
  const platformPermissions = Array.isArray(platformWhoami?.permissions) ? platformWhoami.permissions : [];
  const policyEval = evaluateSessionPolicyEviction(session, tenantWhoami, platformWhoami, {
    tenantArchived,
  });
  const livePolicyVersion = policyEval.livePolicyVersion;

  if (policyEval.shouldEvict) {
    revokeSession(session.sessionId, session.expiresAt);
    return Response.json(
      {
        authenticated: false,
        reason: policyEval.reason ?? 'rbac-policy-rotated',
        authProvider: {
          id: provider.id,
          displayName: provider.displayName,
          isDevelopmentMode: provider.isDevelopmentMode,
          personas: provider.listPersonas?.() ?? [],
        },
        health,
        ready,
      },
      {
        headers: {
          'Set-Cookie': buildClearSessionCookieHeader(),
          'Cache-Control': 'no-store, private',
        },
      },
    );
  }

  return Response.json(
    {
      authenticated: true,
      session: {
        tenantId: session.tenantId,
        principalId: session.principalId,
        displayName: session.displayName,
        email: session.email,
        provider: session.provider,
        expiresAt: session.expiresAt,
      },
      csrfToken,
      tenantPermissions,
      tenantRoles: Array.isArray(tenantWhoami?.roles) ? tenantWhoami.roles : [],
      tenantState: typeof tenantWhoami?.tenant_state === 'string' ? tenantWhoami.tenant_state : 'unregistered',
      rbacEnabled: Boolean(tenantWhoami?.rbac_enabled),
      platformPermissions,
      platformRoles: Array.isArray(platformWhoami?.roles) ? platformWhoami.roles : [],
      platformRbacConfigured: Boolean(platformWhoami?.platform_rbac_configured),
      policyVersion: livePolicyVersion,
      hitlApprovalTools: resolveHitlApprovalTools(process.env.STUDIO_HITL_APPROVAL_TOOLS),
      authProvider: {
        id: provider.id,
        displayName: provider.displayName,
        isDevelopmentMode: provider.isDevelopmentMode,
        personas: provider.listPersonas?.() ?? [],
      },
      health,
      ready,
    },
    { headers: { 'Cache-Control': 'no-store, private' } },
  );
}
