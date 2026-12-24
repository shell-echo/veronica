"""Unit tests for Veronica Tenant Capability Entitlement & Application Profile contract and SQLite store."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from veronica.adapters.capability_policy_store import (
    CapabilityPolicyConflictError,
    SqliteCapabilityPolicyStore,
)
from veronica.capability_policy import (
    ApplicationCapabilityProfile,
    TenantCapabilityEntitlement,
    resolve_effective_capability_policy,
    validate_application_subset,
)


class TestCapabilityPolicyContract(unittest.TestCase):
    def test_unprovisioned_tenant_is_strict_default_deny(self) -> None:
        eff = resolve_effective_capability_policy('acme', None, enforced=True)
        self.assertTrue(eff.enforced)
        self.assertEqual(eff.entitlement_version, 0)
        self.assertFalse(eff.sandbox_enabled)
        self.assertEqual(eff.allowed_sandbox_profiles, ())
        self.assertEqual(eff.max_sandbox_connections, 0)
        self.assertEqual(eff.allowed_module_ids, ())
        self.assertEqual(eff.allowed_skill_packages, ())
        self.assertEqual(eff.allowed_ui_skills, ())
        self.assertEqual(eff.allowed_ui_extensions, ())
        self.assertFalse(eff.allow_tenant_custom_modules)
        self.assertFalse(eff.allows_sandbox_profile('exec'))
        self.assertFalse(eff.allows_module('echo_governed_module'))
        self.assertFalse(eff.allows_skill_package('any_skill'))

    def test_sandbox_disabled_clears_profiles_and_max_connections(self) -> None:
        ent = TenantCapabilityEntitlement.from_payload(
            'acme',
            {
                'sandbox_enabled': False,
                'allowed_sandbox_profiles': ['workspace', 'exec'],
                'max_sandbox_connections': 5,
            },
            version=1,
        )
        self.assertFalse(ent.sandbox_enabled)
        self.assertEqual(ent.allowed_sandbox_profiles, ())
        self.assertEqual(ent.max_sandbox_connections, 0)

    def test_application_subset_validation_rejects_widening(self) -> None:
        ent = TenantCapabilityEntitlement.from_payload(
            'acme',
            {
                'sandbox_enabled': True,
                'allowed_sandbox_profiles': ['workspace', 'exec'],
                'max_sandbox_connections': 2,
                'allowed_module_ids': ['mod_a'],
                'allowed_skill_packages': ['pkg_a'],
                'allowed_ui_skills': ['skill.template.brief'],
                'allowed_ui_extensions': ['builtin.governance'],
            },
            version=1,
        )
        # Valid subset passes
        ok_app = ApplicationCapabilityProfile.from_payload(
            'acme',
            'app-1',
            {
                'display_name': 'App One',
                'allowed_sandbox_profiles': ['exec'],
                'allowed_module_ids': ['mod_a'],
                'allowed_skill_packages': ['pkg_a'],
                'allowed_ui_skills': ['skill.template.brief'],
                'default_ui_skill_id': 'skill.template.brief',
                'allowed_ui_extensions': ['builtin.governance'],
            },
            version=1,
        )
        validate_application_subset(ent, ok_app)

        # Requesting unentitled profile fails
        bad_profile = ApplicationCapabilityProfile.from_payload(
            'acme',
            'app-2',
            {'display_name': 'App Two', 'allowed_sandbox_profiles': ['browser']},
            version=1,
        )
        with self.assertRaisesRegex(ValueError, 'application-exceeds-tenant-entitlement:allowed_sandbox_profiles'):
            validate_application_subset(ent, bad_profile)

        # Requesting unentitled module fails
        bad_mod = ApplicationCapabilityProfile.from_payload(
            'acme',
            'app-3',
            {'display_name': 'App Three', 'allowed_module_ids': ['mod_b']},
            version=1,
        )
        with self.assertRaisesRegex(ValueError, 'application-exceeds-tenant-entitlement:allowed_module_ids'):
            validate_application_subset(ent, bad_mod)

    def test_monotonic_narrowing_and_immediate_revocation_effect(self) -> None:
        # Platform later revokes `exec` and `mod_a` from tenant while app-1 still lists them
        revoked_ent = TenantCapabilityEntitlement.from_payload(
            'acme',
            {
                'sandbox_enabled': True,
                'allowed_sandbox_profiles': ['workspace'],
                'max_sandbox_connections': 1,
                'allowed_module_ids': [],
                'allowed_ui_skills': ['skill.template.brief'],
                'allowed_ui_extensions': ['builtin.governance'],
            },
            version=2,
        )
        stale_app = ApplicationCapabilityProfile.from_payload(
            'acme',
            'app-1',
            {
                'display_name': 'Dev App',
                'allowed_sandbox_profiles': ['workspace', 'exec'],
                'allowed_module_ids': ['mod_a'],
                'allowed_ui_skills': ['skill.template.brief', 'skill.template.deck'],
                'default_ui_skill_id': 'skill.template.deck',
                'allowed_ui_extensions': ['builtin.governance', 'plugin.starter-templates'],
            },
            version=1,
        )
        eff = resolve_effective_capability_policy('acme', revoked_ent, stale_app, enforced=True)
        self.assertTrue(eff.sandbox_enabled)
        self.assertEqual(eff.allowed_sandbox_profiles, ('veronica.sandbox.workspace@1.0.0/workspace-v1',))
        self.assertFalse(eff.allows_sandbox_profile('exec'))
        self.assertEqual(eff.allowed_module_ids, ())
        self.assertEqual(eff.allowed_ui_skills, ('skill.template.brief',))
        self.assertIsNone(eff.default_ui_skill_id)
        self.assertEqual(eff.allowed_ui_extensions, ('builtin.governance',))

    def test_disabled_application_fails_closed(self) -> None:
        ent = TenantCapabilityEntitlement.from_payload('acme', {'sandbox_enabled': True, 'allowed_sandbox_profiles': ['exec']}, version=1)
        disabled_app = ApplicationCapabilityProfile.from_payload('acme', 'app-off', {'display_name': 'Off'}, version=1, state='disabled')
        with self.assertRaisesRegex(PermissionError, 'application-profile-disabled:app-off'):
            resolve_effective_capability_policy('acme', ent, disabled_app, enforced=True)


class TestSqliteCapabilityPolicyStore(unittest.TestCase):
    def test_entitlement_cas_app_profiles_and_immutable_session_binding(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            store = SqliteCapabilityPolicyStore(Path(td) / 'capability_policy.sqlite')
            try:
                self.assertIsNone(store.get_tenant_entitlement('acme'))

                # CAS conflict when expected_version != 0 on initial create
                with self.assertRaises(CapabilityPolicyConflictError):
                    store.put_tenant_entitlement('acme', expected_version=1, payload={}, actor='plat-admin')

                ent1 = store.put_tenant_entitlement(
                    'acme',
                    expected_version=0,
                    payload={
                        'sandbox_enabled': True,
                        'allowed_sandbox_profiles': ['workspace', 'exec', 'files'],
                        'max_sandbox_connections': 3,
                        'allowed_module_ids': ['echo_governed_module', 'audit_summary_module'],
                        'allowed_ui_skills': ['skill.template.brief', 'skill.template.research'],
                        'allowed_ui_extensions': ['builtin.governance'],
                    },
                    actor='plat-admin',
                    reason='initial grant',
                )
                self.assertEqual(ent1.version, 1)

                # CAS conflict on stale version
                with self.assertRaises(CapabilityPolicyConflictError):
                    store.put_tenant_entitlement('acme', expected_version=0, payload={}, actor='plat-admin')

                # Creating app profile exceeding tenant entitlement is rejected atomically
                with self.assertRaisesRegex(ValueError, 'application-exceeds-tenant-entitlement'):
                    store.put_application_profile(
                        'acme',
                        'bad-app',
                        expected_version=0,
                        payload={'display_name': 'Bad', 'allowed_sandbox_profiles': ['browser']},
                        actor='alice',
                    )

                # Creating valid app profile succeeds
                app1 = store.put_application_profile(
                    'acme',
                    'dev-copilot',
                    expected_version=0,
                    payload={
                        'display_name': 'Dev Copilot',
                        'allowed_sandbox_profiles': ['workspace', 'exec'],
                        'allowed_module_ids': ['echo_governed_module'],
                        'allowed_ui_skills': ['skill.template.brief'],
                        'default_ui_skill_id': 'skill.template.brief',
                        'allowed_ui_extensions': ['builtin.governance'],
                    },
                    actor='alice',
                )
                self.assertEqual(app1.version, 1)
                self.assertEqual(app1.state, 'active')

                # Transition to disabled & back
                app2 = store.transition_application_profile(
                    'acme',
                    'dev-copilot',
                    expected_version=1,
                    target_state='disabled',
                    actor='alice',
                )
                self.assertEqual(app2.version, 2)
                self.assertEqual(app2.state, 'disabled')
                self.assertEqual(store.list_application_profiles('acme', active_only=True), [])
                self.assertEqual(len(store.list_application_profiles('acme', active_only=False)), 1)

                # Immutable session binding
                self.assertEqual(store.bind_session_application('acme', 'sess-1', 'dev-copilot'), 'dev-copilot')
                self.assertEqual(store.bind_session_application('acme', 'sess-1', 'dev-copilot'), 'dev-copilot')
                with self.assertRaises(CapabilityPolicyConflictError):
                    store.bind_session_application('acme', 'sess-1', 'other-app')
                self.assertEqual(store.get_session_application('acme', 'sess-1'), 'dev-copilot')
                # Transition with overlong reason (>256 chars) fails atomically without mutating DB (P1-07)
                with self.assertRaisesRegex(ValueError, 'capability-policy-text-too-long:reason'):
                    store.transition_application_profile(
                        'acme',
                        'dev-copilot',
                        expected_version=2,
                        target_state='active',
                        actor='alice',
                        reason='x' * 300,
                    )
                still_disabled = store.get_application_profile('acme', 'dev-copilot')
                assert still_disabled is not None
                self.assertEqual(still_disabled.version, 2)
                self.assertEqual(still_disabled.state, 'disabled')

                # Consistent snapshot read (P1-06)
                ent_snap, app_snap, aid_snap = store.get_session_policy_snapshot('acme', session_id='sess-1')
                self.assertEqual(aid_snap, 'dev-copilot')
                self.assertIsNotNone(ent_snap)
                self.assertIsNotNone(app_snap)
                self.assertEqual(app_snap.state, 'disabled')
            finally:
                store.close()


if __name__ == '__main__':
    unittest.main()
