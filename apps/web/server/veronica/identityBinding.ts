import type { StudioSession } from '../auth/session';

const SAFE_SEGMENT_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$/;

export interface BoundTenantIdentity {
  readonly tenantId: string;
  readonly principalId: string;
}

/**
 * Single authoritative choke-point binding upstream Veronica identity strictly from a
 * verified BFF session cookie. Client-supplied `X-Veronica-*` headers are never trusted.
 */
export function bindTenantIdentityFromSession(
  session: StudioSession,
  requestedTenantId?: string | null,
): BoundTenantIdentity {
  if (requestedTenantId && requestedTenantId !== session.tenantId) {
    throw new Error('bff-cross-tenant-request-denied');
  }
  return {
    tenantId: session.tenantId,
    principalId: session.principalId,
  };
}

/**
 * Validate and normalize relative path segments before constructing an upstream Veronica URL.
 * Rejects path traversal (`..`), encoded slashes, empty segments, and control characters.
 */
export function sanitizeUpstreamSegments(segments: string[]): string[] {
  if (!Array.isArray(segments) || segments.length === 0 || segments.length > 12) {
    throw new Error('bff-invalid-upstream-path');
  }
  const clean: string[] = [];
  for (const raw of segments) {
    const seg = raw.trim();
    if (!seg || seg === '.' || seg === '..' || seg.includes('..') || !SAFE_SEGMENT_RE.test(seg)) {
      throw new Error(`bff-invalid-path-segment:${raw}`);
    }
    clean.push(seg);
  }
  return clean;
}
