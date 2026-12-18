import { createHash, createHmac, createPrivateKey, randomBytes, sign as cryptoSign } from 'node:crypto';

export type VeronicaSignerConfig =
  | {
      mode: 'hmac';
      secret: string;
    }
  | {
      mode: 'ed25519';
      keyId: string;
      /** Raw 32-byte Ed25519 seed as 64-char hex or PKCS#8 PEM string. */
      privateKey: string;
    };

export interface SignRequestInput {
  method: string;
  /** Full path including query string, e.g. `/v1/platform/tenants?state=active`. */
  path: string;
  body: Buffer | Uint8Array | string;
  /** Headers to bind into X-Veronica-Signed-Headers (e.g. X-Veronica-Tenant-Id, X-Veronica-Principal-Id). */
  boundHeaders: Record<string, string>;
  nowSeconds?: number;
  nonce?: string;
}

const ED25519_PKCS8_PREFIX = Buffer.from('302e020100300506032b657004220420', 'hex');

function normalizeBody(body: Buffer | Uint8Array | string): Buffer {
  if (typeof body === 'string') {
    return Buffer.from(body, 'utf8');
  }
  return Buffer.from(body);
}

function toEd25519KeyObject(privateKey: string) {
  const trimmed = privateKey.trim();
  if (trimmed.includes('BEGIN PRIVATE KEY')) {
    return createPrivateKey(trimmed);
  }
  if (/^[0-9a-fA-F]{64}$/.test(trimmed)) {
    const raw = Buffer.from(trimmed, 'hex');
    const der = Buffer.concat([ED25519_PKCS8_PREFIX, raw]);
    return createPrivateKey({ key: der, format: 'der', type: 'pkcs8' });
  }
  throw new Error('veronica-ed25519-invalid-private-key');
}

/**
 * Compute Veronica `X-Veronica-Sig-Version: 2` canonical headers using only Node built-in `node:crypto`.
 *
 * Byte-for-byte compatible with Python `veronica.multi_process_topology._canonical_sig_input`
 * (HMAC-SHA256) and `veronica.adapters.ed25519_boundary.canonical_ed25519_signing_input` (Ed25519).
 */
export function signVeronicaV2Headers(
  config: VeronicaSignerConfig,
  input: SignRequestInput,
): Record<string, string> {
  const method = input.method.toUpperCase();
  const timestamp = String(
    input.nowSeconds !== undefined ? Math.trunc(input.nowSeconds) : Math.floor(Date.now() / 1000),
  );
  const nonce = input.nonce ?? randomBytes(16).toString('hex');
  const bodyBuf = normalizeBody(input.body);
  const bodySha = createHash('sha256').update(bodyBuf).digest('hex');

  const normalizedExtra: Record<string, string> = {};
  for (const [rawKey, rawVal] of Object.entries(input.boundHeaders)) {
    const lk = rawKey.trim().toLowerCase();
    if (!lk) continue;
    normalizedExtra[lk] = String(rawVal).trim();
  }
  const declaredSorted = Object.keys(normalizedExtra).sort();
  if (declaredSorted.length === 0) {
    throw new Error('veronica-signer-bound-headers-required');
  }
  const signedHeadersValue = declaredSorted.join(',');

  const v2BoundMap: Record<string, string> = {
    'x-veronica-sig-version': '2',
    'x-veronica-signed-headers': signedHeadersValue,
    ...normalizedExtra,
  };
  const boundKeys = Object.keys(v2BoundMap).sort();

  const outHeaders: Record<string, string> = {
    'X-Veronica-Sig-Version': '2',
    'X-Veronica-Signed-Headers': signedHeadersValue,
    'X-Veronica-Timestamp': timestamp,
    'X-Veronica-Nonce': nonce,
    ...input.boundHeaders,
  };

  if (config.mode === 'hmac') {
    if (!config.secret || config.secret.length < 16) {
      throw new Error('veronica-hmac-secret-invalid');
    }
    const lines = [
      'veronica-hmac-req-v2',
      method,
      input.path,
      timestamp,
      nonce,
      bodySha,
      ...boundKeys.map((k) => `${k}:${v2BoundMap[k]}`),
    ];
    const sig = createHmac('sha256', Buffer.from(config.secret, 'utf8'))
      .update(Buffer.from(lines.join('\n'), 'utf8'))
      .digest('hex');
    outHeaders['X-Veronica-Signature'] = `sha256:${sig}`;
    return outHeaders;
  }

  if (!config.keyId || !/^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/.test(config.keyId)) {
    throw new Error('veronica-ed25519-invalid-key-id');
  }
  const keyObj = toEd25519KeyObject(config.privateKey);
  const lines = [
    'veronica-ed25519-req-v2',
    config.keyId,
    method,
    input.path,
    timestamp,
    nonce,
    bodySha,
    ...boundKeys.map((k) => `${k}:${v2BoundMap[k]}`),
  ];
  const sigHex = cryptoSign(null, Buffer.from(lines.join('\n'), 'utf8'), keyObj).toString('hex');
  outHeaders['X-Veronica-Key-Id'] = config.keyId;
  outHeaders['X-Veronica-Ed25519-Signature'] = sigHex;
  return outHeaders;
}

export function resolveSignerFromEnv(env: NodeJS.ProcessEnv = process.env): VeronicaSignerConfig {
  const edKey = env.VERONICA_ED25519_PRIVATE_KEY?.trim();
  const edKeyId = env.VERONICA_ED25519_KEY_ID?.trim();
  if (edKey && edKeyId) {
    return { mode: 'ed25519', keyId: edKeyId, privateKey: edKey };
  }
  const hmacSecret = env.VERONICA_INTERSERVICE_SECRET?.trim() ?? '';
  if (hmacSecret.length >= 16) {
    return { mode: 'hmac', secret: hmacSecret };
  }
  throw new Error(
    'veronica-signer-unconfigured: set VERONICA_INTERSERVICE_SECRET (>=16 chars) or VERONICA_ED25519_KEY_ID + VERONICA_ED25519_PRIVATE_KEY',
  );
}
