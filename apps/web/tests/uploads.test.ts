import test from 'node:test';
import assert from 'node:assert/strict';
import { transferUpload, UPLOAD_CHUNK } from '../lib/workspace/uploads.ts';

test('upload chunks preserve bytes and retry with the same business identity', async () => {
  const bytes = crypto.getRandomValues(new Uint8Array(65536));
  const file = new File([bytes, '中'], '中文报告.docx');
  const chunks: Buffer[] = [];
  const uid = 'up_' + 'a'.repeat(32);
  let init: object | undefined;
  const result = await transferUpload(file, async (suffix, body) => {
    assert.ok(Buffer.byteLength(JSON.stringify(body)) < 65536);
    if (!init) { init = body; throw new TypeError('network'); }
    if (!suffix) { assert.deepEqual(body, init); return { upload_id: uid }; }
    if (suffix.endsWith('/chunks')) {
      const { index, content_base64 } = body as { index: number; content_base64: string };
      assert.equal(index, chunks.length);
      const raw = Buffer.from(content_base64, 'base64');
      assert.ok(raw.length <= UPLOAD_CHUNK);
      chunks.push(raw);
      return {};
    }
    return { complete: true };
  }, () => true);
  assert.deepEqual(Buffer.concat(chunks), Buffer.from(await file.arrayBuffer()));
  assert.equal(result.complete, true);
});

test('a changed session cancels the unfinished transaction', async () => {
  let active = true;
  const calls: string[] = [];
  await assert.rejects(transferUpload(new File(['x'], 'a.txt'), async (_, __, method) => {
    calls.push(method ?? 'POST');
    active = false;
    return { upload_id: 'up_' + '1'.repeat(32) };
  }, () => active));
  assert.deepEqual(calls, ['POST', 'DELETE']);
});
