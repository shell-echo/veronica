"""Typed finite Scenario content closure. No issuance, current read or Witness execution."""
import argparse
from dataclasses import dataclass, field
from datetime import datetime
from functools import lru_cache
import re

import branch as b

c, launcher, helper, parent = b.c, b.launcher, b.helper, b.parent
AUTHORITY = 'BP05 Witness Scenario Authority'
COVERAGE = ('Core admission and identity', 'Capability governance and replacement', 'Multi-agent',
            'Context and Workspace', 'Durable recovery', 'Delivery and client state',
            'Isolation and content security', 'Settlement and usage', 'Data lifecycle',
            'Operability and observation', 'Exact public-target qualification',
            'Tenant-shared MCP', 'Principal-private MCP', 'Tenant-shared Skill', 'Principal-private Skill')
SCOPE_CASES = (('MCP', 'tenant'), ('MCP', 'principal'), ('Skill', 'tenant'), ('Skill', 'principal'))
UNPROVEN = ('original_issuer_namespace_and_lineage', 'domain_and_policy_definition_semantics',
            'actual_source_cuts_authentication_currentness_and_lawful_access',
            'actual_required_coverage_and_forbidden_effect_completeness',
            'complete_applicability', 'actual_execution_cleanup_and_individual_verdict')


def need(value, code):
    if not value:
        raise b.Rejection('witness-scenario-content', code)


@lru_cache(maxsize=1)
def _validators():
    schemas = [c.parse_json(helper.checked(launcher.ROOT / name, launcher.EXPECTED[pin])) for name, pin in
               [('branch.schema.json', 'schema_sha256'), ('scenario.schema.json', 'scenario_schema_sha256')]]
    for schema in schemas:
        c.Draft202012Validator.check_schema(schema)
    registry = c.Registry(retrieve=c.no_retrieve).with_resources(
        (s['$id'], c.Resource.from_contents(s)) for s in schemas)
    schema = schemas[1]
    return {name: c.Draft202012Validator({'$ref': schema['$id'] + '#/$defs/' + name}, registry=registry)
            for name in ('Scenario', 'Expectation', 'CoverageRow')}


@lru_cache(maxsize=1)
def _fixed_adrs():
    # Immutable selected package metadata only; no source/current result is cached.
    parent.accepted_inputs()
    bp = launcher.REPO / 'spec/blueprint/revisions' / parent.EXPECTED['blueprint_revision']
    verifier = helper.load_checked('_scenario_r36_metadata', bp / 'verify_revision.py', parent.EXPECTED['verifier_sha256'])
    args = argparse.Namespace(root=str(launcher.REPO), expected_revision_id=parent.EXPECTED['blueprint_revision'],
                              expected_blueprint_digest=parent.EXPECTED['blueprint_digest'], require_accepted=True)
    _, adrs, _ = verifier.verify_candidate(args)
    return tuple((a.identity, a.digest) for a in adrs)


def _numbers(value):
    need(type(value) not in (float, bool), 'exact-integer-domain')
    if type(value) is dict:
        for child in value.values():
            _numbers(child)
    elif type(value) is list:
        for child in value:
            _numbers(child)


def _time(value):
    need(re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z', value) is not None,
         'validity-timestamp')
    try:
        return datetime.fromisoformat(value[:-1] + '+00:00')
    except ValueError:
        need(False, 'validity-calendar')


