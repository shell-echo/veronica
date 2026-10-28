#!/usr/bin/env python3
"""CT44 finite restricted-test admission and zero-target qualification boundary."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
PINS = {'run.py':'7f1763f7269194aaff688cf4b2bf248c65428f023a1690907afc4e80d50f0889',
    'validate_provider_lifecycle.py':'dc746fb2ca78dbe3da2dc0dea0d677b89d17859577caf2a3222638ff6cd8a535',
    'schemas/provider_lifecycle.schema.json':'f8083648a5e50344b81d5ff2e49ea87b03833de7397226edb3c68ba05d4a519e',
    'catalog.json':'98e9e263e065a1397a3b1cd4f91c23765c16e0fb345c53c8e5ac2be00e52ad8c'}
for name, sha in PINS.items(): launcher.checked(ROOT.parent/'provider_lifecycle_v1'/name, sha)
up = launcher.load_checked('_ct44_provider_lifecycle', ROOT.parent/'provider_lifecycle_v1/validate_provider_lifecycle.py', PINS['validate_provider_lifecycle.py'])
p, m, cap, c, common, need = up.p, up.m, up.cap, up.c, up.common, up.need
Rejection = (p.Rejection, m.Rejection)
OWNERS = dict(admission='BP02-TestAdmission', qualification='BP02-CompatibilityQualification')
ROLE_OWNER = dict(authorization='BP03-Authorization', operation_authorization='BP03-Authorization',
    provenance='BP03-Provenance', license='BP03-Provenance', supply_chain='BP03-Provenance',
    security='BP03-Security', data='BP03R2-Data', isolation='BP03-Isolation', credential='BP03-Credential',
    limits='BP03-Isolation', environment='BP05-AssessmentEnvironment', cleanup_owner='BP04-TestCleanup',
    prior_effects='BP04-TestCleanup', configuration='BP02-ProviderLifecycle', cleanup='BP04-TestCleanup',
    target_current='BP02-CapabilityGovernance', evidence='BP05-EvidenceTrust',
    applicability='BP05-WitnessApplicability', independence='BP05-Witness')
ADMISSION_ROLES = ('authorization','provenance','license','supply_chain','security','data','isolation',
    'credential','limits','environment','cleanup_owner','prior_effects','configuration')
NO_GRANTS = {k:False for k in ('operation_authorized','code_executed','work_dispatched','credential_released',
    'physical_cleanup_proven','witness_passed','qualified_candidate_created','public_port_activated',
    'kernel_obligations_waived','formal_admission','business_use','platform_gate','contract_issued',
    'production_durability','deployment_approval','production_readiness','production_approval')}

same, ordered = up.same, up.ordered


def command_digest(config, request): return c.digest([config, request])
def authority(role):
    owner = ROLE_OWNER[role]
    return dict(kind='input-authority', id=owner, revision='1', digest=c.digest(['ct44.protected-owner',owner]))


def contract_inputs():
    hashes = {}
    for name in ('run.py','validate_test_qualification.py','schemas/test_qualification.schema.json','catalog.json'):
        path = ROOT/name
        need(not any(x.is_symlink() for x in (path,*path.parents)) and path.is_file(),'contract-path')
        raw = path.read_bytes(); need(len(raw)<=1024*1024,'contract-size')
        hashes[name] = hashlib.sha256(raw).hexdigest()
    return dict(blueprint_revision=launcher.REVISION,
        blueprint_digest='sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd',
        contract_revision='ct44-unissued-test-qualification-v1', contract_digest=c.digest(hashes))


def target_baseline():
    # An exact projection of accepted member09, not a new target declaration.
    return dict(blueprint_revision=launcher.REVISION,
        blueprint_digest='sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd',
        member='09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', section='Explicit initial public-target baseline', members=[])


def roles(action):
    if action=='qualify': return ['authorization','target_current','evidence','applicability','independence','environment','cleanup']
    if action=='reconcile': return ['authorization','cleanup_owner','cleanup']
    return list(ADMISSION_ROLES) + (['operation_authorization'] if action=='begin_test' else [])


def module_cut(proof):
    if proof is None: return None
    return c.digest([c.digest(proof['config']),[c.digest(x) for x in proof['history']]])


def proof_cut(e):
    return c.digest(dict(module=module_cut(e['module']), admissions=[dict(config=c.digest(x['config']),
        history=[c.digest([c.digest(y['request']),[c.digest(z) for z in y['guards']],module_cut(y['module'])])
                 for y in x['history']], receipt=c.digest(x['receipt'])) for x in e['admissions']]))


def bounded(e, nested=False):
    need(type(e) is dict and set(e)=={'request','guards','module','admissions'},'envelope-shape')
    total = 0
    def charge(value):
        nonlocal total
        common.json_value(value); total += len(common.canonical_json(value))
    charge(e['request']); charge(e['guards'])
    if e['module'] is not None:
        proof=e['module']; need(type(proof) is dict and set(proof)=={'config','history'},'module-proof-shape')
        need(type(proof['history']) is list and len(proof['history'])<=32,'module-proof-limit')
        charge(proof['config'])
        for row in proof['history']: charge(row)
    need(type(e['admissions']) is list and len(e['admissions'])<=8 and (not nested or not e['admissions']),'admission-proof-limit')
    for proof in e['admissions']:
        need(type(proof) is dict and set(proof)=={'config','history','receipt'},'admission-proof-shape')
        need(type(proof['history']) is list and 0<len(proof['history'])<=16,'admission-history-limit')
        charge(proof['config']); charge(proof['receipt'])
        for row in proof['history']: total += bounded(row,True)
    need(total<=8*1024*1024,'envelope-size')
    return total


class Schemas:
    def __init__(self):
        data=common.read_json(ROOT/'schemas/test_qualification.schema.json')
        need(data.get('$id')=='urn:veronica:ct44:unissued:test-qualification' and data.get('$schema')==common.DIALECT,'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format','$dynamicRef','$dynamicAnchor')),'schema-feature')
                if '$ref' in x: need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'],'schema-reference')
                for v in x.values(): inspect(v)
            elif type(x) is list:
                for v in x: inspect(v)
        inspect(data); c.Draft202012Validator.check_schema(data)
        registry=c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'],c.Resource.from_contents(data))
        self.validator=c.Draft202012Validator(data,registry=registry)
    def check(self,value,definition):
        if definition=='envelope': bounded(value)
        else: common.json_value(value)
        def strict(x):
            need(type(x) is not float,'integer-only')
            if type(x) is dict:
                if set(x)=={'kind','id','revision','digest'}: common.identity_parts(['ct44.ref',x['kind'],x['id'],x['revision']])
                for k,v in x.items():
                    if k in ('id','owner_id','epoch','idempotency','reason') and type(v) is str:
                        common.identity_parts(['ct44.label',k,v]); need(v not in ('*','latest','current'),'implicit-identity')
                    strict(v)
            elif type(x) is list:
                for v in x: strict(v)
        strict(value)
        need(definition in self.validator.schema['$defs'],'schema-definition')
        validator=self.validator.evolve(schema={'$ref':self.validator.schema['$id']+'#/$defs/'+definition})
        need(next(validator.iter_errors(value),None) is None,'schema')


class SimulatedCrash(RuntimeError):
    def __init__(self,committed): self.committed=committed; super().__init__('response lost' if committed else 'pre-commit failure')


class Model:
    def __init__(self,config,history=(),schemas=None):
        self.schemas=schemas or Schemas(); self.schemas.check(config,'config')
        need(config['inputs']==contract_inputs(),'architecture-contract-inputs')
        lineage=c.reuse.Snapshot(config['lineage'],c.reuse.Schemas()); lineage.scope(config['scope']); lineage.actor(config['actor'])
        need(config['scope']['kind']=='principal' and lineage.actor_scope(config['actor'])==config['scope'],'actor-scope')
        need(config['capability']['lineage']==config['lineage'],'capability-lineage')
        p.Database(config['provider'],config['capability'],p.Schemas())
        for field,kind in dict(resource='test-resource',policy='test-qualification-policy',clock='clock').items():
            need(config[field]['kind']==kind,'config-kind')
        self.config=copy.deepcopy(config); self.config_digest=c.digest(config); self.owner=OWNERS[config['authority']]
        self._records={}; self._bindings={}; self._history=[]; self._replays={}; self._head=None; self._now=0; self._bytes=0
        self._guard_heads={}; self._sources={}; self._source_outcomes={}; self._source_subjects={}; self._input_cut=[]
        self._admission=None; self._pending=None; self._qualification=None; self._executions=set(); self._cleanup=None
        self._module_identity=None; self._module_history=[]; self._current_inputs={}; self._report_history=[]
        self._admission_histories={}; self._surface=None; self._reconciliations={}
        for ref in c.walk_refs(config): self._bind(ref)
        need(type(history) in (list,tuple) and len(history)<=16,'history-limit')
        for e in history:
            before=len(self._history); self._execute(e); need(len(self._history)==before+1,'duplicate-history-command')
    def _view(self): return {k:v for k,v in self.__dict__.items() if k!='schemas'}
    def _integrity(self): need(same(self._view(),Model(self.config,self._history,self.schemas)._view()),'owned-state-integrity')
    def snapshot(self): self._integrity(); return copy.deepcopy(self._view())
    def history(self): self._integrity(); return copy.deepcopy(self._history)
    def resolve(self,ref,kind=None): self._integrity(); return copy.deepcopy(self._resolve(ref,kind))
    def _resolve(self,ref,kind=None):
        self.schemas.check(ref,'ref'); row=self._records.get(c.key(ref))
        need(row is not None and same(row['ref'],ref) and (kind is None or ref['kind']==kind),'owned-reference')
        return row['payload']
    def _bind(self,ref):
        self.schemas.check(ref,'ref'); old=self._bindings.get(c.key(ref))
        need(old is None or old==ref['digest'],'reference-rebind'); self._bindings[c.key(ref)]=ref['digest']
    def _bind_proof(self,proof):
        # CT39's verified private owner tokens have a different adapter namespace.
        # Domain references still share the exact identity/Digest continuity map.
        for ref in c.walk_refs(proof):
            if ref['kind']=='input-authority' and ref['revision']=='1' and ref['digest']==c.digest(['ct39.protected-owner',ref['id']]): continue
            self._bind(ref)
    def _store(self,row):
        self.schemas.check(row,'record'); ref=row['ref']
        need(same(row,c.record(ref['kind'],ref['id'],row['payload'],ref['revision'])),'record-digest')
        for ref in c.walk_refs(row): self._bind(ref)
        ref=row['ref']; old=self._records.get(c.key(ref)); need(old is None or same(old,row),'record-conflict')
        self._records[c.key(ref)]=copy.deepcopy(row); need(len(self._records)<=1536,'fact-limit'); return copy.deepcopy(ref)
    def _append(self,kind,body,q):
        return self._store(c.record(kind,c.digest(['ct44',self.config_digest,kind,q['idempotency']]),body))
    def _decision(self,kind,q,outcome,**extra):
        return self._append(kind,dict(issuer=self.owner,actor=q['actor'],scope=q['scope'],purpose=q['purpose'],
            action=q['action'],request_digest=command_digest(self.config_digest,q),inputs=copy.deepcopy(self._input_cut),
            proof_cut=q['proof_cut'],outcome=outcome,**extra),q)
    def source_subject(self,role,q):
        if role=='authorization': return dict(command=command_digest(self.config_digest,q))
        return dict(action=q['action'],data=q['data'],proof_cut=q['proof_cut'],actor=q['actor'],scope=q['scope'],purpose=q['purpose'])
    def _guards(self,e):
        q=e['request']; required=roles(q['action']); verdicts={}
        for row in e['guards']:
            g=row['payload']; self.schemas.check(g,'guard'); role=g['role']
            need(role in required and role not in verdicts,'guard-role-closure'); auth=authority(role)
            need(g['authority']==auth and g['issuer']==auth['id'],'guard-owner')
            need(g['config_digest']==self.config_digest and g['command_digest']==command_digest(self.config_digest,q) and g['purpose']==q['purpose'],'guard-binding')
            head=self._guard_heads.get(role)
            need(g['previous']==head and row['ref']['kind']=='test-qualification-input' and row['ref']['id']==c.digest(['ct44.input',self.config_digest,role])
                and int(row['ref']['revision'])==(int(head['revision'])+1 if head else 1),'guard-current-chain')
            source=g['source']; need(source['kind']=='test-'+role+'-input' and source['id']==c.digest(['ct44.source',self.config_digest,role]),'source-identity')
            need(g['observed_at']<g['expires_at'],'guard-validity'); key=(role,c.key(source)); subject=self.source_subject(role,q)
            known=self._source_subjects.get(key); need(known is None or same(known,subject),'source-subject-rebind')
            self._source_subjects[key]=copy.deepcopy(subject)
            known=self._source_outcomes.get(c.key(source)); need(known is None or known==g['outcome'],'source-equivocation')
            prior=self._sources.get(role); stale=prior is not None and int(source['revision'])<int(prior['revision'])
            verdicts[role]='unknown' if stale or not g['observed_at']<=self._now<g['expires_at'] else g['outcome']
            self._store(row); self._guard_heads[role]=row['ref']; self._source_outcomes[c.key(source)]=g['outcome']
            if not stale: self._sources[role]=source
        for role in required: verdicts.setdefault(role,'unknown')
        return list(verdicts.values())
    def _current(self,ref):
        key=c.slot(ref); prior=self._current_inputs.get(key)
        if prior is not None and int(ref['revision'])<int(prior['revision']): return False
        self._current_inputs[key]=copy.deepcopy(ref); return True
    def _profile(self,surface):
        db=cap.Database(self.config['capability'],cap.Schemas()); ns=cap.compound(db,surface)
        db.lineage.contraction(cap.scope(db,ns['scope'])['value'],self.config['scope'])
    def _configuration(self,row,surface):
        body=row['payload']; up.Schemas().check(body,'configuration'); need(row['ref']['kind']=='provider-configuration','configuration-kind')
        self._store(row); need(body['scope']==self.config['scope'],'configuration-scope')
        db=p.Database(self.config['provider'],self.config['capability'],p.Schemas()); binding=p.binding(db,body['binding'])
        need(body['definition']==binding['definition'] and body['configuration_inputs']==binding['configurations'],'configuration-binding')
        need(body['profiles']==ordered([x['surface'] for x in binding['surfaces']]) and surface in body['profiles'],'configuration-profiles')
        db.cap.lineage.contraction(cap.scope(db.cap,binding['scope'])['value'],body['scope'])
        for field,kind in dict(endpoint='protected-endpoint',transport='protected-transport').items(): need(body[field]['kind']==kind,'configuration-protected-ref')
        need(body['credentials']==ordered(body['credentials']) and len({c.key(x['credential']) for x in body['credentials']})==len(body['credentials']),'credential-set')
        for item in body['credentials']: need(item['credential']['kind']=='credential-ref' and item['purpose']['kind']=='credential-purpose','credential-ref')
        if body['deployment']['kind']=='service':
            service=p.native(db,binding['service'],'external-provider-service')
            need(body['deployment']['integration']==service['integration'],'service-integration')
        else:
            for field,kind in dict(package='module-package',contract='contract-interface',module_configuration='module-configuration').items():
                need(body['deployment'][field]['kind']==kind,'package-deployment')
        return body,self._current(row['ref'])
    def _package(self,proof,body,subject):
        if body['deployment']['kind']=='service': need(proof is None,'unexpected-module-proof'); return True
        if proof is None: return False
        identity=c.digest(proof['config']); history=proof['history']
        need(self._module_identity in (None,identity),'module-identity-drift')
        need(len(history)>=len(self._module_history) and same(history[:len(self._module_history)],self._module_history),'module-history-rollback')
        try:
            model=m.Model(proof['config'],history)
            need(all(e['request']['action'] in ('define','package') for e in history),'admission-bootstrap-cycle')
            need(all(same(proof['config'][k],self.config[k]) for k in ('actor','scope','lineage')),'module-context')
            package=model._resolve(body['deployment']['package'],'module-package'); definition=model._resolve(package['definition'],'module-definition')
            need(all(x in definition['surfaces'] for x in body['profiles']),'module-profiles')
            need(body['deployment']['contract'] in definition['contract_interfaces'],'module-contract')
            need(subject['source']==package['source'] and subject['source_digest']==package['content_digest'],'package-source')
            need(subject['reviews']['license']==package['license'] and subject['reviews']['supply_chain']==package['supply_chain'],'package-review')
            # A stored rejected registration proposal is not a registered package.
            receipt=[model._resolve(x['result']['decision']) for x in model._replays.values()
                if x['envelope']['request']['action']=='package' and x['envelope']['request']['data']['package']['ref']==body['deployment']['package']]
            registered=any(x['outcome']=='registered' for x in receipt)
        except m.Rejection as error: common.reject(error.layer,'module-'+error.code)
        self._bind_proof(proof)
        self._module_identity=identity; self._module_history=copy.deepcopy(history)
        return registered
    def _subject(self,e):
        q=e['request']; row=q['data']['subject']; body=row['payload']; self.schemas.check(body,'subject')
        need(row['ref']['kind']=='restricted-test-subject' and row['ref']['id']==self.config['owner_id'],'subject-identity')
        need(body['scope']==self.config['scope'],'subject-scope'); self._profile(body['surface']); self._store(row)
        configuration,current=self._configuration(body['configuration'],body['surface'])
        for field,kind in dict(environment='environment-revision',fixture='test-fixture',test_purpose='test-purpose',test_data='synthetic-test-data',cleanup_owner='cleanup-owner',reconciliation_owner='reconciliation-owner').items(): need(body[field]['kind']==kind,'subject-reference-kind')
        for field,kind in dict(license='license-review',supply_chain='supply-chain-review',security='security-review').items(): need(body['reviews'][field]['kind']==kind,'review-kind')
        limits=body['limits']
        for field,kind in dict(resources='resource-limits',isolation='isolation-policy',data_policy='data-policy').items(): need(limits[field]['kind']==kind,'limit-reference-kind')
        need(body['source']['kind']==('package-source' if configuration['deployment']['kind']=='package' else 'integration-source'),'source-kind')
        valid=self._package(e['module'],configuration,body)
        environment_current=self._current(body['environment'])
        unknown=not current or not environment_current or self._now>=body['expires_at'] or not valid or self._pending is not None
        supported=limits['network']!='unrestricted' and limits['filesystem']!='unrestricted' and limits['credentials']!='unrestricted' and limits['max_bytes']>0 and limits['max_seconds']>0
        return body,('unknown' if unknown else 'permit' if supported and q['purpose']=='restricted-test' else 'refuse')
    @staticmethod
    def outcome(verdicts,positive,negative):
        return 'unresolved' if 'unknown' in verdicts else negative if 'refuse' in verdicts else positive
    def _test(self,e):
        q=e['request']; d=q['data']; verdicts=self._guards(e); body,verdict=self._subject(e); verdicts.append(verdict)
        if q['action']=='admit':
            need(d['previous']==self._admission,'admission-predecessor')
            result=self._decision('minimum-test-admission',q,self.outcome(verdicts,'admitted','denied'),
                subject=d['subject']['ref'],previous=self._admission,environment=body['environment'],expires_at=body['expires_at'],resource=self.config['resource'])
            self._admission=result; return result
        need(d['admission']==self._admission and self._admission is not None,'admission-current')
        issued=self._resolve(d['admission'],'minimum-test-admission'); need(issued['subject']==d['subject']['ref'],'admission-subject')
        if issued['outcome']!='admitted': verdicts.append('unknown' if issued['outcome']=='unresolved' else 'refuse')
        outcome=self.outcome(verdicts,'usable' if q['action']=='consume' else 'reserved','denied')
        if q['action']=='begin_test':
            need(d['execution']['kind']=='witness-execution' and c.key(d['execution']) not in self._executions,'execution-identity')
            if outcome=='reserved':
                self._pending=self._append('restricted-test-use-intent',dict(issuer=self.owner,admission=d['admission'],subject=d['subject']['ref'],
                    execution=d['execution'],environment=body['environment'],scope=q['scope'],resource=self.config['resource'],
                    cleanup_owner=body['cleanup_owner'],reconciliation_owner=body['reconciliation_owner']),q)
                self._executions.add(c.key(d['execution']))
        return self._decision('restricted-test-consumption',q,outcome,admission=d['admission'],subject=d['subject']['ref'],intent=self._pending)
    def _reconcile(self,e):
        q=e['request']; d=q['data']; verdicts=self._guards(e)
        need(self._pending is not None and d['intent']==self._pending,'pending-intent'); intent=self._resolve(self._pending,'restricted-test-use-intent')
        row=d['observation']; body=row['payload']; self.schemas.check(body,'cleanup')
        need(row['ref']['kind']=='test-cleanup-observation' and row['ref']['id']==c.digest(['ct44.cleanup',self.config['resource']]),'cleanup-identity')
        need(body['previous']==self._cleanup and int(row['ref']['revision'])==(int(self._cleanup['revision'])+1 if self._cleanup else 1),'cleanup-predecessor')
        need(all(body[k]==intent[k] for k in ('resource','execution','environment','scope','cleanup_owner','reconciliation_owner')) and body['intent']==self._pending,'cleanup-subject')
        need(body['observed_at']<body['expires_at'],'cleanup-validity')
        if body['reconciliation'] is not None:
            need(body['reconciliation']['kind']=='cleanup-reconciliation','reconciliation-kind')
            key=c.key(body['reconciliation']); binding={k:body[k] for k in ('intent','execution','environment','resource','scope','cleanup_owner','reconciliation_owner','cleanup','effects')}
            known=self._reconciliations.get(key); need(known is None or same(known,binding),'reconciliation-rebind')
            self._reconciliations[key]=copy.deepcopy(binding)
        self._store(row); self._cleanup=row['ref']
        if body['cleanup']!='complete' or body['effects']!='converged' or body['reconciliation'] is None or not body['observed_at']<=self._now<body['expires_at']: verdicts.append('unknown')
        if q['purpose']!='restricted-test': verdicts.append('refuse')
        result=self._decision('restricted-test-reconciliation',q,self.outcome(verdicts,'reconciled','denied'),intent=self._pending,observation=row['ref'])
        if self._resolve(result)['outcome']=='reconciled': self._pending=None
        return result
    def _admission_proof(self,proof,report,q):
        cfg=proof['config']; history=proof['history']; identity=c.digest(cfg); prior=self._admission_histories.get(identity,[])
        self.schemas.check(cfg,'config')
        need(cfg['authority']=='admission' and same(cfg['scope'],self.config['scope']) and same(cfg['actor'],self.config['actor']),'admission-proof-context')
        need(len(history)>=len(prior) and same(history[:len(prior)],prior),'admission-history-rollback')
        model=Model(cfg,history); tail=history[-1]['request']; need(tail['action']=='consume','admission-fresh-consume')
        actual=model._replays[tail['idempotency']]['result']; need(same(proof['receipt'],actual) and actual['current']==model._head,'admission-current-receipt')
        decision=model._resolve(actual['decision']); issued=model._resolve(report['admission'],'minimum-test-admission')
        need(report['admission']==model._admission and decision['admission']==report['admission'],'report-admission-current')
        subject=model._resolve(issued['subject'],'restricted-test-subject')
        need(report['surface']==subject['surface'] and report['environment']==subject['environment'] and report['fixture']==subject['fixture'],'report-admission-binding')
        need(report['configuration']==subject['configuration']['ref'] and report['subject_source']==subject['source'] and report['source_digest']==subject['source_digest'],'report-source-configuration')
        intents=[row for row in model._records.values() if row['ref']['kind']=='restricted-test-use-intent'
            and row['payload']['execution']==report['execution']]
        need(len(intents)==1,'report-execution-intent'); intent=intents[0]
        need(intent['payload']['admission']==report['admission'] and intent['payload']['subject']==issued['subject']
            and intent['payload']['environment']==report['environment'] and intent['payload']['scope']==q['scope'],'report-execution-binding')
        reconciled=[row['payload'] for row in model._records.values() if row['ref']['kind']=='restricted-test-reconciliation'
            and row['payload']['intent']==intent['ref'] and row['payload']['outcome']=='reconciled']
        need(len(reconciled)==1,'report-execution-cleanup')
        cleanup=model._resolve(reconciled[0]['observation'],'test-cleanup-observation')
        need(cleanup['execution']==report['execution'] and cleanup['cleanup']=='complete' and cleanup['effects']=='converged','report-cleanup-binding')
        self._admission_histories[identity]=copy.deepcopy(history)
        self._bind_proof(proof)
        return decision['outcome']=='usable' and model._pending is None and model._now==q['now']
    def _qualify(self,e):
        q=e['request']; d=q['data']; verdicts=self._guards(e)
        need(d['previous']==self._qualification,'qualification-predecessor'); self._profile(d['surface'])
        need(self._surface is None or same(self._surface,d['surface']),'qualification-surface-drift'); self._surface=copy.deepcopy(d['surface'])
        rows=d['reports']; prior=self._report_history
        need(len(rows)>=len(prior) and same(rows[:len(prior)],prior),'report-history-rollback')
        need(len(e['admissions'])==len(rows),'report-admission-closure')
        need(len({c.key(row['ref']) for row in rows})==len(rows),'duplicate-report')
        reports=[]
        for row,proof in zip(rows,e['admissions']):
            report=row['payload']; self.schemas.check(report,'report'); need(row['ref']['kind']=='exploratory-witness-report','report-kind')
            need(report['surface']==d['surface'],'report-surface')
            for field,kind in dict(implementation='implementation-revision',source='implementation-source',build='implementation-build',dependencies='implementation-dependencies',engine='runtime-engine',state_model='state-model',lifetime_model='lifetime-model',adapter='adapter-mapping',consumer='normalized-consumer',contract='contract-semantics',environment='environment-revision',fixture='test-fixture',execution='witness-execution',evidence='evidence-bundle').items(): need(report[field]['kind']==kind,'report-reference-kind')
            need(report['observed_at']<report['expires_at'],'report-validity'); self._store(row)
            if not self._admission_proof(proof,report,q) or not report['observed_at']<=self._now<report['expires_at'] or report['cleanup']!='complete': verdicts.append('unknown')
            if report['implementation_type']!='real-thin': verdicts.append('refuse')
            if report['comparison'] is None or not report['results']: verdicts.append('unknown')
            else: need(report['comparison']['kind']=='environment-comparison','comparison-kind')
            results=report['results']; need(len({c.key(x['obligation']) for x in results})==len(results),'duplicate-obligation')
            for result in results:
                need(result['obligation']['kind']=='witness-obligation' and result['evidence']['kind']=='evidence-item','result-reference-kind')
                if result['applicability']=='not-applicable':
                    if result['rule'] is None: verdicts.append('unknown')
                    else: need(result['rule']['kind']=='accepted-applicability-rule','applicability-rule-kind')
                elif result['applicability']=='unresolved' or result['verdict']=='unresolved': verdicts.append('unknown')
                elif result['verdict']=='failed': verdicts.append('refuse')
            reports.append(report)
        if reports:
            implementations={c.key(r['implementation']) for r in reports}
            if len(implementations)!=2: verdicts.append('unknown' if len(implementations)<2 else 'refuse')
            by_impl={}
            for report in reports:
                ident=c.key(report['implementation']); binding={k:report[k] for k in ('source','subject_source','source_digest','configuration','build','dependencies','engine','state_model','lifetime_model','adapter','consumer','contract','environment','comparison')}
                need(ident not in by_impl or same(by_impl[ident],binding),'implementation-rebind'); by_impl[ident]=binding
            if len(by_impl)==2:
                left,right=by_impl.values()
                if left['engine']==right['engine'] or left['consumer']!=right['consumer'] or left['contract']!=right['contract']: verdicts.append('refuse')
                if left['comparison']!=right['comparison']: verdicts.append('unknown')
            need(len({c.key(r['execution']) for r in reports})==len(reports),'execution-reuse')
        self._report_history=copy.deepcopy(rows)
        # No selected public target exists in this accepted revision. Optional
        # exploratory reports never create extension applicability or a candidate.
        verdicts.append('refuse')
        result=self._decision('extension-port-qualification',q,self.outcome(verdicts,'qualified','rejected'),
            previous=self._qualification,surface=d['surface'],target_baseline=target_baseline(),reason='not-selected' if 'unknown' not in verdicts else 'incomplete-current-inputs',
            exploratory_reports=[x['ref'] for x in rows],extension_witness_rows=[],candidate=None)
        self._qualification=result; return result
    def _execute(self,e):
        self.schemas.check(e,'envelope'); q=e['request']; self.schemas.check(q['data'],q['action'])
        for row in e['guards']: self.schemas.check(row['payload'],'guard')
        need(q['issuer']==self.owner and (q['action']=='qualify')==(self.config['authority']=='qualification'),'owner-action')
        need(not e['admissions'] or q['action']=='qualify','unexpected-admission-proof')
        need(e['module'] is None or q['action'] in ('admit','consume','begin_test'),'unexpected-module-proof')
        need(q['inputs']==ordered([dict(role=x['payload']['role'],source=x['payload']['source']) for x in e['guards']]),'request-input-cut')
        need(q['proof_cut']==proof_cut(e),'proof-cut-binding')
        old=self._replays.get(q['idempotency'])
        if old is not None: need(same(e,old['envelope']),'idempotency-payload-conflict'); return copy.deepcopy(old['result'])
        size=bounded(e); need(len(self._history)<16 and self._bytes+size<=32*1024*1024,'history-limit')
        for k in ('actor','scope','policy','clock','epoch'): need(same(q[k],self.config[k]),'request-binding')
        need(q['expected']==self._head,'expected-current'); need(q['now']>=self._now,'clock-rollback'); self._now=q['now']
        for ref in c.walk_refs(q): self._bind(ref)
        self._input_cut=ordered([x['ref'] for x in e['guards']])
        decision=self._qualify(e) if q['action']=='qualify' else self._reconcile(e) if q['action']=='reconcile' else self._test(e)
        publication=self._append('test-qualification-publication-intent',dict(issuer=self.owner,decision=decision,delivery='untransported',request_digest=command_digest(self.config_digest,q)),q)
        self._head=self._append('test-qualification-command',dict(issuer=self.owner,config=self.config_digest,previous=self._head,request=q,inputs=self._input_cut,decision=decision,publication=publication),q)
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
        self._integrity(); return copy.deepcopy(dict(admission=self._admission,pending=self._pending,qualification=self._qualification,**NO_GRANTS))


SOURCE_SPEC = (('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83', '## Scope and authority', '## Module content and installation'), ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83', '## Restricted test admission, qualification and formal governance', '## Disposition of previously deferred BP02 concerns'), ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83', '## Explicit initial public-target baseline', None), ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', 'e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d', '## Capability Port/Profile identity', '## Compatible evolution'), ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', 'e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d', '## Capability scope binding', '## Artifact identity lineage lifecycle and eligibility'), ('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '### Common canonical rules', '## Contract stability boundary'), ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md', '138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25', '### Writer exclusion rules', '## Failure convergence matrix'), ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '## Authorization lineage and contraction', '## Approval and control boundary'), ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '## Credential identity reference and grant', '## Ownership and deferred surface'), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Immutable append and versioned-current discipline', '## Publication and incoming application'), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Dispatch knowledge and external side effects', '## Resource lifecycle, Lease, fencing, and time'), ('10_KERNEL_WITNESS_AND_EVALUATION.md', '29af5e73c5b7c2cba866aa4f069414090c08e5eef353954e3e65bcedf3a3b803', '## Authority and scope', '## Post-freeze scenario and product Evaluation'), ('11_ARCHITECTURE_ACCEPTANCE.md', '270da38d347071662f9e21be49341cd9860b6ff0ee8c9763136811e050af36d2', '## Assessment environment ownership and exact matching', '## Gate definitions, applicability and results'), ('11_ARCHITECTURE_ACCEPTANCE.md', '270da38d347071662f9e21be49341cd9860b6ff0ee8c9763136811e050af36d2', '## Evidence integrity, authenticity and current use', '## Closed Gate catalog and directed dependencies'), ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP02R3-003-R1 -->', '<!-- ADR-CANONICAL-END:ADR-BP02R3-003-R1 -->'))


def check_source():
    rows=[]
    for name,sha,start,end in SOURCE_SPEC:
        raw=launcher.checked(launcher.BLUEPRINT/name,sha).decode()
        content=start+raw.split(start,1)[1]
        if end is not None: content=content.split(end,1)[0]
        rows.append(dict(member=name,sha256=sha,start=start,end=end,content=content))
    need(common.read_json(ROOT/'catalog.json')==dict(revision=launcher.REVISION,sources=rows),'source-projection-drift')


if __name__=='__main__':
    import sys
    parser=argparse.ArgumentParser(); parser.add_argument('--self-test',action='store_true',required=True); parser.parse_args()
    check_source(); sys.path.insert(0,str(ROOT/'tests'))
    from test_test_qualification_contract import run_cases
    print(json.dumps(run_cases(),sort_keys=True))
