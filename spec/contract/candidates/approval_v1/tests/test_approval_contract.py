"""Protected synthetic fixtures; no user prompt or observation grants authority."""
import copy
import socket
import sys
import unittest
from unittest.mock import patch
import validate_approval as v

c = v.c
sys.modules['validate_authorization'] = v.a
t = v.launcher.load_checked('_ct16_fixture_inputs', v.ROOT.parent / 'authorization_v1/tests/test_authorization_contract.py',
    '253f69e0e58708ec0932a6e0cf3ef19ae011fc88cc8aba1babdbb1cd897b53f0')
SCHEMAS = v.Schemas()


class Builder:
    def __init__(self, max_uses=1, count=2, control=False):
        self.b = t.Builder()
        ceiling=t.boundary(); command=None; authority=None
        if control:
            authority=c.record('control-authority','authority',dict(issuer='BP01',scope=self.b.scope,actor=self.b.actor,
                workorder=self.b.wo,actions=['pause'],valid_from=0,expires_at=100))
            command=dict(issuer='BP01',scope=self.b.scope,actor=self.b.actor,workorder=self.b.wo,run=self.b.root,
                action='pause',resource=t.ext('resource'),authority=authority['ref'],sequence=1,idempotency='command-one',valid_from=0,expires_at=100)
            limits=dict(t.limits(),actions=['pause','read','write'],payload_digests=v.a.a.ordered([c.digest('payload'),c.digest(command)]))
            with patch.object(t,'limits',return_value=limits): self.b=t.Builder();ceiling=t.boundary()
        op_changes=dict(approval_required=True)
        if command:op_changes.update(action='pause',payload_digest=c.digest(command))
        self.b.op = self.b.advance(self.b.op, **op_changes)
        self.operations = [self.b.op]
        for i in range(1, count): self.operations.append(self.b.add('requested-operation', 'operation-'+str(i), self.b.body(self.b.op)))
        self.operations = v.a.a.ordered(self.operations)
        auth = v.a.Model(self.b.source.history(), schemas=t.SCHEMAS)
        self.b.wo_grant = self.b.issue(auth, 'workorder-grant',boundary=ceiling)
        self.b.root_grant = self.b.issue(auth, 'run-grant',boundary=ceiling)
        self.source, self.bootstrap = self.b.source.history(), auth.history()
        self.m = v.Model(self.source, self.bootstrap, schemas=SCHEMAS)
        self.records, self.current, self.sequence = [], [], 0
        self.max_uses = max_uses
        self.request = self.decision = self.grant = self.watermark = self.reservation = self.intervention = None
        self.command=command
        if authority:self.add('control-authority',authority['ref']['id'],authority['payload'])

    def add(self, kind, name, payload):
        revision = 1 + max([int(r['ref']['revision']) for r in self.records if c.slot(r['ref']) == (kind, name)] or [0])
        row = c.record(kind, name, payload, str(revision)); self.records.append(row)
        self.current = [r for r in self.current if c.slot(r) != c.slot(row['ref'])] + [row['ref']]
        return row['ref']

    def body(self, ref): return copy.deepcopy(next(r['payload'] for r in self.records if r['ref'] == ref))
    def advance(self, ref, **fields): return self.add(ref['kind'], ref['id'], dict(self.body(ref), **fields))
    def db(self): return copy.deepcopy(dict(records=self.records, current=self.current, authorization=self.b.db()))
    def sign(self, e):
        e = copy.deepcopy(e); e['request']['input_cut'] = v.input_cut(e['database'], self.m._base)
        e['payload_digest'] = c.digest(e['request']); return e

    def envelope(self, operation, **fields):
        self.sequence += 1
        policy_changes = fields.pop('policy_changes', {})
        response_changes = fields.pop('response_changes', {})
        auth_changes = fields.pop('auth_changes', {})
        q = dict(operation=operation, issuer='BP04' if operation=='consume' else ('BP01' if operation.startswith('check-') else 'BP03'),
            idempotency='approval-event-'+str(self.sequence), scope=self.b.scope, actor=self.b.actor, now=self.b.now, source_base=self.m._base)
        if operation=='request-approval':
            q.update(parent=self.b.root_grant, operations=self.operations, max_uses=self.max_uses, valid_from=10, expires_at=70, expected=None)
        elif operation=='decide': q.update(request=self.request, expected=None)
        elif operation=='reserve': q.update(grant=self.grant, subject=self.b.op, expected_use=self.watermark)
        elif operation=='release': q.update(reservation=self.reservation, expected_use=self.watermark)
        elif operation=='revoke': q.update(grant=self.grant, expected=self.grant)
        elif operation=='authorize': q['expected_use'] = self.watermark
        elif operation=='intervene': q.update(target=self.b.root_grant, action='pause', boundary=None, expected=self.intervention)
        elif operation=='check-intervention': q['decision'] = self.intervention
        q.update(fields)
        if operation=='request-approval':
            key = c.digest(v.semantic(q))
            body=dict(issuer='BP03-Approval-Control', request_digest=key,approver=self.b.actor,
                effect='allow', reason='protected eligibility policy', valid_from=0, expires_at=100)
            body.update(policy_changes);q['policy']=self.add('approval-policy',key,body)
        elif operation=='decide':
            body = dict(issuer='protected-approver', request=self.request, actor=self.b.actor,
                        response='approve', reason='authenticated synthetic response', valid_from=0, expires_at=100)
            body.update(response_changes)
            q['response'] = self.add('approval-response', c.digest(q['request']), body)
        elif operation in ('authorize','consume'):
            defaults = dict(idempotency=q['idempotency'], now=q['now'], actor=q['actor'], scope=q['scope'])
            if operation=='authorize': defaults.update(approval=self.reservation, policy_changes={'approval_mode':'required'})
            defaults.update(auth_changes)
            q['authorization'] = self.b.envelope(operation, **defaults)['request']
        elif operation in ('revoke','intervene'):
            key = c.digest(v.semantic(q)); body = dict(issuer='BP03-Approval-Control', request_digest=key, actor=q['actor'], scope=q['scope'],
                effect='allow', reason='protected exact reduction rule', valid_from=0, expires_at=100)
            body.update(policy_changes); q['rule'] = self.add('control-rule', key, body)
        return self.sign(dict(database=self.db(), request=q))

    def apply(self, operation, **fields):
        result = self.m.apply(self.envelope(operation, **fields))
        for field in ('request','grant','watermark','reservation'):
            if field in result: setattr(self, field, result[field])
        if operation=='decide': self.decision=result['decision']
        if operation=='intervene': self.intervention=result['decision']
        if operation=='authorize': self.b.decision=result['authorization']['decision']
        return result

    def control_command(self):
        return self.add('control-command','command',dict(self.command,subject=self.b.op,authorization=self.b.decision))


