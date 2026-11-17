"""Unissued Witness branch design relations. No source read, execution or verdict."""
from dataclasses import dataclass, field
from functools import lru_cache
import hashlib
import unicodedata

import run as launcher

parent = launcher.parent()
helper = parent.helpers()
c = helper.load_checked('_witness_branch_json', launcher.REPO / 'spec/contract/candidates/identity_v1/validate.py', parent.EXPECTED['codec_sha256'])
Rejection = c.Rejection
ENCODING = 'veronica-witness-branch-design-r36-jcs-v1'
UNPROVEN = ('domain_owner_and_predicate_semantics', 'observation_interface_authorization',
            'actual_source_authenticity_and_currentness', 'complete_forbidden_effect_coverage',
            'complete_scenario_and_applicability', 'execution_cleanup_and_individual_verdict')


def need(value, code):
    if not value:
        raise Rejection('witness-branch-design', code)


def digest(raw):
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


@lru_cache(maxsize=1)
def validators():
    schema = c.parse_json(helper.checked(launcher.ROOT / 'branch.schema.json', launcher.EXPECTED['schema_sha256']))
    c.Draft202012Validator.check_schema(schema)
    registry = c.Registry(retrieve=c.no_retrieve).with_resource(schema['$id'], c.Resource.from_contents(schema))
    return {kind: c.Draft202012Validator({'$ref': schema['$id'] + '#/$defs/' + kind}, registry=registry)
            for kind in ('BranchDesign', 'Expectation')}


def text_domain(value):
    if type(value) is str:
        need(value == unicodedata.normalize('NFC', value), 'noncanonical-unicode')
        need(value == value.strip() and value not in ('latest', 'current') and '*' not in value,
             'implicit-or-wildcard-text')
        need(not any(unicodedata.category(x) == 'Cc' for x in value), 'control-character')
    elif type(value) is dict:
        for key, child in value.items():
            text_domain(key)
            text_domain(child)
    elif type(value) is list:
        for child in value:
            text_domain(child)


def logical(identity):
    return tuple(identity[k] for k in ('space', 'namespace_owner', 'local_identity'))


def references(value, seen):
    if type(value) is dict:
        if set(value) == {'type', 'issuer', 'identity', 'digest'}:
            key = logical(value['identity']) + (value['identity']['revision'],)
            need(key not in seen or seen[key] == value, 'reference-rebind')
            seen[key] = value
        for child in value.values():
            references(child, seen)
    elif type(value) is list:
        for child in value:
            references(child, seen)


def definitions(value, contract, seen):
    if type(value) is dict:
        if set(value) == {'contract', 'member', 'digest'}:
            need(value['contract'] == contract, 'definition-contract')
            key = value['member']
            need(key not in seen or seen[key] == value, 'definition-rebind')
            seen[key] = value
        for child in value.values():
            definitions(child, contract, seen)
    elif type(value) is list:
        for child in value:
            definitions(child, contract, seen)


def unique(rows, key, code):
    values = [key(row) for row in rows]
    need(len(set(values)) == len(values), code)


def relationships(design):
    references(design, {})
    definitions(design, design['contract'], {})
    need(len({logical(design[k]) for k in ('scenario_identity', 'branch_identity')} |
             {logical(design['fixture']['identity'])}) == 3, 'design-identity-separation')
    unique(design['obligations'], lambda r: c.canonical_json(r), 'duplicate-obligation')
    observations = {row['id']: row for row in design['observations']}
    need(len(observations) == len(design['observations']), 'duplicate-observation')
    outcomes = design['expected_outcomes']
    unique(outcomes, lambda row: row['id'], 'duplicate-outcome')
    unique(outcomes, lambda row: row['observation'], 'conflicting-outcome-observation')
    unique(design['prohibited_effects'], lambda row: row['id'], 'duplicate-effect')

    def observation_for(expectation, *, gap=False):
        name = expectation['observation']
        if gap and name is None:
            return
        need(name in observations, 'dangling-observation')
        row = observations[name]
        need(row['kind'] == 'authoritative', 'non-authoritative-expectation')
        # Each expectation binds its own domain boundary. Outcome and effect
        # expectations deliberately need not share an owner, boundary or subject.
        need(all(row[k] == expectation[k] for k in ('owner', 'boundary', 'subject')),
             'observation-boundary-binding')

    for row in outcomes:
        observation_for(row)
    for row in design['allowed_unresolved']:
        observation_for(row)
    for row in design['prohibited_effects']:
        observation_for(row, gap=True)
    unique(design['allowed_unresolved'], lambda row: row['id'], 'duplicate-unresolved')
    if design['mode'] in ('negative', 'fault'):
        need(bool(design['prohibited_effects']), 'absence-design-required')


def encode(kind, value):
    c.json_value(value)
    text_domain(value)
    need(type(kind) is str and kind in validators(), 'kind')
    need(not list(validators()[kind].iter_errors(value)), 'schema')
    if kind == 'BranchDesign':
        relationships(value)
    else:
        relationships(value['design'])
        need(value['design_digest'] == digest(c.canonical_json(value['design'])), 'expectation-digest')
    return c.canonical_json(value)


def decode(kind, raw):
    need(type(raw) is bytes, 'bytes-required')
    value = c.parse_json(raw)
    need(encode(kind, value) == raw, 'noncanonical-bytes')
    return value


@dataclass(frozen=True)
class Comparison:
    design_digest: str
    mismatches: tuple
    unselected_absence: tuple
    unresolved: bool = field(default=True, init=False)
    source_authenticated: bool = field(default=False, init=False)
    operation_authorized: bool = field(default=False, init=False)
    witness_execution: bool = field(default=False, init=False)
    witness_passed: bool = field(default=False, init=False)
    unproven: tuple = field(default=UNPROVEN, init=False)

    @property
    def content_matches(self):
        return not self.mismatches


def compare(raw, *, expectation_raw):
    """Compare a complete independently selected design. Replays refresh no authority."""
    design = decode('BranchDesign', raw)
    expected = decode('Expectation', expectation_raw)
    mismatches = tuple(k for k in design if design[k] != expected['design'][k])
    if digest(raw) != expected['design_digest']:
        mismatches += ('design_digest',)
    gaps = tuple(row['id'] for row in design['prohibited_effects'] if row['observation'] is None)
    return Comparison(digest(raw), mismatches, gaps)
