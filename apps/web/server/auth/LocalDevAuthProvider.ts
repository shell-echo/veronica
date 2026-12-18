import type { AuthPersonaHint, AuthProvider, LoginInput, VerifiedIdentity } from './AuthProvider';

const SAFE_ID_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/;

export const DEFAULT_DEV_PERSONAS: AuthPersonaHint[] = [
  {
    id: 'platform-admin',
    label: 'Platform Admin + Tenant Admin',
    description: 'Full access to Platform Control Plane (Tenants, Dynamic RBAC, Budget Recovery) & Acme Workspace',
    tenantId: 'acme',
    principalId: 'plat-admin',
    badge: 'Platform + Tenant',
  },
  {
    id: 'tenant-admin',
    label: 'Tenant Admin (Alice)',
    description: 'Manage Acme BP03 Grants, B08 Governed Modules, Sessions & Audit Snapshots',
    tenantId: 'acme',
    principalId: 'alice',
    badge: 'Tenant Admin',
  },
  {
    id: 'agent-operator',
    label: 'Agent Operator (Bob)',
    description: 'End-User Workspace: run streaming chats, branch conversations, inspect tools & erase own sessions',
    tenantId: 'acme',
    principalId: 'bob',
    badge: 'Workspace User',
  },
  {
    id: 'auditor',
    label: 'Compliance Auditor (Carol)',
    description: 'Read-only metadata & audit snapshots with zero plaintext cross-principal leakage',
    tenantId: 'acme',
    principalId: 'carol',
    badge: 'Read-Only Auditor',
  },
];

/**
 * Local development AuthProvider.
 *
 * Explicitly restricted to development/demo mode (`STUDIO_AUTH_MODE=local-dev`).
 * Downstream teams replace this with `createOidcAuthProvider()` or a custom `AuthProvider`
 * in `studio.config.ts` without modifying any BFF route or signing code.
 */
export function createLocalDevAuthProvider(personas: AuthPersonaHint[] = DEFAULT_DEV_PERSONAS): AuthProvider {
  const requiredPasscode = process.env.STUDIO_DEV_PASSCODE?.trim() || '';

  return {
    id: 'local-dev',
    displayName: 'Local Development Personas (Dev Mode)',
    isDevelopmentMode: true,

    listPersonas() {
      return personas;
    },

    async authenticate(input: LoginInput): Promise<VerifiedIdentity> {
      if (process.env.NODE_ENV === 'production' && process.env.STUDIO_ENABLE_LOCAL_DEV_AUTH !== '1') {
        throw new Error('local-dev-auth-disabled-in-production');
      }
      if (requiredPasscode && input.password !== requiredPasscode) {
        throw new Error('invalid-dev-passcode');
      }
      if (input.personaId) {
        const match = personas.find((p) => p.id === input.personaId);
        if (!match) {
          throw new Error('unknown-dev-persona');
        }
        return {
          tenantId: match.tenantId,
          principalId: match.principalId,
          displayName: match.label,
          email: `${match.principalId}@${match.tenantId}.local`,
          provider: 'local-dev',
        };
      }
      const tenantId = (input.tenantId ?? '').trim();
      const principalId = (input.principalId ?? '').trim();
      if (!SAFE_ID_RE.test(tenantId) || !SAFE_ID_RE.test(principalId) || tenantId.includes('..') || principalId.includes('..')) {
        throw new Error('invalid-tenant-or-principal-id');
      }
      return {
        tenantId,
        principalId,
        displayName: `${principalId} (${tenantId})`,
        email: `${principalId}@${tenantId}.local`,
        provider: 'local-dev',
      };
    },
  };
}
