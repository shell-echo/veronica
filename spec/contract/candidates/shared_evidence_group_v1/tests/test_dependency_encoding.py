"""Fast CT73 dependency-byte vectors over genuinely registered CT39 packages.

The physical subject reference below is a shape vector. Its live issuer,
package correspondence and current Gate are checked by the graph consumer.
"""
import copy
import hashlib
import json
import sys
import unittest
from unittest.mock import patch

import dependency as d


m, s = d.m, d.s
previous = sys.modules.get('validate_module_lifecycle')
try:
    sys.modules['validate_module_lifecycle'] = m
    native_fixture = d.base.launcher.load_checked(
        '_ct73_native_dependency_fixture',
        d.shared.ROOT.parent / 'module_lifecycle_v1/tests/test_module_lifecycle_contract.py',
        d.shared.pins.UPSTREAM['module_lifecycle_v1/tests/test_module_lifecycle_contract.py'])
finally:
    if previous is None:sys.modules.pop('validate_module_lifecycle',None)
    else:sys.modules['validate_module_lifecycle']=previous
assert native_fixture.v is m
assert sys.modules.get('validate_module_lifecycle') is previous


def _builder(name):
    builder = native_fixture.Builder(initialize=False)
    if name != builder.cfg['module_id']:
        builder.cfg = copy.deepcopy(builder.cfg)
        builder.cfg['module_id'] = name
        builder.cfg['location'] = 'managed/' + name
        builder.m = m.Model(builder.cfg, schemas=native_fixture.SCHEMAS)
    return builder


def _publish(builder, definition, roots, dependencies, file_bytes):
    row, _ = builder.package_rows(definition=definition)
    body = copy.deepcopy(row['payload'])
    body['dependencies'] = copy.deepcopy(roots)
    if file_bytes is not None:
        body['files'].append(dict(path=d.FILE, hex=file_bytes.hex(),
                                  digest='sha256:' + hashlib.sha256(file_bytes).hexdigest(),
                                  length=len(file_bytes)))
    body['files'].sort(key=lambda item: item['path'])
    metadata = [{key: value for key, value in item.items() if key != 'hex'}
                for item in body['files']]
    body['length'] = sum(item['length'] for item in body['files'])
    body['content_digest'] = m.c.digest(metadata)
    package = m.c.record('module-package', builder.cfg['module_id'], body)
    result = builder.package(rows=(package, dependencies))
    assert builder.decision(result) == 'registered'
    return dict(config=copy.deepcopy(builder.cfg), history=builder.m.history()), package['ref']


def _subject():
    return dict(branch='ModulePackageRevision',
                owner=s.BRANCH_OWNERS['ModulePackageRevision'],
                id='ct73-leaf-subject', revision='1',
                digest=s.digest_bytes(b'ct73-reference-shape-vector'))


def _pair(raw=None, *, binding_change=None):
    leaf = _builder('module-leaf')
    leaf_definition = leaf.definition_row(dependencies=[])
    leaf.define(leaf_definition)
    leaf_proof, leaf_ref = _publish(
        leaf, leaf_definition['ref'], [], [], d.data([]))

    root = _builder('module-root')
    dependency = m.c.record('module-dependency', 'module-leaf', dict(requires=[]))
    root_definition = root.definition_row(dependencies=[dict(
        id=dependency['ref']['id'], supported=[dependency['ref']])])
    root.define(root_definition)
    binding = dict(dependency=dependency['ref'], target_package=leaf_ref,
                   target_subject=_subject())
    if binding_change is not None:
        binding_change(binding)
    encoded = d.data([binding]) if raw is None else raw
    proof, reference = _publish(root, root_definition['ref'],
                                [dependency['ref']], [dependency], encoded)
    return proof, reference, dependency, binding, leaf_proof, leaf_ref


class DependencyEncodingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (cls.proof, cls.reference, cls.dependency, cls.binding,
         cls.leaf_proof, cls.leaf_ref) = _pair()

    def reject(self, operation, code):
        with self.assertRaises((m.Rejection, s.Rejection)) as error:
            operation()
        self.assertEqual(error.exception.code, code)

    def test_actual_native_root_and_leaf_are_complete_immutable_sources(self):
        root = d.read_package(self.proof, self.reference)
        leaf = d.read_package(self.leaf_proof, self.leaf_ref)
        self.assertEqual(root['package']['ref'], self.reference)
        self.assertEqual(root['definition']['ref'],
                         root['package']['payload']['definition'])
        self.assertEqual(root['dependencies'], [self.dependency])
        self.assertEqual(root['bindings'],
                         dict(encoding=d.ENCODING, bindings=[self.binding]))
        self.assertEqual(leaf['dependencies'], [])
        self.assertEqual(leaf['bindings'],
                         dict(encoding=d.ENCODING, bindings=[]))
        self.assertEqual(d.manifest(self.proof, self.reference), d.base.l.a.raw(
            dict(profile=d.PROFILE, **root)))
        self.assertEqual(d.data([self.binding]), d.base.l.a.raw(
            dict(encoding=d.ENCODING, bindings=[self.binding])))

    def test_reference_types_and_closed_mapping(self):
        for mutation, code in (
            (lambda b: b.update(extra=True), 'dependency-binding-shape'),
            (lambda b: b['dependency'].update(owner='invented'),
             'dependency-native-ref-shape'),
            (lambda b: b['dependency'].update(kind='module-package'),
             'dependency-native-ref-kind'),
            (lambda b: b['target_package'].update(kind='module-dependency'),
             'dependency-native-ref-kind'),
            (lambda b: b['target_subject'].update(
                branch='DeploymentRevision',
                owner=s.BRANCH_OWNERS['DeploymentRevision']),
             'dependency-subject-role'),
            (lambda b: b['target_subject'].update(owner='invented'),
             'schema'),
            (lambda b: b['target_subject'].pop('owner'),
             'dependency-subject-ref-shape')):
            with self.subTest(code=code):
                binding = copy.deepcopy(self.binding)
                mutation(binding)
                self.reject(lambda: d.data([binding]), code)
        self.reject(lambda: d.data([self.binding, self.binding]),
                    'dependency-binding-count')

    def test_native_proof_preflight_rejects_physical_reference_before_replay(self):
        with patch.object(m,'Model',side_effect=AssertionError('replay-before-shape')) as replay:
            self.reject(lambda:d.read_package(self.leaf_proof,_subject()),
                        'dependency-native-ref-shape')
            replay.assert_not_called()

    def test_native_registration_container_is_closed_before_replay(self):
        for proof in (None,{},dict(self.leaf_proof,extra=True)):
            with self.subTest(proof=type(proof).__name__),patch.object(m,'Model',side_effect=AssertionError('replay-before-shape')) as replay:
                self.reject(lambda:d.read_package(proof,self.leaf_ref),
                            'native-package-proof-shape')
                replay.assert_not_called()

    def test_noncanonical_duplicate_nonjson_and_extra_payload_reject(self):
        valid = json.loads(d.data([self.binding]))
        vectors = (
            (json.dumps(valid, indent=2).encode(), 'dependency-file-canonical'),
            (b'{"encoding":"' + d.ENCODING.encode() +
             b'","encoding":"' + d.ENCODING.encode() +
             b'","bindings":[]}', 'duplicate-key'),
            (b'{not-json}', 'json'),
            (d.base.l.a.raw(dict(valid, extra='forbidden')),
             'dependency-file-shape'),
        )
        for raw, code in vectors:
            with self.subTest(code=code):
                proof, reference, *_ = _pair(raw)
                self.reject(lambda: d.read_package(proof, reference), code)

    def test_missing_file_and_mismatched_root_refuse(self):
        root = _builder('module-root')
        dependency = m.c.record('module-dependency', 'module-leaf', dict(requires=[]))
        definition = root.definition_row(dependencies=[dict(
            id=dependency['ref']['id'], supported=[dependency['ref']])])
        root.define(definition)
        proof, reference = _publish(root, definition['ref'],
                                    [dependency['ref']], [dependency], None)
        self.reject(lambda: d.read_package(proof, reference),
                    'dependency-file-unique')
        proof, reference, *_ = _pair(d.data([]))
        self.reject(lambda: d.read_package(proof, reference),
                    'dependency-root-count')
        wrong = copy.deepcopy(self.binding)
        wrong['dependency'] = m.c.record('module-dependency', 'other',
                                         dict(requires=[]))['ref']
        proof, reference, *_ = _pair(d.data([wrong]))
        self.reject(lambda: d.read_package(proof, reference),
                    'dependency-root-binding')

    def test_wrong_native_package_revision_and_digest_refuse(self):
        for change in (dict(revision='2'), dict(digest='sha256:' + '0' * 64)):
            with self.subTest(change=change):
                reference = dict(self.reference, **change)
                self.reject(lambda: d.read_package(self.proof, reference),
                            'owned-reference')

    def test_self_target_and_tampered_native_file_refuse(self):
        def self_target(binding):
            binding['target_package'] = dict(binding['target_package'], id='module-root')
        proof, reference, *_ = _pair(binding_change=self_target)
        self.reject(lambda: d.read_package(proof, reference),
                    'dependency-self-target')
        tampered = copy.deepcopy(self.proof)
        package_events = [event for event in tampered['history']
                          if event['request']['action'] == 'package']
        self.assertEqual(len(package_events), 1)
        files = package_events[0]['request']['data']['package']['payload']['files']
        dependency_file = next(item for item in files if item['path'] == d.FILE)
        dependency_file['hex'] = b'{}'.hex()
        with self.assertRaises(m.Rejection):
            d.read_package(tampered, self.reference)

    def test_native_support_omission_extra_and_unclosed_cycle_reject_at_issuer(self):
        builder = _builder('module-root')
        dependency = m.c.record('module-dependency', 'module-leaf', dict(requires=[]))
        definition = builder.definition_row(dependencies=[dict(
            id=dependency['ref']['id'], supported=[dependency['ref']])])
        builder.define(definition)
        row, _ = builder.package_rows(definition=definition['ref'],
                                      dependencies=[dependency['ref']])
        for records, code in (([], 'dependency-missing'),
                              ([dependency, m.c.record('module-dependency',
                               'extra', dict(requires=[]))], 'dependency-extra')):
            with self.subTest(code=code):
                envelope = builder.envelope('package', dict(
                    package=row, dependencies=m.ordered(records)))
                self.reject(lambda: builder.m.apply(envelope), code)
        unsupported = m.c.record('module-dependency', 'not-supported',
                                 dict(requires=[]))
        bad_package = m.c.record('module-package', builder.cfg['module_id'],
            dict(row['payload'], dependencies=[unsupported['ref']]))
        self.reject(lambda: builder.m.apply(builder.envelope('package', dict(
            package=bad_package, dependencies=[unsupported]))),
            'unsupported-dependency')
        cyclic = m.c.record('module-dependency', 'module-leaf', dict(
            requires=[dependency['ref']]))
        cyclic_package = m.c.record('module-package', builder.cfg['module_id'],
            dict(row['payload'], dependencies=[cyclic['ref']]))
        with self.assertRaises(m.Rejection):
            builder.m.apply(builder.envelope('package', dict(
                package=cyclic_package, dependencies=[cyclic])))

    def test_native_duplicate_file_and_wider_valid_closure_refuse(self):
        builder = _builder('module-root')
        child = m.c.record('module-dependency', 'module-child', dict(requires=[]))
        root = m.c.record('module-dependency', 'module-leaf',
                          dict(requires=[child['ref']]))
        definition = builder.definition_row(dependencies=[dict(
            id=root['ref']['id'], supported=[root['ref']])])
        builder.define(definition)
        encoded = d.data([dict(self.binding, dependency=root['ref'])])
        row, _ = builder.package_rows(definition=definition['ref'])
        body = copy.deepcopy(row['payload'])
        body['dependencies'] = [root['ref']]
        body['files'].append(dict(path=d.FILE, hex=encoded.hex(),
                                  digest='sha256:' + hashlib.sha256(encoded).hexdigest(),
                                  length=len(encoded)))
        body['files'].sort(key=lambda item: item['path'])
        metadata = [{key: value for key, value in item.items() if key != 'hex'}
                    for item in body['files']]
        body['length'] = sum(item['length'] for item in body['files'])
        body['content_digest'] = m.c.digest(metadata)
        package = m.c.record('module-package', builder.cfg['module_id'], body)
        result = builder.package(rows=(package, m.ordered([child, root])))
        self.assertEqual(builder.decision(result), 'registered')
        proof = dict(config=copy.deepcopy(builder.cfg), history=builder.m.history())
        self.reject(lambda: d.read_package(proof, package['ref']),
                    'dependency-profile')

        duplicate = copy.deepcopy(body)
        duplicate['files'].append(copy.deepcopy(next(
            item for item in duplicate['files'] if item['path'] == d.FILE)))
        duplicate['files'].sort(key=lambda item: item['path'])
        metadata = [{key: value for key, value in item.items() if key != 'hex'}
                    for item in duplicate['files']]
        duplicate['length'] = sum(item['length'] for item in duplicate['files'])
        duplicate['content_digest'] = m.c.digest(metadata)
        duplicate_package = m.c.record('module-package', builder.cfg['module_id'],
                                       duplicate, '2')
        self.reject(lambda: builder.m.apply(builder.envelope('package', dict(
            package=duplicate_package, dependencies=m.ordered([child, root])))),
            'file-path-collision')


if __name__ == '__main__':
    unittest.main()
