#!/usr/bin/env python3
"""CT48 finite Evaluation oracle. Does not run assessments or issue platform Gates."""
import argparse
import copy
import hashlib
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
c = launcher.load_checked('_ct48_records', ROOT.parent/'context_v1/validate_context.py',
    '62d09c7d2d069e0465e505e9462b8e0c1786ed335c6b7daa306e0024cd4bdaf0')
common, need, Rejection = c.common, c.need, c.Rejection
LINEAGE_PINS = {'context':'74feb7df72c9a0d03486a866f21a63a8dd5125a69984202358179ee98a75eea8',
    'scope':'a50d7817609bcab0007b4a22e7340c8d5cb25c73c004d5b32f85ea596cae4ca3',
    'actor':'68874e8ee6d6b2f1dc2c9998668afa866fc655feb0551a419379b7c6e88fde7a',
    'fixture':'65723bdb221b017e683fbaca1c58edcf39bc0d3f1232abb10460ea68873715fa'}
for name, sha in LINEAGE_PINS.items(): launcher.checked(ROOT.parent/'lineage_v1/schemas'/(name+'.schema.json'),sha)
OWNER = 'BP05-Evaluation'
OWNERS = dict(authorization='BP03-Authorization', applicability=OWNER,
    classification='BP03-DataClassification', handling='BP03-DataHandling',
    current='BP05-AssessmentEnvironment', predecessors='BP05-DeploymentQualification',
    evidence='BP05-EvidenceTrust', cleanup='BP04-ResourceLifecycle')
METRIC_SLOTS = (('quality','task'),('quality','model'),('artifact','semantic-correctness'),
    *[('latency',x) for x in ('end-to-end','queue','provider','wait','recovery','delivery')],
    *[('technical-cost',x) for x in ('model','tool','platform')],
    ('human-intervention','intervention'),('operational-recovery','recovery'))
ACCOUNTING_OWNERS = ('BP03R1-UsageAccounting','BP03R1-SettlementAccounting','BP04-AccountingApplication')
BINDING_KINDS = dict(deployment='deployment-revision',kernel='kernel-baseline',freeze='kernel-freeze-decision',
    contract='contract-revision',application='application-baseline',qualification='deployment-qualification-result',
    activation='formal-activation-set',environment='environment-revision',scenario='evaluation-scenario',
    workload='target-workload',dataset='evaluation-dataset',fixture='evaluation-fixture',handling='data-handling-permission',
    classification='data-classification-cut',export='export-eligibility-decision',
    evaluator='evaluator-definition',evaluator_identity='evaluator-identity',model='model-revision',
    offering='offering-revision',binding='provider-binding',prompt='prompt-revision',skill='skill-policy',
    context='context-policy',sampling='sampling-policy',randomization='randomization-policy',
    uncertainty='uncertainty-policy',drift='drift-policy',latency='latency-decomposition',budget='budget-policy',
    cost='cost-dimensions',human='human-intervention-definition',cleanup='cleanup-policy',
    domain='evaluation-domain',ordering='ordering-policy',output='evaluation-output-policy')
NO_GRANTS = {k:False for k in ('operation_authorized','real_evaluation','evaluation_gate','kernel_freeze',
    'module_admission','formal_activation','deployment_qualification','production_readiness',
    'production_approval','export_authorized','security_proof','reliability_proof','contract_issued')}
SOURCE_SPEC = (
    ('10_KERNEL_WITNESS_AND_EVALUATION.md','29af5e73c5b7c2cba866aa4f069414090c08e5eef353954e3e65bcedf3a3b803','## Post-freeze scenario and product Evaluation',None),
    ('11_ARCHITECTURE_ACCEPTANCE.md','270da38d347071662f9e21be49341cd9860b6ff0ee8c9763136811e050af36d2','## Assessment environment ownership and exact matching','## Runtime composition and architecture-completeness disposition'),
    ('05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md','e9e80869705eb46de367d0b7b1d516ce632123ffddf9ef55c04a6fa38fc2d0e7','## Accounting authority map','## Budget authority and separation'),
    ('06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md','5e8efabbf02e6c52d7de6e9027db8ae3763e36df23ceaa2bb647d72904ea1d3f','## Classification and handling','## Consent, privacy, Conversation, and Memory'),
    ('DECISIONS.md','e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7','<!-- ADR-CANONICAL-START:ADR-BP05-004-R1 -->','<!-- ADR-CANONICAL-END:ADR-BP05-004-R1 -->'))


