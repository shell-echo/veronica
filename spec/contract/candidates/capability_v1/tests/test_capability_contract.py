"""Independent finite CT09 fixtures and adversarial identity/checkpoint expectations."""
import copy
import unittest
import validate_capability as v
c=v.c;SCHEMAS=v.Schemas()


def ext(kind,name='fixture'):return {'kind':kind,'id':name,'revision':'1','digest':c.digest([kind,name])}
def replace(value,old,new):
    if value==old:return copy.deepcopy(new)
    if type(value) is dict:return {k:replace(x,old,new) for k,x in value.items()}
    if type(value) is list:return [replace(x,old,new) for x in value]
    return value


def lineage():
    kinds=['business_application','client_application','tenant','principal','client_application_service_principal','veronica_service_actor']
    nodes=[]
    for suffix in ['one','two']:
        previous=None
        for kind in kinds[:4]:
            identity=['ct02.fixture.'+kind,'fixture.owner',kind+'-'+suffix]
            node={'kind':kind,'identity':identity}
            if previous is not None:node['parent']=previous
            nodes.append(node);previous=identity
    return {'namespace_owners':{k:['fixture.owner'] for k in kinds},'nodes':nodes,'governed_services':[],
        'authenticated_actors':[],'retired':[]}


def boundary(suffix='one',level='tenant'):
    kinds={'platform':[],'client_application':['business_application','client_application'],
        'tenant':['business_application','client_application','tenant'],'principal':['business_application','client_application','tenant','principal']}[level]
    return {'kind':level,**{k:['ct02.fixture.'+k,'fixture.owner',k+'-'+suffix] for k in kinds}}


# Fixture roles are specified independently of the model's lookup.
BASE=[('identity','BP02'),('applicability','BP02')]
CHECKPOINT=[('classification','BP02'),('scope-binding','BP02'),('security','BP03'),('data','BP03'),('isolation','BP03'),('credential','BP03'),('authorization','BP03')]
EXTRA={'discoverability':[('visibility','BP02')],
 'resolvability':[('namespace-resolution','BP02'),('lifecycle-admission','BP02'),('compatibility','BP02')],
 'dispatchability':[('resolved-binding','BP02'),('eligibility','BP02'),('budget','BP03'),('capacity','BP04'),('lease-fencing','BP04'),('side-effects','BP04')]}


class Builder:
    def __init__(self):self.records=[];self.current=[];self.lineage=lineage();self.request=None;self.sequence=0
    def add(self,kind,identity,payload,revision='1',current=True):
        r=c.record(kind,identity,payload,revision);self.records.append(r)
        if current:self.current=[x for x in self.current if c.slot(x)!=c.slot(r['ref'])]+[r['ref']]
        return r['ref']
    def ref(self,kind,identity=None):return next(r['ref'] for r in reversed(self.records) if r['ref']['kind']==kind and (identity is None or r['ref']['id']==identity))
    def database(self):return copy.deepcopy({'records':self.records,'current':self.current,'lineage':self.lineage})
    def edit(self,kind,identity,change):
        target=self.ref(kind,identity);changes=[]
        for i,r in enumerate(self.records):
            p=copy.deepcopy(r['payload'])
            for old,new in changes:p=replace(p,old,new)
            if r['ref']==target:change(p)
            result=c.record(r['ref']['kind'],r['ref']['id'],p,r['ref']['revision']);self.records[i]=result;changes.append((r['ref'],result['ref']))
        for old,new in changes:self.current=replace(self.current,old,new);self.request=replace(self.request,old,new)
        return self
    def envelope(self,overrides=None):
        self.sequence+=1;data=self.database();db=v.Database(data,SCHEMAS);q=self.request
        q['lineage_digest']=c.digest(self.lineage);q['actor']=q.get('actor',ext('actor','requester'))
        q['current_cut']=sorted([x for x in data['current'] if x['kind']!='predicate'],key=lambda x:v.common.canonical_json(list(c.key(x))))
        if q['operation']=='checkpoint.issue':q['identity_cut']=sorted([r['ref'] for r in data['records'] if r['ref']['kind']=='checkpoint'],key=lambda x:v.common.canonical_json(list(c.key(x))))
        roles=BASE.copy();op=q['operation']
        if op in ['classify','compatible','bind']:roles += [({'classify':'classification','compatible':'compatibility','bind':'scope-binding'}[op],'BP02')]
        elif op.startswith('checkpoint.'):
            roles+=CHECKPOINT
            if op=='checkpoint.issue':roles += [('identity-cut','BP02')]
            roles+=EXTRA[q['context']['stage']]+[('checkpoint-policy','BP02')]
        deps=db.closure(q);proofs=[]
        for role,issuer in roles:
            payload={'role':role,'issuer':issuer,'request_digest':c.digest(q),'inputs_digest':c.digest(deps),'upstream':proofs.copy(),'outcome':'permit'}
            if overrides and role in overrides:payload.update(overrides[role] if type(overrides[role]) is dict else {'outcome':overrides[role]})
            r=c.record('predicate','proof-'+str(self.sequence)+'-'+role,payload)
            data['records'].append(r);data['current'].append(r['ref']);proofs.append(r['ref'])
        return {'database':data,'request':copy.deepcopy(q),'proofs':proofs}
    def accept(self,e,result):
        self.records=copy.deepcopy(e['database']['records'])+copy.deepcopy(result['records']);self.current=copy.deepcopy(e['database']['current'])
        for r in result['records']:self.current=[x for x in self.current if c.slot(x)!=c.slot(r['ref'])]+[r['ref']]


