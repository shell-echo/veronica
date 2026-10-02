"""Adversarial oracle checks; these do not report Temporal runs."""
import importlib.util
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('tf00_model', HERE / 'model.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def t2(op, revision=0, generation=1, fence='synthetic-fence-1'):
    return dict(op=op, expected_revision=revision, generation=generation, fencing_token=fence)


class OwnerStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='.t2t3-bounded-unit-', dir=HERE.parent)
        self.path = Path(self.temp.name) / 'owner.sqlite'
        self.store = m.Store(self.path)
        self.store.create('t2', 'T2')
        self.store.create('t3', 'T3')

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def apply(self, h, e, identity='event'):
        return self.store.apply(h, identity, e)

    def test_stale_fence_rejected_even_with_current_revision(self):
        result = self.apply('t2', t2('complete', generation=0))
        self.assertEqual(result['outcome'], 'stale-fence')
        self.assertEqual(result['before'], result['after'])

    def test_stale_revision_is_not_replaced_by_new_fence(self):
        self.apply('t2', t2('checkpoint'))
        result = self.apply('t2', t2('complete'), 'late')
        self.assertEqual(result['outcome'], 'stale-revision')
        self.assertEqual(result['after']['completion_revision'], 0)

    def test_cancel_blocks_both_old_and_current_token_completion(self):
        self.apply('t2', t2('cancel'))
        result = self.apply('t2', t2('complete'), 'old')
        self.assertEqual(result['outcome'], 'stale-fence')
        result = self.apply('t2', t2('complete', 1, 2, 'synthetic-fence-2'), 'new')
        self.assertEqual(result['outcome'], 'lifecycle-rejected')
        self.assertEqual(result['after']['completion_revision'], 0)

    def test_pause_rejects_complete_until_resume(self):
        self.apply('t2', t2('pause'))
        self.assertEqual(self.apply('t2', t2('complete', 1), 'blocked')['outcome'], 'lifecycle-rejected')
        self.apply('t2', t2('resume', 1), 'resume')
        self.assertEqual(self.apply('t2', t2('complete', 2), 'ok')['after']['completion_revision'], 3)

    def test_timer_and_skew_never_create_authority(self):
        for n, clock in enumerate((-10**9, 10**9)):
            result = self.apply('t2', {'op': 'observe', 'wall_clock': clock, 'temporal_timer_state': 'fired'}, str(n))
            self.assertEqual(result['before'], result['after'])

    def test_response_loss_replays_receipt_without_second_effect(self):
        event = t2('checkpoint')
        def crash(stage):
            if stage == 'after-commit':
                raise RuntimeError('response loss')
        with self.assertRaises(RuntimeError):
            self.store.apply('t2', 'id', event, crash)
        self.store.close()
        self.store = m.Store(self.path)
        result = self.store.apply('t2', 'id', event)
        self.assertEqual(result['after']['platform_watermark'], 1)
        self.assertEqual(self.store.read('t2')[1]['platform_watermark'], 1)

    def test_precommit_failure_leaves_no_state_or_receipt(self):
        def crash(stage):
            if stage == 'before-commit':
                raise RuntimeError('rollback')
        with self.assertRaises(RuntimeError):
            self.store.apply('t2', 'id', t2('checkpoint'), crash)
        self.assertEqual(self.store.read('t2')[1]['platform_watermark'], 0)
        self.assertEqual(self.store.connection.execute('SELECT COUNT(*) FROM receipt').fetchone()[0], 0)

    def test_conflicting_identity_cannot_change_accepted_receipt(self):
        self.apply('t2', t2('checkpoint'))
        with self.assertRaisesRegex(ValueError, 'identity conflict'):
            self.apply('t2', t2('cancel'))
        self.assertEqual(self.store.read('t2')[1]['phase'], 'active')

    def test_portable_export_has_no_framework_identifier(self):
        self.apply('t2', t2('checkpoint'))
        envelope = self.store.export_checkpoint('t2')
        self.assertEqual(set(envelope),{'schema','authority'})
        self.assertEqual(set(envelope['authority']),set(m.T2_FIELDS))
        self.store.restore('migration-target','T2',envelope)
        self.assertEqual(m.projection('T2',self.store.read('migration-target')[1]),envelope['authority'])
        for bad in (dict(envelope,phase='active'),dict(envelope,schema='bad'),
                    dict(envelope,authority=dict(envelope['authority'],phase='active'))):
            with self.assertRaises(ValueError):self.store.restore('bad','T2',bad)
        self.apply('t2',t2('pause',1),'pause')
        with self.assertRaisesRegex(ValueError,'lifecycle'):self.store.export_checkpoint('t2')

    def test_chunk_duplicate_and_conflict(self):
        event = dict(op='chunk', chunk_id='a', offset=0, payload='AB')
        self.apply('t3', event)
        self.assertEqual(self.apply('t3', event, 'dup')['outcome'], 'duplicate-chunk')
        self.assertEqual(self.apply('t3', dict(event, payload='AC'), 'conflict')['outcome'], 'chunk-conflict')
        self.assertEqual(self.store.read('t3')[1]['delivery_revision'], 1)

    def test_reordered_overlap_and_resume_mismatch(self):
        self.assertEqual(self.apply('t3', dict(op='chunk', chunk_id='b', offset=2, payload='CD'))['outcome'], 'offset-mismatch')
        self.apply('t3', dict(op='chunk', chunk_id='a', offset=0, payload='AB'), 'a')
        self.assertEqual(self.apply('t3', dict(op='chunk', chunk_id='b', offset=1, payload='BC'), 'overlap')['outcome'], 'offset-mismatch')
        self.assertEqual(self.apply('t3', dict(op='resume', cursor=2, digest='wrong'), 'resume')['outcome'], 'cursor-mismatch')

    def test_cancel_separates_usage_from_delivery(self):
        self.apply('t3', {'op': 'cancel'})
        before = self.store.read('t3')[1]
        result = self.apply('t3', dict(op='usage', usage_id='u'), 'u')
        self.assertEqual(result['after']['usage_revision'], 1)
        for f in m.T3_FIELDS:
            if f != 'usage_revision':
                self.assertEqual(before[f], result['after'][f])
        result = self.apply('t3', dict(op='chunk', chunk_id='a', offset=0, payload='AB'), 'late')
        self.assertEqual(result['outcome'], 'lifecycle-rejected')
        self.assertEqual(self.apply('t3', dict(op='usage', usage_id='u'), 'u-dup')['outcome'], 'duplicate-usage')

    def test_backpressure_cleanup_does_not_deliver(self):
        for i in range(2):
            self.assertEqual(self.apply('t3', dict(op='enqueue', chunk=str(i)), str(i))['outcome'], 'queued')
        self.assertEqual(self.apply('t3', dict(op='enqueue', chunk='overflow'), 'overflow')['outcome'], 'backpressure')
        self.apply('t3', {'op': 'drop-queue'}, 'cleanup')
        state = self.store.read('t3')[1]
        self.assertEqual(state['queue'], [])
        self.assertEqual(state['delivery_revision'], 0)

    def test_final_receipt_is_unique_and_content_bound(self):
        self.apply('t3', dict(op='chunk', chunk_id='a', offset=0, payload='AB'))
        state = self.store.read('t3')[1]
        self.assertEqual(self.apply('t3', dict(op='final', cursor=2, digest='wrong'), 'wrong')['outcome'], 'final-rejected')
        self.apply('t3', dict(op='final', cursor=2, digest=state['partial_delivery_digest']), 'final')
        state = self.store.read('t3')[1]
        self.assertEqual(state['lifecycle_revision'], 1)
        self.assertTrue(state['final_receipt_digest'].startswith('sha256:'))
        self.assertEqual(self.apply('t3', dict(op='final', cursor=2, digest=state['partial_delivery_digest']), 'second')['outcome'], 'lifecycle-rejected')

    def test_disconnected_transport_does_not_cancel_owner(self):
        result = self.apply('t3', {'op': 'disconnect'})
        self.assertEqual(result['before'], result['after'])
        self.assertEqual(self.store.read('t3')[1]['phase'], 'active')

    def test_payload_and_chunk_capacity_bounds(self):
        self.assertEqual(self.apply('t3', dict(op='chunk', chunk_id='a', offset=0, payload='x'*1025))['outcome'], 'payload-rejected')
        for n in range(8):
            self.apply('t3', dict(op='chunk', chunk_id=str(n), offset=n, payload='x'), str(n))
        self.assertEqual(self.apply('t3', dict(op='chunk', chunk_id='overflow', offset=8, payload='x'), 'overflow')['outcome'], 'delivery-capacity')


if __name__ == '__main__':
    unittest.main()
