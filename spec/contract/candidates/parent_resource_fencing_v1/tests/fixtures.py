"""Real native owners, with Resource fencing committed before first activation."""
import copy
import sys
from unittest.mock import patch
import validate_resource_fencing as v

with patch.dict(sys.modules, {'validate_joint_binding': v.j}):
    joint = v.launcher.native('parent_joint_source_binding_v1', 'tests/fixtures.py')
with patch.dict(sys.modules, {'validate_resource_lifecycle': v.r, 'validate_dispatch': v.r.d, 'run': v.r.launcher}):
    name = 'spec/contract/candidates/resource_lifecycle_v1/tests/test_resource_lifecycle_contract.py'
    resource = v.launcher.load('_ct97_resource_fixture', v.launcher.REPO / name, v.launcher.pins.FILES[name])


class AuthorityProxy:
    def __init__(self, model): self.model = model
    def __getattr__(self, key): return getattr(object.__getattribute__(self, 'model')._parent._authority, key)
    def apply(self, event):
        return self.model.apply(dict(kind='source', event=dict(kind='parent', envelope=dict(kind='authority', envelope=event))))['native']['native']['native']


def fixture():
    source = joint.context.fixture()
    issued = source['model'].apply(source['model'].prepare(source['consume'], 'ct97-context-issue'))
    if not issued['fixture_context_issued']: raise AssertionError('actual Context issue required')
    ctx = copy.deepcopy(dict(source=source['source'], assembly=source['assembly'], history=source['model'].history()))
    raw = source['source']['inputs']
    use = v.intent(raw['scope'], raw['actor'], 'admitted-purpose')
    cfg = resource.config()
    cfg.update(scope=copy.deepcopy(raw['scope']), actor=copy.deepcopy(raw['actor']), purpose=use['purpose'],
               subject=resource.ext('platform-technical-operation', 'ct97-parent'), payload_digest=v.e.digest(use))
    rb = resource.Builder(cfg).activated()
    res = copy.deepcopy(dict(config=cfg, history=rb.m.history(), intent=use))
    record = v.anchor(res)
    ef = joint.parent.child.base.ef
    old_entity, old_oracle = ef.entity, ef.oracle
    def entity(kind, name, *args, **kwargs):
        if (kind, name) == ('fencing', 'lease-root'): return copy.deepcopy(record['ref'])
        return old_entity(kind, name, *args, **kwargs)
    def oracle(request, *args, **kwargs):
        envelope = old_oracle(request, *args, **kwargs)
        if request['operation'] == 'run.activate' and request['run'] == use['run']:
            proof = v.fencing_proof(request, v.activation_witness(request, res, record))
            envelope['proofs'] = [proof if x['role'] == 'fencing' else x for x in envelope['proofs']]
            envelope['decision']['inputs'] = [x['ref'] for x in envelope['proofs']]
            ef.seal_decision(envelope)
        return envelope
    with patch.object(ef, 'entity', entity), patch.object(ef, 'oracle', oracle): native = joint.parent.Fixture()
    par = copy.deepcopy(dict(native.model._bootstrap, history=native.model.history()))
    pcfg = native.source['config']
    lineage = dict(zip(('business', 'client', 'tenant', 'principal'), native.model.execution()['runs'][pcfg['parent']]['lineage']))
    with patch.object(joint.ws, 'LINEAGE', lineage): b = joint.ws.workspace_fixture('fork')
    b.request['actor'] = v.j.w.actor_reference(pcfg['actor'])
    b.request['purpose'] = native.source['source_config']['purpose']
    seed = b.database(); core_fork = dict(kind='workspace', envelope=b.envelope())
    fork_event = dict(kind='source', event=core_fork)
    model = v.Model(ctx, par, seed, res, v.contract_inputs())
    result = model.apply(fork_event)
    head = result['native']['native']['head']
    row = next(row for row in model._workspace._records if row['ref'] == head)
    wb = joint.ws.Builder(); wb.records = copy.deepcopy(core_fork['envelope']['database']['records']) + [copy.deepcopy(row)]
    wb.current = copy.deepcopy(core_fork['envelope']['database']['current']) + [head]
    wb.request = copy.deepcopy(b.request)
    wb.request.update(operation='read', idempotency='ct97-fresh-read', source=head, target_id=head['id'], expected=head)
    native.model = model._parent; native.b.m = AuthorityProxy(model); rb.m = model._resource
    return dict(context=ctx, parent=par, workspace=seed, resource=res, resource_builder=rb,
                fork_event=fork_event, read_builder=wb, read=wb.envelope(),
                builder=source['builder'], native=native, model=model)


def event(case, model=None, identity='ct97-fresh-consume', transition=None, consume=None, read=None):
    model = model or case['model']; native = case['native']
    native.model = model._parent; native.b.m = AuthorityProxy(model)
    transition = copy.deepcopy(transition) if transition is not None else native.event()
    raw = joint.context.fresh_consume(case['builder'], model._context, identity)
    consume = copy.deepcopy(consume) if consume is not None else dict(kind='consume', event=raw)
    read = copy.deepcopy(case['read'] if read is None else read)
    prepared = model.prepare(transition, consume, read)
    binding, fencing = prepared['binding'], prepared['fencing']
    envelope = transition['transition']['execution']; q = envelope['request']
    envelope['proofs'] = [v.fencing_proof(q, fencing) if x['role'] == 'fencing' else
        v.j.source_proof(q, binding) if x['role'] == 'source_cuts' and binding['qualified'] else x for x in envelope['proofs']]
    envelope['decision']['inputs'] = [x['ref'] for x in envelope['proofs']]
    joint.parent.auth.x.seal_decision(envelope)
    core = dict(kind='continue', transition=transition, consume=consume, read=read, binding=binding)
    return dict(kind='continue', event=core, fencing=fencing)


def resource_event(case, operation, **kwargs):
    builder = case['resource_builder']; builder.m = case['model']._resource
    return dict(kind='resource', envelope=builder.envelope(operation, **kwargs))


def observe(case, model=None):
    model = model or case['model']; builder = case['builder']
    builder.m = model._context._source._context(); builder._sync()
    before = len(builder.m.history()); builder.observe()
    for raw in builder.m.history()[before:]:
        model.apply(dict(kind='source', event=dict(kind='context', envelope=dict(kind='source', event=raw))))
    builder.m = model._context._source._context(); builder._sync()


def fork(case):
    model = v.clone(case['model'])
    # Avoid copying this complete wrapper twice through the fixture's proxy.
    with patch.object(case['native'].b, 'm', joint.parent.AuthorityProxy(case['native'].model)):
        native = case['native'].fork()
    native.model = model._parent; native.b.m = AuthorityProxy(model)
    rb = copy.copy(case['resource_builder']); rb.config = copy.deepcopy(rb.config); rb.m = model._resource
    return dict(context=copy.deepcopy(case['context']), parent=copy.deepcopy(case['parent']),
                workspace=copy.deepcopy(case['workspace']), resource=copy.deepcopy(case['resource']),
                resource_builder=rb, fork_event=copy.deepcopy(case['fork_event']),
                read_builder=copy.deepcopy(case['read_builder']), read=copy.deepcopy(case['read']),
                builder=case['builder'].fork(), native=native, model=model)


def construction(case, model=None):
    model = model or case['model']
    return copy.deepcopy(dict(context=case['context'], parent=case['parent'], workspace=case['workspace'],
        resource=case['resource'], inputs=v.contract_inputs(), history=model.history()))
