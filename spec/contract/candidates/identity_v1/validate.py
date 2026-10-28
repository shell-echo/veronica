#!/usr/bin/env python3
"""Unissued CT01 candidate. Pure fixture validation, never platform admission."""
import argparse
from decimal import Decimal, DecimalException
import hashlib
import json
import math
from pathlib import Path
import unicodedata

import cbor2
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.exceptions import NoSuchResource, Unresolvable
import rfc8785

ROOT = Path(__file__).resolve().parent
LIMIT = 65536
DEPTH = 32
MAX_INTEGER = 2**53 - 1
DIALECT = 'https://json-schema.org/draft/2020-12/schema'
IDS = {n: 'urn:veronica:ct01:unissued:' + n for n in ('identity', 'reference', 'fixture')}
ENCODING = 'veronica-contract-payload-jcs-v1'
TARGET = 'fixture.note.v1'
CHECKS = ('identity.encode', 'identity.decode', 'identity.admit', 'identity.claim',
          'reference', 'shape.reference', 'json.canonical', 'payload.digest')
SOURCES = ('bp00.identity', 'bp00.references', 'ct01.jcs', 'ct01.resources', 'ct01.fixture-context')


class Rejection(ValueError):
    def __init__(self, layer, code):
        self.layer, self.code = layer, code
        super().__init__(layer + ':' + code)


def reject(layer, code):
    raise Rejection(layer, code)


def text_bytes(value):
    if type(value) is not str:
        reject('shape', 'string')
    if len(value) > LIMIT:
        reject('resource', 'size')
    try:
        data = value.encode('utf8', 'strict')
    except UnicodeError:
        reject('parse', 'unicode')
    if len(data) > LIMIT:
        reject('resource', 'size')
    return data


def json_value(value):
    """Bound exact JSON primitives before schema/JCS; no user callbacks or coercion."""
    budget = 0

    def walk(v, depth):
        nonlocal budget
        budget += 1
        if depth > DEPTH:
            reject('resource', 'depth')
        if budget > LIMIT:
            reject('resource', 'size')
        t = type(v)
        if t is str:
            budget += len(text_bytes(v))
        elif v is None or t is bool:
            pass
        elif t is int:
            if abs(v) > MAX_INTEGER:
                reject('parse', 'number-domain')
        elif t is float:
            if not math.isfinite(v):
                reject('parse', 'number-domain')
        elif t is list:
            if len(v) > LIMIT:
                reject('resource', 'size')
            for item in v:
                walk(item, depth + 1)
        elif t is dict:
            if len(v) > LIMIT:
                reject('resource', 'size')
            for k, item in v.items():
                if type(k) is not str:
                    reject('shape', 'json-type')
                walk(k, depth + 1)
                walk(item, depth + 1)
        else:
            reject('shape', 'json-type')
        if budget > LIMIT:
            reject('resource', 'size')
    walk(value, 0)
    return value


def parse_json(raw):
    if type(raw) is str:
        raw = text_bytes(raw)
    if type(raw) is not bytes:
        reject('parse', 'input-type')
    if len(raw) > LIMIT:
        reject('resource', 'size')
    try:
        text = raw.decode('utf8', 'strict')
    except UnicodeError:
        reject('parse', 'unicode')
    if text.startswith('\ufeff'):
        reject('parse', 'bom')

    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                reject('parse', 'duplicate-key')
            result[key] = value
        return result

    def integer(token):
        if len(token.lstrip('-')) > 16:
            reject('parse', 'number-domain')
        value = int(token)
        if abs(value) > MAX_INTEGER:
            reject('parse', 'number-domain')
        return value

    def decimal(token):
        try:
            exact = Decimal(token)
            value = float(exact)
        except (DecimalException, OverflowError, ValueError):
            reject('parse', 'number-domain')
        if not math.isfinite(value):
            reject('parse', 'number-domain')
        # Reject decimal precision loss, even where generic JCS permits rounding.
        if Decimal(rfc8785.dumps(value).decode('ascii')) != exact:
            reject('parse', 'number-precision')
        return value

    try:
        value = json.loads(text, object_pairs_hook=pairs, parse_int=integer,
                           parse_float=decimal, parse_constant=lambda _: reject('parse', 'number-domain'))
    except Rejection:
        raise
    except RecursionError:
        reject('resource', 'depth')
    except (ValueError, OverflowError):
        reject('parse', 'json')
    return json_value(value)


def read_json(path):
    with path.open('rb') as stream:
        raw = stream.read(LIMIT + 1)
    return parse_json(raw)


