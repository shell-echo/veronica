import { createHash, createHmac, randomBytes, timingSafeEqual } from 'node:crypto';
import { parseCookieHeader } from './session.ts';

export const OIDC_TX_COOKIE_NAME = 'veronica_oidc_tx';
const OIDC_TX_TTL_SECONDS = 10 * 60;

export interface OidcTransaction {
  state: string;
  nonce: string;
  codeVerifier: string;
  expiresAt: number;
}

function getTxSecret(): Buffer {
  const raw = process.env.STUDIO_SESSION_SECRET?.trim() || process.env.VERONICA_INTERSERVICE_SECRET?.trim();
  if (!raw || raw.length < 16) {
    throw new Error('studio-session-secret-unconfigured');
  }
  return createHmac('sha256', Buffer.from('veronica-studio-oidc-tx-v1', 'utf8'))
    .update(Buffer.from(raw, 'utf8'))
    .digest();
}

export function generatePkcePair(): { codeVerifier: string; codeChallenge: string } {
  const codeVerifier = randomBytes(32).toString('base64url');
  const codeChallenge = createHash('sha256').update(codeVerifier, 'ascii').digest('base64url');
  return { codeVerifier, codeChallenge };
}

export function createOidcTransaction(secretOverride?: Buffer): {
  tx: OidcTransaction;
  codeChallenge: string;
  cookieHeader: string;
} {
  const { codeVerifier, codeChallenge } = generatePkcePair();
  const tx: OidcTransaction = {
    state: randomBytes(16).toString('base64url'),
    nonce: randomBytes(16).toString('base64url'),
    codeVerifier,
    expiresAt: Math.floor(Date.now() / 1000) + OIDC_TX_TTL_SECONDS,
  };
  const payloadB64 = Buffer.from(JSON.stringify(tx), 'utf8').toString('base64url');
  const secret = secretOverride ?? getTxSecret();
  const sig = createHmac('sha256', secret).update(payloadB64).digest('base64url');
  const token = `${payloadB64}.${sig}`;
  const isProdSecure = process.env.NODE_ENV === 'production' && process.env.STUDIO_ALLOW_INSECURE_HTTP_COOKIE !== '1';
  const parts = [
    `${OIDC_TX_COOKIE_NAME}=${encodeURIComponent(token)}`,
    'Path=/api/auth/oidc',
    'HttpOnly',
    'SameSite=Lax',
    `Max-Age=${OIDC_TX_TTL_SECONDS}`,
  ];
  if (isProdSecure) parts.push('Secure');
  return { tx, codeChallenge, cookieHeader: parts.join('; ') };
}

export function verifyOidcTransactionFromRequest(
  request: Request,
  secretOverride?: Buffer,
  nowSeconds?: number,
): OidcTransaction | null {
  const cookies = parseCookieHeader(request.headers.get('cookie'));
  const token = cookies[OIDC_TX_COOKIE_NAME];
  if (!token) return null;
  const dot = token.indexOf('.');
  if (dot <= 0 || dot !== token.lastIndexOf('.')) return null;
  const payloadB64 = token.slice(0, dot);
  const sig = token.slice(dot + 1);
  let secret: Buffer;
  try {
    secret = secretOverride ?? getTxSecret();
  } catch {
    return null;
  }
  const expected = createHmac('sha256', secret).update(payloadB64).digest('base64url');
  const a = Buffer.from(sig, 'utf8');
  const b = Buffer.from(expected, 'utf8');
  if (a.length !== b.length || !timingSafeEqual(a, b)) return null;
  try {
    const parsed = JSON.parse(Buffer.from(payloadB64, 'base64url').toString('utf8')) as OidcTransaction;
    const now = nowSeconds ?? Math.floor(Date.now() / 1000);
    if (!parsed || typeof parsed.state !== 'string' || typeof parsed.nonce !== 'string' || typeof parsed.codeVerifier !== 'string') {
      return null;
    }
    if (typeof parsed.expiresAt !== 'number' || parsed.expiresAt <= now) return null;
    return parsed;
  } catch {
    return null;
  }
}

export function buildClearOidcTransactionCookieHeader(): string {
  const isProdSecure = process.env.NODE_ENV === 'production' && process.env.STUDIO_ALLOW_INSECURE_HTTP_COOKIE !== '1';
  const parts = [`${OIDC_TX_COOKIE_NAME}=`, 'Path=/api/auth/oidc', 'HttpOnly', 'SameSite=Lax', 'Max-Age=0'];
  if (isProdSecure) parts.push('Secure');
  return parts.join('; ');
}
