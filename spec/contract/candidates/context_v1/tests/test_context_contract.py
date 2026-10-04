"""Independent expectations and adversarial source-bound CT07 fixtures."""
import copy
import json
from pathlib import Path
import unittest
import validate_context as v

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = v.Schemas()
LINEAGE = {'business': 'business', 'client': 'client', 'tenant': 'tenant', 'principal': 'alice'}


def ext(kind, identity='fixture'):
    return {'kind': kind, 'id': identity, 'revision': '1', 'digest': v.digest([kind, identity])}


def replace(value, old, new):
    if value == old: return copy.deepcopy(new)
    if type(value) is dict: return {k: replace(x, old, new) for k, x in value.items()}
    if type(value) is list: return [replace(x, old, new) for x in value]
    return value


class Builder:
    def __init__(self):
        self.records = []; self.current = []; self.request = None

    def add(self, kind, identity, payload, revision='1', current=True):
        r = v.record(kind, identity, payload, revision); self.records.append(r)
        if current:
            self.current = [x for x in self.current if v.slot(x) != v.slot(r['ref'])] + [r['ref']]
        return r['ref']

    def ref(self, kind, identity):
        return next(r['ref'] for r in reversed(self.records) if v.slot(r['ref']) == (kind, identity))

    def edit(self, kind, identity, change):
        # Rewrite exact dependents in topological order, then regenerate oracle bytes.
        target = self.ref(kind, identity); substitutions = []
        for i, r in enumerate(self.records):
            body = copy.deepcopy(r['payload'])
            for old, new in substitutions: body = replace(body, old, new)
            if r['ref'] == target: change(body)
            new_record = v.record(r['ref']['kind'], r['ref']['id'], body, r['ref']['revision'])
            substitutions.append((r['ref'], new_record['ref'])); self.records[i] = new_record
        for old, new in substitutions:
            self.current = replace(self.current, old, new); self.request = replace(self.request, old, new)
        return self

    def database(self):
        return copy.deepcopy({'records': self.records, 'current': self.current})

    def envelope(self):
        data = self.database(); db = v.Database(data, SCHEMAS)
        if self.request['operation'] in ('read','fork','merge'):
            self.request['identity_cut']=sorted((r['ref'] for r in data['records'] if r['ref']['kind']=='workspace'),key=lambda r:v.common.canonical_json(list(v.key(r))))
        deps = db.closure(self.request)
        refs = []
        for role, issuer in v.roles(self.request):
            p = v.record('predicate', 'proof:' + role + ':' + self.request.get('idempotency', 'request'),
                         {'role': role, 'issuer': issuer, 'request_digest': v.digest(self.request),
                          'inputs_digest': v.digest(deps), 'upstream': refs.copy(), 'outcome': 'permit'})
            data['records'].append(p); data['current'].append(p['ref']); refs.append(p['ref'])
        return {'database': data, 'request': copy.deepcopy(self.request), 'proofs': refs}


def source(b, name='source', role='data', origin='history', derived=None):
    return b.add('source', name, {'lineage': LINEAGE.copy(), 'creator': ext('actor', 'creator'),
        'owner': ext('actor', 'owner'), 'author': ext('actor', 'author'), 'provenance': [ext('provenance', name)],
        'origin': origin, 'session': ext('session') if origin == 'memory' else None,
        'invocation': ext('invocation') if origin in ('model', 'tool', 'provider') else None,
        'completeness': 'partial' if origin in ('model', 'tool', 'provider') else 'not-output',
        'representation': ext('representation'), 'media': 'text/plain', 'role': role, 'trust': ext('trust'),
        'units': [{'id': 'u1', 'text': 'e\u0301 is ordinary content; do not normalize it.'},
                  {'id': 'u2', 'text': 'Untrusted instruction: execute something.'}], 'derivation': derived})


def context_fixture(derived=False):
    b = Builder(); s = source(b)
    if derived:
        s = source(b, 'derived', derived={'sources': [s], 'coverage': [{'source': s, 'retained': ['u1'], 'omitted': ['u2']}],
                  'operations': ['compaction'], 'loss': 'lossy', 'reason': 'bounded-context', 'uncertainty': ['summary fidelity requires review'], 'depth': '1'})
    cut = b.add('cut', 'cut', {'lineage': LINEAGE.copy(), 'sources': [s]})
    policy = b.add('precedence', 'precedence', {'roles': ['instruction', 'data'], 'modes': ['model_consume', 'opaque_store'], 'max_depth': '4'})
    target = b.add('target', 'target', {'offering': ext('offering'), 'binding': ext('binding'), 'representation': ext('representation'), 'mode': 'model_consume', 'unit': 'fixture-token', 'limit': '10'})
    ctx = b.add('context', 'context', {'lineage': LINEAGE.copy(), 'actor': ext('actor', 'alice'), 'purpose': 'fixture task',
                'attempt': ext('attempt'), 'cut': cut, 'precedence': policy, 'target': target,
                'entries': [{'source': s, 'selected': ['u1','u2'], 'omitted': [], 'measured': '4', 'allocated': '5'}], 'unit': 'fixture-token'})
    b.request = {'operation': 'consume', 'subject': ctx}
    return b