def ready(reserve=True, authorize=False, **fields):
    b=Builder(**fields); b.apply('request-approval'); b.apply('decide')
    if reserve: b.apply('reserve')
    if authorize: b.apply('authorize')
    return b,b.m


CASES = {
    'authorization-atomically-consumes-approval': 'test_positive_atomic_use',
    'competing-final-use-reservations': 'test_competing_final_use',
    'denied-authorization-explicit-release': 'test_denial_can_release',
    'no-release-after-authorized-commit': 'test_consumed_never_released',
    'publication-failure-is-atomic': 'test_atomic_failure_after_authorization',
    'replay-and-recovery-not-new-permission': 'test_replay_and_recovery',
    'revoke-stops-new-consumption': 'test_grant_revocation',
    'supporting-approval-never-authorizes-alone': 'test_all_other_predicates_still_required',
    'reduction-does-not-write-execution': 'test_safety_reduction',
    'control-exact-authority-and-sequence': 'test_control_command',
}


class ApprovalTests(unittest.TestCase):
    def reject(self,m,e):
        before=m.snapshot(); history=m.history()
        with self.assertRaises(v.Rejection): m.apply(e)
        self.assertEqual(m.snapshot(),before); self.assertEqual(m.history(),history)

    def test_positive_atomic_use(self):
        b,m=ready(); reserved=b.reservation; result=b.apply('authorize')
        self.assertEqual(result['authorization']['outcome'],'authorized')
        consumed=m.resolve(result['reservation'],('approval-reservation',))
        self.assertEqual(consumed['previous'],reserved)
        self.assertEqual(consumed['authorization'],result['authorization']['decision'])
        self.assertEqual(consumed['status'],'consumed')
        self.assertTrue(b.apply('consume')['authorization']['fixture_authorization_consumable'])
        for field in v.NO_GRANTS:self.assertFalse(result[field])
        restored=v.Model(b.source,b.bootstrap,m.history(),schemas=SCHEMAS)
        self.assertEqual(restored.snapshot(),m.snapshot())

    def test_competing_final_use(self):
        b,m=ready(reserve=False)
        first=b.envelope('reserve');second=b.envelope('reserve',subject=next(r for r in b.operations if r!=b.b.op))
        m.apply(first);self.reject(m,second)

    def test_denial_can_release(self):
        b,m=ready(); reserved=b.reservation
        result=b.apply('authorize',auth_changes={'policy_changes':{'effect':'deny','approval_mode':'required'}})
        self.assertEqual(result['authorization']['outcome'],'denied')
        self.assertEqual(m._reservation(reserved)[1]['status'],'reserved')
        result=b.apply('release');self.assertEqual(m.resolve(result['reservation'],('approval-reservation',))['status'],'released')
        b.apply('reserve');self.assertEqual(m.resolve(b.reservation,('approval-reservation',))['status'],'reserved')

    def test_denied_or_unknown_response_creates_no_grant(self):
        for response,outcome in [('deny','denied'),('unknown','unresolved')]:
            b=Builder();b.apply('request-approval');r=b.apply('decide',response_changes={'response':response})
            self.assertEqual(r['outcome'],outcome);self.assertNotIn('grant',r);self.assertEqual(b.m.snapshot()['grants'],[])

    def test_response_is_not_decision(self):
        b=Builder();b.apply('request-approval');e=b.envelope('decide')
        self.assertEqual(b.m.snapshot()['grants'],[])
        r=b.m.apply(e);self.assertEqual(r['outcome'],'granted')
        self.assertFalse(r['operation_authorized']);self.assertFalse(r['approval_use'])

    def test_ineligible_cannot_request(self):
        for effect in ('deny','unknown'):
            b=Builder();self.reject(b.m,b.envelope('request-approval',policy_changes={'effect':effect}))

    def test_approval_use_limit_contracts_parent(self):
        b=Builder(max_uses=6);self.reject(b.m,b.envelope('request-approval'))

    def test_approval_time_and_operation_boundary(self):
        for fields in ({'expires_at':81},{'valid_from':4},{'operations':[t.ext('requested-operation','missing')]}):
            b=Builder();self.reject(b.m,b.envelope('request-approval',**fields))

    def test_reservation_reference_is_not_optional_permission(self):
        b=Builder();b.b.op=b.b.advance(b.b.op,approval_required=False);b.operations=[b.b.op]
        b.apply('request-approval');b.apply('decide');b.apply('reserve')
        r=b.apply('authorize',auth_changes={'policy_changes':{'approval_mode':'not-required'}})
        self.assertEqual(r['authorization']['outcome'],'unresolved')
        self.assertEqual(b.m._reservation(b.reservation)[1]['status'],'reserved')

    def test_missing_or_mismatched_approver(self):
        for changes in ({'actor':t.actor('two')},{'request':t.ext('approval-request','other')}):
            b=Builder();b.apply('request-approval');r=b.apply('decide',response_changes=changes)
            self.assertEqual(r['outcome'],'unresolved');self.assertNotIn('grant',r)

    def test_explicit_same_tenant_approver(self):
        principal=t.identity('principal','approver');lineage=t.lineage()
        lineage['nodes'].append(dict(kind='principal',identity=principal,parent=t.identity('tenant')))
        lineage['authenticated_actors'].append(dict(kind='tenant_principal',identity=principal))
        # Include the approver before the real CT14 verification commits its
        # exact lineage Digest; changing verified lineage afterward is drift.
        with patch.object(t,'lineage',return_value=lineage):b=Builder()
        approver=dict(b.b.actor,principal=principal)
        b.apply('request-approval',policy_changes={'approver':approver})
        r=b.apply('decide',actor=approver,response_changes={'actor':approver})
        self.assertEqual(r['outcome'],'granted');b.apply('reserve')
        self.assertEqual(b.apply('authorize')['authorization']['outcome'],'authorized')

    def test_decision_cannot_be_reissued(self):
        b,m=ready(reserve=False);self.reject(m,b.envelope('decide'))

    def test_reservation_replay_and_conflict(self):
        b,m=ready(reserve=False);e=b.envelope('reserve');r=m.apply(e);before=m.snapshot()
        self.assertEqual(m.apply(e),r);self.assertEqual(m.snapshot(),before)
        e['request']['subject']=next(ref for ref in b.operations if ref!=b.b.op);self.reject(m,b.sign(e))

    def test_fresh_cas_cannot_exceed_maximum(self):
        b,m=ready();self.reject(m,b.envelope('reserve',subject=next(ref for ref in b.operations if ref!=b.b.op)))

    def test_two_uses_and_exact_consumption(self):
        b,m=ready(max_uses=2);first=b.reservation
        b.apply('reserve',subject=next(ref for ref in b.operations if ref!=b.b.op));second=b.reservation
        b.reservation=first;b.apply('authorize');self.assertEqual(m._reservation(first)[1]['status'],'consumed')
        self.assertEqual(m._reservation(second)[1]['status'],'reserved')

    def test_same_operation_cannot_hold_two_reservations(self):
        b,m=ready(max_uses=2);self.reject(m,b.envelope('reserve'))

    def test_reservation_operation_substitution(self):
        b,m=ready();b.b.op=next(ref for ref in b.operations if ref!=b.b.op)
        r=b.apply('authorize');self.assertEqual(r['authorization']['outcome'],'unresolved')

    def test_unapproved_operation_not_reservable(self):
        b,m=ready(reserve=False);other=b.b.add('requested-operation','not-approved',b.b.body(b.b.op))
        self.reject(m,b.envelope('reserve',subject=other))

    def test_unresolved_can_release(self):
        b,m=ready();r=b.apply('authorize',auth_changes={'policy_changes':{'approval_mode':'unknown'}})
        self.assertEqual(r['authorization']['outcome'],'unresolved');b.apply('release')

    def test_consumed_never_released(self):
        b,m=ready();original=b.reservation;b.apply('authorize')
        for ref in (original,b.reservation):self.reject(m,b.envelope('release',reservation=ref))
        # No observation input can restore a use, including dispatch failure,
        # timeout, unknown side effects or an Audit assertion.
        for observation in ('dispatch-failed','timeout','unknown','audit-restored'):
            e=b.envelope('release');e['request']['observation']=observation;self.reject(m,b.sign(e))
        self.assertEqual(m._reservation(original)[1]['status'],'consumed')

    def test_denial_after_positive_does_not_restore_use(self):
        b,m=ready(authorize=True);consumed=b.reservation
        r=b.apply('authorize',auth_changes={'policy_changes':{'effect':'deny','approval_mode':'required'}})
        self.assertEqual(r['authorization']['outcome'],'denied')
        self.reject(m,b.envelope('release',reservation=consumed))

    def test_atomic_failure_after_authorization(self):
        b,m=ready();e=b.envelope('authorize');before=m.snapshot();history=m.history();record=c.record
        def fail_publication(kind,*args,**kw):
            if kind=='approval-publication-intent':raise RuntimeError('synthetic publication failure')
            return record(kind,*args,**kw)
        with patch.object(c,'record',side_effect=fail_publication):
            with self.assertRaisesRegex(RuntimeError,'publication failure'):m.apply(e)
        self.assertEqual(m.snapshot(),before);self.assertEqual(m.history(),history)
        self.assertEqual(m.apply(e)['authorization']['outcome'],'authorized')

    def test_two_authorizations_cannot_consume_once_twice(self):
        b,m=ready();e=b.envelope('authorize');competing=copy.deepcopy(e)
        competing['request']['idempotency']='competing'
        competing['request']['authorization']['idempotency']='competing'
        m.apply(e);self.reject(m,b.sign(competing))

    def test_stale_use_watermark_does_not_authorize(self):
        b,m=ready(max_uses=2);old=b.watermark;first=b.reservation
        b.apply('reserve',subject=next(ref for ref in b.operations if ref!=b.b.op));b.reservation=first
        r=b.apply('authorize',expected_use=old);self.assertEqual(r['authorization']['outcome'],'unresolved')
        self.assertEqual(m._reservation(first)[1]['status'],'reserved')

    def test_missing_use_cas_does_not_authorize(self):
        b,m=ready();r=b.apply('authorize',expected_use=None);self.assertEqual(r['authorization']['outcome'],'unresolved')

    def test_all_other_predicates_still_required(self):
        b,m=ready();e=b.envelope('authorize');e['request']['authorization']['predicates']=[]
        r=m.apply(b.sign(e));self.assertEqual(r['authorization']['outcome'],'unresolved')
        self.assertEqual(m._reservation(b.reservation)[1]['status'],'reserved')

    def test_credential_still_unresolved(self):
        b,m=ready();r=b.apply('authorize',auth_changes={'policy_changes':{'approval_mode':'required','credential_mode':'required'}})
        self.assertEqual(r['authorization']['outcome'],'unresolved')

    def test_standalone_credential_intent_does_not_consume_approval(self):
        for mode in ('not-required','required','unknown'):
            b,m=ready();r=b.apply('authorize',auth_changes={'credential':t.ext('credential-intent'),
                'policy_changes':{'approval_mode':'required','credential_mode':mode}})
            self.assertEqual(r['authorization']['outcome'],'unresolved')
            self.assertEqual(m._reservation(b.reservation)[1]['status'],'reserved')

    def test_policy_requirement_alone_uses_approval(self):
        b=Builder();b.b.op=b.b.advance(b.b.op,approval_required=False);b.operations=[b.b.op]
        b.apply('request-approval');b.apply('decide');b.apply('reserve')
        self.assertEqual(b.apply('authorize')['authorization']['outcome'],'authorized')

    def test_grant_revocation(self):
        b,m=ready(authorize=True);reserved=b.reservation;b.apply('revoke')
        self.reject(m,b.envelope('consume'));self.reject(m,b.envelope('release',reservation=reserved))
        self.assertEqual(m.resolve(reserved,('approval-reservation',))['status'],'consumed')

    def test_revocation_before_authorization(self):
        b,m=ready();b.apply('revoke');r=b.apply('authorize')
        self.assertEqual(r['authorization']['outcome'],'unresolved');b.apply('release')

    def test_expiry_blocks_consumer_without_refund(self):
        b,m=ready(authorize=True);b.b.now=71;self.reject(m,b.envelope('consume'))
        self.reject(m,b.envelope('release'))

    def test_policy_and_response_drift(self):
        for field in ('policy','response'):
            b,m=ready(authorize=True)
            if field=='policy':ref=m.resolve(b.request,('approval-request',))['request']['policy'];b.advance(ref,effect='deny')
            else:ref=m.resolve(b.grant,('approval-grant',))['response'];b.advance(ref,response='deny')
            self.reject(m,b.envelope('consume'))

    def test_commercial_and_run_drift_still_block(self):
        for kind in ('commercial','execution'):
            b,m=ready(authorize=True)
            if kind=='execution':b.b.advance(b.b.root,state='closed')
            else:b.b.commercial.inputs['grant_status']=b.b.commercial.advance(b.b.commercial.inputs['grant_status'],state='revoked')
            self.reject(m,b.envelope('consume'))

    def test_replay_and_recovery(self):
        b,m=ready();e=b.envelope('authorize');r=m.apply(e);b.b.decision=r['authorization']['decision']
        consume=b.envelope('consume');used=m.apply(consume);b.apply('revoke')
        restored=v.Model(b.source,b.bootstrap,m.history(),schemas=SCHEMAS)
        self.assertEqual(restored.snapshot(),m.snapshot());self.assertEqual(restored.apply(e),r);self.assertEqual(restored.apply(consume),used)
        self.reject(restored,b.envelope('consume'))

    def test_conflicting_response_identity(self):
        b=Builder();b.apply('request-approval');e=b.envelope('decide');ref=e['request']['response']
        b.add('approval-response','conflict',b.body(ref));e['database']=b.db()
        self.assertEqual(b.m.apply(b.sign(e))['outcome'],'unresolved')

    def test_conflict_omission_and_recovery(self):
        b,m=ready();grant=m.resolve(b.grant,('approval-grant',));ref=grant['response']
        conflict=b.add('approval-response','conflict',b.body(ref));first=b.apply('authorize')
        self.assertEqual(first['authorization']['outcome'],'unresolved')
        b.records=[r for r in b.records if r['ref']!=conflict];b.current.remove(conflict)
        b.m=v.Model(b.source,b.bootstrap,m.history(),schemas=SCHEMAS)
        self.assertEqual(b.apply('authorize')['authorization']['outcome'],'unresolved')

    def test_hidden_higher_response_cannot_be_forgotten(self):
        b,m=ready();ref=m.resolve(b.grant,('approval-grant',))['response'];higher=b.advance(ref,response='deny')
        b.current.remove(higher);b.current.append(ref)
        self.assertEqual(b.apply('authorize')['authorization']['outcome'],'unresolved')
        b.records=[r for r in b.records if r['ref']!=higher]
        b.m=v.Model(b.source,b.bootstrap,m.history(),schemas=SCHEMAS)
        self.assertEqual(b.apply('authorize')['authorization']['outcome'],'unresolved')

    def test_safety_reduction(self):
        b=Builder();before=b.m._auth.snapshot();r=b.apply('intervene')
        self.assertEqual(r['outcome'],'allowed');self.assertEqual(b.m._auth.snapshot(),before)
        self.assertTrue(b.apply('check-intervention')['fixture_intervention_consumable'])
        self.assertEqual(b.m.snapshot()['grants'],[])

    def test_safety_cannot_expand(self):
        b=Builder();r=b.apply('intervene',action='reduce',boundary=dict(t.boundary(),actions=['delete']))
        self.assertEqual(r['outcome'],'unresolved');self.reject(b.m,b.envelope('check-intervention'))
        for action in ('grant','resume','expand','create-approval'):
            self.reject(b.m,b.envelope('intervene',action=action))

    def test_exact_reduction_boundary(self):
        b=Builder();r=b.apply('intervene',action='reduce',boundary=dict(t.boundary(),actions=['read'],max_uses=1))
        self.assertEqual(r['outcome'],'allowed');self.assertTrue(b.apply('check-intervention')['fixture_intervention_consumable'])

    def test_safety_rule_and_target_currentness(self):
        b=Builder();b.apply('intervene');p=b.m.resolve(b.intervention,('safety-intervention-decision',))
        b.advance(p['request']['rule'],effect='deny');self.reject(b.m,b.envelope('check-intervention'))

    def test_safety_service_actor_has_no_implicit_tenant_rights(self):
        b=Builder();self.reject(b.m,b.envelope('intervene',actor=t.service_actor()))

    def test_control_command(self):
        b,m=ready(authorize=True,control=True);command=b.control_command();before=m._auth.snapshot()['grants']
        r=b.apply('check-control',command=command);self.assertTrue(r['fixture_control_consumable'])
        self.assertFalse(r['execution_transition']);self.assertEqual(m._auth.snapshot()['grants'],before)
        self.reject(m,b.envelope('check-control',command=command))

    def test_control_authority_drift(self):
        b,m=ready(authorize=True,control=True);command=b.control_command();b.advance(b.command['authority'],actions=['cancel'])
        self.reject(m,b.envelope('check-control',command=command))

    def test_control_exact_target_payload_and_sequence(self):
        for change in ({'run':t.ext('execution-run','other')},{'action':'cancel'},{'sequence':2},{'authorization':t.ext('authorization-decision','other')}):
            b,m=ready(authorize=True,control=True);ref=b.control_command();ref=b.advance(ref,**change)
            self.reject(m,b.envelope('check-control',command=ref))

    def test_control_approval_drift(self):
        b,m=ready(authorize=True,control=True);command=b.control_command();b.apply('revoke')
        self.reject(m,b.envelope('check-control',command=command))

    def test_actor_and_lineage_substitution(self):
        b,m=ready();self.reject(m,b.envelope('reserve',actor=t.actor('two')))
        self.reject(m,b.envelope('reserve',scope=t.scope('two')))

    def test_nested_authorization_context_mismatch(self):
        b,m=ready();e=b.envelope('authorize');e['request']['authorization']['idempotency']='other'
        self.reject(m,b.sign(e))

    def test_detached_state_and_duplicate_history(self):
        b,m=ready();before=m.snapshot();s=m.snapshot();s['records'].clear();h=m.history();h.clear()
        self.assertEqual(m.snapshot(),before);history=m.history()
        with self.assertRaises(v.Rejection):v.Model(b.source,b.bootstrap,history+[history[-1]],schemas=SCHEMAS)

    def test_bootstrap_limits_before_iteration(self):
        b=Builder()
        class UnexpectedIteration(list):
            def __iter__(self):raise AssertionError('unbounded caller iterator')
        for history in (None,{},[b.bootstrap[0]]*65,UnexpectedIteration(b.bootstrap),[{}]):
            with self.assertRaises(v.Rejection):v.Model(b.source,history,schemas=SCHEMAS)

    def test_shape_digest_current_and_limits(self):
        for field in ('source_base','input_cut','payload_digest'):
            b=Builder();e=b.envelope('request-approval')
            if field=='payload_digest':e[field]=c.digest('other')
            else:e['request'][field]=c.digest('other');e['payload_digest']=c.digest(e['request'])
            self.reject(b.m,e)
        b=Builder();e=b.envelope('request-approval');e['request']['idempotency']='x'*70000;self.reject(b.m,e)
        e=b.envelope('request-approval');e['database']['current'].append(e['database']['current'][0]);self.reject(b.m,b.sign(e))

    def test_no_network_and_exact_source_catalog(self):
        with patch.object(socket,'socket',side_effect=AssertionError('network forbidden')):
            v.check_source();b,m=ready(authorize=True);b.apply('consume')
        self.assertEqual(v.common.read_json(v.ROOT/'fixtures/cases.json')['cases'],list(CASES))


def run_cases():
    suite=unittest.TestSuite(ApprovalTests(name) for name in CASES.values());result=unittest.TestResult();suite.run(result)
    if not result.wasSuccessful():raise RuntimeError(str(result.errors+result.failures))
    return dict(scenarios=len(CASES),passed=len(CASES),approval_use=False,platform_gate=False)
