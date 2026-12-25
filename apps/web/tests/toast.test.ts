import test from 'node:test';
import assert from 'node:assert/strict';

import {
  dismissToast,
  getToastSnapshot,
  subscribeToasts,
  toast,
} from '../lib/toast.ts';

test('toast store pushes variants, notifies subscribers, and dismisses cleanly', () => {
  dismissToast();
  let notifications = 0;
  const unsub = subscribeToasts(() => {
    notifications += 1;
  });

  try {
    const id1 = toast.success('已保存配置');
    const id2 = toast.error('保存失败', { description: '版本冲突，请刷新后重试' });

    const snap = getToastSnapshot();
    assert.equal(snap.length, 2);
    assert.equal(snap[0].id, id1);
    assert.equal(snap[0].variant, 'success');
    assert.equal(snap[0].title, '已保存配置');
    assert.equal(snap[1].id, id2);
    assert.equal(snap[1].variant, 'error');
    assert.equal(snap[1].description, '版本冲突，请刷新后重试');
    assert.equal(notifications, 2);

    dismissToast(id1);
    assert.equal(getToastSnapshot().length, 1);
    assert.equal(getToastSnapshot()[0].id, id2);

    toast.dismiss();
    assert.equal(getToastSnapshot().length, 0);
  } finally {
    unsub();
    dismissToast();
  }
});

test('toast deduplicates rapid identical notifications and replaces by explicit id', () => {
  dismissToast();
  const idA = toast.success('已复制到剪贴板');
  const idB = toast.success('已复制到剪贴板');
  assert.equal(idA, idB);
  assert.equal(getToastSnapshot().length, 1);

  const fixedId = toast.info('正在同步...', { id: 'sync-job' });
  const replacedId = toast.success('同步完成', { id: 'sync-job' });
  assert.equal(fixedId, 'sync-job');
  assert.equal(replacedId, 'sync-job');
  const snap = getToastSnapshot();
  assert.equal(snap.length, 2);
  assert.equal(snap[1].title, '同步完成');
  assert.equal(snap[1].variant, 'success');
  dismissToast();
});

test('toast bounds queue to max 5 items and ignores empty titles', () => {
  dismissToast();
  assert.equal(toast.info('   '), '');
  for (let i = 1; i <= 8; i += 1) {
    toast.info(`Message ${i}`);
  }
  const snap = getToastSnapshot();
  assert.equal(snap.length, 5);
  assert.deepEqual(
    snap.map((item) => item.title),
    ['Message 4', 'Message 5', 'Message 6', 'Message 7', 'Message 8'],
  );
  dismissToast();
});
