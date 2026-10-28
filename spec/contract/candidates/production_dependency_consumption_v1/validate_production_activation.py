#!/usr/bin/env python3
"""CT72 current activation consumption and conditional production approval; no actual traffic or operation grant."""
import copy
import hashlib
from pathlib import Path
import run as launcher
ROOT = Path(__file__).resolve().parent
import pins
for name, sha in pins.UPSTREAM.items():
    launcher.checked(ROOT.parent / name, sha)
import integration
history_codec = launcher.load_checked('_ct72_ct74_history_codec', ROOT.parent / 'proof_history_capacity_v1/codec.py',
    pins.UPSTREAM['proof_history_capacity_v1/codec.py'])
u = integration.u
f = u.l.a.k
ev = launcher.load_checked('_ct72_evaluation', ROOT.parent / 'evaluation_v1/validate_evaluation.py',
    'ed5b969d4c7b575213ed6d4683033ca6a71f89dc5c53bb4b9aeab486846acff6')
v, g, s, e, c, common = f.v, f.g, f.s, f.e, f.c, f.common
need, Rejection, canonical, digest, ordered, unique, key, slot, source_refs = (
    f.need, f.Rejection, f.canonical, f.digest, f.ordered, f.unique, f.key, f.slot, f.source_refs)
OWNER = 'BP05 Production Approval Authority'
EVALUATION_OWNER = 'BP05 Evaluation Authority'
ENCODING = 'veronica-ct72-production-activation-flat-history-jcs-v2'
PROJECTION_OWNER = 'CT72 private deployment projection'
PROFILE = 'ct72.current-formal-set-production-v2'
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
    for name in ('run.py', 'pins.py', 'validate_production_activation.py', 'schemas/production.schema.json', 'catalog.json', 'integration.py'):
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
             'urn:veronica:ct72:unissued:production-activation', 'schema-identity')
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
                        common.identity_parts(['ct72', k, val]); need(val not in ('*', 'latest', 'current'), 'implicit-identity')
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
    need(payload['state'] != 'required' or len(payload['members']) == 2, 'required-member-declaration')
    role(payload['activation_set'], 'formal-activation-set', PROJECTION_OWNER)
    for member in payload['members']: role(member, 'formal-activation', PROJECTION_OWNER)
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


def deployment_environment_binding(model, assessment, deployment, now, config):
    """Consume the CT50 activation fact, beyond a shared environment ref."""
    need(type(model) is e.Model, 'live-deployment-environment-required')
    body = deployment['content']; reference = body['environment']
    content = model.document(reference)['content']
    need(content['usage'] == 'deployment' and all(content[k] == config[k]
         for k in ('scope', 'purpose')), 'deployment-environment-context')
    activation = content['facts']['activation']
    need(activation['state'] == 'known' and
         activation['references'] == [body['formal_activation']['ref']],
         'deployment-environment-activation')
    need(model.assessment(assessment, reference, now, []),
         'deployment-environment-current')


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


def outcome(data, now, current, activation_status):
    if not current or now >= data['expires_at'] or any(data[k] is None for k in ('gate', 'freeze', 'evaluation', 'formal', 'policy')):
        return 'unresolved'
    gate, freeze, evaluation, formal, policy = (data[k] for k in ('gate', 'freeze', 'evaluation', 'formal', 'policy'))
    if any(x['observed_at'] != now or x['status'] == 'unresolved' for x in (gate, freeze, evaluation)): return 'unresolved'
    if any(not x['payload']['valid_from'] <= now < x['payload']['expires_at'] for x in (formal, policy)): return 'unresolved'
    if now >= freeze['decision']['payload']['expires_at'] or not gate['result']['payload']['valid_from'] <= now < gate['result']['payload']['expires_at']: return 'unresolved'
    if formal['payload']['state'] != 'required' or not data['deployment']['content']['formal_activation']['members'] or activation_status == 'unknown': return 'unresolved'
    conditions = [x['status'] for x in policy['payload']['conditions'].values()]
    if 'unresolved' in conditions: return 'unresolved'
    if activation_status == 'refuse' or 'violated' in conditions or gate['status'] == 'failed' or freeze['status'] == 'rejected' or evaluation['status'] == 'not-satisfied' or not within(data['limits'], policy['payload']['limits']): return 'denied'
    return 'approved'



