"""Finite protected issuer/policy observations, never real authentication."""
import copy
import socket
import unittest
from unittest.mock import patch
import validate_admission as v
c, x = v.c, v.execution
SCHEMAS = v.Schemas()
FIELDS = ('business_application', 'client_application', 'tenant', 'principal')


def identity(kind, name='one'):
    return ['ct02.fixture.' + kind, 'fixture.owner', kind + '-' + name]


def scope(name='one'):
    return dict(kind='principal', **{k: identity(k, name) for k in FIELDS})


def actor(name='one'):
    return dict(scope(name), kind='tenant_principal')


def ext(kind, name='fixture'):
    return dict(kind=kind, id=name, revision='1', digest=c.digest([kind, name]))


def caps(name='one'):
    return [dict(port=ext('port', name), profile=ext('profile', name), lifecycle=ext('capability-lifecycle', name))]


def lineage():
    kinds = [*FIELDS, 'client_application_service_principal', 'veronica_service_actor']
    nodes, actors = [], []
    for suffix in ('one', 'two'):
        for i, kind in enumerate(FIELDS):
            n=dict(kind=kind, identity=identity(kind, suffix))
            if i: n['parent']=identity(FIELDS[i-1], suffix)
            nodes.append(n)
        nodes.append(dict(kind='client_application_service_principal',identity=identity('client_application_service_principal',suffix),parent=identity('client_application',suffix)))
        actors.extend([dict(kind='tenant_principal',identity=identity('principal',suffix)),dict(kind='client_application_service_principal',identity=identity('client_application_service_principal',suffix))])
    return dict(namespace_owners={k:['fixture.owner'] for k in kinds},nodes=nodes,authenticated_actors=actors,governed_services=[],retired=[])


def service_actor():
    return dict(kind='client_application_service_principal', business_application=identity('business_application'),
                client_application=identity('client_application'),service_principal=identity('client_application_service_principal'))


