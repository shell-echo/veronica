"""Typed declared mandate content; comparison never authenticates or authorizes."""
from dataclasses import dataclass, field
from datetime import datetime
from functools import lru_cache
import hashlib
import re
import unicodedata

import run as launcher

helper = launcher.helpers()
c = helper.load_checked('_mandate_json_codec', launcher.REPO / 'spec/contract/candidates/identity_v1/validate.py', launcher.EXPECTED['codec_sha256'])
Rejection = c.Rejection
CONSUMERS = ('Lineage Authority', 'BP03 Authorization Authority')
UNPROVEN = ('original_designation_and_delegation', 'source_and_verifier_authenticity',
            'independent_currentness_and_boundary_ordering', 'original_disclosure_and_applicability',
            'exclusive_claim_and_state_continuity', 'seed_semantics_and_owner_admission')


def need(value, code):
    if not value:
        raise Rejection('commissioning-mandate-content', code)


def digest(raw):
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _text_domain(value):
    if type(value) is str:
        need(value == unicodedata.normalize('NFC', value), 'noncanonical-unicode')
        need(not any(unicodedata.category(char) == 'Cc' for char in value), 'control-character')
    elif type(value) is dict:
        for key, child in value.items():
            _text_domain(key)
            _text_domain(child)
    elif type(value) is list:
        for child in value:
            _text_domain(child)


@lru_cache(maxsize=1)
def _validators():
    schema = c.parse_json(helper.checked(launcher.ROOT / 'mandate.schema.json', launcher.EXPECTED['schema_sha256']))
    c.Draft202012Validator.check_schema(schema)
    registry = c.Registry(retrieve=c.no_retrieve).with_resource(schema['$id'], c.Resource.from_contents(schema))
    return {kind: c.Draft202012Validator({'$ref': schema['$id'] + '#/$defs/' + kind}, registry=registry)
            for kind in ('Mandate', 'Expectation')}


@lru_cache(maxsize=2)
def _seed_validator(name):
    files = (('mandate.schema.json', 'schema_sha256'),
             ('lineage_seed.schema.json', 'lineage_schema_sha256'),
             ('bp03_seed.schema.json', 'bp03_schema_sha256'))
    need(name in ('lineage_seed.schema.json', 'bp03_seed.schema.json'), 'seed-kind')
    schemas = {file: c.parse_json(helper.checked(launcher.ROOT / file, launcher.EXPECTED[pin]))
               for file, pin in files}
    for schema in schemas.values():
        c.Draft202012Validator.check_schema(schema)
    registry = c.Registry(retrieve=c.no_retrieve).with_resources(
        (s['$id'], c.Resource.from_contents(s)) for s in schemas.values())
    return c.Draft202012Validator(schemas[name], registry=registry)


def _encode_seed(value, name):
    c.json_value(value)
    _text_domain(value)
    need(not list(_seed_validator(name).iter_errors(value)), 'seed-schema')
    _reference_bindings(value['binding'])
    return c.canonical_json(value)


def _decode_seed(raw, name):
    need(type(raw) is bytes, 'seed-bytes-required')
    value = c.parse_json(raw)
    need(_encode_seed(value, name) == raw, 'seed-noncanonical-bytes')
    return value


def _seed_binding(binding, owner):
    expected = {k: binding[k] for k in ('mandate_identity', 'installation', 'state_allocation', 'environment', 'blueprint', 'initial_actor')}
    expected['writer'] = binding['owners'][owner]
    claim = binding['claim']
    expected['claim'] = {k: claim[k] for k in ('custody', 'reference', 'idempotency')}
    expected['claim']['substep'] = claim['substeps'][owner]
    return expected


def _source_input_checks(binding, sources):
    # Finite direct declarations, never authentication/currentness or a full graph proof.
    actor = binding['initial_actor']
    required = {c.canonical_json(actor[k]) for k in ('namespace_source', 'authentication_source')}
    complete = required <= {c.canonical_json(s['source']) for s in sources}
    actor_key = tuple(actor['identity'][k] for k in ('space', 'namespace_owner', 'local_identity'))
    future_policy = binding['initial_policy']['planned']
    inputs = [actor[k] for k in ('namespace_source', 'authentication_source')]
    inputs += [s[k] for s in sources for k in ('source', 'material')]
    cycle = any(ref == future_policy or
                tuple(ref['identity'][k] for k in ('space', 'namespace_owner', 'local_identity')) == actor_key
                for ref in inputs)
    return complete, cycle


def _seed_result(base, seed, expected, prefix, complete, cycle):
    mismatches = list(base.mismatches)
    mismatches.extend(prefix + '.' + key for key, value in expected.items() if seed[key] != value)
    if not complete:
        mismatches.append(prefix + '.incomplete_source_inputs')
    if cycle:
        mismatches.append(prefix + '.source_cycle')
    return ContentComparison(base.mandate_digest, base.consumer, tuple(mismatches))


