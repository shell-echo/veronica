#!/usr/bin/env python3
"""CT47 finite conditional Witness execution oracle. Never runs or qualifies a runtime."""
import argparse
import copy
import hashlib
import json
from functools import lru_cache
from pathlib import Path
import run as launcher

ROOT=Path(__file__).resolve().parent
UP=ROOT.parent/'witness_applicability_v1'
PINS={'run.py':'27dbd2680e8100c08cd8f32fdd122b4ee4dd75c1f42f671a12b57283137255bb',
      'validate_witness_applicability.py':'c20da99e9541490f8373f116fabdbc2193afbc4472d661b8a8b9439590a7215b',
      'schemas/witness_applicability.schema.json':'3e0e8c93d2cd4e92a2d9c372159e3ef1971a31bcc43a705b10b17f63f6895c17',
      'catalog.json':'91625bd3a2d49d4cd0e85c137a26d9e6d127303d5c56438377610ce911c21f28'}
for name,sha in PINS.items(): launcher.checked(UP/name,sha)
v=launcher.load_checked('_ct47_applicability',UP/'validate_witness_applicability.py',PINS['validate_witness_applicability.py'])
c,common,need,Rejection=v.c,v.common,v.need,v.Rejection
same=v.same
UPSTREAM_SCHEMAS=v.Schemas()
NO_GRANTS=dict(v.NO_GRANTS,installation=False,activation=False,business_use=False,formal_admission=False)
OWNERS=dict(authorization='BP03-Authorization',admission='BP02-TestAdmission',limits='BP03-DataHandling',
            current='BP05-AssessmentEnvironment',evidence='BP05-WitnessObservation',
            independence='BP05-WitnessIndependence',cleanup='BP04-ResourceLifecycle')
CASES=('positive-parity','duplicate-idempotency','cancellation','failure','partial-unknown','recovery')
SOURCE_SPEC=(
 ('10_KERNEL_WITNESS_AND_EVALUATION.md','29af5e73c5b7c2cba866aa4f069414090c08e5eef353954e3e65bcedf3a3b803','## Independence and replacement proof','## Post-freeze scenario and product Evaluation'),
 ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md','2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83','## Restricted test admission, qualification and formal governance','## Explicit initial public-target baseline'),
 ('11_ARCHITECTURE_ACCEPTANCE.md','270da38d347071662f9e21be49341cd9860b6ff0ee8c9763136811e050af36d2','## Assessment environment ownership and exact matching','## Gate definitions, applicability and results'))


def check_source():
    v.check_source(); catalog=common.read_json(ROOT/'catalog.json')
    need(set(catalog)=={'revision','sources'} and catalog['revision']==launcher.REVISION and len(catalog['sources'])==len(SOURCE_SPEC),'catalog')
    for row,(name,sha,start,end) in zip(catalog['sources'],SOURCE_SPEC):
        raw=launcher.checked(launcher.BLUEPRINT/name,sha).decode()
        need(raw.count(start)==raw.count(end)==1,'source-section')
        need(row==dict(member=name,sha256=sha,start=start,end=end,content=start+raw.split(start,1)[1].split(end,1)[0]),'source-projection')


def contract_inputs():
    hashes={}
    for name in ('run.py','validate_witness_execution.py','schemas/witness_execution.schema.json','catalog.json'):
        path=ROOT/name; need(path.is_file() and not any(x.is_symlink() for x in (path,*path.parents)),'contract-path')
        raw=path.read_bytes();need(len(raw)<=1024*1024,'contract-size');hashes[name]=hashlib.sha256(raw).hexdigest()
    return dict(v.contract_inputs(),contract_revision='ct47-unissued-witness-execution-v1',contract_digest=c.digest(hashes))


def proof_cut(proof):
    if proof is None:return c.digest(None)
    need(type(proof) is dict and set(proof)=={'config','history','receipt'},'proof-shape')
    need(type(proof['history']) is list and 1<=len(proof['history'])<=16,'proof-history')
    parts=[]
    for e in proof['history']:
        v.bounded(e)
        parts.append(c.digest([c.digest(e['request']),c.digest(e['guards']),v.proof_cut(e['scenario'])]))
    return c.digest([c.digest(proof['config']),parts,proof['receipt']])