def _manifest(scenario):
    need(scenario['identity']['namespace_owner'] == AUTHORITY, 'scenario-namespace-role')
    b.references(scenario, {})
    b.definitions(scenario, scenario['contract'], {})
    need(b.logical(scenario['identity']) != b.logical(scenario['fixture']['identity']), 'scenario-fixture-identity')
    need(tuple((r['identity'], r['digest']) for r in scenario['adrs']) == _fixed_adrs(), 'exact-ordered-adrs')
    need([row['key'] for row in scenario['coverage']] == list(COVERAGE), 'exact-kernel-coverage')
    b.unique(scenario['coverage'], lambda row: c.canonical_json(row['definition']), 'duplicate-coverage-definition')
    b.unique(scenario['branches'], lambda row: b.logical(row['identity']), 'duplicate-branch-member')
    b.unique(scenario['sources'], lambda row: c.canonical_json(row), 'duplicate-source')
    b.unique(scenario['stops'], lambda row: c.canonical_json(row), 'duplicate-stop')
    if scenario['validity'] is not None:
        need(_time(scenario['validity']['not_before']) < _time(scenario['validity']['not_after']), 'validity-order')
    seen_steps = set()
    for step in scenario['setup']:
        need(step['id'] not in seen_steps and len(set(step['after'])) == len(step['after']), 'duplicate-setup')
        need(all(prior in seen_steps for prior in step['after']), 'setup-order-or-cycle')
        seen_steps.add(step['id'])
    sample = scenario['sampling']
    need(sample['repetitions'] == len(sample['seeds']), 'repeat-seed-count')
    need(sample['mode'] != 'nondeterministic' or sample['uncertainty'] is not None, 'uncertainty-required')
    a, foreign = scenario['subject_scopes']
    fields = ('business_application', 'client_application', 'tenant', 'principal')
    identities = [b.logical(scope[k]) for scope in (a, foreign) for k in fields]
    need(len(set(identities)) == len(identities), 'two-distinct-product-lineages')
    allowed_scopes = [a, foreign]
    for index, (case, (family, sharing)) in enumerate(zip(scenario['scope_cases'], SCOPE_CASES)):
        need((case['coverage_key'], case['family'], case['sharing']) == (COVERAGE[11+index], family, sharing),
             'exact-scope-cases')
        owner = {k: v for k, v in a.items() if k != 'principal'} if sharing == 'tenant' else a
        if sharing == 'tenant':
            owner['kind'] = 'tenant'
        need(case['owner_scope'] == owner and case['foreign_scope'] == foreign, 'scope-owner-or-foreign')
        peer = case['peer_scope']
        need(all(peer[k] == a[k] for k in fields[:-1]) and peer['principal'] != a['principal'], 'same-tenant-peer')
        need(b.logical(peer['principal']) not in identities, 'peer-identity-collision')
        allowed_scopes.append(peer)
    b.unique(scenario['required_subjects'], lambda row: row['id'], 'duplicate-subject-role')
    subject_scopes = {}
    for row in scenario['required_subjects']:
        need(row['scope'] in allowed_scopes, 'subject-lineage-binding')
        key = c.canonical_json(row['subject'])
        need(key not in subject_scopes or subject_scopes[key] == row['scope'], 'subject-lineage-rebind')
        subject_scopes[key] = row['scope']


def encode(kind, value):
    c.json_value(value)
    b.text_domain(value)
    _numbers(value)
    need(type(kind) is str and kind in _validators(), 'kind')
    need(not list(_validators()[kind].iter_errors(value)), 'schema')
    if kind == 'CoverageRow':
        b.references(value, {})
        b.definitions(value, value['definition']['contract'], {})
        return c.canonical_json(value)
    scenario = value if kind == 'Scenario' else value['scenario']
    _manifest(scenario)
    if kind == 'Expectation':
        need(value['scenario_digest'] == b.digest(c.canonical_json(scenario)), 'expectation-digest')
    return c.canonical_json(value)


def decode(kind, raw):
    need(type(raw) is bytes, 'bytes-required')
    value = c.parse_json(raw)
    need(encode(kind, value) == raw, 'noncanonical-bytes')
    return value