def _time(text):
    need(type(text) is str and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z', text) is not None, 'timestamp')
    try:
        return datetime.fromisoformat(text[:-1] + '+00:00')
    except ValueError:
        need(False, 'timestamp-calendar')


def _relationships(binding):
    need(binding['mandate_identity']['namespace_owner'] == binding['issuer']['authority'], 'mandate-issuer-binding')
    need(_time(binding['validity']['not_before']) < _time(binding['validity']['not_after']), 'validity-order')
    _reference_bindings(binding)


def _reference_bindings(value):
    refs = {}

    def walk(value):
        if type(value) is dict:
            if set(value) == {'identity', 'digest'}:
                key = tuple(value['identity'][k] for k in ('space', 'namespace_owner', 'local_identity', 'revision'))
                need(key not in refs or refs[key] == value['digest'], 'reference-digest-rebinding')
                refs[key] = value['digest']
            for child in value.values():
                walk(child)
        elif type(value) is list:
            for child in value:
                walk(child)
    walk(value)


def encode(kind, value):
    """Closed private content format; schema/identity syntax is not source admission."""
    need(type(kind) is str and kind in ('Mandate', 'Expectation'), 'kind')
    c.json_value(value)
    _text_domain(value)
    need(kind in _validators() and not list(_validators()[kind].iter_errors(value)), 'schema')
    _relationships(value['binding'])
    return c.canonical_json(value)


def decode(kind, raw):
    need(type(kind) is str and kind in ('Mandate', 'Expectation'), 'kind')
    need(type(raw) is bytes, 'bytes-required')
    value = c.parse_json(raw)
    need(encode(kind, value) == raw, 'noncanonical-bytes')
    return value


def _not_authorization(self):
    raise TypeError('Content comparison is not an authorization or admission')


@dataclass(frozen=True)
class ContentComparison:
    mandate_digest: str
    consumer: str
    mismatches: tuple[str, ...]
    unresolved: tuple[str, ...] = field(init=False, default=UNPROVEN)

    @property
    def content_matches(self):
        return not self.mismatches

    __bool__ = _not_authorization


@dataclass(frozen=True)
class WriterComparison:
    lineage: ContentComparison
    bp03: ContentComparison
    unresolved: tuple[str, ...] = field(init=False, default=UNPROVEN)

    @property
    def content_matches(self):
        return self.lineage.content_matches and self.bp03.content_matches

    __bool__ = _not_authorization



def compare(mandate_raw, *, expectation_raw, consumer, lineage_seed, bp03_seed, observed_at):
    """Compare exact declarations/bytes only; caller time does not prove currentness."""
    need(type(consumer) is str and consumer in CONSUMERS, 'consumer')
    mandate = decode('Mandate', mandate_raw)
    expected = decode('Expectation', expectation_raw)
    for raw in (lineage_seed, bp03_seed):
        need(type(raw) is bytes and 0 < len(raw) <= c.LIMIT, 'seed-bytes-budget')
    at = _time(observed_at)
    actual_digest = digest(mandate_raw)
    mismatches = []
    if expected['consumer'] != consumer:
        mismatches.append('consumer')
    if expected['mandate_digest'] != actual_digest:
        mismatches.append('mandate_digest')
    binding = mandate['binding']
    for key in binding:
        if binding[key] != expected['binding'][key]:
            mismatches.append('binding.' + key)
    for slot, raw in (('lineage', lineage_seed), ('bp03', bp03_seed)):
        if digest(raw) != binding['seed_payloads'][slot]:
            mismatches.append(slot + '_seed')
    if not (_time(binding['validity']['not_before']) <= at < _time(binding['validity']['not_after'])):
        mismatches.append('observed_window')
    return ContentComparison(actual_digest, consumer, tuple(mismatches))


def compare_writers(lineage_mandate_raw, bp03_mandate_raw, *, lineage_expectation_raw,
                    bp03_expectation_raw, lineage_seed, bp03_seed, observed_at):
    lineage = compare(lineage_mandate_raw, expectation_raw=lineage_expectation_raw, consumer=CONSUMERS[0],
                      lineage_seed=lineage_seed, bp03_seed=bp03_seed, observed_at=observed_at)
    bp03 = compare(bp03_mandate_raw, expectation_raw=bp03_expectation_raw, consumer=CONSUMERS[1],
                   lineage_seed=lineage_seed, bp03_seed=bp03_seed, observed_at=observed_at)
    need(lineage_mandate_raw == bp03_mandate_raw, 'writer-mandate-mismatch')
    return WriterComparison(lineage, bp03)