def bounded(e):
    need(type(e) is dict and set(e)=={'request','guards','applicability'},'envelope-shape')
    common.json_value(e['request']);common.json_value(e['guards']);proof_cut(e['applicability'])
    size=len(json.dumps(e,ensure_ascii=False,separators=(',',':')).encode())
    need(size<=16*1024*1024,'envelope-limit');return size


def command(config_digest,q):return c.digest([config_digest,q])
def roles(action):
    if action=='start':return ('authorization','admission','limits','current','cleanup')
    if action=='finish':return ('authorization','admission','limits','current','evidence','cleanup')
    return tuple(OWNERS) if action in ('evaluate','consume') else ('authorization','current','limits')
def fold(verdicts):
    # Missing/invalid evidence cannot support a conclusive all-inputs result.
    return 'unresolved' if 'unresolved' in verdicts else ('failed' if 'failed' in verdicts else 'passed')


@lru_cache(maxsize=4)
def _replay_proof(proof_bytes):
    """Cache only actual replay, by exact bytes; immutable output, no clock verdict."""
    proof=json.loads(proof_bytes);history=proof['history'];model=v.Model(proof['config'],history,UPSTREAM_SCHEMAS)
    last=history[-1]['request'];need(last['action']=='consume','fresh-applicability-consume')
    need(proof['receipt']==model._replays[last['idempotency']]['result']['decision'],'proof-receipt')
    receipt=model._resolve(proof['receipt'],'witness-design-decision')
    nested=history[-1]['scenario'];scenario_model=v.Model(nested['config'],nested['history'],UPSTREAM_SCHEMAS) if nested else None
    scenario_ref=scenario_model._scenario if scenario_model else None
    scenario=scenario_model._resolve(scenario_ref,'witness-scenario') if scenario_ref else None
    bindings=[dict(kind=k,id=i,revision=r,digest=d) for (k,i,r),d in model._bindings.items()]
    return json.dumps(dict(receipt=receipt,now=model._now,scenario_ref=scenario_ref,
                           scenario=scenario,bindings=bindings),sort_keys=True,separators=(',',':')).encode()


class Schemas(v.Schemas):
    def __init__(self):
        data=common.read_json(ROOT/'schemas/witness_execution.schema.json')
        need(data.get('$id')=='urn:veronica:ct47:unissued:witness-execution' and data.get('$schema')==common.DIALECT,'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format','$dynamicRef','$dynamicAnchor')),'schema-feature')
                if '$ref' in x:need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'],'schema-reference')
                for y in x.values():inspect(y)
            elif type(x) is list:
                for y in x:inspect(y)
        inspect(data);c.Draft202012Validator.check_schema(data)
        registry=c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'],c.Resource.from_contents(data))
        self.validator=c.Draft202012Validator(data,registry=registry)
    def check(self,value,definition):
        if definition!='envelope':return super().check(value,definition)
        bounded(value)
        # Validate large nested proof in its own upstream bounded frames.
        small=dict(value,applicability=None);super().check(small,'envelope_small')


class SimulatedCrash(v.SimulatedCrash):pass


