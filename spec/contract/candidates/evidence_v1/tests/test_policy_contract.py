"""CT52 independent EvidenceTrustPolicy owner lifecycle assertions."""
import copy
import sys
import unittest

import validate_evidence as v
import policy as p


CT50_HELPER_SHA = '544d4db846473385634ebaf105ce02308170c5660b9093214b8789fb5e115e73'
_old_environment_module = sys.modules.get('validate_environment')
sys.modules['validate_environment'] = v.e
try:
    ct50 = v.launcher.load_checked('_ct52_pinned_environment_fixture',
        v.launcher.ROOT.parent / 'environment_v1/tests/test_environment_contract.py',
        CT50_HELPER_SHA)
finally:
    if _old_environment_module is None:
        sys.modules.pop('validate_environment', None)
    else:
        sys.modules['validate_environment'] = _old_environment_module


def ref(kind, name, revision='1', owner='fixture.owner'):
    return dict(kind=kind, owner=owner, id=name, revision=revision,
                digest=v.digest([kind, owner, name, revision]))


def subject(name='subject-one'):
    return dict(branch='ContractRevision', owner='BP02 Contract Authority', id=name,
                revision='1', digest=v.digest(['ct52.subject', name]))


def flags(test, row):
    for name, value in v.NO_GRANTS.items():
        test.assertIn(name, row)
        test.assertEqual(row[name], value)


class Builder:
    def __init__(self, name='policy-one', gate='ContractArtifactGate', principal='p1'):
        scope = ct50.scope(principal)
        self.config = dict(owner=v.OWNER, owner_id=name, gate=gate,
                           actor=dict(scope, kind='tenant_principal'), scope=scope,
                           lineage=ct50.lineage_fixture(),
                           purpose=ref('assessment-purpose', 'purpose-one'),
                           inputs=v.inputs())
        self.model = p.PolicyModel(self.config)
        self.serial = 0
        self.row = self.policy()

    def payload(self, **changes):
        rows = [
            dict(issuer='collector-one', role='collector', method='hmac-sha256-v1',
                 key=ref('evidence-key', 'collector-key', owner='BP03 Key Custody Authority'),
                 verification=ref('protected-verifier', 'collector-verifier',
                                  owner='BP03 Key Custody Authority')),
            dict(issuer='evaluator-one', role='evaluator', method='hmac-sha256-v1',
                 key=ref('evidence-key', 'evaluator-key', owner='BP03 Key Custody Authority'),
                 verification=ref('protected-verifier', 'evaluator-verifier',
                                  owner='BP03 Key Custody Authority'))]
        payload = dict(artifact_class='gate-evidence', gate=self.config['gate'],
                       scope=copy.deepcopy(self.config['scope']),
                       purpose=copy.deepcopy(self.config['purpose']),
                       issuers=v.ordered(rows),
                       bp03_inputs=[ref('authorization-decision', 'policy-bp03',
                                        owner='BP03 Authorization Authority')],
                       revocation_rule=ref('evidence-revocation-rule', 'rule-one'),
                       valid_from=0, expires_at=1000)
        payload.update(changes)
        return payload

    def policy(self, revision='1', **changes):
        return p.make_policy(self.config['owner_id'], self.payload(**changes), revision)

    def envelope(self, action='create', *, row=None, now=None, outcome='permit',
                 authorization=True, cut_state='current', cut_serial=None,
                 cut_current=None, cut_observed=None, cut_expires=1000,
                 auth_expires=1000, extra=(), idempotency=None, expected='current',
                 data=None):
        self.serial += 1
        now = max(1, self.model._now + 1) if now is None else now
        if data is None:
            if action in ('create', 'replace'):
                row = row or self.row
                data = dict(policy=copy.deepcopy(row))
            elif action == 'revoke':
                data = dict(policy=copy.deepcopy(self.model._policy),
                            reason=ref('evidence-revocation-reason',
                                       'reason-' + str(self.serial)))
            elif action == 'inspect':
                data = dict(policy=copy.deepcopy(self.model._policy),
                            extra=v.ordered(list(extra)))
            else:
                raise AssertionError(action)
        row = data['policy'] if action in ('create', 'replace') else self.model._policy_row(data['policy'])
        cut = None
        if action != 'revoke':
            required = p._required(row['payload'], data['extra'] if action == 'inspect' else ())
            rows = []
            for source in required:
                previous = self.model._source_dispositions.get(v.slot(source))
                serial = str(cut_serial if cut_serial is not None else
                             previous[0] + 1 if previous else 1)
                rows.append(dict(required=copy.deepcopy(source), issuer=source['owner'],
                                 serial=serial,
                                 current=(None if cut_state in ('missing', 'unknown') else
                                          copy.deepcopy(cut_current if cut_current is not None
                                                        else source)),
                                 state=cut_state))
            cut = dict(policy=copy.deepcopy(row['ref']), rows=v.ordered(rows),
                       observed_at=now if cut_observed is None else cut_observed,
                       valid_from=0, expires_at=cut_expires)
        request = dict(issuer=v.OWNER, actor=copy.deepcopy(self.config['actor']),
                       scope=copy.deepcopy(self.config['scope']),
                       purpose=copy.deepcopy(self.config['purpose']),
                       idempotency=idempotency or 'ct52-policy-' + str(self.serial),
                       expected=self.model._head if expected == 'current' else expected,
                       now=now, action=action, data=copy.deepcopy(data),
                       source_cut_digest=v.digest(cut) if cut is not None else None)
        auth = None
        if action != 'inspect' and authorization:
            previous = self.model._auth_head
            auth = dict(issuer='BP03 Authorization Authority',
                        source=ref('authorization-decision', self.config['owner_id'],
                                   str(int(previous['revision']) + 1 if previous else 1),
                                   owner='BP03 Authorization Authority'),
                        command=v.digest(dict(config=v.digest(self.config), request=request)),
                        outcome=outcome, valid_from=0, expires_at=auth_expires)
        return dict(request=request, authorization=auth, source_cut=cut)

    def apply(self, action='create', **kwargs):
        return self.model.apply(self.envelope(action, **kwargs))

    def create(self):
        result = self.apply()
        assert result['applied'] and result['status'] == 'current'
        return result

    def inspect(self, extra=(), **kwargs):
        return self.apply('inspect', extra=extra, **kwargs)


class PolicyContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v.check_source()

    def reject(self, builder, envelope, code):
        before = builder.model.snapshot()
        with self.assertRaises(v.Rejection) as caught:
            builder.model.apply(envelope)
        self.assertEqual(caught.exception.code, code)
        self.assertEqual(builder.model.snapshot(), before)

    def test_policy_lifecycle_and_exact_fresh_assessment(self):
        b = Builder()
        created = b.create()
        self.assertEqual(b.model.current_policy(), b.row)
        flags(self, created)
        extra = v.ordered([subject()])
        inspected = b.inspect(extra)
        self.assertEqual(inspected['status'], 'current')
        self.assertTrue(b.model.assessment(inspected['assessment'], b.row['ref'],
                                           b.model._now, extra))
        self.assertEqual(b.model.resolve(b.row['ref']), b.row)
        self.assertFalse(b.model.assessment(inspected['assessment'], b.row['ref'],
                                            b.model._now + 1, extra))
        with self.assertRaises(v.Rejection):
            b.model.assessment(inspected['assessment'], b.row['ref'], b.model._now, [])
        flags(self, inspected)

    def test_policy_successor_revoke_and_old_receipt(self):
        b = Builder(); b.create(); old = b.inspect()
        new = b.policy('2', revocation_rule=ref('evidence-revocation-rule', 'rule-two'))
        result = b.apply('replace', row=new)
        self.assertTrue(result['applied'])
        self.assertEqual(b.model.current_policy(), new)
        self.assertEqual(b.model.resolve(b.row['ref']), b.row)
        with self.assertRaises(v.Rejection):
            b.model.assessment(old['assessment'], b.row['ref'], b.model._now, [])
        fresh = b.inspect()
        self.assertTrue(b.model.assessment(fresh['assessment'], new['ref'], b.model._now, []))
        revoked = b.apply('revoke')
        self.assertTrue(revoked['applied'])
        self.assertIsNone(b.model.current_policy())
        with self.assertRaises(v.Rejection):
            b.model.assessment(fresh['assessment'], new['ref'], b.model._now, [])
        flags(self, revoked)

    def test_denied_candidate_does_not_bind_policy_or_sources(self):
        b = Builder()
        denied = b.apply(outcome='deny')
        self.assertFalse(denied['applied'])
        self.assertIsNone(b.model.current_policy())
        self.assertNotIn(v.key(b.row['ref']), b.model._bindings)
        self.assertEqual(b.model._source_heads, {})
        self.assertTrue(b.model._auth_claims)
        alternative = b.policy(issuers=v.ordered([
            dict(issuer='collector-two', role='collector', method='hmac-sha256-v1',
                 key=ref('evidence-key', 'different-key'),
                 verification=ref('protected-verifier', 'different-verifier')),
            b.payload()['issuers'][1]]))
        accepted = b.apply(row=alternative)
        self.assertTrue(accepted['applied'])
        self.assertEqual(b.model.current_policy(), alternative)

    def test_unknown_dominates_denial_and_does_not_poison_sources(self):
        b = Builder()
        result = b.apply(outcome='deny', cut_state='unknown')
        self.assertEqual(result['status'], 'unresolved')
        self.assertFalse(result['applied'])
        self.assertEqual(b.model._source_heads, {})
        self.assertEqual(b.model._source_dispositions, {})
        self.assertTrue(b.apply()['applied'])

    def test_issuer_roles_keys_and_closed_payload(self):
        b = Builder(); payload = b.payload()
        for changes, code in (
                (dict(issuers=v.ordered([payload['issuers'][0],
                    dict(payload['issuers'][1], role='collector')])),
                 'policy-issuer-roles'),
                (dict(issuers=v.ordered([payload['issuers'][0],
                    dict(payload['issuers'][0],
                         key=ref('evidence-key', 'alternate-key')),
                    payload['issuers'][1]])), 'policy-issuer-role-duplicate'),
                (dict(issuers=v.ordered([payload['issuers'][0],
                    dict(payload['issuers'][1], key=payload['issuers'][0]['key'])])),
                 'policy-key-multiple-issuers')):
            with self.subTest(code=code):
                with self.assertRaises(v.Rejection) as caught:
                    p.make_policy(b.config['owner_id'], dict(payload, **changes))
                self.assertEqual(caught.exception.code, code)
        with self.assertRaises(v.Rejection):
            p.make_policy(b.config['owner_id'], dict(payload, secret='wire-key'))
        with self.assertRaises(v.Rejection):
            p.make_policy(b.config['owner_id'], dict(payload, gate='InventedGate'))
        with self.assertRaises(v.Rejection) as caught:
            p.make_policy(b.config['owner_id'], dict(payload,
                issuers=v.ordered([payload['issuers'][0], dict(payload['issuers'][1],
                    key=ref('evidence-key', 'collector-key', '2',
                            'BP03 Key Custody Authority'))])))
        self.assertEqual(caught.exception.code, 'policy-key-multiple-issuers')
        with self.assertRaises(v.Rejection) as caught:
            p.make_policy(b.config['owner_id'], dict(payload,
                bp03_inputs=[ref('authorization-decision', 'unowned')]))
        self.assertEqual(caught.exception.code, 'policy-bp03-owner')
        with self.assertRaises(v.Rejection):
            p.make_policy(b.config['owner_id'], dict(payload, scope={'kind': 'principal'}))

    def test_policy_record_integrity_context_and_successor(self):
        b = Builder()
        damaged = copy.deepcopy(b.row)
        damaged['payload']['expires_at'] = 999
        self.reject(b, b.envelope(data=dict(policy=damaged)), 'policy-record-integrity')
        wrong = p.make_policy('other-owner-id', b.payload())
        self.reject(b, b.envelope(data=dict(policy=wrong)), 'policy-context')
        b.create()
        self.reject(b, b.envelope('replace', row=b.policy('3')),
                    'policy-successor')

    def test_authorization_wrong_command_and_stale_head(self):
        b = Builder()
        command = b.envelope(); command['authorization']['command'] = v.digest('wrong')
        self.reject(b, command, 'policy-authorization-command')
        created = b.create()
        stale = b.envelope('inspect', expected=None)
        self.reject(b, stale, 'policy-expected-current')
        self.assertEqual(b.model._head, created['head'])

    def test_missing_cut_expired_authorization_and_actor_binding(self):
        b = Builder()
        missing = b.envelope()
        missing['source_cut'] = None
        missing['request']['source_cut_digest'] = None
        missing['authorization']['command'] = v.digest(dict(
            config=v.digest(b.config), request=missing['request']))
        self.reject(b, missing, 'policy-source-cut-missing')
        wrong_actor = b.envelope()
        wrong_actor['request']['actor'] = dict(ct50.scope('p3'), kind='tenant_principal')
        self.reject(b, wrong_actor, 'policy-request-binding')
        expired = b.apply(auth_expires=1, now=1)
        self.assertFalse(expired['applied'])
        self.assertEqual(expired['status'], 'unresolved')
        self.assertEqual(b.model._source_heads, {})
        stale_observation = b.apply(cut_observed=1, now=2)
        self.assertFalse(stale_observation['applied'])
        self.assertEqual(stale_observation['status'], 'unresolved')
        self.assertTrue(b.apply()['applied'])

    def test_source_closure_stale_current_and_equivocation(self):
        b = Builder(); b.create()
        missing = b.envelope('inspect')
        missing['source_cut']['rows'].pop()
        missing['request']['source_cut_digest'] = v.digest(missing['source_cut'])
        self.reject(b, missing, 'policy-source-closure')
        expired = b.inspect(cut_expires=b.model._now + 1,
                            cut_observed=b.model._now)
        self.assertEqual(expired['status'], 'unresolved')
        self.assertTrue(b.inspect()['status'] == 'current')
        equivocated = b.envelope('inspect', cut_serial=2, cut_state='revoked')
        self.reject(b, equivocated, 'policy-source-equivocation')

    def test_source_highwater_rejects_old_current_revision(self):
        b = Builder(); b.create()
        high = b.envelope('inspect')
        source = high['source_cut']['rows'][0]['required']
        newer = dict(source, revision='2', digest=v.digest([
            source['kind'], source['owner'], source['id'], '2']))
        high['source_cut']['rows'][0]['current'] = newer
        high['source_cut']['rows'] = v.ordered(high['source_cut']['rows'])
        high['request']['source_cut_digest'] = v.digest(high['source_cut'])
        self.assertEqual(b.model.apply(high)['status'], 'invalid')
        low = b.inspect()
        self.assertEqual(low['status'], 'unresolved')
        self.assertFalse(b.model.assessment(low['assessment'], b.row['ref'],
                                           b.model._now, []))

    def test_revoked_and_missing_sources_never_current(self):
        for state in ('revoked', 'missing', 'unknown'):
            with self.subTest(state=state):
                b = Builder(); b.create()
                result = b.inspect(cut_state=state)
                self.assertEqual(result['status'], 'unresolved' if state != 'revoked' else 'invalid')
                self.assertFalse(b.model.assessment(result['assessment'], b.row['ref'],
                                                    b.model._now, []))

    def test_idempotency_replay_conflict_and_detached_state(self):
        b = Builder(); envelope = b.envelope()
        result = b.model.apply(envelope)
        self.assertEqual(b.model.apply(copy.deepcopy(envelope)), result)
        self.assertEqual(len(b.model.history()), 1)
        changed = copy.deepcopy(envelope); changed['request']['now'] += 1
        self.reject(b, changed, 'policy-idempotency-conflict')
        returned = b.model.current_policy(); returned['payload']['gate'] = 'SecurityGate'
        self.assertEqual(b.model.current_policy(), b.row)
        state = b.model.snapshot(); state['_head'] = None
        self.assertEqual(b.model._head, result['head'])

    def test_before_after_commit_failure_reconstruction_and_tamper(self):
        b = Builder(); envelope = b.envelope()
        before = b.model.snapshot()
        with self.assertRaises(p.SimulatedCrash) as crash:
            b.model.apply(envelope, fail_at='before_commit')
        self.assertFalse(crash.exception.committed)
        self.assertEqual(b.model.snapshot(), before)
        with self.assertRaises(p.SimulatedCrash) as crash:
            b.model.apply(envelope, fail_at='after_commit')
        self.assertTrue(crash.exception.committed)
        self.assertEqual(b.model.apply(envelope)['head'], b.model._head)
        self.assertEqual(p.PolicyModel(b.config, b.model.history()).snapshot(),
                         b.model.snapshot())
        b.model._source_heads.clear()
        with self.assertRaises(v.Rejection) as caught:
            b.model.snapshot()
        self.assertEqual(caught.exception.code, 'policy-owned-state-integrity')

    def test_no_implicit_authority_and_exact_extra(self):
        b = Builder(); b.create()
        extra = v.ordered([subject('one'), subject('two')])
        inspected = b.inspect(extra)
        self.assertTrue(b.model.assessment(inspected['assessment'], b.row['ref'],
                                           b.model._now, extra))
        with self.assertRaises(v.Rejection):
            b.model.assessment(inspected['assessment'], b.row['ref'], b.model._now,
                               extra[:1])
        flags(self, b.model.status())
        flags(self, inspected)


def run_cases():
    names = sorted(name for name in dir(PolicyContractTests) if name.startswith('test_'))
    for name in names:
        suite = unittest.TestSuite([PolicyContractTests(name)])
        result = unittest.TextTestRunner(verbosity=0).run(suite)
        if not result.wasSuccessful():
            raise AssertionError('CT52 policy fixture failed: ' + name)
    return names
