"""The scoped CLI adapter reuses only successful exact meta-validation."""
import copy
import io
import json
import unittest
from unittest.mock import patch

from jsonschema.exceptions import SchemaError, ValidationError
import validate_formal_set as v


class SchemaConstructionTests(unittest.TestCase):
    def test_default_meta_closure_needs_no_retrieval_and_unknown_graph_disables_reuse(self):
        with patch.object(v.c, 'no_retrieve', side_effect=AssertionError('retrieval disabled')):
            with patch('urllib.request.urlopen', side_effect=AssertionError('no network')):
                self.assertTrue(v._default_meta_is_local())
                self.assertIsNotNone(v._DEFAULT_SCHEMA_CONTEXT)
                with v.schema_construction_cache():
                    v._DRAFT.check_schema({'title': 'ct69-local-meta'})
                for ref in ({'$ref': 'https://ct69.invalid/unavailable'},
                            {'$dynamicRef': '#unsupported'}, {'$recursiveRef': '#'}):
                    meta = dict(ref, **{'$schema': v._DRAFT.META_SCHEMA['$schema']})
                    with patch.object(v._DRAFT, 'META_SCHEMA', meta):
                        self.assertFalse(v._default_meta_is_local())
                        self.assertIsNone(v._admitted_schema_context())

    def test_external_meta_success_is_never_reused_even_at_scope_entry(self):
        uri = 'https://ct69.invalid/changing-meta'
        meta = {'$schema': v._DRAFT.META_SCHEMA['$schema'], '$ref': uri}
        state = dict(deny=False, calls=0)
        def retrieve(request, *args, **kwargs):
            self.assertEqual(request.full_url, uri)
            state['calls'] += 1
            return io.BytesIO(json.dumps({'not': {}} if state['deny'] else {}).encode())
        with patch.object(v._DRAFT, 'META_SCHEMA', meta), v.schema_construction_cache():
            with patch('urllib.request.urlopen', retrieve):
                with patch.object(v, '_meta_check', wraps=v._meta_check) as original:
                    good = {'title': 'ct69-external-meta'}
                    for _ in range(2):
                        v._DRAFT.check_schema(good)
                    self.assertEqual(original.call_count, 2)
                    self.assertEqual(state['calls'], 2)
                    state['deny'] = True
                    for _ in range(2):
                        with self.assertRaises(SchemaError):
                            v._DRAFT.check_schema(good)
                    self.assertEqual(original.call_count, 4)
                    self.assertEqual(state['calls'], 4)

    def test_exact_success_reuses_check_but_failures_and_types_do_not(self):
        good = {'title': 'ct69-meta-type-test', 'minimum': 1}
        bad = dict(good, minimum=True)
        with v.schema_construction_cache():
            v._SCHEMA_CACHE.clear()
            with patch.object(v, '_meta_check', wraps=v._meta_check) as original:
                v._DRAFT.check_schema(good)
                v._DRAFT.check_schema(copy.deepcopy(good))
                self.assertEqual(original.call_count, 1)
                for _ in range(2):
                    with self.assertRaises(SchemaError):
                        v._DRAFT.check_schema(bad)
                self.assertEqual(original.call_count, 3)
                v._DRAFT.check_schema(good, format_checker=None)
                v._DRAFT.check_schema(good, format_checker=None)
                self.assertEqual(original.call_count, 5)
                with patch.object(v, '_SCHEMA_CACHE_ENABLED', False):
                    v._DRAFT.check_schema(good)
                self.assertEqual(original.call_count, 6)

    def test_changed_meta_schema_cannot_hit_old_success(self):
        good = {'title': 'ct69-meta-change'}
        with v.schema_construction_cache():
            v._DRAFT.check_schema(good)
            replacement = {'$schema': v._DRAFT.META_SCHEMA['$schema'], 'not': {}}
            with patch.object(v._DRAFT, 'META_SCHEMA', replacement):
                with self.assertRaises(SchemaError):
                    v._DRAFT.check_schema(good)
            v._DRAFT.check_schema(good)

    def test_meta_registry_drift_uses_original_selected_validator(self):
        class RefusingMeta:
            FORMAT_CHECKER = None
            def __init__(self, **kwargs):
                pass
            def iter_errors(self, value):
                yield ValidationError('ct69 changed meta registry')

        good = {'title': 'ct69-registry-drift'}
        with v.schema_construction_cache():
            v._DRAFT.check_schema(good)
            with patch.dict(v.schema_validators._META_SCHEMAS,
                            {v._DRAFT.META_SCHEMA['$schema']: RefusingMeta}):
                with self.assertRaises(SchemaError):
                    v._DRAFT.check_schema(good)
            v._DRAFT.check_schema(good)

    def test_default_format_checker_drift_does_not_reuse_success(self):
        good = {'$id': 'urn:veronica:ct69:meta-format-test'}
        with v.schema_construction_cache():
            v._DRAFT.check_schema(good)
            with patch.dict(v._DRAFT.FORMAT_CHECKER.checkers,
                            {'uri-reference': (lambda value: False, ())}):
                with self.assertRaises(SchemaError):
                    v._DRAFT.check_schema(good)
            v._DRAFT.check_schema(good)

    def test_nested_exception_restores_exact_entry_descriptor(self):
        descriptor = v._DRAFT.__dict__['check_schema']
        depth = v._SCHEMA_DEPTH
        with self.assertRaisesRegex(ValueError, 'ct69 test exit'):
            with v.schema_construction_cache():
                with v.schema_construction_cache():
                    self.assertEqual(v._SCHEMA_DEPTH, depth + 2)
                    v._DRAFT.check_schema({'title': 'ct69-nested'})
                    raise ValueError('ct69 test exit')
        self.assertEqual(v._SCHEMA_DEPTH, depth)
        self.assertIs(v._DRAFT.__dict__['check_schema'], descriptor)

    def test_meta_cache_is_bounded_and_nonplain_keys_fall_back(self):
        class DictSubclass(dict):
            pass

        with v.schema_construction_cache():
            with patch.object(v, '_meta_check', wraps=v._meta_check) as original:
                schema = DictSubclass(title='ct69-nonplain')
                v._DRAFT.check_schema(schema)
                v._DRAFT.check_schema(schema)
                self.assertEqual(original.call_count, 2)
            for index in range(v._SCHEMA_LIMIT + 2):
                v._DRAFT.check_schema({'title': 'ct69-bounded-' + str(index)})
            self.assertLessEqual(len(v._SCHEMA_CACHE), v._SCHEMA_LIMIT)
            self.assertLessEqual(sum(v._SCHEMA_CACHE.values()), v._SCHEMA_BYTES)

    def test_default_registry_globals_cannot_hit_warm_success(self):
        good = {'title': 'ct69-default-registries'}
        with v.schema_construction_cache():
            v._SCHEMA_CACHE.clear()
            with patch.object(v, '_meta_check', wraps=v._meta_check) as original:
                v._DRAFT.check_schema(good)
                v._DRAFT.check_schema(good)
                self.assertEqual(original.call_count, 1)
                for name in ('_REMOTE_WARNING_REGISTRY', 'SPECIFICATIONS'):
                    registry = v.c.Registry(retrieve=v.c.no_retrieve)
                    with patch.object(v.schema_validators, name, registry):
                        v._DRAFT.check_schema(good)
                        v._DRAFT.check_schema(good)
                self.assertEqual(original.call_count, 5)

    def test_default_resource_mutation_replays_original_rejection(self):
        good = {'title': 'ct69-resource-contents'}
        with v.schema_construction_cache():
            v._DRAFT.check_schema(good)
            resource = v.schema_validators.SPECIFICATIONS.contents(
                'https://json-schema.org/draft/2020-12/meta/validation')
            with patch.dict(resource, {'not': {}}, clear=True):
                with self.assertRaises(SchemaError):
                    v._meta_check(v._DRAFT, good)
                for _ in range(2):
                    with self.assertRaises(SchemaError):
                        v._DRAFT.check_schema(good)
            v._DRAFT.check_schema(good)

    def test_registry_context_includes_typed_anchors_and_resource_specification(self):
        uri = 'urn:veronica:ct69:registry-context'
        resource = v.c.Resource.from_contents({'$schema': v._DRAFT.META_SCHEMA['$schema']})
        def registry(anchor, actual=resource):
            return v.c.Registry(resources={uri: actual}, anchors={(uri, 'a'): anchor})
        plain = v.Anchor('a', resource)
        dynamic = v.DynamicAnchor('a', resource)
        first = v._registry_context(registry(plain))
        second = v._registry_context(registry(dynamic))
        # Compare payload as well as identity, so registry replacement alone
        # cannot satisfy this assertion about anchor semantics.
        self.assertNotEqual(first[2], second[2])
        opaque = v.c.Resource.opaque(resource.contents)
        third = v._registry_context(registry(v.Anchor('a', opaque), opaque))
        self.assertNotEqual(first[1:], third[1:])
        self.assertIsNone(v._registry_context(v.c.Registry().with_resource(uri, v.c.Resource.opaque(object()))))


if __name__ == '__main__':
    unittest.main()
