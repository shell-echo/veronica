"""Exact constructor reuse must not hide validation or share mutable state."""
import copy
import unittest
from unittest.mock import patch
from jsonschema.exceptions import SchemaError

import validate_formal_set as v
from fixtures import ct45


class ReconstructionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.builder = ct45.Builder()
        cls.config = copy.deepcopy(cls.builder.config)
        cls.config['owner_id'] = v.owner_id('construction-tests')

    def setUp(self):
        v._TEMPLATES.clear()

    def tearDown(self):
        v._TEMPLATES.clear()

    def test_same_config_reuses_construction_but_returns_detached_schema(self):
        original = v.f.Model.__init__
        calls = []

        def counted(owner, *args, **kwargs):
            calls.append(1)
            original(owner, *args, **kwargs)

        with patch.object(v.f.Model, '__init__', counted):
            first = v._Owner(self.config)
            second = v._Owner(self.config)
        self.assertEqual(len(calls), 1)
        self.assertTrue(v.m.same(first._view(), second._view()))
        self.assertIsNot(first.config, second.config)
        self.assertIsNot(first.config['capability'], second.config['capability'])
        one, two = first.schemas.validator, second.schemas.validator
        self.assertIsNot(one, two)
        self.assertIsNot(one.schema, two.schema)
        schema_id = one.schema['$id']
        self.assertIsNot(one._registry.contents(schema_id),
                         two._registry.contents(schema_id))
        one._registry.contents(schema_id)['$defs']['ref']['title'] = 'mutated'
        first.config['owner_id'] = 'mutated'
        third = v._Owner(self.config)
        self.assertTrue(v.m.same(second._view(), third._view()))
        self.assertNotIn('title', third.schemas.validator._registry.contents(schema_id)['$defs']['ref'])

    def test_uncached_and_cached_replay_match_and_corruption_still_fails(self):
        cached = v.Model(self.config)
        with patch.object(v, '_TEMPLATE_CACHE_ENABLED', False):
            uncached = v.Model(self.config)
        self.assertTrue(v.m.same(cached.snapshot(), uncached.snapshot()))
        cached._owner._head = ct45.ext('formal-admission-command', 'corrupt')
        with self.assertRaises(v.ERRORS) as caught:
            cached.snapshot()
        self.assertEqual(caught.exception.code, 'owned-state-integrity')

    def test_module_seed_and_history_are_exact_detached_template_inputs(self):
        config = self.builder.mod.cfg
        seed = self.builder.mod.m.history()
        first = v._module_replay(config, seed)
        second = v._module_replay(config, seed)
        with patch.object(v, '_TEMPLATE_CACHE_ENABLED', False):
            uncached = v._module_replay(config, seed)
        self.assertTrue(v.m.same(first._view(), uncached._view()))
        row = next(iter(first._owner._records.values()))
        row['payload']['corrupted-copy'] = True
        with self.assertRaises(v.ERRORS):
            first._integrity()
        third = v._module_replay(config, seed)
        self.assertTrue(v.m.same(second._view(), third._view()))
        before = len(v._TEMPLATES)
        wrong_seed = copy.deepcopy(seed)
        wrong_seed[0]['request']['action'] = 'consume'
        with self.assertRaises(v.ERRORS) as caught:
            v._module_replay(config, wrong_seed)
        self.assertEqual(caught.exception.code, 'registration-only-seed')
        with self.assertRaises(v.ERRORS):
            v._module_replay(config, seed, history=[42])
        self.assertEqual(len(v._TEMPLATES), before)

    def test_full_config_and_input_drift_do_not_hit_prior_template(self):
        v._Owner(self.config)
        changed = copy.deepcopy(self.config)
        changed['capability']['lineage'] = {}
        before = len(v._TEMPLATES)
        with self.assertRaises(v.ERRORS):
            v._Owner(changed)
        self.assertEqual(len(v._TEMPLATES), before)
        with patch.object(v.f, 'contract_inputs', return_value={'drift': True}):
            with self.assertRaises(v.ERRORS) as caught:
                v._Owner(self.config)
        self.assertEqual(caught.exception.code, 'architecture-contract-inputs')
        self.assertEqual(len(v._TEMPLATES), before)
        replacement = {'$schema': v._DRAFT.META_SCHEMA['$schema'], 'not': {}}
        with patch.object(v._DRAFT, 'META_SCHEMA', replacement):
            with self.assertRaises(SchemaError):
                v._Owner(self.config)
        self.assertEqual(len(v._TEMPLATES), before)

    def test_cache_is_bounded_and_can_be_discarded_without_state_loss(self):
        for index in range(v._TEMPLATE_LIMIT + 2):
            config = dict(self.config, owner_id=v.owner_id('bounded-' + str(index)))
            model = v.Model(config)
        self.assertLessEqual(len(v._TEMPLATES), v._TEMPLATE_LIMIT)
        self.assertLessEqual(sum(x['size'] for x in v._TEMPLATES), v._TEMPLATE_BYTES)
        before = model.snapshot()
        v._TEMPLATES.clear()
        self.assertTrue(v.m.same(model.snapshot(), before))


if __name__ == '__main__':
    unittest.main()