class Builder:
    def __init__(self):
        self.records,self.current,self.sequence=[],[],0
        self.lineage=lineage(); self.now=10; self.actor=actor()
        self.planned=dict(kind='PlannedTargetRef',target_type='ct14.fixture.workorder',identity=['ct14.fixture.workorder','fixture.owner','one'])
        self.projection=self.admission=self.policy=None
        base=dict(issuer=identity('business_application'),scope=scope(),valid_from=0,expires_at=100)
        self.inputs={k:self.add(k,k,dict(base,purpose='admitted-purpose',capabilities=caps())) for k in ('intent','grant')}
        for k in ('intent','grant'):
            self.inputs[k+'_status']=self.add('status',k+'-status',dict(base,subject=self.inputs[k],state='active'))
        self.inputs['issuer']=self.add('issuer','business',dict(business_application=identity('business_application'),state='active',valid_from=0,expires_at=100))
        self.verify()

    def add(self, kind, name, payload, revision='1'):
        row=c.record(kind,name,payload,revision); self.records.append(row)
        self.current=[r for r in self.current if c.slot(r)!=c.slot(row['ref'])]+[row['ref']]
        return row['ref']

    def body(self, ref):
        return copy.deepcopy(next(r['payload'] for r in self.records if r['ref']==ref))

    def advance(self, ref, **changes):
        return self.add(ref['kind'],ref['id'],dict(self.body(ref),**changes),str(int(ref['revision'])+1))

    def verify(self, **changes):
        p=dict(issuer='BP03-verifier',inputs=copy.deepcopy(self.inputs),scope=scope(),lineage_digest=c.digest(self.lineage),
            result='verified',reason='protected fixture issuer validation',attestation=ext('protected-verification',str(len(self.records))),
            observed_at=self.now,valid_from=0,expires_at=100)
        p.update(changes)
        revision=str(1+len([r for r in self.records if r['ref']['kind']=='verification']))
        self.verification=self.add('verification','verification',p,revision)

    def sign(self, e):
        e=copy.deepcopy(e);e['request']['input_cut']=v.input_cut(e['database']);e['payload_digest']=c.digest(e['request']);return e

    def envelope(self, op='project', **fields):
        self.sequence+=1
        q=dict(operation=op,issuer='BP01' if op=='create' else 'BP03',idempotency='request-'+str(self.sequence),actor=self.actor,
               scope=scope(),now=self.now)
        if op=='project': q.update(inputs=self.inputs,verification=self.verification,expected=self.projection)
        elif op=='admit': q.update(projection=self.projection,policy=self.policy,planned=self.planned,purpose='admitted-purpose',capabilities=caps(),expected=None)
        else: q.update(admission=self.admission,planned=self.planned,execution=self.creation(),expected=None)
        q.update(fields)
        db=dict(records=self.records,current=self.current,lineage=self.lineage)
        return self.sign(dict(database=db,request=q))

    def project(self, model):
        result=model.apply(self.envelope());self.projection=result['projection'];return result

    def set_policy(self, **changes):
        p=dict(issuer='BP03',scope=scope(),actor=self.actor,planned=self.planned,projection=self.projection,purpose='admitted-purpose',
               capabilities=caps(),effect='allow',reason='protected fixture policy',valid_from=0,expires_at=100)
        p.update(changes)
        name='policy-'+self.planned['identity'][2]
        revision=str(1+len([r for r in self.records if r['ref']['kind']=='policy' and r['ref']['id']==name]))
        self.policy=self.add('policy',name,p,revision)

    def admit(self, model, **fields):
        result=model.apply(self.envelope('admit',**fields));self.admission=result['admission'];return result

    def creation(self, root='root', bad_role=None):
        criteria=dict(purpose='admitted-purpose',allow_no_result=True,child_roles=[])
        criteria=dict(ref=x.ref('criteria','criteria','1',criteria),**criteria)
        req=dict(idempotency='bp01-'+str(self.sequence),operation='wo.create',workorder=v.target_key(self.planned),run=root,peer=None,
            lineage=[c.digest(scope()[k]) for k in FIELDS],actor=c.digest(self.actor),control=None,expected=[],
            data=dict(criteria=criteria,grant=ext('grant'),accounting=ext('accounting'),cuts=[ext('cut')]),
            result_phases=[dict(kind='workorder',id=v.target_key(self.planned),phase='open'),dict(kind='run',id=root,phase='ready')])
        proofs=[]
        for role,issuer in [('handling','BP03'),('source_cuts','BP01'),('admission','BP03'),('grant','BP03'),('accounting','BP03'),('criteria','BP01')]:
            p=dict(role=role,issuer=issuer,request_digest=x.digest(req),current=True,status='unresolved' if role==bad_role else 'satisfied')
            proofs.append(dict(ref=x.ref('predicate','proof-'+str(self.sequence)+'-'+role,'1',p),**p))
        proofs[2]=v.admission_predicate(self.admission,req)
        decision=dict(issuer='BP01',request_digest=x.digest(req),current=True,disposition='permit',inputs=[p['ref'] for p in proofs])
        return dict(request=req,proofs=proofs,decision=dict(ref=x.ref('decision','decision-'+str(self.sequence),'1',decision),**decision))


def ready(admit=True):
    b,m=Builder(),v.Model(schemas=SCHEMAS)
    b.project(m);b.set_policy()
    if admit:b.admit(m)
    return b,m


CASE_METHODS={
    'verified-projection-before-bp01-creation':'test_positive_separate_owners',
    'cross-issuer-and-product-lineage':'test_cross_issuer_projection',
    'service-identity-no-invented-tenant':'test_service_invented_tenant',
    'stale-revoked-conflicting-source':'test_revoked_status_blocks_consumption',
    'same-idempotency-replay-and-conflict':'test_idempotency',
    'capacity-never-admission':'test_capacity_not_admission',
    'competing-identity-and-once-only-create':'test_once_only_creation',
    'policy-drift-and-unknown':'test_policy_drift',
    'recovery-and-omission-rollback':'test_known_newer_omission_rollback',
    'failed-bp01-creation-no-consumption':'test_failed_creation_no_claim',
}


