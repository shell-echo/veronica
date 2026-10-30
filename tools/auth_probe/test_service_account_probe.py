"""Offline scenarios with synthetic payloads; no Keycloak, sockets or credentials."""
from pathlib import Path
import importlib.util
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

SPEC = importlib.util.spec_from_file_location("service_account_probe", Path(__file__).with_name("service_account_probe.py"))
s = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(s)
SPEC = importlib.util.spec_from_file_location("offline_support", Path(__file__).with_name("offline_test_support.py"))
support = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(support)
REALM, SECRET, SUBJECT = "ct198-0123456789ab", "synthetic_secret_not_a_credential", "00000000-0000-4000-8000-000000000001"
TOKEN = "synthetic.token.not_a_real_credential"


class ServiceAccountTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="service-account-", dir=support.private_parent(s.ROOT)))
        self.addCleanup(lambda: shutil.rmtree(self.root) if not list(self.root.rglob("cleanup-unverified.json")) else None)
        self.run_patch = patch.object(s, "RUNS", self.root)
        self.run_patch.start()
        self.addCleanup(self.run_patch.stop)

    def test_owned_root_and_symlink_ancestors(self):
        self.assertEqual(s.checked_root(self.root / "native"), self.root / "native")
        for path in [self.root, self.root / "nested/new", s.ROOT / "plans/contract_foundation/.checks/ct197-20261030/new"]:
            with self.assertRaises(s.p.ProbeFailure):
                s.checked_root(path)
        link = self.root / "alias"
        link.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(s.p.ProbeFailure):
            s.checked_root(link / "native")

    def test_import_minimum_configuration_and_private_exclusive_file(self):
        path = s.write_import(self.root, REALM, SECRET, SUBJECT)
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        config = json.loads(path.read_text())
        client = config["clients"][0]
        self.assertTrue(client["serviceAccountsEnabled"])
        for key in ["publicClient", "standardFlowEnabled", "directAccessGrantsEnabled", "implicitFlowEnabled", "fullScopeAllowed"]:
            self.assertIs(client[key], False)
        self.assertEqual(config["accessTokenLifespan"], 8)
        self.assertEqual(config["users"][0]["id"], SUBJECT)
        self.assertEqual(client["protocolMappers"][0]["config"]["included.client.audience"], s.CLIENT)
        self.assertEqual(client["defaultClientScopes"], [])
        with self.assertRaises(s.p.ProbeFailure):
            s.write_import(self.root, REALM, SECRET, SUBJECT)

    def test_import_rejects_parent_symlink_without_writing(self):
        outside = self.root / "outside"
        outside.mkdir()
        (self.root / "data").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(s.p.ProbeFailure):
            s.write_import(self.root, REALM, SECRET, SUBJECT)
        self.assertEqual(list(outside.iterdir()), [])

    def response(self, raw=b'{"active":true}', status=b"200", code=0, stderr=b""):
        return subprocess.CompletedProcess([], code, raw + b"\n" + status, stderr)

    def request(self, response=None, **options):
        checkpoint = Mock()
        with patch.object(s.subprocess, "run", return_value=response or self.response()) as run:
            value = s.request(54321, REALM, "introspect", dict(client_secret=SECRET, token=TOKEN),
                              s.time.monotonic() + 20, checkpoint, **options)
        return value, run, checkpoint

    def test_http_body_stdin_only_fixed_url_no_retry_proxy_redirect(self):
        value, run, checkpoint = self.request()
        self.assertEqual(value, (200, {"active": True}))
        argv = run.call_args.args[0]
        kwargs = run.call_args.kwargs
        for confidential in [SECRET, TOKEN]:
            self.assertNotIn(confidential, repr(argv) + repr(kwargs["env"]))
            self.assertIn(confidential.encode(), kwargs["input"])
        self.assertEqual(argv[-1], "http://127.0.0.1:54321/realms/" + REALM + "/protocol/openid-connect/token/introspect")
        self.assertIn("@-", argv)
        self.assertEqual(argv[1], "-q")
        self.assertNotIn("--location", argv)
        self.assertNotIn("--retry", argv)
        self.assertEqual(checkpoint.call_count, 2)
        self.assertLessEqual(kwargs["timeout"], 2.2)

    def test_unadmitted_target_and_operation_never_call_transport(self):
        for port, realm, endpoint, fields in [(True, REALM, "token", {}), (0, REALM, "token", {}),
                (54321, "../master", "token", {}), (54321, REALM, "admin", {}),
                (54321, REALM, "discovery", {})]:
            with patch.object(s.subprocess, "run") as run, self.assertRaises(s.p.ProbeFailure):
                s.request(port, realm, endpoint, fields, s.time.monotonic() + 2, Mock())
            run.assert_not_called()

    def test_pre_request_ownership_failure_sends_nothing(self):
        with patch.object(s.subprocess, "run") as run, self.assertRaises(s.p.ProbeFailure):
            s.request(54321, REALM, "token", {}, s.time.monotonic() + 2, Mock(side_effect=s.p.ProbeFailure("lost")))
        run.assert_not_called()

    def test_post_request_ownership_failure_discards_response(self):
        with patch.object(s.subprocess, "run", return_value=self.response()), self.assertRaisesRegex(s.p.ProbeFailure, "bounded"):
            s.request(54321, REALM, "token", {}, s.time.monotonic() + 2,
                      Mock(side_effect=[None, s.p.ProbeFailure("lost")]))

    def test_malformed_oversize_duplicate_nonfinite_and_transport_are_sanitized(self):
        cases = [self.response(SECRET.encode()), self.response(b"x" * 65537),
                 self.response(b'{"active":false,"active":true}'), self.response(b'{"active":NaN}'),
                 self.response(b"[]"), self.response(code=7), self.response(stderr=SECRET.encode())]
        for response in cases:
            with self.subTest(response_length=len(response.stdout)), self.assertRaises(s.p.ProbeFailure) as error:
                self.request(response)
            self.assertNotIn(SECRET, str(error.exception))
        with patch.object(s.subprocess, "run", side_effect=subprocess.TimeoutExpired(["curl"], 2, output=SECRET.encode())), \
             self.assertRaises(s.p.ProbeFailure) as error:
            s.request(54321, REALM, "token", {}, s.time.monotonic() + 2, Mock())
        self.assertNotIn(SECRET, str(error.exception))

    def replies(self):
        origin = "http://127.0.0.1:54321/realms/" + REALM
        return [(200, dict(issuer=origin, token_endpoint=origin + "/protocol/openid-connect/token",
                           introspection_endpoint=origin + "/protocol/openid-connect/token/introspect")),
                (401, dict(error="unauthorized_client")),
                (200, dict(access_token=TOKEN, token_type="Bearer", expires_in=8)),
                (401, dict(error="invalid_client")),
                (200, dict(active=True, iss=origin, client_id=s.CLIENT, sub=SUBJECT,
                           username="service-account-" + s.CLIENT, aud=[s.CLIENT], exp=2000000000)),
                (200, dict(active=False)), (200, dict(active=False))]

    def exercise(self, replies=None):
        clock = [0.0]
        sensitive = []
        with patch.object(s, "request", side_effect=replies or self.replies()) as request, \
             patch.object(s.time, "monotonic", side_effect=lambda: clock[0]), \
             patch.object(s.time, "sleep", side_effect=lambda duration: clock.__setitem__(0, clock[0] + duration)):
            result = s.exercise(54321, REALM, SECRET, SUBJECT, sensitive, Mock(), 30)
        return result, sensitive, request, clock[0]

    def test_selected_response_records_exclude_tokens_and_reject_secret_echo(self):
        replies = self.replies()
        replies[0][1]["issuer"] = SECRET
        with patch.object(s, "request", side_effect=replies), self.assertRaises(s.p.ProbeFailure):
            s.exercise(54321, REALM, SECRET, SUBJECT, [SECRET.encode()], Mock(), 30, [])
        observations = []
        with patch.object(s, "request", side_effect=self.replies()), \
             patch.object(s.time, "monotonic", side_effect=[0, 100]):
            result = s.exercise(54321, REALM, SECRET, SUBJECT, [SECRET.encode()], Mock(), 130, observations)
        self.assertTrue(result["token_acquired"])
        self.assertEqual(len(observations), 7)
        self.assertEqual(observations[4]["selected"]["sub"], SUBJECT)
        self.assertNotIn(TOKEN, json.dumps(observations))
        self.assertNotIn(SECRET, json.dumps(observations))

    def test_escaped_and_unicode_token_echoes_never_enter_observations(self):
        for token in [TOKEN, "abc\\defghijklmnopqrstuvwxyz", 'abc"defghijklmnopqrstuvwxyz', "非ASCII" + "x" * 30]:
            replies = self.replies()
            replies[2][1].update(access_token=token, token_type=token)
            observations = []
            with self.subTest(token_kind=type(token).__name__), \
                 patch.object(s, "request", side_effect=replies), self.assertRaises(s.p.ProbeFailure):
                s.exercise(54321, REALM, SECRET, SUBJECT, [SECRET.encode()], Mock(), 30, observations)
            self.assertEqual(len(observations), 2)
            self.assertNotIn(token.encode(), json.dumps(observations, ensure_ascii=False).encode())
        self.assertTrue(s.contains_sensitive({"outer": [{TOKEN: "value"}]}, [TOKEN.encode()]))

    def test_seven_scenarios_and_full_natural_expiry_wait(self):
        result, sensitive, request, elapsed = self.exercise()
        self.assertEqual(request.call_count, 7)
        self.assertEqual(elapsed, 10)
        self.assertEqual(sensitive, [TOKEN.encode()])
        self.assertTrue(result["active_binding_verified"])
        self.assertTrue(result["expired_inactive"])
        self.assertNotIn(TOKEN, json.dumps(result))
        self.assertNotIn(SECRET, json.dumps(result))

    def test_discovery_issuer_and_endpoints_must_match_independent_expectation(self):
        for field in ["issuer", "token_endpoint", "introspection_endpoint"]:
            replies = self.replies()
            replies[0][1][field] = "http://unrelated.invalid"
            with self.assertRaises(s.p.ProbeFailure):
                self.exercise(replies)

    def test_bad_credentials_and_unprotected_introspection_fail_closed(self):
        for index in [1, 3]:
            replies = self.replies()
            replies[index] = (200, dict(access_token=TOKEN, active=True))
            with self.assertRaises(s.p.ProbeFailure):
                self.exercise(replies)

    def test_native_endpoint_error_mapping_is_exact_and_failure_label_is_truthful(self):
        for status, error in [(401, "invalid_client"), (400, "unauthorized_client"), (500, "server_error")]:
            replies = self.replies()
            replies[1] = (status, dict(error=error))
            with self.assertRaisesRegex(s.p.ProbeFailure, "rejection status/error"):
                self.exercise(replies)
        replies = self.replies()
        replies[3] = (401, dict(error="unauthorized_client"))
        with self.assertRaises(s.p.ProbeFailure):
            self.exercise(replies)
        replies = self.replies()
        replies[1] = (401, dict(error="unauthorized_client", access_token=TOKEN))
        with self.assertRaisesRegex(s.p.ProbeFailure, "contained access_token"):
            self.exercise(replies)

    def test_active_exact_subject_client_issuer_audience_and_bool_required(self):
        for field, value in [("iss", "wrong"), ("client_id", "wrong"), ("sub", "wrong"),
                             ("username", "wrong"), ("aud", []), ("aud", [s.CLIENT, "other"]),
                             ("active", 1), ("exp", True)]:
            replies = self.replies()
            replies[4][1][field] = value
            with self.subTest(field=field), self.assertRaises(s.p.ProbeFailure):
                self.exercise(replies)

    def test_expiry_and_invalid_token_must_be_strictly_inactive(self):
        for index in [5, 6]:
            for value in [dict(active=True), dict(active=0), dict(active=False, sub=SUBJECT), {}]:
                replies = self.replies()
                replies[index] = (200, value)
                with self.assertRaises(s.p.ProbeFailure):
                    self.exercise(replies)

    def test_acquisition_rejects_unbounded_life_refresh_and_missing_token(self):
        for field, value in [("expires_in", 9), ("expires_in", True), ("refresh_token", "extra"),
                             ("id_token", "extra"), ("access_token", ""), ("token_type", "Other")]:
            replies = self.replies()
            replies[2][1][field] = value
            with self.assertRaises(s.p.ProbeFailure):
                self.exercise(replies)

    def invoke(self, name, cleanup=True, application_pass=True, leaked=False):
        work = self.root / name
        kc, java = self.root / (name + "-kc"), self.root / (name + "-jdk")
        kc.mkdir()
        java.mkdir()
        def supervisor(argv, env, directory, port, **kwargs):
            self.assertIn("--import-realm", argv)
            self.assertNotIn(SECRET, repr(argv) + repr(env))
            (directory / "server.log").write_bytes(SECRET.encode() if leaked else b"provider started")
            return dict(cleanup_verified=cleanup, passed=application_pass, operation={"synthetic": True})
        with patch.object(sys, "argv", ["probe", "--cache", str(self.root), "--work-root", str(work)]), \
             patch.object(s.subprocess, "check_output", return_value="Darwin arm64"), \
             patch.object(s.p, "prepare", return_value=(kc, java)), \
             patch.object(s.u, "verify_stock", return_value={"providers": {}}), \
             patch.object(s.u, "check_original_script"), patch.object(s.r, "components"), \
             patch.object(s.p, "tree_snapshot", return_value={}), patch.object(s.u, "providers_snapshot", return_value={}), \
             patch.object(s.u, "no_diagnostic_classes"), patch.object(s.p, "free_port", return_value=54321), \
             patch.object(s.secrets, "token_urlsafe", return_value=SECRET), \
             patch.object(s.p, "supervise", side_effect=supervisor) as supervise:
            code = s.main()
        return code, json.loads((work / "result.json").read_text()), kc, supervise

    def test_one_launch_native_only_options_and_import_removed(self):
        code, result, kc, supervise = self.invoke("normal")
        self.assertEqual(code, 0)
        self.assertTrue(result["import_removed"])
        self.assertEqual(list((kc / "data/import").iterdir()), [])
        self.assertEqual(supervise.call_count, 1)
        argv, env, _, _ = supervise.call_args.args
        self.assertEqual(argv.count("--import-realm"), 1)
        self.assertIn("-D" + s.n.PROPERTY + "=" + s.r.UUID, env["JAVA_OPTS"])
        self.assertFalse(any(word in env["JAVA_OPTS"] for word in ["diagnostic", "agentlib", "javaagent"]))
        self.assertNotIn(SECRET, json.dumps(result))

    def test_operation_failure_still_removes_import_after_verified_cleanup(self):
        code, result, kc, _ = self.invoke("failure", application_pass=False)
        self.assertEqual(code, 1)
        self.assertTrue(result["import_removed"])
        self.assertEqual(list((kc / "data/import").iterdir()), [])

    def test_unknown_cleanup_does_not_claim_integrity_or_delete_live_material(self):
        code, result, kc, _ = self.invoke("unknown", cleanup=False)
        self.assertEqual(code, 1)
        self.assertFalse(result["integrity_verified"])
        self.assertFalse(result["import_removed"])
        self.assertEqual(len(list((kc / "data/import").iterdir())), 1)

    def test_credential_in_private_log_is_failure_without_value_in_result(self):
        code, result, _, _ = self.invoke("leak", leaked=True)
        self.assertEqual(code, 1)
        self.assertFalse(result["logs_without_credentials"])
        self.assertNotIn(SECRET, json.dumps(result))


if __name__ == "__main__":
    unittest.main()
