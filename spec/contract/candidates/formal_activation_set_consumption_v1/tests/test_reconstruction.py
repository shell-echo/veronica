"""Exact constructor reuse must not hide validation or share mutable state."""
import copy
import io
import json
from pathlib import Path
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
        with patch.object(v._DRAFT, 'check_schema', side_effect=SchemaError('changed method')):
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

    def test_warm_templates_reject_transitive_schema_bytes_drift(self):
        config, seed = self.builder.mod.cfg, self.builder.mod.m.history()
        factories = (lambda: v._Owner(self.config), lambda: v._module_replay(config, seed))
        paths = [v.m.cap.ROOT / 'schemas/capability.schema.json'] + [
            v.c.reuse.ROOT / 'schemas' / (name + '.schema.json') for name in v.m.cap.LINEAGE_PINS]
        original_open = Path.open
        for factory in factories:
            factory()
            before = len(v._TEMPLATES)
            for path in paths:
                with self.subTest(path=path.name):
                    schema = json.loads(path.read_bytes())
                    schema['not'] = {}
                    for definition in schema.get('$defs', {}).values():
                        if type(definition) is dict:
                            definition['not'] = {}
                    if path.name == 'fixture.schema.json':
                        # This schema is constructed but not selected by this
                        # config; invalid meta-syntax must still be observed.
                        schema['type'] = 9
                    raw = json.dumps(schema).encode('utf-8')
                    def changed_open(actual, *args, **kwargs):
                        return io.BytesIO(raw) if actual == path else original_open(actual, *args, **kwargs)
                    with patch.object(Path, 'open', changed_open):
                        with patch.object(v, '_TEMPLATE_CACHE_ENABLED', False):
                            with self.assertRaises(v.ERRORS + (SchemaError,)):
                                factory()
                        with self.assertRaisesRegex(RuntimeError, 'CT69 input byte drift'):
                            factory()
                    self.assertEqual(len(v._TEMPLATES), before)

    def test_warm_templates_reject_lineage_directory_and_symlink_drift(self):
        v._Owner(self.config)
        root = v.c.reuse.ROOT / 'schemas'
        original_iterdir, original_symlink = Path.iterdir, Path.is_symlink
        def extra_entry(actual):
            values = list(original_iterdir(actual))
            return iter(values + [root / 'unexpected']) if actual == root else iter(values)
        with patch.object(Path, 'iterdir', extra_entry):
            with self.assertRaises(v.ERRORS) as caught:
                v._Owner(self.config)
            self.assertEqual(caught.exception.code, 'construction-lineage-closure')
        def linked(actual):
            return actual == root or original_symlink(actual)
        with patch.object(Path, 'is_symlink', linked):
            with self.assertRaises(v.ERRORS) as caught:
                v._Owner(self.config)
            self.assertEqual(caught.exception.code, 'construction-lineage-path')

    def test_warm_template_cannot_hide_default_registry_resource_mutation(self):
        v._Owner(self.config)
        resource = v.schema_validators.SPECIFICATIONS.contents(
            'https://json-schema.org/draft/2020-12/meta/validation')
        with patch.dict(resource, {'not': {}}, clear=True):
            with patch.object(v, '_TEMPLATE_CACHE_ENABLED', False):
                with self.assertRaises(SchemaError):
                    v._Owner(self.config)
            with self.assertRaises(SchemaError):
                v._Owner(self.config)

    def test_alternate_meta_success_never_creates_a_constructor_template(self):
        uri = 'https://ct69.invalid/changing-constructor-meta'
        meta = {'$schema': v._DRAFT.META_SCHEMA['$schema'], '$ref': uri}
        state = dict(deny=False, calls=0)
        def retrieve(request, *args, **kwargs):
            self.assertEqual(request.full_url, uri)
            state['calls'] += 1
            return io.BytesIO(json.dumps({'not': {}} if state['deny'] else {}).encode())
        original, calls = v.f.Model.__init__, []
        def counted(owner, *args, **kwargs):
            calls.append(1)
            return original(owner, *args, **kwargs)
        with patch.object(v._DRAFT, 'META_SCHEMA', meta), v.schema_construction_cache():
            with patch('urllib.request.urlopen', retrieve), patch.object(v.f.Model, '__init__', counted):
                v._Owner(self.config)
                v._Owner(self.config)
                self.assertEqual(len(calls), 2)
                self.assertEqual(v._TEMPLATES, [])
                before = state['calls']
                self.assertGreater(before, 0)
                state['deny'] = True
                for _ in range(2):
                    with self.assertRaises(SchemaError):
                        v._Owner(self.config)
                self.assertEqual(len(calls), 4)
                self.assertEqual(state['calls'], before + 2)
                self.assertEqual(v._TEMPLATES, [])


if __name__ == '__main__':
    unittest.main()
