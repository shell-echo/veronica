import { test } from 'node:test';
import assert from 'node:assert/strict';
import { reconcileTurn, formatTokenCount, advanceUsage, startUsage, usageDisplay } from '../lib/workspace/contextInsights.ts';

test('estimates live output once regardless of chunk boundaries, then reconciles multiple calls', () => {
  const start = advanceUsage(startUsage('a'), 'turn_start', { estimated_input: 120 });
  const combined = advanceUsage(start, 'text_delta', { delta: '你好world' });
  const split = advanceUsage(advanceUsage(start, 'text_delta', { delta: '你好' }), 'text_delta', { delta: 'world' });
  assert.deepEqual(usageDisplay(combined), { input: 120, output: 4, total: 124, estimated: true });
  assert.deepEqual(usageDisplay(split), usageDisplay(combined));
  const one = { calls: 1, input: 128, output: 6, total: 134 };
  const first = advanceUsage(split, 'turn_end', { turn_usage: one });
  assert.equal(usageDisplay(first).estimated, false);
  assert.deepEqual(advanceUsage(first, 'turn_end', { turn_usage: one }), first);
  const second = advanceUsage(first, 'turn_start', { estimated_input: 200, turn_usage: one });
  assert.equal(usageDisplay(second).total, 334);
  const two = { calls: 2, input: 323, output: 15, total: 338 };
  const end = advanceUsage(second, 'turn_end', { turn_usage: two });
  assert.equal(usageDisplay(advanceUsage(end, 'agent_end', { turn_usage: two })).total, 338);
});

test('cancel discards pending projection, protects settled values and isolates sessions', () => {
  const one = { calls: 1, input: 8, output: 2, total: 10 };
  const live = advanceUsage(startUsage('x'), 'turn_start', { estimated_input: 50, turn_usage: one });
  const cancelled = advanceUsage(live, 'cancelled', {});
  assert.equal(cancelled.status, 'interrupted');
  assert.equal(usageDisplay(cancelled).total, 10);
  assert.equal(advanceUsage(cancelled, 'text_delta', {delta:'late'}), cancelled);
  assert.equal(usageDisplay(startUsage('y')).total, 0);
  assert.equal(advanceUsage(live, 'turn_end', { turn_usage: {...one, total: -1} }).settled, one);
});

test('post-settlement failures retain the receipt and completed turns bind to their committed leaf', () => {
  const turn_usage = { calls: 1, input: 8, output: 7, total: 15 };
  const live = advanceUsage(startUsage('x'), 'turn_start', { estimated_input: 5 });
  assert.equal(usageDisplay(advanceUsage(live, 'error', {turn_usage})).total, 15);
  const done = advanceUsage(live, 'agent_end', {turn_usage, session: {active_leaf_id:'final'}});
  assert.equal(done.leaf, 'final');
  assert.equal(advanceUsage(done, 'cancelled', {}), done);
});

test('compact turn label keeps exact small counts and abbreviates at ten thousand', () => {
  assert.deepEqual([0, 266, 9999, 10000, 15290].map(formatTokenCount), ['0', '266', '9,999', '10.0K', '15.3K']);
});

test('an interrupted projection is only visible at the original leaf', () => {
  const stopped = advanceUsage(startUsage('s', 'old'), 'cancelled', {});
  assert.equal(reconcileTurn(stopped, 'old'), stopped);
  assert.equal(reconcileTurn(stopped, 'fork'), null);
  assert.equal(reconcileTurn(stopped, 'committed'), null);
  assert.equal(reconcileTurn(stopped, null), null);
});

test('regeneration uses the leased branch, even when it is the root', () => {
  for (const origin_leaf of ['parent', null]) {
    const live = advanceUsage(startUsage('s', 'stale'), 'agent_start', {session_id:'s', origin_leaf});
    const interrupted = advanceUsage(live, 'error', {turn_usage:{calls:1, input:8, output:2, total:10}});
    assert.equal(reconcileTurn(interrupted, origin_leaf)?.settled.total, 10);
    assert.equal(reconcileTurn(interrupted, 'stale'), null);
  }
});
