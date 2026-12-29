export const MAX_UPLOAD_BYTES = 16 * 1024 * 1024;
export const UPLOAD_CHUNK = 32 * 1024;
export const MAX_UPLOAD_FILENAME_BYTES = 160;

const utf8Encoder = new TextEncoder();

/**
 * Sanitize an upload filename to satisfy Veronica's backend upload contract:
 * - Normalizes NFD (e.g. macOS filenames) to NFC before character filtering
 * - Only Unicode letters/digits plus `_`, `.`, `(`, `)`, space, `-`
 * - Trims outer whitespace and rejects empty, `.`, `..` (falls back to `upload.bin`)
 * - Bounds total UTF-8 byte length to `MAX_UPLOAD_FILENAME_BYTES` (160 B) while preserving extension
 */
export function sanitizeUploadFilename(rawName: string): string {
  const normalized = typeof rawName === 'string' ? rawName.normalize('NFC') : String(rawName || '');
  const cleaned = normalized.replace(/[^\p{L}\p{N}_.() -]/gu, '_').trim();
  if (!cleaned || cleaned === '.' || cleaned === '..') {
    return 'upload.bin';
  }
  if (utf8Encoder.encode(cleaned).length <= MAX_UPLOAD_FILENAME_BYTES) {
    return cleaned;
  }

  const lastDot = cleaned.lastIndexOf('.');
  let ext = '';
  let stem = cleaned;
  if (lastDot > 0 && lastDot < cleaned.length - 1) {
    const candidateExt = cleaned.slice(lastDot);
    if (utf8Encoder.encode(candidateExt).length <= 32) {
      ext = candidateExt;
      stem = cleaned.slice(0, lastDot);
    }
  }

  const extBytes = utf8Encoder.encode(ext).length;
  const maxStemBytes = Math.max(1, MAX_UPLOAD_FILENAME_BYTES - extBytes);
  let out = '';
  let used = 0;
  for (const ch of Array.from(stem)) {
    const chBytes = utf8Encoder.encode(ch).length;
    if (used + chBytes > maxStemBytes) break;
    out += ch;
    used += chBytes;
  }
  const result = `${out.trimEnd()}${ext}`.trim();
  if (!result || result === '.' || result === '..') {
    return 'upload.bin';
  }
  return result;
}

export async function transferUpload(
  file: File,
  send: (suffix: string, body: object, method?: 'DELETE') => Promise<Record<string, unknown>>,
  active: () => boolean,
) {
  if (file.size > MAX_UPLOAD_BYTES) throw new Error('upload-too-large');
  const bytes = new Uint8Array(await file.arrayBuffer());
  const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
  const spec = {
    filename: sanitizeUploadFilename(file.name),
    sha256: Array.from(digest, b => b.toString(16).padStart(2, '0')).join(''),
    size: bytes.length, idempotency_key: crypto.randomUUID(),
  };
  const post = async (suffix: string, body: object) => {
    if (!active()) throw new Error('upload-cancelled');
    try {
      return await send(suffix, body);
    } catch (error) {
      if (!active() || !(error instanceof TypeError)) throw error;
      return send(suffix, body);
    }
  };
  const { upload_id } = await post('', spec);
  if (typeof upload_id !== 'string' || !/^up_[a-f0-9]{32}$/.test(upload_id)) throw new Error('invalid-upload-id');
  const path = '/' + upload_id;
  try {
    for (let start = 0; start < bytes.length; start += UPLOAD_CHUNK) {
      const part = bytes.subarray(start, start + UPLOAD_CHUNK);
      await post(path + '/chunks', { index: start / UPLOAD_CHUNK, content_base64: btoa(String.fromCharCode(...part)) });
    }
    return await post(path + '/complete', {});
  } catch (error) {
    await send(path, {}, 'DELETE').catch(() => undefined);
    throw error;
  }
}
