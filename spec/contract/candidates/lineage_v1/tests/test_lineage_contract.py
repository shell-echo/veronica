"""CT02 invariant, metamorphic, byte-vector and failure-boundary tests."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate_lineage as v

CHECKS = ROOT.parents[3] / 'plans/contract_foundation/.checks'


class LineageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schemas = v.Schemas()
        cls.data = v.common.read_json(ROOT / 'fixtures/actors.json')['context']
        cls.snapshot = v.Snapshot(cls.data, cls.schemas)
        cases = v.common.read_json(ROOT / 'fixtures/actors.json')['cases']
        cls.actors = {c['id']: c['input'] for c in cases if c['id'].startswith('actor-')}
        cls.principal = cls.actors['actor-principal']
        cls.service = cls.actors['actor-client-service']
        cls.veronica = cls.actors['actor-veronica-service']

    def rejected(self, layer, code, fn, *args):
        with self.assertRaises(v.Rejection) as error:
            fn(*args)
        self.assertEqual((error.exception.layer, error.exception.code), (layer, code))

    def identity(self, kind, local):
        return ['ct02.fixture.' + kind, 'fixture.owner', local]

    def scope(self, kind, n=1):
        full = {'business_application': self.identity('business_application', 'b1' if n < 3 else 'b2'),
                'client_application': self.identity('client_application', 'c' + str(n)),
                'tenant': self.identity('tenant', 't' + str(n)),
                'principal': self.identity('principal', 'p' + str(n))}
        return {'kind': kind, **{f: full[f] for f in v.SCOPE_FIELDS[kind]}}

    def changed(self, mutate):
        data = copy.deepcopy(self.data)
        mutate(data)
        return data

    def test_all_cases_offline(self):
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')):
            result = v.run_fixtures()
        self.assertEqual(result['total'], 57)
        self.assertFalse(result['operation_authorized'])
        self.assertFalse(result['platform_gate'])

    def test_all_scope_contraction_directions(self):
        kinds = list(v.SCOPE_FIELDS)
        for i, parent in enumerate(kinds):
            for j, child in enumerate(kinds):
                with self.subTest(parent=parent, child=child):
                    if i <= j:
                        self.assertEqual(self.snapshot.contraction(self.scope(parent), self.scope(child)), 'snapshot-scope-compatible')
                    else:
                        self.rejected('semantic', 'scope-widening', self.snapshot.contraction, self.scope(parent), self.scope(child))

    def test_scope_branches_require_exact_depth(self):
        for kind, fields in v.SCOPE_FIELDS.items():
            for field in fields:
                data = self.scope(kind)
                del data[field]
                self.rejected('shape', 'schema', self.snapshot.scope, data)
            data = self.scope(kind)
            data['unexpected'] = True
            self.rejected('shape', 'schema', self.snapshot.scope, data)

    def test_cross_lineage_scopes(self):
        for kind in ['client_application', 'tenant', 'principal']:
            for other in [2, 3]:
                self.rejected('semantic', 'cross-lineage', self.snapshot.contraction, self.scope(kind), self.scope(kind, other))
        sibling = self.scope('principal')
        sibling['principal'] = self.identity('principal', 'p1-sibling')
        self.rejected('semantic', 'cross-lineage', self.snapshot.contraction, self.scope('principal'), sibling)

    def test_business_parent_mismatch(self):
        scope = self.scope('client_application')
        scope['business_application'] = self.identity('business_application', 'b2')
        self.rejected('semantic', 'cross-lineage', self.snapshot.scope, scope)

    def test_parent_order_is_not_authority(self):
        data = self.changed(lambda d: d['nodes'].reverse())
        snapshot = v.Snapshot(data, self.schemas)
        self.assertEqual(snapshot.scope(self.scope('principal')), 'snapshot-scope-valid')
        self.assertEqual(snapshot.actor(self.principal), 'snapshot-actor-valid')
        self.assertEqual(self.snapshot.preserved_by(snapshot), 'snapshot-existing-bindings-preserved')

    def test_context_and_resolver_detach_inputs(self):
        data = copy.deepcopy(self.data)
        snapshot = v.Snapshot(data, self.schemas)
        data['nodes'].clear()
        data['namespace_owners']['principal'].append('intruder')
        data['authenticated_actors'].clear()
        record = snapshot.resolve(self.identity('tenant', 't1'), 'tenant')
        record['parent'] = self.identity('client_application', 'c2')
        self.assertEqual(snapshot.actor(self.principal), 'snapshot-actor-valid')
        altered = {**self.principal, 'principal': ['ct02.fixture.principal', 'intruder', 'p1']}
        self.rejected('semantic', 'unknown-owner', snapshot.actor, altered)

    def test_ordinary_identity_case_whitespace_and_separators_remain_distinct(self):
        data = copy.deepcopy(self.data)
        for label in ['P', 'p', ' p ', 'a:b', 'a/b']:
            data['nodes'].append({'kind': 'principal', 'identity': self.identity('principal', label), 'parent': self.identity('tenant', 't1')})
        snapshot = v.Snapshot(data, self.schemas)
        for label in ['P', 'p', ' p ', 'a:b', 'a/b']:
            self.assertEqual(snapshot.scope({**self.scope('principal'), 'principal': self.identity('principal', label)}), 'snapshot-scope-valid')

    def test_equal_external_person_does_not_merge_two_products(self):
        # External equality is deliberately outside the typed context/resolver.
        external_projection = {'p1': 'same-external-person', 'p2': 'same-external-person'}
        self.assertEqual(external_projection['p1'], external_projection['p2'])
        self.assertNotEqual(self.identity('principal', 'p1'), self.identity('principal', 'p2'))
        self.rejected('semantic', 'cross-lineage', self.snapshot.scope,
                      {**self.scope('principal'), 'principal': self.identity('principal', 'p2')})

    def test_owner_and_unicode_not_repaired(self):
        data = self.changed(lambda d: d['namespace_owners']['tenant'].__setitem__(0, 'e\u0301'))
        self.rejected('canonical', 'nfc', v.Snapshot, data, self.schemas)
        data = self.changed(lambda d: d['nodes'][0]['identity'].__setitem__(2, '\ud800'))
        self.rejected('parse', 'unicode', v.Snapshot, data, self.schemas)

    def test_missing_and_wrong_typed_parent(self):
        data = self.changed(lambda d: d['nodes'][5].__setitem__('parent', self.identity('client_application', 'unknown')))
        self.rejected('semantic', 'unresolved-identity', v.Snapshot, data, self.schemas)
        data = self.changed(lambda d: d['nodes'][5].__setitem__('parent', self.identity('tenant', 't2')))
        self.rejected('shape', 'schema', v.Snapshot, data, self.schemas)

    def test_duplicate_active_and_retired_claims(self):
        data = self.changed(lambda d: d['nodes'].append(copy.deepcopy(d['nodes'][0])))
        self.rejected('semantic', 'duplicate-identity', v.Snapshot, data, self.schemas)
        data = self.changed(lambda d: d['retired'].append(copy.deepcopy(d['retired'][0])))
        self.rejected('semantic', 'duplicate-identity', v.Snapshot, data, self.schemas)
        data = self.changed(lambda d: d['retired'].append({'kind': 'principal', 'identity': self.identity('principal', 'p1')}))
        self.rejected('semantic', 'identity-reuse', v.Snapshot, data, self.schemas)

    def test_authentication_is_separate_and_role_bound(self):
        data = self.changed(lambda d: d['authenticated_actors'].clear())
        snapshot = v.Snapshot(data, self.schemas)
        for actor in [self.principal, self.service, self.veronica]:
            self.rejected('semantic', 'authentication-unresolved', snapshot.actor, actor)
        data = self.changed(lambda d: d['authenticated_actors'][0].__setitem__('kind', 'client_application_service_principal'))
        self.rejected('shape', 'schema', v.Snapshot, data, self.schemas)

    def test_duplicate_or_unresolved_authentication_fails(self):
        data = self.changed(lambda d: d['authenticated_actors'].append(copy.deepcopy(d['authenticated_actors'][0])))
        self.rejected('semantic', 'duplicate-authentication', v.Snapshot, data, self.schemas)
        data = self.changed(lambda d: d['authenticated_actors'][0].__setitem__('identity', self.identity('principal', 'unknown')))
        self.rejected('semantic', 'unresolved-identity', v.Snapshot, data, self.schemas)

    def test_client_service_cannot_invent_tenant_or_principal(self):
        for kind, n in [('tenant', 't1'), ('principal', 'p1')]:
            self.rejected('shape', 'schema', self.snapshot.actor, {**self.service, kind: self.identity(kind, n)})
        forged = {**self.service, 'client_application': self.identity('client_application', 'c2')}
        self.rejected('semantic', 'cross-lineage', self.snapshot.actor, forged)

    def test_actor_branches_no_unknown_or_missing_fields(self):
        for actor in [self.principal, self.service, self.veronica]:
            for key in actor:
                data = copy.deepcopy(actor)
                del data[key]
                self.rejected('shape', 'schema', self.snapshot.actor, data)
            self.rejected('shape', 'schema', self.snapshot.actor, {**actor, 'kind': 'external_login'})

    def test_governed_actor_requires_explicit_binding_and_scope(self):
        data = self.changed(lambda d: d['governed_services'].clear())
        data['authenticated_actors'] = [a for a in data['authenticated_actors'] if a['kind'] != 'veronica_service_actor']
        snapshot = v.Snapshot(data, self.schemas)
        self.rejected('semantic', 'ungoverned-actor', snapshot.actor, self.veronica)
        self.rejected('semantic', 'scope-widening', self.snapshot.actor, {**self.veronica, 'scope': self.scope('platform')})
        self.rejected('semantic', 'cross-lineage', self.snapshot.actor, {**self.veronica, 'scope': self.scope('principal', 2)})

    def test_platform_governance_explicit_not_default(self):
        actor = {'kind': 'veronica_service_actor', 'service_actor': self.identity('veronica_service_actor', 'v-global'), 'scope': self.scope('tenant', 3)}
        self.assertEqual(self.snapshot.actor(actor), 'snapshot-actor-valid')
        self.rejected('shape', 'schema', self.snapshot.actor, {k: value for k, value in actor.items() if k != 'scope'})

    def test_identity_scope_and_safety_never_authorize(self):
        for actor, scope in [(self.principal, self.scope('principal')), (self.service, self.scope('tenant')), (self.veronica, self.scope('tenant'))]:
            self.rejected('semantic', 'authorization-required', self.snapshot.without_authorization, {'actor': actor, 'target_scope': scope})
        self.rejected('shape', 'schema', self.snapshot.without_authorization,
                      {'actor': self.veronica, 'target_scope': self.scope('tenant'), 'authorized': True})

    def test_cross_tenant_probe_rejected_before_authorization(self):
        self.rejected('semantic', 'cross-lineage', self.snapshot.without_authorization,
                      {'actor': self.principal, 'target_scope': self.scope('tenant', 2)})

    def test_same_identity_cannot_reparent_in_preservation_check(self):
        data = self.changed(lambda d: d['nodes'][8].__setitem__('parent', self.identity('tenant', 't2')))
        successor = v.Snapshot(data, self.schemas)
        self.rejected('semantic', 'binding-changed', self.snapshot.preserved_by, successor)
        data = self.changed(lambda d: d['nodes'][2].__setitem__('parent', self.identity('business_application', 'b2')))
        data['governed_services'] = []
        data['authenticated_actors'] = []
        successor = v.Snapshot(data, self.schemas)
        self.rejected('semantic', 'binding-changed', self.snapshot.preserved_by, successor)

    def test_missing_live_identity_is_unresolved_not_deletion_policy(self):
        data = self.changed(lambda d: d['nodes'].pop(11))  # unauthenticated sibling principal
        self.rejected('semantic', 'continuity-unresolved', self.snapshot.preserved_by, v.Snapshot(data, self.schemas))

    def test_retired_identity_cannot_be_forgotten_or_reused(self):
        data = self.changed(lambda d: d['retired'].clear())
        self.rejected('semantic', 'continuity-unresolved', self.snapshot.preserved_by, v.Snapshot(data, self.schemas))
        data['nodes'].append({'kind': 'principal', 'identity': self.identity('principal', 'retired'), 'parent': self.identity('tenant', 't1')})
        self.rejected('semantic', 'identity-reuse', self.snapshot.preserved_by, v.Snapshot(data, self.schemas))

    def test_preservation_does_not_preserve_old_authentication(self):
        data = self.changed(lambda d: d['authenticated_actors'].clear())
        successor = v.Snapshot(data, self.schemas)
        self.assertEqual(self.snapshot.preserved_by(successor), 'snapshot-existing-bindings-preserved')
        self.rejected('semantic', 'authentication-unresolved', successor.actor, self.principal)

    def test_canonical_scope_known_bytes(self):
        expected = b'{"kind":"platform"}'
        self.assertEqual(v.evaluate({'check': 'scope.encode', 'input': {'kind': 'platform'}}, self.snapshot, self.schemas), expected.hex())
        self.assertEqual(v.common.encode_identity(['s', 'o', 'é']), bytes.fromhex('836173616f62c3a9'))

    def test_parse_no_duplicate_keys_unicode_or_resource_bypass(self):
        self.rejected('parse', 'duplicate-key', v.common.parse_json, b'{"kind":"platform","kind":"tenant"}')
        self.rejected('resource', 'size', v.common.parse_json, b' ' * 65537)
        cyclic = []
        cyclic.append(cyclic)
        self.rejected('resource', 'depth', self.schemas.check, 'context', cyclic)

    def test_no_online_or_unknown_schema_checker(self):
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')):
            for uri in ['https://example.org/schema', 'file:///etc/passwd']:
                self.rejected('shape', 'schema-reference', v.Schemas.check_refs, {'$ref': uri})
            self.rejected('shape', 'unknown-check', v.Schemas.check_refs, {'format': 'guess'})
            self.rejected('shape', 'unknown-check', self.schemas.check, 'unknown', {})
            self.rejected('shape', 'unknown-check', v.evaluate, {'check': 'exec', 'input': 'x'}, self.snapshot, self.schemas)

    def test_fixture_closure_and_case_identity(self):
        CHECKS.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='ct02-fixtures-', dir=CHECKS) as temp:
            root = Path(temp)
            for name in ['schemas', 'fixtures']:
                shutil.copytree(ROOT / name, root / name)
            path = root / 'fixtures/actors.json'
            data = json.loads(path.read_text())
            data['cases'][0]['id'] = 'scope-platform'
            path.write_text(json.dumps(data))
            self.rejected('semantic', 'duplicate-fixture', v.run_fixtures, root)
            (root / 'fixtures/unexpected.json').write_text('{}')
            self.rejected('shape', 'fixture-closure', v.run_fixtures, root)

    def test_source_hash_binding_and_environment_drift(self):
        CHECKS.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='ct02-pin-', dir=CHECKS) as temp:
            path = Path(temp) / 'helper.py'
            path.write_bytes(b'fixture')
            self.assertEqual(v.verified_bytes(path, hashlib.sha256(b'fixture').hexdigest()), b'fixture')
            with self.assertRaises(RuntimeError):
                v.verified_bytes(path, '0' * 64)
        lock = json.loads(v.DEPENDENCIES['toolchain'])
        lock['runtime']['version'] = '0.0.0'
        with self.assertRaises(RuntimeError):
            v.check_environment(lock)


if __name__ == '__main__':
    unittest.main()
