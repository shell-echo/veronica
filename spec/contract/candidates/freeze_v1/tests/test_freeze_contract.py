"""CT53 serial owner assertions and actual CT49/CT51/CT52 Kernel consumption."""
import copy
import tempfile
import unittest
from pathlib import Path

import validate_freeze as f
from kernel_chain import KernelChain, gate_fixture as up, subject_fixture

ref = up.ref


class Builder:
    def __init__(self, kernel, proof=None):
        self.config = dict(owner=f.OWNER, owner_id='ct53-freeze-owner',
            actor=dict(up.up50.scope(), kind='tenant_principal'), scope=up.up50.scope(),
            lineage=up.up50.lineage_fixture(), purpose=ref('assessment-purpose', 'gate-purpose'), inputs=f.inputs())
        self.model = f.Model(self.config)
        self.sequence = 0
        content = kernel['content']
        policy = f.policy_projection('ct53-policy', dict(kernel=f.s.subject_ref(kernel),
            scope=self.config['scope'], purpose=self.config['purpose'],
            policy=ref('kernel-freeze-policy', owner=f.OWNER), authority=ref('kernel-freeze-authority', owner=f.OWNER),
            support=content['support'], upgrade=content['upgrade'], retirement=content['retirement'],
            conditions=[dict(input=ref('support-eligibility', owner=f.OWNER), status='satisfied')],
            valid_from=0, expires_at=1000))
        self.data = dict(kernel=copy.deepcopy(kernel), gate=copy.deepcopy(proof), policy=policy,
                         reason=ref('freeze-reason', 'reviewed', f.OWNER), expires_at=1000)

    def policy(self, **changes):
        p = copy.deepcopy(self.data['policy']['payload']); p.update(changes)
        self.data['policy'] = f.policy_projection('ct53-policy', p, '2')

    def envelope(self, action='issue', *, data=None, now=2, state='current', serial=None,
                 expected='current', idempotency=None, authorized=True, authorization='permit'):
        self.sequence += 1
        if data is None:
            data = self.data if action in ('issue', 'replace') else dict(decision=self.model._decision)
            if action == 'inspect': data['gate'] = copy.deepcopy(self.data['gate'])
        data = copy.deepcopy(data)
        effective = data
        if action == 'inspect':
            effective = copy.deepcopy(self.model._data); effective['gate'] = data['gate']
        cut = None
        if action != 'revoke':
            rows = []
            for source in f.validate_data(effective, self.config, self.model.schemas):
                prior = self.model._cuts.get(f.slot(source))
                rows.append(dict(required=source, issuer=source['owner'],
                    serial=str(serial if serial is not None else prior[0] + 1 if prior else 1),
                    state=state, current=None if state in ('missing', 'unknown') else source))
            cut = dict(rows=f.ordered(rows), observed_at=now, valid_from=0, expires_at=1000)
        q = dict(issuer=f.OWNER, actor=self.config['actor'], scope=self.config['scope'], purpose=self.config['purpose'],
            idempotency=idempotency or 'ct53-command-' + str(self.sequence),
            expected=self.model._head if expected == 'current' else expected, now=now, action=action,
            inputs_digest=f.digest(dict(data=data, cut=cut)))
        auth = None
        if action != 'inspect' and authorized:
            auth = dict(issuer='BP03 Authorization Authority',
                source=ref('authorization-decision', self.config['owner_id'], 'BP03 Authorization Authority', str(self.sequence)),
                command=f.digest(dict(config=self.config, request=q)), outcome=authorization, valid_from=0, expires_at=1000)
        return dict(request=q, data=data, cut=cut, authorization=auth)


def rebind(envelope, config):
    q = envelope['request']; q['inputs_digest'] = f.digest(dict(data=envelope['data'], cut=envelope['cut']))
    if envelope['authorization'] is not None:
        envelope['authorization']['command'] = f.digest(dict(config=config, request=q))
    return envelope


