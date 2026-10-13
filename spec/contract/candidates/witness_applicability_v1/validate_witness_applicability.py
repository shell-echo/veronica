#!/usr/bin/env python3
"""CT46 finite Witness design and applicability oracle; no execution or passing result."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
c = launcher.load_checked('_ct46_records', ROOT.parent/'context_v1/validate_context.py',
    '62d09c7d2d069e0465e505e9462b8e0c1786ed335c6b7daa306e0024cd4bdaf0')
common, need, Rejection = c.common, c.need, c.Rejection
LINEAGE_PINS = {'context':'74feb7df72c9a0d03486a866f21a63a8dd5125a69984202358179ee98a75eea8',
    'scope':'a50d7817609bcab0007b4a22e7340c8d5cb25c73c004d5b32f85ea596cae4ca3',
    'actor':'68874e8ee6d6b2f1dc2c9998668afa866fc655feb0551a419379b7c6e88fde7a',
    'fixture':'65723bdb221b017e683fbaca1c58edcf39bc0d3f1232abb10460ea68873715fa'}
for name, sha in LINEAGE_PINS.items(): launcher.checked(ROOT.parent/'lineage_v1/schemas'/(name+'.schema.json'),sha)
OWNERS = dict(scenario='BP05-WitnessScenario', applicability='BP05-WitnessApplicability')
ROLE_OWNER = dict(authorization='BP03-Authorization', source_current=OWNERS['scenario'],
    design=OWNERS['scenario'], environment='BP05-AssessmentEnvironment',
    observation='BP03-Authorization', handling='BP03-DataHandling',
    subject='BP05-KernelBaseline', targets='BP02-CapabilityGovernance')
NO_GRANTS = {k:False for k in ('operation_authorized','witness_execution','witness_passed',
    'independent_implementation','protocol_support','qualification','kernel_portability',
    'platform_gate','kernel_freeze','contract_issued','deployment_approval','production_readiness')}
SCOPE_CASES = (('Tenant-shared MCP','MCP','tenant'),('Principal-private MCP','MCP','principal'),
    ('Tenant-shared Skill','Skill','tenant'),('Principal-private Skill','Skill','principal'))


def same(a,b):
    if type(a) is not type(b): return False
    if type(a) is dict: return set(a)==set(b) and all(same(a[k],b[k]) for k in a)
    if type(a) in (list,tuple): return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return a==b

def ordered(values): return sorted(values,key=common.canonical_json)
def command_digest(config,request): return c.digest([config,request])
def roles(action):
    if action=='revoke': return ['authorization']
    base=['authorization','source_current','design','environment','observation','handling']
    return base+(['subject','targets'] if action in ('evaluate','consume') else [])
def authority(role):
    owner=ROLE_OWNER[role]
    return dict(kind='input-authority',id=owner,revision='1',digest=c.digest(['ct46.protected-owner',owner]))
def target_baseline():
    return dict(blueprint_revision=launcher.REVISION,
        blueprint_digest='sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd',
        member='09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md',section='Explicit initial public-target baseline',members=[])
def contract_inputs():
    hashes={}
    for name in ('run.py','validate_witness_applicability.py','schemas/witness_applicability.schema.json','catalog.json'):
        path=ROOT/name
        need(not any(x.is_symlink() for x in (path,*path.parents)) and path.is_file(),'contract-path')
        raw=path.read_bytes(); need(len(raw)<=1024*1024,'contract-size'); hashes[name]=hashlib.sha256(raw).hexdigest()
    return dict(blueprint_revision=launcher.REVISION,blueprint_digest=target_baseline()['blueprint_digest'],
        adr='ADR-BP05-001-R1',adr_digest='sha256:b71baec5c32611f0cbbbc0f73415ef9e20593a2052ca707c64c76339c5cc9636',
        contract_revision='ct46-unissued-witness-applicability-v1',contract_digest=c.digest(hashes))
def proof_cut(proof):
    if proof is None: return c.digest(None)
    return c.digest([c.digest(proof['config']),[c.digest(x) for x in proof['history']],proof['receipt']])
def bounded(e):
    need(type(e) is dict and set(e)=={'request','guards','scenario'},'envelope-shape')
    total=0
    def charge(x):
        nonlocal total
        common.json_value(x); total+=len(common.canonical_json(x))
    charge(e['request']); charge(e['guards'])
    if e['scenario'] is not None:
        proof=e['scenario']; need(type(proof) is dict and set(proof)=={'config','history','receipt'},'scenario-proof-shape')
        need(type(proof['history']) is list and 1<=len(proof['history'])<=16,'scenario-proof-limit')
        charge(proof['config']); charge(proof['receipt'])
        for row in proof['history']: charge(row)
    need(total<=2*1024*1024,'envelope-size'); return total


SOURCE_SPEC = (
    ('10_KERNEL_WITNESS_AND_EVALUATION.md','29af5e73c5b7c2cba866aa4f069414090c08e5eef353954e3e65bcedf3a3b803','## Authority and scope','## Post-freeze scenario and product Evaluation'),
    ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md','2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83','## Explicit initial public-target baseline','## Required architecture consistency cases'),
    ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md','138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25','## Kernel v1 WitnessScenarioRevision boundary','## Technology Feasibility Track interface'),
    ('DECISIONS.md','e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7','<!-- ADR-CANONICAL-START:ADR-BP05-001-R1 -->','<!-- ADR-CANONICAL-END:ADR-BP05-001-R1 -->'))

def check_source():
    catalog=common.read_json(ROOT/'catalog.json')
    need(set(catalog)=={'revision','sources'} and catalog['revision']==launcher.REVISION
         and len(catalog['sources'])==len(SOURCE_SPEC),'catalog-revision')
    for row,(name,sha,start,end) in zip(catalog['sources'],SOURCE_SPEC):
        raw=launcher.checked(launcher.BLUEPRINT/name,sha).decode()
        need(raw.count(start)==1 and (end is None or raw.count(end)==1),'source-section')
        content=start+raw.split(start,1)[1]
        if end: content=content.split(end,1)[0]
        need(row==dict(member=name,sha256=sha,start=start,end=end,content=content),'source-projection-drift')
    return catalog

def obligations():
    catalog=check_source(); content=catalog['sources'][0]['content']
    rows=[line.strip('|').split('|') for line in content.splitlines() if line.startswith('| ')][1:]
    need(len(rows)==11 and all(len(row)==4 for row in rows),'coverage-source-table')
    values=[]
    for cells in rows:
        title,owner,positive,negative=[x.strip() for x in cells]
        values.append(dict(title=title,owner=owner,positive=positive,negative=negative))
    for title,family,sharing in SCOPE_CASES:
        values.append(dict(title=title,owner='03/09 Capability governance, 04 scope authorization, BP05 Witness',
            source='Tenant-shared MCP, Principal-private MCP, Tenant-shared Skill and Principal-private Skill',
            family=family,sharing=sharing))
    result=[]
    for value in values:
        row=c.record('witness-obligation',c.digest([launcher.REVISION,value['title']]),value)
        owner=c.record('source-owner-declaration',row['ref']['id'],dict(obligation=row['ref'],declaration=value['owner']))
        rule=c.record('witness-applicability-rule',row['ref']['id'],dict(obligation=row['ref'],subject_class='kernel',classification='required',accepted_blueprint=launcher.REVISION))
        result.append(dict(obligation=row['ref'],owner=owner['ref'],rule=rule['ref'],title=value['title']))
    return result
class Schemas:
    def __init__(self):
        data=common.read_json(ROOT/'schemas/witness_applicability.schema.json')
        need(data.get('$id')=='urn:veronica:ct46:unissued:witness-applicability' and data.get('$schema')==common.DIALECT,'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format','$dynamicRef','$dynamicAnchor')),'schema-feature')
                if '$ref' in x: need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'],'schema-reference')
                for child in x.values(): inspect(child)
            elif type(x) is list:
                for child in x: inspect(child)
        inspect(data); c.Draft202012Validator.check_schema(data)
        registry=c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'],c.Resource.from_contents(data))
        self.validator=c.Draft202012Validator(data,registry=registry)
    def check(self,value,definition):
        if definition=='envelope': bounded(value)
        else: common.json_value(value)
        def strict(x):
            need(type(x) is not float,'integer-only')
            if type(x) is dict:
                if set(x)=={'kind','id','revision','digest'}: common.identity_parts(['ct46.ref',x['kind'],x['id'],x['revision']])
                for k,v in x.items():
                    if k in ('id','owner_id','epoch','idempotency') and type(v) is str:
                        common.identity_parts(['ct46.label',k,v]); need(v not in ('*','latest','current'),'implicit-identity')
                    strict(v)
            elif type(x) is list:
                for v in x: strict(v)
        strict(value); need(definition in self.validator.schema['$defs'],'schema-definition')
        validator=self.validator.evolve(schema={'$ref':self.validator.schema['$id']+'#/$defs/'+definition})
        need(next(validator.iter_errors(value),None) is None,'schema')


class SimulatedCrash(RuntimeError):
    def __init__(self,committed): self.committed=committed; super().__init__('response lost' if committed else 'pre-commit failure')


class Model:
    def __init__(self,config,history=(),schemas=None):
        self.schemas=schemas or Schemas(); self.schemas.check(config,'config')
        need(same(config['inputs'],contract_inputs()),'architecture-contract-inputs')
        lineage=c.reuse.Snapshot(config['lineage'],c.reuse.Schemas()); lineage.scope(config['scope']); lineage.actor(config['actor'])
        need(config['scope']['kind']=='principal' and same(lineage.actor_scope(config['actor']),config['scope']),'actor-scope')
        need(config['policy']['kind']=='witness-design-policy' and config['clock']['kind']=='clock','config-kind')
        self.config=copy.deepcopy(config); self.config_digest=c.digest(config)
        self._records={}; self._bindings={}; self._history=[]; self._replays={}; self._head=None; self._now=0; self._bytes=0
        self._guard_heads={}; self._sources={}; self._source_outcomes={}; self._source_subjects={}; self._input_cut=[]
        self._scenario=None; self._mapping=None; self._revoked=[]; self._current_inputs={}
        self._scenario_identity=None; self._scenario_history=[]
        self._obligations=obligations()
        # The accepted catalog is already an immutable source, even before a
        # request first names its rule. Never journal a forged Digest for it.
        for r in c.walk_refs(self._obligations): self._bind(r)
        for r in c.walk_refs(config): self._bind(r)
        need(type(history) in (list,tuple) and len(history)<=16,'history-limit')
        for e in history:
            before=len(self._history); self._execute(e); need(len(self._history)==before+1,'duplicate-history-command')
    def _view(self): return {k:v for k,v in self.__dict__.items() if k!='schemas'}
    def _integrity(self): need(same(self._view(),Model(self.config,self._history,self.schemas)._view()),'owned-state-integrity')
    def history(self): self._integrity(); return copy.deepcopy(self._history)
    def snapshot(self): self._integrity(); return copy.deepcopy(self._view())
    def resolve(self,r,kind=None): self._integrity(); return copy.deepcopy(self._resolve(r,kind))
    def _resolve(self,r,kind=None):
        self.schemas.check(r,'ref'); row=self._records.get(c.key(r))
        need(row is not None and same(row['ref'],r) and (kind is None or r['kind']==kind),'owned-reference'); return row['payload']
    def _bind(self,r):
        self.schemas.check(r,'ref'); old=self._bindings.get(c.key(r))
        need(old is None or old==r['digest'],'reference-rebind'); self._bindings[c.key(r)]=r['digest']
    def _check_known(self,value):
        # Merely mentioning an unknown reference in a request/audit is not an
        # authoritative assertion of its Digest. Existing facts remain immutable.
        for r in c.walk_refs(value):
            self.schemas.check(r,'ref'); known=self._bindings.get(c.key(r))
            need(known is None or known==r['digest'],'reference-rebind')
    def _store(self,row,bind_payload=True):
        self.schemas.check(row,'record'); r=row['ref']
        need(same(row,c.record(r['kind'],r['id'],row['payload'],r['revision'])),'record-digest')
        self._bind(r)
        if bind_payload:
            for x in c.walk_refs(row['payload']): self._bind(x)
        old=self._records.get(c.key(r)); need(old is None or same(old,row),'record-conflict')
        self._records[c.key(r)]=copy.deepcopy(row); need(len(self._records)<=512,'fact-limit'); return copy.deepcopy(r)
    def _append(self,kind,body,q):
        return self._store(c.record(kind,c.digest(['ct46',self.config_digest,kind,q['idempotency']]),body),bind_payload=False)
    def source_subject(self,role,q):
        if role=='authorization': return dict(command=command_digest(self.config_digest,q))
        return dict(action=q['action'],data=q['data'],proof_cut=q['proof_cut'],actor=q['actor'],scope=q['scope'],purpose=q['purpose'])
    def _guards(self,e):
        q=e['request']; required=roles(q['action']); verdicts={}
        for row in e['guards']:
            g=row['payload']; self.schemas.check(g,'guard'); role=g['role']
            need(role in required and role not in verdicts,'guard-role-closure'); auth=authority(role)
            need(g['authority']==auth and g['issuer']==auth['id'],'guard-owner')
            need(g['config_digest']==self.config_digest and g['command_digest']==command_digest(self.config_digest,q)
                 and g['purpose']=='witness-design','guard-binding')
            head=self._guard_heads.get(role)
            need(g['previous']==head and row['ref']['kind']=='witness-design-input'
                 and row['ref']['id']==c.digest(['ct46.input',self.config_digest,role])
                 and int(row['ref']['revision'])==(int(head['revision'])+1 if head else 1),'guard-current-chain')
            source=g['source']; need(source['kind']=='witness-'+role+'-input'
                 and source['id']==c.digest(['ct46.source',self.config_digest,role]),'source-identity')
            need(g['observed_at']<g['expires_at'],'guard-validity'); key=(role,c.key(source)); subject=self.source_subject(role,q)
            known=self._source_subjects.get(key); need(known is None or same(known,subject),'source-subject-rebind')
            self._source_subjects[key]=copy.deepcopy(subject)
            known=self._source_outcomes.get(c.key(source)); need(known is None or known==g['outcome'],'source-equivocation')
            prior=self._sources.get(role); stale=prior is not None and int(source['revision'])<int(prior['revision'])
            verdicts[role]='unknown' if stale or not g['observed_at']<=self._now<g['expires_at'] else g['outcome']
            self._store(row); self._guard_heads[role]=row['ref']; self._source_outcomes[c.key(source)]=g['outcome']
            if not stale: self._sources[role]=source
        for role in required: verdicts.setdefault(role,'unknown')
        return verdicts
    def _current(self,value):
        cut={}
        for r in c.walk_refs(value):
            key=c.slot(r); need(key not in cut or same(cut[key],r),'multiply-current-input'); cut[key]=r
        for key,r in cut.items():
            old=self._current_inputs.get(key)
            if old is not None and int(r['revision'])<int(old['revision']): return False
        self._current_inputs.update(copy.deepcopy(cut))
        return True
    def _kind(self,r,kind): need(r['kind']==kind,'reference-kind-'+kind)
    def _validate_scenario(self,row):
        p=row['payload']; self.schemas.check(p,'scenario'); r=row['ref']; self._kind(r,'witness-scenario')
        need(same(row,c.record(r['kind'],r['id'],p,r['revision'])),'record-digest')
        need(r['id']==self.config['owner_id'] and r['id']!=p['fixture']['id'],'scenario-fixture-identity')
        need(same(p['inputs'],self.config['inputs']),'scenario-inputs')
        need(p['valid_from']<p['expires_at'],'scenario-validity')
        kinds=dict(purpose='witness-purpose',fixture='witness-fixture',environment='environment-revision',
            ordering='ordering-definition',evaluator='evaluator-definition')
        for name,kind in kinds.items(): self._kind(p[name],kind)
        for name,r in p['high_level'].items(): self._kind(r,'witness-'+name.replace('_','-')+'-input')
        for name,r in p['limits'].items():
            if name!='max_steps': self._kind(r,'witness-'+name+'-limit')
        for name,r in p['cleanup'].items(): self._kind(r,'cleanup-'+name)
        for name,kind in (('sources','fixture-source'),('setup','setup-step'),('stops','stopping-rule')):
            refs=p[name]; need(len({c.slot(x) for x in refs})==len(refs),'duplicate-'+name)
            for x in refs: self._kind(x,kind)
        sample=p['sampling']; need(len(sample['seeds'])==sample['repetitions'],'sampling-count')
        self._kind(sample['fault_schedule'],'fault-schedule')
        lineage=c.reuse.Snapshot(self.config['lineage'],c.reuse.Schemas())
        for scope in p['subject_scopes']:
            lineage.scope(scope); need(scope['kind']=='principal','subject-scope-kind')
        a,b=p['subject_scopes']; need(a['business_application']!=b['business_application'],'two-product-lineages')
        need(a==self.config['scope'],'fixture-primary-scope')
        branch_ids=set(); observation_kinds=set()
        for i,(coverage,obligation) in enumerate(zip(p['coverage'],self._obligations)):
            need(coverage['obligation']==obligation['obligation'] and coverage['owner']==obligation['owner'],'coverage-owner-order')
            modes=set()
            for branch in coverage['branches']:
                self._kind(branch['ref'],'witness-branch'); self._kind(branch['expected'],'owner-outcome-definition')
                identity=branch['ref']['id']; need(identity not in branch_ids and identity not in (row['ref']['id'],p['fixture']['id']),'branch-identity'); branch_ids.add(identity)
                mode=branch['mode']; modes.add(mode)
                unresolved=branch['allowed_unresolved']
                need(len({c.slot(x) for x in unresolved})==len(unresolved),'duplicate-unresolved-outcome')
                for outcome in unresolved: self._kind(outcome,'owner-unresolved-outcome')
                if mode in ('negative','fault'):
                    need(branch['absence'] is not None,'absence-observation-required'); self._kind(branch['absence'],'absence-of-unauthorized-effects')
                else: need(branch['absence'] is None,'positive-absence-shape')
                seen=set(); kinds=set()
                for observation in branch['observations']:
                    self._kind(observation['interface'],'observation-interface'); self._kind(observation['source'],'owner-observation-source')
                    key=c.digest(observation); need(key not in seen,'duplicate-observation'); seen.add(key)
                    kinds.add(observation['source_kind']); observation_kinds.add(observation['source_kind'])
                need('authoritative' in kinds,'authoritative-observation-required')
            need({'positive','negative'}<=modes,'positive-negative-branches')
            if i==4: need('fault' in modes,'durable-fault-branch')
            if i==9: need(any(o['source_kind']=='telemetry' for branch in coverage['branches'] for o in branch['observations']),'operability-telemetry')
        need({'authoritative','recording','telemetry'}<=observation_kinds,'information-layer-separation')
        for case,(title,family,sharing),obligation in zip(p['scope_cases'],SCOPE_CASES,self._obligations[11:]):
            need(case['obligation']==obligation['obligation'] and case['family']==family and case['sharing']==sharing,'scope-case-order')
            self._kind(case['integration'],'synthetic-normalized-integration')
            for field in ('owner_scope','peer_scope','foreign_scope'): lineage.scope(case[field])
            tenant={k:v for k,v in a.items() if k!='principal'}; tenant['kind']='tenant'
            need(case['owner_scope']==(tenant if sharing=='tenant' else a),'scope-case-owner')
            peer=case['peer_scope']; need(peer['kind']=='principal' and peer!=a
                and all(peer[k]==a[k] for k in ('business_application','client_application','tenant')),'same-tenant-peer')
            need(case['foreign_scope']==b,'foreign-product-case')
        return p
    def _active(self,scenario,environment):
        if scenario!=self._scenario or scenario is None or scenario in self._revoked: return False
        p=self._resolve(scenario,'witness-scenario')
        return p['environment']==environment and p['valid_from']<=self._now<p['expires_at']
    def _scenario_action(self,e,verdicts):
        q=e['request']; d=q['data']; action=q['action']; permitted=all(x=='permit' for x in verdicts.values())
        scenario=d['scenario']['ref'] if action=='publish' else d['scenario']; usable=False
        if action=='publish':
            need(d['previous']==self._scenario,'scenario-predecessor'); row=d['scenario']; p=self._validate_scenario(row)
            need(int(scenario['revision'])==(int(self._scenario['revision'])+1 if self._scenario else 1),'scenario-revision')
            ready=permitted and p['valid_from']<=self._now<p['expires_at']
            if ready and self._current(p):
                self._scenario=self._store(row); usable=True
        elif action=='revoke':
            self._kind(d['reason'],'revocation-reason'); need(scenario==self._scenario,'revoke-current')
            if permitted and scenario not in self._revoked: self._revoked.append(copy.deepcopy(scenario))
        else:
            self._kind(d['environment'],'environment-revision')
            usable=permitted and self._active(scenario,d['environment'])
        return dict(scenario=scenario,environment=(d['scenario']['payload']['environment'] if action=='publish' else d.get('environment')),
            usable=usable,revoked=scenario in self._revoked,verdicts=verdicts)
    def _scenario_proof(self,proof,assessment):
        if proof is None: return False
        cfg=proof['config']; history=proof['history']; identity=c.digest(cfg)
        need(cfg['authority']=='scenario','scenario-writer')
        need(self._scenario_identity in (None,identity),'scenario-owner-drift')
        need(len(history)>=len(self._scenario_history) and same(history[:len(self._scenario_history)],self._scenario_history),'scenario-history-rollback')
        need(all(same(cfg[k],self.config[k]) for k in ('actor','scope','lineage','clock','epoch','inputs')),'scenario-context')
        model=Model(cfg,history,self.schemas)
        last=history[-1]['request']; need(last['action']=='consume_scenario','fresh-scenario-consumption')
        result=model._replays[last['idempotency']]['result']; need(proof['receipt']==result['decision'],'scenario-receipt')
        receipt=model._resolve(proof['receipt'],'witness-design-decision')
        # Merge only replay-verified facts, never raw rejected request references.
        for (kind,reference_id,revision),digest in model._bindings.items():
            self._bind(dict(kind=kind,id=reference_id,revision=revision,digest=digest))
        self._scenario_identity=identity; self._scenario_history=copy.deepcopy(history)
        return (model._now==self._now and receipt['usable'] and receipt['scenario']==assessment['scenario']
                and receipt['environment']==assessment['environment'])
    def _applicability_action(self,e,verdicts):
        q=e['request']; d=q['data']; a=d['assessment']
        self._kind(a['scenario'],'witness-scenario')
        if a['subject'] is not None: self._kind(a['subject'],'kernel-baseline')
        if a['environment'] is not None: self._kind(a['environment'],'environment-revision')
        scenario_current=self._scenario_proof(e['scenario'],a)
        if q['action']=='consume':
            need(d['mapping']==self._mapping,'mapping-current')
            old=self._resolve(d['mapping'],'witness-applicability')
            need(same(old['assessment'],a),'mapping-assessment-binding')
        else: need(d['previous']==self._mapping,'mapping-predecessor')
        rules={}; positions=[]
        refs={c.key(x['obligation']):i for i,x in enumerate(self._obligations)}
        for binding in a['rules']:
            key=c.key(binding['obligation']); need(key in refs and binding['obligation']==self._obligations[refs[key]]['obligation'],'unknown-obligation')
            need(key not in rules,'duplicate-rule-binding'); rules[key]=binding['rule']; positions.append(refs[key])
        need(positions==sorted(positions),'rule-order')
        targets=same(a['targets'],target_baseline()) and verdicts['targets']=='permit'
        ready=(scenario_current and a['subject'] is not None and a['environment'] is not None
               and targets and all(v=='permit' for v in verdicts.values()))
        # Unverified observations remain in the journal without acquiring current
        # authority or reserving the referenced subject's identity.
        verified={k:a[k] for k in ('scenario','subject','environment')}
        if ready:
            ready=self._current(verified)
            if ready:
                for r in c.walk_refs(verified): self._bind(r)
        entries=[]
        for obligation in self._obligations:
            exact=rules.get(c.key(obligation['obligation']))==obligation['rule']
            entries.append(dict(obligation=obligation['obligation'],owner=obligation['owner'],rule=obligation['rule'] if exact else None,
                classification='required' if ready and exact else 'unresolved',reason='accepted-mandatory-kernel-rule' if ready and exact else 'missing-or-stale-exact-input'))
        for entry in entries: self.schemas.check(entry,'applicability_entry')
        complete=all(x['classification']=='required' for x in entries)
        body=dict(assessment=copy.deepcopy(a),entries=entries,extension_members=[] if targets else None,
            mapping_complete=complete,verdicts=verdicts,scenario_current=scenario_current)
        if q['action']=='evaluate':
            self._mapping=self._append('witness-applicability',dict(issuer=OWNERS['applicability'],previous=self._mapping,**body),q)
        return dict(mapping=self._mapping,**body)
    def _execute(self,e):
        self.schemas.check(e,'envelope'); q=e['request']; action=q['action']; self.schemas.check(q['data'],action)
        expected_owner='scenario' if action in ('publish','revoke','consume_scenario') else 'applicability'
        need(self.config['authority']==expected_owner and q['issuer']==OWNERS[expected_owner],'sole-writer')
        need(expected_owner=='applicability' or e['scenario'] is None,'unexpected-scenario-proof')
        for row in e['guards']: self.schemas.check(row['payload'],'guard')
        need(q['inputs']==ordered([dict(role=x['payload']['role'],source=x['payload']['source']) for x in e['guards']]),'request-input-cut')
        need(q['proof_cut']==proof_cut(e['scenario']),'proof-cut-binding')
        old=self._replays.get(q['idempotency'])
        if old is not None: need(same(e,old['envelope']),'idempotency-payload-conflict'); return copy.deepcopy(old['result'])
        size=bounded(e); need(len(self._history)<16 and self._bytes+size<=16*1024*1024,'history-limit')
        for k in ('actor','scope','policy','clock','epoch'): need(same(q[k],self.config[k]),'request-binding')
        need(q['expected']==self._head,'expected-current'); need(q['now']>=self._now,'clock-rollback'); self._now=q['now']
        self._check_known(q)
        self._input_cut=ordered([x['ref'] for x in e['guards']]); verdicts=self._guards(e)
        body=self._scenario_action(e,verdicts) if expected_owner=='scenario' else self._applicability_action(e,verdicts)
        decision=self._append('witness-design-decision',dict(issuer=OWNERS[expected_owner],action=action,
            request_digest=command_digest(self.config_digest,q),inputs=self._input_cut,proof_cut=q['proof_cut'],**body),q)
        publication=self._append('witness-design-publication-intent',dict(issuer=OWNERS[expected_owner],decision=decision,delivery='untransported'),q)
        self._head=self._append('witness-design-command',dict(issuer=OWNERS[expected_owner],previous=self._head,
            request=q,inputs=self._input_cut,decision=decision,publication=publication),q)
        result=dict(current=self._head,decision=decision,publication=publication,**NO_GRANTS)
        self._history.append(copy.deepcopy(e)); self._bytes+=size; self._replays[q['idempotency']]=dict(envelope=copy.deepcopy(e),result=copy.deepcopy(result))
        return copy.deepcopy(result)
    def apply(self,e,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook'); self._integrity(); staged=copy.deepcopy(self); result=staged._execute(e)
        if fail_at=='before_commit': raise SimulatedCrash(False)
        self.__dict__=staged.__dict__
        if fail_at=='after_commit': raise SimulatedCrash(True)
        return result
    def status(self):
        self._integrity(); return copy.deepcopy(dict(scenario=self._scenario,mapping=self._mapping,revoked=self._revoked,**NO_GRANTS))


if __name__=='__main__':
    import sys
    parser=argparse.ArgumentParser(); parser.add_argument('--self-test',action='store_true',required=True); parser.parse_args()
    check_source(); sys.path.insert(0,str(ROOT/'tests'))
    from test_witness_applicability_contract import run_cases
    print(json.dumps(run_cases(),sort_keys=True))
