"""Closed inert CT71 dependency bytes from an actual CT39 package journal.

This module checks native package facts and the declared reference shapes. The
target package, physical subject and their current admission are separate live
joins made by the CT71 consumers; a file cannot issue any of those facts.
"""
import copy
import hashlib

import shared


base = shared.base
m = base.l.a.f.m
s = base.l.a.s
need = m.need

FILE = 'veronica/ct71-dependencies.json'
ENCODING = 'ct71.module-dependencies-v1'
PROFILE = 'ct71.dependency-package-v1'
_BINDING_KEYS = {'dependency', 'target_package', 'target_subject'}
_REF_KEYS = {'kind', 'id', 'revision', 'digest'}
_SUBJECT_KEYS = {'branch', 'owner', 'id', 'revision', 'digest'}


def package_proof_shape(proof, reference, schemas):
    """Reject malformed caller containers before any replay or key lookup."""
    need(type(reference) is dict and set(reference) == _REF_KEYS,
         'dependency-native-ref-shape')
    schemas.check(reference, 'ref')
    need(reference['kind'] == 'module-package', 'dependency-native-ref-kind')
    need(type(proof) is dict and set(proof) == {'config', 'history'},
         'native-package-proof-shape')
    schemas.check(proof['config'], 'config')
    need(type(proof['history']) in (list, tuple) and len(proof['history']) <= 64,
         'history-limit')


def _binding(row, native_schemas, subject_schemas):
    need(type(row) is dict and set(row) == _BINDING_KEYS, 'dependency-binding-shape')
    for name, kind in (('dependency', 'module-dependency'),
                       ('target_package', 'module-package')):
        reference = row[name]
        need(type(reference) is dict and set(reference) == _REF_KEYS,
             'dependency-native-ref-shape')
        native_schemas.check(reference, 'ref')
        need(reference['kind'] == kind, 'dependency-native-ref-kind')
    subject = row['target_subject']
    need(type(subject) is dict and set(subject) == _SUBJECT_KEYS,
         'dependency-subject-ref-shape')
    subject_schemas.check(subject, 'subject_ref')
    need(subject['branch'] == 'ModulePackageRevision' and
         subject['owner'] == s.BRANCH_OWNERS['ModulePackageRevision'],
         'dependency-subject-role')


def data(bindings):
    """Canonical complete mapping, not evidence that any target is current."""
    need(type(bindings) is list and len(bindings) <= 1, 'dependency-binding-count')
    native_schemas, subject_schemas = m.Schemas(), s.Schemas()
    for row in bindings:
        _binding(row, native_schemas, subject_schemas)
    encoded = base.l.a.raw(dict(encoding=ENCODING,
                                bindings=copy.deepcopy(bindings)))
    need(len(encoded) <= 1024, 'dependency-file-size')
    return encoded


def _native_record(model, reference, kind):
    need(type(reference) is dict and set(reference) == _REF_KEYS,
         'native-record-ref-shape')
    model.schemas.check(reference, 'ref')
    need(reference['kind'] == kind, 'native-record-kind')
    payload = copy.deepcopy(model._resolve(reference, kind))
    row = m.c.record(kind, reference['id'], payload, reference['revision'])
    need(row['ref'] == reference, 'native-record-digest')
    return row


def read_package(proof, reference):
    """Replay a native CT39 owner and inspect its exact registered package."""
    schemas = m.Schemas()
    package_proof_shape(proof, reference, schemas)
    model = m.Model(proof['config'], proof['history'], schemas)
    model._integrity()
    package = _native_record(model, reference, 'module-package')
    body = package['payload']
    definition = _native_record(model, body['definition'], 'module-definition')
    files = [row for row in body['files'] if row['path'] == FILE]
    need(len(files) == 1, 'dependency-file-unique')
    file = files[0]
    payload_bytes = bytes.fromhex(file['hex'])
    need(file['length'] == len(payload_bytes) and
         file['digest'] == 'sha256:' + hashlib.sha256(payload_bytes).hexdigest(),
         'dependency-file-integrity')
    parsed = m.common.parse_json(payload_bytes)
    need(type(parsed) is dict and set(parsed) == {'encoding', 'bindings'} and
         parsed['encoding'] == ENCODING, 'dependency-file-shape')
    bindings = parsed['bindings']
    need(payload_bytes == data(bindings), 'dependency-file-canonical')

    roots = body['dependencies']
    need(len(roots) == len(bindings), 'dependency-root-count')
    declared = definition['payload']['dependencies']
    need(len(declared) == len(roots), 'dependency-definition-count')
    dependencies = []
    if roots:
        native = _native_record(model, roots[0], 'module-dependency')
        need(native['payload']['requires'] == [], 'dependency-profile')
        need(bindings[0]['dependency'] == native['ref'], 'dependency-root-binding')
        need(bindings[0]['target_package']['id'] != reference['id'],
             'dependency-self-target')
        need(declared[0]['id'] == native['ref']['id'] and
             native['ref'] in declared[0]['supported'],
             'dependency-definition-support')
        dependencies.append(native)
    return dict(package=package, definition=definition,
                dependencies=dependencies, bindings=copy.deepcopy(parsed))


def manifest(proof, reference):
    """A full source projection for the physical CT49 package file."""
    return base.l.a.raw(dict(profile=PROFILE, **read_package(proof, reference)))