def canonical_json(value):
    json_value(value)
    data = rfc8785.dumps(value)
    if len(data) > LIMIT:
        reject('resource', 'size')
    return data


def identity_parts(value):
    if type(value) is not list or len(value) not in (3, 4) or any(type(x) is not str for x in value):
        reject('shape', 'identity-tuple')
    total = 1
    for part in value:
        raw = text_bytes(part)
        if unicodedata.normalize('NFC', part) != part:
            reject('canonical', 'nfc')
        total += len(raw) + (1 if len(raw) < 24 else 2 if len(raw) < 256 else 3 if len(raw) < 65536 else 5)
    if total > LIMIT:
        reject('resource', 'size')
    return value


def encode_identity(value):
    identity_parts(value)  # Must precede native encode (including cyclic/subclass input).
    return cbor2.dumps(value, canonical=True)


def decode_identity(raw):
    if type(raw) is not bytes:
        reject('parse', 'input-type')
    if len(raw) > LIMIT:
        reject('resource', 'size')
    if not raw or raw[0] not in (0x83, 0x84):
        reject('canonical', 'cbor-profile')
    count, pos = raw[0] - 0x80, 1
    for _ in range(count):
        if pos >= len(raw):
            reject('canonical', 'cbor-profile')
        first = raw[pos]
        pos += 1
        if first >> 5 != 3:
            reject('canonical', 'cbor-profile')
        additional = first & 31
        if additional < 24:
            length = additional
        elif additional in (24, 25, 26, 27):
            width = 1 << (additional - 24)
            if pos + width > len(raw):
                reject('canonical', 'cbor-profile')
            length = int.from_bytes(raw[pos:pos + width], 'big')
            pos += width
            if length < {1: 24, 2: 256, 4: 65536, 8: 2**32}[width]:
                reject('canonical', 'cbor-profile')
        else:
            reject('canonical', 'cbor-profile')
        if length > LIMIT:
            reject('resource', 'size')
        if pos + length > len(raw):
            reject('canonical', 'cbor-profile')
        pos += length
    if pos != len(raw):
        reject('canonical', 'cbor-profile')
    # Only fixed flat framing reaches the mature decoder; no built-in tag can run.
    try:
        value = cbor2.loads(raw, max_depth=2, allow_indefinite=False, str_errors='strict')
    except (ValueError, UnicodeError, cbor2.CBORDecodeError):
        reject('parse', 'unicode')
    if encode_identity(value) != raw:
        reject('canonical', 'cbor-profile')
    return value


def no_retrieve(uri):
    raise NoSuchResource(ref=uri)


class Schemas:
    def __init__(self, root=ROOT / 'schemas'):
        if {p.name for p in root.iterdir()} != {n + '.schema.json' for n in IDS}:
            reject('shape', 'schema-closure')
        schemas = {n: read_json(root / (n + '.schema.json')) for n in IDS}
        for name, schema in schemas.items():
            if schema.get('$id') != IDS[name] or schema.get('$schema') != DIALECT:
                reject('shape', 'schema-identity')
            self.check_keywords(schema)
            Draft202012Validator.check_schema(schema)
        registry = Registry(retrieve=no_retrieve).with_resources(
            (IDS[n], Resource.from_contents(s)) for n, s in schemas.items())
        self.validators = {n: Draft202012Validator(s, registry=registry) for n, s in schemas.items()}

    @staticmethod
    def check_keywords(schema):
        if type(schema) is dict:
            if 'format' in schema or '$dynamicRef' in schema:
                reject('shape', 'unknown-check')
            ref = schema.get('$ref')
            if ref is not None and ref.split('#', 1)[0] not in ('', *IDS.values()):
                reject('shape', 'schema-reference')
            for value in schema.values():
                Schemas.check_keywords(value)
        elif type(schema) is list:
            for value in schema:
                Schemas.check_keywords(value)

    def check(self, name, value, definition=None):
        json_value(value)
        if name not in self.validators:
            reject('shape', 'unknown-check')
        validator = self.validators[name]
        if definition:
            if definition not in validator.schema.get('$defs', {}):
                reject('shape', 'unknown-check')
            validator = validator.evolve(schema={'$ref': IDS[name] + '#/$defs/' + definition})
        try:
            if next(validator.iter_errors(value), None) is not None:
                reject('shape', 'schema')
        except Unresolvable:
            reject('shape', 'schema-reference')