class AdmissionTests(unittest.TestCase):
    def reject(self, model, e):
        before=model.snapshot(); history=model.history()
        with self.assertRaises(v.Rejection):model.apply(e)
        self.assertEqual(model.snapshot(),before);self.assertEqual(model.history(),history)

    def test_positive_separate_owners(self):
        b,m=ready()
        self.assertEqual(m.snapshot()['execution']['workorders'],{})
        p=m.resolve(b.projection,'projection-bundle')
        self.assertEqual([r['kind'] for r in p['snapshots']],['intent-snapshot','grant-snapshot','grant-status-snapshot'])
        for ref in p['snapshots']:
            body=m.resolve(ref,ref['kind']);self.assertEqual(body['verified_payload'],b.body(body['source']))
        result=m.apply(b.envelope('create'))
        self.assertTrue(result['fixture_workorder_created'])
        state=m.snapshot()['execution']['workorders'][v.target_key(b.planned)]
        self.assertEqual(state['workorder']['phase'],'open');self.assertEqual(state['runs']['root']['phase'],'ready')
        self.assertEqual(len(state['publications']),2)
        for k in v.NO_GRANTS:self.assertFalse(result[k])

    def test_cross_issuer_projection(self):
        b,m=Builder(),v.Model(schemas=SCHEMAS)
        b.inputs['grant']=b.advance(b.inputs['grant'],issuer=identity('business_application','two'));b.verify()
        self.reject(m,b.envelope())

    def test_cross_product_tenant_principal(self):
        for field in FIELDS:
            with self.subTest(field=field):
                b,m=Builder(),v.Model(schemas=SCHEMAS)
                s=scope();s[field]=identity(field,'two')
                b.inputs['intent']=b.advance(b.inputs['intent'],scope=s);b.verify();self.reject(m,b.envelope())

    def test_actor_substitution(self):
        b,m=ready(False)
        self.reject(m,b.envelope('admit',actor=actor('two')))

    def test_service_invented_tenant(self):
        b,m=Builder(),v.Model(schemas=SCHEMAS)
        self.reject(m,b.envelope(actor=dict(service_actor(),tenant=identity('tenant'))))

    def test_service_actor_valid_same_client(self):
        b,m=Builder(),v.Model(schemas=SCHEMAS);b.actor=service_actor()
        b.project(m);b.set_policy();self.assertEqual(b.admit(m)['outcome'],'admitted')
        self.assertTrue(m.apply(b.envelope('create'))['fixture_workorder_created'])

    def test_revoked_status_blocks_consumption(self):
        for field,state in [('grant_status','revoked'),('intent_status','superseded'),('issuer','revoked')]:
            with self.subTest(field=field):
                b,m=ready();old=m.snapshot()['records']
                b.inputs[field]=b.advance(b.inputs[field],state=state)
                self.reject(m,b.envelope('create'));self.assertEqual(m.snapshot()['records'],old)

    def test_unknown_status_no_projection(self):
        b,m=Builder(),v.Model(schemas=SCHEMAS)
        b.inputs['grant_status']=b.advance(b.inputs['grant_status'],state='unknown');b.verify();self.reject(m,b.envelope())

    def test_missing_status_unresolved(self):
        b,m=ready(False);b.current.remove(b.inputs['grant_status'])
        self.assertEqual(b.admit(m)['outcome'],'unresolved');self.reject(m,b.envelope('create'))

    def test_missing_source_row_unresolved(self):
        b,m=ready(False);b.current.remove(b.inputs['grant']);b.records=[r for r in b.records if r['ref']!=b.inputs['grant']]
        self.assertEqual(b.admit(m)['outcome'],'unresolved')

    def test_recency_cannot_restore_revoked_source(self):
        b,m=Builder(),v.Model(schemas=SCHEMAS)
        b.inputs['grant_status']=b.advance(b.inputs['grant_status'],state='revoked');b.now=99;b.verify();self.reject(m,b.envelope())

    def test_status_subject_binding(self):
        b,m=Builder(),v.Model(schemas=SCHEMAS)
        b.inputs['grant_status']=b.advance(b.inputs['grant_status'],subject=b.inputs['intent']);b.verify();self.reject(m,b.envelope())

    def test_expiry_at_boundary(self):
        b,m=ready();b.now=100;self.reject(m,b.envelope('create'))

    def test_future_verification(self):
        b,m=Builder(),v.Model(schemas=SCHEMAS);b.verify(observed_at=11);self.reject(m,b.envelope())

    def test_verification_exact_inputs(self):
        b,m=Builder(),v.Model(schemas=SCHEMAS)
        b.inputs['grant']=b.advance(b.inputs['grant'],purpose='different');self.reject(m,b.envelope())

    def test_verification_lineage_binding(self):
        b,m=Builder(),v.Model(schemas=SCHEMAS);b.verify(lineage_digest=c.digest('other'));self.reject(m,b.envelope())

    def test_verification_unknown(self):
        b,m=Builder(),v.Model(schemas=SCHEMAS);b.verify(result='unresolved');self.reject(m,b.envelope())

    def test_attestation_cannot_rebind(self):
        b,m=ready(False);old=b.body(b.verification);b.verify(attestation=old['attestation'],reason='other');self.reject(m,b.envelope())

    def test_semantic_current_conflicts(self):
        for kind,key in [('issuer','issuer'),('status','grant_status'),('verification',None),('policy',None)]:
            with self.subTest(kind=kind):
                b,m=ready(False);ref=b.inputs[key] if key else getattr(b,kind)
                p=b.body(ref)
                if kind=='verification':p['attestation']=ext('protected-verification','conflict')
                b.add(kind,'other-current',p)
                self.assertEqual(b.admit(m)['outcome'],'unresolved')

    def test_idempotency(self):
        b,m=ready(False);e=b.envelope('admit');first=m.apply(e);n=len(m.history())
        self.assertEqual(m.apply(e),first);self.assertEqual(len(m.history()),n)
        bad=copy.deepcopy(e);bad['request']['purpose']='other';self.reject(m,b.sign(bad))

    def test_replay_does_not_renew_time(self):
        b,m=ready(False);e=b.envelope('admit');r=m.apply(e);b.admission=r['admission']
        b.now=20;m.apply(b.envelope('create'))
        self.assertEqual(m.apply(e),r);self.assertEqual(m.snapshot()['now'],20)

    def test_competing_planned_identity(self):
        b,m=ready();self.reject(m,b.envelope('admit'))

    def test_negative_decision_not_overwritten(self):
        b,m=ready(False);b.set_policy(effect='deny');self.assertEqual(b.admit(m)['outcome'],'rejected')
        b.set_policy();self.reject(m,b.envelope('admit'));self.reject(m,b.envelope('create'))

    def test_unknown_policy_unresolved(self):
        b,m=ready(False);b.set_policy(effect='unknown');self.assertEqual(b.admit(m)['outcome'],'unresolved')

    def test_policy_drift(self):
        b,m=ready();b.set_policy(effect='deny');self.reject(m,b.envelope('create'))

    def test_policy_actor_or_target_substitution(self):
        for field,value in [('actor',actor('two')),('planned',dict(kind='PlannedTargetRef',target_type='ct14.fixture.workorder',identity=['ct14.fixture.workorder','fixture.owner','other']))]:
            b,m=ready(False);b.set_policy(**{field:value});self.assertEqual(b.admit(m)['outcome'],'unresolved')

    def test_no_capability_or_purpose_widening(self):
        for fields in [dict(capabilities=caps('different')),dict(purpose='different')]:
            b,m=ready(False);b.set_policy(**fields);self.assertEqual(b.admit(m,**fields)['outcome'],'rejected')

    def test_projection_cas(self):
        b,m=ready(False);first=b.projection
        e=b.envelope();b.project(m);self.reject(m,e)
        self.assertNotEqual(first,b.projection)

    def test_projection_successor_invalidates_admission(self):
        b,m=ready();b.project(m);self.reject(m,b.envelope('create'))

    def test_once_only_creation(self):
        b,m=ready();e=b.envelope('create');r=m.apply(e);before=m.snapshot()
        self.assertEqual(m.apply(e),r);self.assertEqual(m.snapshot(),before)
        self.reject(m,b.envelope('create'))

    def test_capacity_not_admission(self):
        b,m=ready(False);b.admission=ext('admission-decision','capacity-reservation');self.reject(m,b.envelope('create'))
        bad=b.envelope('admit');bad['request']['capacity_reservation']=ext('reservation');self.reject(m,b.sign(bad))

    def test_failed_creation_no_claim(self):
        b,m=ready();e=b.envelope('create',execution=b.creation(bad_role='accounting'))
        r=m.apply(e);self.assertFalse(r['fixture_workorder_created']);self.assertEqual(m.snapshot()['execution']['claims'],{})
        self.assertEqual(m.apply(e),r)
        self.assertTrue(m.apply(b.envelope('create'))['fixture_workorder_created'])

    def test_execution_exact_admission_mapping(self):
        b,m=ready();env=b.creation();env['proofs'][2]['ref']['id']='generic-admission'
        self.reject(m,b.envelope('create',execution=env))

    def test_execution_wrong_workorder_or_actor(self):
        for field,value in [('workorder','different'),('actor','different'),('lineage',['a','b','c','d'])]:
            b,m=ready();env=b.creation();env['request'][field]=value;self.reject(m,b.envelope('create',execution=env))

    def test_root_reuse_across_workorders(self):
        b,m=ready();m.apply(b.envelope('create'))
        b.planned['identity'][2]='two';b.set_policy();b.admit(m)
        self.reject(m,b.envelope('create'))
        self.assertTrue(m.apply(b.envelope('create',execution=b.creation(root='second-root')))['fixture_workorder_created'])

    def test_changed_source_payload_refused(self):
        b,m=ready(False);row=next(r for r in b.records if r['ref']==b.inputs['intent']);row['payload']['purpose']='forged'
        self.reject(m,b.envelope('admit'))

    def test_input_cut_and_payload_integrity(self):
        for field in ('input_cut','payload_digest'):
            b,m=ready(False);e=b.envelope('admit')
            if field=='input_cut':e['request'][field]=c.digest('other');e['payload_digest']=c.digest(e['request'])
            else:e[field]=c.digest('other')
            self.reject(m,e)

    def test_duplicate_current_ref(self):
        b,m=ready(False);b.current.append(b.inputs['grant']);self.reject(m,b.envelope('admit'))

    def test_known_newer_omission_rollback(self):
        for key in ('grant_status','issuer','verification','policy'):
            with self.subTest(key=key):
                b,m=ready();ref=b.inputs[key] if key in b.inputs else getattr(b,key)
                high=b.advance(ref)
                b.current.remove(high);b.current.append(ref)
                # Persist an unresolved admission on another target; this sees
                # the higher input without replacing the original admitted slot.
                old=copy.deepcopy(b.planned);b.planned['identity'][2]='unresolved'
                self.assertEqual(b.admit(m)['outcome'],'unresolved')
                b.records=[r for r in b.records if r['ref']!=high]
                b.planned=old;b.admission=m._admissions[v.target_key(old)]
                m=v.Model(m.history(),schemas=SCHEMAS)
                self.reject(m,b.envelope('create'))

    def test_conflicting_authority_identity_cannot_be_omitted(self):
        for kind,key in [('issuer','issuer'),('status','grant_status'),('verification',None),('policy',None)]:
            with self.subTest(kind=kind):
                b,m=ready();ref=b.inputs[key] if key else getattr(b,kind)
                p=b.body(ref)
                if kind=='verification':p['attestation']=ext('protected-verification','other-attestation')
                other=b.add(kind,'conflicting-authority',p)
                old=copy.deepcopy(b.planned);b.planned['identity'][2]='unresolved'
                self.assertEqual(b.admit(m)['outcome'],'unresolved')
                b.records=[r for r in b.records if r['ref']!=other];b.current.remove(other)
                b.planned=old;b.admission=m._admissions[v.target_key(old)]
                m=v.Model(m.history(),schemas=SCHEMAS)
                self.reject(m,b.envelope('create'))

    def test_failed_bp01_application_identity_persists(self):
        b,m=ready();failed=b.creation(bad_role='accounting')
        first=m.apply(b.envelope('create',execution=failed))
        self.assertFalse(first['fixture_workorder_created'])
        recovered=v.Model(m.history(),schemas=SCHEMAS)
        # New CT14 delivery identity cannot retry the same BP01 request as new.
        self.assertEqual(recovered.apply(b.envelope('create',execution=failed))['creation'],first['creation'])
        good=b.creation();good['request']['idempotency']=failed['request']['idempotency']
        self.reject(recovered,b.envelope('create',execution=good))

    def test_new_current_inputs_can_support_new_target(self):
        b,m=ready()
        b.inputs['grant_status']=b.advance(b.inputs['grant_status'])
        b.verify();b.project(m)
        b.planned['identity'][2]='new';b.set_policy();self.assertEqual(b.admit(m)['outcome'],'admitted')
        self.assertTrue(m.apply(b.envelope('create'))['fixture_workorder_created'])

    def test_each_bound_input_expiry_and_drift(self):
        for key in (*Builder().inputs,'verification','policy'):
            with self.subTest(key=key):
                b,m=ready();ref=b.inputs[key] if key in b.inputs else getattr(b,key)
                b.advance(ref,expires_at=10)
                self.reject(m,b.envelope('create'))

    def test_projection_never_mutates_source(self):
        b,m=Builder(),v.Model(schemas=SCHEMAS);before=copy.deepcopy(b.records);b.project(m)
        self.assertEqual(b.records,before)
        self.assertTrue(all(row['ref']['kind'] not in ('intent','grant','status','issuer') for row in m.snapshot()['records']))

    def test_malformed_execution_atomic_rejection(self):
        b,m=ready();self.reject(m,b.envelope('create',execution={}))

    def test_time_cannot_rollback(self):
        b,m=ready();b.now=9;self.reject(m,b.envelope('create'))

    def test_recovery_creation_and_replay(self):
        b,m=ready();e=b.envelope('create');r=m.apply(e)
        recovered=v.Model(m.history(),schemas=SCHEMAS)
        self.assertEqual(recovered.snapshot(),m.snapshot());self.assertEqual(recovered.apply(e),r)
        self.reject(recovered,b.envelope('create'))

    def test_detached_outputs_and_inputs(self):
        b,m=ready();before=m.snapshot();h=m.history();h.clear();s=m.snapshot();s['records'].clear()
        self.assertEqual(m.snapshot(),before)
        e=b.envelope('create');result=m.apply(e);result['records'].clear();e['request']['scope'].clear()
        self.assertTrue(m.snapshot()['execution']['workorders'])

    def test_strict_shape_and_limits(self):
        for change in ('unknown','bool','long','float'):
            b,m=Builder(),v.Model(schemas=SCHEMAS);e=b.envelope()
            if change=='unknown':e['request']['unexpected']=True
            elif change=='bool':e['request']['now']=True
            elif change=='float':e['request']['now']=1.1
            else:e['request']['idempotency']='a'*70000
            if change=='long':self.reject(m,e)
            else:self.reject(m,b.sign(e))

    def test_journal_duplicate_rejected(self):
        b,m=ready();h=m.history();h.append(h[-1])
        with self.assertRaises(v.Rejection):v.Model(h,schemas=SCHEMAS)

    def test_offline_sources_and_fixture_index(self):
        with patch.object(socket,'socket',side_effect=AssertionError('network forbidden')):
            v.check_source();b,m=ready();m.apply(b.envelope('create'))
        self.assertEqual(v.common.read_json(v.ROOT/'fixtures/cases.json')['cases'],list(CASE_METHODS))


def run_cases():
    suite=unittest.TestSuite(AdmissionTests(name) for name in CASE_METHODS.values())
    result=unittest.TestResult();suite.run(result)
    if not result.wasSuccessful():raise RuntimeError(str(result.errors+result.failures))
    return dict(scenarios=len(CASE_METHODS),passed=len(CASE_METHODS),operation_authorized=False,platform_gate=False)