def _set_row(model, *, reconstructed=False):
    need(type(model) is u.Model, 'current-set-owner-type')
    if not reconstructed: model._integrity()
    reference = model._owner._set_revision
    need(reference is not None, 'issued-set-required')
    body = copy.deepcopy(model._owner._resolve(reference))
    need(reference == u.c.record('formal-activation-set', reference['id'], body,
                                 reference['revision'])['ref'], 'original-set-record')
    need(body['issuer'] == u.f.OWNER and body['purpose'] == 'formal' and
         len(body['members']) == 2 and sum(len(x['dependencies']) for x in body['members']) == 1 and
         body['required_instances'] == [x['instance'] for x in body['members']], 'two-member-dependency-set-profile')
    return reference, body


def set_projection(reference, body):
    # Native CT69 refs are four fields. This private five-field view commits
    # their complete original identity, issuer and payload without renaming it.
    need(set(reference) == {'kind','id','revision','digest'} and
         body['issuer'] == u.f.OWNER and body['purpose'] == 'formal', 'native-set-reference')
    need(reference == u.c.record('formal-activation-set', reference['id'], body,
                                reference['revision'])['ref'], 'native-set-projection-integrity')
    payload = dict(profile=PROFILE, original_ref=copy.deepcopy(reference),
                   original_issuer=body['issuer'], original_set=copy.deepcopy(body))
    return g.record('formal-activation-set', PROJECTION_OWNER, u.digest(payload), payload)


def member_projection(reference, member):
    # A private deployment encoding, never a newly issued BP02 activation.
    payload = dict(profile=PROFILE, activation_set=reference, member=member,
                   original_activation=member['activation']['ref'],
                   original_admission=member['admission'])
    return g.record('formal-activation', PROJECTION_OWNER, u.digest(payload), payload)


def activation_projection(model):
    reference, body = _set_row(model)
    return _activation_from_row(reference, body)


def _activation_from_row(reference, body):
    return dict(ref=set_projection(reference,body)['ref'],
                members=ordered([member_projection(reference, member)['ref'] for member in body['members']]))


def admission_projection(reference, member, module):
    # This owner label is the pinned Gate mapping's role encoding only.
    # Its complete payload retains the native BP02 issuer and original ref.
    payload = dict(profile=PROFILE, activation_set=reference, member=member,
                   original_issuer=u.f.OWNER, original_admission=member['admission'], module=module)
    return g.record('formal-module-admission', 'BP02 Formal Admission Authority',
                    u.digest(payload), payload)['ref']


def qualification_member_mapping(mapping, reference, body, modules):
    need(type(modules) is list and len(modules)==len(body['members'])==2,'actual-module-completeness')
    # Positional order follows the original set members, not physical-ref
    # lexical order. Require distinct subjects without reordering the join.
    need(len({canonical(x) for x in modules})==2,'actual-module-uniqueness')
    payload=dict(state='known',activation_set=_activation_from_row(reference,body)['ref'],members=ordered([
        dict(activation=member_projection(reference,member)['ref'],
             admission=admission_projection(reference,member,module),module=module)
        for member,module in zip(body['members'],modules)]))
    need(type(mapping) is dict and type(mapping.get('ref')) is dict,'actual-qualification-member-mapping')
    identity=mapping['ref'];need(set(identity)=={'kind','owner','id','revision','digest'},'actual-qualification-member-mapping')
    role(identity,'gate-module-map','BP02 Formal Admission Authority')
    expected=g.mapping_projection('gate-module-map','BP02 Formal Admission Authority',identity['id'],payload,identity['revision'])
    need(mapping==expected,'actual-qualification-member-mapping')