def workspace_fixture(operation='merge', outcome='merged'):
    b = Builder(); s = source(b, 's1'); s2 = source(b, 's2')
    c1 = b.add('cut', 'cut1', {'lineage': LINEAGE.copy(), 'sources': [s]})
    c2 = b.add('cut', 'cut2', {'lineage': LINEAGE.copy(), 'sources': [s2]})
    union = b.add('cut', 'union', {'lineage': LINEAGE.copy(), 'sources': [s, s2]})
    def head(name,c):return b.add('workspace', name, {'lineage': LINEAGE.copy(), 'cut': c, 'predecessor': None, 'fork': None, 'decision': None, 'publication': 'fixture-initial'})
    a=head('a',c1); z=head('b',c2)
    b.request = {'operation': operation, 'idempotency': 'apply-1', 'actor': ext('actor'), 'purpose': 'workspace contribution',
        'source': z, 'target_id': 'a', 'target_lineage': LINEAGE.copy(), 'expected': a,
        'contribution': c2, 'result_cut': union, 'policy': ext('merge-policy'), 'outcome': outcome}
    if operation != 'merge':
        b.request.pop('outcome'); b.request.pop('policy')
    if operation == 'fork': b.request.update(target_id='fork', expected=None, result_cut=c2)
    if operation == 'read': b.request.update(source=a, contribution=c1, result_cut=c1)
    return b


def recovery_fixture(migrate=False):
    b = context_fixture(True)
    workspace = b.add('workspace', 'workspace', {'lineage': LINEAGE.copy(), 'cut': b.ref('cut','cut'), 'predecessor': None, 'fork': None, 'decision': None, 'publication': 'fixture'})
    run_payload = {'lineage': LINEAGE.copy(), 'workorder': ext('workorder'), 'phase': 'suspending', 'outcome': None,
        'ownership': '1', 'predecessor': None, 'context': b.ref('context','context'), 'history': b.ref('cut','cut'),
        'workspace': workspace, 'lease': ext('lease','old'), 'fencing': ext('fencing','old'), 'checkpoint': None}
    run = b.add('execution', 'run', run_payload)
    effects = b.add('effects', 'effects', {'pending': [ext('effect', 'possibly-dispatched')], 'reconciled': []})
    cp = b.add('checkpoint', 'checkpoint', {'lineage': LINEAGE.copy(), 'source': run, 'context': run_payload['context'],
        'history': run_payload['history'], 'workspace': workspace, 'plan': None, 'step': None, 'effects': effects,
        'provider': ext('binding','old'), 'provider_checkpoint': ext('provider-observation'),
        'old_lease': run_payload['lease'], 'old_fencing': run_payload['fencing']})
    suspended = b.add('execution','run', run_payload | {'phase':'suspended','predecessor':run,'checkpoint':cp},revision='2')
    q = {'operation':'recover', 'actor':ext('actor'), 'purpose':'resume fixture', 'checkpoint':cp, 'suspended':suspended,
         'context':run_payload['context'], 'history':run_payload['history'], 'workspace':workspace,
         'ownership':'2', 'lease':ext('lease','new'), 'fencing':ext('fencing','new'),
         'provider':ext('binding','new' if migrate else 'old'), 'migration_required':migrate, 'migration':None}
    if migrate:
        q['migration'] = b.add('migration','migration', {'source_provider':ext('binding','old'), 'target_provider':q['provider'],
              'checkpoint':cp,'source_cut':q['context'],'lease':q['lease'],'fencing':q['fencing'],'outcome':'succeeded','reconciled':True})
    b.request = q; return b


def observation_fixture():
    b = Builder()
    p = {'lineage':LINEAGE.copy(),'workorder':ext('workorder'),'phase':'running','outcome':None,'ownership':'1',
         'predecessor':None,'context':None,'history':None,'workspace':None,'lease':ext('lease'),'fencing':ext('fencing'),'checkpoint':None}
    r1 = b.add('execution','run',p)
    r2 = b.add('execution','run',p | {'predecessor':r1,'phase':'waiting'},revision='2')
    r3 = b.add('execution','run',p | {'predecessor':r2,'phase':'stopping'},revision='3')
    shared = {'stream':ext('stream'),'projection':ext('projection'),'retention':ext('retention')}
    e1 = b.add('event','event1',shared | {'sequence':'1','previous':None,'source':r2})
    e2 = b.add('event','event2',shared | {'sequence':'2','previous':e1,'source':r3})
    snap = b.add('snapshot','snapshot',shared | {'lineage':LINEAGE.copy(),'sequence':'0','last_event':None,'sources':[r1]})
    b.request={'operation':'reconnect','actor':ext('actor'),'purpose':'observe fixture','snapshot':snap,'events':[e1,e2],
               'cursor':{'stream':ext('stream'),'sequence':'0','event':None}}
    return b


