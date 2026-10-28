#!/usr/bin/env python3
"""CT45 finite formal admission boundary. No positive formal or deployment grant."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
PINS = {
    'run.py':'60b73c37f6c2b09e4a4ededeb199949e03971286950e2d8c73102dc5e6bed378',
    'validate_module_lifecycle.py':'5ceb3043c320a9ed94392bba7e6aada225d4b0876cbe69e344685006df14d1dd',
    'schemas/module_lifecycle.schema.json':'ce8d621e0a67944d1306a2a9578dff04b02f7bf4d38719175d65b196328a789a',
    'catalog.json':'a8c8d85f33890d806c6b6877ee60ef4ffed1a5bd3fd03a0924cd566a40fa7d09'}
for name, sha in PINS.items(): launcher.checked(ROOT.parent/'module_lifecycle_v1'/name, sha)
m = launcher.load_checked('_ct45_module', ROOT.parent/'module_lifecycle_v1/validate_module_lifecycle.py', PINS['validate_module_lifecycle.py'])
c, cap, common, need, Rejection = m.c, m.cap, m.common, m.need, m.Rejection
same, ordered = m.same, m.ordered
OWNER = 'BP02-FormalAdmission'
ROLE_OWNER = dict(authorization='BP03-Authorization', target_current='BP02-CapabilityGovernance',
    provenance='BP03-Provenance', license='BP03-Provenance', supply_chain='BP03-Provenance',
    security='BP03-Security', compatibility='BP02-CompatibilityQualification',
    environment='BP05-AssessmentEnvironment', evidence='BP05-EvidenceTrust',
    freeze='BP05-KernelFreeze', module_gate='BP05-ModuleAdmissionGate',
    support=OWNER, effects='BP04-ProviderConvergence', completeness=OWNER,
    module_current='BP02-ModuleLifecycle', provider_current='BP02-ProviderLifecycle')
ADMISSION_ROLES = ('authorization','target_current','provenance','license','supply_chain',
    'security','compatibility','environment','evidence','freeze','module_gate','support','effects')
SET_ROLES = ('authorization','target_current','environment','freeze','evidence','effects',
    'completeness','module_current','provider_current')
NO_GRANTS = {k:False for k in ('formal_admission','formal_set_issued','formal_set_current',
    'installation','enabling','provider_activation','operation_authorized','work_dispatched',
    'public_port_activated','qualification','kernel_obligations_waived','platform_gate',
    'contract_issued','business_use','deployment_approval','production_readiness','production_approval')}


def command_digest(config, request): return c.digest([config, request])
def roles(action): return list(ADMISSION_ROLES if action=='admit' else SET_ROLES)
def authority(role):
    owner=ROLE_OWNER[role]
    return dict(kind='input-authority',id=owner,revision='1',digest=c.digest(['ct45.protected-owner',owner]))
def target_baseline():
    return dict(blueprint_revision=launcher.REVISION,
        blueprint_digest='sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd',
        member='09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md',section='Explicit initial public-target baseline',members=[])
def check_targets(value): need(same(value,target_baseline()),'accepted-target-declaration')
def contract_inputs():
    hashes={}
    for name in ('run.py','validate_formal_admission.py','schemas/formal_admission.schema.json','catalog.json'):
        path=ROOT/name
        need(not any(x.is_symlink() for x in (path,*path.parents)) and path.is_file(),'contract-path')
        raw=path.read_bytes(); need(len(raw)<=1024*1024,'contract-size'); hashes[name]=hashlib.sha256(raw).hexdigest()
    return dict(blueprint_revision=launcher.REVISION,blueprint_digest=target_baseline()['blueprint_digest'],
        contract_revision='ct45-unissued-formal-admission-v1',contract_digest=c.digest(hashes))
def proof_cut(proof):
    if proof is None: return c.digest(None)
    return c.digest([c.digest(proof['config']),[c.digest(x) for x in proof['history']]])
def bounded(e):
    need(type(e) is dict and set(e)=={'request','guards','module'},'envelope-shape')
    total=0
    def charge(value):
        nonlocal total
        common.json_value(value); total+=len(common.canonical_json(value))
    charge(e['request']); charge(e['guards'])
    if e['module'] is not None:
        proof=e['module']; need(type(proof) is dict and set(proof)=={'config','history'},'module-proof-shape')
        need(type(proof['history']) is list and len(proof['history'])<=32,'module-proof-limit')
        charge(proof['config'])
        for row in proof['history']: charge(row)
    need(total<=4*1024*1024,'envelope-size'); return total


class Schemas:
    def __init__(self):
        data=common.read_json(ROOT/'schemas/formal_admission.schema.json')
        need(data.get('$id')=='urn:veronica:ct45:unissued:formal-admission' and data.get('$schema')==common.DIALECT,'schema-identity')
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
                if set(x)=={'kind','id','revision','digest'}: common.identity_parts(['ct45.ref',x['kind'],x['id'],x['revision']])
                for k,v in x.items():
                    if k in ('id','owner_id','epoch','idempotency') and type(v) is str:
                        common.identity_parts(['ct45.label',k,v]); need(v not in ('*','latest','current'),'implicit-identity')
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
        need(config['inputs']==contract_inputs(),'architecture-contract-inputs')
        lineage=c.reuse.Snapshot(config['lineage'],c.reuse.Schemas()); lineage.scope(config['scope']); lineage.actor(config['actor'])
        need(config['scope']['kind']=='principal' and lineage.actor_scope(config['actor'])==config['scope'],'actor-scope')
        need(config['capability']['lineage']==config['lineage'],'capability-lineage')
        cap.Database(config['capability'],cap.Schemas())
        need(config['policy']['kind']=='formal-admission-policy' and config['clock']['kind']=='clock','config-kind')
        self.config=copy.deepcopy(config); self.config_digest=c.digest(config)
        self._records={}; self._bindings={}; self._history=[]; self._replays={}; self._head=None; self._now=0; self._bytes=0
        self._guard_heads={}; self._sources={}; self._source_outcomes={}; self._source_subjects={}; self._input_cut=[]
        self._admission=None; self._proposal=None; self._module_identity=None; self._module_history=[]; self._current_inputs={}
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
        need(row is not None and same(row['ref'],ref) and (kind is None or ref['kind']==kind),'owned-reference'); return row['payload']
    def _bind(self,ref):
        self.schemas.check(ref,'ref'); old=self._bindings.get(c.key(ref))
        need(old is None or old==ref['digest'],'reference-rebind'); self._bindings[c.key(ref)]=ref['digest']
    def _store(self,row):
        self.schemas.check(row,'record'); ref=row['ref']
        need(same(row,c.record(ref['kind'],ref['id'],row['payload'],ref['revision'])),'record-digest')
        for x in c.walk_refs(row): self._bind(x)
        old=self._records.get(c.key(ref)); need(old is None or same(old,row),'record-conflict')
        self._records[c.key(ref)]=copy.deepcopy(row); need(len(self._records)<=1024,'fact-limit'); return copy.deepcopy(ref)
    def _append(self,kind,body,q): return self._store(c.record(kind,c.digest(['ct45',self.config_digest,kind,q['idempotency']]),body))
    def _decision(self,kind,q,**extra):
        return self._append(kind,dict(issuer=OWNER,actor=q['actor'],scope=q['scope'],purpose='formal',
            action=q['action'],request_digest=command_digest(self.config_digest,q),inputs=copy.deepcopy(self._input_cut),
            proof_cut=q['proof_cut'],outcome='unresolved',**extra),q)
    def source_subject(self,role,q):
        if role=='authorization': return dict(command=command_digest(self.config_digest,q))
        return dict(action=q['action'],data=q['data'],proof_cut=q['proof_cut'],targets=q['targets'],
            actor=q['actor'],scope=q['scope'],purpose=q['purpose'])
    def _guards(self,e):
        q=e['request']; required=roles(q['action']); verdicts={}
        for row in e['guards']:
            g=row['payload']; self.schemas.check(g,'guard'); role=g['role']
            need(role in required and role not in verdicts,'guard-role-closure'); auth=authority(role)
            need(g['authority']==auth and g['issuer']==auth['id'],'guard-owner')
            need(g['config_digest']==self.config_digest and g['command_digest']==command_digest(self.config_digest,q) and g['purpose']=='formal','guard-binding')
            head=self._guard_heads.get(role)
            need(g['previous']==head and row['ref']['kind']=='formal-admission-input' and row['ref']['id']==c.digest(['ct45.input',self.config_digest,role])
                and int(row['ref']['revision'])==(int(head['revision'])+1 if head else 1),'guard-current-chain')
            source=g['source']; need(source['kind']=='formal-'+role+'-input' and source['id']==c.digest(['ct45.source',self.config_digest,role]),'source-identity')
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
    def _current(self,ref):
        key=c.slot(ref); prior=self._current_inputs.get(key)
        if prior is not None and int(ref['revision'])<int(prior['revision']): return False
        self._current_inputs[key]=copy.deepcopy(ref); return True
    def _kinds(self,body,kinds):
        for field,kind in kinds.items():
            if body[field] is not None: need(body[field]['kind']==kind,'reference-kind-'+field)
    def _profiles(self,profiles):
        need(profiles==ordered(profiles) and len({c.digest(x) for x in profiles})==len(profiles),'profile-set')
        db=cap.Database(self.config['capability'],cap.Schemas())
        for surface in profiles:
            ns=cap.compound(db,surface); db.lineage.contraction(cap.scope(db,ns['scope'])['value'],self.config['scope'])
    def _package(self,proof,body):
        if proof is None: return False
        identity=c.digest(proof['config']); history=proof['history']
        need(self._module_identity in (None,identity),'module-identity-drift')
        need(len(history)>=len(self._module_history) and same(history[:len(self._module_history)],self._module_history),'module-history-rollback')
        model=m.Model(proof['config'],history)
        need(all(e['request']['action'] in ('define','package') for e in history),'package-registration-proof-only')
        need(all(same(proof['config'][k],self.config[k]) for k in ('actor','scope','lineage','capability')),'module-context')
        package=model._resolve(body['package'],'module-package'); definition=model._resolve(package['definition'],'module-definition')
        need(body['source']==package['source'] and body['content_digest']==package['content_digest'],'package-content')
        need(all(x in definition['surfaces'] for x in body['profiles']),'package-profiles')
        need(body['contract'] in definition['contract_interfaces'],'package-contract')
        need(body['reviews']['license']==package['license'] and body['reviews']['supply_chain']==package['supply_chain'],'package-reviews')
        need(body['upgrade_policy']==definition['upgrade_policy'] and body['exit_policy']==definition['exit_policy'],'package-policy')
        registered=any(model._resolve(x['result']['decision'])['outcome']=='registered'
            for x in model._replays.values() if x['envelope']['request']['action']=='package'
            and x['envelope']['request']['data']['package']['ref']==body['package'])
        for ref in c.walk_refs(proof):
            # Only verified CT39 adapter-private authority tokens have a distinct
            # namespace. All domain references retain global Digest continuity.
            if ref['kind']=='input-authority' and ref['revision']=='1' and ref['digest']==c.digest(['ct39.protected-owner',ref['id']]): continue
            self._bind(ref)
        self._module_identity=identity; self._module_history=copy.deepcopy(history); return registered
    def _admit(self,e,verdicts):
        q=e['request']; d=q['data']; row=d['subject']; body=row['payload']; self.schemas.check(body,'subject')
        need(d['previous']==self._admission,'admission-predecessor')
        need(row['ref']['kind']=='formal-admission-subject' and row['ref']['id']==self.config['owner_id'],'subject-identity')
        need(body['scope']==self.config['scope'],'subject-scope'); self._profiles(body['profiles'])
        self._kinds(body,dict(package='module-package',source='package-source',kernel='kernel-baseline',contract='contract-interface',
            freeze='kernel-freeze-decision',module_gate='module-admission-gate-result',environment='environment-revision',
            support_policy='module-support-policy',upgrade_policy='module-upgrade-policy',exit_policy='module-exit-policy'))
        self._kinds(body['reviews'],dict(license='license-review',supply_chain='supply-chain-review',security='security-review',compatibility='compatibility-review',evidence='evidence-bundle'))
        self._store(row)
        if not self._current(row['ref']): verdicts['subject']='unknown'
        if not self._package(e['module'],body): verdicts['package']='unknown'
        if self._now>=body['expires_at']: verdicts['expiry']='unknown'
        if body['profiles']: verdicts['public_profiles']='refuse'
        # BP05 verification is deliberately unavailable, not a caller-selectable flag.
        verdicts['freeze_contract']='unknown'; verdicts['module_gate_contract']='unknown'
        result=self._decision('formal-admission',q,previous=self._admission,subject=row['ref'],
            verdicts=verdicts,reasons=['bp05-freeze-contract-unavailable','bp05-module-admission-gate-contract-unavailable'])
        self._admission=result; return result
    def _proposal_body(self,row):
        body=row['payload']; self.schemas.check(body,'proposal')
        need(row['ref']['kind']=='formal-activation-set-proposal' and row['ref']['id']==self.config['owner_id'],'proposal-identity')
        need(body['scope']==self.config['scope'],'proposal-scope')
        self._kinds(body,dict(kernel='kernel-baseline',contract='contract-interface',freeze='kernel-freeze-decision',environment='environment-revision',application_closure='application-kernel-closure',requirements='activation-requirements'))
        members=body['members']; instances=[x['instance'] for x in members]
        need(instances==ordered(instances) and len({c.slot(x) for x in instances})==len(instances),'member-set')
        required=body['required_instances']
        if required is not None:
            need(required==ordered(required) and len({c.slot(x) for x in required})==len(required),'required-instance-set')
            need(required==instances,'incomplete-activation-set')
        decision_claims={}
        for member in members:
            self._kinds(member,dict(instance='provider-instance',package='module-package',admission='formal-admission'))
            deps=member['dependencies']; need(deps==ordered(deps) and len({c.slot(x) for x in deps})==len(deps),'dependency-set')
            for step,kind,owner in (('installation','module-decision',m.OWNER),('enabling','module-decision',m.OWNER),('configuration','provider-configuration-decision','BP02-ProviderLifecycle'),('activation','provider-activation-decision','BP02-ProviderLifecycle')):
                value=member[step]; need(value['ref']['kind']==kind and value['issuer']==owner,'chain-owner-kind')
                need(value['admission']==member['admission'] and value['package']==member['package'],'chain-admission-package')
                need(value['scope']==body['scope'] and value['environment']==body['environment'],'chain-scope-environment')
                for link,target in (('installation','installation'),('enabling','enabling'),('configuration_decision','configuration')):
                    if link in value and step!='installation':
                        expected=member[target]['installation'] if link=='installation' else member[target]['ref']
                        need(value[link]==expected,'chain-predecessor')
                slot=c.slot(value['ref']); known=decision_claims.get(slot)
                # Several Provider instances may depend on one exact Module
                # installation/enabling. Sharing cannot reinterpret that decision.
                need(known is None or same(known,value),'chain-decision-rebind')
                decision_claims[slot]=copy.deepcopy(value)
            self._kinds(member['installation'],dict(installation='module-installation'))
            cfg=member['configuration']; act=member['activation']
            self._kinds(cfg,dict(configuration='provider-configuration',binding='provider-binding'))
            need(act['instance']==member['instance'] and all(act[k]==cfg[k] for k in ('configuration','binding')),'activation-configuration-instance')
        return body
    def _set(self,e,verdicts):
        q=e['request']; d=q['data']
        if q['action']=='assemble':
            need(d['previous']==self._proposal,'proposal-predecessor'); row=d['proposal']; body=self._proposal_body(row)
            need(int(row['ref']['revision'])==(int(self._proposal['revision'])+1 if self._proposal else 1),'proposal-revision')
            self._store(row); current=self._current(row['ref']); self._proposal=row['ref']
        else:
            need(d['proposal']==self._proposal,'proposal-current')
            body=self._resolve(d['proposal'],'formal-activation-set-proposal'); row=dict(ref=d['proposal'],payload=body)
            self._proposal_body(row); current=self._current(row['ref'])
        if not current or self._now>=body['expires_at']: verdicts['proposal']='unknown'
        if any(body[k] is None for k in ('freeze','application_closure','requirements','required_instances')): verdicts['closure']='unknown'
        verdicts['freeze_contract']='unknown'; verdicts['formal_chain_verification']='unknown'
        return self._decision('formal-activation-set-observation',q,proposal=row['ref'],verdicts=verdicts,
            reasons=['bp05-freeze-contract-unavailable','formal-lifecycle-composition-unavailable'],formal_set=None)
    def _execute(self,e):
        self.schemas.check(e,'envelope'); q=e['request']; self.schemas.check(q['data'],q['action']); check_targets(q['targets'])
        for row in e['guards']: self.schemas.check(row['payload'],'guard')
        need(e['module'] is None or q['action']=='admit','unexpected-module-proof')
        need(q['inputs']==ordered([dict(role=x['payload']['role'],source=x['payload']['source']) for x in e['guards']]),'request-input-cut')
        need(q['proof_cut']==proof_cut(e['module']),'proof-cut-binding')
        old=self._replays.get(q['idempotency'])
        if old is not None: need(same(e,old['envelope']),'idempotency-payload-conflict'); return copy.deepcopy(old['result'])
        size=bounded(e); need(len(self._history)<16 and self._bytes+size<=32*1024*1024,'history-limit')
        for k in ('actor','scope','policy','clock','epoch'): need(same(q[k],self.config[k]),'request-binding')
        need(q['expected']==self._head,'expected-current'); need(q['now']>=self._now,'clock-rollback'); self._now=q['now']
        for ref in c.walk_refs(q): self._bind(ref)
        self._input_cut=ordered([x['ref'] for x in e['guards']]); verdicts=self._guards(e)
        decision=self._admit(e,verdicts) if q['action']=='admit' else self._set(e,verdicts)
        publication=self._append('formal-admission-publication-intent',dict(issuer=OWNER,decision=decision,delivery='untransported',request_digest=command_digest(self.config_digest,q)),q)
        self._head=self._append('formal-admission-command',dict(issuer=OWNER,config=self.config_digest,previous=self._head,request=q,inputs=self._input_cut,decision=decision,publication=publication),q)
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
        self._integrity(); return copy.deepcopy(dict(admission_observation=self._admission,proposal=self._proposal,formal_set=None,**NO_GRANTS))


SOURCE_SPEC = (('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83', '## Scope and authority', '## Module content and installation'), ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83', 'After Kernel freeze, Formal Module Admission Authority issues', '## Disposition of previously deferred BP02 concerns'), ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83', '## Explicit initial public-target baseline', None), ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', 'e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d', '## Capability Port/Profile identity', '## Compatible evolution'), ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', 'e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d', '## Capability scope binding', '## Artifact identity lineage lifecycle and eligibility'), ('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '### Common canonical rules', '## Contract stability boundary'), ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md', '138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25', '### Writer exclusion rules', '## Failure convergence matrix'), ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '## Authorization lineage and contraction', '## Approval and control boundary'), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Immutable append and versioned-current discipline', '## Publication and incoming application'), ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP02R3-003-R1 -->', '<!-- ADR-CANONICAL-END:ADR-BP02R3-003-R1 -->'), ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83', '## Disposition of previously deferred BP02 concerns', '## Explicit initial public-target baseline'), ('12_EXTENSION_AND_KERNEL_FREEZE.md', 'e9ee3c4ee353b1325493dc35939773d41c6d7c20be49682b805ced1ddfc6b8cb', '## Freeze eligibility is not activation', None), ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP02R3-004-R1 -->', '<!-- ADR-CANONICAL-END:ADR-BP02R3-004-R1 -->'), ('11_ARCHITECTURE_ACCEPTANCE.md', '270da38d347071662f9e21be49341cd9860b6ff0ee8c9763136811e050af36d2', '## Closed Gate subject branches', '## Runtime composition and architecture-completeness disposition'))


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
    from test_formal_admission_contract import run_cases
    print(json.dumps(run_cases(),sort_keys=True))
