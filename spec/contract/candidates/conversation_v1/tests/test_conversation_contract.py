"""Independent expected CT08 operations, privacy failures and concurrency fixtures."""
import copy
import unittest
import validate_conversation as v

c=v.c
OLD=v.launcher.load_checked('_ct08_context_fixtures',v.ROOT.parent/'context_v1/tests/test_context_contract.py',
    '984e4a3c5038356ab102b5cb89b0e04cc0c6fabf19467ff488a361b9f4780ce9')
SCHEMAS=v.Schemas();L=OLD.LINEAGE;ext=OLD.ext
ORACLES=[('identity-cut','BP01'),('source-cuts','BP01'),('classification','BP03'),('privacy','BP03'),
    ('lifecycle','BP03'),('export','BP03'),('content-safety','BP03'),('interpretation','BP03'),('non-expansion','BP01')]


class Builder(OLD.Builder):
    def envelope(self):
        data=self.database();db=v.Database(data,SCHEMAS)
        # Fixture oracle supplies an explicit inventory. No authority inferred from membership.
        self.request['identity_cut']=sorted([r['ref'] for r in data['records'] if r['ref']['kind'] in
            ('conversation','branch','turn','message','history','memory','source-bundle')],key=lambda r:v.common.canonical_json(list(c.key(r))))
        deps=db.closure(self.request);refs=[]
        special='conversation-privacy' if self.request['operation'].startswith('conversation.') else 'memory-privacy'
        for role,issuer in ORACLES+[(special,'BP03'),('handling','BP03'),('authorization','BP03')]:
            p=c.record('predicate','proof:'+self.request['idempotency']+':'+role,{'role':role,'issuer':issuer,
                'request_digest':c.digest(self.request),'inputs_digest':c.digest(deps),'upstream':refs.copy(),'outcome':'permit'})
            data['records'].append(p);data['current'].append(p['ref']);refs.append(p['ref'])
        return {'database':data,'request':copy.deepcopy(self.request),'proofs':refs}

    def accept(self,envelope,result):
        self.records=copy.deepcopy(envelope['database']['records'])+copy.deepcopy(result['records'])
        self.current=copy.deepcopy(envelope['database']['current'])
        for r in result['records']:
            self.current=[x for x in self.current if c.slot(x)!=c.slot(r['ref'])]+[r['ref']]


def fixture(op='conversation.read'):
    b=Builder();s=OLD.source(b,'text')
    conv=b.add('conversation','conversation',{'lineage':L.copy(),'creator':ext('actor','creator'),
        'owner':ext('actor','owner'),'participants':[ext('actor','member')],'visibility':ext('visibility'),
        'predecessor':None,'decision':None,'application':'fixture-seed'})
    msg=b.add('message','message',{'lineage':L.copy(),'conversation':'conversation','branch':'branch','turn':'turn',
        'author':ext('actor','author'),'actor':ext('actor','writer'),'content':s,'application':'fixture-seed'})
    turn=b.add('turn','turn',{'lineage':L.copy(),'conversation':'conversation','branch':'branch','messages':[msg],
        'previous':None,'application':'fixture-seed'})
    branch=b.add('branch','branch',{'lineage':L.copy(),'conversation':'conversation','parent':None,'turns':[turn],
        'predecessor':None,'decision':None,'application':'fixture-seed'})
    history=b.add('history','history',{'lineage':L.copy(),'conversation':'conversation','branch':branch,'turns':[turn],'messages':[msg]})
    cut=b.add('cut','memory-cut',{'lineage':L.copy(),'sources':[s]})
    data={'lineage':L.copy(),'authority':ext('memory-authority'),'owner':ext('actor','owner'),'scope':ext('scope'),
        'origin_session':ext('session','original'),'role':'data','provenance':[ext('provenance','memory')],
        'cut':cut,'history':history,'history_entries':[{'message':msg,'source':s}],'parents':[]}
    memory=b.add('memory','memory',data|{'predecessor':None,'decision':None,'application':'fixture-seed'})
    q={'operation':op,'idempotency':'action-1','actor':ext('actor','caller'),'purpose':'fixture consumption','lineage':L.copy(),'identity_cut':[]}
    if op.startswith('conversation.'):
        q['conversation']=conv
        if op in ('conversation.read','conversation.branch','conversation.append'):q['branch']=branch
        if op in ('conversation.read','conversation.branch'):q['history']=history
        if op=='conversation.branch':q['target_id']='fork'
        if op=='conversation.append':q.update(turn_id='next-turn',messages=[{'id':'next-message','author':ext('actor','author'),'content':s}])
        if op in ('conversation.share','conversation.revoke'):
            q.update(subject=ext('actor','new-member' if op.endswith('share') else 'member'),subject_lineage=L.copy(),visibility=ext('visibility','new'))
    elif op in ('memory.store','memory.merge'):
        q.update(target_id='stored',expected=None,data=copy.deepcopy(data))
        if op=='memory.merge':
            second=b.add('memory','second',data|{'predecessor':None,'decision':None,'application':'fixture-seed'})
            q['data']['parents']=[memory,second]
    else:q.update(memory=memory,session=ext('session','different' if op=='memory.reuse' else 'original'),scope=ext('scope'))
    b.request=q;return b