def same(a,b):
    if type(a) is not type(b): return False
    if type(a) is dict: return set(a)==set(b) and all(same(a[k],b[k]) for k in a)
    if type(a) in (list,tuple): return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return a==b


def check_source():
    catalog=common.read_json(ROOT/'catalog.json')
    need(set(catalog)=={'revision','sources'} and catalog['revision']==launcher.REVISION and len(catalog['sources'])==len(SOURCE_SPEC),'catalog')
    for row,(name,sha,start,end) in zip(catalog['sources'],SOURCE_SPEC):
        raw=launcher.checked(launcher.BLUEPRINT/name,sha).decode()
        need(raw.count(start)==1 and (end is None or raw.count(end)==1),'source-section')
        content=start+raw.split(start,1)[1]
        if end: content=content.split(end,1)[0]
        need(row==dict(member=name,sha256=sha,start=start,end=end,content=content),'source-projection')


def contract_inputs():
    hashes={}
    for name in ('run.py','validate_evaluation.py','schemas/evaluation.schema.json','catalog.json'):
        path=ROOT/name;need(path.is_file() and not any(x.is_symlink() for x in (path,*path.parents)),'contract-path')
        raw=path.read_bytes();need(len(raw)<=1024*1024,'contract-size');hashes[name]=hashlib.sha256(raw).hexdigest()
    return dict(blueprint_revision=launcher.REVISION,
        blueprint_digest='sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd',
        adr='ADR-BP05-004-R1',adr_digest='sha256:5edd61a3420dda7ac39f9db2a734f0e347fa09a8b3009c642bd8ebeb3e8dd700',
        contract_revision='ct48-unissued-evaluation-v1',contract_digest=c.digest(hashes))


def command(config_digest,q): return c.digest([config_digest,q])
def roles(action):
    base=('authorization','applicability','classification','handling','current','predecessors')
    return base if action=='publish' else base+(('cleanup',) if action=='start' else ('evidence','cleanup'))
def fold(values):
    return 'unresolved' if 'unresolved' in values else ('not-satisfied' if 'not-satisfied' in values else 'satisfied')


class Schemas:
    def __init__(self):
        data=common.read_json(ROOT/'schemas/evaluation.schema.json')
        need(data.get('$id')=='urn:veronica:ct48:unissued:evaluation' and data.get('$schema')==common.DIALECT,'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format','$dynamicRef','$dynamicAnchor')),'schema-feature')
                if '$ref' in x: need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'],'schema-reference')
                for y in x.values(): inspect(y)
            elif type(x) is list:
                for y in x: inspect(y)
        inspect(data);c.Draft202012Validator.check_schema(data)
        registry=c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'],c.Resource.from_contents(data))
        self.validator=c.Draft202012Validator(data,registry=registry)
    def check(self,value,definition):
        common.json_value(value)
        def strict(x):
            need(type(x) is not float,'integer-only')
            if type(x) is dict:
                if set(x)=={'kind','id','revision','digest'}: common.identity_parts(['ct48.ref',x['kind'],x['id'],x['revision']])
                for k,y in x.items():
                    if k in ('id','owner_id','epoch','idempotency') and type(y) is str:
                        common.identity_parts(['ct48.label',k,y]);need(y not in ('*','latest','current'),'implicit-identity')
                    strict(y)
            elif type(x) is list:
                for y in x: strict(y)
        strict(value);need(definition in self.validator.schema['$defs'],'schema-definition')
        validator=self.validator.evolve(schema={'$ref':self.validator.schema['$id']+'#/$defs/'+definition})
        need(next(validator.iter_errors(value),None) is None,'schema')


