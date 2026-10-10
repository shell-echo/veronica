"""CT25 finite export owner and actual CT23 -> CT22 -> CT15 consumption tests."""
import copy
import sys
import unittest
from unittest.mock import patch

import validate_export as v

c = v.c
sys.modules['validate_privacy'] = v.p
pt = v.launcher.load_checked('_ct25_fixture_privacy', v.ROOT.parent / 'privacy_v1/tests/test_privacy_contract.py',
    'eb233b98a59854971685841d05ea4df6a453f86714647b573b4406fa073bf89a')
t = pt.t
SCHEMAS = v.Schemas()


class Builder:
    def __init__(self, effect='allow', profile='accepted', inventory='complete',
                 retention='allowed', content='allowed', method='projection'):
        self.d = t.Builder()
        self.d.add_source('metadata')
        self.scope, self.actor = self.d.b.scope, self.d.b.actor
        self.now, self.sequence = 10, 0
        self.records, self.current = [], []
        self.privacy_records, self.privacy_current = [], []
        self.context = self.inventory = self.profile = None
        self.policy = self.plan = self.eligibility = None
        self.snapshot = self.privacy_policy = self.basis = self.access = None
        self.execution = None
        self.recipient, self.backend = t.t.ext('recipient'), t.t.ext('backend-schema')
        self.export_fields = [dict(name='body', value='hello')]
        material = {'body': 'hello'}
        self.content_digest = c.digest(material)
        self.byte_length = len(v.common.canonical_json(material))
        old_op = self.d.b.op
        old = self.d.b.body(old_op)
        handling = self.d.body(self.d.context)
        self.export_payload = dict(source_cut=old['source_cut'], sources=v.ordered(self.d.subjects),
            purpose=old['purpose'], representation=handling['representation'],
            destination=handling['destination'], recipient=self.recipient, backend_schema=self.backend,
            fields=copy.deepcopy(self.export_fields), content_digest=self.content_digest,
            byte_length=self.byte_length)
        self._rebind_operation()
        handling = self.d.body(self.d.context)
        self._seed_privacy(handling)
        self._seed_export(handling, profile, inventory, retention, content, method)
        self.initial_data_history = self.d.m.history()
        self.m = v.Model(self.d.source, self.d.bootstrap, self.initial_data_history, schemas=SCHEMAS)
        self.sync()
        for subject in self.d.subjects:
            result = self.apply('privacy', privacy_op='data', data_op='classify', subject=subject)
            assert result['privacy_result']['data_result']['outcome'] == 'classified', result
        self._seed_predicates(retention, content)

    def _rebind_operation(self):
        b = self.d.b
        digest = c.digest(self.export_payload)
        b.op = b.advance(b.op, payload_digest=digest)
        for kind in ('intent', 'grant'):
            ref = b.commercial.inputs[kind]
            boundary = copy.deepcopy(b.commercial.body(ref)['authorization_boundary'])
            boundary['payload_digests'] = [digest]
            b.commercial.inputs[kind] = b.commercial.advance(ref, authorization_boundary=boundary)
            status = b.commercial.inputs[kind + '_status']
            b.commercial.inputs[kind + '_status'] = b.commercial.advance(status,
                subject=b.commercial.inputs[kind])
        b.commercial.verify()
        b.source = t.t.v.a.Model()
        b.commercial.projection = None
        b.commercial.project(b.source)
        b.projection = b.commercial.projection
        b.source_grant = b.source.resolve(b.projection, 'projection-bundle')['snapshots'][1]
        b.base = t.t.v.base_digest(b.source.history())
        b.chains = {}
        auth = t.t.v.Model(b.source.history(), schemas=t.t.SCHEMAS)
        grant_boundary = t.t.boundary()
        grant_boundary['payload_digests'] = [digest]
        b.wo_grant = b.issue(auth, 'workorder-grant', boundary=grant_boundary)
        b.root_grant = b.issue(auth, 'run-grant', boundary=grant_boundary)
        self.d.source, self.d.bootstrap = b.source.history(), auth.history()
        self.d.m = t.v.Model(self.d.source, self.d.bootstrap, schemas=t.SCHEMAS)
        context = self.d.body(self.d.context)
        self.d.context = self.d.advance(self.d.context, subject=b.op,
            payload_digest=digest, action='read', target=b.body(b.op)['target'])
        self.d.handling_policy = self.d.advance(self.d.handling_policy,
            subject=b.op, context=self.d.context)

    def _seed_privacy(self, handling):
        self.authority = t.t.ext('source-authority')
        self.privacy_context = self.add('privacy-context', 'privacy-context', dict(
            issuer='BP01', scope=self.scope, actor=self.actor, valid_from=0, expires_at=100,
            asset=t.t.ext('memory'), family='memory', purpose=handling['purpose'], action='export',
            source_cut=handling['source_cut'], sources=v.ordered(self.d.subjects),
            representation=handling['representation'], destination_scope=self.scope,
            destination=handling['destination'], environment=handling['environment'],
            operation=self.d.b.op, operation_action='read', state='active'), privacy=True)
        self.privacy_profile = self.add('privacy-profile', 'privacy-profile', dict(
            issuer='protected-privacy-governance', scope=v.tenant(self.scope), actor=self.actor,
            valid_from=0, expires_at=100, context=self.privacy_context, state='accepted',
            actors=[self.actor], classes=[t.CLASS_INTERNAL],
            mappings=[dict(kind='consent', authority=self.authority, projection='consent')]), privacy=True)
        self.consent = self.add('consent-source', 'consent-source', dict(
            issuer=self.scope['business_application'], scope=self.scope, actor=self.actor,
            valid_from=0, expires_at=100, authority=self.authority,
            subject=self.body(self.privacy_context)['asset'], purpose=handling['purpose'], action='export',
            source_cut=handling['source_cut'], sources=v.ordered(self.d.subjects), status='granted',
            previous=None, idempotency='ct25-consent-original'), privacy=True)
        self.consent_cut = self.add('consent-cut', 'consent-cut', dict(
            issuer=self.scope['business_application'], scope=self.scope, actor=self.actor,
            valid_from=0, expires_at=100, context=self.privacy_context, heads=[self.consent]), privacy=True)
        self.verification = self.add('consent-verification', 'consent-verification', dict(
            issuer='protected-consent-verifier', scope=self.scope, actor=self.actor,
            valid_from=0, expires_at=100, context=self.privacy_context, cut=self.consent_cut,
            sources=[self.consent], verified_issuer=self.scope['business_application'],
            result='verified'), privacy=True)

    def _seed_export(self, handling, profile, inventory, retention, content, method):
        self.context = self.add('export-context', 'context', dict(
            issuer='protected-export-context', scope=self.scope, actor=self.actor,
            valid_from=0, expires_at=100, asset=self.body(self.privacy_context)['asset'],
            purpose=handling['purpose'], source_cut=handling['source_cut'],
            sources=v.ordered(self.d.subjects), representation=handling['representation'],
            destination=handling['destination'], recipient=self.recipient,
            backend_schema=self.backend, environment=handling['environment'],
            operation=self.d.b.op, state='active'))
        self.field_rows = [dict(source=self.d.subjects[0], name='body', category='payload', value='hello'),
            dict(source=self.d.subjects[1], name='secret-metadata', category='metadata', value='private')]
        self.inventory = self.add('export-inventory', 'inventory', dict(
            issuer='protected-source-field-inventory', scope=self.scope, actor=self.actor,
            valid_from=0, expires_at=100, context=self.context, state=inventory,
            fields=v.ordered(self.field_rows)))
        self.kept = [dict(source=self.d.subjects[0], name='body', output='body')]
        self.omitted = [dict(source=self.d.subjects[1], name='secret-metadata')]
        self.profile = self.add('export-profile', 'profile', dict(
            issuer='protected-export-governance', scope=v.tenant(self.scope), actor=self.actor,
            valid_from=0, expires_at=100, context=self.context, inventory=self.inventory,
            state=profile, classes=[t.CLASS_INTERNAL], destination=handling['destination'],
            recipient=self.recipient, backend_schema=self.backend,
            permitted=copy.deepcopy(self.kept), forbidden=copy.deepcopy(self.omitted),
            methods=[method]))
        self.retention = self.content = None
        self.retention_outcome, self.content_outcome = retention, content
        self.output = self.completion = None

    def _seed_predicates(self, retention, content):
        classifications = self.classes()
        self.retention = self.add('export-retention', 'retention', dict(
            issuer='BP03R2-Lifecycle', scope=self.scope, actor=self.actor,
            valid_from=0, expires_at=100, context=self.context, classifications=classifications,
            outcome=retention, policy=t.t.ext('retention-policy')))
        self.content = self.add('export-content', 'content', dict(
            issuer='BP03-Safety', scope=self.scope, actor=self.actor,
            valid_from=0, expires_at=100, context=self.context, classifications=classifications,
            outcome=content, policy=t.t.ext('content-policy')))

    def add(self, kind, name, payload, privacy=False):
        rows, current = (self.privacy_records, self.privacy_current) if privacy else (self.records, self.current)
        revision = str(1 + max([int(r['ref']['revision']) for r in rows
            if c.slot(r['ref']) == (kind, name)] or [0]))
        row = c.record(kind, name, payload, revision)
        rows.append(row)
        current[:] = [x for x in current if c.slot(x) != c.slot(row['ref'])] + [row['ref']]
        return row['ref']

    def body(self, ref):
        for row in self.records + self.privacy_records + self.d.records + self.d.b.records:
            if row['ref'] == ref: return copy.deepcopy(row['payload'])
        raise KeyError(ref)

    def advance(self, ref, **changes):
        privacy = ref['kind'] in ('privacy-context', 'privacy-profile', 'consent-source',
                                  'consent-cut', 'consent-verification')
        return self.add(ref['kind'], ref['id'], dict(self.body(ref), **changes), privacy=privacy)

    def db(self):
        return copy.deepcopy(dict(records=self.d.records + self.privacy_records + self.records,
            current=self.d.current + self.privacy_current + self.current,
            authorization=self.d.b.db()))

    def privacy_db(self):
        return copy.deepcopy(dict(records=self.d.records + self.privacy_records,
            current=self.d.current + self.privacy_current, authorization=self.d.b.db()))

    def sync(self):
        self.d.m = self.m._data
        self.d.b.decision = self.d.authorization

    def sign(self, envelope, model=None):
        e = copy.deepcopy(envelope); m = model or self.m
        e['request']['source_base'] = m._base
        e['request']['input_cut'] = (v.p.input_cut if m is self.m._privacy else v.input_cut)(e['database'], m._base)
        e['payload_digest'] = c.digest(e['request'])
        return e

    def classes(self):
        return v.ordered([dict(decision=ref, outputs=self.m._data.resolve(ref,
            'data-classification-decision')['outputs']) for ref in self.d.classifications.values()])

    def privacy_request(self, op, **fields):
        pm = self.m._privacy
        q = dict(operation=op, issuer={'project-consent':'BP03R2-ConsentProjection',
            'policy':'BP03R2-Privacy', 'basis':'BP03R2-Privacy', 'access':'BP03R2-Privacy',
            'consume-privacy':'BP04', 'data':'CT23-Adapter'}[op],
            idempotency='ct25-inner-' + str(self.sequence), scope=self.scope, actor=self.actor,
            now=self.now, context=self.privacy_context)
        if op == 'project-consent':
            q.update(cut=self.consent_cut, verification=self.verification,
                expected=pm._consents.get(c.slot(self.privacy_context)))
        elif op == 'policy':
            q.update(profile=self.privacy_profile, effect='allow',
                expected=pm._policies.get(c.slot(self.privacy_context)))
        elif op == 'basis':
            q.update(policy=self.privacy_policy, kind='consent', projection=self.snapshot,
                expected=pm._bases.get(pm._basis_key(dict(context=self.privacy_context,
                    actor=self.actor, kind=fields.get('kind', 'consent')))))
        elif op == 'access':
            q.update(policy=self.privacy_policy, basis=self.basis, classifications=self.classes(),
                expected=pm._accesses.get(pm._access_key(self.body(self.privacy_context))))
        elif op == 'consume-privacy': q.update(privacy=self.access)
        else:
            data_op = fields.pop('data_op', 'handle')
            subject = fields.pop('subject', None)
            self.d.now = self.now
            inner = self.d.envelope(data_op, subject=subject)
            q.update(data_request=inner['request'], privacy=self.access)
            if data_op == 'classify': q.update(context=None, privacy=None)
        q.update(fields)
        return self.sign(dict(database=self.privacy_db(), request=q), pm)['request']

    def envelope(self, op='policy', **fields):
        self.sequence += 1
        issuer = 'CT25-Adapter' if op == 'privacy' else 'BP04' if op == 'consume-export' else 'BP03R2-Export'
        q = dict(operation=op, issuer=issuer, idempotency='ct25-request-' + str(self.sequence),
                 scope=self.scope, actor=self.actor, now=self.now, context=self.context)
        if op == 'policy':
            q.update(profile=self.profile, effect='allow', expires_at=90,
                     expected=self.m._heads['policy'].get(c.slot(self.context)))
        elif op == 'plan':
            q.update(policy=self.policy, inventory=self.inventory, method='projection',
                     retained_fields=copy.deepcopy(self.kept), omitted_fields=copy.deepcopy(self.omitted),
                     expected=self.m._heads['plan'].get(c.slot(self.context)))
        elif op == 'eligibility':
            q.update(policy=self.policy, plan=self.plan, privacy_context=self.privacy_context,
                     privacy=self.access, retention=self.retention, content=self.content,
                     output=self.output, completion=self.completion, classifications=self.classes(),
                     expires_at=90, expected=self.m._heads['eligibility'].get(c.slot(self.context)))
        elif op == 'consume-export': q.update(eligibility=self.eligibility)
        else:
            privacy_op = fields.pop('privacy_op', 'project-consent')
            data_op = fields.get('data_op', 'handle')
            guarded = privacy_op == 'data' and data_op != 'classify'
            payload = copy.deepcopy(self.export_payload) if guarded else None
            q.update(eligibility=self.eligibility if guarded else None,
                     context=self.context if guarded else None,
                     payload=payload, delivery_key='delivery-1' if guarded and data_op == 'consume' else None,
                     privacy_request=self.privacy_request(privacy_op, **fields))
            fields = {}
        q.update(fields)
        signed = self.sign(dict(database=self.db(), request=q))
        validator = SCHEMAS.validator.evolve(schema={'$ref': SCHEMAS.validator.schema['$id'] + '#/$defs/envelope'})
        error = next(validator.iter_errors(signed), None)
        if error is not None:
            raise AssertionError('Builder schema: ' + '/'.join(map(str, error.path)) + ': ' + error.message)
        return signed

    def apply(self, op='policy', **fields):
        e = self.envelope(op, **fields)
        result = self.m.apply(e)
        self.sync()
        if op in ('policy', 'plan', 'eligibility'):
            setattr(self, op, result['decision'])
        elif op == 'privacy':
            inner_op = e['request']['privacy_request']['operation']
            inner = result['privacy_result']
            if inner_op == 'project-consent': self.snapshot = inner['decision']
            elif inner_op == 'policy': self.privacy_policy = inner['decision']
            elif inner_op == 'basis': self.basis = inner['decision']
            elif inner_op == 'access': self.access = inner['decision']
            elif inner_op == 'data':
                data_op = e['request']['privacy_request']['data_request']['operation']
                if data_op == 'classify':
                    self.d.classifications[c.key(e['request']['privacy_request']['data_request']['subject'])] = \
                        inner['data_result']['decision']
                elif data_op == 'handle': self.d.handling = inner['data_result']['decision']
                elif data_op == 'authorize':
                    self.d.authorization = inner['data_result']['authorization']
                    self.d.b.decision = self.d.authorization
                elif data_op == 'consume': self.execution = result.get('execution')
        return result

    def privacy_ready(self):
        for op, expected in (('project-consent', 'verified'), ('policy', 'active'),
                             ('basis', 'applicable'), ('access', 'allowed')):
            result = self.apply('privacy', privacy_op=op)['privacy_result']
            assert result['outcome'] == expected, (op, result)

    def make_output(self, **changes):
        output = dict(issuer='BP02', scope=self.scope, actor=self.actor, valid_from=0,
            expires_at=100, context=self.context, plan=self.plan,
            source_cut=self.body(self.context)['source_cut'], representation='text',
            fields=copy.deepcopy(self.export_fields), content_digest=self.content_digest,
            byte_length=self.byte_length, state='complete')
        output.update(changes)
        self.output = self.add('export-output', 'output', output)
        self.completion = self.add('export-completion', 'completion', dict(
            issuer='BP02', scope=self.scope, actor=self.actor, valid_from=0, expires_at=100,
            context=self.context, plan=self.plan, output=self.output,
            source_cut=self.body(self.context)['source_cut'], outcome='completed'))
        return self.output

    def ready(self):
        self.privacy_ready()
        self.apply('policy')
        self.apply('plan')
        self.make_output()
        classes = self.classes()
        self.retention = self.advance(self.retention, classifications=classes)
        self.content = self.advance(self.content, classifications=classes)
        result = self.apply('eligibility')
        assert result['outcome'] == 'eligible', result
        return self


class ExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): v.check_source()

    def reject(self, b, e, code=None):
        before = (b.m.snapshot(), b.m.history(), b.m._privacy.snapshot(), b.m._data.snapshot(),
                  b.m._auth.history())
        with self.assertRaises(v.Rejection) as raised: b.m.apply(e)
        if code: self.assertEqual(raised.exception.code, code)
        self.assertEqual((b.m.snapshot(), b.m.history(), b.m._privacy.snapshot(),
                          b.m._data.snapshot(), b.m._auth.history()), before)

    def test_positive_issue_and_consume(self):
        b = Builder().ready()
        self.assertEqual(b.m.resolve(b.eligibility, 'export-eligibility-decision')['outcome'], 'eligible')
        result = b.apply('consume-export')
        self.assertTrue(result['fixture_export_consumable'])

    def test_distinct_immutable_policy_plan_and_eligibility(self):
        b = Builder().ready()
        self.assertEqual({b.policy['kind'], b.plan['kind'], b.eligibility['kind']},
                         {'export-policy-revision', 'export-projection-plan',
                          'export-eligibility-decision'})
        self.assertEqual(b.m.resolve(b.plan, 'export-projection-plan')['outcome'], 'ready')
        self.assertEqual(b.m.resolve(b.eligibility, 'export-eligibility-decision')['outcome'], 'eligible')

    def test_current_no_export_takes_precedence(self):
        b = Builder().ready(); old = b.eligibility
        b.apply('policy', effect='no-export')
        self.reject(b, b.envelope('consume-export', eligibility=old))
        self.assertNotEqual(b.apply('eligibility')['outcome'], 'eligible')

    def test_policy_revocation_stops_old_eligibility(self):
        b = Builder().ready(); old = b.eligibility
        b.profile = b.advance(b.profile, state='revoked')
        self.reject(b, b.envelope('consume-export', eligibility=old))

    def test_incomplete_inventory_never_eligible(self):
        b = Builder(inventory='partial')
        b.privacy_ready(); b.apply('policy'); b.apply('plan'); b.make_output()
        classes = b.classes()
        b.retention = b.advance(b.retention, classifications=classes)
        b.content = b.advance(b.content, classifications=classes)
        self.assertNotEqual(b.apply('eligibility')['outcome'], 'eligible')

    def test_unknown_profile_never_eligible(self):
        b = Builder(profile='unknown')
        b.privacy_ready(); b.apply('policy'); b.apply('plan'); b.make_output()
        classes = b.classes()
        b.retention = b.advance(b.retention, classifications=classes)
        b.content = b.advance(b.content, classifications=classes)
        self.assertNotEqual(b.apply('eligibility')['outcome'], 'eligible')

    def test_unlisted_metadata_field_cannot_leak(self):
        b = Builder(); b.privacy_ready(); b.apply('policy')
        leaked = b.kept + [dict(source=b.d.subjects[1], name='secret-metadata', output='secret')]
        result = b.apply('plan', retained_fields=leaked, omitted_fields=[])
        self.assertNotEqual(result['outcome'], 'ready')

    def test_incomplete_profile_field_coverage_blocks_policy(self):
        b = Builder()
        b.profile = b.advance(b.profile, forbidden=[])
        self.assertEqual(b.apply('policy')['outcome'], 'unresolved')

    def test_missing_omission_cannot_mark_plan_ready(self):
        b = Builder(); b.privacy_ready(); b.apply('policy')
        self.assertNotEqual(b.apply('plan', omitted_fields=[])['outcome'], 'ready')

    def test_duplicate_output_mapping_is_not_complete_projection(self):
        b = Builder(); b.privacy_ready(); b.apply('policy')
        b.kept = b.kept + [dict(source=b.d.subjects[1], name='secret-metadata', output='body')]
        self.assertNotEqual(b.apply('plan', omitted_fields=[])['outcome'], 'ready')

    def test_unsupported_hash_and_metadata_only_are_not_redaction_proof(self):
        for method in ('hash', 'metadata-only'):
            with self.subTest(method=method):
                b = Builder(method=method); b.privacy_ready(); b.apply('policy')
                self.assertNotEqual(b.apply('plan', method=method)['outcome'], 'ready')

    def test_partial_bp02_output_blocks_eligibility(self):
        b = Builder(); b.privacy_ready(); b.apply('policy'); b.apply('plan')
        b.make_output(state='partial')
        classes = b.classes()
        b.retention = b.advance(b.retention, classifications=classes)
        b.content = b.advance(b.content, classifications=classes)
        self.assertNotEqual(b.apply('eligibility')['outcome'], 'eligible')

    def test_bp02_digest_and_length_are_checked(self):
        for change in (dict(content_digest=c.digest('wrong')),
                       dict(byte_length=1000)):
            with self.subTest(change=change):
                b = Builder(); b.privacy_ready(); b.apply('policy'); b.apply('plan')
                b.make_output(**change)
                classes = b.classes()
                b.retention = b.advance(b.retention, classifications=classes)
                b.content = b.advance(b.content, classifications=classes)
                self.assertNotEqual(b.apply('eligibility')['outcome'], 'eligible')

    def test_unlisted_output_field_and_changed_value_cannot_leave(self):
        for fields in ([dict(name='body', value='hello'), dict(name='secret', value='private')],
                       [dict(name='body', value='redacted?')]):
            with self.subTest(fields=fields):
                b = Builder(); b.privacy_ready(); b.apply('policy'); b.apply('plan')
                material = {field['name']: field['value'] for field in fields}
                b.make_output(fields=fields, content_digest=c.digest(material),
                              byte_length=len(v.common.canonical_json(material)))
                self.assertNotEqual(b.apply('eligibility')['outcome'], 'eligible')

    def test_completion_wrong_output_cannot_be_used(self):
        b = Builder(); b.privacy_ready(); b.apply('policy'); b.apply('plan'); b.make_output()
        b.completion = b.advance(b.completion, output=t.t.ext('export-output', 'other'))
        classes = b.classes()
        b.retention = b.advance(b.retention, classifications=classes)
        b.content = b.advance(b.content, classifications=classes)
        self.assertNotEqual(b.apply('eligibility')['outcome'], 'eligible')

    def test_retention_and_content_denials(self):
        for key in ('retention', 'content'):
            with self.subTest(key=key):
                b = Builder().ready(); old = b.eligibility
                setattr(b, key, b.advance(getattr(b, key), outcome='denied'))
                self.reject(b, b.envelope('consume-export', eligibility=old))
                self.assertNotEqual(b.apply('eligibility')['outcome'], 'eligible')

    def test_classification_sequence_is_exact(self):
        b = Builder(); b.privacy_ready(); b.apply('policy'); b.apply('plan'); b.make_output()
        classes = b.classes()
        b.retention = b.advance(b.retention, classifications=classes)
        b.content = b.advance(b.content, classifications=classes)
        self.assertNotEqual(b.apply('eligibility', classifications=classes[:1])['outcome'], 'eligible')

    def test_reordered_or_duplicate_classification_is_not_eligible(self):
        for operation in ('reorder', 'duplicate'):
            with self.subTest(operation=operation):
                b = Builder(); b.privacy_ready(); b.apply('policy'); b.apply('plan'); b.make_output()
                classes = b.classes()
                b.retention = b.advance(b.retention, classifications=classes)
                b.content = b.advance(b.content, classifications=classes)
                malformed = list(reversed(classes)) if operation == 'reorder' else classes + classes[:1]
                e = b.envelope('eligibility', classifications=malformed)
                try:
                    result = b.m.apply(e)
                except v.Rejection:
                    continue
                self.assertNotEqual(result['outcome'], 'eligible')

    def test_privacy_withdrawal_invalidates_old_eligibility(self):
        b = Builder().ready(); old = b.eligibility
        b.consent = b.advance(b.consent, status='withdrawn', previous=b.consent,
                              idempotency='ct25-consent-withdrawn')
        b.consent_cut = b.advance(b.consent_cut, heads=[b.consent])
        b.verification = b.advance(b.verification, cut=b.consent_cut, sources=[b.consent])
        b.apply('privacy', privacy_op='project-consent')
        self.reject(b, b.envelope('consume-export', eligibility=old))

    def test_destination_and_backend_schema_drift(self):
        for field, value in (('destination', t.t.ext('destination', 'other')),
                             ('backend_schema', t.t.ext('backend-schema', 'expanded')),
                             ('recipient', t.t.ext('recipient', 'other'))):
            with self.subTest(field=field):
                b = Builder().ready(); old = b.eligibility
                b.context = b.advance(b.context, **{field: value})
                self.reject(b, b.envelope('consume-export', eligibility=old))

    def test_expired_eligibility_is_not_current_permission(self):
        b = Builder().ready(); old = b.eligibility
        b.now = 91
        self.reject(b, b.envelope('consume-export', eligibility=old))

    def test_policy_cas_and_historical_outer_replay(self):
        b = Builder(); e = b.envelope('policy')
        result = b.m.apply(e); b.policy = result['decision']
        before = (b.m.snapshot(), b.m.history())
        self.assertEqual(b.m.apply(e), result)
        self.assertEqual((b.m.snapshot(), b.m.history()), before)
        self.reject(b, b.envelope('policy', expected=None))

    def test_recovery_replays_exact_history(self):
        b = Builder().ready(); e = b.envelope('consume-export')
        result = b.m.apply(e)
        recovered = v.Model(b.d.source, b.d.bootstrap, b.initial_data_history,
            history=b.m.history(), schemas=SCHEMAS)
        self.assertEqual(recovered.apply(e), result)
        changed = copy.deepcopy(e)
        changed['request']['eligibility'] = t.t.ext('export-eligibility-decision', 'other')
        changed['payload_digest'] = c.digest(changed['request'])
        with self.assertRaises(v.Rejection): recovered.apply(changed)

    def test_schema_closes_unknown_request_fields(self):
        b = Builder(); e = b.envelope('policy')
        e['request']['implicit_grant'] = True
        e['payload_digest'] = c.digest(e['request'])
        self.reject(b, e)

    def test_actual_nested_handling_authorization_execution(self):
        b = Builder().ready()
        for op, expected in (('handle', 'allowed'), ('authorize', 'authorized'),
                             ('consume', None)):
            result = b.apply('privacy', privacy_op='data', data_op=op)
            inner = result['privacy_result']['data_result']
            if expected is not None: self.assertEqual(inner['outcome'], expected)
            else: self.assertIs(inner['fixture_action_consumable'], True)
        self.assertIsNotNone(b.execution)
        self.assertFalse(b.m._replays[('CT25-Adapter', 'ct25-request-' + str(b.sequence))][1]['export'])

    def test_new_outer_cannot_reuse_cached_nested_consume(self):
        for layer in ('privacy', 'data', 'authorization'):
            with self.subTest(layer=layer):
                b = Builder().ready()
                b.apply('privacy', privacy_op='data', data_op='handle')
                b.apply('privacy', privacy_op='data', data_op='authorize')
                old = b.envelope('privacy', privacy_op='data', data_op='consume')
                first = b.m.apply(old)
                self.assertIs(first['privacy_result']['data_result']['fixture_action_consumable'], True)
                self.assertEqual(b.m.apply(old), first)
                newer = b.envelope('privacy', privacy_op='data', data_op='consume')
                if layer == 'privacy':
                    newer['request']['privacy_request'] = copy.deepcopy(old['request']['privacy_request'])
                elif layer == 'data':
                    newer['request']['privacy_request']['data_request'] = copy.deepcopy(
                        old['request']['privacy_request']['data_request'])
                else:
                    newer['request']['privacy_request']['data_request']['authorization_request'] = copy.deepcopy(
                        old['request']['privacy_request']['data_request']['authorization_request'])
                self.reject(b, b.sign(newer), 'historical-consumption-not-fresh')

    def test_same_delivery_key_cannot_change_payload_or_backend(self):
        for change in ('body', 'backend'):
            with self.subTest(change=change):
                b = Builder().ready()
                b.apply('privacy', privacy_op='data', data_op='handle')
                b.apply('privacy', privacy_op='data', data_op='authorize')
                b.apply('privacy', privacy_op='data', data_op='consume')
                e = b.envelope('privacy', privacy_op='data', data_op='consume')
                if change == 'body': e['request']['payload']['fields'][0]['value'] = 'changed'
                else: e['request']['payload']['backend_schema'] = t.t.ext('backend-schema', 'expanded')
                self.reject(b, b.sign(e))

    def test_fresh_same_key_same_payload_retry_revalidates_policy(self):
        b = Builder().ready()
        b.apply('privacy', privacy_op='data', data_op='handle')
        b.apply('privacy', privacy_op='data', data_op='authorize')
        first = b.apply('privacy', privacy_op='data', data_op='consume')
        self.assertIs(first['privacy_result']['data_result']['fixture_action_consumable'], True)
        retry = b.apply('privacy', privacy_op='data', data_op='consume')
        self.assertIs(retry['privacy_result']['data_result']['fixture_action_consumable'], True)
        self.assertNotEqual(retry['execution'], first['execution'])
        b.apply('policy', effect='no-export')
        self.reject(b, b.envelope('privacy', privacy_op='data', data_op='consume'))

    def test_late_publication_failure_rolls_back_all_real_models(self):
        b = Builder().ready()
        b.apply('privacy', privacy_op='data', data_op='handle')
        b.apply('privacy', privacy_op='data', data_op='authorize')
        e = b.envelope('privacy', privacy_op='data', data_op='consume')
        real = v.bounded
        def fail(value, definition):
            if definition == 'record' and value['ref']['kind'] == 'export-publication-intent':
                raise v.Rejection('semantic', 'injected-publication')
            return real(value, definition)
        with patch.object(v, 'bounded', side_effect=fail):
            self.reject(b, e, 'injected-publication')
        self.assertIs(b.m.apply(e)['privacy_result']['data_result']['fixture_action_consumable'], True)

    def test_context_logical_identity_cannot_recycle(self):
        b = Builder().ready(); old = b.eligibility
        b.context = b.advance(b.context, asset=t.t.ext('memory', 'another'))
        self.reject(b, b.envelope('consume-export', eligibility=old), 'export-identity-recycle')

    def test_privacy_history_cannot_bootstrap_execution(self):
        b = Builder().ready()
        b.apply('privacy', privacy_op='data', data_op='handle')
        with self.assertRaises(v.Rejection) as caught:
            v.Model(b.d.source, b.d.bootstrap, b.initial_data_history,
                    b.m._privacy.history(), schemas=SCHEMAS)
        self.assertEqual(caught.exception.code, 'bootstrap-export-bypass')