def deployment_binding(config,data,model,members):
    reference,body=_set_row(model)
    need(members==body['members'],'binding-original-members')
    return _binding_from_row(config,data,reference,body)


def _binding_from_row(config,data,reference,body):
    dep=data['deployment'];content=dep['content']
    payload=dict(profile=PROFILE,deployment=s.subject_ref(dep),activation=_activation_from_row(reference,body),
        original_set=reference,members=copy.deepcopy(body['members']),actor=config['actor'],scope=config['scope'],
        purpose=config['purpose'],kernel=content['kernel'],freeze=content['freeze'],application=content['application'],
        deployment_environment=content['environment'],lifecycle_environment=body['environment'],
        application_closure=body['application_closure'],requirements=body['requirements'],required_instances=body['required_instances'])
    return g.record('deployment-activation-binding','Deployment configuration authority',u.digest(payload),payload)


def _member_readings(body,reading):
    need(type(reading) is dict and type(reading.get('members')) is list and len(reading['members'])==2,'complete-activation-reading')
    for member,row in zip(body['members'],reading['members']):
        need(type(row) is dict and set(row)=={'instance','reading'} and row['instance']==member['instance'],'activation-member-reading')
    return [row['reading'] for row in reading['members']]


def shared_policy_knowledge(config,rows):
    """Two current members cannot supply forks of one trust-policy owner."""
    need(type(rows) is list and len(rows)==2,'complete-policy-member-readings')
    required='policy:'+u.digest(dict(gate='ModuleAdmissionGate',scope=config['scope'],purpose=config['purpose']))
    seen={}
    for row in rows:
        formal=row.get('formal')
        need(type(formal) is dict and type(formal.get('bp05')) is dict,'shared-policy-proof-required')
        cuts=formal['bp05'].get('cuts')
        need(type(cuts) is dict and required in cuts,'shared-policy-proof-required')
        for label,cut in cuts.items():
            if not label.startswith('policy:'):continue
            need(type(cut) is dict and set(cut)=={'config','journal'} and
                 type(cut['config']) is str and type(cut['journal']) is list and
                 1<=len(cut['journal'])<=48 and all(type(x) is str for x in cut['journal']),
                 'shared-policy-cut-shape')
            previous=seen.get(label)
            # Even a shorter prefix is not the latest complete policy journal
            # when this same current read already exposes a later one.
            need(previous is None or u.m.same(previous,cut),'shared-policy-owner-cut')
            seen[label]=copy.deepcopy(cut)


def _join_reading(config,data,body,reading):
    content=data['deployment']['content']
    rows=_member_readings(body,reading)
    for row in rows:
        formal=row['formal']
        need(formal is not None and formal['subject'] is not None,'actual-formal-subject')
        need(type(formal['bp05']) is dict and type(formal['bp05'].get('module')) is dict and type(formal['bp05'].get('freeze')) is dict,'actual-formal-proof')
        module_doc=formal['bp05']['module']['subject'];freeze_row=formal['bp05']['freeze']
        need(type(row['module_config']) is dict and body['environment']==u.environment(row['module_config']['environment']),'activation-lifecycle-environment')
        need(body['kernel']==u.l.a.alias('kernel-baseline',content['kernel']) and
             body['contract']==u.l.a.alias('contract-interface',module_doc['content']['contract']) and
             body['freeze']==u.l.a.alias('kernel-freeze-decision',content['freeze']),'set-frozen-deployment-binding')
        need(content['kernel']==module_doc['content']['kernel'] and content['freeze']==module_doc['content']['freeze']==freeze_row['ref'],'actual-deployment-freeze')
    shared_policy_knowledge(config,rows)


_KNOWLEDGE=('_members','_proposal_bindings','_invalid')
_CAPACITY_ERRORS={'history-limit','aggregate-size','aggregate-nodes','aggregate-depth','event-limit','state-limit','size','depth'}