class SimulatedCrash(RuntimeError):
    def __init__(self,committed):
        self.committed=committed;super().__init__('response lost' if committed else 'pre-commit failure')


class Model:
    def __init__(self,config,history=(),schemas=None):
        self.schemas=schemas or Schemas();self.schemas.check(config,'config');check_source()
        need(config['inputs']==contract_inputs(),'contract-inputs')
        lineage=c.reuse.Snapshot(config['lineage'],c.reuse.Schemas());lineage.actor(config['actor']);lineage.scope(config['scope'])
        need(config['scope']['kind']=='principal' and lineage.actor_scope(config['actor'])==config['scope'],'actor-scope')
        self.config=copy.deepcopy(config);self.config_digest=c.digest(config)
        self._records={};self._bindings={};self._history=[];self._replays={};self._head=None;self._now=0
        self._guard_heads={};self._sources={};self._source_claims={}
        self._profile=None;self._decision=None;self._starts={};self._reports={};self._used_ids=set()
        for r in c.walk_refs(config): self._bind(r)
        need(type(history) in (list,tuple) and len(history)<=96,'history-limit')
        for e in history:
            size=len(self._history);self._execute(e);need(len(self._history)==size+1,'duplicate-history')
    def _view(self): return {k:v for k,v in self.__dict__.items() if k!='schemas'}
    def _integrity(self): need(same(self._view(),Model(self.config,self._history,self.schemas)._view()),'owned-state-integrity')
    def history(self): self._integrity();return copy.deepcopy(self._history)
    def snapshot(self): self._integrity();return copy.deepcopy(self._view())
    def resolve(self,r,kind=None): self._integrity();return copy.deepcopy(self._resolve(r,kind))
    def _resolve(self,r,kind=None):
        self.schemas.check(r,'ref');row=self._records.get(c.key(r))
        need(row is not None and row['ref']==r and (kind is None or r['kind']==kind),'owned-reference');return row['payload']
    def _bind(self,r):
        self.schemas.check(r,'ref');old=self._bindings.get(c.key(r));need(old is None or old==r['digest'],'reference-rebind');self._bindings[c.key(r)]=r['digest']
    def _known(self,value):
        for r in c.walk_refs(value):
            self.schemas.check(r,'ref');old=self._bindings.get(c.key(r));need(old is None or old==r['digest'],'reference-rebind')
    def _store(self,row,bind=False):
        self.schemas.check(row,'record');r=row['ref'];need(row==c.record(r['kind'],r['id'],row['payload'],r['revision']),'record-digest')
        self._bind(r);old=self._records.get(c.key(r));need(old is None or old==row,'record-conflict')
        if bind:
            for x in c.walk_refs(row['payload']): self._bind(x)
        self._records[c.key(r)]=copy.deepcopy(row);need(len(self._records)<=1024,'record-limit');return copy.deepcopy(r)
    def _append(self,kind,payload,q): return self._store(c.record(kind,c.digest(['ct48',self.config_digest,kind,q['idempotency']]),payload))
    def _guards(self,e):
        q=e['request'];verdicts={};cmd=command(self.config_digest,q)
        for row in e['guards']:
            g=row['payload'];self.schemas.check(g,'guard');role=g['role'];need(role in roles(q['action']) and role not in verdicts,'guard-role')
            need(g['issuer']==OWNERS[role] and g['command']==cmd,'guard-owner-binding')
            head=self._guard_heads.get(role);source=g['source']
            need(row['ref']['kind']=='evaluation-input' and row['ref']['id']==c.digest(['ct48.guard',self.config_digest,role])
                 and int(row['ref']['revision'])==(int(head['revision'])+1 if head else 1) and g['previous']==head,'guard-chain')
            need(source['kind']=='protected-'+role and source['id']==c.digest(['ct48.source',self.config_digest,role]),'guard-source')
            need(g['observed_at']<g['expires_at'],'guard-validity')
            claim=(cmd,g['outcome']);old=self._source_claims.get(c.key(source));need(old is None or old==claim,'source-equivocation')
            prior=self._sources.get(role);stale=prior is not None and int(source['revision'])<int(prior['revision'])
            verdicts[role]='unknown' if stale or not g['observed_at']<=self._now<g['expires_at'] else g['outcome']
            self._store(row,True);self._source_claims[c.key(source)]=claim;self._guard_heads[role]=row['ref']
            if not stale: self._sources[role]=source
        return {role:verdicts.get(role,'unknown') for role in roles(q['action'])}
    def _p(self): return self._resolve(self._profile,'evaluation-profile')
    def _valid(self,p): return p['valid_from']<=self._now<p['expires_at']
    def _clear(self): return all(key in self._reports and self._reports[key]['cleanup']=='complete' for key in self._starts)
    def _publish(self,d,ready,q):
        row=d['profile'];p=row['payload'];self.schemas.check(p,'profile');r=row['ref']
        need(r['kind']=='evaluation-profile' and r['id']==self.config['owner_id'] and
             int(r['revision'])==(int(self._profile['revision'])+1 if self._profile else 1),'profile-identity')
        need(d['previous']==self._profile,'profile-predecessor')
        need(p['scope']==self.config['scope'] and p['inputs']==self.config['inputs'],'profile-context')
        need(p['valid_from']<p['expires_at'],'profile-window')
        for k,kind in BINDING_KINDS.items(): need(p['bindings'][k]['kind']==kind,'binding-kind')
        need([(m['group'],m['component']) for m in p['metrics']]==list(METRIC_SLOTS),'metric-coverage')
        metric_ids=[m['ref']['id'] for m in p['metrics']];need(len(set(metric_ids))==len(metric_ids),'metric-identity')
        for m in p['metrics']:
            if m['group']=='technical-cost':
                need(m['source_kind']=='accounting-fact' and m['source_authority']['id'] in ACCOUNTING_OWNERS,'accounting-source')
            else: need(m['source_kind']=='owner-fact','metric-source-kind')
        schedule=p['schedule'];ids=[s['execution']['id'] for s in schedule]
        need(len(set(ids))==len(ids) and not set(ids)&self._used_ids,'fresh-execution-identities')
        need(not set(ids)&{r['id'],p['bindings']['scenario']['id'],p['bindings']['fixture']['id']},'execution-identity')
        need([s['seed'] for s in schedule]==p['seeds'] and len(schedule)==p['repeat_count'],'frozen-sampling')
        prior=d['prior_applicability']
        if self._profile is None: need(prior is None,'unexpected-prior-assessment')
        else:
            need(prior is not None and prior['profile']==self._profile and prior['decision']==self._decision,'prior-assessment')
            old=self._p();meaning=lambda x:{k:v for k,v in x.items() if k!='schedule'}
            need(not same(meaning(p),meaning(old)),'profile-change-required')
        published=ready and self._valid(p) and self._clear()
        if published:
            if prior is not None:
                for reference in c.walk_refs(prior): self._bind(reference)
                self._append('evaluation-prior-applicability',dict(prior,replacement=r),q)
            self._profile=self._store(row,True);self._decision=None;self._used_ids.update(ids)
        return dict(profile=self._profile,published=published)
    def _start(self,d,ready):
        need(d['profile']==self._profile,'profile-current');p=self._p();selected=next((s for s in p['schedule'] if s['execution']==d['scheduled']),None)
        need(selected is not None,'scheduled-execution');identity=d['execution']['id'];need(identity not in self._starts,'execution-already-started')
        if d['retry_of'] is None:
            need(d['execution']==d['scheduled'] and d['reason'] is None,'initial-execution')
            remaining=[s for s in p['schedule'] if s['execution']['id'] not in self._starts]
            need(remaining and remaining[0]==selected,'fixed-start-order')
        else:
            old=self._starts.get(d['retry_of']['id'])
            need(old is not None and old['execution']==d['retry_of'] and old['profile']==self._profile and old['scheduled']==d['scheduled'],'retry-binding')
            need(d['retry_of']['id'] in self._reports and d['reason'] is not None,'retry-reason')
            need(identity not in self._used_ids and identity not in (self._profile['id'],p['bindings']['scenario']['id'],p['bindings']['fixture']['id']),'retry-identity')
        started=ready and self._clear()
        if started:
            self._starts[identity]=copy.deepcopy(dict(d,seed=selected['seed']))
            for r in c.walk_refs(self._starts[identity]): self._bind(r)
            self._used_ids.add(identity)
        return dict(execution=d['execution'],started=started)
    def _finish(self,row,guards,ready):
        report=row['payload'];self.schemas.check(report,'report');r=row['ref'];identity=report['execution']['id'];start=self._starts.get(identity)
        need(r['kind']=='evaluation-report' and r['id']==identity and r['revision']=='1','report-identity')
        need(start is not None and start['execution']==report['execution'],'execution-not-started');need(identity not in self._reports,'immutable-report')
        need(report['profile']==start['profile']==self._profile and report['seed']==start['seed'],'report-start-binding')
        p=self._p();need(report['bindings']==p['bindings'],'report-inputs')
        indexes={c.key(m['ref']):(i,m) for i,m in enumerate(p['metrics'])};positions=[];results={}
        for sample in report['measurements']:
            key=c.key(sample['metric']);need(key in indexes and sample['metric']==indexes[key][1]['ref'],'metric-binding')
            index,m=indexes[key];positions.append(index)
            need(all(sample[k]==m[k] for k in ('unit','source_authority','source_kind')),'measurement-source-unit')
            expected_kind='accounting-fact' if m['group']=='technical-cost' else 'evaluation-source-fact'
            need(sample['source']['kind']==expected_kind,'measurement-source-kind')
            complete=ready and report['cleanup']=='complete' and sample['validity']=='verified' and sample['value'] is not None and sample['uncertainty'] is not None
            outcome='unresolved'
            if complete:
                passes=sample['value']>=m['threshold'] if m['comparison']=='minimum' else sample['value']<=m['threshold']
                outcome='satisfied' if passes and sample['uncertainty']<=m['uncertainty_max'] else 'not-satisfied'
            results[key]=outcome
        need(positions==sorted(set(positions)),'measurement-order-duplicate')
        metrics=[dict(metric=m['ref'],outcome=results.get(c.key(m['ref']),'unresolved')) for m in p['metrics']]
        outcomes=[m['outcome'] for m in metrics]
        outcomes.append({'completed':'satisfied','failed':'not-satisfied','unresolved':'unresolved'}[report['execution_outcome']])
        if not ready or report['cleanup']!='complete': outcomes.append('unresolved')
        entry=dict(report=copy.deepcopy(report),ref=self._store(row,bind=ready),metrics=metrics,outcome=fold(outcomes),
                   cleanup=report['cleanup'] if guards['cleanup']=='permit' else 'unknown')
        self._reports[identity]=entry
        return dict(execution=report['execution'],report=entry['ref'],outcome=entry['outcome'],metrics=metrics)
    def _assess(self,ready):
        p=self._p();runs=[];entries=[]
        for s in p['schedule']:
            entry=self._reports.get(s['execution']['id']);entries.append((s['execution'],entry))
        scheduled={s['execution']['id'] for s in p['schedule']}
        for identity,start in self._starts.items():
            if start['profile']==self._profile and identity not in scheduled: entries.append((start['execution'],self._reports.get(identity)))
        metrics=[];outcomes=[]
        for execution,entry in entries:
            outcome=entry['outcome'] if entry else 'unresolved'
            runs.append(dict(execution=execution,report=entry['ref'] if entry else None,outcome=outcome));outcomes.append(outcome)
            if entry and entry['cleanup']!='complete': outcomes.append('unresolved')
        for i,m in enumerate(p['metrics']):
            samples=[dict(execution=execution,report=entry['ref'] if entry else None,
                          outcome=entry['metrics'][i]['outcome'] if entry else 'unresolved') for execution,entry in entries]
            outcome=fold([s['outcome'] for s in samples]+([] if ready else ['unresolved']))
            metrics.append(dict(metric=m['ref'],group=m['group'],component=m['component'],outcome=outcome,executions=samples));outcomes.append(outcome)
        if not ready: outcomes.append('unresolved')
        return dict(profile=self._profile,deployment=p['bindings']['deployment'],environment=p['bindings']['environment'],
                    activation=p['bindings']['activation'],outcome=fold(outcomes),metrics=metrics,runs=runs,conditional=True,**NO_GRANTS)
    def _execute(self,e):
        self.schemas.check(e,'envelope');q=e['request'];action=q['action'];self.schemas.check(q['data'],action)
        old=self._replays.get(q['idempotency'])
        if old is not None: need(same(old['envelope'],e),'idempotency-conflict');return copy.deepcopy(old['result'])
        need(len(self._history)<96,'history-limit')
        for k in ('actor','scope','policy','clock','epoch'): need(q[k]==self.config[k],'request-context')
        need(q['expected']==self._head and q['now']>=self._now,'current-clock');self._now=q['now'];self._known(q)
        guards=self._guards(e);d=q['data'];ready=all(x=='permit' for x in guards.values())
        if action=='publish': body=self._publish(d,ready,q)
        else:
            need(self._profile is not None,'missing-profile');ready=ready and self._valid(self._p())
            if action=='start': body=self._start(d,ready)
            elif action=='finish': body=self._finish(d['report'],guards,ready)
            else:
                need(d['profile']==self._profile,'profile-current')
                if action=='consume':
                    need(d['purpose']=='ProductionReadinessGate','consumption-purpose')
                    need(d['deployment']==self._p()['bindings']['deployment'],'consumption-deployment')
                    need(d['decision']==self._decision and self._decision is not None,'decision-current')
                body=self._assess(ready)
                if action=='evaluate': self._decision=self._append('evaluation-decision',body,q)
                else:
                    current=ready and same(body,self._resolve(self._decision,'evaluation-decision'))
                    if not current: body['outcome']='unresolved'
                    body['decision_current']=current;body['conditional_satisfaction']=current and body['outcome']=='satisfied'
                body=dict(body,decision=self._decision)
        decision=self._append('evaluation-command-decision',dict(action=action,guards=guards,**body),q)
        publication=self._append('evaluation-publication',dict(decision=decision,delivery='untransported'),q)
        self._head=self._append('evaluation-command',dict(previous=self._head,request=q,decision=decision,publication=publication),q)
        result=dict(current=self._head,decision=decision,publication=publication,**NO_GRANTS)
        self._history.append(copy.deepcopy(e));self._replays[q['idempotency']]=dict(envelope=copy.deepcopy(e),result=copy.deepcopy(result))
        return copy.deepcopy(result)
    def apply(self,e,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook');self._integrity();staged=copy.deepcopy(self);result=staged._execute(e)
        if fail_at=='before_commit': raise SimulatedCrash(False)
        self.__dict__=staged.__dict__
        if fail_at=='after_commit': raise SimulatedCrash(True)
        return result
    def status(self): self._integrity();return copy.deepcopy(dict(profile=self._profile,decision=self._decision,**NO_GRANTS))


if __name__=='__main__':
    import sys
    parser=argparse.ArgumentParser();parser.add_argument('--self-test',action='store_true',required=True);parser.parse_args()
    sys.path.insert(0,str(ROOT/'tests'))
    from test_evaluation_contract import run_cases
    import json
    print(json.dumps(run_cases(),sort_keys=True))
