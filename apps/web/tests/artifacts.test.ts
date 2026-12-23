import test from 'node:test';
import assert from 'node:assert/strict';
import { currentDeliveries, deliveryPath, type Delivery } from '../lib/workspace/artifacts.ts';

const item = { delivery_id: 'd', revision_id: 'v', entry_id: 'tool', status: 'available' } as Delivery;
const catalog = { version: 2, active_leaf_id: 'answer', artifacts: [item, item] };
const active = new Set(['tool', 'answer']);

test('only current committed deliveries generate cards across replay and switches', () => {
  assert.deepEqual(currentDeliveries(catalog, 2, 'answer', active), [item]);
  assert.deepEqual(currentDeliveries(catalog, 3, 'answer', active), []);
  assert.deepEqual(currentDeliveries(catalog, 2, 'fork', active), []);
  assert.deepEqual(currentDeliveries(catalog, 2, 'answer', new Set(['answer'])), []);
  const code = { ...catalog, artifacts: [{ content: '```html\n<h1>demo</h1>\n```', entry_id: 'answer' } as unknown as Delivery] };
  assert.deepEqual(currentDeliveries(code, 2, 'answer', active), []);
});

test('full downloads and bounded previews use separate signed proxy routes', () => {
  assert.equal(deliveryPath('s', 'rev', 'content'), '/api/tenant/agent/sessions/s/artifacts/rev/content');
  assert.equal(deliveryPath('s', 'rev', 'preview'), '/api/tenant/agent/sessions/s/artifacts/rev/preview');
});

import { reconcileBranch, readSnapshot } from '../lib/workspace/artifacts.ts';

test('conflicts and lost switch replies discard stale state before reloading', async () => {
  for (const status of [409, 0, 502, 200]) {
    const events: string[] = [];
    const changed = await reconcileBranch({ ok: status === 200, status },
      () => events.push('clear'), async () => { events.push('reload'); });
    assert.deepEqual(events, ['clear', 'reload']);
    assert.equal(changed, status === 200);
  }
});

test('snapshot transport errors retry once and never restore a stale branch', async () => {
  let attempts = 0;
  const read = async () => {
    if (++attempts === 1) throw new Error('offline');
    return catalog;
  };
  assert.equal(await readSnapshot(read, () => false), catalog);
  attempts = 0;
  assert.equal(await readSnapshot(read, () => true), null);
  assert.equal(attempts, 1);
  assert.equal(await readSnapshot(async () => { throw new Error('offline'); }, () => false), null);
});

import { deliveryReceipt } from '../lib/workspace/artifacts.ts';

test('an assistant alias has no receipt and a different revision cannot borrow one', () => {
  assert.equal(deliveryReceipt({ ...item, description: '[r1]' }), null);
  const file = { ...item, sha256: 'hash', receipt: {
    alias: '[r1]', execution_id: 'e', tool_call_id: 'c', input_digest: 'args', output_digest: 'hash',
    revision_id: 'v', operation: 'sandbox-file-read', rule_version: 'rules', exit_code: 0,
  } };
  assert.equal(deliveryReceipt(file)?.alias, '[r1]');
  assert.equal(deliveryReceipt({ ...file, revision_id: 'different' }), null);
});

import { deliveryStates } from '../lib/workspace/artifacts.ts';

test('structure, vision and live download are separate decisions', () => {
  const file = { ...item, expires: 5, acceptance: 'passed' as const };
  assert.deepEqual(deliveryStates(file, 4999), { generated: true, structural: true, visual: null, downloadable: true });
  assert.deepEqual(deliveryStates({ ...file, visual_passed: true }, 5000),
    { generated: true, structural: true, visual: true, downloadable: false });
  assert.equal(deliveryStates({ ...file, status: 'revoked', visual_passed: true }, 1).downloadable, false);
});
