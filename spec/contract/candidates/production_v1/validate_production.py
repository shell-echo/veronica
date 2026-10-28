#!/usr/bin/env python3
"""CT55 conditional production approval; no actual traffic or operation grant."""
import copy
import hashlib
from pathlib import Path
import run as launcher
ROOT = Path(__file__).resolve().parent
f = launcher.load_checked('_ct55_freeze', ROOT.parent / 'freeze_v1/validate_freeze.py',
    '6a289e155ac03c9e1dda0cd997e2e6fde531c8ab38628e86f5e9cc47c5188726')
for name, sha in (
    ('schemas/freeze.schema.json', 'fdbef2daf3c0a473ca9adad9238d4386bfd6214caa146463cdc2203ea2d1d8c9'),
    ('run.py', 'cb71652eb2a3ad0158c75a81dcdd7e4e6f21dac1c970de3c2b013eb58ab41d81'),
    ('catalog.json', '3cf614265e79aaebb11fa6dea3c4eb303b3c0c1318f63a7cd643f0fea51eb382')):
    launcher.checked(f.ROOT / name, sha)
ev = launcher.load_checked('_ct55_evaluation', ROOT.parent / 'evaluation_v1/validate_evaluation.py',
    'ed5b969d4c7b575213ed6d4683033ca6a71f89dc5c53bb4b9aeab486846acff6')
for name, sha in (
    ('schemas/evaluation.schema.json', 'e137690680affffc05097bae0f17c4e67094ef27411cb565e4c3d56bca7977a9'),
    ('run.py', '673e92b9fbb7c08fc127ecb6d04edef9b621014ff0dc30c8c2430d8a1628a70f'),
    ('catalog.json', 'ec66f48e0140b2081cbc69a2c6da67f2800f0ded6d0956b402e7cba51eebadab')):
    launcher.checked(ev.ROOT / name, sha)
v, g, s, e, c, common = f.v, f.g, f.s, f.e, f.c, f.common
need, Rejection, canonical, digest, ordered, unique, key, slot, source_refs = (
    f.need, f.Rejection, f.canonical, f.digest, f.ordered, f.unique, f.key, f.slot, f.source_refs)
OWNER = 'BP05 Production Approval Authority'
EVALUATION_OWNER = 'BP05 Evaluation Authority'
ENCODING = 'veronica-ct55-production-jcs-v1'
NO_GRANTS = dict(f.NO_GRANTS, production_approval=False, operation_authorized=False,
                 business_authorization=False, traffic_started=False, physical_cleanup=False)
SOURCE_SPEC = (
    ('12_EXTENSION_AND_KERNEL_FREEZE.md', '## Formal activation, deployment and production', '## Required consistency cases'),
    ('11_ARCHITECTURE_ACCEPTANCE.md', '## Closed Gate subject branches', '## Runtime composition and architecture-completeness disposition'),
    ('10_KERNEL_WITNESS_AND_EVALUATION.md', '## Post-freeze scenario and product Evaluation', '## Required negative architecture cases'),
    ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '## Restricted test admission, qualification and formal governance', '## Disposition of previously deferred BP02 concerns'),
    ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', '## Commercial source facts and verified projections', '## WorkOrder admission'),
    ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', '## Authorization lineage and contraction', '## Approval and control boundary'),
    ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', '## Immutable append and versioned-current discipline', '## Publication and incoming application'),
    ('DECISIONS.md', '<!-- ADR-CANONICAL-START:ADR-BP05-004-R1 -->', '<!-- ADR-CANONICAL-END:ADR-BP05-004-R1 -->'))


def check_source():
    f.check_source(); ev.check_source()
    catalog = common.read_json(ROOT / 'catalog.json')
    need(catalog['revision'] == launcher.REVISION and len(catalog['sources']) == len(SOURCE_SPEC), 'source-catalog')
    for row, (name, start, end) in zip(catalog['sources'], SOURCE_SPEC):
        need((row['member'], row['start'], row['end']) == (name, start, end), 'source-selection')
        text = launcher.checked(launcher.BLUEPRINT / name, row['sha256']).decode()
        need(text.count(start) == text.count(end) == 1, 'source-section')
        need(row['content'] == start + text.split(start, 1)[1].split(end, 1)[0], 'source-projection')


