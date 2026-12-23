export const MAX_UPLOAD_BYTES = 16 * 1024 * 1024;
export const UPLOAD_CHUNK = 32 * 1024;

export async function transferUpload(
  file: File,
  send: (suffix: string, body: object, method?: 'DELETE') => Promise<Record<string, unknown>>,
  active: () => boolean,
) {
  if (file.size > MAX_UPLOAD_BYTES) throw new Error('upload-too-large');
  const bytes = new Uint8Array(await file.arrayBuffer());
  const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
  const spec = {
    filename: file.name.replace(/[^\p{L}\p{N}_.() -]/gu, '_') || 'upload.bin',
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