CASES = {
    'exact-export-chain': 'test_positive_issue_and_consume',
    'distinct-policy-plan-eligibility': 'test_distinct_immutable_policy_plan_and_eligibility',
    'current-no-export-precedence': 'test_current_no_export_takes_precedence',
    'policy-revocation': 'test_policy_revocation_stops_old_eligibility',
    'incomplete-source-inventory': 'test_incomplete_inventory_never_eligible',
    'unknown-protected-profile': 'test_unknown_profile_never_eligible',
    'metadata-secret-leakage': 'test_unlisted_metadata_field_cannot_leak',
    'partial-projection': 'test_missing_omission_cannot_mark_plan_ready',
    'conflicting-output-mapping': 'test_duplicate_output_mapping_is_not_complete_projection',
    'hash-and-metadata-claims': 'test_unsupported_hash_and_metadata_only_are_not_redaction_proof',
    'partial-bp02-output': 'test_partial_bp02_output_blocks_eligibility',
    'bp02-digest-length': 'test_bp02_digest_and_length_are_checked',
    'completion-output-binding': 'test_completion_wrong_output_cannot_be_used',
    'retention-content-current-denial': 'test_retention_and_content_denials',
    'classification-complete-sequence': 'test_classification_sequence_is_exact',
    'classification-order-uniqueness': 'test_reordered_or_duplicate_classification_is_not_eligible',
    'privacy-withdrawal': 'test_privacy_withdrawal_invalidates_old_eligibility',
    'destination-backend-recipient-drift': 'test_destination_and_backend_schema_drift',
    'eligibility-expiry': 'test_expired_eligibility_is_not_current_permission',
    'cas-and-exact-replay': 'test_policy_cas_and_historical_outer_replay',
    'history-recovery': 'test_recovery_replays_exact_history',
    'closed-schema': 'test_schema_closes_unknown_request_fields',
    'actual-privacy-handling-authorization-action': 'test_actual_nested_handling_authorization_execution',
    'new-outer-cached-nested-consume': 'test_new_outer_cannot_reuse_cached_nested_consume',
    'same-key-payload-change': 'test_same_delivery_key_cannot_change_payload_or_backend',
}


def run_cases():
    v.need(v.common.read_json(v.ROOT / 'fixtures/cases.json') == {'cases': CASES}, 'fixture-index')
    suite = unittest.TestSuite(ExportTests(name) for name in CASES.values())
    result = unittest.TestResult(); suite.run(result)
    v.need(result.wasSuccessful(), 'fixture-failure: ' + str(result.errors + result.failures))
    return dict(scenarios=result.testsRun, fixture_conformant=True, **v.NO_GRANTS)