def inputs():
    hashes = {}
    for name in ('run.py', 'validate_production.py', 'schemas/production.schema.json', 'catalog.json'):
        path = ROOT / name
        need(path.is_file() and not any(p.is_symlink() for p in (path, *path.parents)), 'contract-path')
        data = path.read_bytes(); need(len(data) <= 1048576, 'contract-size')
        hashes[name] = hashlib.sha256(data).hexdigest()
    return dict(blueprint_revision=launcher.REVISION, blueprint_digest=s.BLUEPRINT_DIGEST,
                encoding=ENCODING, contract_digest=digest(hashes))


class Schemas:
    def __init__(self):
        schema = common.read_json(ROOT / 'schemas/production.schema.json')
        need(schema.get('$schema') == common.DIALECT and schema.get('$id') ==
             'urn:veronica:ct55:unissued:production', 'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format', '$dynamicRef', '$dynamicAnchor')), 'schema-feature')
                if '$ref' in x:
                    need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in schema['$defs'], 'schema-reference')
                for value in x.values(): inspect(value)
            elif type(x) is list:
                for value in x: inspect(value)
        inspect(schema); c.Draft202012Validator.check_schema(schema)
        self.validator = c.Draft202012Validator(schema, registry=c.Registry(
            retrieve=c.no_retrieve).with_resource(schema['$id'], c.Resource.from_contents(schema)))
        self.gate = g.Schemas()
        self.subject = self.gate.subject
        self.lineage = c.reuse.Schemas()

    def check(self, value, name):
        need(len(canonical(value)) <= 1048576, 'input-size')
        validator = self.validator.evolve(schema={'$ref': self.validator.schema['$id'] + '#/$defs/' + name})
        need(next(validator.iter_errors(value), None) is None, 'schema-' + name)
        def identifiers(x):
            if type(x) is dict:
                for k, val in x.items():
                    if k in ('id', 'owner', 'owner_id', 'revision', 'idempotency', 'issuer') and type(val) is str:
                        common.identity_parts(['ct55', k, val]); need(val not in ('*', 'latest', 'current'), 'implicit-identity')
                    identifiers(val)
            elif type(x) is list:
                for val in x: identifiers(val)
        identifiers(value)
        context = value['request'] if name == 'envelope' else value
        if name in ('config', 'request', 'envelope'):
            for field in ('actor', 'scope'): self.lineage.check(field, context[field])


def record(kind, identity, payload, revision='1'):
    ident = dict(kind=kind, owner=OWNER, id=identity, revision=revision)
    return dict(ref=dict(ident, digest=digest(dict(encoding=ENCODING, identity=ident, payload=payload))),
                payload=copy.deepcopy(payload))


def ownerless(reference, kind=None):
    return dict(kind=kind or reference['kind'], **{k: reference[k] for k in ('id', 'revision', 'digest')})


def owned(reference): return dict(reference, owner=EVALUATION_OWNER)


def role(reference, kind, owner=None):
    need(reference.get('kind') == kind and (owner is None or reference['owner'] == owner), 'reference-role')


def check_limits(limits, deployment, schemas):
    schemas.check(limits, 'limits'); body = deployment['content']
    need(limits['traffic']['target'] == body['workload'], 'traffic-workload')
    unique(limits['resources'])
    need(ordered([x['target'] for x in limits['resources']]) == body['resources'], 'resource-coverage')
    for row in [limits['traffic'], *limits['resources']]: role(row['unit'], 'measurement-unit')


def within(limits, caps):
    proposed = [limits['traffic'], *limits['resources']]
    allowed = {canonical(x['target']): x for x in [caps['traffic'], *caps['resources']]}
    return len(proposed) == len(allowed) and all(canonical(x['target']) in allowed and
        x['unit'] == allowed[canonical(x['target'])]['unit'] and
        x['maximum'] <= allowed[canonical(x['target'])]['maximum'] for x in proposed)


def policy_projection(identity, payload, revision='1', schemas=None):
    schemas = schemas or Schemas(); schemas.check(payload, 'policy_payload')
    schemas.lineage.check('scope', payload['scope'])
    need(payload['valid_from'] < payload['expires_at'], 'policy-validity')
    role(payload['policy'], 'production-approval-policy', OWNER)
    role(payload['authority'], 'production-approval-authority', OWNER)
    role(payload['rollback_owner'], 'rollback-owner'); role(payload['incident_owner'], 'incident-owner')
    for name, row in payload['conditions'].items(): role(row['input'], name.replace('_', '-') + '-assessment')
    source_refs(payload)
    return record('production-approval-policy-assessment', identity, payload, revision)


