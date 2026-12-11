"""Finite Memory content declarations. No issuance, current, lawful read or use."""
from dataclasses import dataclass, field
from functools import lru_cache
import hashlib
import re
import unicodedata

import run as launcher

helper = launcher.helpers()
c = helper.load_checked('_memory_r36_json', launcher.REPO / 'spec/contract/candidates/identity_v1/validate.py',
                        launcher.EXPECTED['codec_sha256'])
AUTHORITY = 'BP01 Context Authority'
KINDS = {'Record': 'MemoryRecordRevision', 'Cut': 'MemorySourceCut'}
UNPROVEN = ('original_sources_and_namespace_authentication', 'source_and_record_currentness',
            'ordinary_read_handling_final_authorization_and_disclosure',
            'all_applicable_current_original_source_and_BP03_predicates',
            'record_absence_CAS_bounds_successors_and_destination_import',
            'atomic_registration_claim_merge_idempotency_publication_and_recovery',
            'actual_new_consumer_revalidation', 'physical_durability_and_runtime')


def need(value, code):
    if not value:
        raise c.Rejection('memory-r36-content', code)


def digest(raw):
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


@lru_cache(maxsize=1)
def validators():
    launcher.accepted_inputs()
    schema = c.parse_json(helper.checked(launcher.ROOT / 'memory.schema.json', launcher.EXPECTED['schema_sha256']))
    c.Draft202012Validator.check_schema(schema)
    registry = c.Registry(retrieve=c.no_retrieve).with_resource(schema['$id'], c.Resource.from_contents(schema))
    return {name: c.Draft202012Validator({'$ref': schema['$id']+'#/$defs/'+name}, registry=registry)
            for name in ('Record', 'Cut', 'RecordRef', 'CutRef', 'Key')}


def _logical(identity):
    return {k: identity[k] for k in ('space', 'namespace_owner', 'local_identity')}


def _tokens(value, path=()):
    # Structural labels/identities are exact. Retained text and narrative loss
    # descriptions are preserved verbatim, never silently trimmed or normalized.
    if type(value) is str:
        if path[-1:] == ('content',) or any(k in path for k in ('reason', 'omissions', 'uncertainty')):
            return
        need(value == unicodedata.normalize('NFC', value) and value == value.strip(), 'noncanonical-token')
        need('*' not in value and not any(unicodedata.category(ch) in ('Cc', 'Cs') for ch in value), 'token-domain')
        if path[-1:] == ('digest',):
            need(re.fullmatch(r'sha256:[0-9a-f]{64}', value) is not None, 'digest-domain')
    elif type(value) is dict:
        for key, child in value.items():
            _tokens(child, path+(key,))
    elif type(value) is list:
        for child in value:
            _tokens(child, path)


def _references(value, seen):
    if type(value) is dict:
        if set(value) == {'type', 'issuer', 'identity', 'digest'}:
            ident = value['identity']
            key = tuple(ident[k] for k in ('space', 'namespace_owner', 'local_identity'))+(ident.get('revision'),)
            need(key not in seen or seen[key] == value, 'reference-rebind')
            seen[key] = value
            if value['type'] in KINDS.values():
                need(value['issuer'] == AUTHORITY and ident['namespace_owner'] == AUTHORITY, 'memory-ref-owner')
                need(('revision' in ident) == (value['type'] == KINDS['Record']), 'memory-ref-identity-kind')
        for child in value.values():
            _references(child, seen)
    elif type(value) is list:
        for child in value:
            _references(child, seen)


def _provenance(record, seen):
    for source in record['original_sources']:
        key = c.canonical_json(source['original_ref'])
        lineage = source['original_lineage']
        need(key not in seen or seen[key] == lineage, 'original-lineage-rebind')
        seen[key] = lineage


def _ref(kind, root, raw):
    return dict(type=KINDS[kind], issuer=root['issuer'], identity=root['identity'], digest=digest(raw))


def _key(kind, root):
    return dict(kind=KINDS[kind], authority=AUTHORITY, allocation=root['allocation'], identity=_logical(root['identity']))


def _loss(row):
    # A declared lossless representation cannot simultaneously declare omissions.
    # This is consistency of the supplied declaration, not proof of fidelity.
    need(row['loss'] != 'lossless' or not row['omissions'], 'lossless-omission')