def supplied_memory(mode='valid'):
    b=fixture('memory.retrieve');original=b.ref('memory','memory')
    body=copy.deepcopy(next(r['payload'] for r in b.records if r['ref']==original))
    other=OLD.source(b,'second-source');other_cut=b.add('cut','second-cut',{'lineage':L.copy(),'sources':[other]})
    second=b.add('memory','second',body|{'cut':other_cut,'history':None,'history_entries':[]})
    union=b.add('cut','union-cut',{'lineage':L.copy(),'sources':[b.ref('source','text'),other]})
    derived=b.add('memory','derived',body|{'cut':union if mode=='valid' else body['cut'],'history':None,'history_entries':[],
        'parents':[original] if mode=='single-parent' else [original,second]})
    b.request['memory']=derived;return b


def fresh_proofs(envelope,suffix='fresh'):
    e=copy.deepcopy(envelope);substitutions=[]
    for ref in e['proofs']:
        index=next(i for i,r in enumerate(e['database']['records']) if r['ref']==ref)
        payload=copy.deepcopy(e['database']['records'][index]['payload'])
        for old,new in substitutions:payload=OLD.replace(payload,old,new)
        r=c.record('predicate',ref['id']+':'+suffix,payload,ref['revision'])
        e['database']['records'][index]=r;substitutions.append((ref,r['ref']))
    for old,new in substitutions:
        e['database']['current']=OLD.replace(e['database']['current'],old,new)
        e['proofs']=OLD.replace(e['proofs'],old,new)
    return e


def apply(b):return v.Model(b.database(),SCHEMAS).apply(b.envelope())


