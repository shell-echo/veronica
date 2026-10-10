"""Finite CT24 lifecycle regressions over the actual pinned CT23/CT22/CT15 models."""
import copy
import sys
import unittest
from unittest.mock import patch

import validate_lifecycle as v

c = v.c
sys.modules['validate_privacy'] = v.p
pt = v.launcher.load_checked('_ct24_fixture_privacy', v.ROOT.parent / 'privacy_v1/tests/test_privacy_contract.py',
    'eb233b98a59854971685841d05ea4df6a453f86714647b573b4406fa073bf89a')
t = pt.t
SCHEMAS = v.Schemas()
LAYERS = ('authoritative', 'artifact', 'backup', 'metadata', 'digest', 'key')
ALL_LAYERS = ('authoritative', 'audit', 'runtime-recording', 'artifact', 'cache', 'index',
              'queue', 'backup', 'derived', 'metadata', 'digest', 'key')


class Builder:
    def __init__(self, retention='not-required', hold='released', effect='allow', inventory='complete', layers=LAYERS):
        self.d = t.Builder()
        self.d.b.op = self.d.b.advance(self.d.b.op, action='write')
        op = self.d.b.body(self.d.b.op)
        self.d.context = self.d.advance(self.d.context, subject=self.d.b.op, action='write',
            purpose=op['purpose'], source_cut=op['source_cut'], target=op['target'], payload_digest=op['payload_digest'])
        self.d.handling_policy = self.d.advance(self.d.handling_policy, subject=self.d.b.op, context=self.d.context)
        for name in ('metadata', 'digest', 'key'):
            self.d.add_source(name)
        self.scope, self.actor = self.d.b.scope, self.d.b.actor
        self.now, self.sequence = 10, 0
        self.records, self.current = [], []
        self.privacy_records, self.privacy_current = [], []
        self.authority = t.t.ext('source-authority')
        handling = self.d.body(self.d.context)
        self.privacy_context = self.add('privacy-context', 'privacy-context', dict(
            issuer='BP01', scope=self.scope, actor=self.actor, valid_from=0, expires_at=100,
            asset=t.t.ext('conversation'), family='conversation', purpose=handling['purpose'],
            action='append', source_cut=handling['source_cut'], sources=v.ordered(self.d.subjects),
            representation=handling['representation'], destination_scope=self.scope,
            destination=handling['destination'], environment=handling['environment'],
            operation=self.d.b.op, operation_action='write', state='active'), privacy=True)
        self.privacy_profile = self.add('privacy-profile', 'privacy-profile', dict(
            issuer='protected-privacy-governance', scope=v.p.tenant(self.scope), actor=self.actor,
            valid_from=0, expires_at=100, context=self.privacy_context, state='accepted',
            actors=[self.actor], classes=[t.CLASS_INTERNAL],
            mappings=[dict(kind='consent', authority=self.authority, projection='consent')]), privacy=True)
        self.consent = self.add('consent-source', 'consent-source', dict(
            issuer=self.scope['business_application'], scope=self.scope, actor=self.actor,
            valid_from=0, expires_at=100, authority=self.authority,
            subject=self.body(self.privacy_context)['asset'], purpose=handling['purpose'], action='append',
            source_cut=handling['source_cut'], sources=v.ordered(self.d.subjects), status='granted',
            previous=None, idempotency='ct24-consent-original'), privacy=True)
        self.consent_cut = self.add('consent-cut', 'consent-cut', dict(
            issuer=self.scope['business_application'], scope=self.scope, actor=self.actor,
            valid_from=0, expires_at=100, context=self.privacy_context, heads=[self.consent]), privacy=True)
        self.verification = self.add('consent-verification', 'consent-verification', dict(
            issuer='protected-consent-verifier', scope=self.scope, actor=self.actor,
            valid_from=0, expires_at=100, context=self.privacy_context, cut=self.consent_cut,
            sources=[self.consent], verified_issuer=self.scope['business_application'],
            result='verified'), privacy=True)
        self.snapshot = self.privacy_policy = self.basis = self.access = None

        self.context = self.add('lifecycle-context', 'context', dict(
            issuer='protected-lifecycle-context', scope=self.scope, actor=self.actor,
            valid_from=0, expires_at=100, asset=self.body(self.privacy_context)['asset'],
            purpose=handling['purpose'], source_cut=handling['source_cut'],
            sources=v.ordered(self.d.subjects), representation='text',
            destination=handling['destination'], environment=handling['environment'],
            operation=self.d.b.op, state='active'))
        source_by_layer = dict(zip(('authoritative', 'metadata', 'digest', 'key'), self.d.subjects))
        self.copies = {}
        for layer in layers:
            source = source_by_layer.get(layer, self.d.subjects[0])
            self.copies[layer] = self.add('lifecycle-copy', layer, dict(
                issuer='BP04', scope=self.scope, actor=self.actor, valid_from=0, expires_at=100,
                context=self.context, source=source, layer=layer, representation='text'))
        self.watermark = t.t.ext('restore-watermark')
        self.inventory = self.add('lifecycle-inventory', 'inventory', dict(
            issuer='BP04', scope=self.scope, actor=self.actor, valid_from=0, expires_at=100,
            context=self.context, copies=v.ordered(self.copies.values()),
            restore_watermark=self.watermark, state=inventory))
        self.minimum = v.ordered([dict(copy=ref, fields=['disposition'] if layer == 'authoritative' else [])
                                  for layer, ref in self.copies.items()])
        self.hold_authority = t.t.ext('hold-authority')
        self.profile = self.add('lifecycle-profile', 'profile', dict(
            issuer='protected-lifecycle-governance', scope=v.p.tenant(self.scope), actor=self.actor,
            valid_from=0, expires_at=100, context=self.context, inventory=self.inventory,
            state='accepted', classes=[t.CLASS_INTERNAL], required_layers=v.ordered(layers),
            retention=retention, hold_authority=self.hold_authority, deletion_effect=effect,
            permitted_fields=copy.deepcopy(self.minimum)))
        self.integrity = self.add('lifecycle-integrity', 'integrity', dict(
            issuer='protected-source-owner-integrity', scope=self.scope, actor=self.actor,
            valid_from=0, expires_at=100, context=self.context, inventory=self.inventory,
            minimum_fields=copy.deepcopy(self.minimum), result='verified'))
        self.hold_input = self.add('lifecycle-hold-source', 'hold', dict(
            issuer='protected-hold-authority', scope=self.scope, actor=self.actor,
            valid_from=0, expires_at=100, context=self.context, inventory=self.inventory,
            authority=self.hold_authority, state=hold))
        self.policy = self.hold = self.retention = self.request = self.deletion = None
        self.execution = self.completion = None
        self.observations = []
        self.initial_data_history = self.d.m.history()
        self.m = v.Model(self.d.source, self.d.bootstrap, self.initial_data_history, schemas=SCHEMAS)
        self.sync()
        for subject in self.d.subjects:
            result = self.apply('privacy', privacy_op='data', data_op='classify', subject=subject)
            assert result['privacy_result']['data_result']['outcome'] == 'classified', result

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
        return self.add(ref['kind'], ref['id'], dict(self.body(ref), **changes),
                        privacy=ref['kind'] in ('privacy-context', 'privacy-profile', 'consent-source',
                                                 'consent-cut', 'consent-verification'))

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
        e = copy.deepcopy(envelope)
        m = model or self.m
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
            idempotency='ct24-inner-' + str(self.sequence), scope=self.scope, actor=self.actor,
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
        issuer = 'CT24-Adapter' if op == 'privacy' else 'BP04' if op in ('consume-lifecycle', 'check-restore') else 'BP03R2-Lifecycle'
        q = dict(operation=op, issuer=issuer, idempotency='ct24-request-' + str(self.sequence),
                 scope=self.scope, actor=self.actor, now=self.now, context=self.context,
                 inventory=self.inventory)
        if op in ('policy', 'hold', 'retention', 'delete', 'complete'):
            q.update(integrity=self.integrity, minimum_fields=copy.deepcopy(self.minimum),
                     classifications=self.classes(), expected=None, expected_state=None)
            if op == 'policy': q.update(profile=self.profile)
            else: q.update(policy=self.policy)
            if op == 'hold': q.update(hold_input=self.hold_input)
            if op in ('retention', 'delete', 'complete'): q.update(hold=self.hold)
            if op in ('delete', 'complete'): q.update(retention=self.retention)
            if op == 'delete': q.update(request=self.request)
            if op == 'complete':
                q.update(deletion=self.deletion, execution=self.execution,
                         observations=v.ordered(self.observations))
            q['expected'] = self.m._heads.get(op, {}).get(c.slot(self.context))
            q['expected_state'] = self.m._fences.get(self.m._context_key(self.body(self.context)))
        elif op == 'request-deletion': q.update(reason='owner-request')
        elif op == 'consume-lifecycle': q.update(decision=self.deletion, outcome='deletion-authorized')
        elif op == 'check-restore': q.update(completion=self.completion, observation=None)
        else:
            privacy_op = fields.pop('privacy_op', 'project-consent')
            guarded = privacy_op == 'data' and fields.get('data_op', 'handle') != 'classify'
            q.update(deletion=self.deletion if guarded else None,
                     context=self.context if guarded else None,
                     inventory=self.inventory if guarded else None,
                     privacy_request=self.privacy_request(privacy_op, **fields))
            fields = {}
        q.update(fields)
        return self.sign(dict(database=self.db(), request=q))

    def apply(self, op='policy', **fields):
        e = self.envelope(op, **fields)
        result = self.m.apply(e)
        self.sync()
        if op in ('policy', 'hold', 'retention', 'delete', 'complete'):
            setattr(self, {'delete':'deletion', 'complete':'completion'}.get(op, op), result['decision'])
        elif op == 'request-deletion': self.request = result['request']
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
                if data_op == 'handle': self.d.handling = inner['data_result']['decision']
                if data_op == 'authorize':
                    self.d.authorization = inner['data_result']['authorization']
                    self.d.b.decision = self.d.authorization
                if data_op == 'consume': self.execution = result['execution']
        return result

    def privacy_ready(self):
        for op, expected in (('project-consent','verified'), ('policy','active'),
                             ('basis','applicable'), ('access','allowed')):
            result = self.apply('privacy', privacy_op=op)['privacy_result']
            assert result['outcome'] == expected, (op, result)

    def authorize_delete(self):
        self.apply('policy'); self.apply('hold'); self.apply('retention')
        self.apply('request-deletion')
        result = self.apply('delete')
        assert result['outcome'] == 'deletion-authorized', result
        return result

    def execute(self):
        self.privacy_ready()
        for op in ('handle', 'authorize', 'consume'):
            result = self.apply('privacy', privacy_op='data', data_op=op)
            if op == 'consume': assert result['privacy_result']['data_result']['fixture_action_consumable']
        return self.execution

    def observe(self, **per_layer):
        self.observations = []
        for layer, copy_ref in self.copies.items():
            change = per_layer.get(layer, {})
            remaining = next(entry['fields'] for entry in self.minimum if entry['copy'] == copy_ref)
            payload = dict(
                issuer='BP04', scope=self.scope, actor=self.actor, valid_from=0, expires_at=100,
                context=self.context, inventory=self.inventory, copy=copy_ref,
                deletion=self.deletion, execution=self.execution, state='erased', method='physical',
                key_scope='exclusive', recoverable=False, restore_watermark=self.watermark,
                disposition_replayed=True, verification='verified', observed_at=self.now,
                remaining_fields=remaining)
            payload.update(change)
            self.observations.append(self.add('lifecycle-physical-observation', layer, payload))
        return self.observations


class LifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): v.check_source()

    def reject(self, b, envelope, code=None):
        before = (b.m.snapshot(), b.m.history(), b.m._privacy.snapshot(), b.m._data.snapshot(),
                  b.m._auth.history())
        with self.assertRaises(v.Rejection) as raised: b.m.apply(envelope)
        if code: self.assertEqual(raised.exception.code, code)
        self.assertEqual((b.m.snapshot(), b.m.history(), b.m._privacy.snapshot(),
                          b.m._data.snapshot(), b.m._auth.history()), before)

    def test_policy_hold_retention_and_deletion_are_distinct(self):
        b = Builder(); result = b.authorize_delete()
        self.assertEqual(result['outcome'], 'deletion-authorized')
        self.assertEqual(b.m.resolve(b.hold, 'data-hold-decision')['outcome'], 'released')
        self.assertEqual(b.m.resolve(b.retention, 'data-retention-decision')['outcome'], 'retention-not-required')
        self.assertNotEqual(b.request, b.deletion)
        self.assertTrue(b.apply('consume-lifecycle')['fixture_lifecycle_consumable'])

    def test_real_write_handling_authorization_execution(self):
        b = Builder(); b.authorize_delete(); execution = b.execute()
        self.assertIsNotNone(execution)
        self.assertEqual(b.body(b.context)['operation'], b.d.b.op)
        self.assertEqual(b.m.resolve(execution, 'lifecycle-execution-reference')['deletion'], b.deletion)

    def test_complete_coverage_and_restore_fence(self):
        b = Builder(); b.authorize_delete(); b.execute(); b.observe()
        self.assertEqual(b.apply('complete')['outcome'], 'completed')
        restore = b.add('lifecycle-restore-observation', 'restore', dict(
            issuer='BP04', scope=b.scope, actor=b.actor, valid_from=0, expires_at=100,
            context=b.context, inventory=b.inventory, completion=b.completion,
            deletion=b.deletion, copies=v.ordered(b.copies.values()),
            restore_watermark=b.watermark, replayed=True, payload_visible=False,
            verification='verified'))
        self.assertTrue(b.apply('check-restore', observation=restore)['fixture_restore_fenced'])

    def test_all_twelve_copy_layers_complete_once_each(self):
        b = Builder(layers=ALL_LAYERS); b.authorize_delete(); b.execute(); b.observe()
        self.assertEqual(len(b.observations), 12)
        self.assertEqual(b.apply('complete')['outcome'], 'completed')

    def test_unknown_hold_and_retention_cannot_authorize(self):
        for kind, value in (('hold','unknown'), ('retention','unknown')):
            with self.subTest(kind=kind):
                b = Builder(**{kind:value})
                b.apply('policy'); b.apply('hold'); b.apply('retention'); b.apply('request-deletion')
                self.assertEqual(b.apply('delete')['outcome'], 'unresolved')

    def test_held_required_and_policy_denial(self):
        for kwargs in ({'hold':'held'}, {'retention':'required'}, {'effect':'deny'}):
            with self.subTest(kwargs=kwargs):
                b = Builder(**kwargs)
                b.apply('policy'); b.apply('hold'); b.apply('retention'); b.apply('request-deletion')
                self.assertEqual(b.apply('delete')['outcome'], 'deletion-denied')

    def test_partial_inventory_and_missing_classification_unresolved(self):
        for state in ('partial', 'unknown'):
            with self.subTest(state=state):
                b = Builder(inventory=state)
                self.assertEqual(b.apply('policy')['outcome'], 'unresolved')
                self.reject(b, b.envelope('request-deletion'))
        b = Builder()
        self.assertEqual(b.apply('policy', classifications=[])['outcome'], 'unresolved')

    def test_metadata_digest_and_key_need_own_current_classification(self):
        for source in ('metadata', 'digest', 'key'):
            with self.subTest(source=source):
                b = Builder()
                omitted = [entry for entry in b.classes() if entry['decision'] !=
                    b.d.classifications[c.key(b.d.subjects[('metadata','digest','key').index(source)+1])]]
                self.assertEqual(b.apply('policy', classifications=omitted)['outcome'], 'unresolved')
        b = Builder()
        entries = b.classes()
        entries[0]['outputs'] = [t.CLASS_PRIVATE]
        self.assertEqual(b.apply('policy', classifications=entries)['outcome'], 'unresolved')

    def test_minimum_fields_outside_policy_fail_closed(self):
        b = Builder()
        minimum = copy.deepcopy(b.minimum)
        minimum[0]['fields'] = ['unpermitted']
        b.integrity = b.advance(b.integrity, minimum_fields=minimum)
        self.assertEqual(b.apply('policy', minimum_fields=minimum)['outcome'], 'unresolved')

    def test_sensitive_copy_retention_is_individually_covered(self):
        for layer in ('metadata', 'digest', 'key'):
            with self.subTest(layer=layer):
                b = Builder()
                omitted = [entry for entry in b.minimum if entry['copy'] != b.copies[layer]]
                b.integrity = b.advance(b.integrity, minimum_fields=omitted)
                self.assertEqual(b.apply('policy', minimum_fields=omitted)['outcome'], 'unresolved')
        b = Builder(); b.apply('policy'); result = b.apply('hold'); result = b.apply('retention')
        recorded = b.m.resolve(result['decision'], 'data-retention-decision')['request']['minimum_fields']
        self.assertEqual(v.ordered([entry['copy'] for entry in recorded]), v.ordered(b.copies.values()))

    def test_complete_requires_exact_physical_coverage(self):
        b = Builder(); b.authorize_delete(); b.execute(); b.observe()
        self.assertEqual(b.apply('complete', observations=b.observations[:-1])['outcome'], 'unresolved')
        b = Builder(); b.authorize_delete(); b.execute(); b.observe(backup={'state':'present'})
        self.assertEqual(b.apply('complete')['outcome'], 'unresolved')
        b = Builder(); b.authorize_delete(); b.execute(); b.observe(artifact={'state':'present'})
        self.assertEqual(b.apply('complete')['outcome'], 'incomplete')

    def test_physical_remaining_fields_match_policy_and_integrity(self):
        for changes in ({'authoritative':{'remaining_fields':[]}},
                        {'metadata':{'remaining_fields':['sensitive-payload']}}):
            with self.subTest(changes=changes):
                b = Builder(); b.authorize_delete(); b.execute(); b.observe(**changes)
                self.assertEqual(b.apply('complete')['outcome'], 'unresolved')

    def test_completion_needs_exact_execution_reference(self):
        b = Builder(); b.authorize_delete()
        self.assertEqual(b.apply('complete')['outcome'], 'unresolved')
        b = Builder(); b.authorize_delete()
        self.assertEqual(b.apply('complete', execution=t.t.ext('lifecycle-execution-reference'))['outcome'], 'unresolved')

    def test_backup_and_key_uncertainty_prevents_completion(self):
        for changes in ({'backup':{'recoverable':True}}, {'key':{'method':'crypto','key_scope':'shared'}},
                        {'backup':{'state':'unreachable'}}, {'artifact':{'state':'unknown'}},
                        {'backup':{'disposition_replayed':False}}):
            with self.subTest(changes=changes):
                b = Builder(); b.authorize_delete(); b.execute(); b.observe(**changes)
                self.assertNotEqual(b.apply('complete')['outcome'], 'completed')

    def test_hold_delete_shared_cut_race(self):
        b = Builder(); b.apply('policy'); b.apply('hold'); b.apply('retention'); b.apply('request-deletion')
        stale = b.envelope('delete')
        b.hold_input = b.advance(b.hold_input, state='held')
        b.apply('hold')
        self.reject(b, stale)

    def test_stale_owner_cas_and_cross_principal_rejected(self):
        b = Builder(); b.apply('policy')
        self.reject(b, b.envelope('policy', expected=None))
        self.reject(b, b.envelope('hold', scope=t.t.scope('two'), actor=t.t.actor('two')))

    def test_policy_drift_invalidates_old_deletion(self):
        b = Builder(); b.authorize_delete()
        b.profile = b.advance(b.profile, deletion_effect='deny')
        self.reject(b, b.envelope('consume-lifecycle'))

    def test_negative_deletion_still_validates_current_inputs(self):
        b = Builder(effect='deny'); b.apply('policy'); b.apply('hold'); b.apply('retention')
        b.apply('request-deletion')
        b.integrity = b.advance(b.integrity, result='failed')
        self.assertEqual(b.apply('delete')['outcome'], 'unresolved')

    def test_classification_successor_invalidates_deletion(self):
        b = Builder(); b.authorize_delete()
        subject = b.d.subjects[1]
        b.d.subjects[1] = b.d.advance(subject, content_digest=c.digest('new metadata bytes'))
        self.reject(b, b.envelope('consume-lifecycle'))

    def test_protected_context_and_copy_identity_cannot_recycle(self):
        for kind in ('context', 'copy'):
            with self.subTest(kind=kind):
                b = Builder(); b.apply('policy')
                if kind == 'context':
                    b.context = b.advance(b.context, asset=t.t.ext('conversation', 'different'))
                else:
                    b.copies['metadata'] = b.advance(b.copies['metadata'], source=b.d.subjects[0])
                self.reject(b, b.envelope('policy'))

    def test_restore_without_replay_cannot_fence(self):
        b = Builder(); b.authorize_delete(); b.execute(); b.observe()
        b.apply('complete')
        restore = b.add('lifecycle-restore-observation', 'restore', dict(
            issuer='BP04', scope=b.scope, actor=b.actor, valid_from=0, expires_at=100,
            context=b.context, inventory=b.inventory, completion=b.completion,
            deletion=b.deletion, copies=v.ordered(b.copies.values()),
            restore_watermark=b.watermark, replayed=False, payload_visible=True,
            verification='verified'))
        self.reject(b, b.envelope('check-restore', observation=restore))

    def test_new_hold_invalidates_old_completion_and_restore(self):
        b = Builder(); b.authorize_delete(); b.execute(); b.observe(); b.apply('complete')
        restore = b.add('lifecycle-restore-observation', 'restore', dict(
            issuer='BP04', scope=b.scope, actor=b.actor, valid_from=0, expires_at=100,
            context=b.context, inventory=b.inventory, completion=b.completion,
            deletion=b.deletion, copies=v.ordered(b.copies.values()),
            restore_watermark=b.watermark, replayed=True, payload_visible=False,
            verification='verified'))
        b.hold_input = b.advance(b.hold_input, state='held')
        b.apply('hold')
        self.reject(b, b.envelope('consume-lifecycle', decision=b.completion, outcome='completed'))
        self.reject(b, b.envelope('check-restore', observation=restore))

    def test_replay_recovery_and_conflicting_payload(self):
        b = Builder(); e = b.envelope('policy'); result = b.m.apply(e)
        history = b.m.history(); snapshot = b.m.snapshot()
        self.assertEqual(b.m.apply(e), result)
        self.assertEqual((b.m.history(), b.m.snapshot()), (history, snapshot))
        recovered = v.Model(b.d.source, b.d.bootstrap, b.initial_data_history, history=history, schemas=SCHEMAS)
        self.assertEqual(recovered.apply(e), result)
        changed = copy.deepcopy(e); changed['request']['minimum_fields'][0]['fields'] = ['wrong']
        changed['payload_digest'] = c.digest(changed['request'])
        with self.assertRaises(v.Rejection): recovered.apply(changed)

    def test_privacy_history_cannot_bootstrap_handling_bypass(self):
        b = Builder(); b.authorize_delete(); b.privacy_ready()
        b.apply('privacy', privacy_op='data', data_op='handle')
        with self.assertRaises(v.Rejection) as raised:
            v.Model(b.d.source, b.d.bootstrap, b.d.m.history(),
                    b.m._privacy.history(), schemas=SCHEMAS)
        self.assertEqual(raised.exception.code, 'bootstrap-lifecycle-bypass')

    def test_schema_and_digest_failure_atomic(self):
        b = Builder(); e = b.envelope('policy'); e['request']['unexpected'] = True
        self.reject(b, e, 'schema')
        e = b.envelope('policy'); e['payload_digest'] = c.digest('wrong')
        self.reject(b, e)

    def test_bare_handling_predicate_cannot_execute_without_owned_deletion(self):
        b = Builder(); b.privacy_ready()
        self.reject(b, b.envelope('privacy', privacy_op='data', data_op='handle'))

    def test_lifecycle_results_never_claim_physical_or_operation_grant(self):
        b = Builder(); result = b.authorize_delete()
        for field in ('data_access', 'privacy', 'dispatch', 'export', 'physical_deletion', 'restore_visibility'):
            self.assertFalse(result[field])
        consumed = b.apply('consume-lifecycle')
        for field in ('data_access', 'privacy', 'dispatch', 'export', 'physical_deletion', 'restore_visibility'):
            self.assertFalse(consumed[field])

    def test_late_publication_failure_is_atomic_across_actual_models(self):
        b = Builder(); b.authorize_delete(); b.privacy_ready()
        b.apply('privacy', privacy_op='data', data_op='handle')
        b.apply('privacy', privacy_op='data', data_op='authorize')
        e = b.envelope('privacy', privacy_op='data', data_op='consume')
        real = v.bounded
        def fail(value, definition):
            if definition == 'record' and value['ref']['kind'] == 'lifecycle-publication-intent':
                raise v.Rejection('semantic', 'injected-publication')
            return real(value, definition)
        with patch.object(v, 'bounded', side_effect=fail): self.reject(b, e, 'injected-publication')
        consumed = b.m.apply(e)
        self.assertTrue(consumed['privacy_result']['data_result']['fixture_action_consumable'])
        self.assertIsNotNone(consumed['execution'])

    def test_nested_historical_consumption_is_not_fresh_action(self):
        b = Builder(); b.authorize_delete(); b.privacy_ready()
        b.apply('privacy', privacy_op='data', data_op='handle')
        b.apply('privacy', privacy_op='data', data_op='authorize')
        e = b.envelope('privacy', privacy_op='data', data_op='consume')
        first = b.m.apply(e)
        self.assertEqual(b.m.apply(e), first)
        new_outer = b.envelope('privacy', privacy_op='data', data_op='consume')
        new_outer['request']['privacy_request'] = copy.deepcopy(e['request']['privacy_request'])
        self.reject(b, b.sign(new_outer), 'historical-consumption-not-fresh')


