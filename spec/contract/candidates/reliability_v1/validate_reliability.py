#!/usr/bin/env python3
"""CT38 finite candidate ReliabilityProfile oracle; no measurement execution or Gate."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
c = launcher.load_checked('_ct38_records', ROOT.parent / 'context_v1/validate_context.py',
    '62d09c7d2d069e0465e505e9462b8e0c1786ed335c6b7daa306e0024cd4bdaf0')
common, need, Rejection = c.common, c.need, c.Rejection
LINEAGE_PINS = {'context': '74feb7df72c9a0d03486a866f21a63a8dd5125a69984202358179ee98a75eea8',
    'scope': 'a50d7817609bcab0007b4a22e7340c8d5cb25c73c004d5b32f85ea596cae4ca3',
    'actor': '68874e8ee6d6b2f1dc2c9998668afa866fc655feb0551a419379b7c6e88fde7a',
    'fixture': '65723bdb221b017e683fbaca1c58edcf39bc0d3f1232abb10460ea68873715fa'}
for name, sha in LINEAGE_PINS.items():
    launcher.checked(ROOT.parent / 'lineage_v1/schemas' / (name + '.schema.json'), sha)
OWNER = 'BP04-ReliabilityProfile'
CATEGORIES = ('availability', 'rto', 'rpo', 'queue', 'recovery', 'cleanup', 'capacity', 'operability', 'fixture')
SUBJECT_KINDS = dict(capability='capability', capability_profile='profile', binding='provider-binding',
    execution_class='execution-class', resource_class='resource-class', region='region',
    failure_domain='failure-domain', workload='workload-model', data_constraints='data-constraints')
NO_GRANTS = {k: False for k in ('operation_authorized', 'dispatch', 'execution_transition',
    'formal_slo', 'formal_support', 'model_quality', 'task_quality', 'artifact_correctness',
    'business_cost', 'product_evaluation', 'deployment_approval', 'production_readiness',
    'production_approval', 'platform_gate', 'contract_issued', 'production_durability')}

def same(a, b):
    if type(a) is not type(b): return False
    if type(a) is dict:
        return len(a) == len(b) and all(same(x, y) and same(a[x], b[y])
            for x, y in zip(sorted(a, key=repr), sorted(b, key=repr)))
    if type(a) in (list, tuple): return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def state(x):
    # Tag every scalar and container; bool/int and tuple/dict collisions are invalid.
    if type(x) is dict: return ('dict', tuple((state(k), state(x[k])) for k in sorted(x, key=repr)))
    if type(x) in (list, tuple, set):
        values = [state(v) for v in x]
        if type(x) is set: values.sort(key=repr)
        return (type(x).__name__, tuple(values))
    if hasattr(x, '__dict__'):
        return ('object', type(x).__module__, type(x).__name__,
            state({k: v for k, v in x.__dict__.items() if k not in ('schemas', '_schemas')}))
    return ('scalar', type(x).__module__, type(x).__name__, x)


def payload_digest(config, request): return c.digest([config, request])
def ordered(values): return sorted(values, key=common.canonical_json)


def contract_inputs():
    files = ['run.py', 'validate_reliability.py', 'schemas/reliability.schema.json', 'catalog.json']
    digests = {}
    for name in files:
        path = ROOT / name
        need(not any(p.is_symlink() for p in (path, *path.parents)) and path.is_file(), 'contract-path')
        raw = path.read_bytes(); need(len(raw) <= 1024 * 1024, 'contract-size')
        digests[name] = hashlib.sha256(raw).hexdigest()
    return dict(blueprint_revision=launcher.REVISION,
        blueprint_digest='sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd',
        contract_revision='ct38-unissued-reliability-v1', contract_digest=c.digest(digests))


class Schemas:
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/reliability.schema.json')
        need(data.get('$id') == 'urn:veronica:ct38:unissued:reliability'
             and data.get('$schema') == common.DIALECT, 'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format', '$dynamicRef', '$dynamicAnchor')), 'schema-feature')
                if '$ref' in x: need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'], 'schema-reference')
                for child in x.values(): inspect(child)
            elif type(x) is list:
                for child in x: inspect(child)
        inspect(data); c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'], c.Resource.from_contents(data))
        self.validator = c.Draft202012Validator(data, registry=registry)

    def check(self, value, definition):
        common.json_value(value); c.labels(value)
        def integers_only(x):
            need(type(x) is not float, 'integer-only')
            if type(x) is dict:
                for child in x.values(): integers_only(child)
            elif type(x) is list:
                for child in x: integers_only(child)
        integers_only(value)
        need(definition in self.validator.schema['$defs'], 'schema-definition')
        validator = self.validator.evolve(schema={'$ref': self.validator.schema['$id'] + '#/$defs/' + definition})
        need(next(validator.iter_errors(value), None) is None, 'schema')


class SimulatedCrash(RuntimeError):
    def __init__(self, committed):
        self.committed = committed
        super().__init__('response lost' if committed else 'pre-commit failure')


class Model:
    def __init__(self, config, history=(), schemas=None):
        self.schemas = schemas or Schemas(); self.schemas.check(config, 'config')
        c.reuse.Snapshot(config['lineage'], c.reuse.Schemas()).scope(config['scope'])
        need(config['scope']['kind'] == 'principal', 'scope-profile')
        for field, kind in SUBJECT_KINDS.items():
            need(config['subject'][field]['kind'] == kind, 'subject-kind')
        need(config['clock']['kind'] == 'clock', 'clock-kind')
        need(config['measurement_owner'] != OWNER and OWNER not in config['source_owners'], 'source-writer')
        need(len(set(config['source_owners'])) == len(config['source_owners']), 'duplicate-source-owner')
        for name in [config['profile_id'], config['epoch'], config['measurement_owner'], *config['source_owners']]:
            common.identity_parts(['ct38.fixture', 'protected-input', name])
        self.config = copy.deepcopy(config); self.config_digest = c.digest(config)
        self.inputs = contract_inputs()
        self._records = {}; self._bindings = {}; self._history = []; self._replays = {}
        self._head = None; self._profile = None; self._cut = None; self._evaluation = None; self._now = 0
        self._input_versions = {}; self._known_measurements = {}
        for ref in c.walk_refs(config): self._bind(ref)
        need(type(history) in (list, tuple) and len(history) <= 64, 'history-limit')
        for envelope in history:
            size = len(self._history); self._execute(envelope)
            need(len(self._history) == size + 1, 'duplicate-history-command')

    def _view(self): return {k: v for k, v in self.__dict__.items() if k != 'schemas'}
    def _integrity(self):
        need(same(self._view(), Model(self.config, self._history, self.schemas)._view()), 'owned-state-integrity')
    def history(self): self._integrity(); return copy.deepcopy(self._history)
    def snapshot(self): self._integrity(); return copy.deepcopy(self._view())
    def resolve(self, ref, kind=None): self._integrity(); return copy.deepcopy(self._resolve(ref, kind))
    def _resolve(self, ref, kind=None):
        self.schemas.check(ref, 'ref'); row = self._records.get(c.key(ref))
        need(row is not None and same(row['ref'], ref) and (kind is None or ref['kind'] == kind), 'owned-reference')
        return row['payload']
    def _bind(self, ref):
        old = self._bindings.get(c.key(ref)); need(old is None or old == ref['digest'], 'reference-rebind')
        self._bindings[c.key(ref)] = ref['digest']
    def _store(self, row):
        self.schemas.check(row, 'record'); ref = row['ref']
        need(same(row, c.record(ref['kind'], ref['id'], row['payload'], ref['revision'])), 'record-digest')
        for binding in c.walk_refs(row): self._bind(binding)
        old = self._records.get(c.key(ref)); need(old is None or same(old, row), 'record-conflict')
        self._records[c.key(ref)] = copy.deepcopy(row); need(len(self._records) <= 512, 'fact-limit')
        return copy.deepcopy(ref)
    def _append(self, kind, identity, body, revision='1'): return self._store(c.record(kind, identity, body, revision))
    def _successor(self, kind, old, data, q):
        need(data['previous'] == old, 'exact-predecessor')
        body = dict(config=self.config_digest, scope=self.config['scope'], issuer=OWNER,
            idempotency=q['idempotency'], observed=self._now, **data)
        return self._append(kind, c.digest(['ct38.slot', self.config_digest, kind]), body,
                            str(int(old['revision']) + 1 if old else 1))
    def _window(self, window):
        need(window['clock'] == self.config['clock'] and window['epoch'] == self.config['epoch'], 'clock-domain')
        need(window['start'] < window['end'], 'measurement-window')
    def _p(self): return self._resolve(self._profile, 'reliability-profile')['profile']
    def _profile_active(self):
        return self._profile is not None and self._p()['state'] == 'active' and self._p()['valid_from'] <= self._now < self._p()['expires_at']

    def _issue(self, q):
        data = q['data']; p = data['profile']; cfg = self.config
        need(p['scope'] == cfg['scope'] and p['subject'] == cfg['subject'], 'profile-subject-scope')
        need(p['inputs'] == self.inputs, 'exact-architecture-contract')
        need(p['policy']['kind'] == 'reliability-policy' and p['failure_model']['kind'] == 'failure-model'
             and p['availability_definition']['kind'] == 'availability-definition', 'profile-input-kind')
        self._window(p['window'])
        need(p['valid_from'] <= self._now < p['expires_at'] and p['window']['end'] <= p['expires_at'], 'profile-validity')
        requirements = p['requirements']
        need(requirements == ordered(requirements) and len({c.slot(x['ref']) for x in requirements}) == len(requirements), 'requirement-set')
        categories = set()
        for row in requirements:
            self.schemas.check(row['payload'], 'requirement'); r = row['payload']
            need(row['ref']['kind'] == 'reliability-obligation', 'requirement-kind')
            need(r['definition']['kind'] == 'measurement-definition' and r['unit']['kind'] == 'measurement-unit', 'measurement-definition-kind')
            category = r['category']; categories.add(category)
            comparison = 'minimum' if category in ('availability', 'capacity', 'operability', 'fixture') else 'maximum'
            need(r['comparison'] == comparison, 'comparison-direction')
            if category in ('operability', 'fixture'): need(r['threshold'] == 1, 'completion-threshold')
            self._store(row)
        need(categories == set(CATEGORIES), 'required-categories')
        current_refs = list(c.walk_refs(p)); slots = {}
        for ref in current_refs:
            key = c.slot(ref)
            need(key not in slots or slots[key] == ref, 'multiply-current-input')
            slots[key] = ref
        for ref in current_refs:
            key = c.slot(ref); revision = int(ref['revision'])
            need(revision >= self._input_versions.get(key, 0), 'known-input-rollback')
            self._input_versions[key] = revision
        self._profile = self._successor('reliability-profile', self._profile, data, q)
        return self._profile

    def _observe(self, q):
        data = q['data']; p = self._p()
        need(data['profile'] == self._profile and data['binding_digest'] == c.digest(p), 'measurement-profile')
        need(data['window'] == p['window'], 'source-cut-window')
        requirements = {c.key(x['ref']): x for x in p['requirements']}
        sources = {}
        for row in data['sources']:
            self.schemas.check(row['payload'], 'support'); support = row['payload']
            need(row['ref']['kind'] == support['kind'] and support['issuer'] in self.config['source_owners'], 'support-authority')
            key = c.key(row['ref']); need(key not in sources, 'duplicate-support')
            self._store(row); sources[key] = row
        need(data['sources'] == ordered(data['sources']) and data['measurements'] == ordered(data['measurements']), 'source-order')
        seen = set(); used = set()
        for row in data['measurements']:
            self.schemas.check(row['payload'], 'measurement_payload'); payload = row['payload']; m = payload['measurement']
            need(row['ref']['kind'] == 'reliability-measurement' and payload['issuer'] == self.config['measurement_owner'], 'measurement-authority')
            key = c.key(row['ref']); need(key not in seen, 'duplicate-measurement'); seen.add(key)
            need(m['profile'] == self._profile and m['binding_digest'] == c.digest(p), 'measurement-profile')
            requirement = requirements.get(c.key(m['requirement']))
            need(requirement is not None and requirement['ref'] == m['requirement'], 'measurement-requirement')
            self._window(m['window'])
            need(m['window']['end'] <= self._now, 'measurement-from-future')
            need((m['status'] == 'measured' and type(m['value']) is int)
                 or (m['status'] == 'unavailable' and m['value'] is None), 'measurement-value')
            if m['status'] == 'measured' and requirement['payload']['category'] in ('operability', 'fixture'):
                need(m['value'] in (0, 1), 'completion-value')
            refs = payload['sources']
            need(refs == ordered(refs) and len({c.key(ref) for ref in refs}) == len(refs), 'support-set')
            for ref in refs:
                source = sources.get(c.key(ref))
                need(source is not None and source['ref'] == ref, 'support-reference')
                need(same(source['payload']['measurement'], m), 'support-measurement-binding')
                used.add(c.key(ref))
            self._store(row)
        need(used == set(sources), 'unused-support')
        known = self._known_measurements.setdefault(c.key(self._profile), set())
        need(not data['complete'] or known <= seen, 'source-cut-omission')
        known.update(seen)
        self._cut = self._successor('reliability-measurement-cut', self._cut, data, q)
        return self._cut

    def _outcome(self):
        p = self._p(); details = []
        valid = self._profile_active() and self._now >= p['window']['end']
        cut = self._resolve(self._cut) if self._cut else None
        current = cut is not None and cut['profile'] == self._profile and cut['binding_digest'] == c.digest(p)
        complete = current and cut['complete']
        for row in p['requirements']:
            values = [x['payload']['measurement'] for x in cut['measurements']
                      if x['payload']['measurement']['requirement'] == row['ref']] if current else []
            unknown = (not valid or not complete or not values
                or any(m['status'] != 'measured' or m['window'] != p['window'] for m in values)
                or len({m['value'] for m in values}) != 1)
            target = row['payload']
            if unknown: outcome = 'unknown'
            else:
                value = values[0]['value']; limit = target['threshold']
                positive = value >= limit if target['comparison'] == 'minimum' else value <= limit
                outcome = 'satisfied' if positive else 'not_satisfied'
            details.append(dict(requirement=row['ref'], outcome=outcome))
        outcomes = {x['outcome'] for x in details}
        result = 'unknown' if 'unknown' in outcomes else 'not_satisfied' if 'not_satisfied' in outcomes else 'satisfied'
        return result, details

    def _evaluate(self, q):
        data = q['data']
        need(data['profile'] == self._profile and data['cut'] == self._cut, 'evaluation-input-cut')
        outcome, details = self._outcome()
        self._evaluation = self._successor('reliability-evaluation', self._evaluation,
            dict(data, outcome=outcome, details=details, inputs=self.inputs), q)
        return self._evaluation

    def _execute(self, envelope):
        self.schemas.check(envelope, 'envelope'); q = envelope['request']; action = q['action']
        self.schemas.check(q['data'], action)
        need(q['issuer'] == OWNER, 'reliability-writer')
        need(envelope['payload_digest'] == payload_digest(self.config_digest, q), 'payload-digest')
        old = self._replays.get(q['idempotency'])
        if old:
            need(same(old['envelope'], envelope), 'idempotency-conflict')
            return copy.deepcopy(old['result'])  # Historical reference only; consumers recheck currentness.
        need(len(self._history) < 64, 'history-limit')
        need(q['expected'] == self._head, 'expected-current')
        need(q['now'] >= self._now, 'local-clock-rollback'); self._now = q['now']
        if action in ('observe', 'evaluate'): need(self._profile is not None, 'profile-missing')
        if action == 'issue_profile': output = self._issue(q)
        elif action == 'observe': output = self._observe(q)
        elif action == 'evaluate': output = self._evaluate(q)
        else: output = None
        self._head = self._append('reliability-command', c.digest(['ct38.command', self.config_digest, q['idempotency']]),
            dict(config=self.config_digest, previous=self._head, request=q, output=output, payload_digest=envelope['payload_digest']))
        result = dict(current=self._head, output=output, **NO_GRANTS)
        self._history.append(copy.deepcopy(envelope))
        self._replays[q['idempotency']] = dict(envelope=copy.deepcopy(envelope), result=copy.deepcopy(result))
        return copy.deepcopy(result)

    def apply(self, envelope, fail_at=None):
        need(fail_at in (None, 'before_commit', 'after_commit'), 'fault-hook'); self._integrity()
        staged = copy.deepcopy(self); result = staged._execute(envelope)
        if fail_at == 'before_commit': raise SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit': raise SimulatedCrash(True)
        return result

    def _positive(self):
        if self._evaluation is None or not self._profile_active(): return False
        e = self._resolve(self._evaluation)
        return (e['profile'] == self._profile and e['cut'] == self._cut
                and e['outcome'] == 'satisfied' and self._outcome()[0] == 'satisfied')

    def status(self):
        self._integrity()
        return copy.deepcopy(dict(profile=self._profile, cut=self._cut, evaluation=self._evaluation,
            now=self._now, candidate_applicable=self._positive(), **NO_GRANTS))

    def consume(self, query):
        self._integrity(); self.schemas.check(query, 'consume')
        need(query['now'] == self._now, 'consume-current-clock')
        need(query['profile'] == self._profile and query['evaluation'] == self._evaluation
             and query['cut'] == self._cut, 'consume-current-heads')
        need(self._positive(), 'no-positive-applicability')
        p = self._p()
        for name in ('scope', 'subject', 'inputs', 'policy', 'failure_model', 'window'):
            need(same(query[name], p[name]), 'consume-exact-binding')
        return dict(evaluation=copy.deepcopy(self._evaluation), candidate_applicable=True, **NO_GRANTS)


def check_source():
    catalog = common.read_json(ROOT / 'catalog.json')
    need(catalog['revision'] == launcher.REVISION and len(catalog['sources']) == len(SOURCE_SPEC), 'catalog-revision')
    for row, (name, sha, start, end) in zip(catalog['sources'], SOURCE_SPEC):
        content = start + launcher.checked(launcher.BLUEPRINT / name, sha).decode().split(start, 1)[1]
        if end: content = content.split(end, 1)[0]
        need(row == dict(member=name, sha256=sha, start=start, end=end, content=content), 'source-projection-drift')


SOURCE_SPEC = (('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## ReliabilityProfile and technology hypotheses', '## Failure and adversarial obligations'), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Immutable append and versioned-current discipline', '## Publication and incoming application'), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Failure and adversarial obligations', None), ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP04-009-R1 -->', '<!-- ADR-CANONICAL-END:ADR-BP04-009-R1 -->'), ('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '### Common canonical rules', '## Contract stability boundary'), ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md', '138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25', '## Logical context and fact authority matrix', '## Kernel Admission Matrix'))

if __name__ == '__main__':
    import sys
    parser = argparse.ArgumentParser(); parser.add_argument('--self-test', action='store_true', required=True); parser.parse_args()
    check_source(); sys.path.insert(0, str(ROOT / 'tests')); from test_reliability_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