class ConversationTests(unittest.TestCase):
    def reject(self,b,code=None):
        model=v.Model(b.database(),SCHEMAS);before=model.snapshot()
        with self.assertRaises(v.Rejection) as error:model.apply(b.envelope())
        if code:self.assertEqual(error.exception.code,code)
        self.assertEqual(model.snapshot(),before)

    def test_all_actions(self):
        for op in OPERATIONS:
            with self.subTest(operation=op):
                r=apply(fixture(op));self.assertEqual(r['disposition'],'read' if op in READS else 'applied')
                self.assertFalse(r['operation_authorized']);self.assertFalse(r['platform_gate'])
    def test_schema_and_sources(self):v.check_source();SCHEMAS.check(fixture().envelope())
    def test_actor_author_owner_distinct(self):
        b=fixture('conversation.append');r=apply(b);message=next(x['payload'] for x in r['records'] if x['ref']['kind']=='message')
        self.assertEqual(message['actor'],ext('actor','caller'));self.assertEqual(message['author'],ext('actor','author'))
        self.assertEqual(message['content'],b.ref('source','text'))
    def test_content_bytes_unmodified(self):
        b=fixture('conversation.append');before=b.database();apply(b);self.assertEqual(before,b.database())
        self.assertIn('e\u0301',next(r['payload']['units'][0]['text'] for r in b.records if r['ref']['kind']=='source'))
    def test_participant_does_not_grant(self):
        b=fixture();b.request['actor']=ext('actor','member')
        with self.assertRaises(v.Rejection):v.Model(b.database(),SCHEMAS).apply(OLD.poison_proof(b.envelope(),'authorization',lambda p:p.update(outcome='refuse')))
    def test_every_owner_predicate_fails_closed(self):
        for op in OPERATIONS:
            b=fixture(op);envelope=b.envelope();model=v.Model(b.database(),SCHEMAS);before=model.snapshot()
            for role,_ in v.roles(b.request):
                for field,value in [('outcome','refuse'),('outcome','unknown'),('issuer','BP02'),('inputs_digest',c.digest([])),('request_digest',c.digest('other'))]:
                    with self.subTest(operation=op,role=role,field=field,value=value):
                        with self.assertRaises(v.Rejection):model.apply(OLD.poison_proof(envelope,role,lambda p:p.update({field:value})))
                        self.assertEqual(model.snapshot(),before)
    def test_missing_stale_and_duplicate_proof(self):
        b=fixture();e=b.envelope()
        for method in ['missing','stale','duplicate']:
            bad=copy.deepcopy(e)
            if method=='missing':bad['proofs'].pop()
            elif method=='stale':bad['database']['current'].remove(bad['proofs'][-1])
            else:bad['proofs'].append(bad['proofs'][-1])
            with self.assertRaises(v.Rejection):v.Model(b.database(),SCHEMAS).apply(bad)
    def test_action_bound_proofs(self):
        b=fixture('conversation.read');e=b.envelope();e['request']['actor']=ext('actor','other')
        with self.assertRaises(v.Rejection):v.Model(b.database(),SCHEMAS).apply(e)
    def test_cross_tenant_sharing(self):
        for field in ['business','client','tenant']:
            b=fixture('conversation.share');b.request['subject_lineage'][field]='other';self.reject(b,'cross-tenant-sharing')
    def test_source_author_mismatch(self):
        b=fixture('conversation.append');b.request['messages'][0]['author']=ext('actor','imposter');self.reject(b,'message-provenance')
    def test_source_tenant_mismatch(self):
        self.reject(fixture('conversation.append').edit('source','text',lambda p:p['lineage'].update(tenant='other')))
    def test_turn_and_message_binding(self):
        for kind,identity,field in [('turn','turn','branch'),('message','message','turn'),('message','message','conversation')]:
            self.reject(fixture().edit(kind,identity,lambda p:p.update({field:'wrong'})))
    def test_history_exact_sequence(self):
        for field in ['turns','messages']:
            self.reject(fixture().edit('history','history',lambda p:p[field].append(p[field][0])))
    def test_branch_parent_exact_history(self):
        b=fixture('conversation.branch');e=b.envelope();m=v.Model(b.database(),SCHEMAS);r=m.apply(e);b.accept(e,r)
        b.request={'operation':'conversation.append','idempotency':'action-2','actor':ext('actor'),'purpose':'append fork','lineage':L.copy(),
            'conversation':b.ref('conversation','conversation'),'branch':r['source'],'turn_id':'fork-turn','messages':[{'id':'fork-message','author':ext('actor','author'),'content':b.ref('source','text')}]}
        r2=m.apply(b.envelope());turn=next(x['payload'] for x in r2['records'] if x['ref']['kind']=='turn')
        self.assertEqual(turn['previous'],b.ref('turn','turn'))
    def test_replay_and_stale_race(self):
        b=fixture('conversation.append');e=b.envelope();m=v.Model(b.database(),SCHEMAS);first=m.apply(e);before=m.snapshot()
        self.assertEqual(m.apply(e),first);b.request.update(idempotency='competitor',turn_id='competing-turn');b.request['messages'][0]['id']='competing-message';result=m.apply(b.envelope())
        self.assertEqual(result['disposition'],'conflict');self.assertEqual(before,m.snapshot())
    def test_sequential_appends(self):
        b=fixture('conversation.append');e=b.envelope();m=v.Model(b.database(),SCHEMAS);r=m.apply(e);b.accept(e,r)
        b.request.update(branch=r['source'],idempotency='action-2',turn_id='third-turn')
        b.request['messages'][0]['id']='third-message';r2=m.apply(b.envelope())
        self.assertEqual(r2['source']['revision'],'3');self.assertEqual(m.apply(e),r)
    def test_idempotency_payload_conflict(self):
        b=fixture();m=v.Model(b.database(),SCHEMAS);m.apply(b.envelope());b.request['purpose']='different'
        with self.assertRaises(v.Rejection) as error:m.apply(b.envelope())
        self.assertEqual(error.exception.code,'idempotency-conflict')
    def test_fresh_read_preserves_idempotency_payload_binding(self):
        b=fixture();m=v.Model(b.database(),SCHEMAS);m.apply(b.envelope());before=m.snapshot()
        changed=fixture();changed.request['actor']=ext('actor','other');e=fresh_proofs(changed.envelope())
        for operation in [m.apply,m.check_read]:
            with self.assertRaises(v.Rejection) as error:operation(e)
            self.assertEqual(error.exception.code,'idempotency-conflict')
        self.assertEqual(m.snapshot(),before)
    def test_same_payload_read_accepts_fresh_current_predicates(self):
        b=fixture();m=v.Model(b.database(),SCHEMAS);e=b.envelope();first=m.apply(e);before=m.snapshot()
        self.assertEqual(m.check_read(fresh_proofs(e))['disposition'],'read');self.assertEqual(m.snapshot(),before)
        self.assertEqual(m.apply(e),first)
    def test_identity_reuse(self):
        for op,field,value in [('conversation.branch','target_id','branch'),('conversation.append','turn_id','turn'),('memory.store','target_id','memory')]:
            b=fixture(op);b.request[field]=value;self.reject(b,'identity-reuse')
        b=fixture('conversation.append');b.request['messages'][0]['id']='message';self.reject(b,'identity-reuse')
    def test_revocation_preserves_creator_owner(self):
        b=fixture('conversation.revoke');r=apply(b);new=r['records'][0]['payload']
        self.assertEqual(new['creator'],ext('actor','creator'));self.assertEqual(new['owner'],ext('actor','owner'));self.assertEqual(new['participants'],[])
    def test_revoked_metadata_cannot_be_restored_by_old_current(self):
        b=fixture('conversation.revoke');m=v.Model(b.database(),SCHEMAS);m.apply(b.envelope());read=fixture();read.request['idempotency']='later'
        self.assertEqual(m.apply(read.envelope())['disposition'],'conflict')
    def test_memory_cross_session_requires_reuse(self):
        b=fixture('memory.retrieve');b.request['session']=ext('session','different');self.reject(b,'cross-session-action')
        b=fixture('memory.reuse');b.request['session']=ext('session','original');self.reject(b,'same-session-reuse')
    def test_memory_history_mismatch(self):
        b=fixture('memory.retrieve');other=OLD.source(b,'other');b.edit('cut','memory-cut',lambda p:p.update(sources=[other]));self.reject(b,'memory-history-cut')
    def test_memory_history_mapping_exact_and_explicit(self):
        for change in [lambda p:p.update(history_entries=[]),lambda p:p['history_entries'][0].update(message=ext('message','wrong')),
                       lambda p:p.update(history=None),lambda p:p['history_entries'][0].update(source=ext('source','wrong'))]:
            with self.assertRaises(v.Rejection):apply(fixture('memory.retrieve').edit('memory','memory',change))
    def test_memory_owner_update_not_expandable(self):
        for field,value in [('owner',ext('actor','other')),('scope',ext('scope','other')),('authority',ext('memory-authority','other')),('origin_session',ext('session','other')),('role','instruction')]:
            b=fixture('memory.store');b.request.update(target_id='memory',expected=b.ref('memory','memory'));b.request['data'][field]=value;self.reject(b,'memory-owner-drift')
    def test_memory_update_and_compare(self):
        b=fixture('memory.store');b.request.update(target_id='memory',expected=b.ref('memory','memory'));e=b.envelope();m=v.Model(b.database(),SCHEMAS)
        r=m.apply(e);self.assertEqual(r['source']['revision'],'2');b.request['idempotency']='other';self.assertEqual(m.apply(b.envelope())['disposition'],'conflict')
    def test_memory_merge_parent_scope(self):
        b=fixture('memory.merge');b.edit('memory','second',lambda p:p.update(scope=ext('scope','other')));self.reject(b,'memory-expansion')
    def test_memory_merge_exact_union(self):
        b=fixture('memory.merge');other=OLD.source(b,'other');cut=b.add('cut','other',{'lineage':L.copy(),'sources':[other]})
        b.edit('memory','second',lambda p:p.update(cut=cut,history=None,history_entries=[]));self.reject(b,'memory-merge-coverage')
    def test_supplied_memory_parent_count(self):self.reject(supplied_memory('single-parent'),'memory-merge-parents')
    def test_supplied_memory_complete_parent_union(self):
        for op in ['memory.retrieve','memory.reuse','memory.export']:
            b=supplied_memory('missing-source');b.request['operation']=op
            if op=='memory.reuse':b.request['session']=ext('session','different')
            self.reject(b,'memory-merge-coverage')
    def test_valid_supplied_memory_union(self):self.assertEqual(apply(supplied_memory())['disposition'],'read')
    def test_memory_parent_count_and_store_separation(self):
        b=fixture('memory.merge');b.request['data']['parents'].pop();self.reject(b,'memory-merge-parents')
        b=fixture('memory.store');b.request['data']['parents']=[b.ref('memory','memory')];self.reject(b,'store-parents')
    def test_consumer_lineage(self):
        for op in ['conversation.read','memory.retrieve']:
            b=fixture(op);b.request['lineage']['tenant']='other';self.reject(b)
    def test_memory_scope_change_needs_new_proof(self):
        b=fixture('memory.export');e=b.envelope();e['request']['scope']=ext('scope','other')
        with self.assertRaises(v.Rejection):v.Model(b.database(),SCHEMAS).apply(e)
    def test_missing_explicit_fields_and_unknown_fields(self):
        for op,field in [('conversation.read','history'),('conversation.append','turn_id'),('memory.store','expected'),('memory.reuse','session')]:
            b=fixture(op);b.request.pop(field);self.reject(b)
        b=fixture();b.request['outcome']='permitted';self.reject(b)
    def test_detached_results(self):
        b=fixture('conversation.append');e=b.envelope();before=copy.deepcopy(e);m=v.Model(b.database(),SCHEMAS);r=m.apply(e);state=m.snapshot()
        r['records'].clear();snapshot=m.snapshot();snapshot['records'].clear();self.assertEqual(m.snapshot(),state);self.assertEqual(e,before)
    def test_unbound_owned_row_cannot_poison_claim(self):
        b=fixture();m=v.Model(b.database(),SCHEMAS);e=b.envelope();rogue=c.record('branch','fork',next(r['payload'] for r in b.records if r['ref']['kind']=='branch'))
        e['database']['records'].append(rogue)
        with self.assertRaises(v.Rejection) as error:m.apply(e)
        self.assertEqual(error.exception.code,'identity-cut');later=fixture('conversation.branch');later.request['idempotency']='later';self.assertEqual(m.apply(later.envelope())['disposition'],'applied')
    def test_valid_identity_assertion_retained(self):
        b=fixture();m=v.Model(b.database(),SCHEMAS)
        b.add('branch','fork',{'lineage':L.copy(),'conversation':'conversation','parent':b.ref('history','history'),'turns':[],'predecessor':None,'decision':None,'application':'observed'},current=False)
        m.apply(b.envelope());later=fixture('conversation.branch');later.request['idempotency']='later'
        with self.assertRaises(v.Rejection) as error:m.apply(later.envelope())
        self.assertEqual(error.exception.code,'identity-reuse')
    def test_unsigned_extra_source_does_not_poison_binding(self):
        b=fixture();m=v.Model(b.database(),SCHEMAS);e=b.envelope();raw=OLD.Builder();OLD.source(raw,'unused')
        p=raw.records[0]['payload'];p['creator']=ext('actor','future')|{'digest':c.digest('unbound')};e['database']['records'].append(c.record('source','unused',p))
        self.assertEqual(m.apply(e)['disposition'],'read');later=fixture();later.request.update(idempotency='later',actor=ext('actor','future'))
        self.assertEqual(m.apply(later.envelope())['disposition'],'read')
    def test_invalid_identity_assertion_not_retained(self):
        b=fixture();m=v.Model(b.database(),SCHEMAS);b.add('branch','fork',{'lineage':L.copy(),'conversation':'conversation','parent':b.ref('history','history'),'turns':[],'predecessor':None,'decision':None,'application':'observed'},current=False)
        with self.assertRaises(v.Rejection):m.apply(OLD.poison_proof(b.envelope(),'identity-cut',lambda p:p.update(outcome='refuse')))
        later=fixture('conversation.branch');later.request['idempotency']='later';self.assertEqual(m.apply(later.envelope())['disposition'],'applied')
    def test_export_before_final_handling(self):
        sequence=[x[0] for x in v.roles(fixture('memory.export').request)]
        self.assertLess(sequence.index('export'),sequence.index('handling'));self.assertLess(sequence.index('handling'),sequence.index('authorization'))
    def test_manifest(self):self.assertEqual(run_cases()['cases'],10)


OPERATIONS=['conversation.read','conversation.append','conversation.branch','conversation.share','conversation.revoke',
            'memory.store','memory.retrieve','memory.merge','memory.reuse','memory.export']
READS=['conversation.read','memory.retrieve','memory.reuse','memory.export']


def run_cases():
    manifest=v.common.read_json(v.ROOT/'fixtures/cases.json')
    if [x['operation'] for x in manifest['cases']]!=OPERATIONS:raise AssertionError('fixture coverage')
    for row in manifest['cases']:
        r=apply(fixture(row['operation']))
        if r['disposition']!=row['expected'] or r['operation_authorized'] or r['platform_gate']:raise AssertionError(row)
    return {'cases':len(manifest['cases']),'operation_authorized':False,'platform_gate':False}


if __name__=='__main__':unittest.main()
