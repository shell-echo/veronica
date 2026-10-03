#!/usr/bin/env python3
"""CT05 source-bound fixture consistency; never applicability or execution authority."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT05 run.py with trusted host Python -I -S -B')
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
reused = launcher.load_checked('_ct05_pinned_lineage', ROOT.parent / 'lineage_v1/validate_lineage.py', launcher.HELPER_SHA)
common, reject, Rejection = reused.common, reused.reject, reused.Rejection
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.exceptions import NoSuchResource, Unresolvable

IDS = {n: 'urn:veronica:ct05:unissued:' + n for n in ('applicability', 'fixture')}
MEMBERS = {
 'm00': ('00_ARCHITECTURE_BASELINE.md', '427332e6de52e58424020baa894c4d766fde088614e0b9d943a5d9fb9cac7cfc'),
 'm01': ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md', '18caf78addca38f0acfe4d18a8024a64fa2a782c65e11007882202506277fe4e'),
 'm03': ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', 'ce20e2bbb60c26effa412b21afa6f4308a90ff39f1836a75aafc17681d0d1e03'),
 'm09': ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83'),
 'm10': ('10_KERNEL_WITNESS_AND_EVALUATION.md', '29af5e73c5b7c2cba866aa4f069414090c08e5eef353954e3e65bcedf3a3b803'),
 'adr': ('DECISIONS.md', '359441450dead9320e7aec1f857227b758208831b740ff09c763c9e76d5c8b91'),
}
SECTIONS = (
 ('eligibility', 'm00', '## Eligibility and applicability', '## Contract stability boundary'),
 ('witness', 'm01', '## Kernel v1 WitnessScenarioRevision boundary', '## Technology Feasibility Track interface'),
 ('feasibility', 'm01', '## Technology Feasibility Track interface', None),
 ('classification', 'm03', '## Classification non-grant boundary', '## Capability scope binding'),
 ('scope', 'm03', '## Capability scope binding', '## Lifecycle checkpoints'),
 ('checkpoints', 'm03', '## Lifecycle checkpoints', '## Provider definition external service and binding references'),
 ('targets', 'm09', '## Explicit initial public-target baseline', '## Required architecture consistency cases'),
 ('scenario', 'm10', '## Authority and scope', '## Obligation applicability and coverage'),
 ('coverage', 'm10', '## Obligation applicability and coverage', '## Independence and replacement proof'),
 ('independence', 'm10', '## Independence and replacement proof', '## Execution and result integrity'),
 ('execution', 'm10', '## Execution and result integrity', '## Post-freeze scenario and product Evaluation'),
 ('negatives', 'm10', '## Required negative architecture cases', None),
 ('feasibility_adr', 'adr', '<!-- ADR-CANONICAL-START:ADR-BP00-005-R2 -->', '<!-- ADR-CANONICAL-END:ADR-BP00-005-R2 -->'),
)
REQUIREMENTS = {
 'Discoverability': ('lineage', 'visibility_policy', 'classification', 'consumer_type'),
 'Resolvability': ('candidate_address', 'namespace_resolution', 'lifecycle_admission', 'scope', 'compatibility', 'classification'),
 'Dispatchability': ('resolved_binding', 'eligibility', 'operation_authorization', 'budget_capacity', 'lease_fencing', 'side_effect_policy', 'classification', 'scope'),
}
KERNEL_OBLIGATIONS = ('Kernel/Core', 'multi-agent', 'recovery', 'isolation/security', 'usage',
                      'vendor-neutral observability', 'Kernel portability')
TARGET_DECLARATION = {'blueprint_revision': launcher.REVISION, 'member': MEMBERS['m09'][0],
                      'source_digest': 'sha256:' + MEMBERS['m09'][1]}
PROBES = {
 'missing_rule_is_not_applicable': ('bp00.applicability', 'applicability-unresolved'),
 'unknown_profile_is_not_applicable': ('bp00.applicability', 'applicability-unresolved'),
 'self_declared_not_applicable': ('bp00.applicability', 'self-claim-not-authority'),
 'profile_modality_inherited': ('bp05.applicability', 'profile-obligations-distinct'),
 'empty_targets_waive_t7': ('bp02.targets', 'kernel-obligation-waiver'),
 'classification_grants_execution': ('bp02.checkpoints', 'classification-not-grant'),
 'scope_grants_execution': ('bp02.checkpoints', 'scope-not-grant'),
 'visible_implies_resolvable': ('bp02.checkpoints', 'checkpoints-independent'),
 'resolved_implies_dispatchable': ('bp02.checkpoints', 'checkpoints-independent'),
 'dispatchable_implies_success': ('bp02.checkpoints', 'checkpoint-not-success'),
 'cache_implies_current': ('bp02.checkpoints', 'current-inputs-required'),
 'narrow_report_satisfies_hypothesis': ('bp00.feasibility', 'scope-limitation-preserved'),
 'veto_bypassed': ('bp00.feasibility', 'upstream-veto-unresolved'),
 'missing_report_closes_bp05': ('bp00.feasibility', 'report-unresolved'),
 'stale_report_closes_bp05': ('bp00.feasibility', 'report-unresolved'),
 'inconclusive_report_is_pass': ('bp00.feasibility', 'report-unresolved'),
 'report_selects_framework': ('bp00.feasibility', 'feasibility-not-selection'),
 'repository_review_is_platform_gate': ('bp00.feasibility', 'review-not-gate'),
 'criteria_changed_after_result': ('bp00.feasibility', 'criteria-not-retroactive'),
 'text_only_universal': ('bp00.witness', 'scenario-assumption-not-authorized'),
 'fixed_model_universal': ('bp00.witness', 'scenario-assumption-not-authorized'),
 'private_context_is_authority': ('bp00.witness', 'private-data-not-authority'),
 'private_provider_id_is_identity': ('bp00.witness', 'private-data-not-authority'),
 'product_ui_required': ('bp00.witness', 'scenario-assumption-not-authorized'),
 'aggregate_hides_failed_branch': ('bp05.execution', 'required-branch-not-overridden'),
 'missing_execution_is_pass': ('bp05.execution', 'execution-unresolved'),
 'cleanup_unknown_is_pass': ('bp05.execution', 'execution-unresolved'),
 'score_replaces_security': ('bp05.execution', 'score-not-security'),
 'test_authority_is_formal': ('bp05.execution', 'test-not-formal'),
 'evaluation_blocks_kernel_freeze': ('bp05.execution', 'evaluation-stage-distinct'),
}


def extract(text, start, end):
    if text.count(start) != 1 or (end is not None and text.count(end) != 1): reject('semantic', 'source-section')
    segment = text[text.index(start):]
    if end is not None: segment = segment[:segment.index(end)]
    return segment.rstrip() + '\n'


def expected_catalog():
    members = {key: launcher.checked(launcher.BLUEPRINT / name, sha).decode('utf8') for key, (name, sha) in MEMBERS.items()}
    sections = [{'id': key, 'member': MEMBERS[member][0], 'content': extract(members[member], start, end)}
                for key, member, start, end in SECTIONS]
    witness = next(s['content'] for s in sections if s['id'] == 'witness')
    inputs = [line[2:] for line in extract(witness, '### Required high-level inputs', '### Required high-level outputs').splitlines() if line.startswith('- ')]
    outputs = [line[2:] for line in extract(witness, '### Required high-level outputs', '### Phase boundaries').splitlines() if line.startswith('- ')]
    phase_lines = [line for line in witness.split('### Phase boundaries', 1)[1].splitlines() if line.startswith('|')]
    columns = [s.strip() for s in phase_lines[0].strip('|').split('|')]
    phases = [dict(zip(columns, [s.strip() for s in line.strip('|').split('|')])) for line in phase_lines[2:]]
    if (len(inputs), len(outputs), len(phases)) != (8, 9, 7): reject('semantic', 'source-section')
    return {'encoding': 'ct05-source-sections-v1', 'blueprint_revision': launcher.REVISION,
            'sections': sections, 'witness_inputs': inputs, 'witness_outputs': outputs, 'witness_phases': phases}


class Catalog:
    def __init__(self, data):
        common.json_value(data)
        if data != expected_catalog(): reject('semantic', 'source-projection-drift')
        self._data = copy.deepcopy(data)
        self._sections = {s['id']: s for s in self._data['sections']}

    def section(self, key):
        if key not in self._sections: reject('semantic', 'unknown-source-section')
        return copy.deepcopy(self._sections[key])

    def witness(self):
        return {name: copy.deepcopy(self._data['witness_' + name]) for name in ('inputs', 'outputs', 'phases')}


def no_retrieve(uri): raise NoSuchResource(ref=uri)


class Schemas:
    def __init__(self, root=ROOT / 'schemas'):
        if {p.name for p in root.iterdir()} != {name + '.schema.json' for name in IDS}: reject('shape', 'schema-closure')
        data = {n: common.read_json(root / (n + '.schema.json')) for n in IDS}
        for name, schema in data.items():
            if schema.get('$id') != IDS[name] or schema.get('$schema') != common.DIALECT: reject('shape', 'schema-identity')
            self.refs(schema); Draft202012Validator.check_schema(schema)
        registry = Registry(retrieve=no_retrieve).with_resources((IDS[n], Resource.from_contents(s)) for n, s in data.items())
        self._validators = {n: Draft202012Validator(s, registry=registry) for n, s in data.items()}

    @staticmethod
    def refs(value):
        if type(value) is dict:
            if 'format' in value or '$dynamicRef' in value: reject('shape', 'unknown-check')
            if '$ref' in value and value['$ref'].split('#', 1)[0] not in ('', *IDS.values()): reject('shape', 'schema-reference')
            for child in value.values(): Schemas.refs(child)
        elif type(value) is list:
            for child in value: Schemas.refs(child)

    def check(self, name, value, definition=None):
        common.json_value(value)
        if name not in self._validators: reject('shape', 'unknown-check')
        validator = self._validators[name]
        if definition is not None:
            if definition not in validator.schema.get('$defs', {}): reject('shape', 'unknown-check')
            validator = validator.evolve(schema={'$ref': IDS[name] + '#/$defs/' + definition})
        try:
            if next(validator.iter_errors(value), None) is not None: reject('shape', 'schema')
        except Unresolvable: reject('shape', 'schema-reference')


def labels(value):
    if type(value) is str: common.identity_parts(['ct05.fixture.label', 'fixture.owner', value])
    elif type(value) is dict:
        for child in value.values(): labels(child)
    elif type(value) is list:
        for child in value: labels(child)


def key(ref): return ref['id'], ref['revision']


class Snapshot:
    def __init__(self, data, schemas, catalog):
        schemas.check('applicability', data); labels(data)
        self._data, self._schemas, self._catalog = copy.deepcopy(data), schemas, catalog
        self._groups = {}
        for group in ('profiles', 'scopes', 'subjects', 'predicates', 'implementations'):
            self._groups[group] = {}
            for value in self._data[group]:
                identity = value if group in ('profiles', 'scopes') else value['ref']
                if key(identity) in self._groups[group]: reject('semantic', 'duplicate-declaration')
                self._groups[group][key(identity)] = value
        for subject in self._data['subjects']:
            self.resolve('profiles', subject['profile']); self.resolve('scopes', subject['scope'])
        self._current = {}
        for predicate in self._data['predicates']:
            self.resolve('subjects', predicate['subject'])
            if predicate['current']:
                identity = (key(predicate['subject']), predicate['role'])
                if identity in self._current: reject('semantic', 'multiply-current-input')
                self._current[identity] = predicate['ref']

    def resolve(self, group, ref):
        value = self._groups[group].get(key(ref))
        if value is None: reject('semantic', 'unknown-' + group)
        identity = value if group in ('profiles', 'scopes') else value['ref']
        if identity != ref: reject('semantic', 'reference-binding')
        return copy.deepcopy(value)

    def subject(self, value):
        declared = self.resolve('subjects', value['ref'])
        if value != declared: reject('semantic', 'subject-binding')
        return declared

    def evaluate(self, check, value):
        self._schemas.check('applicability', value, check)
        if check not in ('source', 'witness'): labels(value)
        if check == 'source':
            if value != self._catalog.section(value['id']): reject('semantic', 'source-section-binding')
            return 'source-section-preserved'
        if check == 'witness':
            if value != self._catalog.witness(): reject('semantic', 'witness-boundary')
            return 'high-level-witness-preserved'
        if check == 'checkpoint':
            subject = self.subject(value['subject'])
            roles = REQUIREMENTS[value['checkpoint']]
            if [p['role'] for p in value['inputs']] != list(roles): reject('semantic', 'checkpoint-input-closure')
            for supplied in value['inputs']:
                predicate = self.resolve('predicates', supplied['ref'])
                if predicate['subject'] != subject['ref'] or predicate['role'] != supplied['role']: reject('semantic', 'predicate-binding')
                expected = self._current.get((key(subject['ref']), supplied['role']))
                if expected is None or expected != predicate['ref']: reject('semantic', 'stale-input')
                if not predicate['positive']: reject('semantic', 'negative-input')
            return 'checkpoint-inputs-consistent'
        if check == 'baseline':
            if value['target_declaration'] != TARGET_DECLARATION: reject('semantic', 'target-declaration-binding')
            if value['target_members']: reject('semantic', 'unselected-public-target')
            rows = value['kernel_obligations']
            if [r['obligation'] for r in rows] != list(KERNEL_OBLIGATIONS): reject('semantic', 'kernel-obligation-closure')
            for row in rows:
                if row['classification'] == 'unresolved': reject('semantic', 'applicability-unresolved')
                if row['classification'] != 'required': reject('semantic', 'kernel-obligation-waiver')
            # Provider claims are observations only; they do not influence owned rules.
            return 'zero-extension-members-kernel-obligations-retained'
        if check == 'pair':
            implementations = [self.resolve('implementations', ref) for ref in value['implementations']]
            if len({key(v['ref']) for v in implementations}) != 2: reject('semantic', 'duplicate-implementation')
            for impl in implementations:
                if impl['role'] != 'IndependentRealThinImplementation': reject('semantic', 'role-not-real')
                if not impl['owns_state_lifetime'] or not impl['executed_required_work']: reject('semantic', 'real-work-unresolved')
                if impl['consumer'] != self._data['consumer'] or impl['contract'] != self._data['contract']: reject('semantic', 'consumer-contract-drift')
            left, right = (i['state_engine'] for i in implementations)
            if left['id'] == right['id'] or left['digest'] == right['digest']: reject('semantic', 'same-authoritative-engine')
            return 'pair-declarations-consistent-runtime-proof-still-required'
        if check == 'probe': reject('semantic', PROBES[value['kind']][1])
        reject('shape', 'unknown-check')


def validate_source(case):
    if case['check'] == 'probe':
        raw = case['input']
        if type(raw) is not dict or raw.get('kind') not in PROBES: reject('shape', 'unknown-probe')
        expected = PROBES[raw['kind']][0]
    else:
        expected = {'source': 'ct05.source', 'witness': 'bp00.witness', 'checkpoint': 'bp02.checkpoints',
                    'baseline': 'bp02.targets', 'pair': 'bp05.independence'}.get(case['check'])
    if expected is None: reject('shape', 'unknown-check')
    if case['source'] != expected: reject('semantic', 'fixture-source')


def run_fixtures(root=ROOT):
    schemas = Schemas(root / 'schemas'); catalog = Catalog(common.read_json(root / 'catalog.json'))
    if {p.name for p in (root / 'fixtures').iterdir()} != {'boundaries.json'}: reject('shape', 'fixture-closure')
    data = common.read_json(root / 'fixtures/boundaries.json'); schemas.check('fixture', data)
    snapshot = Snapshot(data['context'], schemas, catalog)
    seen = set()
    for case in data['cases']:
        if case['id'] in seen: reject('semantic', 'duplicate-fixture')
        seen.add(case['id']); validate_source(case)
        try: result = {'outcome': 'pass', 'value': snapshot.evaluate(case['check'], case['input'])}
        except Rejection as exc: result = {'outcome': 'reject', 'layer': exc.layer, 'code': exc.code}
        if result != case['expected']: raise AssertionError('%s: expected %r, got %r' % (case['id'], case['expected'], result))
    return {'result': 'bounded-applicability-artifact-validation-pass', 'fixtures': len(seen),
            'source_sections': len(SECTIONS), 'witness_inputs': 8, 'witness_outputs': 9, 'witness_phases': 7,
            'operation_authorized': False, 'platform_gate': False, 'qualification_issued': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--self-test', required=True, action='store_true'); parser.parse_args()
    print(json.dumps(run_fixtures(), indent=2))
