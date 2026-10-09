"""Synthetic protected source/policy/evidence fixtures, never live permission."""
import copy
import socket
import unittest
from unittest.mock import patch
import validate_authorization as v
c = v.c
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


class CommercialBuilder:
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
        e=copy.deepcopy(e);e['request']['input_cut']=v.a.input_cut(e['database']);e['payload_digest']=c.digest(e['request']);return e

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



def limits():
    return dict(actions=['read', 'write'],targets=[ext('resource')],source_cuts=[ext('source-cut')],
                payload_digests=[c.digest('payload')],max_uses=5)


def boundary():
    return dict(limits(),capabilities=caps(),purpose='admitted-purpose',valid_from=0,expires_at=90)


class Builder:
    def __init__(self, missing=False):
        self.commercial=CommercialBuilder()
        if not missing:
            for kind in ('intent','grant'):
                self.commercial.inputs[kind]=self.commercial.advance(self.commercial.inputs[kind],authorization_boundary=limits())
                self.commercial.inputs[kind+'_status']=self.commercial.advance(self.commercial.inputs[kind+'_status'],subject=self.commercial.inputs[kind])
            self.commercial.verify()
        self.source=v.a.Model();self.commercial.project(self.source)
        self.projection=self.commercial.projection
        self.source_grant=self.source.resolve(self.projection,'projection-bundle')['snapshots'][1]
        self.base=v.base_digest(self.source.history())
        self.records,self.current,self.sequence,self.chains=[],[],0,{}
        self.now=10;self.actor=actor();self.scope=scope()
        self.wo=self.add('execution-workorder','workorder',dict(issuer='BP01',scope=scope(),state='open',valid_from=0,expires_at=100))
        self.root=self.add('execution-run','root',dict(issuer='BP01',scope=scope(),workorder=self.wo,parent=None,state='running',valid_from=0,expires_at=100))
        self.child=self.add('execution-run','child',dict(issuer='BP01',scope=scope(),workorder=self.wo,parent=self.root,state='running',valid_from=0,expires_at=100))
        self.wo_grant=self.root_grant=self.child_grant=self.decision=None
        self.op=self.add('requested-operation','operation',dict(issuer='BP02',scope=scope(),actor=actor(),workorder=self.wo,run=self.root,
            action='read',target=ext('resource'),payload_digest=c.digest('payload'),purpose='admitted-purpose',capability=caps()[0],source_cut=ext('source-cut'),units=1,
            approval_required=False,credential_required=False,state='proposed',valid_from=5,expires_at=80))

    def add(self,kind,name,payload):
        number=1+max([int(r['ref']['revision']) for r in self.records if r['ref']['kind']==kind and r['ref']['id']==name] or [0])
        row=c.record(kind,name,payload,str(number));self.records.append(row)
        self.current=[r for r in self.current if c.slot(r)!=c.slot(row['ref'])]+[row['ref']]
        return row['ref']

    def body(self,ref):return copy.deepcopy(next(r['payload'] for r in self.records if r['ref']==ref))
    def advance(self,ref,**fields):return self.add(ref['kind'],ref['id'],dict(self.body(ref),**fields))
    def db(self):
        b=self.commercial
        return copy.deepcopy(dict(records=self.records,current=self.current,commercial=dict(records=b.records,current=b.current,lineage=b.lineage)))
    def sign(self,e):
        e=copy.deepcopy(e);e['request']['input_cut']=v.input_cut(e['database'],self.base);e['payload_digest']=c.digest(e['request']);return e

    def envelope(self,op,**fields):
        self.sequence+=1
        policy_changes=fields.pop('policy_changes',{})
        q=dict(operation=op,issuer='BP04' if op=='consume' else 'BP03',idempotency='request-'+str(self.sequence),scope=self.scope,actor=self.actor,now=self.now)
        if op in ('workorder-grant','run-grant'):
            q.update(projection=self.projection,parent=self.source_grant if op=='workorder-grant' else self.wo_grant,workorder=self.wo,
                     run=None if op=='workorder-grant' else self.root,boundary=boundary(),expected=None)
        elif op=='authorize':q.update(subject=self.op,parent=self.root_grant,predicates=[],expected=self.decision)
        elif op=='consume':q.update(subject=self.op,decision=self.decision)
        else:q.update(subject=self.root_grant,expected=self.root_grant)
        q.update(fields)
        if op!='consume':
            key=c.digest(v.subject(q))
            body=dict(issuer='BP03',request_digest=key,effect='allow',approval_mode='not-required',credential_mode='not-required',reason='protected fixture policy',valid_from=0,expires_at=100)
            body.update(policy_changes)
            q['policy']=self.add('auth-policy',key,body)
            if op=='authorize':
                prior=[];refs=self.chains.get(c.key(q['parent']),[])
                inputs=c.digest(dict(chain=refs,operation=q['subject'],policy=q['policy'],source_base=self.base))
                for role,issuer in [('capability','BP02'),('handling','BP03'),('safety','BP03'),('budget','BP03'),('use','BP03')]:
                    body=dict(issuer=issuer,role=role,request_digest=key,inputs_digest=inputs,upstream=copy.deepcopy(prior),subject=q['subject'],outcome='satisfied',available_uses=5 if role=='use' else None,valid_from=0,expires_at=100)
                    prior.append(self.add('auth-predicate',key+'-'+role,body))
                q['predicates']=prior
        return self.sign(dict(database=self.db(),request=q))

    def issue(self,m,op,**fields):
        e=self.envelope(op,**fields);result=m.apply(e);ref=result['grant']
        parent=e['request']['parent']
        self.chains[c.key(ref)]=[ref]+([self.projection,self.source_grant] if op=='workorder-grant' else self.chains[c.key(parent)])
        return ref

    def authorize(self,m,**fields):
        result=m.apply(self.envelope('authorize',**fields));self.decision=result['decision'];return result


