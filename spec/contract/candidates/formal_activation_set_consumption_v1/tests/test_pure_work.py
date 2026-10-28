"""Pure encoding/package work cannot hide changed inputs or native failures."""
import copy
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import validate_formal_set as v


class PureWorkTests(unittest.TestCase):
    def failure(self, function, value):
        try:
            function(value)
        except Exception as error:
            return type(error), error.args, getattr(error, 'code', None)
        self.fail('expected the original encoding to reject the input')

    def test_canonical_reuse_matches_original_and_changed_data(self):
        entry = tuple(module.canonical for module in v._CANONICAL_MODULES)
        value = {'z': ['é', True, None, 9007199254740991], 'a': {'id': 'one'}}
        with v.validation_construction_cache():
            v._CANONICAL_CACHE.clear()
            expected = v._GATE_CANONICAL(value)
            self.assertEqual(v.l.a.g.canonical(value), expected)
            hits = v._CANONICAL_STATS['hits']
            self.assertEqual(v.l.a.g.canonical(copy.deepcopy(value)), expected)
            self.assertEqual(v._CANONICAL_STATS['hits'], hits + 1)
            value['a']['id'] = 'changed'
            self.assertEqual(v.l.a.g.canonical(value), v._GATE_CANONICAL(value))
            self.assertNotEqual(v.l.a.g.canonical(value), expected)
            with self.assertRaisesRegex(ValueError, 'ct69 encoding exit'):
                with v.validation_construction_cache():
                    raise ValueError('ct69 encoding exit')
        self.assertEqual(tuple(module.canonical for module in v._CANONICAL_MODULES), entry)

    def test_invalid_and_new_native_bounds_preserve_exact_failure(self):
        with v.validation_construction_cache():
            # ensure_ascii JSON otherwise collapses this valid scalar and a
            # pair of surrogate code points to the same escaped cache key.
            v.l.a.g.canonical('\U0001f600')
            for bad in (1.0, float('nan'), {1: 'not-a-json-key'}, (),
                        9007199254740992, '\ud83d\ude00'):
                with self.subTest(value=repr(bad)):
                    expected = self.failure(v._GATE_CANONICAL, bad)
                    cold = v._CANONICAL_STATS['cold']
                    self.assertEqual(self.failure(v.l.a.g.canonical, bad), expected)
                    self.assertEqual(self.failure(v.l.a.g.canonical, bad), expected)
                    self.assertEqual(v._CANONICAL_STATS['cold'], cold + 2)
            value = {'ct69-cached': 'within original bounds'}
            v.l.a.g.canonical(value)
            with patch.object(v.l.a.g, 'MAX_FRAME_BYTES', 1):
                self.assertEqual(self.failure(v.l.a.g.canonical, value),
                                 self.failure(v._GATE_CANONICAL, value))

    def test_canonical_cache_is_bounded(self):
        with v.validation_construction_cache():
            v._CANONICAL_CACHE.clear()
            for index in range(v._CANONICAL_LIMIT + 2):
                self.assertIs(type(v.l.a.g.canonical(['ct69-bound', index])), bytes)
            self.assertLessEqual(len(v._CANONICAL_CACHE), v._CANONICAL_LIMIT)
            self.assertLessEqual(sum(len(k) + len(value) for k, value in v._CANONICAL_CACHE.items()),
                                 v._CANONICAL_BYTES)

    def test_blueprint_cache_only_reuses_exact_successful_snapshot(self):
        first, changed = ('first', {'member': b'abc'}), ('changed', {'member': b'abd'})
        verifier = SimpleNamespace(main=lambda: 0)
        with patch.object(v.launcher, '_BLUEPRINT_CACHE', None), \
                patch.object(v.launcher, '_blueprint_snapshot', return_value=first) as snapshot, \
                patch.object(v.launcher, 'load_checked', return_value=verifier) as load:
            v.launcher.blueprint_check()
            v.launcher.blueprint_check()
            self.assertEqual(load.call_count, 1)
            snapshot.return_value = changed
            v.launcher.blueprint_check()
            self.assertEqual(load.call_count, 2)
            snapshot.return_value = ('invalid', {})
            verifier.main = lambda: 1
            for _ in range(2):
                with self.assertRaisesRegex(RuntimeError, 'accepted Blueprint input rejected'):
                    v.launcher.blueprint_check()
            self.assertEqual(load.call_count, 4)

    def test_blueprint_snapshot_reads_bytes_and_refuses_symlinks(self):
        checks = v.launcher.REPO / 'plans/contract_foundation/.checks'
        checks.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix='ct69-package-cache-', dir=checks) as path:
            root = Path(path)
            member = root / 'member'
            member.write_bytes(b'abc')
            with patch.object(v.launcher, 'BLUEPRINT', root):
                first = v.launcher._blueprint_snapshot()
                member.write_bytes(b'abd')
                self.assertNotEqual(v.launcher._blueprint_snapshot(), first)
                (root / 'alias').symlink_to(member)
                self.assertIsNone(v.launcher._blueprint_snapshot())


if __name__ == '__main__':
    unittest.main()
