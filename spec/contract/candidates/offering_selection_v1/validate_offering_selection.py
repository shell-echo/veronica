#!/usr/bin/env python3
"""CT42 finite Offering and Selection authorities; no routing or dispatch execution."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import run as launcher
ROOT = Path(__file__).resolve().parent
PROVIDER_PINS = {'run.py': '7f1763f7269194aaff688cf4b2bf248c65428f023a1690907afc4e80d50f0889', 'validate_provider_lifecycle.py': 'dc746fb2ca78dbe3da2dc0dea0d677b89d17859577caf2a3222638ff6cd8a535', 'schemas/provider_lifecycle.schema.json': 'f8083648a5e50344b81d5ff2e49ea87b03833de7397226edb3c68ba05d4a519e', 'catalog.json': '98e9e263e065a1397a3b1cd4f91c23765c16e0fb345c53c8e5ac2be00e52ad8c'}
for name, sha in PROVIDER_PINS.items(): launcher.checked(ROOT.parent/'provider_lifecycle_v1'/name, sha)
p = launcher.load_checked('_ct42_provider_lifecycle', ROOT.parent/'provider_lifecycle_v1/validate_provider_lifecycle.py', PROVIDER_PINS['validate_provider_lifecycle.py'])
c, common, need, Rejection, cap = p.c, p.common, p.need, p.Rejection, p.cap
OWNERS = dict(offering='BP02-Offering', selection='BP02-Selection')
ROLE_OWNER = dict(authorization='BP03-Authorization', offering='BP02-Offering', lifecycle='BP02-ProviderLifecycle',
 inventory='BP02-Offering', constraints='BP02-Selection', context='BP01-Context', reconciliation='BP04-Dispatch', admission='BP02-TestAdmission')
NO_GRANTS = {k:False for k in ('operation_authorized','work_dispatched','context_constructed','source_truncated',
 'usage_issued','credential_released','formal_admission','public_compatibility','qualification','platform_gate',
 'contract_issued','production_durability','deployment_approval','production_readiness','production_approval')}
FILTERS = ['profile','scope','role','representation','semantics','capacity','constraints']
PROVIDER_SCHEMAS = p.Schemas()

def same(a, b):
    if type(a) is not type(b): return False
    if type(a) is dict:
        return len(a) == len(b) and all(same(x, y) and same(a[x], b[y])
            for x, y in zip(sorted(a, key=repr), sorted(b, key=repr)))
    if type(a) in (list, tuple): return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def ordered(values): return sorted(values, key=common.canonical_json)
def command_digest(config, request): return c.digest([config, request])
def labels(value):
    # CT07's selected field is a list of labels; CT42's selected field is a nullable ref.
    # Validate reference/identifier leaves without importing that unrelated shape rule.
    if type(value) is dict:
        if set(value)=={'kind','id','revision','digest'}:
            common.identity_parts(['ct42.fixture',value['kind'],value['id'],value['revision']])
        for key,child in value.items():
            if key in ('role','id','idempotency','owner_id','epoch') and type(child) is str:
                common.identity_parts(['ct42.fixture',key,child])
            labels(child)
    elif type(value) is list:
        for child in value:labels(child)

def roles(action):
    if action == 'offer': return ['authorization','offering','lifecycle']
    if action in ('revoke','policy'): return ['authorization']
    return ['authorization','offering','lifecycle','inventory','constraints','context','reconciliation','admission']


def provider_event_cut(e):
    return c.digest([c.digest(e['request']), [c.digest(g) for g in e['guards']], p.module_cut(e['module'])])


def provider_size(proof):
    need(type(proof) is dict and set(proof) == {'config','history','receipt'}, 'provider-proof-shape')
    need(type(proof['history']) is list and 0 < len(proof['history']) <= 32, 'provider-proof-history')
    PROVIDER_SCHEMAS.check(proof['config'], 'config')
    total = len(common.canonical_json(proof['config'])) + len(common.canonical_json(proof['receipt']))
    for event in proof['history']:
        PROVIDER_SCHEMAS.check(event, 'envelope')
        total += len(common.canonical_json({k:v for k,v in event.items() if k != 'module'}))
        mod = event['module']
        if mod is not None:
            total += len(common.canonical_json(mod['config'])) + len(common.canonical_json(mod['receipt']))
            total += sum(len(common.canonical_json(x)) for x in mod['history'])
    need(total <= 8*1024*1024, 'provider-proof-size')
    return total


def proof_cut(e):
    providers = [c.digest([c.digest(x['config']), [provider_event_cut(y) for y in x['history']], c.digest(x['receipt'])]) for x in e['providers']]
    offering = e['offerings']
    cut = None if offering is None else c.digest([c.digest(offering['config']), [c.digest([c.digest(x['request']), [c.digest(g) for g in x['guards']], proof_cut(x)]) for x in offering['history']]])
    return c.digest([providers, cut])


def envelope_size(e, nested=False):
    need(type(e) is dict and set(e) == {'request','guards','providers','offerings'}, 'envelope-shape')
    need(type(e['providers']) is list and len(e['providers']) <= 8, 'provider-proof-count')
    total = len(common.canonical_json(dict(request=e['request'],guards=e['guards'])))
    total += sum(provider_size(x) for x in e['providers'])
    if e['offerings'] is not None:
        proof=e['offerings']
        need(not nested and type(proof) is dict and set(proof)=={'config','history'}, 'offering-proof-shape')
        need(type(proof['history']) is list and len(proof['history']) <= 32, 'offering-proof-history')
        total += len(common.canonical_json(proof['config']))
        total += sum(envelope_size(x, True) for x in proof['history'])
    need(total <= 16*1024*1024, 'envelope-size')
    return total

def contract_inputs():
    digests = {}
    for name in ('run.py', 'validate_offering_selection.py', 'schemas/offering_selection.schema.json', 'catalog.json'):
        path = ROOT / name
        need(not any(p.is_symlink() for p in (path, *path.parents)) and path.is_file(), 'contract-path')
        raw = path.read_bytes(); need(len(raw) <= 1024 * 1024, 'contract-size')
        digests[name] = hashlib.sha256(raw).hexdigest()
    return dict(blueprint_revision=launcher.REVISION,
        blueprint_digest='sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd',
        contract_revision='ct42-unissued-offering-selection-v1', contract_digest=c.digest(digests))


def authority(role, purpose):
    owner = 'BP02-FormalAdmission' if role == 'admission' and purpose == 'formal' else ROLE_OWNER[role]
    return dict(kind='input-authority', id=owner, revision='1', digest=c.digest(['ct42.protected-owner', owner]))


class Schemas:
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/offering_selection.schema.json')
        need(data.get('$id') == 'urn:veronica:ct42:unissued:offering-selection' and data.get('$schema') == common.DIALECT, 'schema-identity')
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
        if definition == 'envelope': envelope_size(value)
        else: common.json_value(value)
        def strict(x):
            need(type(x) is not float, 'integer-only')
            if type(x) is dict:
                for child in x.values(): strict(child)
            elif type(x) is list:
                for child in x: strict(child)
        strict(value)
        need(definition in self.validator.schema['$defs'], 'schema-definition')
        v = self.validator.evolve(schema={'$ref': self.validator.schema['$id'] + '#/$defs/' + definition})
        need(next(v.iter_errors(value), None) is None, 'schema')
        if definition == 'envelope': labels(dict(request=value['request'],guards=value['guards']))
        else: labels(value)


class SimulatedCrash(RuntimeError):
    def __init__(self, committed):
        self.committed = committed
        super().__init__('response lost' if committed else 'pre-commit failure')


class Model:
    def __init__(self, config, history=(), schemas=None):
        self.schemas=schemas or Schemas(); self.schemas.check(config,'config')
        need(config['inputs']==contract_inputs(), 'architecture-contract-inputs')
        lineage=c.reuse.Snapshot(config['lineage'], c.reuse.Schemas())
        lineage.scope(config['scope']); lineage.actor(config['actor'])
        need(config['scope']['kind']=='principal' and lineage.actor_scope(config['actor'])==config['scope'], 'actor-scope')
        need(config['capability']['lineage']==config['lineage'], 'capability-lineage')
        cap.Database(config['capability'], cap.Schemas())
        need(config['policy']['kind']=='offering-selection-governance' and config['clock']['kind']=='clock', 'config-kind')
        need(config['environment']['kind']==('test-environment' if config['purpose']=='restricted-test' else 'formal-environment'), 'environment-purpose')
        for field, kind in dict(fixture='test-fixture',purpose='test-purpose',cleanup_owner='cleanup-owner',reconciliation_owner='reconciliation-owner').items():
            need(config['test_context'][field]['kind']==kind,'test-context-kind')
        need(config['test_context']['limits']['resources']['kind']=='resource-limits','test-limits-kind')
        self.config=copy.deepcopy(config);self.config_digest=c.digest(config)
        self._records={};self._bindings={};self._history=[];self._replays={};self._input_cut=[]
        self._head=None;self._now=0;self._bytes=0
        self._guard_heads={};self._sources={};self._source_outcomes={};self._source_subjects={};self._guard_verdicts={}
        self._offering_revisions={};self._policy_revision=None;self._offerings={};self._offering_enabled={};self._policy=None;self._selection=None;self._last_selected=None;self._usable=False
        self._operation=None;self._provider_ids={};self._provider_histories={};self._offering_identity=None;self._offering_history=[]
        self._observations={};self._dispatch_heads={};self._dispatch_pending=set()
        for ref in c.walk_refs(config):self._bind(ref)
        need(type(history) in (list,tuple) and len(history)<=32,'history-limit')
        for e in history:
            size=len(self._history);self._execute(e);need(len(self._history)==size+1,'duplicate-history-command')

    def _view(self): return {k: v for k, v in self.__dict__.items() if k != 'schemas'}
    def _integrity(self): need(same(self._view(), Model(self.config, self._history, self.schemas)._view()), 'owned-state-integrity')
    def snapshot(self): self._integrity(); return copy.deepcopy(self._view())
    def history(self): self._integrity(); return copy.deepcopy(self._history)
    def resolve(self, ref, kind=None): self._integrity(); return copy.deepcopy(self._resolve(ref, kind))
    def _resolve(self, ref, kind=None):
        self.schemas.check(ref, 'ref'); row = self._records.get(c.key(ref))
        need(row is not None and same(row['ref'], ref) and (kind is None or ref['kind'] == kind), 'owned-reference')
        return row['payload']
    def _bind(self, ref):
        self.schemas.check(ref, 'ref'); old = self._bindings.get(c.key(ref))
        need(old is None or old == ref['digest'], 'reference-rebind'); self._bindings[c.key(ref)] = ref['digest']
    def _store(self, row):
        self.schemas.check(row, 'record'); ref = row['ref']
        need(same(row, c.record(ref['kind'], ref['id'], row['payload'], ref['revision'])), 'record-digest')
        for r in c.walk_refs(row): self._bind(r)
        old = self._records.get(c.key(ref)); need(old is None or same(old, row), 'record-conflict')
        self._records[c.key(ref)] = copy.deepcopy(row); need(len(self._records) <= 1024, 'fact-limit')
        return copy.deepcopy(ref)
    def _append(self, kind, body, q):
        return self._store(c.record(kind, c.digest(['ct42', self.config_digest, kind, q['idempotency']]), body))
    def _decision(self,q,outcome,**extra):
        return self._append('offering-decision' if self.config['domain']=='offering' else 'selection-decision',
            dict(issuer=OWNERS[self.config['domain']],action=q['action'],scope=q['scope'],purpose=q['purpose'],
                 request_digest=command_digest(self.config_digest,q),inputs=copy.deepcopy(self._input_cut),outcome=outcome,**extra),q)

    def source_subject(self,role,q):
        if role=='authorization': return dict(command=command_digest(self.config_digest,q))
        return dict(action=q['action'],data=q['data'],proof_cut=q['proof_cut'],actor=q['actor'],scope=q['scope'],
                    environment=q['environment'],purpose=q['purpose'],test_context=self.config['test_context'])

    def _guards(self, e):
        q = e['request']; required = roles(q['action']); by_role = {}; verdicts = {}
        for row in e['guards']:
            self.schemas.check(row['payload'], 'guard'); g = row['payload']; role = g['role']
            need(role in required and role not in by_role, 'guard-role-closure')
            a = authority(role, q['purpose'])
            need(g['authority'] == a and g['issuer'] == a['id'], 'guard-owner')
            need(g['config_digest'] == self.config_digest and g['command_digest'] == command_digest(self.config_digest, q) and g['purpose'] == q['purpose'], 'guard-binding')
            head = self._guard_heads.get(role)
            need(g['previous'] == head and row['ref']['kind'] == 'offering-selection-input'
                 and row['ref']['id'] == c.digest(['ct42.input', self.config_digest, role])
                 and int(row['ref']['revision']) == (int(head['revision']) + 1 if head else 1), 'guard-current-chain')
            source = g['source']; kind = ('minimum-test-admission' if q['purpose'] == 'restricted-test' else 'formal-admission') if role == 'admission' else 'selection-' + role + '-input'
            need(source['kind'] == kind and source['id'] == c.digest(['ct42.source', self.config_digest, role]), 'source-identity')
            need(g['observed_at'] < g['expires_at'], 'guard-validity')
            subject = self.source_subject(role, q); key = (role, c.key(source)); known = self._source_subjects.get(key)
            need(known is None or same(known, subject), 'source-subject-rebind'); self._source_subjects[key] = copy.deepcopy(subject)
            known = self._source_outcomes.get(c.key(source)); previous = self._sources.get(role)
            need(known is None or known == g['outcome'], 'source-equivocation')
            stale = previous is not None and int(source['revision']) < int(previous['revision'])
            verdicts[role] = 'unknown' if stale or not g['observed_at'] <= self._now < g['expires_at'] else g['outcome']
            self._store(row); self._guard_heads[role] = row['ref']; self._source_outcomes[c.key(source)] = g['outcome']
            if not stale: self._sources[role] = source
            by_role[role] = row
        for role in required:
            if role not in verdicts: verdicts[role] = 'unknown'
        if q['purpose'] == 'formal' and q['action'] not in ('revoke','policy'):
            verdicts['formal'] = 'unknown'
        self._guard_verdicts=copy.deepcopy(verdicts)
        return 'unresolved' if 'unknown' in verdicts.values() else 'denied' if 'refuse' in verdicts.values() else 'allowed'

    def _context(self, config):
        for field in ('actor','scope','environment','purpose','clock','epoch','test_context','lineage','capability'):
            need(same(config[field],self.config[field]), 'upstream-context')

    def _providers(self,e, consuming=False):
        result={}; keys=[]
        for proof in e['providers']:
            cfg=proof['config'];history=proof['history'];identity=c.digest(cfg); keys.append(identity)
            self._context(cfg)
            known=self._provider_ids.get(cfg['provider_id'])
            need(known in (None,identity),'provider-identity-drift')
            prior=self._provider_histories.get(identity,[])
            need(len(history)>=len(prior) and same(history[:len(prior)],prior),'provider-history-rollback')
            try: model=p.Model(cfg,history,PROVIDER_SCHEMAS)
            except p.Rejection as err: common.reject(err.layer,'provider-'+err.code)
            last=history[-1]['request']; expected=model._replays[last['idempotency']]['result']
            need(same(proof['receipt'],expected) and proof['receipt']['current']==model._head,'provider-current-receipt')
            need(model._now==e['request']['now'],'provider-current-time')
            if consuming:
                req=e['request']['data']['requirement']
                need(last['action']=='consume' and last['data']['operation']==req['operation']
                     and last['data']['payload_digest']==req['payload_digest'],'provider-operation-consumption')
            self._provider_ids[cfg['provider_id']]=identity;self._provider_histories[identity]=copy.deepcopy(history)
            need(model._configuration is not None,'provider-configuration-missing')
            key=c.key(model._configuration)
            need(key not in result,'duplicate-provider-configuration')
            result[key]=(model,model._resolve(expected['decision'])['outcome'])
        need(keys==sorted(keys) and len(set(keys))==len(keys),'provider-proof-order')
        return result

    def _observed(self, ref, body):
        self._bind(ref);key=c.key(ref);known=self._observations.get(key)
        need(known is None or same(known,body),'observation-rebind')
        self._observations[key]=copy.deepcopy(body)

    def _surface(self,surface):
        db=cap.Database(self.config['capability'],cap.Schemas())
        ns=cap.compound(db,surface);bound=cap.scope(db,ns['scope'])
        db.lineage.contraction(bound['value'],self.config['scope'])

    def _offering_body(self,row,providers):
        b=row['payload'];self.schemas.check(b,'offering')
        need(row['ref']['kind']==('model-offering' if b['role']=='model' else 'capability-offering'),'offering-kind')
        need(b['scope']==self.config['scope'],'offering-scope');self._surface(b['surface'])
        need(b['binding']['kind']=='provider-binding' and b['configuration']['kind']=='provider-configuration','offering-binding-kind')
        need(b['completion']['kind']=='completion-semantics','completion-kind')
        for field in ('input_representations','output_representations'):
            values=b[field];need(values and values==ordered(values) and len({c.key(x) for x in values})==len(values),'representation-set')
            need(all(x['kind']=='representation' for x in values),'representation-kind')
        if b['role']=='model':
            need(b['model'] is not None and b['tool'] is None,'model-role-fields');m=b['model']
            need(m['input_representations']==b['input_representations'] and m['output_representations']==b['output_representations'],'model-representations')
            for field,kind in dict(role='model-role',revision_observation='protected-model-revision').items():need(m[field]['kind']==kind,'model-reference-kind')
            need(m['capacity']['unit']['kind']=='capacity-unit' and m['capacity']['maximum']>0,'model-capacity')
            need(m['usage_dimensions']==ordered(m['usage_dimensions']) and len({c.key(x) for x in m['usage_dimensions']})==len(m['usage_dimensions']),'usage-dimension-set')
            need(all(x['kind']=='usage-dimension' for x in m['usage_dimensions']),'usage-dimension-kind')
            self._observed(m['revision_observation'],dict(binding=b['binding'],configuration=b['configuration'],model=m))
        elif b['role']=='tool':
            need(b['model'] is None and b['tool'] is not None,'tool-role-fields')
            need(b['tool']['operation_semantics']['kind']=='operation-semantics' and b['tool']['reconciliation']['kind']=='reconciliation-capability','tool-semantics')
        else:need(b['model'] is None and b['tool'] is None,'capability-role-fields')
        target=providers.get(c.key(b['configuration']))
        need(len(providers)<=1,'undeclared-provider-proof')
        if target is None:return False
        model,_=target; cfg=model._resolve(b['configuration'],'provider-configuration')
        need(cfg['binding']==b['binding'] and b['surface'] in cfg['profiles'],'offering-exact-configuration')
        return model._configured

    def _offer(self,e):
        q=e['request'];d=q['data'];result=self._guards(e)
        need(e['offerings'] is None,'unexpected-offering-proof')
        if q['action']=='revoke':
            need(not e['providers'],'unexpected-provider-proof')
            ref=d['offering'];key=c.slot(ref)
            need(self._offerings.get(key)==ref,'offering-predecessor')
            if result=='allowed':self._offering_enabled[key]=False
            return self._decision(q,'revoked' if result=='allowed' else result,offering=ref)
        row=d['offering'];key=c.slot(row['ref']);prev=self._offering_revisions.get(key)
        need(d['previous']==prev,'offering-predecessor')
        need(int(row['ref']['revision'])==(int(prev['revision'])+1 if prev else 1),'offering-revision')
        if not self._offering_body(row,self._providers(e)):result='unresolved'
        self._store(row);self._offering_revisions[key]=row['ref']
        need(len(self._offering_revisions)<=8,'offering-limit')
        if result=='allowed':self._offerings[key]=row['ref'];self._offering_enabled[key]=True
        return self._decision(q,'registered' if result=='allowed' else result,offering=row['ref'],previous=prev)

    def _set_policy(self,e):
        q=e['request'];d=q['data'];row=d['policy'];b=row['payload'];self.schemas.check(b,'policy_body')
        need(e['offerings'] is None and not e['providers'],'unexpected-policy-proof')
        need(row['ref']['kind']=='selection-policy' and row['ref']['id']==self.config['owner_id'],'policy-identity')
        need(d['previous']==self._policy_revision and int(row['ref']['revision'])==(int(self._policy_revision['revision'])+1 if self._policy_revision else 1),'policy-predecessor')
        need(b['scope']==self.config['scope'] and b['filters']==FILTERS,'policy-filter-closure')
        need(b['order'] and len({x['field'] for x in b['order']})==len(b['order']),'policy-order')
        need(b['cost_unit']['kind']=='cost-unit' and b['latency_unit']['kind']=='latency-unit','constraint-unit')
        need(b['fallback']==sorted(set(b['fallback'])),'fallback-set')
        result=self._guards(e);self._store(row);self._policy_revision=row['ref']
        if result=='allowed':self._policy=row['ref']
        return self._decision(q,'recorded' if result=='allowed' else result,policy=row['ref'])

    def _offering_catalog(self,e):
        proof=e['offerings']
        if proof is None:return None
        cfg=proof['config'];history=proof['history'];self.schemas.check(cfg,'config');self._context(cfg)
        need(cfg['domain']=='offering','offering-owner')
        identity=c.digest(cfg);need(self._offering_identity in (None,identity),'offering-identity-drift')
        need(len(history)>=len(self._offering_history) and same(history[:len(self._offering_history)],self._offering_history),'offering-history-rollback')
        model=Model(cfg,history,self.schemas)
        self._offering_identity=identity;self._offering_history=copy.deepcopy(history)
        return model

    def _requirement(self,r):
        self.schemas.check(r,'requirement');self._surface(r['surface'])
        need(r['scope']==self.config['scope'],'requirement-scope')
        for field,kind in dict(operation='provider-operation',source_cut='context-source-cut',input_representation='representation',output_representation='representation',completion='completion-semantics').items():
            need(r[field]['kind']==kind,'requirement-kind')
        need(r['usage_dimensions']==ordered(r['usage_dimensions']) and len({c.key(x) for x in r['usage_dimensions']})==len(r['usage_dimensions']),'requirement-usage')
        need(all(x['kind']=='usage-dimension' for x in r['usage_dimensions']),'usage-dimension-kind')
        if r['role']=='model':
            need(r['model_role'] is not None and r['model_role']['kind']=='model-role' and r['capacity_unit'] is not None and r['capacity_unit']['kind']=='capacity-unit','model-requirement')
            need(r['operation_semantics'] is None and r['reconciliation'] is None and r['effects']=='none','model-operation-fields')
        else:
            need(r['model_role'] is None and r['capacity_unit'] is None and r['capacity_required']==0 and not r['usage_dimensions'],'non-model-capacity')
            if r['role']=='tool':
                need(r['operation_semantics'] is not None and r['operation_semantics']['kind']=='operation-semantics' and r['reconciliation'] is not None and r['reconciliation']['kind']=='reconciliation-capability','tool-requirement')
            else:need(r['operation_semantics'] is None and r['reconciliation'] is None and r['effects']=='none','capability-operation-fields')
        op=dict(operation=r['operation'],payload_digest=r['payload_digest'])
        need(self._operation is None or same(self._operation,op),'semantic-operation-drift');self._operation=copy.deepcopy(op)

    def _matches(self,b,r):
        if any(b[k]!=r[k] for k in ('scope','surface','role','completion')):return False
        if r['input_representation'] not in b['input_representations'] or r['output_representation'] not in b['output_representations']:return False
        if r['role']=='model':
            m=b['model']
            return (m['role']==r['model_role'] and m['capacity']['unit']==r['capacity_unit'] and m['capacity']['maximum']>=r['capacity_required']
                    and all(x in m['usage_dimensions'] for x in r['usage_dimensions']))
        if r['role']=='tool':return same(b['tool'],{k:r[k] for k in ('operation_semantics','effects','reconciliation')})
        return True

    def _dispatch(self,d,q,policy):
        observation=d['dispatch']
        if self._last_selected is None:
            need(d['reason']=='initial' and observation is None,'initial-selection-boundary');return True
        need(d['reason'] in ('reselection','fallback'),'reselection-reason')
        if observation is None:return False
        need(observation['observation']['kind']=='dispatch-reconciliation-observation','dispatch-observation-kind')
        need(observation['selection']==self._last_selected and all(observation[k]==d['requirement'][k] for k in ('operation','payload_digest')),'dispatch-operation-boundary')
        self._observed(observation['observation'],observation)
        need(observation['observed_at']<observation['expires_at'],'dispatch-validity')
        key=c.key(self._last_selected);head=self._dispatch_heads.get(key)
        if observation['observation']!=head:
            need(observation['previous']==head,'dispatch-observation-predecessor')
            self._dispatch_heads[key]=copy.deepcopy(observation['observation'])
        fresh=observation['observed_at']<=q['now']<observation['expires_at']
        state=observation['state'];reconciliation=observation['reconciliation']
        if state.startswith('reconciled-'):
            need(reconciliation is not None and reconciliation['kind']=='dispatch-reconciliation-record','reconciliation-reference')
            self._observed(reconciliation,dict(selection=self._last_selected,operation=observation['operation'],
                payload_digest=observation['payload_digest'],state=state,previous=observation['previous']))
            if fresh and self._guard_verdicts.get('reconciliation')=='permit':self._dispatch_pending.discard(key)
        else:need(reconciliation is None,'unexpected-reconciliation-reference')
        if state=='possibly-dispatched':self._dispatch_pending.add(key)
        return (fresh and key not in self._dispatch_pending
                and state!='possibly-dispatched' and state in policy['fallback'])

    def _select(self,e):
        q=e['request'];d=q['data'];r=d['requirement'];self._requirement(r)
        need(self._policy is not None and d['policy']==self._policy,'selection-policy-current')
        need(d['previous_selection']==self._last_selected,'selection-predecessor')
        policy=self._resolve(self._policy,'selection-policy');result=self._guards(e)
        catalog=self._offering_catalog(e);providers=self._providers(e,True)
        if catalog is None:result='unresolved'
        else:need([x['offering'] for x in d['candidates']]==ordered(list(catalog._offerings.values())),'candidate-universe')
        eligible=[];evaluations=[];used=set()
        for candidate in d['candidates']:
            measurement=candidate['measurement'];ref=candidate['offering']
            need(measurement['observation']['kind']=='selection-constraint-observation','measurement-kind')
            self._observed(measurement['observation'],dict(offering=ref,measurement=measurement))
            need(measurement['observed_at']<measurement['expires_at'],'measurement-validity')
            complete=(measurement['cost'] is not None and measurement['latency'] is not None
                      and measurement['observed_at']<=q['now']<measurement['expires_at'])
            need(measurement['cost_unit']==policy['cost_unit'] and measurement['latency_unit']==policy['latency_unit'],'measurement-unit')
            if not complete:result='unresolved'
            if catalog is None:continue
            b=catalog._resolve(ref);key=c.key(b['configuration']);target=providers.get(key)
            active=catalog._offering_enabled[c.slot(ref)]
            lifecycle=None
            if target is None:
                if active:result='unresolved'
                active=False
            else:
                used.add(key);model,outcome=target;cfg=model._resolve(b['configuration'],'provider-configuration')
                need(cfg['binding']==b['binding'] and b['surface'] in cfg['profiles'],'candidate-configuration')
                lifecycle=dict(configuration=model._configuration,configuration_decision=model._configuration_head,
                               activation=model._activation,consumption=model._replays[model._history[-1]['request']['idempotency']]['result']['decision'])
                if outcome=='unresolved':result='unresolved'
                active=active and outcome=='eligible'
            match=complete and active and self._matches(b,r) and measurement['cost']<=policy['max_cost'] and measurement['latency']<=policy['max_latency']
            evaluations.append(dict(offering=ref,eligible=bool(match),lifecycle=lifecycle))
            if match:eligible.append(candidate)
        if catalog is not None:need(used==set(providers),'undeclared-provider-proof')
        if not self._dispatch(d,q,policy):result='unresolved'
        def order_key(x):
            values={'cost':x['measurement']['cost'],'latency':x['measurement']['latency'],'preference':x['preference']}
            return tuple(values[rule['field']]*(1 if rule['direction']=='ascending' else -1) for rule in policy['order'])+(common.canonical_json(x['offering']),)
        eligible.sort(key=order_key)
        if result=='denied':eligible=[]
        outcome='unresolved' if result=='unresolved' else 'selected' if eligible else 'no-match'
        chosen=eligible[0]['offering'] if outcome=='selected' else None
        decision=self._decision(q,outcome,data=copy.deepcopy(d),eligible=[x['offering'] for x in eligible],
            evaluations=evaluations,governance=result,
            reason='incomplete-input' if result=='unresolved' else 'current-input-refusal' if result=='denied' else 'ordered-candidate' if chosen else 'complete-empty',
            selected=chosen,binding=catalog._resolve(chosen)['binding'] if chosen else None,previous=self._selection)
        self._selection=decision
        if outcome=='selected':self._last_selected=decision
        return decision

    def _execute(self,envelope):
        self.schemas.check(envelope,'envelope');q=envelope['request'];action=q['action'];self.schemas.check(q['data'],action)
        need(q['issuer']==OWNERS[self.config['domain']] and (action in ('offer','revoke'))==(self.config['domain']=='offering'),'owner-boundary')
        for row in envelope['guards']:self.schemas.check(row['payload'],'guard')
        need(same(q['inputs'],ordered([dict(role=row['payload']['role'],source=row['payload']['source']) for row in envelope['guards']])),'request-input-cut')
        need(q['proof_cut']==proof_cut(envelope),'proof-cut-binding')
        replay=self._replays.get(q['idempotency'])
        if replay is not None:
            need(same(envelope,replay['envelope']),'idempotency-payload-conflict');return copy.deepcopy(replay['result'])
        size=envelope_size(envelope);need(len(self._history)<32 and self._bytes+size<=32*1024*1024,'history-limit')
        self._input_cut=ordered([x['ref'] for x in envelope['guards']])
        for key in ('actor','scope','environment','purpose','policy','clock','epoch'):need(same(q[key],self.config[key]),'request-binding')
        need(q['expected']==self._head,'expected-current');need(q['now']>=self._now,'clock-rollback');self._now=q['now']
        for ref in c.walk_refs(q):self._bind(ref)
        if action in ('offer','revoke'):output=self._offer(envelope)
        elif action=='policy':output=self._set_policy(envelope)
        else:output=self._select(envelope)
        publication=self._append('offering-selection-publication-intent',dict(issuer=OWNERS[self.config['domain']],decision=output,request_digest=command_digest(self.config_digest,q),delivery='untransported'),q)
        self._head=self._append('offering-selection-command',dict(config=self.config_digest,previous=self._head,request=q,inputs=copy.deepcopy(self._input_cut),decision=output,publication=publication),q)
        result=dict(current=self._head,decision=output,publication=publication,**NO_GRANTS)
        self._bytes+=size;self._history.append(copy.deepcopy(envelope));self._replays[q['idempotency']]=dict(envelope=copy.deepcopy(envelope),result=copy.deepcopy(result))
        return copy.deepcopy(result)

    def apply(self,envelope,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook');self._integrity()
        staged=copy.deepcopy(self);result=staged._execute(envelope)
        if fail_at=='before_commit':raise SimulatedCrash(False)
        self.__dict__=staged.__dict__
        if fail_at=='after_commit':raise SimulatedCrash(True)
        return result

    def status(self):
        self._integrity()
        return copy.deepcopy(dict(offerings=self._offerings,enabled=self._offering_enabled,policy=self._policy,
            selection=self._selection,last_selected=self._last_selected,now=self._now,**NO_GRANTS))


SOURCE_SPEC = (('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83', '## Scope and authority', '## Module content and installation'), ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83', '## Offerings and deterministic selection', '## Generic capability semantic completion'), ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83', '## Restricted test admission, qualification and formal governance', None), ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', 'e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d', '## Capability Port/Profile identity', '## Artifact identity lineage lifecycle and eligibility'), ('02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md', '1893343d58601fdc66a100dc3d8beb964d259060938837bf49e5b9bbd9f20d26', '## Context Engineering', '## Workspace and results'), ('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '### Common canonical rules', '## Contract stability boundary'), ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md', '138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25', '## Logical context and fact authority matrix', '## Kernel Admission Matrix'), ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '## Scope and authority', '## Commercial source facts and verified projections'), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Immutable append and versioned-current discipline', '## Publication and incoming application'), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Dispatch knowledge and external side effects', '## Resource lifecycle, Lease, fencing, and time'), ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP02R3-002-R1 -->', '<!-- ADR-CANONICAL-END:ADR-BP02R3-002-R1 -->'))

def check_source():
    catalog = common.read_json(ROOT / 'catalog.json')
    need(catalog['revision'] == launcher.REVISION and len(catalog['sources']) == len(SOURCE_SPEC), 'catalog-revision')
    for row, (name, sha, start, end) in zip(catalog['sources'], SOURCE_SPEC):
        content = start + launcher.checked(launcher.BLUEPRINT / name, sha).decode().split(start, 1)[1]
        if end: content = content.split(end, 1)[0]
        need(row == dict(member=name, sha256=sha, start=start, end=end, content=content), 'source-projection-drift')


if __name__ == '__main__':
    import sys
    parser = argparse.ArgumentParser(); parser.add_argument('--self-test', action='store_true', required=True); parser.parse_args()
    check_source(); sys.path.insert(0, str(ROOT / 'tests')); from test_offering_selection_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
