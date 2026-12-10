"""Dual-Python tests for r36 B00 foundation primitives (identity, lineage, surface, applicability, composition)."""

from __future__ import annotations

from dataclasses import replace
import unittest

from evidence_trust_r36.test_model import ref

from foundation_r36 import primitives as fp


class FoundationPrimitivesTest(unittest.TestCase):
    def setUp(self):
        self.bp_ref = ref(fp.BLUEPRINT_OWNER, 'veronica-blueprint-kernel-v1-r36')
        self.contract_ref = ref(fp.CONTRACT_OWNER, 'contract-rev-candidate-1')
        self.scope_ref = ref('Scope Authority', 'scope-app-1')
        self.lineage_a = fp.CanonicalLineage(
            business_application=ref(fp.LINEAGE_OWNER, 'biz-app-1'),
            client_application=ref(fp.LINEAGE_OWNER, 'client-app-1'),
            tenant=ref(fp.LINEAGE_OWNER, 'tenant-1'),
            principal=ref(fp.LINEAGE_OWNER, 'principal-1'),
        )
        self.lineage_b = fp.CanonicalLineage(
            business_application=ref(fp.LINEAGE_OWNER, 'biz-app-2'),
            client_application=ref(fp.LINEAGE_OWNER, 'client-app-2'),
            tenant=ref(fp.LINEAGE_OWNER, 'tenant-2'),
            principal=ref(fp.LINEAGE_OWNER, 'principal-2'),
        )

    def test_identity_scope_build_verify_and_tamper_rejection(self):
        entity = ref('BP01 Execution Authority', 'wo-100')
        scope = fp.build_identity_scope(
            authority_owner='BP01 Execution Authority',
            scope_ref=self.scope_ref,
            entity_kind='WorkOrder',
            entity_ref=entity,
        )
        self.assertTrue(fp.verify_identity_scope(scope))
        self.assertFalse(scope.fact_writer_created)
        self.assertFalse(scope.owner_authority_transferred)

        # Wildcard identity rejected
        with self.assertRaisesRegex(ValueError, 'foundation-identity-entity-ref'):
            fp.build_identity_scope(
                authority_owner='BP01 Execution Authority',
                scope_ref=self.scope_ref,
                entity_kind='WorkOrder',
                entity_ref=ref('BP01 Execution Authority', 'wo-*'),
            )

        # Cross-owner entity_ref rejected
        with self.assertRaisesRegex(ValueError, 'foundation-identity-entity-ref'):
            fp.build_identity_scope(
                authority_owner='BP01 Execution Authority',
                scope_ref=self.scope_ref,
                entity_kind='WorkOrder',
                entity_ref=ref('BP03 Authorization Authority', 'wo-100'),
            )

        # In-memory tamper keeping old digest rejected
        with self.assertRaisesRegex(ValueError, 'foundation-identity-digest'):
            fp.verify_identity_scope(replace(scope, entity_kind='AgentRun'))

    def test_lineage_consumer_binding_and_two_boundary_isolation(self):
        b1 = fp.build_consumer_binding(
            binding_identity='binding-client-1',
            lineage=self.lineage_a,
            surface_id='A01',
            surface_version='v1',
            contract_revision_ref=self.contract_ref,
            authorized_scope_ref=self.scope_ref,
            valid_from=10,
            expires_at=100,
        )
        b2 = fp.build_consumer_binding(
            binding_identity='binding-client-2',
            lineage=self.lineage_b,
            surface_id='A01',
            surface_version='v1',
            contract_revision_ref=self.contract_ref,
            authorized_scope_ref=self.scope_ref,
            valid_from=10,
            expires_at=100,
        )
        self.assertTrue(fp.verify_lineage_isolation(b1, b2))

        # Wildcard client rejected
        wild_lineage = replace(self.lineage_a, client_application=ref(fp.LINEAGE_OWNER, 'any'))
        with self.assertRaisesRegex(ValueError, 'foundation-lineage-ref'):
            fp.build_consumer_binding(
                binding_identity='binding-wild',
                lineage=wild_lineage,
                surface_id='A01',
                surface_version='v1',
                contract_revision_ref=self.contract_ref,
                authorized_scope_ref=self.scope_ref,
                valid_from=10,
                expires_at=100,
            )

        # Shared tenant violates two-boundary isolation
        shared_tenant = fp.build_consumer_binding(
            binding_identity='binding-shared-t',
            lineage=replace(self.lineage_b, tenant=self.lineage_a.tenant),
            surface_id='A01',
            surface_version='v1',
            contract_revision_ref=self.contract_ref,
            authorized_scope_ref=self.scope_ref,
            valid_from=10,
            expires_at=100,
        )
        with self.assertRaisesRegex(ValueError, 'foundation-isolation-shared-tenant'):
            fp.verify_lineage_isolation(b1, shared_tenant)

        # Tampered binding rejected
        with self.assertRaisesRegex(ValueError, 'foundation-binding-digest'):
            fp.verify_consumer_binding(replace(b1, surface_id='A02'))

    def test_surface_declaration_r36_c1_rules(self):
        # Valid A02 stable surface with 90-day window
        s_a02 = fp.build_surface_declaration(
            surface_id='A02',
            classification='application_facing_stable',
            surface_version='v1',
            deprecation_window_days=90,
            require_all_consumers_migrated=True,
        )
        self.assertTrue(fp.validate_surface_declaration(s_a02))
        self.assertFalse(s_a02.contract_issued)
        self.assertFalse(s_a02.gate_passed)

        # Zero-target public_extension_stable allowed
        s_pub_zero = fp.build_surface_declaration(
            surface_id='public-ext-baseline',
            classification='public_extension_stable',
            surface_version='v0',
            public_extension_targets=(),
        )
        self.assertTrue(fp.validate_surface_declaration(s_pub_zero))

        # Non-zero public_extension_stable rejected
        with self.assertRaisesRegex(ValueError, 'foundation-surface-nonzero-public-extension'):
            fp.build_surface_declaration(
                surface_id='public-ext-bad',
                classification='public_extension_stable',
                surface_version='v1',
                public_extension_targets=('port-1',),
            )

        # Experimental & adapter_private rejected as normative surfaces
        with self.assertRaisesRegex(ValueError, 'foundation-surface-experimental-not-selected'):
            fp.build_surface_declaration(
                surface_id='exp-1', classification='experimental', surface_version='v1',
            )
        with self.assertRaisesRegex(ValueError, 'foundation-surface-adapter-private-not-normative'):
            fp.build_surface_declaration(
                surface_id='priv-1', classification='adapter_private', surface_version='v1',
            )

        # Deprecation window < 90 or bool rejected
        with self.assertRaisesRegex(ValueError, 'foundation-surface-deprecation-window'):
            fp.build_surface_declaration(
                surface_id='A02',
                classification='application_facing_stable',
                surface_version='v1',
                deprecation_window_days=89,
            )
        with self.assertRaisesRegex(ValueError, 'foundation-surface-deprecation-window'):
            fp.build_surface_declaration(
                surface_id='A02',
                classification='application_facing_stable',
                surface_version='v1',
                deprecation_window_days=True,
            )

    def test_applicability_three_state_evaluation(self):
        s_a06 = fp.build_surface_declaration(
            surface_id='A06',
            classification='application_facing_stable',
            surface_version='v1',
        )
        env = fp.build_applicability_envelope(
            blueprint_revision_ref=self.bp_ref,
            contract_revision_ref=self.contract_ref,
            surface=s_a06,
            required_owner='BP03R2 Data Handling Authority',
            valid_from=10,
            expires_at=100,
        )
        binding = fp.build_consumer_binding(
            binding_identity='binding-a06-1',
            lineage=self.lineage_a,
            surface_id='A06',
            surface_version='v1',
            contract_revision_ref=self.contract_ref,
            authorized_scope_ref=self.scope_ref,
            valid_from=15,
            expires_at=80,
        )

        # Missing binding -> explicit unresolved
        r_unres = fp.evaluate_applicability(env, binding=None, now=20)
        self.assertEqual(r_unres.state, 'unresolved')

        # Active binding inside both windows -> applicable
        r_ok = fp.evaluate_applicability(env, binding=binding, now=20)
        self.assertEqual(r_ok.state, 'applicable')

        # Expired binding -> not_applicable
        r_exp = fp.evaluate_applicability(env, binding=binding, now=85)
        self.assertEqual(r_exp.state, 'not_applicable')
        self.assertEqual(r_exp.reason, 'binding-window-inactive')

        # Bool now rejected
        with self.assertRaisesRegex(ValueError, 'foundation-app-now'):
            fp.evaluate_applicability(env, binding=binding, now=True)

    def test_cross_owner_boundary_composition_and_tamper_checks(self):
        payload = ref('BP03R2 Data Handling Authority', 'dh-dec-1')
        proof = ref('BP05 Evidence Trust Authority', 'proof-frame-1')
        pkt = fp.compose_boundary_packet(
            packet_identity='pkt-b13-to-b18-1',
            source_owner='BP03R2 Data Handling Authority',
            target_owner='BP01 Execution Authority',
            surface_id='A08',
            lineage=self.lineage_a,
            payload_ref=payload,
            proof_refs=(proof,),
        )
        self.assertTrue(fp.verify_boundary_packet(pkt, expected_target_owner='BP01 Execution Authority'))
        self.assertFalse(pkt.fact_writer_created)
        self.assertFalse(pkt.owner_authority_transferred)
        self.assertFalse(pkt.adapter_private_promoted)

        # Same owner rejected
        with self.assertRaisesRegex(ValueError, 'foundation-compose-same-owner'):
            fp.compose_boundary_packet(
                packet_identity='pkt-same',
                source_owner='BP01 Execution Authority',
                target_owner='BP01 Execution Authority',
                surface_id='A02',
                lineage=self.lineage_a,
                payload_ref=ref('BP01 Execution Authority', 'wo-1'),
                proof_refs=(proof,),
            )

        # Adapter private owner rejected
        with self.assertRaisesRegex(ValueError, 'foundation-compose-adapter-private'):
            fp.compose_boundary_packet(
                packet_identity='pkt-priv',
                source_owner='adapter_private_runtime',
                target_owner='BP01 Execution Authority',
                surface_id='A02',
                lineage=self.lineage_a,
                payload_ref=ref('adapter_private_runtime', 'sess-1'),
                proof_refs=(proof,),
            )

        # Tampered packet digest rejected
        with self.assertRaisesRegex(ValueError, 'foundation-compose-digest'):
            fp.verify_boundary_packet(replace(pkt, surface_id='A02'))

    def test_review_regressions_p2_p3_fail_closed(self):
        # P2-1: Non-application_facing_stable cannot squat A01-A08 and evaluate_applicability rejects non-stable
        with self.assertRaisesRegex(ValueError, 'foundation-surface-reserved-a-surface'):
            fp.build_surface_declaration(
                surface_id='A01',
                classification='internal_governed',
                surface_version='v1',
            )
        internal_surf = fp.build_surface_declaration(
            surface_id='internal-b04-exec',
            classification='internal_governed',
            surface_version='v1',
        )
        internal_env = fp.build_applicability_envelope(
            blueprint_revision_ref=self.bp_ref,
            contract_revision_ref=self.contract_ref,
            surface=internal_surf,
            required_owner='BP01 Execution Authority',
            valid_from=10,
            expires_at=100,
        )
        binding_a01 = fp.build_consumer_binding(
            binding_identity='binding-p2-1',
            lineage=self.lineage_a,
            surface_id='A01',
            surface_version='v1',
            contract_revision_ref=self.contract_ref,
            authorized_scope_ref=self.scope_ref,
            valid_from=10,
            expires_at=100,
        )
        res_non_stable = fp.evaluate_applicability(internal_env, binding=binding_a01, now=20)
        self.assertEqual(res_non_stable.state, 'not_applicable')
        self.assertEqual(res_non_stable.reason, 'surface-not-application-facing-stable')

        # P2-2: Same client/tenant/principal identity with bumped revision cannot bypass isolation
        lineage_same_id_rev2 = fp.CanonicalLineage(
            business_application=ref(fp.LINEAGE_OWNER, 'biz-app-1', '2'),
            client_application=ref(fp.LINEAGE_OWNER, 'client-app-1', '2'),
            tenant=ref(fp.LINEAGE_OWNER, 'tenant-1', '2'),
            principal=ref(fp.LINEAGE_OWNER, 'principal-1', '2'),
        )
        binding_rev2 = fp.build_consumer_binding(
            binding_identity='binding-p2-2',
            lineage=lineage_same_id_rev2,
            surface_id='A01',
            surface_version='v1',
            contract_revision_ref=self.contract_ref,
            authorized_scope_ref=self.scope_ref,
            valid_from=10,
            expires_at=100,
        )
        with self.assertRaisesRegex(ValueError, 'foundation-isolation-shared-client'):
            fp.verify_lineage_isolation(binding_a01, binding_rev2)

        # P2-3: Wildcard owner Ref and adapter_private proof_refs rejected
        wild_owner_ref = ref('*', 'scope-wild')
        with self.assertRaisesRegex(ValueError, 'foundation-identity-scope-ref'):
            fp.build_identity_scope(
                authority_owner='BP01 Execution Authority',
                scope_ref=wild_owner_ref,
                entity_kind='WorkOrder',
                entity_ref=ref('BP01 Execution Authority', 'wo-p2-3'),
            )
        with self.assertRaisesRegex(ValueError, 'foundation-identity-owner'):
            fp.build_identity_scope(
                authority_owner='adapter_private_runtime',
                scope_ref=self.scope_ref,
                entity_kind='Session',
                entity_ref=ref('adapter_private_runtime', 'sess-1'),
            )
        priv_proof = ref('adapter_private_runtime', 'handle-1')
        with self.assertRaisesRegex(ValueError, 'foundation-compose-adapter-private'):
            fp.compose_boundary_packet(
                packet_identity='pkt-p2-3',
                source_owner='BP03R2 Data Handling Authority',
                target_owner='BP01 Execution Authority',
                surface_id='A08',
                lineage=self.lineage_a,
                payload_ref=ref('BP03R2 Data Handling Authority', 'dh-p2-3'),
                proof_refs=(priv_proof,),
            )

        # P2-4: public_extension_stable enforces strict int/bool on deprecation_window_days and migration flag
        with self.assertRaisesRegex(ValueError, 'foundation-surface-public-extension-policy'):
            fp.build_surface_declaration(
                surface_id='public-ext-0',
                classification='public_extension_stable',
                surface_version='v0',
                deprecation_window_days=True,
                require_all_consumers_migrated='not-a-bool',
                public_extension_targets=(),
            )

        # P3-1 & P3-2: Non-str expected_target_owner and >128-char owner rejected
        valid_pkt = fp.compose_boundary_packet(
            packet_identity='pkt-p3-1',
            source_owner='BP03R2 Data Handling Authority',
            target_owner='BP01 Execution Authority',
            surface_id='A08',
            lineage=self.lineage_a,
            payload_ref=ref('BP03R2 Data Handling Authority', 'dh-p3-1'),
            proof_refs=(ref('BP05 Evidence Trust Authority', 'proof-p3-1'),),
        )
        with self.assertRaisesRegex(ValueError, 'foundation-compose-target-mismatch'):
            fp.verify_boundary_packet(valid_pkt, expected_target_owner=123)
        self.assertFalse(fp._owner_label('A' * 129))


if __name__ == '__main__':
    unittest.main()