def _closure(raw, branch_contents, row_contents):
    scenario = decode('Scenario', raw)
    need(type(branch_contents) is tuple and len(branch_contents) == len(scenario['branches']), 'member-cardinality')
    need(type(row_contents) is tuple and len(row_contents) == len(scenario['coverage']), 'row-cardinality')
    need(all(type(frame) is bytes for frame in branch_contents + row_contents), 'member-bytes')
    need(len(raw) + sum(len(frame) for frame in branch_contents + row_contents) <= 2*1024*1024, 'total-input-budget')
    references, definitions = {}, {}
    b.references(scenario, references)
    b.definitions(scenario, scenario['contract'], definitions)
    members, used, used_obligations, obligation_rows = {}, {}, {}, {}
    for row in scenario['coverage']:
        obligation_rows[c.canonical_json(row['definition'])] = row['key']
    declared_subjects = {c.canonical_json(row['subject']) for row in scenario['required_subjects']}
    for entry, frame in zip(scenario['branches'], branch_contents):
        branch = b.decode('BranchDesign', frame)
        need(entry['identity'] == branch['branch_identity'] and entry['digest'] == b.digest(frame), 'branch-member-binding')
        need(branch['scenario_identity'] == scenario['identity'], 'branch-scenario-binding')
        need(all(branch[k] == scenario[k] for k in ('fixture', 'contract', 'blueprint')), 'branch-common-inputs')
        b.references(branch, references)
        b.definitions(branch, scenario['contract'], definitions)
        need(all(c.canonical_json(r) in obligation_rows for r in branch['obligations']), 'foreign-branch-obligation')
        for field_name in ('observations', 'expected_outcomes', 'allowed_unresolved', 'prohibited_effects'):
            need(all(c.canonical_json(item['subject']) in declared_subjects for item in branch[field_name]),
                 'undeclared-'+field_name+'-subject')
        key = b.logical(entry['identity'])
        members[key] = branch
        used_obligations[key] = set()
        used[key] = {field: set() for field in ('expected_outcomes', 'allowed_unresolved', 'prohibited_effects', 'observations')}
    rows = []
    for entry, frame in zip(scenario['coverage'], row_contents):
        row = decode('CoverageRow', frame)
        need(row['key'] == entry['key'] and row['definition'] == entry['definition']
             and b.digest(frame) == entry['digest'], 'row-member-binding')
        b.references(row, references)
        b.definitions(row, scenario['contract'], definitions)
        rows.append(row)
    gaps, all_kinds = [], set()
    for row in rows:
        modes, row_kinds, row_branches = set(), set(), set()
        for selection in row['bindings']:
            entry = selection['branch']
            key = b.logical(entry['identity'])
            need(key in members and entry in scenario['branches'], 'foreign-row-branch')
            need(key not in row_branches, 'duplicate-row-branch')
            row_branches.add(key)
            branch = members[key]
            need(row['definition'] in branch['obligations'], 'row-branch-obligation')
            used_obligations[key].add(c.canonical_json(row['definition']))
            modes.add(branch['mode'])
            selected_observations = selection['observations']
            need(len(set(selected_observations)) == len(selected_observations), 'duplicate-row-observation')
            observations = {o['id']: o for o in branch['observations']}
            need(all(name in observations for name in selected_observations), 'dangling-row-observation')
            for field in ('expected_outcomes', 'allowed_unresolved', 'prohibited_effects'):
                native = {item['id']: item for item in branch[field]}
                b.unique(selection[field], lambda item: item['id'], 'duplicate-row-'+field)
                for item in selection[field]:
                    need(item['id'] in native and item == native[item['id']], 'row-'+field+'-binding')
                    name = item['observation']
                    need(name is None or name in selected_observations, 'missing-row-observation')
                    if name is None:
                        gaps.append((row['key'], key, item['id']))
                    used[key][field].add(item['id'])
            if branch['mode'] in ('negative', 'fault'):
                need(bool(selection['prohibited_effects']), 'row-absence-required')
            used[key]['observations'].update(selected_observations)
            row_kinds.update(observations[name]['kind'] for name in selected_observations)
        need({'positive', 'negative'} <= modes, 'row-positive-negative-required')
        if row['key'] == 'Durable recovery':
            need('fault' in modes, 'durable-fault-required')
        if row['key'] == 'Operability and observation':
            need('telemetry' in row_kinds, 'operability-telemetry-required')
        all_kinds.update(row_kinds)
    need({'authoritative', 'recording', 'telemetry'} <= all_kinds, 'information-layers-required')
    for key, branch in members.items():
        need(used_obligations[key] == {c.canonical_json(item) for item in branch['obligations']},
             'unmapped-branch-obligation')
        for field, ids in used[key].items():
            need(ids == {item['id'] for item in branch[field]}, 'unmapped-branch-'+field)
    return scenario, tuple(gaps)


def scenario_ref(raw, *, branch_contents, row_contents):
    """Only the validated typed declared closure yields this unissued candidate Ref."""
    scenario, _ = _closure(raw, branch_contents, row_contents)
    return dict(type='WitnessScenarioRevision', issuer=AUTHORITY, identity=scenario['identity'], digest=b.digest(raw))


@dataclass(frozen=True)
class Comparison:
    scenario_digest: str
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


def compare(raw, *, branch_contents, row_contents, expectation_raw):
    scenario, gaps = _closure(raw, branch_contents, row_contents)
    expected = decode('Expectation', expectation_raw)
    mismatches = tuple(key for key in scenario if scenario[key] != expected['scenario'][key])
    if b.digest(raw) != expected['scenario_digest']:
        mismatches += ('scenario_digest',)
    return Comparison(b.digest(raw), mismatches, gaps)