def flags(test, result):
    test.assertEqual(result['activations'], [])
    for name, value in f.NO_GRANTS.items(): test.assertEqual(result[name], value)


class FreezeContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        f.check_source()
        base = f.launcher.REPO / 'plans/contract_foundation/.checks'
        base.mkdir(exist_ok=True, parents=True)
        cls.temp = tempfile.TemporaryDirectory(prefix='ct53-unit-', dir=base)
        cls.addClassCleanup(cls.temp.cleanup)
        old = subject_fixture.TEMP_ROOT; subject_fixture.TEMP_ROOT = Path(cls.temp.name)
        try: package = subject_fixture.Builder()
        finally: subject_fixture.TEMP_ROOT = old
        cls.kernel = copy.deepcopy(package.documents['KernelBaselineRevision']); package.__exit__(None, None, None)

    def setUp(self): self.b = Builder(self.kernel)

    def reject(self, call, code=None, model=None):
        before = model.snapshot() if model else None
        with self.assertRaises(f.Rejection) as caught: call()
        if code: self.assertEqual(caught.exception.code, code)
        if model: self.assertEqual(model.snapshot(), before)

    def test_missing_gate_is_unresolved_and_not_empty_success(self):
        b = self.b; out = b.model.apply(b.envelope())
        self.assertTrue(out['applied']); self.assertEqual(out['status'], 'unresolved'); flags(self, out)
        row = b.model.resolve(out['decision'])['payload']
        self.assertEqual(row['kernel'], f.s.subject_ref(self.kernel)); self.assertIsNone(row['gate'])
        self.assertEqual(row['qualified_targets'], [])
        inspected = b.model.apply(b.envelope('inspect'))
        self.assertEqual(b.model.consume(inspected['receipt'], 2)['status'], 'unresolved')

    def test_no_policy_is_unknown_even_with_negative_condition(self):
        b = self.b; b.data['policy'] = None
        self.assertEqual(b.model.apply(b.envelope())['status'], 'unresolved')

    def test_closed_outcome_precedence_and_expiry(self):
        # Truth-table unit test, deliberately NOT a usable live Gate proof.
        data = copy.deepcopy(self.b.data)
        data['gate'] = dict(observed_at=2, status='passed', result=dict(payload=dict(valid_from=0, expires_at=10)))
        self.assertEqual(f.outcome(data, 2, True), 'frozen')
        data['gate']['status'] = 'failed'
        self.assertEqual(f.outcome(data, 2, True), 'rejected')
        data['policy']['payload']['conditions'][0]['status'] = 'unresolved'
        self.assertEqual(f.outcome(data, 2, True), 'unresolved')
        data['policy']['payload']['conditions'][0]['status'] = 'violated'
        self.assertEqual(f.outcome(data, 2, False), 'unresolved')
        data['gate']['status'] = 'passed'
        self.assertEqual(f.outcome(data, 2, True), 'rejected')
        self.assertEqual(f.outcome(data, 10, True), 'unresolved')

    def test_nonempty_target_and_future_subject_fields_fail_closed(self):
        for field, value in (('qualified_candidates', [ref('qualified-extension-port-candidate')]),
                             ('future_freeze', ref('kernel-freeze-decision'))):
            data = copy.deepcopy(self.b.data); data['kernel']['content'][field] = value
            self.reject(lambda: f.validate_data(data, self.b.config, self.b.model.schemas))

    def test_wrong_policy_scope_support_and_authority(self):
        for field in ('kernel', 'support', 'authority', 'purpose'):
            data = copy.deepcopy(self.b.data); p = data['policy']['payload']; p[field]['id'] += '-other'
            if field == 'authority': p[field]['owner'] = 'other-owner'
            try: data['policy'] = f.policy_projection('changed', p)
            except f.Rejection:
                self.assertEqual(field, 'authority'); continue
            self.reject(lambda: f.validate_data(data, self.b.config, self.b.model.schemas))

    def test_unknown_fields_and_implicit_ids_rejected(self):
        for value in ('*', 'latest', 'current'):
            envelope = self.b.envelope(); envelope['request']['idempotency'] = value
            self.reject(lambda: self.b.model.apply(envelope), 'implicit-identity')
        envelope = self.b.envelope(); envelope['data']['production_allowed'] = True
        self.reject(lambda: self.b.model.apply(envelope), 'schema-envelope')

    def test_authorization_denial_does_not_commit_proposal_sources(self):
        b = self.b
        for auth in ('deny', 'unresolved'):
            out = b.model.apply(b.envelope(authorization=auth, state='revoked'))
            self.assertFalse(out['applied']); self.assertIsNone(out['decision']); self.assertEqual(b.model._cuts, {})
        out = b.model.apply(b.envelope(authorized=False)); self.assertFalse(out['applied'])
        self.assertEqual(b.model._source_heads, {})

    def test_authorization_context_command_and_expiry(self):
        b = self.b; q = b.envelope(); q['authorization']['command'] = f.digest('wrong')
        self.reject(lambda: b.model.apply(q), 'authorization-binding', b.model)
        q = b.envelope(); q['authorization']['source']['owner'] = 'other'
        self.reject(lambda: b.model.apply(q), 'authorization-binding', b.model)
        q = b.envelope(); q['authorization']['expires_at'] = 2
        self.assertFalse(b.model.apply(q)['applied'])

    def test_request_context_and_payload_digest(self):
        b = self.b; q = b.envelope(); q['request']['purpose'] = ref('assessment-purpose', 'other')
        self.reject(lambda: b.model.apply(q), 'request-owner-context', b.model)
        q = b.envelope(); q['data']['reason'] = ref('freeze-reason', 'other')
        self.reject(lambda: b.model.apply(q), 'request-inputs', b.model)

    def test_expected_absence_and_current_cas(self):
        b = self.b; q = b.envelope(); b.model.apply(q)
        self.reject(lambda: b.model.apply(b.envelope(expected=None)), 'expected-current', b.model)
        self.reject(lambda: b.model.apply(b.envelope()), 'expected-absence', b.model)
        self.assertTrue(b.model.apply(b.envelope('replace'))['applied'])

    def test_idempotent_replay_is_historical_and_payload_exact(self):
        b = self.b; q = b.envelope(); old = b.model.apply(q)
        b.model.apply(b.envelope('revoke'))
        before = b.model.snapshot(); self.assertEqual(b.model.apply(q), old); self.assertEqual(b.model.snapshot(), before)
        changed = copy.deepcopy(q); changed['data']['reason'] = ref('freeze-reason', 'changed')
        self.reject(lambda: b.model.apply(rebind(changed, b.config)), 'idempotency-payload-conflict', b.model)

    def test_atomic_commit_crashes_and_retry(self):
        b = self.b; q = b.envelope(); before = b.model.snapshot()
        with self.assertRaises(f.SimulatedCrash) as first: b.model.apply(q, fail_at='before_commit')
        self.assertFalse(first.exception.committed); self.assertEqual(b.model.snapshot(), before)
        with self.assertRaises(f.SimulatedCrash) as second: b.model.apply(q, fail_at='after_commit')
        self.assertTrue(second.exception.committed)
        out = b.model.apply(q); self.assertEqual(len(b.model.history()), 1)
        pub = b.model.resolve(out['publication'])['payload']
        self.assertEqual(pub['decision'], out['decision']); self.assertEqual(pub['activations'], [])
        self.assertEqual(pub['delivery'], 'untransported')

    def test_source_closure_issuer_and_equivocation(self):
        b = self.b
        q = b.envelope(); q['cut']['rows'].pop()
        self.reject(lambda: b.model.apply(rebind(q, b.config)), 'source-closure', b.model)
        q = b.envelope(); q['cut']['rows'][0]['issuer'] = 'other'
        self.reject(lambda: b.model.apply(rebind(q, b.config)), 'source-issuer', b.model)
        b.model.apply(b.envelope(serial=3))
        self.reject(lambda: b.model.apply(b.envelope('inspect', state='revoked', serial=3)), 'source-equivocation', b.model)

    def test_clock_rollback_stale_source_and_receipt(self):
        b = self.b; b.model.apply(b.envelope(serial=3))
        self.reject(lambda: b.model.apply(b.envelope('inspect', now=1)), 'clock-rollback', b.model)
        old = b.model.apply(b.envelope('inspect', serial=2))
        self.assertEqual(old['status'], 'unresolved')
        current = b.model.apply(b.envelope('inspect'))
        self.reject(lambda: b.model.consume(old['receipt'], 2), 'fresh-consumption', b.model)
        self.reject(lambda: b.model.consume(current['receipt'], 3), 'fresh-consumption', b.model)

    def test_reconstruction_detached_views_and_owned_tamper(self):
        b = self.b; out = b.model.apply(b.envelope())
        restored = f.Model(b.config, b.model.history()); self.assertEqual(restored.snapshot(), b.model.snapshot())
        row = restored.resolve(out['decision']); row['payload']['outcome'] = 'frozen'
        self.assertEqual(restored.resolve(out['decision'])['payload']['outcome'], 'unresolved')
        restored._invalidated = True
        self.reject(restored.snapshot, 'owned-state-integrity')
        history = b.model.history(); self.reject(lambda: f.Model(b.config, history + history), 'duplicate-history')

    def test_foreign_live_adapter_and_wrong_gate(self):
        self.reject(lambda: f.gate_projection(object(), None, 2, {}), 'live-gate-adapter')


class FreezeIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base = f.launcher.REPO / 'plans/contract_foundation/.checks'; base.mkdir(parents=True, exist_ok=True)
        cls.temp = tempfile.TemporaryDirectory(prefix='ct53-integration-', dir=base)
        cls.addClassCleanup(cls.temp.cleanup)
        cls.chain = KernelChain(Path(cls.temp.name)); cls.addClassCleanup(cls.chain.close)
        cls.proof = f.gate_projection(cls.chain.adapter, cls.chain.receipt, 2, cls.chain.sources, **cls.chain.live)
        cls.kernel = copy.deepcopy(cls.chain.package.documents['KernelBaselineRevision'])

    def setUp(self): self.b = Builder(self.kernel, self.proof)
    def live(self): return dict(adapter=self.chain.adapter, receipt=self.chain.receipt, sources=self.chain.sources, live=self.chain.live)
    def consume(self, receipt):
        return self.b.model.consume(receipt, 2, adapter=self.chain.adapter,
            gate_receipt=self.chain.receipt, sources=self.chain.sources, live=self.chain.live)

    def test_actual_eight_predecessors_freeze_and_fresh_consumption(self):
        b = self.b
        self.assertEqual([x['gate'] for x in self.proof['result']['payload']['predecessors']], f.g.CATALOG['KernelFreezeGate'][1])
        self.assertEqual(len(self.chain.sources), 9)
        self.assertIsNone(b.model._decision)  # Gate pass alone did not activate.
        issued = b.model.apply(b.envelope(), **self.live())
        self.assertEqual(issued['status'], 'frozen'); flags(self, issued)
        row = b.model.resolve(issued['decision'])['payload']
        self.assertEqual(row['gate']['result'], self.proof['result']); self.assertEqual(row['qualified_targets'], [])
        inspected = b.model.apply(b.envelope('inspect'), **self.live())
        consumed = self.consume(inspected['receipt']); self.assertEqual(consumed['status'], 'frozen'); flags(self, consumed)
        self.assertEqual(f.Model(b.config, b.model.history()).snapshot(), b.model.snapshot())

    def test_live_negative_unknown_policy_and_missing_evidence(self):
        b = self.b; b.policy(conditions=[dict(input=ref('support-eligibility', owner=f.OWNER), status='violated')])
        self.assertEqual(b.model.apply(b.envelope(), **self.live())['status'], 'rejected')
        b = Builder(self.kernel, self.proof); b.policy(conditions=[dict(input=ref('support-eligibility', owner=f.OWNER), status='unresolved')])
        self.assertEqual(b.model.apply(b.envelope(), **self.live())['status'], 'unresolved')
        b = Builder(self.kernel, self.proof); sources = dict(self.chain.sources); sources.pop(next(iter(sources)))
        with self.assertRaises(f.Rejection):
            b.model.apply(b.envelope(), adapter=self.chain.adapter, receipt=self.chain.receipt, sources=sources, live=self.chain.live)
        self.assertIsNone(b.model._decision)

    def test_revocation_and_invalidation_cannot_resurrect(self):
        b = self.b; q = b.envelope(); issued = b.model.apply(q, **self.live())
        invalid = b.model.apply(b.envelope('inspect', data=dict(decision=issued['decision'], gate=None)))
        self.assertEqual(invalid['status'], 'unresolved')
        self.assertEqual(b.model.resolve(invalid['publication'])['payload']['disposition'], 'narrow-and-reconcile')
        restored = b.model.apply(b.envelope('inspect'), **self.live()); self.assertEqual(restored['status'], 'unresolved')
        with self.assertRaises(f.Rejection): self.consume(restored['receipt'])
        self.assertEqual(b.model.apply(q), issued)
        with self.assertRaises(f.Rejection) as same: b.model.apply(b.envelope('replace'), **self.live())
        self.assertEqual(same.exception.code, 'new-baseline-required')
        # Explicit owner revocation retains the immutable decision and no bindings.
        revoked = b.model.apply(b.envelope('revoke')); self.assertTrue(revoked['applied'])
        self.assertEqual(b.model.resolve(issued['decision'])['payload']['outcome'], 'frozen')

    def test_wrong_projection_subject_matrix_and_deleted_upstream_evidence(self):
        b = self.b
        for mutate in ('order', 'omission', 'subject'):
            data = copy.deepcopy(b.data); p = data['gate']['result']['payload']
            if mutate == 'order': p['predecessors'].reverse()
            elif mutate == 'omission': p['predecessors'].pop()
            else: p['subject']['digest'] = f.digest('wrong-kernel')
            r = data['gate']['result']['ref']; data['gate']['result'] = f.g.record('gate-result', r['owner'], r['id'], p)
            with self.assertRaises(f.Rejection): f.validate_data(data, b.config, b.model.schemas)
        evidence = self.chain.evidence['ContractArtifactGate']
        path = evidence.path / evidence.bundle['payload']['entries'][0]['path']; raw = path.read_bytes()
        try:
            path.unlink()
            with self.assertRaises(f.Rejection): b.model.apply(b.envelope(), **self.live())
            self.assertIsNone(b.model._decision)
        finally: path.write_bytes(raw)
        evidence.key_state = 'revoked'
        try:
            with self.assertRaises(f.Rejection): b.model.apply(b.envelope(), **self.live())
        finally: evidence.key_state = 'current'


def run_cases():
    catalog = f.common.read_json(f.ROOT / 'fixtures/cases.json')['cases']
    classes = (FreezeContractTests, FreezeIntegrationTests)
    expected = sorted(cls.__name__ + '.' + name for cls in classes
                      for name in unittest.defaultTestLoader.getTestCaseNames(cls))
    f.need([row['id'] for row in catalog] == expected, 'fixture-case-closure')
    suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(cls) for cls in classes)
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    f.need(result.wasSuccessful(), 'fixture-failure')
    return dict(scenarios=len(expected), passed=result.testsRun, **f.NO_GRANTS)
