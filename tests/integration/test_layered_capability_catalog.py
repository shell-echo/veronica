"""Integration & adversarial security tests for Layered Capability Catalog & Hot-Update (Phase 1)."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from veronica.adapters.capability_catalog_store import CapabilityCatalogConflictError
from veronica.adapters.http_boundary import HttpAdapterRequest, MultiTenantAsgiAdapter
from veronica.adapters.llm_provider_boundary import DeterministicStubLlmAdapter, LlmCompletionRequest
from veronica.adapters.rbac_boundary import StaticPlatformAdminPolicy, StaticTenantRbacPolicy
from veronica.adapters.signature_boundary import HmacSignatureAdapter
from veronica.multi_process_topology import InterserviceAuthVerifier, sign_interservice_headers
from veronica.tenant_runtime import ControlPlaneNotFoundError, MultiTenantPlatformRuntime


class _RecordingLlmProvider(DeterministicStubLlmAdapter):
    """Deterministic stub LLM provider recording the exact server-assembled user prompt."""

    def __init__(self) -> None:
        super().__init__()
        self.last_prompt: str = ''

    def complete(self, request: LlmCompletionRequest):
        if request.messages:
            self.last_prompt = str(request.messages[-1].content or '')
        return super().complete(request)


def _contract_skill_spec(methodology: str = 'Check liability cap and IP ownership.') -> dict:
    return {
        'display_name': {'en': 'Contract Review', 'zh-CN': '合同审查'},
        'description': {'en': 'Legal contract review workflow', 'zh-CN': '法务合同审查工作流'},
        'category': 'governance',
        'slash_command': '/contract',
        'methodology': methodology,
        'output_hint': 'Provide structured risk table.',
        'intent_keywords': ['contract', 'nda'],
        'starter_prompts': [{'en': 'Review NDA', 'zh-CN': '审查保密协议'}],
        'intake_questions': [
            {
                'id': 'risk_level',
                'label': {'en': 'Strictness', 'zh-CN': '审查严格度'},
                'multi_select': False,
                'options': [
                    {'value': 'standard', 'label': {'en': 'Standard', 'zh-CN': '标准'}},
                    {'value': 'strict', 'label': {'en': 'Strict', 'zh-CN': '严格'}},
                ],
            },
        ],
        'required_tools': [],
        'recommended_tools': [],
    }


def _checklist_ext_spec() -> dict:
    return {
        'extension_mode': 'declarative',
        'display_name': {'en': 'Legal Checklist', 'zh-CN': '法务清单'},
        'description': {'en': 'Inspector checklist for legal reviews', 'zh-CN': '法务核查侧边栏'},
        'surface': 'inspector_panel',
        'placement': 'primary',
        'target_tool_names': [],
        'match_skill_categories': ['governance'],
        'view_spec': {
            'title': {'en': 'Legal Review Checklist', 'zh-CN': '法务核查清单'},
            'accent': 'indigo',
            'blocks': [
                {
                    'type': 'checklist',
                    'title': {'en': 'Key Clauses', 'zh-CN': '核心条款'},
                    'items': [{'en': 'Liability cap', 'zh-CN': '赔偿上限'}],
                },
            ],
        },
    }


class TestLayeredCapabilityCatalogIntegration(unittest.TestCase):
    def _make_runtime(self, tmpdir: str) -> tuple[MultiTenantPlatformRuntime, _RecordingLlmProvider]:
        llm = _RecordingLlmProvider()
        rbac = StaticTenantRbacPolicy({
            'tenant-a': {
                'admin-a': ['tenant_admin'],
                'op-a': ['agent_operator'],
            },
            'tenant-b': {
                'admin-b': ['tenant_admin'],
                'op-b': ['agent_operator'],
            },
        })
        plat = StaticPlatformAdminPolicy({'root': ['platform_admin']})
        rt = MultiTenantPlatformRuntime(
            data_dir=Path(tmpdir) / 'data',
            llm_provider=llm,
            rbac_policy=rbac,
            platform_admin_policy=plat,
            enforce_capability_entitlements=True,
        )
        # Create agent grant for tenant-a so sessions can execute turns
        rt.issue_agent_grant(
            'tenant-a', 'admin-a', 'tenant-a',
            {
                'grant_id': 'g-op-a',
                'principal_id': 'op-a',
                'allowed_models': ['stub-model'],
                'max_tokens_per_call': 512,
                'budget_token_limit': 100000,
            },
        )
        return rt, llm

    def test_end_to_end_hot_update_isolation_and_live_revocation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rt, llm = self._make_runtime(tmp)
            try:
                # 1. Default-deny before platform enables custom skills
                with self.assertRaisesRegex(PermissionError, 'tenant-custom-skills-disabled'):
                    rt.save_tenant_capability_draft(
                        'tenant-a', 'admin-a', 'tenant-a', 'skill', 'contract-review',
                        {'expected_generation': 0, 'spec': _contract_skill_spec()},
                    )

                # 2. Platform enables tenant custom skills & extensions for tenant-a (NOT sandbox!)
                rt.platform_put_tenant_capability_entitlement(
                    'root', 'tenant-a',
                    {
                        'expected_version': 0,
                        'entitlement': {
                            'sandbox_enabled': False,
                            'allow_tenant_custom_skills': True,
                            'max_tenant_custom_skills': 5,
                            'allow_tenant_custom_extensions': True,
                            'max_tenant_custom_extensions': 5,
                        },
                        'reason': 'enable tenant declarative catalog',
                    },
                )

                # 3. RBAC enforcement: agent_operator cannot author/publish
                with self.assertRaisesRegex(PermissionError, 'rbac-permission-denied:capability:manage'):
                    rt.save_tenant_capability_draft(
                        'tenant-a', 'op-a', 'tenant-a', 'skill', 'contract-review',
                        {'expected_generation': 0, 'spec': _contract_skill_spec()},
                    )

                # 4. Tenant admin authors draft rev-1, publishes skill + declarative extension
                d1 = rt.save_tenant_capability_draft(
                    'tenant-a', 'admin-a', 'tenant-a', 'skill', 'contract-review',
                    {'expected_generation': 0, 'spec': _contract_skill_spec('V1_METHODOLOGY'), 'change_note': 'init'},
                )
                rev1_id = d1['revision']['revision_id']
                rev1_digest = d1['revision']['digest']
                rt.publish_tenant_capability_revision(
                    'tenant-a', 'admin-a', 'tenant-a', 'skill', 'contract-review',
                    {'expected_generation': 1, 'revision_id': rev1_id, 'reason': 'publish v1'},
                )

                e1 = rt.save_tenant_capability_draft(
                    'tenant-a', 'admin-a', 'tenant-a', 'extension', 'legal-checklist',
                    {'expected_generation': 0, 'spec': _checklist_ext_spec(), 'change_note': 'init ext'},
                )
                rt.publish_tenant_capability_revision(
                    'tenant-a', 'admin-a', 'tenant-a', 'extension', 'legal-checklist',
                    {'expected_generation': 1, 'revision_id': e1['revision']['revision_id'], 'reason': 'publish ext'},
                )

                # 5. Assign ONLY to legal-app, NOT sales-app
                rt.upsert_tenant_application(
                    'tenant-a', 'admin-a', 'tenant-a',
                    {
                        'app_id': 'legal-app',
                        'expected_version': 0,
                        'display_name': 'Legal Assistant',
                        'allowed_tenant_skills': ['contract-review'],
                        'default_tenant_skill_id': 'contract-review',
                        'allowed_tenant_extensions': ['legal-checklist'],
                    },
                )
                rt.upsert_tenant_application(
                    'tenant-a', 'admin-a', 'tenant-a',
                    {
                        'app_id': 'sales-app',
                        'expected_version': 0,
                        'display_name': 'Sales Assistant',
                    },
                )

                # Verify catalog projection per app
                legal_cat = rt.get_tenant_capabilities_catalog('tenant-a', 'op-a', 'tenant-a', app_id='legal-app')
                self.assertEqual([s['resource_id'] for s in legal_cat['sections']['skills']['tenant_skills']], ['contract-review'])
                self.assertEqual([e['resource_id'] for e in legal_cat['sections']['extensions']['tenant_extensions']], ['legal-checklist'])
                self.assertEqual(legal_cat['ui_policy']['default_tenant_skill_id'], 'contract-review')

                sales_cat = rt.get_tenant_capabilities_catalog('tenant-a', 'op-a', 'tenant-a', app_id='sales-app')
                self.assertEqual(sales_cat['sections']['skills']['tenant_skills'], [])
                self.assertEqual(sales_cat['sections']['extensions']['tenant_extensions'], [])

                # 6. Cross-tenant invisibility
                with self.assertRaisesRegex(PermissionError, 'tenant-isolation-violation'):
                    rt.list_tenant_capability_definitions('tenant-b', 'admin-b', 'tenant-a')

                # 7. Server-side skill assembly in legal-app session succeeds; sales-app session denied!
                legal_sess = rt.create_agent_session(
                    'tenant-a', 'op-a', 'tenant-a',
                    {'session_id': 'sess-legal-1', 'grant_id': 'g-op-a', 'app_id': 'legal-app'},
                )['session_id']
                sales_sess = rt.create_agent_session(
                    'tenant-a', 'op-a', 'tenant-a',
                    {'session_id': 'sess-sales-1', 'grant_id': 'g-op-a', 'app_id': 'sales-app'},
                )['session_id']

                turn_res = rt.execute_agent_session_turn(
                    'tenant-a', 'op-a', 'tenant-a', legal_sess,
                    {
                        'work_order_id': 'wo-legal-1',
                        'model': 'stub-model',
                        'message': 'Check indemnity clause.',
                        'skill_invocation': {
                            'owner': 'tenant',
                            'resource_id': 'contract-review',
                            'revision_id': rev1_id,
                            'digest': rev1_digest,
                            'answers': {'risk_level': ['strict']},
                            'locale': 'zh-CN',
                        },
                    },
                )
                self.assertIn('<tenant_skill_guidance_', llm.last_prompt)
                self.assertIn('provenance="tenant_untrusted_guidance"', llm.last_prompt)
                self.assertIn('V1_METHODOLOGY', llm.last_prompt)
                self.assertIn('严格', llm.last_prompt)
                self.assertEqual(turn_res['skill_invocation']['revision_id'], 'rev-1')

                # Sales session cannot invoke legal-app's tenant skill
                with self.assertRaisesRegex(PermissionError, 'tenant-skill-not-allowed:contract-review'):
                    rt.execute_agent_session_turn(
                        'tenant-a', 'op-a', 'tenant-a', sales_sess,
                        {
                            'work_order_id': 'wo-sales-1',
                            'model': 'stub-model',
                            'message': 'Try bypass',
                            'skill_invocation': {
                                'owner': 'tenant',
                                'resource_id': 'contract-review',
                                'revision_id': rev1_id,
                                'digest': rev1_digest,
                            },
                        },
                    )

                # 8. Hot-update: save rev-2 draft -> rev-1 still works; read-only op-a MUST NOT see draft rev-2!
                d2 = rt.save_tenant_capability_draft(
                    'tenant-a', 'admin-a', 'tenant-a', 'skill', 'contract-review',
                    {'expected_generation': 2, 'spec': _contract_skill_spec('V2_METHODOLOGY'), 'change_note': 'update'},
                )
                rev2_id = d2['revision']['revision_id']
                rev2_digest = d2['revision']['digest']
                # P1-2: Read-only principal must never see unpublished draft content or draft revision ID
                op_list = rt.list_tenant_capability_definitions('tenant-a', 'op-a', 'tenant-a', kind='skill')
                self.assertEqual(len(op_list['definitions']), 1)
                self.assertIsNone(op_list['definitions'][0]['latest_revision'])
                self.assertEqual(op_list['definitions'][0]['definition']['latest_revision_id'], 'rev-1')
                self.assertEqual(op_list['definitions'][0]['active_revision']['revision_id'], 'rev-1')
                # Before publishing rev-2, rev-1 still executes cleanly
                rt.execute_agent_session_turn(
                    'tenant-a', 'op-a', 'tenant-a', legal_sess,
                    {
                        'work_order_id': 'wo-legal-2',
                        'model': 'stub-model',
                        'message': 'Still v1',
                        'skill_invocation': {
                            'owner': 'tenant', 'resource_id': 'contract-review',
                            'revision_id': rev1_id, 'digest': rev1_digest,
                        },
                    },
                )
                self.assertIn('V1_METHODOLOGY', llm.last_prompt)

                # Publish rev-2
                rt.publish_tenant_capability_revision(
                    'tenant-a', 'admin-a', 'tenant-a', 'skill', 'contract-review',
                    {'expected_generation': 3, 'revision_id': rev2_id, 'reason': 'go live v2'},
                )
                # Stale rev-1 rejected with 409 conflict
                with self.assertRaises(CapabilityCatalogConflictError) as ctx:
                    rt.execute_agent_session_turn(
                        'tenant-a', 'op-a', 'tenant-a', legal_sess,
                        {
                            'work_order_id': 'wo-legal-3',
                            'model': 'stub-model',
                            'message': 'Stale v1',
                            'skill_invocation': {
                                'owner': 'tenant', 'resource_id': 'contract-review',
                                'revision_id': rev1_id, 'digest': rev1_digest,
                            },
                        },
                    )
                self.assertEqual(ctx.exception.code, 'tenant-skill-revision-stale')

                # rev-2 immediately active
                rt.execute_agent_session_turn(
                    'tenant-a', 'op-a', 'tenant-a', legal_sess,
                    {
                        'work_order_id': 'wo-legal-4',
                        'model': 'stub-model',
                        'message': 'Run v2',
                        'skill_invocation': {
                            'owner': 'tenant', 'resource_id': 'contract-review',
                            'revision_id': rev2_id, 'digest': rev2_digest,
                        },
                    },
                )
                self.assertIn('V2_METHODOLOGY', llm.last_prompt)

                # 9. Disable immediately blocks existing session!
                rt.disable_tenant_capability(
                    'tenant-a', 'admin-a', 'tenant-a', 'skill', 'contract-review',
                    {'expected_generation': 4, 'reason': 'incident pause'},
                )
                with self.assertRaisesRegex(PermissionError, 'tenant-skill-not-active:contract-review'):
                    rt.execute_agent_session_turn(
                        'tenant-a', 'op-a', 'tenant-a', legal_sess,
                        {
                            'work_order_id': 'wo-legal-5',
                            'model': 'stub-model',
                            'message': 'Should fail disabled',
                            'skill_invocation': {
                                'owner': 'tenant', 'resource_id': 'contract-review',
                                'revision_id': rev2_id, 'digest': rev2_digest,
                            },
                        },
                    )

                # Re-enable by publishing rev-1 (rollback) then test platform ceiling revocation!
                rt.publish_tenant_capability_revision(
                    'tenant-a', 'admin-a', 'tenant-a', 'skill', 'contract-review',
                    {'expected_generation': 5, 'revision_id': rev1_id, 'reason': 'rollback to v1'},
                )
                # Platform revokes allow_tenant_custom_skills -> existing session immediately denied!
                rt.platform_put_tenant_capability_entitlement(
                    'root', 'tenant-a',
                    {
                        'expected_version': 1,
                        'entitlement': {
                            'sandbox_enabled': False,
                            'allow_tenant_custom_skills': False,
                            'allow_tenant_custom_extensions': True,
                            'max_tenant_custom_extensions': 5,
                        },
                        'reason': 'revoke tenant custom skills ceiling',
                    },
                )
                with self.assertRaisesRegex(PermissionError, 'tenant-skill-not-allowed:contract-review'):
                    rt.execute_agent_session_turn(
                        'tenant-a', 'op-a', 'tenant-a', legal_sess,
                        {
                            'work_order_id': 'wo-legal-6',
                            'model': 'stub-model',
                            'message': 'Should fail ceiling revoked',
                            'skill_invocation': {
                                'owner': 'tenant', 'resource_id': 'contract-review',
                                'revision_id': rev1_id, 'digest': rev1_digest,
                            },
                        },
                    )
                revoked_cat = rt.get_tenant_capabilities_catalog('tenant-a', 'op-a', 'tenant-a', app_id='legal-app')
                self.assertEqual(revoked_cat['sections']['skills']['tenant_skills'], [])
                # P1-3: Read-only detail fetch MUST ALSO deny after platform ceiling revocation!
                with self.assertRaises(ControlPlaneNotFoundError):
                    rt.get_tenant_capability_definition('tenant-a', 'op-a', 'tenant-a', 'skill', 'contract-review')

                # 10. Tombstone archive prevents app assignment
                rt.archive_tenant_capability(
                    'tenant-a', 'admin-a', 'tenant-a', 'extension', 'legal-checklist',
                    {'expected_generation': 2, 'reason': 'retire'},
                )
                with self.assertRaises(CapabilityCatalogConflictError) as ctx:
                    rt.upsert_tenant_application(
                        'tenant-a', 'admin-a', 'tenant-a',
                        {
                            'app_id': 'legal-app',
                            'expected_version': 1,
                            'display_name': 'Legal Assistant',
                            'allowed_tenant_extensions': ['legal-checklist'],
                        },
                    )
                self.assertEqual(ctx.exception.code, 'capability-tombstoned')
            finally:
                rt.close()

    def test_http_boundary_sig_v2_capability_catalog_routes(self) -> None:
        secret = 'test-layered-capability-secret-32b!'
        with tempfile.TemporaryDirectory() as tmp:
            rt, _llm = self._make_runtime(tmp)
            try:
                sig = HmacSignatureAdapter(InterserviceAuthVerifier(secret))
                adapter = MultiTenantAsgiAdapter(rt, signature_verifier=sig)

                def _call(method: str, path: str, *, principal: str, tenant: str | None = None, payload: dict | None = None):
                    extra = {'X-Veronica-Principal-Id': principal}
                    if tenant is not None:
                        extra['X-Veronica-Tenant-Id'] = tenant
                    body = json.dumps(payload, sort_keys=True).encode('utf-8') if payload is not None else b''
                    hdrs = sign_interservice_headers(
                        secret, method, path, body,
                        extra_headers=extra, sig_version=2, signed_headers=tuple(extra.keys()),
                    )
                    if payload is not None:
                        hdrs['Content-Type'] = 'application/json'
                    resp = adapter.handle_request(
                        HttpAdapterRequest(method=method, path=path, headers=tuple(hdrs.items()), body=body)
                    )
                    return resp.status_code, json.loads(resp.body.decode('utf-8'))

                sc, _ = _call(
                    'PUT', '/v1/platform/tenants/tenant-a/capabilities/entitlements',
                    principal='root',
                    payload={
                        'expected_version': 0,
                        'entitlement': {
                            'allow_tenant_custom_skills': True,
                            'max_tenant_custom_skills': 3,
                            'allow_tenant_custom_extensions': True,
                            'max_tenant_custom_extensions': 3,
                        },
                        'reason': 'enable http test',
                    },
                )
                self.assertEqual(sc, 200)

                sc, draft = _call(
                    'POST', '/v1/tenants/tenant-a/capabilities/definitions/skill/contract-review/draft',
                    principal='admin-a', tenant='tenant-a',
                    payload={'expected_generation': 0, 'spec': _contract_skill_spec(), 'change_note': 'v1'},
                )
                self.assertEqual(sc, 200)
                self.assertEqual(draft['definition']['generation'], 1)

                sc, pub = _call(
                    'POST', '/v1/tenants/tenant-a/capabilities/definitions/skill/contract-review/publish',
                    principal='admin-a', tenant='tenant-a',
                    payload={'expected_generation': 1, 'revision_id': 'rev-1', 'reason': 'launch'},
                )
                self.assertEqual(sc, 200)
                self.assertEqual(pub['definition']['state'], 'active')

                # P1-1: Verify Sig v1 is rejected on /capabilities/definitions routes (Sig v2 required!)
                v1_hdrs = sign_interservice_headers(
                    secret, 'GET', '/v1/tenants/tenant-a/capabilities/definitions?kind=skill', b'',
                    extra_headers={'X-Veronica-Tenant-Id': 'tenant-a', 'X-Veronica-Principal-Id': 'admin-a'},
                    sig_version=1,
                )
                v1_resp = adapter.handle_request(
                    HttpAdapterRequest(
                        method='GET',
                        path='/v1/tenants/tenant-a/capabilities/definitions?kind=skill',
                        headers=tuple(v1_hdrs.items()),
                        body=b'',
                    )
                )
                self.assertEqual(v1_resp.status_code, 401)

                # GET list & detail (Sig v2)
                sc, lst = _call(
                    'GET', '/v1/tenants/tenant-a/capabilities/definitions?kind=skill',
                    principal='admin-a', tenant='tenant-a',
                )
                self.assertEqual(sc, 200)
                self.assertEqual(len(lst['definitions']), 1)

                sc, detail = _call(
                    'GET', '/v1/tenants/tenant-a/capabilities/definitions/skill/contract-review',
                    principal='admin-a', tenant='tenant-a',
                )
                self.assertEqual(sc, 200)
                self.assertEqual(len(detail['revisions']), 1)

                # CAS conflict returns 409
                sc, err = _call(
                    'POST', '/v1/tenants/tenant-a/capabilities/definitions/skill/contract-review/disable',
                    principal='admin-a', tenant='tenant-a',
                    payload={'expected_generation': 1, 'reason': 'stale'},
                )
                self.assertEqual(sc, 409)
                self.assertEqual(err['error'], 'capability-generation-conflict')

                # Disable & archive return 200
                sc, _ = _call(
                    'POST', '/v1/tenants/tenant-a/capabilities/definitions/skill/contract-review/disable',
                    principal='admin-a', tenant='tenant-a',
                    payload={'expected_generation': 2, 'reason': 'pause'},
                )
                self.assertEqual(sc, 200)
                sc, _ = _call(
                    'POST', '/v1/tenants/tenant-a/capabilities/definitions/skill/contract-review/archive',
                    principal='admin-a', tenant='tenant-a',
                    payload={'expected_generation': 3, 'reason': 'retire'},
                )
                self.assertEqual(sc, 200)
            finally:
                rt.close()


if __name__ == '__main__':
    unittest.main()