def formal_projection(identity, payload, revision='1', schemas=None):
    """Original Deployment-owner premise; cannot synthesize BP02 Module approval."""
    schemas = schemas or Schemas(); schemas.check(payload, 'formal_payload')
    need(payload['valid_from'] < payload['expires_at'], 'formal-validity'); unique(payload['members'])
    need(payload['state'] != 'no_modules' or payload['members'] == [], 'empty-module-declaration')
    role(payload['activation_set'], 'formal-activation-set', 'BP02 Formal Admission Authority')
    for member in payload['members']: role(member, 'formal-activation', 'BP02 Formal Admission Authority')
    ident = dict(kind='deployment-module-requirements', owner='Deployment configuration authority', id=identity, revision=revision)
    return dict(ref=dict(ident, digest=digest(dict(encoding=ENCODING, identity=ident, payload=payload))), payload=copy.deepcopy(payload))


def gate_projection(adapter, receipt, now, sources, **live):
    need(type(adapter) is v.GateAdapter and type(adapter.model) is g.Model, 'live-gate-adapter')
    need(adapter.model.config['gate'] == 'ProductionReadinessGate', 'readiness-gate-kind')
    result = adapter.consume(receipt, now, sources, **live)
    return dict(result=adapter.model.resolve(result['result']), receipt=copy.deepcopy(receipt), observed_at=now, status=result['status'])


def freeze_projection(model, receipt, now, **live):
    need(type(model) is f.Model, 'live-freeze-owner')
    result = model.consume(receipt, now, **live)
    return dict(decision=model.resolve(result['decision']), receipt=copy.deepcopy(receipt), observed_at=now, status=result['status'])


def evaluation_projection(model, receipt, now, subject):
    need(type(model) is ev.Model, 'live-evaluation-owner')
    snapshot = model.snapshot()
    need(receipt is not None and receipt == snapshot['_head'] and now == snapshot['_now'], 'fresh-evaluation-consumption')
    command = model.resolve(receipt); q = command['request']; result = model.resolve(command['decision'])
    need(q['action'] == 'consume' and q['data']['purpose'] == 'ProductionReadinessGate', 'evaluation-consumption-purpose')
    need(q['data']['decision'] == snapshot['_decision'] and result['decision'] == snapshot['_decision'], 'evaluation-current-decision')
    status = result['outcome'] if result['decision_current'] else 'unresolved'
    return dict(subject=s.subject_ref(subject), decision=owned(snapshot['_decision']), profile=owned(snapshot['_profile']),
                consumption=owned(receipt), observed_at=now, status=status)


def evaluation_binding(model, subject, deployment, qualification, config):
    need(all(model.config[k] == config[k] for k in ('actor', 'scope')), 'evaluation-consumer-context')
    profile = model.resolve(model.snapshot()['_profile']); b = profile['bindings']; body = deployment['content']; content = subject['content']
    expected = dict(deployment=ownerless(s.subject_ref(deployment), 'deployment-revision'),
        kernel=ownerless(body['kernel'], 'kernel-baseline'), freeze=ownerless(body['freeze']),
        application=ownerless(body['application'], 'application-baseline'),
        qualification=ownerless(qualification, 'deployment-qualification-result'),
        activation=ownerless(body['formal_activation']['ref']), environment=ownerless(body['environment']),
        workload=ownerless(body['workload']))
    for name in ('dataset', 'fixture', 'evaluator', 'model', 'prompt'): expected[name] = ownerless(content[name])
    need(all(b[k] == r for k, r in expected.items()), 'evaluation-input-binding')
    need(owned(model.snapshot()['_profile']) == content['profile'], 'evaluation-profile-binding')
    assessment = model.resolve(model.snapshot()['_decision'])
    need(ordered([owned(row['execution']) for row in assessment['runs']]) == content['execution_coverage'], 'evaluation-execution-coverage')