def fixture(operation='identify'):
    b=Builder();ld=c.digest(b.lineage)
    def scope(name,value):return b.add('scope',name,{'lineage_digest':ld,'value':value,'owner':ext('actor','owner'),'visibility':ext('policy','visibility'),'activation_target':ext('target')})
    owned=scope('namespace-scope',boundary(level='client_application'));sc=scope('surface-scope',boundary());consumer=scope('consumer-scope',boundary(level='principal'))
    portid=v.port_id('namespace','text')
    ns=b.add('namespace','namespace',{'issuer':'BP02','owner':ext('actor','registrant'),'scope':owned,'name':'fixture.namespace','reserved_prefixes':['reserved.'],
        'allocations':[{'local_name':'text','port_id':portid}]})
    port=b.add('port',portid,{'namespace':ns,'local_name':'text'})
    revision=b.add('port-revision',v.port_revision_id(portid,'1'),{'port':port,'semantic_revision':'1','semantics':ext('port-semantics')})
    profile=b.add('profile',v.profile_id(revision['id'],'base'),{'port_revision':revision,'local_name':'base','semantics':ext('profile-semantics')})
    surface={'port':port,'port_revision':revision,'profile':profile}
    cl=b.add('classification','classification',{'issuer':'BP02','surface':surface,'category':'experimental','reason':'fixture declaration','consumers':[ext('actor','consumer')],'risk':'unqualified fixture','review_trigger':'input drift'})
    bound=b.add('scope-binding','binding',{'issuer':'BP02','surface':surface,'scope':sc})
    ps=b.add('profile-set','set',{'members':[surface]})
    b.request={'operation':operation,'surface':surface}
    if operation=='profile-set':b.request={'operation':operation,'subject':ps}
    elif operation=='classify':b.request['subject']=cl
    elif operation=='bind':b.request.update(subject=bound,scope=sc)
    elif operation=='compatible':
        r2=b.add('port-revision',v.port_revision_id(portid,'2'),{'port':port,'semantic_revision':'2','semantics':ext('port-semantics','new')})
        p2=b.add('profile',v.profile_id(r2['id'],'next'),{'port_revision':r2,'local_name':'next','semantics':ext('profile-semantics','new')})
        target={'port':port,'port_revision':r2,'profile':p2}
        rel=b.add('compatibility','relation',{'issuer':'BP02','predecessor':surface,'successor':target,'decision_revision':ext('architecture-decision'),'policy':ext('policy','compatibility'),'conditions':[],'outcome':'compatible'})
        b.request={'operation':operation,'subject':rel,'predecessor':surface,'successor':target}
    return b


def ctx(b,stage):
    surface=next(r['payload']['surface'] for r in b.records if r['ref']==b.ref('scope-binding','binding'))
    q={'stage':stage,'surface':copy.deepcopy(surface),'binding':b.ref('scope-binding','binding'),'classification':b.ref('classification','classification'),
       'scope':b.ref('scope','surface-scope'),'consumer':ext('actor','consumer'),'consumer_scope':b.ref('scope','consumer-scope'),
       'policy':ext('policy',stage),'purpose':'use exact capability','channel':'direct','inputs':[ext('policy','owner-input')]}
    if stage=='discoverability':q['visibility_policy']=ext('policy','visibility')
    elif stage=='resolvability':q.update(discovery=None,provider=ext('provider-binding'),lifecycle=ext('lifecycle'),target=surface,compatibility=None)
    else:q.update(resolution=b.ref('checkpoint'),provider=ext('provider-binding'),target=surface,operation_ref=ext('operation'),authorization=ext('authorization'),budget=ext('budget'),capacity=ext('capacity'),lease=ext('lease'),fencing=ext('fencing'),side_effect_policy=ext('policy','side-effects'))
    if stage in ('resolvability','dispatchability'):q.update(target_classification=q['classification'],target_binding=q['binding'])
    return q


def govern_target(b,target):
    cl=b.add('classification','target-classification',{'issuer':'BP02','surface':target,'category':'experimental','reason':'explicit target declaration','consumers':[ext('actor','consumer')],'risk':'unqualified fixture','review_trigger':'input drift'})
    binding=b.add('scope-binding','target-binding',{'issuer':'BP02','surface':target,'scope':b.ref('scope','surface-scope')})
    return cl,binding


def issue(b,stage,identity='issue',expected=None,outcome='allowed'):
    b.request={'operation':'checkpoint.issue','idempotency':identity,'context':ctx(b,stage),'expected':expected,'expected_outcome':outcome,'reason':'explicit fixture result'}


