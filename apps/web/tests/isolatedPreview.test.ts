import test from 'node:test';
import assert from 'node:assert/strict';
import { previewServer } from '../scripts/preview-server.ts';

test('isolated origin rejects credentials and sends restrictive response policy', async () => {
  const server = previewServer('https://studio.example.org');
  await new Promise<void>(resolve => server.listen(0, '127.0.0.1', resolve));
  try {
    const url = 'http://127.0.0.1:' + (server.address() as { port: number }).port + '/frame';
    const frame = await fetch(url);
    assert.equal(frame.status, 200);
    const policy = frame.headers.get('content-security-policy') ?? '';
    for (const directive of ["default-src 'none'", "connect-src 'none'", "frame-src 'none'", "object-src 'none'",
      'sandbox allow-scripts', 'frame-ancestors https://studio.example.org']) assert.ok(policy.includes(directive));
    assert.ok(!policy.includes('allow-same-origin'));
    assert.equal((await fetch(url, { headers: { Cookie: 'test=1' } })).status, 403);
    assert.equal((await fetch(url, { headers: { Authorization: 'test' } })).status, 403);
  } finally { server.close(); }
});