def ready(authorize=False,child=False,missing=False):
    b=Builder(missing);m=v.Model(b.source.history(),schemas=SCHEMAS)
    b.wo_grant=b.issue(m,'workorder-grant')
    b.root_grant=b.issue(m,'run-grant')
    if child:
        b.child_grant=b.issue(m,'run-grant',run=b.child,parent=b.root_grant)
        b.op=b.advance(b.op,run=b.child)
    if authorize:b.authorize(m,parent=b.child_grant if child else b.root_grant)
    return b,m


CASES={
 'exact-chain-and-consumption':'test_positive_chain',
 'child-is-strict-subset':'test_child_strict_subset',
 'all-grant-dimensions-contract':'test_grant_dimension_expansion',
 'all-operation-dimensions-contract':'test_operation_dimension_expansion',
 'missing-commercial-limits-not-wildcard':'test_missing_source_dimensions',
 'revocation-stops-new-consumption':'test_revoked_ancestor',
 'content-and-eligibility-not-final-permission':'test_predicate_not_authorization',
 'approval-and-credential-owner-boundaries':'test_required_later_owners',
 'grant-policy-owner-boundaries':'test_grant_policy_requires_later_owners',
 'revocation-policy-owner-boundaries':'test_revocation_policy_requires_later_owners',
 'current-policy-and-input-drift':'test_policy_drift',
 'historical-replay-is-not-dispatch':'test_replay_and_recovery',
 'hidden-newer-and-conflict-omission':'test_omission_high_water',
 'negative-successor-blocks-old-positive':'test_negative_successor',
}