class FixtureContext:
    """Explicit snapshot oracle only. No registry/issuance/currentness authority."""
    def __init__(self, data, schemas):
        schemas.check('fixture', data, 'context')
        self.schemas = schemas
        self.spaces = {}
        for space in data['spaces']:
            name = space['space']
            if name in self.spaces or len(set(space['owners'])) != len(space['owners']):
                reject('semantic', 'context-duplicate')
            for part in [name, *space['owners']]:
                if unicodedata.normalize('NFC', part) != part:
                    reject('canonical', 'nfc')
            self.spaces[name] = {'owners': tuple(space['owners']), 'versioned': space['versioned']}
        self.facts, self.retired = {}, set()
        for fact in data['facts']:
            digest = self.payload_digest(fact)
            key = tuple(fact['identity'])
            if key in self.facts:
                reject('semantic', 'context-duplicate')
            self.facts[key] = digest
        for value in data['retired']:
            self.admit(value)
            key = tuple(value)
            if key in self.retired or key in self.facts:
                reject('semantic', 'context-duplicate')
            self.retired.add(key)

    def admit(self, identity):
        self.schemas.check('identity', identity)
        identity_parts(identity)
        space = self.spaces.get(identity[0])
        if space is None:
            reject('semantic', 'unknown-space')
        if identity[1] not in space['owners']:
            reject('semantic', 'unknown-owner')
        if len(identity) != (4 if space['versioned'] else 3):
            reject('semantic', 'arity')
        return 'fixture-valid'

    def claim(self, identity):
        self.admit(identity)
        if tuple(identity) in self.facts or tuple(identity) in self.retired:
            reject('semantic', 'identity-reuse')
        return 'fixture-absent'

    def payload_digest(self, fact):
        self.schemas.check('fixture', fact, 'note')
        self.admit(fact['identity'])
        if fact['identity'][0] != 'fixture.note' or len(fact['identity']) != 4:
            reject('semantic', 'type-binding')
        tags = fact['payload']['tags']
        if tags != sorted(set(tags), key=lambda x: x.encode('utf8')):
            reject('semantic', 'set-order')
        return 'sha256:' + hashlib.sha256(canonical_json(fact)).hexdigest()

    def reference(self, ref):
        self.schemas.check('reference', ref)
        self.admit(ref['identity'])
        if ref['identity'][0] != 'fixture.note' or len(ref['identity']) != 4:
            reject('semantic', 'type-binding')
        key = tuple(ref['identity'])
        if ref['kind'] == 'PlannedTargetRef':
            self.claim(ref['identity'])
            return 'fixture-planned'
        digest = self.facts.get(key)
        if digest is None:
            reject('semantic', 'unresolved-fact')
        if digest != ref['content_digest']:
            reject('semantic', 'digest-mismatch')
        return 'fixture-existing'


def evaluate(case, context, schemas):
    check, value = case['check'], case['input']
    if check == 'identity.encode':
        return encode_identity(value).hex()
    if check == 'identity.decode':
        if type(value) is not str:
            reject('parse', 'input-type')
        if len(value) > LIMIT * 2:
            reject('resource', 'size')
        try:
            raw = bytes.fromhex(value)
        except ValueError:
            reject('parse', 'hex')
        return decode_identity(raw)
    if check == 'identity.admit':
        return context.admit(value)
    if check == 'identity.claim':
        return context.claim(value)
    if check == 'reference':
        return context.reference(value)
    if check == 'shape.reference':
        schemas.check('reference', value)
        return 'shape-valid'
    if check == 'json.canonical':
        return canonical_json(parse_json(value)).hex()
    if check == 'payload.digest':
        return context.payload_digest(value)
    reject('shape', 'unknown-check')


def run_fixtures(root=ROOT):
    schemas = Schemas(root / 'schemas')
    files = ('identity.json', 'reference.json', 'canonical_payload.json')
    if {p.name for p in (root / 'fixtures').iterdir()} != set(files):
        reject('shape', 'fixture-closure')
    seen, counts = set(), {}
    for filename in files:
        data = read_json(root / 'fixtures' / filename)
        schemas.check('fixture', data)
        context = FixtureContext(data['context'], schemas)
        for case in data['cases']:
            if case['id'] in seen:
                reject('semantic', 'fixture-duplicate')
            seen.add(case['id'])
            try:
                actual = {'outcome': 'pass', 'value': evaluate(case, context, schemas)}
            except Rejection as e:
                actual = {'outcome': 'reject', 'layer': e.layer, 'code': e.code}
            if actual != case['expected']:
                raise AssertionError('%s: expected %r; got %r' % (case['id'], case['expected'], actual))
        counts[filename] = len(data['cases'])
    return {'result': 'bounded-artifact-validation-pass', 'fixtures': counts,
            'total': len(seen), 'platform_gate': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true', required=True)
    parser.parse_args()
    print(json.dumps(run_fixtures(), indent=2))