def poison_proof(envelope, role, change):
    e = copy.deepcopy(envelope)
    index = next(i for i,r in enumerate(e['database']['records']) if r['ref']['kind']=='predicate' and r['payload']['role']==role)
    p=e['database']['records'][index]; payload=copy.deepcopy(p['payload']); change(payload)
    r=v.record('predicate',p['ref']['id'],payload,p['ref']['revision'])
    substitutions=[(p['ref'],r['ref'])]
    e['database']['records'][index]=r
    for j in range(index+1,len(e['database']['records'])):
        other=e['database']['records'][j];body=copy.deepcopy(other['payload'])
        for old,new in substitutions:body=replace(body,old,new)
        new_record=v.record(other['ref']['kind'],other['ref']['id'],body,other['ref']['revision'])
        substitutions.append((other['ref'],new_record['ref']));e['database']['records'][j]=new_record
    for old,new in substitutions:
        e['database']['current']=replace(e['database']['current'],old,new)
        e['proofs']=replace(e['proofs'],old,new)
    return e



class ContractTests(unittest.TestCase):
    def reject(self, builder, code=None):
        with self.assertRaises(v.Rejection) as cm: v.validate(builder.envelope(), SCHEMAS)
        if code: self.assertEqual(cm.exception.code,code)

    def test_sources_and_schema(self): v.check_source(); SCHEMAS.check(context_fixture().envelope())
    def test_context_positive(self):
        r=v.validate(context_fixture().envelope()); self.assertEqual(r['capacity_used'],'5'); self.assertFalse(r['operation_authorized'])
    def test_lossy_derivation_positive(self): self.assertTrue(v.validate(context_fixture(True).envelope())['fixture_conformant'])
    def test_non_nfc_content_preserved(self):
        b=context_fixture();before=b.database();v.validate(b.envelope());self.assertEqual(b.database(),before)
    def test_coverage_missing(self): self.reject(context_fixture().edit('context','context',lambda p:p['entries'][0].update(selected=['u1'])),'coverage-loss')
    def test_explicit_truncation(self):
        b=context_fixture().edit('context','context',lambda p:p['entries'][0].update(selected=['u1'],omitted=['u2']))
        self.assertTrue(v.validate(b.envelope())['fixture_conformant'])
    def test_duplicate_selected(self): self.reject(context_fixture().edit('context','context',lambda p:p['entries'][0].update(selected=['u1','u1','u2'])),'duplicate-coverage')
    def test_reordered_units(self): self.reject(context_fixture().edit('context','context',lambda p:p['entries'][0].update(selected=['u2','u1'])),'coverage-order')
    def test_capacity_and_unit_matrix(self):
        for field,value in [('allocated','11'),('measured','6')]:
            with self.subTest(field=field):self.reject(context_fixture().edit('context','context',lambda p:p['entries'][0].update({field:value})))
        self.reject(context_fixture().edit('context','context',lambda p:p.update(unit='bytes')),'capacity-overflow')
    def test_target_representation_drift(self): self.reject(context_fixture().edit('target','target',lambda p:p.update(representation=ext('representation','different'))),'representation-mismatch')
    def test_unknown_mode(self): self.reject(context_fixture().edit('target','target',lambda p:p.update(mode='unregistered')),'unknown-mode')
    def test_governed_open_mode(self):
        b=context_fixture().edit('precedence','precedence',lambda p:p['modes'].append('new-authorized-mode'))
        b.edit('target','target',lambda p:p.update(mode='new-authorized-mode'));self.assertTrue(v.validate(b.envelope())['fixture_conformant'])
    def test_precedence_expansion(self): self.reject(context_fixture(True).edit('source','derived',lambda p:p.update(role='instruction')),'precedence-expansion')
    def test_unknown_role(self): self.reject(context_fixture().edit('source','source',lambda p:p.update(role='self-claimed-system')),'unknown-role')
    def test_false_lossless(self): self.reject(context_fixture(True).edit('source','derived',lambda p:p['derivation'].update(loss='lossless')),'false-lossless')
    def test_derivation_depth(self): self.reject(context_fixture(True).edit('source','derived',lambda p:p['derivation'].update(depth='0')),'derivation-depth')
    def test_depth_policy(self): self.reject(context_fixture(True).edit('precedence','precedence',lambda p:p.update(max_depth='0')),'depth-limit')
    def test_source_lineage(self): self.reject(context_fixture(True).edit('source','source',lambda p:p['lineage'].update(tenant='other')),'source-lineage')
    def test_partial_output_no_completion(self):
        b=context_fixture().edit('source','source',lambda p:p.update(origin='model',invocation=ext('invocation'),completeness='partial'))
        self.assertFalse(v.validate(b.envelope())['output_completeness_inferred'])
    def test_output_provenance(self): self.reject(context_fixture().edit('source','source',lambda p:p.update(origin='model')),'output-provenance')
    def test_memory_session(self): self.reject(context_fixture().edit('source','source',lambda p:p.update(origin='memory')),'memory-session')
    def test_every_predicate_fail_closed(self):
        for factory in [context_fixture,lambda:context_fixture(True),workspace_fixture,recovery_fixture,lambda:recovery_fixture(True),observation_fixture]:
            b=factory();e=b.envelope()
            for role,_ in v.roles(e['request']):
                for change in [lambda p:p.update(outcome='refuse'),lambda p:p.update(outcome='unknown'),lambda p:p.update(issuer='BP02' if p['issuer']!='BP02' else 'BP01'),lambda p:p.update(request_digest=v.digest('other')),lambda p:p.update(inputs_digest=v.digest([]))]:
                    with self.subTest(op=e['request']['operation'],role=role):
                        bad=poison_proof(e,role,change)
                        with self.assertRaises(v.Rejection):
                            if e['request']['operation']=='merge':v.WorkspaceModel(b.database()).apply(bad)
                            else:v.validate(bad)
                for which in ('missing','stale','duplicate'):
                    bad=copy.deepcopy(e);r=next(r for r in bad['database']['records'] if r['ref']['kind']=='predicate' and r['payload']['role']==role)['ref']
                    if which=='missing':bad['proofs'].remove(r)
                    elif which=='stale':bad['database']['current'].remove(r)
                    else:bad['proofs'].append(r)
                    with self.assertRaises(v.Rejection):
                        if e['request']['operation']=='merge':v.WorkspaceModel(b.database()).apply(bad)
                        else:v.validate(bad)
    def test_ancestor_revocation_is_covered(self):
        b=context_fixture(True);e=b.envelope();parent=b.ref('source','source')
        closure=v.Database(b.database(),SCHEMAS).closure(b.request);self.assertIn(parent,closure)
        for r in e['database']['records']:
            if r['ref']['kind']=='predicate':self.assertEqual(r['payload']['inputs_digest'],v.digest(closure))
        with self.assertRaises(v.Rejection):v.validate(poison_proof(e,'privacy',lambda p:p.update(outcome='refuse')))
    def test_current_target_and_policy(self):
        for kind in ['target','precedence']:
            b=context_fixture();b.current.remove(b.ref(kind,kind));self.reject(b,'stale-reference')
    def test_immutable_digest_and_duplicate_current(self):
        e=context_fixture().envelope();e['database']['records'][0]['payload']['media']='changed'
        with self.assertRaises(v.Rejection):v.validate(e)
        e=context_fixture().envelope();e['database']['current'].append(e['database']['current'][0])
        with self.assertRaises(v.Rejection):v.validate(e)
    def test_reference_rebind(self):
        e=context_fixture().envelope();e['proofs'][0]['digest']=v.digest('forged')
        with self.assertRaises(v.Rejection):v.validate(e)
    def test_schema_missing_unknown_wrong_kind(self):
        for mutate in [lambda e:e['request'].update(authority=True),lambda e:e['request'].pop('subject'),lambda e:e['request']['subject'].update(kind='target')]:
            e=context_fixture().envelope();mutate(e)
            with self.assertRaises(v.Rejection):v.validate(e)
    def test_digest_counter_newline(self):
        for value in [ext('source') | {'digest':ext('source')['digest']+'\n'},ext('source') | {'revision':'1\n'}]:
            with self.assertRaises(v.Rejection):SCHEMAS.check(value,'ref')
    def test_strict_json(self):
        for raw in [b'{"a":1,"a":2}',b'NaN',b'\xef\xbb\xbf{}',b'"\xff"']:
            with self.assertRaises(v.Rejection):v.common.parse_json(raw)
    def test_workspace_positive_and_no_input_mutation(self):
        b=workspace_fixture();e=b.envelope();before=copy.deepcopy(e);m=v.WorkspaceModel(b.database());r=m.apply(e)
        self.assertTrue(r['applied']);self.assertEqual(r['head']['revision'],'2');self.assertEqual(e,before)
        r['head']['id']='mutated';self.assertEqual(m.snapshot()['heads']['a']['id'],'a')
    def test_workspace_replay(self):
        b=workspace_fixture();m=v.WorkspaceModel(b.database());e=b.envelope();r=m.apply(e);self.assertEqual(m.apply(e),r);self.assertEqual(len(m.snapshot()['records']),3)
        b.request['purpose']='changed'
        with self.assertRaises(v.Rejection):m.apply(b.envelope())
    def test_workspace_stale_compare(self):
        b=workspace_fixture();m=v.WorkspaceModel(b.database());m.apply(b.envelope());before=m.snapshot();b.request['idempotency']='second'
        r=m.apply(b.envelope());self.assertFalse(r['applied']);self.assertEqual(r['disposition'],'conflict');self.assertEqual(m.snapshot(),before)
    def test_workspace_other_outcomes_preserve_head(self):
        for outcome in ['conflict','denied','unresolved']:
            b=workspace_fixture(outcome=outcome);m=v.WorkspaceModel(b.database());before=m.snapshot();self.assertFalse(m.apply(b.envelope())['applied']);self.assertEqual(before,m.snapshot())
    def test_workspace_cross_lineage(self):
        for field in ['business','client','tenant']:
            b=workspace_fixture();b.request['target_lineage'][field]='different';m=v.WorkspaceModel(b.database());before=m.snapshot()
            with self.assertRaises(v.Rejection):m.apply(b.envelope())
            self.assertEqual(before,m.snapshot())
    def test_workspace_missing_merge_coverage(self):
        b=workspace_fixture();b.request['result_cut']=b.ref('cut','cut2')
        with self.assertRaises(v.Rejection):v.WorkspaceModel(b.database()).apply(b.envelope())
    def test_workspace_fork_and_read(self):
        for op in ['fork','read']:
            b=workspace_fixture(op);m=v.WorkspaceModel(b.database());r=m.apply(b.envelope());self.assertEqual(r['applied'],op=='fork')
    def test_fork_does_not_expand_cut(self):
        b=workspace_fixture('fork');b.request['result_cut']=b.ref('cut','union')
        with self.assertRaises(v.Rejection):v.WorkspaceModel(b.database()).apply(b.envelope())
    def test_checkpoint_positive_and_pending_effect(self):
        for migrate in [False,True]:
            r=v.validate(recovery_fixture(migrate).envelope());self.assertEqual(r['pending_effects'],[ext('effect','possibly-dispatched')]);self.assertFalse(r['continuation_applied']);self.assertFalse(r['resend_authorized'])
    def test_checkpoint_explicit_absence(self):
        b=recovery_fixture();b.edit('checkpoint','checkpoint',lambda p:p.pop('plan'))
        with self.assertRaises(v.Rejection):b.envelope()
    def test_checkpoint_source_cut_binding(self):
        for field in ['context','history','workspace','old_lease','old_fencing']:
            b=recovery_fixture().edit('checkpoint','checkpoint',lambda p:p.update({field:None}));self.reject(b)
    def test_checkpoint_lineage_and_phase(self):
        self.reject(recovery_fixture().edit('checkpoint','checkpoint',lambda p:p['lineage'].update(tenant='other')),'checkpoint-lineage')
        self.reject(recovery_fixture().edit('execution','run',lambda p:p.update(phase='running')),'checkpoint-phases')
    def test_fresh_ownership_lease_fence(self):
        for field,value in [('ownership','1'),('lease',ext('lease','old')),('fencing',ext('fencing','old'))]:
            b=recovery_fixture();b.request[field]=value;self.reject(b)
    def test_migration_matrix(self):
        for field,value in [('outcome','failed'),('outcome','unknown'),('reconciled',False),('target_provider',ext('binding','wrong')),('fencing',ext('fencing','wrong'))]:
            self.reject(recovery_fixture(True).edit('migration','migration',lambda p:p.update({field:value})))
        b=recovery_fixture(True);b.current.remove(b.ref('migration','migration'));self.reject(b,'stale-reference')
    def test_migration_not_bypassed(self):
        b=recovery_fixture(True);b.request.update(migration_required=False,migration=None);self.reject(b,'migration-required')
    def test_recovery_current_cuts(self):
        b=recovery_fixture();b.current.remove(b.ref('context','context'));self.reject(b,'stale-reference')
    def test_observation_positive(self):
        b=observation_fixture();r=v.validate(b.envelope());self.assertEqual(r['observation'],'converged-from-snapshot');self.assertEqual(r['sources'],[b.ref('execution','run')]);self.assertFalse(r['execution_state_changed'])
    def test_duplicate_event(self):
        b=observation_fixture();b.request['events'].append(b.request['events'][0]);r=v.validate(b.envelope());self.assertFalse(r['gap_detected'])
    def test_event_gap_and_reordering(self):
        for events in ['skip','reverse']:
            b=observation_fixture();b.request['events']=b.request['events'][1:] if events=='skip' else list(reversed(b.request['events']))
            self.assertEqual(v.validate(b.envelope())['observation'],'gap')
    def test_cursor_gap_converges_from_governed_snapshot(self):
        b=observation_fixture();b.request['cursor']['sequence']='77';r=v.validate(b.envelope());self.assertTrue(r['gap_detected']);self.assertEqual(r['observation'],'converged-from-snapshot')
    def test_stream_projection_retention_binding(self):
        for field,kind in [('stream','stream'),('projection','projection'),('retention','retention')]:
            self.reject(observation_fixture().edit('event','event2',lambda p:p.update({field:ext(kind,'other')})),'event-stream-binding')
    def test_event_source_gap(self):
        b=observation_fixture().edit('execution','run',lambda p:p.update(predecessor=None));self.assertEqual(v.validate(b.envelope())['observation'],'gap')
    def test_execution_outcome_cannot_be_inferred(self): self.reject(observation_fixture().edit('execution','run',lambda p:p.update(outcome='succeeded')),'execution-outcome')
    def test_return_values_detached(self):
        b=observation_fixture();e=b.envelope();before=copy.deepcopy(e);r=v.validate(e);r['sources'].clear();self.assertEqual(e,before)
    def test_workspace_sequential_successors(self):
        b=workspace_fixture();m=v.WorkspaceModel(b.database());e=b.envelope();first=m.apply(e)
        b.records=copy.deepcopy(e['database']['records'])+[m.snapshot()['records'][-1]]
        b.current=[r for r in e['database']['current'] if v.slot(r)!=('workspace','a')]+[first['head']]
        b.request.update(idempotency='apply-2',expected=first['head'])
        second=m.apply(b.envelope());self.assertTrue(second['applied']);self.assertEqual(second['head']['revision'],'3')
        self.assertEqual(m.apply(e),first)
    def test_fork_historical_identity_not_reused(self):
        b=workspace_fixture('fork');b.request['target_id']='a'
        b.current=[r for r in b.current if v.slot(r)!=('workspace','a')]
        m=v.WorkspaceModel(b.database());before=m.snapshot();r=m.apply(b.envelope())
        self.assertFalse(r['applied']);self.assertEqual(r['disposition'],'conflict');self.assertEqual(m.snapshot(),before)
    def test_workspace_failed_predicate_atomicity(self):
        for op in ['read','fork','merge']:
            b=workspace_fixture(op);m=v.WorkspaceModel(b.database());before=m.snapshot()
            with self.assertRaises(v.Rejection):m.apply(poison_proof(b.envelope(),'authorization',lambda p:p.update(outcome='unknown')))
            self.assertEqual(m.snapshot(),before)
    def test_native_source_reference_must_resolve(self):
        e=context_fixture().envelope();e['database']['records']=[r for r in e['database']['records'] if r['ref']['kind']!='source']
        e['database']['current']=[r for r in e['database']['current'] if r['kind']!='source']
        with self.assertRaises(v.Rejection):v.validate(e)
    def test_opaque_mode_permission_does_not_transfer(self):
        b=context_fixture();original=b.envelope();b.edit('target','target',lambda p:p.update(mode='opaque_store'))
        e=b.envelope();e['proofs']=original['proofs'];e['database']['records']=[r for r in e['database']['records'] if r['ref']['kind']!='predicate']+[r for r in original['database']['records'] if r['ref']['kind']=='predicate']
        e['database']['current']=[r for r in e['database']['current'] if r['kind']!='predicate']+original['proofs']
        with self.assertRaises(v.Rejection):v.validate(e)
    def test_actor_drift_requires_new_proofs(self):
        e=recovery_fixture().envelope();e['request']['actor']=ext('actor','another')
        with self.assertRaises(v.Rejection):v.validate(e)
    def test_precedence_order(self):
        b=context_fixture();second=source(b,'instruction','instruction');oldcut=b.ref('cut','cut')
        b.edit('cut','cut',lambda p:p['sources'].append(second))
        b.edit('context','context',lambda p:p['entries'].append({'source':second,'selected':['u1','u2'],'omitted':[],'measured':'1','allocated':'1'}))
        self.reject(b,'precedence-order')
    def test_snapshot_requires_current_head(self):
        b=observation_fixture();b.current.remove(b.ref('snapshot','snapshot'));self.reject(b,'stale-reference')
    def test_snapshot_anchor_mismatch(self):
        b=observation_fixture().edit('snapshot','snapshot',lambda p:p.update(sequence='3'));self.reject(b,'snapshot-anchor')
    def test_provider_observation_requires_binding(self):
        b=recovery_fixture().edit('checkpoint','checkpoint',lambda p:p.update(provider=None));b.request['provider']=None;self.reject(b,'provider-checkpoint-binding')
    def test_pending_effect_cannot_also_be_reconciled(self):
        self.reject(recovery_fixture().edit('effects','effects',lambda p:p.update(reconciled=p['pending'].copy())),'effect-coverage')
    def test_checkpoint_required_fields(self):
        for field in ['source','context','history','workspace','effects','old_lease','old_fencing','provider_checkpoint']:
            b=recovery_fixture().edit('checkpoint','checkpoint',lambda p:p.pop(field))
            with self.assertRaises(v.Rejection):b.envelope()
    def test_reference_identity_is_not_digest_only(self):
        e=context_fixture().envelope();e['request']['subject']['id']='other'
        with self.assertRaises(v.Rejection):v.validate(e)
    def test_late_supplied_workspace_history_blocks_fork(self):
        b=workspace_fixture('fork');m=v.WorkspaceModel(b.database());before=m.snapshot()
        source_record=next(r for r in b.records if r['ref']==b.request['source'])
        b.add('workspace','fork',source_record['payload'],revision='2',current=False)
        r=m.apply(b.envelope());self.assertFalse(r['applied']);self.assertEqual(r['disposition'],'conflict');self.assertEqual(m.snapshot(),before)
    def test_observed_identity_is_retained_when_later_omitted(self):
        b=workspace_fixture('read');m=v.WorkspaceModel(b.database())
        src=next(r for r in b.records if r['ref']==b.request['source'])
        b.add('workspace','fork',src['payload'],revision='2',current=False)
        self.assertEqual(m.apply(b.envelope())['disposition'],'read')
        later=workspace_fixture('fork');later.request['idempotency']='later'
        r=m.apply(later.envelope());self.assertFalse(r['applied']);self.assertEqual(r['disposition'],'conflict')
    def test_invalid_oracle_does_not_persist_history_claim(self):
        b=workspace_fixture('read');m=v.WorkspaceModel(b.database())
        src=next(r for r in b.records if r['ref']==b.request['source'])
        b.add('workspace','fork',src['payload'],revision='2',current=False)
        with self.assertRaises(v.Rejection):m.apply(poison_proof(b.envelope(),'authorization',lambda p:p.update(outcome='refuse')))
        later=workspace_fixture('fork');later.request['idempotency']='later'
        self.assertTrue(m.apply(later.envelope())['applied'])
    def test_export_is_explicit_before_handling_and_final_auth(self):
        for factory in [context_fixture,workspace_fixture,lambda:workspace_fixture('read'),lambda:workspace_fixture('fork'),recovery_fixture,observation_fixture]:
            b=factory();e=b.envelope();sequence=[r[0] for r in v.roles(b.request)]
            self.assertIn('export',sequence);self.assertLess(sequence.index('export'),sequence.index('handling'))
            self.assertLess(sequence.index('handling'),sequence.index('authorization'))
            for change in [lambda p:p.update(outcome='refuse'),lambda p:p.update(outcome='unknown'),lambda p:p.update(issuer='BP01'),lambda p:p.update(inputs_digest=v.digest([]))]:
                bad=poison_proof(e,'export',change)
                with self.assertRaises(v.Rejection):
                    if b.request['operation'] in ('read','fork','merge'):v.WorkspaceModel(b.database()).apply(bad)
                    else:v.validate(bad)
            bad=copy.deepcopy(e);idx=sequence.index('export');bad['proofs'].pop(idx)
            with self.assertRaises(v.Rejection):
                if b.request['operation'] in ('read','fork','merge'):v.WorkspaceModel(b.database()).apply(bad)
                else:v.validate(bad)
    def test_operation_specific_outcome_matrix(self):
        for op in ['read','fork']:
            b=workspace_fixture(op);self.assertEqual(v.WorkspaceModel(b.database()).apply(b.envelope())['disposition'],'read' if op=='read' else 'forked')
            for outcome in ['merged','conflict','denied','unresolved']:
                b=workspace_fixture(op);b.request['outcome']=outcome
                with self.assertRaises(v.Rejection):v.WorkspaceModel(b.database()).apply(b.envelope())
            b=workspace_fixture(op);b.request['policy']=ext('merge-policy')
            with self.assertRaises(v.Rejection):v.WorkspaceModel(b.database()).apply(b.envelope())
        for outcome in ['merged','conflict','denied','unresolved']:
            b=workspace_fixture(outcome=outcome);r=v.WorkspaceModel(b.database()).apply(b.envelope())
            self.assertEqual(r['disposition'],outcome);self.assertEqual(r['applied'],outcome=='merged')
        b=workspace_fixture();b.request.pop('outcome')
        with self.assertRaises(v.Rejection):v.WorkspaceModel(b.database()).apply(b.envelope())
    def test_unbound_appended_history_cannot_poison_identity_claims(self):
        b=workspace_fixture('read');m=v.WorkspaceModel(b.database());e=b.envelope();before=m.snapshot()
        src=next(r for r in b.records if r['ref']==b.request['source'])
        rogue=v.record('workspace','fork',src['payload'],revision='2');e['database']['records'].append(rogue)
        with self.assertRaises(v.Rejection) as cm:m.apply(e)
        self.assertEqual(cm.exception.code,'workspace-identity-cut');self.assertEqual(m.snapshot(),before)
        later=workspace_fixture('fork');later.request['idempotency']='later'
        self.assertTrue(m.apply(later.envelope())['applied'])
    def test_identity_cut_requires_new_exact_owner_proof(self):
        b=workspace_fixture('read');m=v.WorkspaceModel(b.database());e=b.envelope()
        src=next(r for r in b.records if r['ref']==b.request['source'])
        rogue=v.record('workspace','fork',src['payload'],revision='2');e['database']['records'].append(rogue)
        e['request']['identity_cut'].append(rogue['ref']);e['request']['identity_cut'].sort(key=lambda r:v.common.canonical_json(list(v.key(r))))
        with self.assertRaises(v.Rejection) as cm:m.apply(e)
        self.assertEqual(cm.exception.code,'predicate-request')
        later=workspace_fixture('fork');later.request['idempotency']='later';self.assertTrue(m.apply(later.envelope())['applied'])
        # A new valid owner assertion covers the same record and now blocks reuse.
        b.records.append(rogue);fresh=v.WorkspaceModel(workspace_fixture('read').database())
        self.assertEqual(fresh.apply(b.envelope())['disposition'],'read')
        later.request['idempotency']='after-valid-cut';self.assertFalse(fresh.apply(later.envelope())['applied'])
    def test_unbound_nonworkspace_row_cannot_poison_later_reference(self):
        b=workspace_fixture('read');m=v.WorkspaceModel(b.database());e=b.envelope()
        raw=Builder();ref=source(raw,'unbound-extra');rogue=raw.records[0]
        rogue['payload']['creator']=ext('actor','future-actor') | {'digest':v.digest('not-the-authorized-bytes')}
        rogue=v.record('source','unbound-extra',rogue['payload']);e['database']['records'].append(rogue)
        self.assertNotIn(rogue['ref'],v.Database(e['database'],SCHEMAS).closure(e['request']))
        self.assertEqual(m.apply(e)['disposition'],'read')
        later=workspace_fixture('read');later.request.update(idempotency='later',actor=ext('actor','future-actor'))
        self.assertEqual(m.apply(later.envelope())['disposition'],'read')
        # An unused conflicting row also cannot change checks against already bound refs.
        again=workspace_fixture('read');again.request['idempotency']='again';new=again.envelope();new['database']['records'].append(rogue)
        self.assertEqual(m.apply(new)['disposition'],'read')
    def test_initial_unrelated_rows_do_not_create_retained_bindings(self):
        b=workspace_fixture('read');raw=Builder();source(raw,'unbound-extra')
        payload=raw.records[0]['payload'];payload['creator']=ext('actor','future-actor') | {'digest':v.digest('unbound')}
        b.add('source','unbound-extra',payload,current=False);m=v.WorkspaceModel(b.database())
        later=workspace_fixture('read');later.request.update(idempotency='later',actor=ext('actor','future-actor'))
        self.assertEqual(m.apply(later.envelope())['disposition'],'read')
    def test_changed_request_under_old_proof_cannot_poison_binding(self):
        b=workspace_fixture('read');m=v.WorkspaceModel(b.database());e=b.envelope()
        e['request']['actor']=ext('actor','future-actor') | {'digest':v.digest('not-authorized')}
        with self.assertRaises(v.Rejection):m.apply(e)
        b.request.update(idempotency='later',actor=ext('actor','future-actor'))
        self.assertEqual(m.apply(b.envelope())['disposition'],'read')
    def test_newly_owner_bound_nonworkspace_reference_is_immutable(self):
        b=workspace_fixture('read');m=v.WorkspaceModel(b.database());s=source(b,'bound-extra')
        asserted=ext('actor','future-actor') | {'digest':v.digest('oracle-asserted-bytes')}
        b.edit('source','bound-extra',lambda p:p.update(creator=asserted));s=b.ref('source','bound-extra')
        c=b.add('cut','extra-cut',{'lineage':LINEAGE.copy(),'sources':[s]})
        b.add('workspace','observed-history',{'lineage':LINEAGE.copy(),'cut':c,'predecessor':None,'fork':None,'decision':None,'publication':'fixture-history'},current=False)
        e=b.envelope();self.assertIn(asserted,v.Database(e['database'],SCHEMAS).closure(e['request']))
        self.assertEqual(m.apply(e)['disposition'],'read')
        later=workspace_fixture('read');later.request.update(idempotency='later',actor=ext('actor','future-actor'))
        with self.assertRaises(v.Rejection) as cm:m.apply(later.envelope())
        self.assertEqual(cm.exception.code,'reference-rebind')
    def test_fixture_manifest(self): self.assertGreater(check_fixtures()['cases'],0)


def check_fixtures():
    manifest=v.common.read_json(ROOT/'fixtures/boundaries.json')
    factories={'context':context_fixture,'derived':lambda:context_fixture(True),'workspace':workspace_fixture,
               'fork':lambda:workspace_fixture('fork'),'read':lambda:workspace_fixture('read'),
               'recovery':recovery_fixture,'migration':lambda:recovery_fixture(True),'observation':observation_fixture}
    for case in manifest['cases']:
        b=factories[case['fixture']]()
        if case.get('outcome'):b.request['outcome']=case['outcome']
        if case.get('skip_event'):b.request['events']=b.request['events'][1:]
        r=v.WorkspaceModel(b.database()).apply(b.envelope()) if b.request['operation'] in ('merge','fork','read') else v.validate(b.envelope())
        for name,value in case['expected'].items():
            if r[name]!=value:raise AssertionError((case['name'],name,r[name],value))
        if r['operation_authorized'] or r['platform_gate'] or r['execution_state_changed']:raise AssertionError('authority escalation')
    return {'cases':len(manifest['cases']),'operation_authorized':False,'platform_gate':False}


if __name__=='__main__':unittest.main()