class AuthorizationTests(unittest.TestCase):
    def reject(self,m,e):
        before=m.snapshot();h=m.history()
        with self.assertRaises(v.Rejection):m.apply(e)
        self.assertEqual(m.snapshot(),before);self.assertEqual(m.history(),h)

    def test_positive_chain(self):
        b,m=ready(True)
        self.assertEqual(m.resolve(b.decision,('authorization-decision',))['outcome'],'authorized')
        result=m.apply(b.envelope('consume'));self.assertTrue(result['fixture_authorization_consumable'])
        for field in v.NO_GRANTS:self.assertFalse(result[field])
        self.assertEqual(len(m.snapshot()['grants']),2)

    def test_child_strict_subset(self):
        b,m=ready();small=dict(boundary(),actions=['read'],max_uses=2,valid_from=5,expires_at=85)
        child=b.issue(m,'run-grant',run=b.child,parent=b.root_grant,boundary=small)
        b.op=b.advance(b.op,run=b.child)
        e=b.envelope('authorize',parent=child)
        ref=e['request']['predicates'][-1];new=b.advance(ref,available_uses=2)
        e['request']['predicates'][-1]=new;e['database']=b.db()
        r=m.apply(b.sign(e));self.assertEqual(r['outcome'],'authorized')
        b.decision=r['decision'];self.assertTrue(m.apply(b.envelope('consume'))['fixture_authorization_consumable'])

    def test_grant_dimension_expansion(self):
        changes=[dict(actions=['delete']),dict(targets=[ext('resource','other')]),dict(source_cuts=[ext('source-cut','other')]),
            dict(payload_digests=[c.digest('other')]),dict(max_uses=6),dict(capabilities=caps('other')),dict(purpose='other'),dict(valid_from=0,expires_at=101)]
        for change in changes:
            with self.subTest(change=change):
                b,m=ready();self.reject(m,b.envelope('run-grant',run=b.child,parent=b.root_grant,boundary=dict(boundary(),**change)))

    def test_root_cannot_expand_source(self):
        b=Builder();m=v.Model(b.source.history(),schemas=SCHEMAS)
        self.reject(m,b.envelope('workorder-grant',boundary=dict(boundary(),max_uses=6)))

    def test_operation_dimension_expansion(self):
        changes=[dict(action='delete'),dict(target=ext('resource','other')),dict(source_cut=ext('source-cut','other')),dict(payload_digest=c.digest('other')),
                 dict(purpose='other'),dict(capability=caps('other')[0]),dict(units=6),dict(expires_at=99)]
        for change in changes:
            with self.subTest(change=change):
                b,m=ready();b.op=b.advance(b.op,**change)
                self.assertEqual(b.authorize(m)['outcome'],'denied')
                self.reject(m,b.envelope('consume'))

    def test_missing_source_dimensions(self):
        b=Builder(missing=True);m=v.Model(b.source.history(),schemas=SCHEMAS)
        self.reject(m,b.envelope('workorder-grant'))
        # Earlier admission source shape still produces a valid projection.
        self.assertIsNotNone(b.projection)

    def test_source_extension_digest_protected(self):
        b=Builder();m=v.Model(b.source.history(),schemas=SCHEMAS)
        row=next(r for r in b.commercial.records if r['ref']==b.commercial.inputs['grant'])
        row['payload']['authorization_boundary']['max_uses']=100
        self.reject(m,b.envelope('workorder-grant'))

    def test_projection_substitution(self):
        b=Builder();m=v.Model(b.source.history(),schemas=SCHEMAS)
        self.reject(m,b.envelope('workorder-grant',projection=ext('projection-bundle','other')))

    def test_snapshot_substitution(self):
        b=Builder();m=v.Model(b.source.history(),schemas=SCHEMAS)
        self.reject(m,b.envelope('workorder-grant',parent=ext('grant-snapshot','other')))

    def test_cross_lineage(self):
        for field in FIELDS:
            b,m=ready();s=scope();s[field]=identity(field,'two')
            self.reject(m,b.envelope('run-grant',run=b.child,parent=b.root_grant,scope=s))

    def test_actor_substitution(self):
        b,m=ready();self.reject(m,b.envelope('run-grant',run=b.child,parent=b.root_grant,actor=actor('two')))

    def test_invented_service_tenant(self):
        b,m=ready();self.reject(m,b.envelope('run-grant',actor=dict(service_actor(),tenant=identity('tenant'))))

    def test_wrong_parent_run(self):
        b,m=ready();self.reject(m,b.envelope('run-grant',run=b.child,parent=b.wo_grant))

    def test_cross_workorder(self):
        b,m=ready();other=b.add('execution-workorder','other',b.body(b.wo))
        self.reject(m,b.envelope('run-grant',workorder=other,run=b.child,parent=b.root_grant))

    def test_parent_topology_rebind(self):
        b,m=ready(child=True);b.child=b.advance(b.child,parent=None)
        self.reject(m,b.envelope('authorize',parent=b.child_grant))

    def test_operation_cross_execution_or_actor(self):
        for change in [dict(run=ext('execution-run','other')),dict(workorder=ext('execution-workorder','other')),dict(actor=actor('two')),dict(scope=scope('two'))]:
            b,m=ready();b.op=b.advance(b.op,**change)
            self.assertEqual(b.authorize(m)['outcome'],'unresolved')

    def test_grant_cas(self):
        b,m=ready();e=b.envelope('run-grant',expected=b.root_grant)
        next_ref=b.issue(m,'run-grant',expected=b.root_grant)
        self.assertNotEqual(next_ref,b.root_grant);self.reject(m,e)

    def test_successor_cannot_restore_narrowed_boundary(self):
        b,m=ready();narrow=b.issue(m,'run-grant',expected=b.root_grant,boundary=dict(boundary(),actions=['read']))
        self.reject(m,b.envelope('run-grant',expected=narrow))

    def test_revoked_ancestor(self):
        for name in ('wo_grant','root_grant'):
            b,m=ready(True);target=getattr(b,name)
            m.apply(b.envelope('revoke',subject=target,expected=target))
            self.reject(m,b.envelope('consume'))
            self.assertEqual(b.authorize(m)['outcome'],'unresolved')

    def test_revocation_of_source_blocks(self):
        b,m=ready(True);b.commercial.inputs['grant_status']=b.commercial.advance(b.commercial.inputs['grant_status'],state='revoked')
        self.reject(m,b.envelope('consume'))
        self.assertEqual(b.authorize(m)['outcome'],'unresolved')

    def test_revoked_grant_not_restored(self):
        b,m=ready();r=m.apply(b.envelope('revoke'))['grant']
        self.reject(m,b.envelope('run-grant',expected=r))

    def test_revocation_cas_and_scope(self):
        b,m=ready();self.reject(m,b.envelope('revoke',expected=None))
        self.reject(m,b.envelope('revoke',scope=scope('two')))

    def test_policy_drift(self):
        b,m=ready(True);decision=m.resolve(b.decision,('authorization-decision',))
        b.advance(decision['policy'],effect='deny');self.reject(m,b.envelope('consume'))

    def test_grant_policy_drift(self):
        b,m=ready(True);p=m.resolve(b.wo_grant,('workorder-grant',))
        b.advance(p['policy'],effect='deny');self.reject(m,b.envelope('consume'))

    def test_predicate_drift(self):
        for role in range(5):
            b,m=ready(True);p=m.resolve(b.decision,('authorization-decision',))
            b.advance(p['predicates'][role],outcome='denied');self.reject(m,b.envelope('consume'))

    def test_predicate_not_authorization(self):
        b,m=ready();e=b.envelope('authorize');e['request']['predicates']=e['request']['predicates'][:1]
        r=m.apply(b.sign(e));self.assertEqual(r['outcome'],'unresolved')
        b.decision=e['request']['predicates'][0];self.reject(m,b.envelope('consume'))

    def test_predicate_owner_binding(self):
        b,m=ready();e=b.envelope('authorize');old=e['request']['predicates'][0]
        new=b.advance(old,issuer='BP03');e['request']['predicates'][0]=new;e['database']=b.db()
        self.assertEqual(m.apply(b.sign(e))['outcome'],'unresolved')

    def test_predicate_request_and_chain_binding(self):
        for field in ('request_digest','inputs_digest'):
            b,m=ready();e=b.envelope('authorize');old=e['request']['predicates'][0]
            new=b.advance(old,**{field:c.digest('other')});e['request']['predicates'][0]=new;e['database']=b.db()
            self.assertEqual(m.apply(b.sign(e))['outcome'],'unresolved')

    def test_use_predicate_cannot_expand(self):
        b,m=ready();e=b.envelope('authorize');old=e['request']['predicates'][-1]
        e['request']['predicates'][-1]=b.advance(old,available_uses=6);e['database']=b.db()
        self.assertEqual(m.apply(b.sign(e))['outcome'],'unresolved')

    def test_use_predicate_insufficient(self):
        b,m=ready();b.op=b.advance(b.op,units=2);e=b.envelope('authorize');old=e['request']['predicates'][-1]
        e['request']['predicates'][-1]=b.advance(old,available_uses=1);e['database']=b.db()
        self.assertEqual(m.apply(b.sign(e))['outcome'],'denied')

    def test_required_later_owners(self):
        for field in ('approval_required','credential_required'):
            b,m=ready();b.op=b.advance(b.op,**{field:True});self.assertEqual(b.authorize(m)['outcome'],'unresolved')
        for field in ('approval_mode','credential_mode'):
            for mode in ('required','unknown'):
                b,m=ready();self.assertEqual(b.authorize(m,policy_changes={field:mode})['outcome'],'unresolved')

    def test_standalone_approval_reference_cannot_grant(self):
        for required in (False,True):
            b,m=ready();b.op=b.advance(b.op,approval_required=required)
            self.assertEqual(b.authorize(m,approval=ext('approval-reservation'))['outcome'],'unresolved')

    def test_standalone_credential_intent_cannot_grant(self):
        for required in (False,True):
            b,m=ready();b.op=b.advance(b.op,credential_required=required)
            self.assertEqual(b.authorize(m,credential=ext('credential-intent'))['outcome'],'unresolved')

    def test_grant_policy_requires_later_owners(self):
        for level in ('workorder','root','child'):
            for field in ('approval_mode','credential_mode'):
                for mode in ('required','unknown'):
                    with self.subTest(level=level,field=field,mode=mode):
                        b=Builder();m=v.Model(b.source.history(),schemas=SCHEMAS)
                        fields={};op='workorder-grant'
                        if level!='workorder':
                            b.wo_grant=b.issue(m,'workorder-grant');op='run-grant'
                        if level=='child':
                            b.root_grant=b.issue(m,'run-grant');fields=dict(run=b.child,parent=b.root_grant)
                        self.reject(m,b.envelope(op,policy_changes={field:mode},**fields))

    def test_successor_policy_requires_later_owners(self):
        for level in ('workorder','root','child'):
            for field in ('approval_mode','credential_mode'):
                for mode in ('required','unknown'):
                    with self.subTest(level=level,field=field,mode=mode):
                        b,m=ready(child=True)
                        op='workorder-grant' if level=='workorder' else 'run-grant'
                        target={'workorder':b.wo_grant,'root':b.root_grant,'child':b.child_grant}[level]
                        fields=dict(run=b.child,parent=b.root_grant) if level=='child' else {}
                        self.reject(m,b.envelope(op,expected=target,policy_changes={field:mode},**fields))

    def test_revocation_policy_requires_later_owners(self):
        for field in ('approval_mode','credential_mode'):
            for mode in ('required','unknown'):
                b,m=ready(True)
                self.reject(m,b.envelope('revoke',policy_changes={field:mode}))
                # The rejected attempt must not revoke the existing grant.
                self.assertTrue(m.apply(b.envelope('consume'))['fixture_authorization_consumable'])

    def test_ancestor_policy_requirement_drift_blocks_consumption(self):
        for name in ('wo_grant','root_grant','child_grant'):
            for field in ('approval_mode','credential_mode'):
                for mode in ('required','unknown'):
                    with self.subTest(ancestor=name,field=field,mode=mode):
                        b,m=ready(True,child=True)
                        p=m.resolve(getattr(b,name),('workorder-grant','run-grant'))
                        b.advance(p['policy'],**{field:mode})
                        self.reject(m,b.envelope('consume'))
                        self.assertEqual(b.authorize(m,parent=b.child_grant)['outcome'],'unresolved')

    def test_recovery_rejects_unsupported_grant_policy(self):
        for field in ('approval_mode','credential_mode'):
            for mode in ('required','unknown'):
                b=Builder();e=b.envelope('workorder-grant',policy_changes={field:mode})
                with self.assertRaises(v.Rejection):
                    v.Model(b.source.history(),[e],schemas=SCHEMAS)

    def test_expired_inputs(self):
        b,m=ready(True);b.now=90;self.reject(m,b.envelope('consume'))

    def test_closed_or_suspended_execution(self):
        for refname,state in [('root','suspended'),('wo','closed')]:
            b,m=ready(True);b.advance(getattr(b,refname),state=state);self.reject(m,b.envelope('consume'))

    def test_negative_successor(self):
        b,m=ready(True);old=b.decision
        self.assertEqual(b.authorize(m,policy_changes=dict(effect='deny'))['outcome'],'denied')
        self.assertEqual(m.resolve(old,('authorization-decision',))['outcome'],'authorized')
        self.reject(m,b.envelope('consume',decision=old));self.reject(m,b.envelope('consume'))

    def test_unknown_policy(self):
        b,m=ready();self.assertEqual(b.authorize(m,policy_changes=dict(effect='unknown'))['outcome'],'unresolved')

    def test_authorization_cas(self):
        b,m=ready();e=b.envelope('authorize');r=m.apply(e);b.decision=r['decision']
        stale=copy.deepcopy(e);stale['request']['idempotency']='competing'
        self.reject(m,b.sign(stale))

    def test_replay_and_recovery(self):
        b,m=ready();e=b.envelope('authorize');r=m.apply(e);b.decision=r['decision']
        consume=b.envelope('consume');used=m.apply(consume)
        m.apply(b.envelope('revoke'))
        recovered=v.Model(m.source_history(),m.history(),schemas=SCHEMAS)
        self.assertEqual(recovered.snapshot(),m.snapshot());self.assertEqual(recovered.apply(e),r);self.assertEqual(recovered.apply(consume),used)
        self.reject(recovered,b.envelope('consume'))

    def test_idempotency_conflict(self):
        b,m=ready();e=b.envelope('authorize');m.apply(e)
        e['request']['now']=11;self.reject(m,b.sign(e))

    def test_omission_high_water(self):
        for which in ('policy','predicate','commercial'):
            b,m=ready(True);d=m.resolve(b.decision,('authorization-decision',))
            if which=='commercial':
                ref=b.commercial.inputs['grant_status'];high=b.commercial.advance(ref)
                b.commercial.current.remove(high);b.commercial.current.append(ref)
            else:
                ref=d['policy'] if which=='policy' else d['predicates'][0];high=b.advance(ref)
                b.current.remove(high);b.current.append(ref)
            # A negative successor persists knowledge even though the old decision
            # is immutable. Omitting the higher row must never permit old inputs.
            original=m.resolve(d['request'],('authorization-request',))['request']
            q=dict(original,idempotency='observe-newer',expected=b.decision)
            e=b.sign(dict(database=b.db(),request=q));self.assertEqual(m.apply(e)['outcome'],'unresolved')
            if which=='commercial':b.commercial.records=[r for r in b.commercial.records if r['ref']!=high]
            else:b.records=[r for r in b.records if r['ref']!=high]
            recovered=v.Model(m.source_history(),m.history(),schemas=SCHEMAS)
            q=dict(original,idempotency='omit-newer',expected=recovered.snapshot()['decisions'][0])
            self.assertEqual(recovered.apply(b.sign(dict(database=b.db(),request=q)))['outcome'],'unresolved')

    def test_conflicting_current_identity(self):
        b,m=ready();e=b.envelope('authorize');ref=e['request']['predicates'][0]
        b.add('auth-predicate','competing-identity',b.body(ref));e['database']=b.db()
        self.assertEqual(m.apply(b.sign(e))['outcome'],'unresolved')

    def test_conflicting_identity_omission_stays_unresolved(self):
        for role in ('policy','predicate'):
            b,m=ready();e=b.envelope('authorize')
            ref=e['request']['policy'] if role=='policy' else e['request']['predicates'][0]
            conflict=b.add(ref['kind'],'competing-'+role,b.body(ref));e['database']=b.db()
            r=m.apply(b.sign(e));self.assertEqual(r['outcome'],'unresolved')
            b.current.remove(conflict);b.records=[row for row in b.records if row['ref']!=conflict]
            restored=v.Model(m.source_history(),m.history(),schemas=SCHEMAS)
            q=dict(e['request'],idempotency='after-omission',expected=r['decision'])
            self.assertEqual(restored.apply(b.sign(dict(database=b.db(),request=q)))['outcome'],'unresolved')

    def test_explicit_exhausted_use(self):
        b,m=ready();e=b.envelope('authorize');old=e['request']['predicates'][-1]
        e['request']['predicates'][-1]=b.advance(old,available_uses=0);e['database']=b.db()
        self.assertEqual(m.apply(b.sign(e))['outcome'],'denied')

    def test_consumer_cannot_change_subject_payload(self):
        b,m=ready(True);b.op=b.advance(b.op,payload_digest=c.digest('different'))
        self.reject(m,b.envelope('consume'))

    def test_data_or_content_denial_is_not_overridden(self):
        for index in (1,2,3):
            b,m=ready();e=b.envelope('authorize');ref=e['request']['predicates'][index]
            e['request']['predicates'][index]=b.advance(ref,outcome='denied');e['database']=b.db()
            # Exact ordered evidence must also bind the new predecessor refs.
            for after in range(index+1,5):
                ref=e['request']['predicates'][after]
                e['request']['predicates'][after]=b.advance(ref,upstream=e['request']['predicates'][:after])
            e['database']=b.db()
            self.assertEqual(m.apply(b.sign(e))['outcome'],'denied')

    def test_unknown_input_never_authorizes(self):
        b,m=ready();e=b.envelope('authorize');ref=e['request']['predicates'][-1]
        e['request']['predicates'][-1]=b.advance(ref,outcome='unresolved');e['database']=b.db()
        self.assertEqual(m.apply(b.sign(e))['outcome'],'unresolved')

    def test_missing_all_source_dimensions_rejected_by_shape(self):
        b,m=ready();e=b.envelope('run-grant',run=b.child,parent=b.root_grant)
        for field in ('actions','targets','source_cuts','payload_digests','capabilities','purpose','valid_from','expires_at','max_uses'):
            broken=copy.deepcopy(e);del broken['request']['boundary'][field]
            self.reject(m,b.sign(broken))

    def test_duplicate_current(self):
        b,m=ready();b.current.append(b.root);self.reject(m,b.envelope('authorize'))

    def test_reference_rebinding(self):
        b,m=ready();row=next(r for r in b.records if r['ref']==b.root);row['payload']['state']='closed'
        self.reject(m,b.envelope('authorize'))

    def test_input_cut_and_payload(self):
        for field in ('input_cut','payload_digest'):
            b,m=ready();e=b.envelope('authorize')
            if field=='payload_digest':e[field]=c.digest('other')
            else:e['request'][field]=c.digest('other');e['payload_digest']=c.digest(e['request'])
            self.reject(m,e)

    def test_detached_results(self):
        b,m=ready(True);before=m.snapshot();s=m.snapshot();s['records'].clear();h=m.history();h.clear()
        self.assertEqual(m.snapshot(),before);self.assertTrue(m.history())
        src=m.source_history();src.clear();self.assertTrue(m.source_history())

    def test_time_rollback(self):
        b,m=ready(True);b.now=9;self.reject(m,b.envelope('consume'))

    def test_limits_and_missing_dimension(self):
        b,m=ready();e=b.envelope('run-grant',run=b.child,parent=b.root_grant)
        del e['request']['boundary']['max_uses'];self.reject(m,b.sign(e))
        e=b.envelope('authorize');e['request']['idempotency']='x'*70000;self.reject(m,e)
        e=b.envelope('authorize');e['request']['now']=True;self.reject(m,b.sign(e))

    def test_journal_duplicate(self):
        b,m=ready();h=m.history();h.append(h[-1])
        with self.assertRaises(v.Rejection):v.Model(m.source_history(),h,schemas=SCHEMAS)

    def test_no_network_and_source_catalog(self):
        with patch.object(socket,'socket',side_effect=AssertionError('network forbidden')):
            v.check_source();b,m=ready(True);m.apply(b.envelope('consume'))
        self.assertEqual(v.common.read_json(v.ROOT/'fixtures/cases.json')['cases'],list(CASES))


def run_cases():
    suite=unittest.TestSuite(AuthorizationTests(name) for name in CASES.values());result=unittest.TestResult();suite.run(result)
    if not result.wasSuccessful():raise RuntimeError(str(result.errors+result.failures))
    return dict(scenarios=len(CASES),passed=len(CASES),operation_authorized=False,platform_gate=False)