class Model:
    def __init__(self,config,history=(),schemas=None):
        self.schemas=schemas or Schemas();self.schemas.check(config,'config');check_source()
        need(config['inputs']==contract_inputs(),'contract-inputs')
        lineage=c.reuse.Snapshot(config['lineage'],c.reuse.Schemas());lineage.actor(config['actor']);lineage.scope(config['scope'])
        need(config['scope']['kind']=='principal' and lineage.actor_scope(config['actor'])==config['scope'],'actor-scope')
        self.config=copy.deepcopy(config);self.config_digest=c.digest(config)
        self._records={};self._bindings={};self._history=[];self._replays={};self._head=None;self._now=0;self._bytes=0
        self._guard_heads={};self._sources={};self._source_claims={};self._proof_identity=None;self._proof_history=[]
        self._plan=None;self._scenario=None;self._starts={};self._reports={};self._result=None
        for r in c.walk_refs(config):self._bind(r)
        need(type(history) in (list,tuple) and len(history)<=96,'history-limit')
        for e in history:
            old=len(self._history);self._execute(e);need(len(self._history)==old+1,'duplicate-history')
    def _view(self):return {k:v for k,v in self.__dict__.items() if k!='schemas'}
    def _integrity(self):need(same(self._view(),Model(self.config,self._history,self.schemas)._view()),'owned-state-integrity')
    def history(self):self._integrity();return copy.deepcopy(self._history)
    def snapshot(self):self._integrity();return copy.deepcopy(self._view())
    def resolve(self,r,kind=None):self._integrity();return copy.deepcopy(self._resolve(r,kind))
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
            for x in c.walk_refs(row['payload']):self._bind(x)
        self._records[c.key(r)]=copy.deepcopy(row);need(len(self._records)<=1024,'record-limit');return copy.deepcopy(r)
    def _append(self,kind,payload,q):return self._store(c.record(kind,c.digest(['ct47',self.config_digest,kind,q['idempotency']]),payload))
    def _guards(self,e):
        q=e['request'];verdicts={};cmd=command(self.config_digest,q)
        for row in e['guards']:
            g=row['payload'];self.schemas.check(g,'guard');role=g['role']
            need(role in roles(q['action']) and role not in verdicts,'guard-role')
            need(g['issuer']==OWNERS[role] and g['command']==cmd,'guard-owner-binding')
            head=self._guard_heads.get(role);source=g['source']
            need(row['ref']['kind']=='witness-execution-input' and row['ref']['id']==c.digest(['ct47.guard',self.config_digest,role])
                 and int(row['ref']['revision'])==(int(head['revision'])+1 if head else 1) and g['previous']==head,'guard-chain')
            need(source['kind']=='protected-'+role and source['id']==c.digest(['ct47.source',self.config_digest,role]),'guard-source')
            need(g['observed_at']<g['expires_at'],'guard-validity')
            claim=(cmd,g['outcome']);old=self._source_claims.get(c.key(source));need(old is None or old==claim,'source-equivocation')
            prior=self._sources.get(role);stale=prior is not None and int(source['revision'])<int(prior['revision'])
            verdicts[role]='unknown' if stale or not g['observed_at']<=self._now<g['expires_at'] else g['outcome']
            self._store(row,True);self._source_claims[c.key(source)]=claim;self._guard_heads[role]=row['ref']
            if not stale:self._sources[role]=source
        return {role:verdicts.get(role,'unknown') for role in roles(q['action'])}
    def _proof(self,proof,plan,may_adopt=False):
        if proof is None:return False,None
        cfg=proof['config'];history=proof['history'];identity=c.digest(cfg)
        UPSTREAM_SCHEMAS.check(cfg,'config');self.schemas.check(proof['receipt'],'ref')
        need(cfg['authority']=='applicability' and self._proof_identity in (None,identity),'applicability-owner')
        need(len(history)>=len(self._proof_history) and same(history[:len(self._proof_history)],self._proof_history),'proof-rollback')
        need(all(same(cfg[k],self.config[k]) for k in ('actor','scope','lineage','clock','epoch')),'proof-context')
        # Cache scope is exact upstream bytes, never a receipt, host name or
        # historical claim of currentness. Recheck pins even on cache hits.
        for name,sha in PINS.items():launcher.checked(UP/name,sha)
        for name,sha in v.LINEAGE_PINS.items():
            launcher.checked(ROOT.parent/'lineage_v1/schemas'/(name+'.schema.json'),sha)
        launcher.checked(ROOT.parent/'context_v1/validate_context.py',
                         '62d09c7d2d069e0465e505e9462b8e0c1786ed335c6b7daa306e0024cd4bdaf0')
        replay=json.loads(_replay_proof(json.dumps(proof,sort_keys=True,separators=(',',':'),allow_nan=False).encode()))
        receipt=replay['receipt']
        scenario=replay['scenario'] if replay['scenario_ref']==plan['scenario'] else None
        a=receipt['assessment']
        valid=(replay['now']==self._now and receipt['mapping_complete'] and receipt['scenario_current']
               and receipt['mapping']==plan['mapping'] and receipt['extension_members']==[]
               and all(a[k]==plan[k] for k in ('scenario','subject','environment')) and scenario is not None)
        # A denied first publication cannot select an upstream owner or reserve
        # its identities. Once adopted, verified facts still advance monotonically
        # even when another current predicate denies this particular command.
        if self._proof_identity is not None or (may_adopt and valid):
            self._proof_identity=identity;self._proof_history=copy.deepcopy(history)
            for r in replay['bindings']:self._bind(r)
        return valid,scenario
    def _validate_plan(self,row,scenario):
        p=row['payload'];self.schemas.check(p,'plan')
        need(row['ref']['kind']=='witness-execution-plan' and row['ref']['id']==self.config['owner_id'] and row['ref']['revision']=='1','plan-identity')
        need(p['contract']==self.config['inputs'],'plan-contract')
        for k in ('scenario','fixture'):
            need(row['ref']['id']!=p[k]['id'],'plan-distinct')
        pair=p['implementations'];need(pair[0]['ref']['id']!=pair[1]['ref']['id'],'distinct-implementation')
        need(p['measurement']['minimum']<=p['measurement']['maximum'],'measurement-range')
        for implementation in pair:
            need(implementation['consumer']==p['consumer'] and implementation['contract']==p['contract'],'fixed-consumer')
            # This bounded Kernel profile uses one common environment. Blueprint
            # permits different environments only with an explicit comparison.
            need(implementation['environment']==p['environment'],'common-environment-profile')
        if scenario is None:return
        for k in ('fixture','evaluator','ordering','environment'):need(p[k]==scenario[k],'scenario-plan-binding')
        need(p['fault_schedule']==scenario['sampling']['fault_schedule'],'fault-schedule')
        expected=[(impl['ref'],i,seed) for impl in pair for i,seed in enumerate(scenario['sampling']['seeds'])]
        need([(s['implementation'],s['repetition'],s['seed']) for s in p['schedule']]==expected,'complete-frozen-schedule')
        ids=[s['execution']['id'] for s in p['schedule']]
        need(len(set(ids))==len(ids) and not set(ids)&{p['scenario']['id'],p['fixture']['id'],row['ref']['id']},'execution-identity')
    def _plan_payload(self):return self._resolve(self._plan,'witness-execution-plan')
    def _start(self,d,q,ready):
        need(self._plan is not None,'missing-plan');p=self._plan_payload();schedule=p['schedule']
        selected=next((s for s in schedule if s['execution']==d['scheduled']),None);need(selected is not None,'scheduled-execution')
        identity=d['execution']['id'];need(identity not in self._starts,'execution-already-started')
        if d['retry_of'] is None:
            need(d['execution']==d['scheduled'] and d['reason'] is None,'initial-execution')
            remaining=[s for s in schedule if s['execution']['id'] not in self._starts]
            need(remaining and remaining[0]==selected,'fixed-start-order')
        else:
            old=self._starts.get(d['retry_of']['id']);need(old is not None and old['execution']==d['retry_of'] and old['scheduled']==d['scheduled'],'retry-binding')
            need(d['retry_of']['id'] in self._reports and d['reason'] is not None and d['reason']['kind']=='execution-retry-reason','retry-reason')
            need(identity not in [s['execution']['id'] for s in schedule] and identity not in (p['scenario']['id'],p['fixture']['id'],self._plan['id']),'retry-identity')
        clear=all(key in self._reports and self._reports[key]['cleanup']=='complete' for key in self._starts)
        if ready and clear:
            self._starts[identity]=copy.deepcopy(dict(d,plan=self._plan,implementation=selected['implementation'],seed=selected['seed']))
            for r in c.walk_refs(self._starts[identity]):self._bind(r)
            return True
        return False
    def _finish(self,row,guards,ready):
        report=row['payload'];self.schemas.check(report,'report');r=row['ref'];p=self._plan_payload();identity=report['execution']['id']
        need(r['kind']=='witness-execution-report' and r['id']==identity and r['revision']=='1','report-identity')
        start=self._starts.get(identity);need(start is not None and start['execution']==report['execution'],'execution-not-started')
        need(identity not in self._reports,'immutable-execution')
        for k in ('plan','implementation','seed'):need(report[k]==start[k],'execution-start-binding')
        for k in ('scenario','subject','environment','fixture','evaluator','fault_schedule'):need(report[k]==p[k],'execution-inputs')
        need(all(x['outcome']['kind'] in ('owner-outcome-definition','owner-unresolved-outcome') for x in report['branches']),'outcome-kind')
        branches={c.key(b['ref']):(cov['owner'],b) for cov in self._scenario['coverage'] for b in cov['branches']}
        positions=[];results=[]
        for b in report['branches']:
            key=c.key(b['branch']);need(key in branches and b['branch']==branches[key][1]['ref'],'unknown-branch')
            positions.append(list(branches).index(key));owner,design=branches[key];need(b['owner']==owner,'branch-owner')
            observed=[{k:o[k] for k in ('interface','source','source_kind')} for o in b['observations']]
            need(len({c.digest(x) for x in observed})==len(observed),'duplicate-observation')
            need(all(o in design['observations'] for o in observed),'observation-boundary')
            if design['mode']=='positive':need(b['absence'] is None,'positive-absence')
            complete=(observed==design['observations'] and b['validity']=='verified'
                      and ready and report['cleanup']=='complete')
            verdict='unresolved'
            if complete:
                expected=b['outcome']==design['expected'] or (design['mode']!='positive' and b['outcome'] in design['allowed_unresolved'])
                verdict='passed' if expected else 'failed'
                if design['mode']!='positive':
                    verdict='unresolved' if b['absence'] is None else ('failed' if not b['absence'] else verdict)
                if p['measurement']['mode']=='nondeterministic':
                    n=b['measurement'];u=report['uncertainty'];policy=p['measurement']
                    if n is None or u is None:verdict='unresolved'
                    elif not policy['minimum']<=n<=policy['maximum'] or u>policy['uncertainty_max']:verdict='failed'
            results.append(dict(branch=b['branch'],verdict=verdict))
        need(positions==sorted(set(positions)),'branch-order-duplicate')
        have={c.key(x['branch']) for x in results}
        for key,(_,design) in branches.items():
            if key not in have:results.append(dict(branch=design['ref'],verdict='unresolved'))
        cases=[x['case'] for x in report['replacement']];need(cases==[x for x in CASES if x in cases],'replacement-order')
        verdicts=[x['verdict'] for x in results]+[x['verdict'] for x in report['replacement']]
        if cases!=list(CASES) or report['cleanup']!='complete' or not ready:verdicts.append('unresolved')
        entry=dict(report=copy.deepcopy(report),report_ref=self._store(row,bind=ready),branches=results,
                   verdict=fold(verdicts),cleanup=report['cleanup'] if guards['cleanup']=='permit' else 'unknown')
        self._reports[identity]=entry
        return dict(execution=report['execution'],verdict=entry['verdict'],branches=results)
    def _assess(self,ready,guards):
        p=self._plan_payload();a,b=p['implementations'];real=[x for x in (a,b) if x['role']=='real-thin']
        structural=len(real)==2 and a['engine']['id']!=b['engine']['id']
        # Descriptors alone never prove two executions. A conclusive failed run
        # may demonstrate actual work, but missing/ambiguous evidence or pending
        # retries cannot contribute to independence counting.
        complete=(all(s['execution']['id'] in self._reports for s in p['schedule'])
                  and all(identity in self._reports for identity in self._starts)
                  and all(e['verdict']!='unresolved' and e['cleanup']=='complete' for e in self._reports.values()))
        independence=('failed' if not structural else
                      ('passed' if ready and complete and guards['independence']=='permit' else 'unresolved'))
        rows=[];verdicts=[independence];distributions=[];deterministic={};conflicts=[]
        for selected in p['schedule']:
            entry=self._reports.get(selected['execution']['id'])
            verdict='unresolved' if entry is None else entry['verdict']
            rows.append(dict(execution=selected['execution'],verdict=verdict));verdicts.append(verdict)
        scheduled_ids={s['execution']['id'] for s in p['schedule']}
        for identity,start in self._starts.items():
            if identity not in scheduled_ids:
                entry=self._reports.get(identity)
                verdict='unresolved' if entry is None else entry['verdict']
                rows.append(dict(execution=start['execution'],verdict=verdict));verdicts.append(verdict)
        for identity,entry in self._reports.items():
            report=entry['report'];verdicts.append(entry['verdict'])
            if entry['cleanup']!='complete':verdicts.append('unresolved')
            for branch in report['branches']:
                if p['measurement']['mode']=='deterministic':
                    key=(c.key(report['implementation']),c.key(branch['branch']));old=deterministic.get(key)
                    if old is not None and old!=branch['outcome']:
                        verdicts.append('failed')
                        conflicts.append(dict(execution=report['execution'],implementation=report['implementation'],
                                              branch=branch['branch'],previous=old,outcome=branch['outcome'],verdict='failed'))
                    deterministic[key]=branch['outcome']
                else:
                    n=branch['measurement'];u=report['uncertainty'];policy=p['measurement']
                    distributions.append(dict(execution=report['execution'],branch=branch['branch'],seed=report['seed'],value=n,uncertainty=u))
                    if n is None or u is None:verdicts.append('unresolved')
                    elif not policy['minimum']<=n<=policy['maximum'] or u>policy['uncertainty_max']:verdicts.append('failed')
        if not ready:verdicts.append('unresolved')
        return dict(plan=self._plan,verdict=fold(verdicts),independence=independence,
                    counted=2 if independence=='passed' and ready else 0,executions=rows,
                    retained_reports=[e['report_ref'] for e in self._reports.values()],distribution=distributions,repeat_conflicts=conflicts,
                    extension_members=[],conditional=True,**NO_GRANTS)
    def _execute(self,e):
        self.schemas.check(e,'envelope');q=e['request'];action=q['action'];self.schemas.check(q['data'],action)
        need(q['proof_cut']==proof_cut(e['applicability']),'proof-cut')
        old=self._replays.get(q['idempotency'])
        if old is not None:need(same(old['envelope'],e),'idempotency-conflict');return copy.deepcopy(old['result'])
        size=bounded(e);need(len(self._history)<96 and self._bytes+size<=128*1024*1024,'history-limit')
        for k in ('actor','scope','policy','clock','epoch'):need(q[k]==self.config[k],'request-context')
        need(q['expected']==self._head and q['now']>=self._now,'current-clock');self._now=q['now'];self._known(q)
        guards=self._guards(e);d=q['data']
        if action=='publish':
            need(self._plan is None,'immutable-plan');p=d['plan']['payload'];self.schemas.check(p,'plan')
        else:need(self._plan is not None,'missing-plan');p=self._plan_payload()
        current,scenario=self._proof(e['applicability'],p,
                                     may_adopt=action=='publish' and all(x=='permit' for x in guards.values()))
        ready=current and all(x=='permit' for x in guards.values())
        if action=='publish':
            self._validate_plan(d['plan'],scenario)
            if ready:self._plan=self._store(d['plan'],True);self._scenario=copy.deepcopy(scenario)
            body=dict(plan=self._plan,published=ready)
        elif action=='start':body=dict(execution=d['execution'],started=self._start(d,q,ready))
        elif action=='finish':body=self._finish(d['report'],guards,ready)
        else:
            need(d['plan']==self._plan,'plan-binding')
            if action=='consume':need(d['result']==self._result and self._result is not None,'result-current')
            body=self._assess(ready,guards)
            if action=='evaluate':self._result=self._append('witness-result',body,q)
            else:
                current_result=ready and same(body,self._resolve(self._result,'witness-result'))
                if not current_result:body['verdict']='unresolved'
                body['result_current']=current_result
            body=dict(body,result=self._result)
        decision=self._append('witness-execution-decision',dict(action=action,guards=guards,**body),q)
        publication=self._append('witness-execution-publication',dict(decision=decision,delivery='untransported'),q)
        self._head=self._append('witness-execution-command',dict(previous=self._head,request=q,decision=decision,publication=publication),q)
        result=dict(current=self._head,decision=decision,publication=publication,**NO_GRANTS)
        self._history.append(copy.deepcopy(e));self._bytes+=size;self._replays[q['idempotency']]=dict(envelope=copy.deepcopy(e),result=copy.deepcopy(result))
        return copy.deepcopy(result)
    def apply(self,e,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook');self._integrity();staged=copy.deepcopy(self);result=staged._execute(e)
        if fail_at=='before_commit':raise SimulatedCrash(False)
        self.__dict__=staged.__dict__
        if fail_at=='after_commit':raise SimulatedCrash(True)
        return result
    def status(self):self._integrity();return copy.deepcopy(dict(plan=self._plan,result=self._result,**NO_GRANTS))


if __name__=='__main__':
    import sys
    parser=argparse.ArgumentParser();parser.add_argument('--self-test',action='store_true',required=True);parser.parse_args()
    sys.path.insert(0,str(ROOT/'tests'))
    from test_witness_execution_contract import run_cases
    print(json.dumps(run_cases(),sort_keys=True))
