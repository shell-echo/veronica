import test from 'node:test';
import assert from 'node:assert/strict';
import {
  MAX_UPLOAD_FILENAME_BYTES,
  sanitizeUploadFilename,
  transferUpload,
  UPLOAD_CHUNK,
} from '../lib/workspace/uploads.ts';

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

test('sanitizeUploadFilename enforces backend regex, NFC normalization, dot-name guards, and 160-byte UTF-8 cap while preserving extension', () => {
  assert.equal(sanitizeUploadFilename('中文报告.docx'), '中文报告.docx');
  assert.equal(sanitizeUploadFilename('cafe\u0301.pdf'), 'caf\u00e9.pdf');
  assert.equal(sanitizeUploadFilename(''), 'upload.bin');
  assert.equal(sanitizeUploadFilename('.'), 'upload.bin');
  assert.equal(sanitizeUploadFilename('..'), 'upload.bin');
  assert.equal(sanitizeUploadFilename(' . '), 'upload.bin');
  assert.equal(sanitizeUploadFilename(' .. '), 'upload.bin');
  assert.equal(sanitizeUploadFilename('   '), 'upload.bin');
  assert.equal(sanitizeUploadFilename('  report.pdf  '), 'report.pdf');
  assert.equal(sanitizeUploadFilename('a/b:c*d?.csv'), 'a_b_c_d_.csv');

  // 70 CJK characters = 210 UTF-8 bytes + '.xlsx' (5 bytes) -> truncated cleanly to <= 160 UTF-8 bytes preserving '.xlsx'
  const longChinese = `${'财'.repeat(70)}.xlsx`;
  const sanitized = sanitizeUploadFilename(longChinese);
  assert.ok(sanitized.endsWith('.xlsx'));
  assert.ok(Buffer.byteLength(sanitized, 'utf8') <= MAX_UPLOAD_FILENAME_BYTES);
  assert.ok(Buffer.byteLength(sanitized, 'utf8') >= MAX_UPLOAD_FILENAME_BYTES - 3);
});
