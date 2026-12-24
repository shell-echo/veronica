"""Unit tests for Stage 0 neutral sandbox contract, DR-05/06/07 admission matrix, DR-11 output bounds, and HITL mapping."""

from __future__ import annotations

import unittest

from veronica.sandbox_contract import (
    SANDBOX_CAPABILITY_CATALOG,
    STAGE0_CANDIDATE_CONTRACT_GAPS,
    evaluate_sandbox_admission,
    normalize_bounded_exec_output,
    requires_hitl_approval,
    resolve_capability_ref,
    resolve_operation_mapping,
    truncate_utf8_bytes,
)


class SandboxContractTests(unittest.TestCase):
    def test_dr06_no_endpoint_fencing_always_forbids_business_execution(self) -> None:
        for tier in ('single_dispatch_attempt', 'reconcilable_exec', 'durable_dedup_exec'):
            ev = evaluate_sandbox_admission(
                guarantee_tier=tier,
                endpoint_fencing_proven=False,
                formal_admitted=True,
                tenant_explicit_grant=True,
                adapter_kind='neutral_http',
            )
            self.assertFalse(ev.business_execution_allowed, tier)
            self.assertEqual(ev.qualification_level, 'offline_evaluation_only', tier)

    def test_dr05_dr07_fenced_tiers_require_formal_admission_and_explicit_grant(self) -> None:
        for tier in ('single_dispatch_attempt', 'reconcilable_exec'):
            # Default closed without tenant explicit grant
            ev_closed = evaluate_sandbox_admission(
                guarantee_tier=tier,
                endpoint_fencing_proven=True,
                formal_admitted=True,
                tenant_explicit_grant=False,
            )
            self.assertFalse(ev_closed.business_execution_allowed, tier)
            self.assertEqual(ev_closed.reason, 'tenant-explicit-grant-required-for-restricted-tier')

            ev_open = evaluate_sandbox_admission(
                guarantee_tier=tier,
                endpoint_fencing_proven=True,
                formal_admitted=True,
                tenant_explicit_grant=True,
            )
            self.assertTrue(ev_open.business_execution_allowed, tier)
            self.assertEqual(ev_open.qualification_level, 'restricted_execution')

        ev_ha = evaluate_sandbox_admission(
            guarantee_tier='durable_dedup_exec',
            endpoint_fencing_proven=True,
            formal_admitted=True,
            tenant_explicit_grant=False,
        )
        self.assertTrue(ev_ha.business_execution_allowed)
        self.assertEqual(ev_ha.qualification_level, 'ha_production_candidate')

        # DR-03: legacy composable can never receive HA or governed business qualification
        ev_legacy = evaluate_sandbox_admission(
            guarantee_tier='durable_dedup_exec',
            endpoint_fencing_proven=True,
            formal_admitted=True,
            tenant_explicit_grant=True,
            adapter_kind='legacy_composable',
        )
        self.assertFalse(ev_legacy.business_execution_allowed)
        self.assertEqual(ev_legacy.qualification_level, 'offline_evaluation_only')

    def test_capability_refs_and_web_preview_default_closed(self) -> None:
        ref = resolve_capability_ref('exec')
        self.assertEqual(ref.canonical_ref, 'veronica.sandbox.exec@1.0.0/exec-v1')
        self.assertEqual(resolve_capability_ref(ref.canonical_ref), ref)

        wp = SANDBOX_CAPABILITY_CATALOG['web_preview']
        self.assertEqual(wp.classification, 'experimental')
        self.assertFalse(wp.default_enabled)

        with self.assertRaises(ValueError):
            resolve_capability_ref('unknown_vendor_slot')

    def test_dr11_bounded_utf8_output_and_strict_exit_code(self) -> None:
        # Missing / bool / non-int exit_code fails closed as outcome_unknown
        for bad in ({}, {'exit_code': None}, {'exit_code': False}, {'exit_code': '0'}, 'not-a-dict'):
            res = normalize_bounded_exec_output(bad)
            self.assertFalse(res['ok'])
            self.assertEqual(res['status'], 'outcome_unknown')
            self.assertIsNone(res['exit_code'])

        # Timed out with exit_code=0 must fail
        to_res = normalize_bounded_exec_output({'exit_code': 0, 'timed_out': True, 'stdout': 'partial'})
        self.assertFalse(to_res['ok'])
        self.assertEqual(to_res['status'], 'failed')

        # UTF-8 multibyte clipping preserves valid characters without UnicodeDecodeError
        text = '中文测试' * 100  # 1200 UTF-8 bytes
        clipped, nbytes, was_cut = truncate_utf8_bytes(text, 10)
        self.assertTrue(was_cut)
        self.assertEqual(clipped, '中文测')
        self.assertEqual(nbytes, 9)

        # Complete output requirement rejects truncated output when no shared blob store exists
        req_full = normalize_bounded_exec_output(
            {'exit_code': 0, 'stdout': 'a' * 5000, 'stderr': ''},
            max_inline_bytes=512,
            require_complete_output=True,
            has_shared_blob_store=False,
            result_ref='local-only-ref',
        )
        self.assertFalse(req_full['ok'])
        self.assertEqual(req_full['error'], 'sandbox-complete-output-unavailable')
        self.assertIsNone(req_full['result_ref'])
        self.assertTrue(req_full['truncated'])
        self.assertFalse(req_full['output_complete'])

    def test_hitl_mapping_survives_dynamic_operation_and_legacy_names(self) -> None:
        self.assertTrue(requires_hitl_approval('sandbox.exec'))
        self.assertTrue(requires_hitl_approval('sandbox_exec'))
        self.assertTrue(requires_hitl_approval('sandbox.files.write'))
        self.assertTrue(requires_hitl_approval('sandbox.web_preview.interact'))
        self.assertFalse(requires_hitl_approval('sandbox.files.read'))
        self.assertTrue(requires_hitl_approval('sandbox.files.read', additional_gated_names=['sandbox_read_file']))
        self.assertEqual(resolve_operation_mapping('sandbox_write_file').operation_id, 'sandbox.files.write')
        with self.assertRaises(ValueError):
            requires_hitl_approval('sandbox.unmapped.danger')

    def test_stage0_gap_registry_covers_r29_cleanup_and_provider_v1(self) -> None:
        names = [row['candidate'] for row in STAGE0_CANDIDATE_CONTRACT_GAPS]
        self.assertTrue(any('r29' == row['candidate_blueprint_rev'] for row in STAGE0_CANDIDATE_CONTRACT_GAPS))
        self.assertTrue(any('Provider API v1' in n for n in names))

    def test_utf8_exact_boundary_small_budget_and_reference_only_output(self) -> None:
        # P2-05: exact UTF-8 boundary must retain complete 3-byte char '你'
        self.assertEqual(truncate_utf8_bytes('你好', 3), ('你', 3, True))
        self.assertEqual(truncate_utf8_bytes('你好', 4), ('你', 3, True))
        self.assertEqual(truncate_utf8_bytes('你好', 2), ('', 0, True))
        # P2-05: small caller budget must be honored without widening to 256
        out_small = normalize_bounded_exec_output({'exit_code': 0, 'stdout': 'abcdefghij', 'stderr': ''}, max_inline_bytes=4)
        self.assertEqual(out_small['stdout'], 'abcd')
        self.assertTrue(out_small['truncated'])
        self.assertFalse(out_small['output_complete'])
        # P2-05: reference-only or completely omitted stdout/stderr keys must NOT claim complete empty output
        ref_only = normalize_bounded_exec_output({'exit_code': 0, 'stdout_reference': 'blob://abc'})
        self.assertTrue(ref_only['source_truncated'])
        self.assertFalse(ref_only['output_complete'])
        omitted = normalize_bounded_exec_output({'exit_code': 0})
        self.assertFalse(omitted['output_complete'])


if __name__ == '__main__':
    unittest.main()