def stage_fixture(stage):
    b=fixture();m=v.Model(b.database(),SCHEMAS)
    if stage=='dispatchability':
        issue(b,'resolvability','resolve');e=b.envelope();r=m.apply(e);assert r['disposition']=='applied';b.accept(e,r)
    issue(b,stage,stage);return b,m


def consume(b,m,result):
    context=copy.deepcopy(b.request['context']);b.request={'operation':'checkpoint.consume','subject':result['head'],'context':context}
    return m.consume(b.envelope())


class CapabilityTests(unittest.TestCase):
    def reject(self,b,code=None):
        with self.assertRaises(v.Rejection) as error:v.validate(b.envelope(),SCHEMAS)
        if code:self.assertEqual(error.exception.code,code)
    def test_inputs_and_offline_schema(self):v.check_source();SCHEMAS.check(fixture().envelope())
    def test_static_operations(self):
        for op in ['identify','profile-set','classify','compatible','bind']:
            result=v.validate(fixture(op).envelope(),SCHEMAS)
            self.assertTrue(result['fixture_conformant']);self.assertFalse(result['operation_authorized']);self.assertFalse(result['dispatch_created']);self.assertFalse(result['platform_gate'])
    def test_partial_or_unknown_compound(self):
        for field in ['port','port_revision','profile']:
            b=fixture();b.request['surface'].pop(field);self.reject(b)
        b=fixture();b.request['surface']['profile']=ext('profile','unknown');self.reject(b,'unresolved-reference')
    def test_namespace_collision(self):
        b=fixture().edit('namespace','namespace',lambda p:p['allocations'].append(p['allocations'][0]));self.reject(b,'namespace-collision')
    def test_namespace_reserved(self):self.reject(fixture().edit('namespace','namespace',lambda p:p.update(reserved_prefixes=['text'])),'reserved-identity')
    def test_namespace_unallocated(self):self.reject(fixture().edit('namespace','namespace',lambda p:p.update(allocations=[])),'namespace-allocation')
    def test_current_namespace_revision_is_bound(self):
        b=fixture();original=b.ref('namespace');payload=copy.deepcopy(next(r['payload'] for r in b.records if r['ref']==original))
        payload['allocations'].append({'local_name':'other','port_id':v.port_id('namespace','other')})
        newer=b.add('namespace','namespace',payload,revision='2');e=b.envelope()
        self.assertIn(newer,e['request']['current_cut']);self.assertTrue(v.validate(e,SCHEMAS)['fixture_conformant'])
        self.assertEqual(b.request['surface']['port'],b.ref('port'))
        payload['reserved_prefixes']=['text'];b.add('namespace','namespace',payload,revision='3');self.reject(b,'reserved-identity')
    def test_namespace_owner_cannot_drift(self):
        b=fixture();payload=copy.deepcopy(next(r['payload'] for r in b.records if r['ref']['kind']=='namespace'));payload['owner']=ext('actor','new-owner')
        b.add('namespace','namespace',payload,revision='2');self.reject(b,'namespace-owner-drift')
    def test_namespace_current_name_collision(self):
        b=fixture();b.add('namespace','other',copy.deepcopy(next(r['payload'] for r in b.records if r['ref']['kind']=='namespace')));self.reject(b,'namespace-collision')
    def test_profile_does_not_float(self):
        b=fixture();r2=b.add('port-revision',v.port_revision_id(b.ref('port')['id'],'2'),{'port':b.ref('port'),'semantic_revision':'2','semantics':ext('port-semantics','other')});b.request['surface']['port_revision']=r2;self.reject(b,'profile-floating')
    def test_stale_surface(self):
        b=fixture();b.current.remove(b.ref('profile'));self.reject(b,'stale-reference')
    def test_canonical_port_id_not_arbitrary(self):
        b=fixture();r=b.add('port','arbitrary',{'namespace':b.ref('namespace'),'local_name':'text'});b.request['surface']['port']=r;self.reject(b,'port-canonical-identity')
    def test_nfc_and_implicit_names(self):
        for value in ['e\u0301','*','latest','current','all_current_profiles']:
            b=fixture().edit('port',fixture().ref('port')['id'],lambda p:p.update(local_name=value));self.reject(b)
    def test_profile_set_duplicate(self):self.reject(fixture('profile-set').edit('profile-set','set',lambda p:p['members'].append(p['members'][0])),'duplicate-profile')
    def test_profile_set_order(self):
        b=fixture('profile-set');surface=copy.deepcopy(next(r['payload']['members'][0] for r in b.records if r['ref']['kind']=='profile-set'))
        p=b.add('profile',v.profile_id(surface['port_revision']['id'],'another'),{'port_revision':surface['port_revision'],'local_name':'another','semantics':ext('profile-semantics','other')})
        surface['profile']=p;members=[b.records[-2]['payload']['members'][0],surface];members.sort(key=v.common.canonical_json,reverse=True)
        b.edit('profile-set','set',lambda p:p.update(members=members));self.reject(b,'profile-set-order')
        b.edit('profile-set','set',lambda p:p['members'].reverse());self.assertTrue(v.validate(b.envelope(),SCHEMAS)['fixture_conformant'])
    def test_compatibility_exact_direction(self):
        b=fixture('compatible');b.request['predecessor'],b.request['successor']=b.request['successor'],b.request['predecessor'];self.reject(b)
    def test_no_compatibility_inference_from_revision(self):
        for value in ['incompatible','unresolved']:
            self.reject(fixture('compatible').edit('compatibility','relation',lambda p:p.update(outcome=value)),'not-compatible')
        b=fixture('compatible');b.request['subject']=ext('compatibility','missing');self.reject(b)
    def test_classifications_all_nongrant(self):
        for value in ['internal','experimental','remove','defer','target_public_candidate']:
            b=fixture('classify').edit('classification','classification',lambda p:p.update(category=value));r=v.validate(b.envelope(),SCHEMAS)
            self.assertEqual(r['classification'],value);self.assertFalse(r['operation_authorized']);self.assertFalse(r['platform_gate'])
    def test_unknown_classification(self):self.reject(fixture('classify').edit('classification','classification',lambda p:p.update(category='public')))
    def test_stale_classification(self):
        b=fixture('classify');b.current.remove(b.ref('classification'));self.reject(b,'stale-reference')
    def test_scope_cannot_widen(self):
        b=fixture('bind').edit('scope','surface-scope',lambda p:p.update(value=boundary(level='platform')));self.reject(b,'scope-widening')
    def test_cross_lineage_scope(self):self.reject(fixture('bind').edit('scope','surface-scope',lambda p:p.update(value=boundary('two'))),'cross-lineage')
    def test_closed_scope_matrix(self):
        b=fixture('bind').edit('scope','surface-scope',lambda p:p['value'].update(principal=boundary(level='principal')['principal']));self.reject(b)
    def test_scope_source_digest(self):self.reject(fixture('bind').edit('scope','surface-scope',lambda p:p.update(lineage_digest=c.digest('wrong'))),'scope-lineage-snapshot')
    def test_binding_exact(self):
        b=fixture('bind');b.request['scope']=b.ref('scope','consumer-scope');self.reject(b,'scope-binding')
    def test_all_stages_issue_and_consume(self):
        for stage in EXTRA:
            b,m=stage_fixture(stage);e=b.envelope();r=m.apply(e);self.assertEqual(r['outcome'],'allowed');b.accept(e,r)
            self.assertEqual(consume(b,m,r)['stage'],stage);self.assertFalse(r['dispatch_created'])
    def test_denied_and_unresolved_records_not_consumable(self):
        for stage in EXTRA:
            for status,outcome in [('refuse','denied'),('unknown','unresolved')]:
                b,m=stage_fixture(stage);b.request['expected_outcome']=outcome;e=b.envelope({'checkpoint-policy':status});r=m.apply(e)
                self.assertEqual(r['outcome'],outcome);b.accept(e,r)
                with self.assertRaises(v.Rejection) as error:consume(b,m,r)
                self.assertEqual(error.exception.code,'checkpoint-not-allowed')
    def test_every_predicate_has_independent_negative(self):
        for stage in EXTRA:
            b,m=stage_fixture(stage);before=m.snapshot()
            for role,_ in BASE+CHECKPOINT+[('identity-cut','BP02')]+EXTRA[stage]+[('checkpoint-policy','BP02')]:
                for status in ['refuse','unknown']:
                    with self.subTest(stage=stage,role=role,status=status):
                        with self.assertRaises(v.Rejection):m.apply(b.envelope({role:status}))
                        self.assertEqual(m.snapshot(),before)
    def test_missing_stale_wrong_owner_and_incomplete_proofs(self):
        b,m=stage_fixture('discoverability')
        for change in ['missing','stale','owner','request','closure','duplicate']:
            e=b.envelope({'visibility':{'issuer':'BP03'}} if change=='owner' else {'visibility':{'request_digest':c.digest('wrong')}} if change=='request' else {'visibility':{'inputs_digest':c.digest([])}} if change=='closure' else None)
            if change=='missing':e['proofs'].pop()
            elif change=='stale':e['database']['current'].remove(e['proofs'][-1])
            elif change=='duplicate':e['proofs'].append(e['proofs'][-1])
            with self.assertRaises(v.Rejection):m.apply(e)
    def test_current_cut_cannot_be_unsigned(self):
        b,m=stage_fixture('discoverability');e=b.envelope();extra=c.record('scope','extra',copy.deepcopy(b.records[0]['payload']))
        e['database']['records'].append(extra);e['database']['current'].append(extra['ref']);before=m.snapshot()
        with self.assertRaises(v.Rejection) as error:m.apply(e)
        self.assertEqual(error.exception.code,'current-cut');self.assertEqual(m.snapshot(),before)
    def test_replay_no_renewal_and_competitor(self):
        b,m=stage_fixture('discoverability');e=b.envelope();r=m.apply(e);self.assertEqual(m.apply(e),r);before=m.snapshot()
        b.request['idempotency']='competing';other=m.apply(b.envelope());self.assertEqual(other['disposition'],'conflict');self.assertEqual(before,m.snapshot())
    def test_same_identity_changed_payload(self):
        b,m=stage_fixture('discoverability');m.apply(b.envelope());b.request['reason']='changed'
        with self.assertRaises(v.Rejection) as error:m.apply(b.envelope())
        self.assertEqual(error.exception.code,'idempotency-conflict')
    def test_revoke_and_old_positive_consumer(self):
        b,m=stage_fixture('discoverability');first=b.envelope();old=m.apply(first);b.accept(first,old);old_builder=copy.deepcopy(b);old_builder.sequence=100
        issue(b,'discoverability','revoke',old['head'],'denied');e=b.envelope({'checkpoint-policy':'refuse'});new=m.apply(e);b.accept(e,new)
        self.assertEqual(new['head']['revision'],'2');self.assertEqual(m.apply(first),old)
        with self.assertRaises(v.Rejection) as error:consume(old_builder,m,old)
        self.assertEqual(error.exception.code,'checkpoint-current')
    def test_consumption_rechecks_current_proofs(self):
        b,m=stage_fixture('discoverability');e=b.envelope();r=m.apply(e);b.accept(e,r);context=copy.deepcopy(b.request['context'])
        b.request={'operation':'checkpoint.consume','subject':r['head'],'context':context}
        with self.assertRaises(v.Rejection):m.consume(b.envelope({'authorization':'refuse'}))
    def test_discovery_cannot_be_resolution(self):
        b,m=stage_fixture('discoverability');e=b.envelope();r=m.apply(e);b.accept(e,r);issue(b,'dispatchability','dispatch')
        with self.assertRaises(v.Rejection) as error:m.apply(b.envelope())
        self.assertEqual(error.exception.code,'resolution-result')
    def test_direct_headless_cached_internal_no_exemption(self):
        for channel in ['direct','headless','cached','internal']:
            b,m=stage_fixture('resolvability');b.request['context']['channel']=channel
            with self.assertRaises(v.Rejection):m.apply(b.envelope({'lifecycle-admission':'unknown'}))
            self.assertEqual(m.apply(b.envelope())['outcome'],'allowed')
    def test_ui_requires_current_discovery(self):
        b,m=stage_fixture('resolvability');b.request['context']['channel']='ui'
        with self.assertRaises(v.Rejection) as error:m.apply(b.envelope())
        self.assertEqual(error.exception.code,'missing-discovery')
    def test_discovery_resolution_directed_sequence(self):
        b,m=stage_fixture('discoverability');e=b.envelope();r=m.apply(e);b.accept(e,r);issue(b,'resolvability','resolve-ui');b.request['context'].update(channel='ui',discovery=r['head'])
        self.assertEqual(m.apply(b.envelope())['outcome'],'allowed')
    def test_resolution_target_and_provider_drift(self):
        for field,value in [('provider',ext('provider-binding','other')),('consumer',ext('actor','other'))]:
            b,m=stage_fixture('dispatchability');b.request['context'][field]=value
            with self.assertRaises(v.Rejection) as error:m.apply(b.envelope())
            self.assertEqual(error.exception.code,'resolution-binding')
    def test_dispatch_fields_are_explicit(self):
        for name in ['authorization','budget','capacity','lease','fencing','side_effect_policy','operation_ref','resolution']:
            b,m=stage_fixture('dispatchability');b.request['context'].pop(name)
            with self.assertRaises(v.Rejection):m.apply(b.envelope())
    def test_stage_fields_cannot_be_ignored(self):
        b,m=stage_fixture('discoverability');b.request['context']['authorization']=ext('authorization')
        with self.assertRaises(v.Rejection):m.apply(b.envelope())
    def test_detached_results_and_snapshots(self):
        b,m=stage_fixture('discoverability');e=b.envelope();before=copy.deepcopy(e);r=m.apply(e);state=m.snapshot();r['records'].clear();snap=m.snapshot();snap['current'].clear()
        self.assertEqual(m.snapshot(),state);self.assertEqual(e,before)
    def test_unsigned_unused_reference_does_not_poison_future(self):
        b,m=stage_fixture('discoverability');e=b.envelope();extra=copy.deepcopy(b.records[0]['payload']);extra['owner']=ext('actor','future')|{'digest':c.digest('unbound')}
        e['database']['records'].append(c.record('scope','unused',extra));r=m.apply(e);self.assertEqual(r['disposition'],'applied')
        fresh=fixture('identify');fresh.request['actor']=ext('actor','future');self.assertTrue(v.validate(fresh.envelope(),SCHEMAS)['fixture_conformant'])
        # A second stage on the same state binds the legitimate actor, not the unsigned row.
        b.accept(e,r);b.records=[r for r in b.records if r['ref']['id']!='unused'];issue(b,'resolvability','later');b.request['actor']=ext('actor','future')
        self.assertEqual(m.apply(b.envelope())['disposition'],'applied')
    def test_inventory_cannot_be_added_after_proof(self):
        b,m=stage_fixture('discoverability');e=b.envelope();r=m.apply(e);other=fixture();new=v.Model(other.database(),SCHEMAS)
        issue(other,'discoverability','other');bad=other.envelope();bad['database']['records']+=copy.deepcopy(e['database']['records'][len(b.records):])+copy.deepcopy(r['records'])
        with self.assertRaises(v.Rejection):new.apply(bad)
        self.assertFalse(new.snapshot()['records'])
    def test_valid_bound_history_blocks_identity_reuse_after_omission(self):
        b,first=stage_fixture('discoverability');e=b.envelope();r=first.apply(e)
        later=fixture();model=v.Model(later.database(),SCHEMAS)
        later.records += [copy.deepcopy(row) for row in e['database']['records'] if row['ref']['kind']=='predicate']+r['records']
        later.sequence=100;issue(later,'discoverability','late-history');result=model.apply(later.envelope())
        self.assertEqual(result['disposition'],'conflict');self.assertFalse(model.snapshot()['records'])
        omitted=fixture();omitted.sequence=200;issue(omitted,'discoverability','after-omission');self.assertEqual(model.apply(omitted.envelope())['disposition'],'conflict')
    def test_resource_bounds_fail_without_state_change(self):
        b,m=stage_fixture('discoverability');before=m.snapshot();e=b.envelope();oversized=copy.deepcopy(e)
        oversized['database']['records']=[e['database']['records'][0]]*129
        with self.assertRaises(v.Rejection) as error:m.apply(oversized)
        self.assertEqual(error.exception.code,'record-count')
        oversized=copy.deepcopy(e);oversized['request']['reason']='x'*65537
        with self.assertRaises(v.Rejection):m.apply(oversized)
        oversized=copy.deepcopy(e);payload=copy.deepcopy(next(r['payload'] for r in b.records if r['ref']['kind']=='classification'))
        payload['consumers']=[ext('actor','consumer-'+str(i)) for i in range(128)]
        oversized['database']['records'] += [c.record('classification','extra-'+str(i),payload) for i in range(35)]
        with self.assertRaises(v.Rejection) as error:m.apply(oversized)
        self.assertEqual(error.exception.code,'envelope-size');self.assertEqual(m.snapshot(),before)
    def test_consumption_requires_exact_context(self):
        b,m=stage_fixture('discoverability');e=b.envelope();r=m.apply(e);b.accept(e,r);context=copy.deepcopy(b.request['context']);context['channel']='cached'
        b.request={'operation':'checkpoint.consume','subject':r['head'],'context':context}
        with self.assertRaises(v.Rejection) as error:m.consume(b.envelope())
        self.assertEqual(error.exception.code,'checkpoint-context')
    def test_distinct_semantic_revisions_coexist_through_resolution_and_dispatch(self):
        b=fixture('compatible');old=copy.deepcopy(b.request['predecessor']);target=copy.deepcopy(b.request['successor']);relation=b.request['subject']
        self.assertIn(old['port_revision'],b.current);self.assertIn(target['port_revision'],b.current)
        cl,bound=govern_target(b,target);m=v.Model(b.database(),SCHEMAS);issue(b,'resolvability','upgrade')
        b.request['context'].update(target=target,compatibility=relation,target_classification=cl,target_binding=bound);e=b.envelope();r=m.apply(e);b.accept(e,r)
        issue(b,'dispatchability','dispatch-upgrade');b.request['context'].update(target=target,target_classification=cl,target_binding=bound)
        e=b.envelope();r=m.apply(e);b.accept(e,r);self.assertEqual(consume(b,m,r)['stage'],'dispatchability')
    def test_exact_revision_set_and_revoked_source(self):
        b=fixture('compatible');old=b.request['predecessor'];new=b.request['successor'];relation=b.request['subject']
        members=sorted([old,new],key=v.common.canonical_json);ps=b.add('profile-set','both',{'members':members});b.request={'operation':'profile-set','subject':ps}
        self.assertEqual(v.validate(b.envelope(),SCHEMAS)['members'],members)
        b.current.remove(old['port_revision']);m=v.Model(b.database(),SCHEMAS);issue(b,'resolvability')
        b.request['context'].update(target=new,compatibility=relation)
        with self.assertRaises(v.Rejection) as error:m.apply(b.envelope())
        self.assertEqual(error.exception.code,'stale-reference')
    def test_semantic_revision_identity_cannot_be_rebound(self):
        b=fixture().edit('port-revision',fixture().ref('port-revision')['id'],lambda p:p.update(semantic_revision='2'))
        self.reject(b,'port-revision-binding')
    def test_namespace_validity_cannot_be_repaired_retroactively(self):
        for defect in ['reserved','duplicate','canonical','scope']:
            b=fixture();good=copy.deepcopy(next(r['payload'] for r in b.records if r['ref']['kind']=='namespace'))
            def damage(p):
                if defect=='reserved':p['reserved_prefixes']=['text']
                elif defect=='duplicate':p['allocations'].append(copy.deepcopy(p['allocations'][0]))
                elif defect=='canonical':p['allocations'].append({'local_name':'other','port_id':'arbitrary'})
                else:p['scope']=ext('scope','unknown')
            b.edit('namespace','namespace',damage);b.add('namespace','namespace',good,revision='2')
            self.reject(b)
    def test_unselected_namespace_allocation_is_still_validated(self):
        for allocation in [{'local_name':'other','port_id':'arbitrary'},
                           {'local_name':'reserved.other','port_id':v.port_id('namespace','reserved.other')}]:
            b=fixture().edit('namespace','namespace',lambda p:p['allocations'].append(allocation));self.reject(b)
    def test_conflicting_classification_fails_static_and_checkpoint(self):
        for operation in ['classify','checkpoint']:
            b=fixture('classify');payload=copy.deepcopy(next(r['payload'] for r in b.records if r['ref']['kind']=='classification'));payload['category']='remove'
            original=b.request['subject'];b.add('classification','conflict',payload)
            if operation=='classify':self.reject(b,'ambiguous-classification')
            else:
                m=v.Model(b.database(),SCHEMAS);issue(b,'discoverability');b.request['context']['classification']=original
                with self.assertRaises(v.Rejection) as error:m.apply(b.envelope())
                self.assertEqual(error.exception.code,'ambiguous-classification')
    def test_compatibility_conflicts_are_scoped_to_exact_relation(self):
        for same_key in [True,False]:
            b=fixture('compatible');payload=copy.deepcopy(next(r['payload'] for r in b.records if r['ref']['kind']=='compatibility'));payload['outcome']='incompatible'
            if not same_key:payload['policy']=ext('policy','separate-compatibility-policy')
            b.add('compatibility','conflict',payload)
            if same_key:self.reject(b,'ambiguous-compatibility')
            else:self.assertTrue(v.validate(b.envelope(),SCHEMAS)['fixture_conformant'])
    def test_checkpoint_rollback_current_rejected_at_all_entrypoints(self):
        b,m=stage_fixture('discoverability');e=b.envelope();first=m.apply(e);b.accept(e,first)
        issue(b,'discoverability','second',first['head'],'denied');e=b.envelope({'checkpoint-policy':'refuse'});second=m.apply(e);b.accept(e,second)
        b.current=[first['head'] if r==second['head'] else r for r in b.current]
        with self.assertRaises(v.Rejection) as error:v.Model(b.database(),SCHEMAS)
        self.assertEqual(error.exception.code,'checkpoint-history-head')
        for operation in ['issue','consume']:
            if operation=='issue':issue(b,'discoverability','third',second['head'])
            else:b.request={'operation':'checkpoint.consume','subject':first['head'],'context':ctx(b,'discoverability')}
            with self.assertRaises(v.Rejection) as error:
                (m.apply if operation=='issue' else m.consume)(b.envelope())
            self.assertEqual(error.exception.code,'checkpoint-history-head')
    def test_issuer_cannot_emit_checkpoint_with_missing_expected_current(self):
        b,m=stage_fixture('discoverability');e=b.envelope();r=m.apply(e);b.accept(e,r)
        b.current.remove(r['head']);issue(b,'discoverability','next',r['head']);before=m.snapshot()
        with self.assertRaises(v.Rejection) as error:m.apply(b.envelope())
        self.assertEqual(error.exception.code,'checkpoint-predecessor-current');self.assertEqual(m.snapshot(),before)
    def test_imported_checkpoint_must_validate_original_context(self):
        for stage in ['discoverability','resolvability']:
            b,m=stage_fixture(stage)
            if stage=='discoverability':b.request['context']['visibility_policy']=ext('policy','wrong-visibility')
            else:b.request['context']['channel']='ui'  # No separate discovery result.
            e=b.envelope();record=c.record('checkpoint',v.checkpoint_identity(e['request']['context']),{'issuer':'BP02','request':e['request'],'proofs':e['proofs'],'outcome':'allowed'})
            b.accept(e,{'records':[record]})
            with self.assertRaises(v.Rejection) as error:v.Model(b.database(),SCHEMAS)
            self.assertEqual(error.exception.code,'visibility-policy' if stage=='discoverability' else 'missing-discovery')
            issue(b,'resolvability' if stage=='discoverability' else 'dispatchability','downstream')
            if stage=='discoverability':b.request['context'].update(channel='ui',discovery=record['ref'])
            with self.assertRaises(v.Rejection):m.apply(b.envelope())
    def test_history_revalidates_its_own_current_cut_not_todays_namespace(self):
        b,m=stage_fixture('discoverability');e=b.envelope();r=m.apply(e);b.accept(e,r)
        ns=copy.deepcopy(next(row['payload'] for row in b.records if row['ref']['kind']=='namespace'));ns['reserved_prefixes']=['text']
        b.add('namespace','namespace',ns,revision='2')
        restored=v.Model(b.database(),SCHEMAS);self.assertEqual(restored.snapshot()['current'],[r['head']])
        with self.assertRaises(v.Rejection) as error:consume(b,restored,r)
        self.assertEqual(error.exception.code,'reserved-identity')
    def test_imported_checkpoint_must_validate_original_current_and_lineage_cuts(self):
        for defect in ['current','lineage','expected']:
            b,m=stage_fixture('discoverability');e=b.envelope()
            if defect=='current':e['request']['current_cut'].remove(b.ref('scope','surface-scope'))
            elif defect=='lineage':e['request']['lineage_digest']=c.digest('wrong-lineage')
            else:e['request']['expected']=ext('checkpoint','missing')
            # Re-sign all fixture assertions; an invalid semantic request still cannot be imported.
            q=e['request'];deps=v.Database(e['database'],SCHEMAS).closure(q) if defect!='expected' else []
            prior=[]
            for ref in e['proofs']:
                row=next(row for row in e['database']['records'] if row['ref']==ref)
                payload=row['payload']|{'request_digest':c.digest(q),'inputs_digest':c.digest(deps),'upstream':prior.copy()}
                new=c.record('predicate',ref['id'],payload);e['database']['records'].remove(row);e['database']['records'].append(new)
                e['database']['current']=[new['ref'] if x==ref else x for x in e['database']['current']];prior.append(new['ref'])
            e['proofs']=prior;record=c.record('checkpoint',v.checkpoint_identity(q['context']),{'issuer':'BP02','request':q,'proofs':prior,'outcome':'allowed'})
            b.accept(e,{'records':[record]})
            with self.assertRaises(v.Rejection):v.Model(b.database(),SCHEMAS)
    def test_immutable_semantic_and_profile_identities_have_one_record_revision(self):
        for kind in ['port-revision','profile']:
            b=fixture();old=b.ref(kind);payload=copy.deepcopy(next(r['payload'] for r in b.records if r['ref']==old))
            payload['semantics']=ext('port-semantics' if kind=='port-revision' else 'profile-semantics','changed')
            new=b.add(kind,old['id'],payload,revision='2');b.request=replace(b.request,old,new)
            with self.assertRaises(v.Rejection):v.validate(b.envelope(),SCHEMAS)
    def test_target_requires_its_own_current_classification_and_binding(self):
        for defect in ['classification-missing','binding-missing','classification-stale','binding-stale','classification-conflicting','binding-cross-scope','source-substitution']:
            b=fixture('compatible');target=b.request['successor'];relation=b.request['subject'];cl,bound=govern_target(b,target)
            if defect=='classification-stale':b.current.remove(cl)
            elif defect=='binding-stale':b.current.remove(bound)
            elif defect=='classification-conflicting':
                payload=copy.deepcopy(next(r['payload'] for r in b.records if r['ref']==cl));payload['category']='remove';b.add('classification','second-target',payload)
            elif defect=='binding-cross-scope':
                b.edit('scope-binding','target-binding',lambda p:p.update(scope=b.ref('scope','consumer-scope')));bound=b.ref('scope-binding','target-binding')
            m=v.Model(b.database(),SCHEMAS);issue(b,'resolvability')
            b.request['context'].update(target=target,compatibility=relation,target_classification=cl,target_binding=bound)
            if defect=='classification-missing':b.request['context'].pop('target_classification')
            elif defect=='binding-missing':b.request['context'].pop('target_binding')
            elif defect=='source-substitution':b.request['context'].update(target_classification=b.request['context']['classification'],target_binding=b.request['context']['binding'])
            before=m.snapshot()
            with self.subTest(defect=defect):
                with self.assertRaises(v.Rejection):m.apply(b.envelope())
                self.assertEqual(m.snapshot(),before)
    def test_dispatch_cannot_change_resolved_target_governance(self):
        b=fixture('compatible');target=b.request['successor'];relation=b.request['subject'];cl,bound=govern_target(b,target)
        m=v.Model(b.database(),SCHEMAS);issue(b,'resolvability','resolve-target');b.request['context'].update(target=target,compatibility=relation,target_classification=cl,target_binding=bound)
        e=b.envelope();r=m.apply(e);b.accept(e,r)
        payload=copy.deepcopy(next(r['payload'] for r in b.records if r['ref']==bound));replacement=b.add('scope-binding','new-target-binding',payload)
        issue(b,'dispatchability','dispatch-target');b.request['context'].update(target=target,target_classification=cl,target_binding=replacement)
        with self.assertRaises(v.Rejection) as error:m.apply(b.envelope())
        self.assertEqual(error.exception.code,'resolution-binding')
    def test_manifest(self):self.assertEqual(run_cases()['cases'],14)


def run_cases():
    manifest=v.common.read_json(v.ROOT/'fixtures/cases.json');count=0
    for case in manifest['cases']:
        if case['operation'] in ['identify','profile-set','classify','compatible','bind']:
            result=v.validate(fixture(case['operation']).envelope(),SCHEMAS);assert result['fixture_conformant']
        else:
            b,m=stage_fixture(case['stage']);b.request['expected_outcome']=case['outcome']
            statuses=None if case['outcome']=='allowed' else {'checkpoint-policy':'refuse' if case['outcome']=='denied' else 'unknown'}
            result=m.apply(b.envelope(statuses));assert result['outcome']==case['outcome'] and result['disposition']=='applied'
        assert not any(result[k] for k in ['operation_authorized','dispatch_created','platform_gate']);count+=1
    return {'cases':count,'operation_authorized':False,'dispatch_created':False,'platform_gate':False}


if __name__=='__main__':unittest.main()