def validate_data(data, config, schemas):
    schemas.check(data, 'data')
    dep = data['deployment']; dep_ref = s.subject_ref(dep, schemas.subject)
    need(dep_ref['branch'] == 'DeploymentRevision', 'deployment-branch'); body = dep['content']
    evdoc = data['evaluation_subject']; evref = s.subject_ref(evdoc, schemas.subject)
    need(evref['branch'] == 'EvaluationSubjectRevision', 'evaluation-subject-branch')
    need(evdoc['content']['deployment'] == dep_ref and evdoc['content']['environment'] == body['environment'] and
         evdoc['content']['formal_activation'] == body['formal_activation'], 'evaluation-deployment-binding')
    gate = data['gate']
    if gate is not None:
        payload = g.verify_record(gate['result'], 'gate-result', schemas.gate); schemas.gate.check(payload, 'result')
        need(payload['subject'] == dep_ref and payload['environment'] == body['environment'], 'readiness-deployment')
        need([(x['gate'], x['subject']) for x in payload['predecessors']] ==
             [('DeploymentQualificationGate', dep_ref), ('EvaluationGate', evref)], 'readiness-predecessors')
        role(gate['receipt'], 'gate-consumption', gate['result']['ref']['owner'])
        if gate['status'] == 'passed': need(payload['outcome'] == 'passed' and all(x['status'] == 'passed' for x in payload['predecessors']), 'readiness-pass')
    freeze = data['freeze']
    if freeze is not None:
        row = freeze['decision']; r, p = row['ref'], row['payload']
        need(row == f.record('kernel-freeze-decision', r['id'], p, r['revision']), 'freeze-integrity')
        need(r == body['freeze'] and p['kernel'] == body['kernel'], 'freeze-deployment')
        need(all(p[k] == config[k] for k in ('scope', 'purpose')), 'freeze-context')
        role(freeze['receipt'], 'kernel-freeze-consumption', f.OWNER)
        if freeze['status'] == 'frozen': need(p['outcome'] == 'frozen', 'freeze-status')
    evaluation = data['evaluation']
    if evaluation is not None:
        need(evaluation['subject'] == evref and evaluation['profile'] == evdoc['content']['profile'], 'evaluation-projection-binding')
        role(evaluation['decision'], 'evaluation-decision', EVALUATION_OWNER)
        role(evaluation['consumption'], 'evaluation-command', EVALUATION_OWNER)
    formal = data['formal']
    if formal is not None:
        r, p = formal['ref'], formal['payload']
        need(formal == formal_projection(r['id'], p, r['revision'], schemas), 'formal-integrity')
        need(p['deployment'] == dep_ref and all(p[k] == body[k] for k in ('kernel', 'application', 'environment', 'scope')) and
             p['activation_set'] == body['formal_activation']['ref'] and p['members'] == body['formal_activation']['members'], 'formal-complete-binding')
    check_limits(data['limits'], dep, schemas)
    policy = data['policy']
    if policy is not None:
        r, p = policy['ref'], policy['payload']
        need(policy == policy_projection(r['id'], p, r['revision'], schemas), 'policy-integrity')
        need(p['deployment'] == dep_ref and all(p[k] == config[k] for k in ('scope', 'purpose')), 'policy-context')
        check_limits(p['limits'], dep, schemas)
    return source_refs(dict(data=data, deployment_reference=dep_ref, evaluation_reference=evref))


def outcome(data, now, current):
    if not current or now >= data['expires_at'] or any(data[k] is None for k in ('gate', 'freeze', 'evaluation', 'formal', 'policy')):
        return 'unresolved'
    gate, freeze, evaluation, formal, policy = (data[k] for k in ('gate', 'freeze', 'evaluation', 'formal', 'policy'))
    if any(x['observed_at'] != now or x['status'] == 'unresolved' for x in (gate, freeze, evaluation)): return 'unresolved'
    if any(not x['payload']['valid_from'] <= now < x['payload']['expires_at'] for x in (formal, policy)): return 'unresolved'
    if now >= freeze['decision']['payload']['expires_at'] or not gate['result']['payload']['valid_from'] <= now < gate['result']['payload']['expires_at']: return 'unresolved'
    if formal['payload']['state'] != 'no_modules' or data['deployment']['content']['formal_activation']['members']: return 'unresolved'
    conditions = [x['status'] for x in policy['payload']['conditions'].values()]
    if 'unresolved' in conditions: return 'unresolved'
    if 'violated' in conditions or gate['status'] == 'failed' or freeze['status'] == 'rejected' or evaluation['status'] == 'not-satisfied' or not within(data['limits'], policy['payload']['limits']): return 'denied'
    return 'approved'