CASES = {
    'distinct-owner-decisions':'test_policy_hold_retention_and_deletion_are_distinct',
    'actual-privacy-handling-authorization':'test_real_write_handling_authorization_execution',
    'exact-coverage-restore-fence':'test_complete_coverage_and_restore_fence',
    'all-twelve-copy-layers':'test_all_twelve_copy_layers_complete_once_each',
    'unknown-hold-retention':'test_unknown_hold_and_retention_cannot_authorize',
    'held-required-denied':'test_held_required_and_policy_denial',
    'partial-inventory-classification':'test_partial_inventory_and_missing_classification_unresolved',
    'metadata-digest-key-classification':'test_metadata_digest_and_key_need_own_current_classification',
    'sensitive-copy-retention':'test_sensitive_copy_retention_is_individually_covered',
    'physical-copy-coverage':'test_complete_requires_exact_physical_coverage',
    'physical-causal-fields':'test_physical_remaining_fields_match_policy_and_integrity',
    'backup-key-and-convergence':'test_backup_and_key_uncertainty_prevents_completion',
    'hold-deletion-race':'test_hold_delete_shared_cut_race',
    'policy-currentness':'test_policy_drift_invalidates_old_deletion',
    'classification-successor':'test_classification_successor_invalidates_deletion',
    'new-hold-invalidates-completion':'test_new_hold_invalidates_old_completion_and_restore',
    'replay-recovery':'test_replay_recovery_and_conflicting_payload',
    'bootstrap-bypass':'test_privacy_history_cannot_bootstrap_handling_bypass',
    'nested-atomic-publication':'test_late_publication_failure_is_atomic_across_actual_models',
    'nested-historical-action':'test_nested_historical_consumption_is_not_fresh_action',
}


def run_cases():
    v.need(v.common.read_json(v.ROOT / 'fixtures/cases.json') == {'cases': CASES}, 'fixture-index')
    suite = unittest.TestSuite(LifecycleTests(name) for name in CASES.values())
    result = unittest.TestResult(); suite.run(result)
    v.need(result.wasSuccessful(), 'fixture-failure: ' + str(result.errors + result.failures))
    return dict(scenarios=result.testsRun, fixture_conformant=True, **v.NO_GRANTS)