def history_room(history, envelope, action):
    try:
        if not history_codec.room(history, envelope, action): return False
        if action != 'invalidate':
            history_codec.measure([*history,envelope], nodes=980000, size=30*history_codec.MIB)
        return True
    except history_codec.Capacity: return False
    except history_codec.Invalid as error: raise Rejection('semantic','history-encoding') from error


class SimulatedCrash(e.SimulatedCrash): pass

class Model:
    """One protected serial Production Approval Authority per scope and purpose."""
    def __init__(self, config, history=(), schemas=None, *, carriage=None):
        self.schemas = schemas or Schemas(); self.schemas.check(config, 'config')
        check_source(); launcher.blueprint_check(); need(config['inputs'] == inputs(), 'contract-inputs')
        lineage = c.reuse.Snapshot(config['lineage'], self.schemas.lineage)
        lineage.actor(config['actor']); lineage.scope(config['scope'])
        need(config['purpose']['kind'] == 'assessment-purpose' and config['scope']['kind'] == 'principal' and
             lineage.actor_scope(config['actor']) == config['scope'], 'actor-scope-purpose')
        self.config = copy.deepcopy(config); self._history = []; self._replays = {}; self._records = {}
        self._carriage = history_codec.pack([], history_codec.context(self.config))
        self._head = None; self._decision = None; self._data = None; self._receipt = None; self._inspection = None
        self._now = 0; self._invalidated = False
        self._bindings = {}; self._cuts = {}; self._source_heads = {}; self._auth_claims = {}; self._auth_head = None
        self._activation_latest = None; self._activation_proofs = {}; self._activation_states = {}; self._activation_seen = {}
        self._closed = False
        need(type(history) in (list, tuple) and len(history) <= 24, 'history-limit')
        if carriage is not None:
            need(not history, 'ambiguous-history-carriage')
            try: history = history_codec.unpack(carriage, history_codec.context(self.config), closing=True)
            except (history_codec.Invalid, history_codec.Capacity) as error:
                raise Rejection('semantic','history-carriage') from error
        for row in history:
            count = len(self._history); self._execute(row); need(len(self._history) == count + 1, 'duplicate-history')

    def _set_history(self, history, *, closing=False):
        try: wire = history_codec.pack(history, history_codec.context(self.config), closing=closing)
        except history_codec.Capacity as error: raise Rejection('semantic','history-limit') from error
        except history_codec.Invalid as error: raise Rejection('semantic','history-encoding') from error
        self._history = history; self._carriage = wire

    def _append_history(self, event, *, closing=False):
        self._set_history([*self._history,copy.deepcopy(event)], closing=closing)

    def _activation_status(self, request):
        if self._activation_latest is None: return 'unknown'
        row = self._activation_proofs[key(self._activation_latest)]
        need(row['payload']['command'] == u.digest(request), 'activation-command-binding')
        return row['payload']['status']

    def _proof(self, envelope, data, activation):
        request = envelope['request']; now = request['now']
        proof = dict(command=u.digest(request), now=now, binding=None, config=None,
                     history=None, envelope=None, reading=None, status='unknown', issue=None)
        if activation is None: return proof
        need(type(activation) is dict and set(activation) == {'model','envelope','members','binding'}, 'activation-bundle')
        model = activation['model']; reference, body = _set_row(model)
        need(all(model.config['native'][k] == self.config[k] for k in ('actor','scope','lineage')), 'activation-consumer-context')
        before = copy.deepcopy(model._view())
        proof.update(binding=copy.deepcopy(activation['binding']), config=copy.deepcopy(model.config['native']),
                     history=copy.deepcopy(model._events), envelope=copy.deepcopy(activation['envelope']))
        try:
            need(not model._closed,'activation-owner-closed')
            need(body['scope'] == self.config['scope'], 'activation-scope')
            need(data['deployment']['content']['formal_activation'] == _activation_from_row(reference, body), 'deployment-activation-exact')
            need(activation['binding'] == _binding_from_row(self.config, data, reference, body), 'deployment-binding')
            need(data['formal'] is not None and data['formal']['payload']['state'] == 'required', 'required-deployment-declaration')
            q = activation['envelope']['request']
            need(q['action'] == 'consume' and q['now'] == now and q['data']['proposal'] == body['proposal'], 'fresh-set-consume-command')
        except u.ERRORS as error:
            proof['status'] = 'unknown'; proof['issue'] = error.code
        else:
            # A private reader may have read A's new adverse source before B
            # raises a typed rollback error. Without a complete reading there
            # is no replayable high-water: propagate to durable closure.
            reading = model._read(activation['envelope'], activation['members'])
            proof.update(reading=reading, status=reading['status'])
            try:_join_reading(self.config,data,body,reading)
            except u.ERRORS as error:
                proof['status']='unknown';proof['issue']=error.code
        need(u.m.same(before, model._view()), 'activation-reader-race')
        return proof

    def _observe_event(self, event):
        need(not self._closed, 'owner-closed')
        need(set(event) == {'kind','request','data','proof'}, 'activation-observation-shape')
        request, data, proof = event['request'], event['data'], copy.deepcopy(event['proof'])
        need(set(proof) == {'command','now','binding','config','history','envelope','reading','status','issue'}, 'activation-proof-shape')
        need(proof['command'] == u.digest(request) and proof['now'] == request['now'] >= self._now and
             proof['status'] in ('permit','refuse','unknown'), 'activation-proof-binding')
        self.schemas.check(request, 'request'); validate_data(data, self.config, self.schemas)
        need(all(request[k] == self.config[k] for k in ('actor','scope','purpose')) and request['issuer'] == OWNER, 'observation-context')
        if proof['config'] is not None:
            model = u.Model(proof['config'], proof['history'])
            reference, body = _set_row(model, reconstructed=True)
            need(all(model.config['native'][k] == self.config[k] for k in ('actor','scope','lineage')),
                 'observed-activation-context')
            bound = (proof['binding'] == _binding_from_row(self.config, data, reference, body) and
                     data['deployment']['content']['formal_activation'] == _activation_from_row(reference, body))
            need(bound or proof['status'] == 'unknown' and proof['issue'] is not None and proof['reading'] is None, 'observed-deployment-binding')
            label = u.digest(model.config); journal = [u.digest(x) for x in proof['history']]
            previous = self._activation_seen.get(label)
            need(previous is None or len(journal) >= len(previous) and journal[:len(previous)] == previous, 'activation-owner-rollback')
            self._activation_seen[label] = journal
            native_status='unknown'
            if proof['reading'] is not None:
                # The private native reducer requires a validated consume command.
                q = model._envelope(proof['envelope'])
                need(q['action'] == 'consume' and q['now'] == request['now'] and
                     q['data']['proposal'] == body['proposal'], 'observed-set-command')
                native_status=model._knowledge(proof['reading'],proof['envelope'])
            known = self._activation_states.get(label)
            if known is not None:
                for name, value in known.items(): setattr(model, name, copy.deepcopy(value))
            if proof['reading'] is not None:
                need(body['scope'] == self.config['scope'], 'observed-set-scope')
                for row in _member_readings(body,proof['reading']):
                    config=row['module_config']
                    need((type(config) is dict and body['environment']==u.environment(config['environment'])) or
                         config is None and proof['status']=='unknown','observed-lifecycle-environment')
                if proof['issue'] is None: _join_reading(self.config,data, body, proof['reading'])
                # Original producer history and consumer observations constrain
                # eligibility independently. Never commit a partial reducer on
                # failure or turn an upstream unknown into a positive reading.
                # Any failed reduction may have read another member's newer
                # adverse source before detecting rollback. Discarding that
                # partial reduction while leaving this owner open would let a
                # successor proposal escape the lost high-water. Propagate to
                # observe's reserved durable closure instead.
                staged=copy.deepcopy(model)
                consumer_status=staged._knowledge(proof['reading'],proof['envelope'])
                model=staged
                status = u.l.verdict([native_status,consumer_status])
                if proof['issue'] is not None: status = 'unknown'
                need(status == proof['status'] or status == 'unknown', 'activation-observed-status')
                proof['status'] = status
                if status=='unknown':
                    proposal=u.digest(body['proposal'])
                    if proposal not in model._invalid:model._invalid.append(proposal)
            else:
                need(proof['status'] == 'unknown', 'missing-reading-status')
                if bound:
                    proposal = u.digest(body['proposal'])
                    if proposal not in model._invalid: model._invalid.append(proposal)
            self._activation_states[label] = {name:copy.deepcopy(getattr(model,name)) for name in _KNOWLEDGE}
        else:
            need(all(proof[k] is None for k in ('binding','history','envelope','reading','issue')) and proof['status'] == 'unknown', 'absent-activation-proof')
        ident = dict(kind='production-activation-observation', owner=OWNER, id=u.digest([self.config, proof]), revision='1')
        row = dict(ref=dict(ident, digest=u.digest(dict(encoding=ENCODING, identity=ident, payload=proof))), payload=copy.deepcopy(proof))
        if self._activation_latest == row['ref']: return copy.deepcopy(row)
        need(history_room(self._history, event, 'observe'), 'history-limit')
        self._activation_latest = self._store(row); self._activation_proofs[key(row['ref'])] = row
        self._now = request['now']; self._append_history(event)
        return copy.deepcopy(row)

    def observe(self, envelope, *, activation=None):
        self._integrity(); need(not self._closed, 'owner-closed')
        self.schemas.check(envelope, 'envelope')
        q = envelope['request']; need(q['action'] in ('issue','replace','inspect'), 'activation-observation-action')
        data = copy.deepcopy(envelope['data'] if q['action'] != 'inspect' else self._data)
        if q['action'] == 'inspect':
            need(data is not None, 'inspect-current')
            for name in ('gate','freeze','evaluation'): data[name] = envelope['data'][name]
        try:
            proof = self._proof(envelope, data, activation)
            staged = copy.deepcopy(self)
            row = staged._observe_event(dict(kind='ct72-activation-observation', request=copy.deepcopy(q), data=data, proof=proof))
        except Exception as error:
            now = max(q['now'], self._now)
            self._capacity_stop(now,'capacity' if getattr(error,'code',None) in _CAPACITY_ERRORS else 'current-proof')
            raise
        self.__dict__ = staged.__dict__
        if row['payload']['status'] != 'permit': self._stop_if_approved(q['now'])
        return row

    def _stop_if_approved(self, now):
        if self._decision is not None and self._records[key(self._decision)]['payload']['outcome'] == 'approved':
            self._stop(now)

    def _view(self): return {k: v for k, v in self.__dict__.items() if k != 'schemas'}
    def _integrity(self):
        try: decoded = history_codec.unpack(self._carriage, history_codec.context(self.config), closing=True)
        except (history_codec.Invalid, history_codec.Capacity) as error:
            raise Rejection('semantic','owned-state-integrity') from error
        need(u.m.same(decoded, self._history), 'owned-state-integrity')
        need(u.m.same(self._view(), Model(self.config, decoded, self.schemas)._view()), 'owned-state-integrity')
    def snapshot(self): self._integrity(); return copy.deepcopy(self._view())
    def history(self): self._integrity(); return copy.deepcopy(self._history)
    def carriage(self): self._integrity(); return copy.deepcopy(self._carriage)
    def resolve(self, reference):
        self._integrity(); row = self._records.get(key(reference))
        need(row is not None and row['ref'] == reference, 'owned-record'); return copy.deepcopy(row)
    _store = f.Model._store
    _current = f.Model._current
    _authorize = f.Model._authorize

    def _execute(self, envelope):
        if type(envelope) is dict and envelope.get('kind') == 'ct72-capacity-closed':
            return self._capacity_event(envelope)
        if type(envelope) is dict and envelope.get('kind') == 'ct72-activation-observation':
            return self._observe_event(envelope)
        self.schemas.check(envelope, 'envelope'); q = envelope['request']; action = q['action']
        prior = self._replays.get(q['idempotency'])
        if prior is not None:
            need(e.same(envelope, prior['envelope']), 'idempotency-payload-conflict'); return copy.deepcopy(prior['result'])
        need(not self._closed or action in ('invalidate','revoke'), 'owner-closed')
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
            current = self._current(envelope['cut'], required); evaluated = outcome(data, self._now, current, self._activation_status(q))
            if authorized:
                expires = [data['expires_at']]
                if data['gate']: expires.append(data['gate']['result']['payload']['expires_at'])
                if data['freeze']: expires.append(data['freeze']['decision']['payload']['expires_at'])
                for k in ('formal', 'policy'):
                    if data[k]: expires.append(data[k]['payload']['expires_at'])
                payload = dict(deployment=s.subject_ref(data['deployment']),
                    formal_activation=data['deployment']['content']['formal_activation'],
                    gate=data['gate'], freeze=data['freeze'], evaluation=data['evaluation'], formal=data['formal'], policy=data['policy'],
                    activation_observation=self._activation_latest, limits=data['limits'], outcome=evaluated, reason=data['reason'], actor=q['actor'], scope=q['scope'], purpose=q['purpose'],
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
            old = self._records[key(self._decision)]['payload']['outcome']; evaluated = outcome(data, self._now, current, self._activation_status(q))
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
        self._append_history(envelope, closing=action=='invalidate'); self._replays[q['idempotency']] = dict(envelope=copy.deepcopy(envelope), result=copy.deepcopy(result))
        return result

    def _live(self, data, now, readiness=None, freeze=None, evaluation=None):
        if data['gate'] is not None:
            need(type(readiness) is dict, 'live-readiness-required')
            live = readiness['live']
            need(type(live) is dict, 'live-readiness-inputs')
            deployment_environment_binding(live.get('environment'),
                live.get('environment_assessment'), data['deployment'], now,
                self.config)
            adapter = readiness['adapter']
            need(type(adapter) is v.GateAdapter and all(adapter.model.config[k] == self.config[k] for k in ('actor', 'scope', 'purpose')), 'gate-consumer-context')
            expected = gate_projection(adapter, readiness['receipt'], now, readiness['sources'], **readiness['live'])
            need(expected == data['gate'], 'fresh-readiness-projection')
            snapshot = adapter.model.snapshot(); mapping = snapshot['_data']['mapping']['evaluation']
            need(self._activation_latest is not None, 'current-activation-observation-required')
            proof = self._activation_proofs[key(self._activation_latest)]['payload']
            if proof['reading'] is not None:
                set_owner=u.Model(proof['config'],proof['history'])
                set_ref,set_body=_set_row(set_owner,reconstructed=True)
                rows=_member_readings(set_body,proof['reading'])
                if all(row['formal'] is not None and row['formal']['bp05'] is not None and row['formal']['bp05']['module'] is not None for row in rows):
                    modules=[row['formal']['bp05']['module'] for row in rows]
                    qualification=snapshot['_data']['predecessors'][0]['assessment']
                    qualification_member_mapping(qualification['mapping']['modules'],set_ref,set_body,[s.subject_ref(x['subject']) for x in modules])
                    by_subject={key(s.subject_ref(x['subject'])):x['result'] for x in modules}
                    expected=[by_subject[key(x['module'])] for x in qualification['mapping']['modules']['members']]
                    predecessors=qualification['predecessors']
                    need(len(predecessors)==2 and [x['result'] for x in predecessors]==expected,'actual-module-gate-predecessors')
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

    def _capacity_event(self, event):
        need(set(event)=={'kind','now','reason'} and event['kind']=='ct72-capacity-closed' and event['reason'] in ('capacity','current-proof'),'capacity-event-shape')
        self.schemas.check(event['now'], 'time')
        need(not self._closed and event['now'] >= self._now, 'capacity-event-order')
        need(history_room(self._history, event, 'invalidate'), 'capacity-stop-budget')
        count = len(self._history)
        if self._decision is not None and not self._invalidated and self._records[key(self._decision)]['payload']['outcome'] == 'approved':
            # Recreate the ordinary stop/disposition/publication deterministically,
            # but retain one explicit private closure event in the reserved row.
            self._stop(event['now'])
            self._set_history([*self._history[:-1],copy.deepcopy(event)], closing=True)
        else:
            self._now = event['now']; self._append_history(event, closing=True)
        self._closed = True; self._receipt = None; self._inspection = None
        need(len(self._history) == count + 1, 'capacity-event-count')
        return dict(status='capacity-closed', **NO_GRANTS)

    def _capacity_stop(self, now, reason='capacity'):
        if self._closed: return
        staged = copy.deepcopy(self)
        staged._capacity_event(dict(kind='ct72-capacity-closed', now=now,reason=reason))
        self.__dict__ = staged.__dict__

    def _stop(self, now):
        """Append a monotone safety observation, never authorize physical draining."""
        if self._invalidated: return
        data = dict(decision=self._decision)
        q = dict(issuer=OWNER, **{k: self.config[k] for k in ('actor', 'scope', 'purpose')},
                 action='invalidate', expected=self._head, now=now,
                 idempotency=digest(['live-stop', self._head, now]), inputs_digest=digest(dict(data=data, cut=None)))
        staged = copy.deepcopy(self); staged._execute(dict(request=q, data=data, cut=None, authorization=None)); self.__dict__ = staged.__dict__

    def apply(self, envelope, *, activation=None, readiness=None, freeze=None, evaluation=None, fail_at=None):
        need(fail_at in (None, 'before_commit', 'after_commit'), 'fault-hook')
        self._integrity(); self.schemas.check(envelope, 'envelope'); q = envelope['request']
        if q['idempotency'] not in self._replays and q['action'] in ('issue', 'replace', 'inspect'):
            if q['action'] == 'inspect':
                need(self._data is not None, 'inspect-current'); data = copy.deepcopy(self._data)
                for k in ('gate', 'freeze', 'evaluation'): data[k] = envelope['data'].get(k)
            else: data = envelope['data']
            validate_data(data, self.config, self.schemas)
            self.observe(envelope, activation=activation)
            try:
                self._live(data, q['now'], readiness, freeze, evaluation)
            except Exception:
                self._capacity_stop(max(q['now'],self._now),'current-proof'); raise
        replayed = q['idempotency'] in self._replays
        staged = copy.deepcopy(self)
        try: result = staged._execute(envelope)
        except Exception as error:
            if not isinstance(error,Rejection) or error.code in _CAPACITY_ERRORS:
                self._capacity_stop(max(q['now'],self._now),'capacity' if getattr(error,'code',None) in _CAPACITY_ERRORS else 'current-proof')
            raise
        if fail_at == 'before_commit': raise SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit': raise SimulatedCrash(True)
        return dict(copy.deepcopy(result), historical_replay=replayed)

    def consume(self, receipt, now, *, cut=None, activation=None, readiness=None, freeze=None, evaluation=None):
        self._integrity(); self.schemas.check(now, 'time')
        need(not self._closed and receipt is not None and receipt == self._receipt and now >= self._now and not self._invalidated, 'fresh-consumption')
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
            result = self.apply(dict(request=q, data=data, cut=cut, authorization=None),
                activation=activation, readiness=readiness, freeze=freeze, evaluation=evaluation)
        except Exception:
            self._capacity_stop(max(now,self._now),'current-proof'); raise
        return dict(decision=self._decision, receipt=self._receipt, status=result['status'], historical_replay=False, **NO_GRANTS)