def history_room(history, envelope, action):
    # Every input is <= 1 MiB. Reserve that full bound, not just one row.
    ceiling = 4194304 if action == 'invalidate' else 3145728
    count = 32 if action == 'invalidate' else 31
    return len(history) < count and sum(len(canonical(x)) for x in history) + len(canonical(envelope)) <= ceiling


class SimulatedCrash(e.SimulatedCrash): pass

class Model:
    """One protected serial Production Approval Authority per scope and purpose."""
    def __init__(self, config, history=(), schemas=None):
        self.schemas = schemas or Schemas(); self.schemas.check(config, 'config')
        check_source(); launcher.blueprint_check(); need(config['inputs'] == inputs(), 'contract-inputs')
        lineage = c.reuse.Snapshot(config['lineage'], self.schemas.lineage)
        lineage.actor(config['actor']); lineage.scope(config['scope'])
        need(config['purpose']['kind'] == 'assessment-purpose' and config['scope']['kind'] == 'principal' and
             lineage.actor_scope(config['actor']) == config['scope'], 'actor-scope-purpose')
        self.config = copy.deepcopy(config); self._history = []; self._replays = {}; self._records = {}
        self._head = None; self._decision = None; self._data = None; self._receipt = None; self._inspection = None
        self._now = 0; self._invalidated = False
        self._bindings = {}; self._cuts = {}; self._source_heads = {}; self._auth_claims = {}; self._auth_head = None
        need(type(history) in (list, tuple) and len(history) <= 32, 'history-limit')
        for row in history:
            count = len(self._history); self._execute(row); need(len(self._history) == count + 1, 'duplicate-history')

    def _view(self): return {k: v for k, v in self.__dict__.items() if k != 'schemas'}
    def _integrity(self): need(e.same(self._view(), Model(self.config, self._history, self.schemas)._view()), 'owned-state-integrity')
    def snapshot(self): self._integrity(); return copy.deepcopy(self._view())
    def history(self): self._integrity(); return copy.deepcopy(self._history)
    def resolve(self, reference):
        self._integrity(); row = self._records.get(key(reference))
        need(row is not None and row['ref'] == reference, 'owned-record'); return copy.deepcopy(row)
    _store = f.Model._store
    _current = f.Model._current
    _authorize = f.Model._authorize

    def _execute(self, envelope):
        self.schemas.check(envelope, 'envelope'); q = envelope['request']; action = q['action']
        prior = self._replays.get(q['idempotency'])
        if prior is not None:
            need(e.same(envelope, prior['envelope']), 'idempotency-payload-conflict'); return copy.deepcopy(prior['result'])
        need(history_room(self._history, envelope, action), 'history-limit')
        need(q['issuer'] == self.config['owner'] and all(q[k] == self.config[k] for k in ('actor', 'scope', 'purpose')), 'request-owner-context')
        need(q['expected'] == self._head, 'expected-current'); need(q['now'] >= self._now, 'clock-rollback')
        need(q['inputs_digest'] == digest(dict(data=envelope['data'], cut=envelope['cut'])), 'request-inputs')
        self._now = q['now']; self._receipt = None; self._inspection = None
        authorized = self._authorize(envelope['authorization'], q) if action not in ('inspect', 'invalidate') else False
        applied = False; changed = False; publication = None; status = 'unresolved'
        if action in ('issue', 'replace'):
            need((action == 'issue') == (self._decision is None), 'expected-absence')
            data = envelope['data']; required = validate_data(data, self.config, self.schemas)
            saved = copy.deepcopy((self._bindings, self._cuts, self._source_heads))
            current = self._current(envelope['cut'], required); evaluated = outcome(data, self._now, current)
            if authorized:
                expires = [data['expires_at']]
                if data['gate']: expires.append(data['gate']['result']['payload']['expires_at'])
                if data['freeze']: expires.append(data['freeze']['decision']['payload']['expires_at'])
                for k in ('formal', 'policy'):
                    if data[k]: expires.append(data[k]['payload']['expires_at'])
                payload = dict(deployment=s.subject_ref(data['deployment']),
                    formal_activation=data['deployment']['content']['formal_activation'],
                    gate=data['gate'], freeze=data['freeze'], evaluation=data['evaluation'], formal=data['formal'], policy=data['policy'],
                    limits=data['limits'], outcome=evaluated, reason=data['reason'], actor=q['actor'], scope=q['scope'], purpose=q['purpose'],
                    idempotency=q['idempotency'], payload_digest=q['inputs_digest'], expected=q['expected'], previous=self._decision,
                    observed_at=self._now, expires_at=min(expires))
                self._decision = self._store(record('production-approval-decision', digest([digest(self.config), q['idempotency']]), payload))
                self._data = copy.deepcopy(data); self._invalidated = False
                applied = changed = True; status = evaluated
            else: self._bindings, self._cuts, self._source_heads = saved
        elif action in ('revoke', 'invalidate'):
            self.schemas.check(envelope['data'], 'revoke_data')
            need(envelope['cut'] is None and envelope['data']['decision'] == self._decision and self._decision is not None, 'revoke-current')
            if action == 'invalidate': need(envelope['authorization'] is None, 'invalidation-not-authorization')
            if authorized or action == 'invalidate': self._invalidated = True; applied = changed = True
        else:
            need(envelope['authorization'] is None, 'inspection-not-authorization'); self.schemas.check(envelope['data'], 'inspect_data')
            need(self._decision is not None and envelope['data']['decision'] == self._decision, 'inspect-current')
            data = copy.deepcopy(self._data)
            for k, fact in (('gate', 'result'), ('freeze', 'decision'), ('evaluation', 'decision')):
                data[k] = envelope['data'][k]
                if data[k] is not None:
                    need(self._data[k] is not None and data[k][fact] == self._data[k][fact], 'inspection-result-binding')
            required = validate_data(data, self.config, self.schemas); current = self._current(envelope['cut'], required)
            old = self._records[key(self._decision)]['payload']['outcome']; evaluated = outcome(data, self._now, current)
            status = old if not self._invalidated and evaluated == old else 'unresolved'
            if old == 'approved' and status != 'approved' and not self._invalidated: self._invalidated = True; changed = True
            self._inspection = copy.deepcopy(data)
        if changed:
            self._head = self._store(record('production-approval-disposition', self.config['owner_id'],
                dict(previous=self._head, decision=self._decision, disposition='invalidated' if self._invalidated else 'current'),
                str(int(self._head['revision']) + 1 if self._head else 1)))
            publication = self._store(record('production-approval-publication-intent', digest([digest(self.config), q['idempotency']]),
                dict(head=self._head, decision=self._decision, activations=[],
                     disposition='stop-new-use-and-reconcile' if self._invalidated else 'publish', delivery='untransported')))
        if action == 'inspect':
            self._receipt = self._store(record('production-approval-consumption', digest([digest(self.config), q['idempotency']]),
                dict(head=self._head, decision=self._decision, status=status, observed_at=self._now)))
        result = dict(applied=applied, head=self._head, decision=self._decision, status=status,
                      publication=publication, receipt=self._receipt, **NO_GRANTS)
        self._history.append(copy.deepcopy(envelope)); self._replays[q['idempotency']] = dict(envelope=copy.deepcopy(envelope), result=copy.deepcopy(result))
        return result

    def _live(self, data, now, readiness=None, freeze=None, evaluation=None):
        if data['gate'] is not None:
            need(type(readiness) is dict, 'live-readiness-required')
            adapter = readiness['adapter']
            need(type(adapter) is v.GateAdapter and all(adapter.model.config[k] == self.config[k] for k in ('actor', 'scope', 'purpose')), 'gate-consumer-context')
            expected = gate_projection(adapter, readiness['receipt'], now, readiness['sources'], **readiness['live'])
            need(expected == data['gate'], 'fresh-readiness-projection')
            snapshot = adapter.model.snapshot(); mapping = snapshot['_data']['mapping']['evaluation']
            if data['evaluation'] is not None:
                need(mapping is not None and mapping['decision'] == data['evaluation']['decision'] and mapping['subject'] == data['evaluation_subject'], 'readiness-evaluation-mapping')
                mapped = dict(satisfied='satisfied', unsatisfied='not-satisfied', unknown='unresolved')[mapping['status']]
                need(mapped == data['evaluation']['status'], 'readiness-evaluation-status')
        if data['freeze'] is not None:
            need(type(freeze) is dict, 'live-freeze-required')
            need(freeze_projection(freeze['model'], freeze['receipt'], now, **freeze['live']) == data['freeze'], 'fresh-freeze-projection')
        if data['evaluation'] is not None:
            need(type(evaluation) is dict, 'live-evaluation-required')
            model = evaluation['model']
            need(evaluation_projection(model, evaluation['receipt'], now, data['evaluation_subject']) == data['evaluation'], 'fresh-evaluation-projection')
            # Cross-layer bindings need both actual owner proofs, not synthetic source labels.
            need(data['gate'] is not None and data['freeze'] is not None, 'evaluation-upstream-proofs')
            qualification = data['gate']['result']['payload']['predecessors'][0]['result']
            evaluation_binding(model, data['evaluation_subject'], data['deployment'], qualification, self.config)
            kernel = freeze['model'].snapshot()['_data']['kernel']
            need(model.resolve(model.snapshot()['_profile'])['bindings']['contract'] == ownerless(kernel['content']['contract'], 'contract-revision'), 'evaluation-contract-binding')

    def _stop(self, now):
        """Append a monotone safety observation, never authorize physical draining."""
        if self._invalidated: return
        data = dict(decision=self._decision)
        q = dict(issuer=OWNER, **{k: self.config[k] for k in ('actor', 'scope', 'purpose')},
                 action='invalidate', expected=self._head, now=now,
                 idempotency=digest(['live-stop', self._head, now]), inputs_digest=digest(dict(data=data, cut=None)))
        staged = copy.deepcopy(self); staged._execute(dict(request=q, data=data, cut=None, authorization=None)); self.__dict__ = staged.__dict__

    def apply(self, envelope, *, readiness=None, freeze=None, evaluation=None, fail_at=None):
        need(fail_at in (None, 'before_commit', 'after_commit'), 'fault-hook')
        self._integrity(); self.schemas.check(envelope, 'envelope'); q = envelope['request']
        if q['idempotency'] not in self._replays and q['action'] in ('issue', 'replace', 'inspect'):
            if q['action'] == 'inspect':
                need(self._data is not None, 'inspect-current'); data = copy.deepcopy(self._data)
                for k in ('gate', 'freeze', 'evaluation'): data[k] = envelope['data'].get(k)
            else: data = envelope['data']
            validate_data(data, self.config, self.schemas)
            self._live(data, q['now'], readiness, freeze, evaluation)
        staged = copy.deepcopy(self); result = staged._execute(envelope)
        if fail_at == 'before_commit': raise SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit': raise SimulatedCrash(True)
        return copy.deepcopy(result)

    def consume(self, receipt, now, *, cut=None, readiness=None, freeze=None, evaluation=None):
        self._integrity(); self.schemas.check(now, 'time')
        need(receipt is not None and receipt == self._receipt and now >= self._now and not self._invalidated, 'fresh-consumption')
        if now != self._now:
            self._stop(now); need(False, 'fresh-consumption')
        try:
            self.schemas.check(cut, 'cut')
            self._live(self._inspection, now, readiness, freeze, evaluation)
            # Every action boundary consumes an explicit fresh protected cut and
            # commits its high water with the new receipt, even in the same tick.
            data = dict(decision=self._decision, **{k:self._inspection[k] for k in ('gate', 'freeze', 'evaluation')})
            q = dict(issuer=OWNER, **{k:self.config[k] for k in ('actor', 'scope', 'purpose')},
                action='inspect', expected=self._head, now=now, idempotency=digest(['consume', receipt, cut]),
                inputs_digest=digest(dict(data=data, cut=cut)))
            staged = copy.deepcopy(self)
            result = staged._execute(dict(request=q, data=data, cut=cut, authorization=None))
        except (Rejection, ev.Rejection, OSError):
            self._stop(now); raise
        self.__dict__ = staged.__dict__
        return dict(decision=self._decision, receipt=self._receipt, status=result['status'], **NO_GRANTS)


if __name__ == '__main__':
    import sys, json
    sys.path.insert(0, str(ROOT / 'tests'))
    from test_production_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
