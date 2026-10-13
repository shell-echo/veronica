"""CT52 authenticated finite evidence, physical closure and real CT51 integration."""
import copy
import hashlib
import hmac
import os
import sys
import tempfile
import unittest
from pathlib import Path

import validate_evidence as v
import policy as p
from test_policy_contract import Builder as PolicyBuilder, flags

sys.modules['validate_gate'] = v.g
up = v.launcher.load_checked('_ct52_gate_fixture',
    v.ROOT.parent / 'gate_v1/tests/test_gate_contract.py',
    'b9ade47c149025fee91b09b69c4a0abca15fdca60d01ff72305ea8f0f9ad1fab')
ref = up.ref


def revised(row, **changes):
    payload = copy.deepcopy(row['payload']); payload.update(changes); r = row['ref']
    return v.record(r['kind'], r['owner'], r['id'], payload, r['revision'])


class Builder:
    def __init__(self, package, root, gate='ContractArtifactGate'):
        self.gate = up.Builder(package, gate, create_model=False)
        self.data = self.gate.data()
        self.suffix = self.data['subject']['digest'][7:23]
        self.data['execution'] = ref('gate-execution', 'execution-' + self.suffix)
        self.policy = PolicyBuilder(name='trust-' + gate.lower(), gate=gate)
        self.policy.config['purpose'] = copy.deepcopy(self.gate.config['purpose'])
        self.policy.model = p.PolicyModel(self.policy.config)
        self.policy.row = self.policy.policy(); self.policy.create()
        self.path = Path(root) / ('evidence-' + gate.lower()); self.path.mkdir()
        (self.path / 'artifacts').mkdir()
        # Synthetic per-issuer material exists only in this test's protected service.
        self.keys = {'collector-one': b'C' * 32, 'evaluator-one': b'E' * 32}
        self.key_state = 'current'; self.key_expiry = 1000; self.access_state = 'allowed'
        self.denied_target = None; self.access_calls = []; self.resolver_calls = []
        self.key_binding_wrong = False; self.access_binding_wrong = False
        self.verifier = v.HMACVerifier(self.key_provider)
        self.access = v.ProtectedAccess(self.authorize, self.rule)
        self.allowed_representations = ['full']; self.projection = None
        self.protected = {}; self.artifacts = []; self.manifest_gaps = []
        self.roles = {}
        for obligation in self.data['evidence']['payload']['obligations']:
            identity = obligation['id']
            payload = dict(definition=self.data['definition']['ref'], subject=self.data['subject'],
                execution=self.data['execution'], scope=self.policy.config['scope'],
                purpose=self.policy.config['purpose'], producer='evaluator-one', role='evaluator',
                obligation=copy.deepcopy(obligation), sources=[ref('source-fact', identity, 'source-owner')],
                source_cut=ref('source-cut', identity, 'source-owner'),
                collection=ref('collection-definition', identity), producer_execution=ref('evidence-producer-execution', identity + '-' + self.suffix), dependencies=[ref('dependency', identity)],
                governance=self.governance(identity), representation='full', projection_rule=None,
                gaps=[], valid_from=0, expires_at=1000)
            self.artifacts.append(v.record('evidence-artifact', 'evaluator-one', identity + '-' + self.suffix, payload))
        self.rule_bindings = {v.digest(a['payload']['obligation']['rule']):
            {k: copy.deepcopy(a['payload'][k]) for k in ('sources','source_cut','collection','dependencies','producer_execution')}
            for a in self.artifacts}
        self.assemble()
        self.receipt = None

    def governance(self, name):
        return dict(classification=[ref('classification-decision', name, 'BP03 Data Classification Authority')],
            retention=ref('retention-decision', name, 'BP03 Data Lifecycle Authority'),
            export=ref('export-decision', name, 'BP03 Export Governance Authority'),
            handling=ref('handling-decision', name, 'BP03 Data Handling Authority'),
            authorization=ref('authorization-decision', name, 'BP03 Authorization Authority'))

    def key_provider(self, request, now):
        return dict(request_digest=v.digest(request) if not self.key_binding_wrong else v.digest('other'),
            observed_at=now, state=self.key_state, expires_at=self.key_expiry,
            key=self.keys[request['issuer']] if self.key_state == 'current' and now < self.key_expiry else None)

    def authorize(self, request, now):
        self.access_calls.append(copy.deepcopy(request))
        return dict(issuer='BP03 Data Handling and Authorization boundary',
            request_digest=v.digest(request) if not self.access_binding_wrong else v.digest('other'),
            observed_at=now, status='denied' if request['target'] == self.denied_target else self.access_state,
            expires_at=1000)

    def rule(self, reference, request, now):
        return dict(ref=reference, producer='evaluator-one',
                    representations=self.allowed_representations, projection_rule=self.projection,
                    **copy.deepcopy(self.rule_bindings[v.digest(reference)]))

    def sign(self, row, role):
        issuer = next(x for x in self.policy.row['payload']['issuers']
                      if x['issuer'] == row['ref']['owner'] and x['role'] == role)
        authentication = {k: issuer[k] for k in ('method', 'key', 'verification')}
        request = v.auth_request(row['ref'], role, authentication, self.manifest, self.policy.row)
        authentication['tag'] = hmac.new(self.keys[issuer['issuer']], v.canonical(request), hashlib.sha256).hexdigest()
        return authentication

    def assemble(self):
        items = []
        for row in self.artifacts:
            raw = v.canonical(row); ap = row['payload']
            items.append(dict(evidence=row['ref'], obligation=ap['obligation']['id'], role=ap['role'],
                digest=v.s.digest_bytes(raw), length=len(raw), representation=ap['representation']))
        payload = dict(definition=self.data['definition']['ref'], subject=self.data['subject'],
            execution=self.data['execution'], scope=self.policy.config['scope'], purpose=self.policy.config['purpose'],
            destination=ref('evidence-consumer', 'gate-owner'), environment=self.data['environment'],
            usage='deployment' if self.data['environment'] else 'none', policy=self.policy.row['ref'],
            governance=self.governance('manifest'), items=v.ordered(items), gaps=self.manifest_gaps,
            valid_from=0, expires_at=1000)
        self.manifest = v.record('evidence-manifest', 'collector-one', 'manifest-' + self.gate.gate + '-' + self.suffix, payload)
        entries = []
        by_ref = {v.digest(x['ref']): x for x in self.artifacts}
        for i, item in enumerate(payload['items']):
            row = by_ref[v.digest(item['evidence'])]
            entries.append(dict(evidence=row['ref'], mode='local', path='artifacts/%03d.json' % i,
                protected=None, authentication=self.sign(row, 'evaluator' if row['payload']['role'] == 'evaluator' else 'collector')))
        self.bundle = v.record('evidence-bundle', 'collector-one', 'bundle-' + self.gate.gate + '-' + self.suffix,
                               dict(manifest=self.manifest['ref'], entries=entries))
        self.write()

    def write(self):
        self.data['manifest'] = self.manifest['ref']; self.data['bundle'] = self.bundle['ref']
        self.seals = dict(manifest=self.sign(self.manifest, 'collector'), bundle=self.sign(self.bundle, 'collector'))
        for name, value in (('manifest.json', self.manifest), ('bundle.json', self.bundle), ('seals.json', self.seals)):
            (self.path / name).write_bytes(v.canonical(value))
        by_ref = {v.digest(x['ref']): x for x in self.artifacts}
        for entry in self.bundle['payload']['entries']:
            if entry['mode'] == 'local':
                (self.path / entry['path']).write_bytes(v.canonical(by_ref[v.digest(entry['evidence'])]))

    def fresh(self, now=1, **kwargs):
        extra = v.evidence_sources(self.manifest, self.bundle, self.artifacts)
        self.receipt = self.policy.inspect(extra=extra, now=now, **kwargs)['assessment']
        return self.receipt

    def resolve(self, reference, request, now):
        self.resolver_calls.append(reference)
        return self.protected.get(v.digest(reference))

    def source(self):
        return dict(path=str(self.path), policy_model=self.policy.model, policy_receipt=self.receipt,
                    verifier=self.verifier, access=self.access, protected_resolver=self.resolve)

    def verify(self, now=1):
        return v.verify_evidence(data=self.data, now=now, **self.source())

    def ready(self, now=1):
        self.fresh(now); self.data['evidence'] = self.verify(now)
        self.data['verdicts'] = [{k: row[k] for k in ('id', 'verdict', 'reason')}
                               for row in self.data['evidence']['payload']['obligations']]
        return self.data

    def adapter(self):
        self.gate.model = v.g.Model(self.gate.config)
        return v.GateAdapter(self.gate.model)


class EvidenceContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): v.check_source()

    def setUp(self):
        base = v.launcher.REPO / 'plans/contract_foundation/.checks'; base.mkdir(exist_ok=True, parents=True)
        self.temp = tempfile.TemporaryDirectory(prefix='ct52-evidence-', dir=base)
        self.addCleanup(self.temp.cleanup); up.up49.TEMP_ROOT = Path(self.temp.name)
        self.package = up.up49.Builder(); self.addCleanup(self.package.__exit__, None, None, None)
        self.b = Builder(self.package, self.temp.name)

    def rejects(self, call, code=None):
        with self.assertRaises((v.Rejection, OSError)) as caught: call()
        if code is not None: self.assertEqual(caught.exception.code, code)

    def test_complete_inline_authentication(self):
        data = self.b.ready()
        self.assertEqual(set(data['evidence']['payload']['checks'].values()), {'valid'})
        self.assertEqual([x['verdict'] for x in data['verdicts']], ['passed'] * 4)
        self.assertEqual(self.b.policy.model.current_policy(), self.b.policy.row)

    def test_live_gate_issue_inspect_consume(self):
        b = self.b; data = b.ready(); adapter = b.adapter()
        sources = {b.manifest['ref']['digest']: b.source()}
        issued = adapter.apply(b.gate.envelope(data=data, now=1), sources, package=str(self.package.path))
        self.assertEqual(issued['status'], 'passed'); flags(self, issued)
        b.fresh(2); sources[b.manifest['ref']['digest']] = b.source()
        inspected = adapter.apply(b.gate.envelope('inspect', now=2), sources, package=str(self.package.path))
        consumed = adapter.consume(inspected['receipt'], 2, sources, package=str(self.package.path))
        self.assertEqual(consumed['status'], 'passed'); flags(self, consumed)

    def test_future_consume_rechecks_deleted_proof(self):
        b = self.b; b.ready(); adapter = b.adapter(); sources = {b.manifest['ref']['digest']: b.source()}
        issued = b.gate.envelope(data=b.data, now=1)
        result = adapter.apply(issued, sources, package=str(self.package.path))
        inspected = adapter.apply(b.gate.envelope('inspect', now=1), sources, package=str(self.package.path))
        (b.path / b.bundle['payload']['entries'][0]['path']).unlink()
        self.rejects(lambda: adapter.consume(inspected['receipt'], 1, sources, package=str(self.package.path)))
        # Exact command replay remains historical; it is never a consumption receipt.
        self.assertEqual(adapter.apply(issued, {}, package=str(self.package.path)), result)

    def test_protected_reference_resolution_and_erasure(self):
        b = self.b; entry = b.bundle['payload']['entries'][0]
        raw = (b.path / entry['path']).read_bytes(); (b.path / entry['path']).unlink()
        entry.update(mode='protected', path=None, protected=ref('protected-evidence', 'private-one'))
        b.protected[v.digest(entry['protected'])] = raw
        b.bundle = revised(b.bundle); b.write(); b.ready()
        self.assertTrue(b.resolver_calls)
        b.protected.clear(); self.rejects(b.verify)

    def test_access_denial_precedes_protected_resolution(self):
        b = self.b; entry = b.bundle['payload']['entries'][0]
        raw = (b.path / entry['path']).read_bytes(); (b.path / entry['path']).unlink()
        entry.update(mode='protected', path=None, protected=ref('protected-evidence', 'private-one'))
        b.protected[v.digest(entry['protected'])] = raw
        b.bundle = revised(b.bundle); b.write(); b.fresh(); b.denied_target = entry['evidence']
        self.rejects(b.verify, 'artifact-access'); self.assertFalse(b.resolver_calls)

    def test_current_key_revocation_and_unknown(self):
        b = self.b; b.ready()
        positive = b.verify()
        for status in ('revoked', 'unknown'):
            b.key_state = status
            proof = b.verify()
            self.assertNotEqual(positive['ref']['id'], proof['ref']['id'])
            self.assertEqual(proof['payload']['checks']['current_trust'], 'unknown')
            self.assertFalse(v.g.evidence_valid(proof, b.data['definition']['ref'], b.data['subject'],
                b.data['execution'], b.data['manifest'], b.data['bundle'], 1, v.g.Schemas()))

    def test_bad_mac_not_repaired_by_digests(self):
        b = self.b; entries = b.bundle['payload']['entries']
        entries[0]['authentication']['tag'] = '0' * 64
        b.bundle = revised(b.bundle); b.write(); b.fresh()
        proof = b.verify(); self.assertEqual(proof['payload']['checks']['authenticity'], 'invalid')

    def test_self_declared_key_and_method_reject(self):
        b = self.b
        b.bundle['payload']['entries'][0]['authentication']['key'] = ref('evidence-key', 'self-declared')
        b.bundle = revised(b.bundle); b.write(); b.fresh()
        self.assertEqual(b.verify()['payload']['checks']['authenticity'], 'unknown')
        b.bundle['payload']['entries'][0]['authentication']['method'] = 'self-hash'
        b.bundle = revised(b.bundle); b.write(); self.rejects(b.verify)

    def test_protected_adapter_context_mismatch(self):
        b = self.b; b.fresh(); b.key_binding_wrong = True; self.rejects(b.verify)
        b.key_binding_wrong = False; b.access_binding_wrong = True; self.rejects(b.verify)

    def test_manifest_and_bundle_authentication_independent(self):
        b = self.b; b.ready()
        for name in ('manifest', 'bundle'):
            b.write(); seals = copy.deepcopy(b.seals); seals[name]['tag'] = '0' * 64
            (b.path / 'seals.json').write_bytes(v.canonical(seals))
            self.assertEqual(b.verify()['payload']['checks']['authenticity'], 'invalid')

    def test_required_failure_is_preserved(self):
        b = self.b; artifact = b.artifacts[0]; artifact['payload']['obligation']['verdict'] = 'failed'
        b.artifacts[0] = revised(artifact); b.assemble(); b.ready()
        _, result = v.g.assess(b.data, 1, True, v.g.Schemas())
        self.assertEqual(result['outcome'], 'failed')
        b.data['verdicts'][0]['verdict'] = 'passed'
        self.rejects(lambda: v.g.assess(b.data, 1, True, v.g.Schemas()))

    def test_gaps_are_not_success(self):
        b = self.b; b.manifest_gaps = [ref('evidence-gap', 'missing-source')]; b.assemble(); b.ready()
        self.assertEqual(b.data['evidence']['payload']['checks']['completeness'], 'unknown')
        _, result = v.g.assess(b.data, 1, True, v.g.Schemas()); self.assertEqual(result['outcome'], 'unresolved')

    def test_redaction_requires_exact_rule_and_preserves_failure(self):
        b = self.b; a = b.artifacts[0]
        a['payload'].update(representation='redacted', projection_rule=ref('evidence-projection-rule', 'redact'))
        a['payload']['obligation']['verdict'] = 'failed'; b.artifacts[0] = revised(a); b.assemble(); b.fresh()
        self.rejects(b.verify)
        b.allowed_representations = ['full', 'redacted']; b.projection = a['payload']['projection_rule']
        b.ready(); _, result = v.g.assess(b.data, 1, True, v.g.Schemas())
        self.assertEqual(result['outcome'], 'failed')

    def test_reordered_duplicate_and_missing_manifest_entries(self):
        b = self.b; original = copy.deepcopy(b.manifest)
        for items in (list(reversed(original['payload']['items'])),
                      [*original['payload']['items'], original['payload']['items'][0]],
                      original['payload']['items'][:-1]):
            b.manifest = revised(original, items=items); b.bundle = revised(b.bundle, manifest=b.manifest['ref'])
            b.write(); self.rejects(b.verify)

    def test_changed_missing_extra_and_noncanonical_bytes(self):
        b = self.b; b.fresh(); path = b.path / b.bundle['payload']['entries'][0]['path']; original = path.read_bytes()
        for raw in (original + b' ', original.replace(b'passed', b'failed', 1)):
            path.write_bytes(raw); self.rejects(b.verify)
        path.write_bytes(original); path.unlink(); self.rejects(b.verify); path.write_bytes(original)
        (b.path / 'extra.json').write_bytes(b'{}'); self.rejects(b.verify)

    def test_symlink_hardlink_and_path_escape(self):
        b = self.b; b.fresh(); path = b.path / b.bundle['payload']['entries'][0]['path']; raw = path.read_bytes()
        outside = Path(self.temp.name) / 'outside'; outside.write_bytes(raw)
        path.unlink(); path.symlink_to(outside); self.rejects(b.verify)
        path.unlink(); os.link(outside, path); self.rejects(b.verify)
        path.unlink(); path.write_bytes(raw)
        b.bundle['payload']['entries'][0]['path'] = '../outside'; b.bundle = revised(b.bundle)
        (b.path / 'bundle.json').write_bytes(v.canonical(b.bundle)); self.rejects(b.verify)

    def test_wrong_subject_scope_execution_or_environment(self):
        b = self.b; original = copy.deepcopy(b.artifacts[0])
        for changes in (dict(subject={**original['payload']['subject'], 'id':'other'}),
                        dict(scope=up.up50.scope('p3')), dict(execution=ref('gate-execution', 'other')),
                        dict(obligation={**original['payload']['obligation'], 'usage':'deployment',
                                         'environment':ref('environment-revision', 'other')})):
            b.artifacts[0] = revised(original, **changes); b.assemble(); self.rejects(b.verify)

    def test_collector_observation_cannot_replace_evaluator(self):
        b = self.b; a = b.artifacts[0]; payload = {**a['payload'], 'producer':'collector-one', 'role':'collector'}
        b.artifacts[0] = v.record('evidence-artifact', 'collector-one', a['ref']['id'], payload)
        b.assemble(); b.fresh(); self.rejects(b.verify)

    def test_expiry_and_stale_receipts_block_trust(self):
        b = self.b; b.ready()
        self.assertEqual(b.verify(2)['payload']['checks']['current_trust'], 'unknown')
        b.key_expiry = 1; self.assertEqual(b.verify()['payload']['checks']['validity'], 'unknown')

    def test_policy_revocation_blocks_future_consumption(self):
        b = self.b; b.ready(); b.policy.apply('revoke', now=1)
        self.rejects(b.verify)

    def test_gate_adapter_rejects_forged_projection_and_missing_runtime(self):
        b = self.b; b.ready(); adapter = b.adapter(); envelope = b.gate.envelope(data=b.data, now=1)
        self.rejects(lambda: adapter.apply(envelope, {}, package=str(self.package.path)))
        b.key_state = 'revoked'
        self.rejects(lambda: adapter.apply(envelope, {b.manifest['ref']['digest']:b.source()}, package=str(self.package.path)))
        self.assertEqual(b.gate.model.history(), [])
        b.key_state = 'current'
        own = v.evidence_sources(b.manifest, b.bundle, b.artifacts)
        broad = v.source_refs(dict(own=own, unrelated=ref('unrelated-evidence', 'extra')))
        b.receipt = b.policy.inspect(extra=broad, now=1)['assessment']
        source = dict(b.source(), inspection_extra=broad)
        self.rejects(lambda: adapter.apply(envelope, {b.manifest['ref']['digest']:source},
                     package=str(self.package.path)), 'aggregate-evidence-closure')
        source['inspection_extra'] = [row for row in broad if row != own[0]]
        self.rejects(lambda: adapter.apply(envelope, {b.manifest['ref']['digest']:source},
                     package=str(self.package.path)), 'inspection-frame-coverage')
        self.assertEqual(b.gate.model.history(), [])

    def test_rule_requires_complete_original_source_closure(self):
        b = self.b; a = b.artifacts[0]
        for field, replacement in (('sources', [ref('source-fact', 'substitute', 'other-owner')]),
                                   ('source_cut', ref('source-cut', 'other-cut')),
                                   ('producer_execution', ref('evidence-producer-execution', 'other-run')),
                                   ('dependencies', [ref('dependency', 'omitted-original')])):
            b.artifacts[0] = revised(a, **{field:replacement}); b.assemble()
            self.rejects(b.verify, 'rule-source-closure')

    def test_gate_consumer_scope_cannot_borrow_policy_receipt(self):
        b = self.b; b.ready(); scope = up.up50.scope('p3')
        b.gate.config.update(scope=scope, actor=dict(scope, kind='tenant_principal'))
        adapter = b.adapter(); envelope = b.gate.envelope(data=b.data, now=1)
        self.rejects(lambda: adapter.apply(envelope, {b.manifest['ref']['digest']:b.source()},
                     package=str(self.package.path)), 'evidence-consumer-context')
        self.assertEqual(b.gate.model.history(), [])

    def test_gate_consume_rechecks_current_bp03_access(self):
        b = self.b; b.ready(); adapter = b.adapter(); sources = {b.manifest['ref']['digest']:b.source()}
        adapter.apply(b.gate.envelope(data=b.data, now=1), sources, package=str(self.package.path))
        inspected = adapter.apply(b.gate.envelope('inspect', now=1), sources, package=str(self.package.path))
        b.denied_target = b.manifest['payload']['items'][0]['evidence']
        self.rejects(lambda: adapter.consume(inspected['receipt'], 1, sources,
                     package=str(self.package.path)), 'artifact-access')

    def test_gate_checks_predecessor_evidence_recursively(self):
        base = self.b; base.ready()
        app, payload = v.g.assess(base.data, 1, True, v.g.Schemas())
        result = v.g.record('gate-result', base.gate.config['owner'], 'prior-contract-result', payload)
        root = Builder(self.package, self.temp.name, 'ApplicationDependencyLockGate')
        root.data['predecessors'] = [dict(assessment=base.data, applicability=app, result=result)]
        root.ready(); adapter = root.adapter()
        sources = {base.manifest['ref']['digest']:base.source(), root.manifest['ref']['digest']:root.source()}
        issued = adapter.apply(root.gate.envelope(data=root.data, now=1), sources, package=str(self.package.path))
        self.assertEqual(issued['status'], 'passed')
        (base.path / base.bundle['payload']['entries'][0]['path']).unlink()
        self.rejects(lambda: adapter.apply(root.gate.envelope('inspect', now=1), sources,
                                          package=str(self.package.path)))

    def test_same_logical_evidence_cannot_appear_at_two_revisions(self):
        b = self.b; a = copy.deepcopy(b.artifacts[0])
        a['ref']['revision'] = '2'; a = revised(a); b.artifacts.append(a); b.assemble()
        self.rejects(b.verify, 'evidence-logical-duplicate')

    def test_secrets_are_absent_from_domain_state_and_checks(self):
        b = self.b; data = b.ready()
        def no_material(value):
            self.assertNotIsInstance(value, bytes)
            if isinstance(value, dict):
                self.assertNotIn('secret', value)
                for child in value.values(): no_material(child)
            elif isinstance(value, (list, tuple)):
                for child in value: no_material(child)
        no_material(b.policy.model.snapshot()); no_material(data['evidence'])
        encoded = repr(b.policy.model.history()) + repr(data['evidence'])
        for key in b.keys.values(): self.assertNotIn(key.decode(), encoded)

    def test_json_duplicate_float_and_resource_bounds(self):
        for raw in (b'{"a":1,"a":2}', b'{"a":1.0}', b'{"a":NaN}', b' ' * 1048577):
            self.rejects(lambda: v._parse(raw))


def run_cases():
    from test_policy_contract import PolicyContractTests
    from test_multi_evidence_contract import MultiEvidenceContractTests
    classes = (EvidenceContractTests, PolicyContractTests, MultiEvidenceContractTests)
    cases = [(cls, name) for cls in classes for name in sorted(x for x in vars(cls) if x.startswith('test_'))]
    names = [cls.__name__ + '.' + name for cls, name in cases]
    manifest = v.common.read_json(v.ROOT / 'fixtures/cases.json')
    if names != [x['id'] for x in manifest['cases']]: raise AssertionError('fixture-test-closure')
    passed = []
    for cls, name in cases:
        test = cls(name); result = unittest.TestResult(); test.run(result)
        if not result.wasSuccessful(): raise AssertionError(name + ': ' + repr(result.errors + result.failures))
        passed.append(cls.__name__ + '.' + name)
    return dict(scenarios=len(passed), passed=passed)