def _subset(actual, maximum):
    for key in ('subjects', 'purposes', 'scopes'):
        allowed = {c.canonical_json(v) for v in maximum[key]}
        need(all(c.canonical_json(v) in allowed for v in actual[key]), 'declared-bounds-widen')


def encode(kind, value):
    c.json_value(value)
    need(type(kind) is str and kind in validators(), 'kind')
    need(not list(validators()[kind].iter_errors(value)), 'schema')
    _tokens(value)
    _references(value, {})
    if kind in ('RecordRef', 'CutRef'):
        need(value['identity']['namespace_owner'] == AUTHORITY, 'memory-ref-owner')
    if kind == 'Key':
        need(value['allocation']['namespace_owner'] == AUTHORITY and
             value['identity']['namespace_owner'] == AUTHORITY, 'memory-key-owner')
    if kind in KINDS:
        need(value['identity']['namespace_owner'] == AUTHORITY and
             value['allocation']['namespace_owner'] == AUTHORITY, 'memory-owner')
        if kind == 'Record':
            _subset(value['declared_bounds'], value['maximum_bounds'])
            need(value['material']['digest'] == digest(value['material']['content'].encode('utf8')), 'material-integrity')
            _provenance(value, {})
            _loss(value['transformation'])
            for source in value['original_sources']:
                _loss(source['representation'])
        else:
            _loss(value['representation'])
    return c.canonical_json(value)


def decode(kind, raw):
    need(type(raw) is bytes, 'bytes-required')
    value = c.parse_json(raw)
    need(encode(kind, value) == raw, 'noncanonical-bytes')
    return value


def _closure(kind, raw, record_contents):
    root = decode(kind, raw)
    need(type(record_contents) is tuple, 'record-tuple')
    count = len(root['selected_records']) if kind == 'Cut' else 0
    need(len(record_contents) == count, 'record-cardinality')
    need(all(type(frame) is bytes for frame in record_contents), 'record-bytes')
    need(len(raw)+sum(len(frame) for frame in record_contents) <= 2*1024*1024, 'closure-budget')
    seen = {}
    _references(_ref(kind, root, raw), seen)
    _references(root, seen)
    provenance, combined = {}, {key: [] for key in ('subjects', 'purposes', 'scopes')}
    for selected, frame in zip(root.get('selected_records', ()), record_contents):
        record = decode('Record', frame)
        need(selected == _ref('Record', record, frame), 'ordered-record-binding')
        _references(record, seen)
        _provenance(record, provenance)
        for key in combined:
            combined[key].extend(record['declared_bounds'][key])
    if kind == 'Cut':
        _subset(root['declared_bounds'], combined)
    return root


@dataclass(frozen=True)
class Comparison:
    ref: bytes
    key: bytes
    content_matches: bool = field(default=True, init=False)
    unresolved: bool = field(default=True, init=False)
    usable: bool = field(default=False, init=False)
    source_verified: bool = field(default=False, init=False)
    current_verified: bool = field(default=False, init=False)
    lawful_read: bool = field(default=False, init=False)
    use_authorized: bool = field(default=False, init=False)
    execution_authorized: bool = field(default=False, init=False)
    witness_pass: bool = field(default=False, init=False)
    gate_pass: bool = field(default=False, init=False)
    unproven: tuple = field(default=UNPROVEN, init=False)


def compare(kind, raw, *, record_contents=(), expected_raw, expected_records=(), expected_ref,
            expected_key, actual_key):
    """Check BOTH complete closures against independently chosen whole bytes/Ref/key.

    All arguments are private declarations. Caller independence, real owner,
    source, permission and currentness cannot be inferred from equality. No
    mutation or registration occurs and replay never grants a fresh permission.
    """
    need(type(kind) is str and kind in KINDS, 'root-kind')
    actual = _closure(kind, raw, record_contents)
    expected = _closure(kind, expected_raw, expected_records)
    chosen_ref = decode(kind+'Ref', expected_ref)
    chosen_key = decode('Key', expected_key)
    routed_key = decode('Key', actual_key)
    need(chosen_ref == _ref(kind, expected, expected_raw), 'independent-full-ref')
    need(chosen_key == _key(kind, expected), 'independent-key')
    need(routed_key == _key(kind, actual) and routed_key == chosen_key, 'actual-route-key')
    need(raw == expected_raw and record_contents == expected_records, 'independent-whole-content')
    return Comparison(expected_ref, expected_key)
