"""Integration tests for CT691 Option A3 `PostgresAgentStoreBundle` (bare stdlib + live Docker Postgres)."""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from veronica.adapters import (
    AgentStorePort,
    DeterministicStubLlmAdapter,
    LlmCompletionRequest,
    LlmMessage,
    PostgresAgentStoreBundle,
)
from veronica.governed_agent_runner import (
    GovernedAgentLlmRunner,
    verify_agent_audit_snapshot,
)


HAS_ASYNCPG = importlib.util.find_spec('asyncpg') is not None
TEST_PG_DSN = os.environ.get('VERONICA_TEST_POSTGRES_DSN', '').strip()
REPO_ROOT = Path(__file__).resolve().parents[2]


class TestPostgresAgentStoreAdapter(unittest.TestCase):
    def test_port_compliance_dsn_validation_secret_redaction_and_missing_dep_guard(self) -> None:
        with self.assertRaisesRegex(ValueError, 'postgres-invalid-dsn'):
            PostgresAgentStoreBundle('', 'tenant-pg')
        with self.assertRaisesRegex(ValueError, 'postgres-invalid-dsn'):
            PostgresAgentStoreBundle('mysql://user:pass@127.0.0.1/db', 'tenant-pg')
        with self.assertRaisesRegex(ValueError, 'postgres-invalid-tenant-id'):
            PostgresAgentStoreBundle('postgresql://user:pass@127.0.0.1:5432/veronica', '../bad')
        with self.assertRaisesRegex(ValueError, 'postgres-invalid-timeout'):
            PostgresAgentStoreBundle('postgresql://user:pass@127.0.0.1:5432/veronica', 'tenant-pg', connect_timeout=0)

        secret_pw = 'super-secret-pg-password-999'
        store = PostgresAgentStoreBundle(f'postgresql://veronica:{secret_pw}@127.0.0.1:5432/veronica', 'tenant-pg')
        self.assertIsInstance(store, AgentStorePort)
        self.assertNotIn(secret_pw, repr(store))
        self.assertIn('postgresql://127.0.0.1:5432/veronica', repr(store))

        if not HAS_ASYNCPG:
            with self.assertRaisesRegex(RuntimeError, 'postgres-asyncpg-dependency-missing'):
                store.get_grant('g-1')
        store.close()

    @unittest.skipUnless(
        HAS_ASYNCPG and bool(TEST_PG_DSN),
        'Requires Apache-2.0 asyncpg and VERONICA_TEST_POSTGRES_DSN',
    )
    def test_live_postgres_multitenant_isolation_budget_revocation_cold_reconnect_and_go_witness(self) -> None:
        # 1. Two independent tenants sharing one PostgreSQL cluster must be strictly isolated.
        store_a = PostgresAgentStoreBundle(TEST_PG_DSN, 'tenant-pg-alpha')
        store_b = PostgresAgentStoreBundle(TEST_PG_DSN, 'tenant-pg-beta')
        runner_a = GovernedAgentLlmRunner(None, 'tenant-pg-alpha', DeterministicStubLlmAdapter(), store=store_a)
        runner_b = GovernedAgentLlmRunner(None, 'tenant-pg-beta', DeterministicStubLlmAdapter(), store=store_b)
        try:
            runner_a.issue_grant(
                grant_id='g-shared-id',
                principal_id='principal-a',
                allowed_models=['gpt-4o-mini'],
                budget_token_limit=32,
                max_tokens_per_call=30,
            )
            # Tenant B can issue the exact same grant_id in its own tenant scope with zero collision!
            runner_b.issue_grant(
                grant_id='g-shared-id',
                principal_id='principal-b',
                allowed_models=['gpt-4o-mini'],
                budget_token_limit=100,
                max_tokens_per_call=30,
            )

            t_a = runner_a.execute_turn(
                caller_tenant_id='tenant-pg-alpha',
                caller_principal_id='principal-a',
                grant_id='g-shared-id',
                work_order_id='wo-pg-a1',
                request=LlmCompletionRequest(
                    model='gpt-4o-mini',
                    messages=(LlmMessage(role='user', content='postgres governed turn'),),
                    max_tokens=20,
                ),
            )
            self.assertEqual(t_a['status'], 'completed')

            # Tenant A over-budget blocked fail-closed.
            with self.assertRaisesRegex(PermissionError, 'agent-budget-exceeded'):
                runner_a.execute_turn(
                    caller_tenant_id='tenant-pg-alpha',
                    caller_principal_id='principal-a',
                    grant_id='g-shared-id',
                    work_order_id='wo-pg-a1',
                    request=LlmCompletionRequest(
                        model='gpt-4o-mini',
                        messages=(LlmMessage(role='user', content='too big'),),
                        max_tokens=30,
                    ),
                )

            snap_a_before = runner_a.export_audit_snapshot(caller_tenant_id='tenant-pg-alpha')
            snap_b = runner_b.export_audit_snapshot(caller_tenant_id='tenant-pg-beta')
            self.assertTrue(verify_agent_audit_snapshot(snap_a_before)['verified'])
            self.assertTrue(verify_agent_audit_snapshot(snap_b)['verified'])
            self.assertEqual(snap_a_before['completed_turn_count'], 1)
            self.assertEqual(snap_b['completed_turn_count'], 0)
        finally:
            runner_a.close()
            runner_b.close()

        # 2. Cold reconnect preserves exact audit digest and enforces revocation.
        store_a2 = PostgresAgentStoreBundle(TEST_PG_DSN, 'tenant-pg-alpha')
        runner_a2 = GovernedAgentLlmRunner(None, 'tenant-pg-alpha', DeterministicStubLlmAdapter(), store=store_a2)
        try:
            snap_a_after = runner_a2.export_audit_snapshot(caller_tenant_id='tenant-pg-alpha')
            self.assertEqual(
                snap_a_after['agent_audit_snapshot_digest'],
                snap_a_before['agent_audit_snapshot_digest'],
            )
            runner_a2.revoke_grant(
                grant_id='g-shared-id',
                caller_tenant_id='tenant-pg-alpha',
                caller_principal_id='principal-a',
            )
            with self.assertRaisesRegex(PermissionError, 'agent-grant-revoked'):
                runner_a2.execute_turn(
                    caller_tenant_id='tenant-pg-alpha',
                    caller_principal_id='principal-a',
                    grant_id='g-shared-id',
                    work_order_id='wo-pg-a1',
                    request=LlmCompletionRequest(
                        model='gpt-4o-mini',
                        messages=(LlmMessage(role='user', content='blocked'),),
                        max_tokens=5,
                    ),
                )
        finally:
            runner_a2.close()

        # 3. Cross-language Go Witness verifies the PostgreSQL-backed audit snapshot!
        go_cmd = []
        if shutil.which('go') and subprocess.run(['go', 'version'], capture_output=True).returncode == 0:
            go_cmd = ['go']
        elif shutil.which('mise'):
            if subprocess.run(['mise', 'exec', 'go@1.26.10', '--', 'go', 'version'], capture_output=True).returncode == 0:
                go_cmd = ['mise', 'exec', 'go@1.26.10', '--', 'go']
        if go_cmd:
            with tempfile.TemporaryDirectory() as td:
                snap_file = Path(td) / 'pg_agent_audit.json'
                snap_file.write_text(json.dumps(snap_a_after, sort_keys=True), encoding='utf-8')
                go_res = subprocess.run(
                    [*go_cmd, 'run', '.', 'verify-agent-audit', str(snap_file)],
                    cwd=str(REPO_ROOT / 'tools' / 'witness_go'),
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(go_res.returncode, 0, msg=go_res.stderr)
                parsed = json.loads(go_res.stdout)
                self.assertTrue(parsed['verified'])
                self.assertEqual(parsed['witness_language'], 'go')
                self.assertEqual(parsed['agent_audit_snapshot_digest'], snap_a_after['agent_audit_snapshot_digest'])


if __name__ == '__main__':
    unittest.main()
