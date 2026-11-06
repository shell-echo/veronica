"""Policy tests are stdlib only; --crypto is conditional synthetic SDK testing."""
import base64
import copy
from dataclasses import replace
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import resource
import re
import sys
import time
import unittest
from unittest.mock import patch, Mock

TOOLS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from registry_probe import adapter as a
import fixtures as f

_CRYPTO_SELECTED = False


class PolicyTests(unittest.TestCase):
    def make(self, change_meta=None, change_keys=None):
        metadata, keys = f.records()
        if change_meta:
            change_meta(metadata)
        if change_keys:
            change_keys(keys)
        mr, kr = f.encode(metadata), f.encode(keys)
        policy = f.profile(a.load_fixed_profile(), mr, kr)
        return mr, kr, policy

    def prepared(self, **kwargs):
        return a._prepare(*self.make(**kwargs))

    def reject_meta(self, change):
        with self.assertRaises(a.InputRejected):
            self.prepared(change_meta=change)

    def reject_key(self, change):
        with self.assertRaises(a.InputRejected):
            self.prepared(change_keys=change)

    def test_literal_message_matches_independent_npm_expectation(self):
        self.assertEqual(self.prepared().message, f.MESSAGE)

    def test_structural_spy_success_is_not_a_crypto_test(self):
        calls = []
        def spy(*args):
            calls.append(args)
        result = a._verify(self.prepared(), spy)
        self.assertEqual(len(calls), 2)
        self.assertTrue(all(call[0] == f.KEY_DER and call[2] == f.MESSAGE for call in calls))
        self.assertEqual(result["verified_signature_count"], 2)
        self.assertEqual(result["distinct_key_count"], 1)
        for field in ("current_authorization", "signature_time_authenticated",
                      "archive_reread", "publisher_or_build_authenticated"):
            self.assertIs(result[field], False)

    def test_second_failure_propagates_after_first_success(self):
        calls = []
        def spy(*args):
            calls.append(args)
            if len(calls) == 2:
                raise ValueError("independent synthetic rejection")
        with self.assertRaisesRegex(ValueError, "synthetic rejection"):
            a._verify(self.prepared(), spy)
        self.assertEqual(len(calls), 2)

    def test_unexpected_backend_boolean_is_not_success(self):
        with self.assertRaisesRegex(a.InputRejected, "backend return"):
            a._verify(self.prepared(), lambda *args: False)

    def test_empty_prepared_collection_cannot_succeed(self):
        with self.assertRaisesRegex(a.InputRejected, "collection"):
            a._verify(replace(self.prepared(), signatures=()), lambda *args: None)

    def test_fixed_entry_rejects_fixture_before_sdk_import(self):
        mr, kr, _ = self.make()
        with self.assertRaises(a.InputRejected):
            a.verify_fixed(mr, kr)
        self.assertFalse(any(name.startswith(("securesystemslib", "cryptography", "tuf"))
                             for name in sys.modules))

    def test_lock_matches_independent_historical_receipt(self):
        p = a.load_fixed_profile()
        self.assertEqual(p.metadata_sha256, "847016b4cc91ec3d7c98d9f3d0b519ba41593f31ddaa222cee89f5b1a3a96700")
        self.assertEqual(p.keys_sha256, "160677eb6e1c7083c89b166b20f8fe4e837fb71181506aff1991b80b89184f7d")
        self.assertEqual(p.reference_utc, "2026-11-05T10:08:13.631920Z")
        self.assertEqual(p.mode, "historical-record")

    def test_current_mode_rejected_before_record_processing(self):
        mr, kr, p = self.make()
        with self.assertRaisesRegex(a.InputRejected, "historical"):
            a._prepare(mr, kr, replace(p, mode="current"))

    def test_reference_time_is_not_taken_from_metadata(self):
        mr, kr, p = self.make(lambda m: m.update({"time": "2099-01-01T00:00:00Z"}))
        self.assertEqual(a._prepare(mr, kr, p).reference_utc, p.reference_utc)

    def test_invalid_reference_timestamp(self):
        mr, kr, p = self.make()
        for value in ("2026-11-05", "2026-11-05T10:08:13", "2026-11-05T10:08:13+00:00",
                      "2026-99-05T10:08:13Z", None):
            with self.subTest(value=value), self.assertRaises(a.InputRejected):
                a._prepare(mr, kr, replace(p, reference_utc=value))

    def test_fixed_record_length_rejects(self):
        mr, kr, p = self.make()
        with self.assertRaisesRegex(a.InputRejected, "length"):
            a._prepare(mr + b" ", kr, p)

    def test_same_size_transport_mutation_rejects(self):
        mr, kr, p = self.make()
        changed = mr.replace(b"openpgp", b"OPENPGP", 1)
        self.assertEqual(len(changed), len(mr))
        with self.assertRaisesRegex(a.InputRejected, "digest"):
            a._prepare(changed, kr, p)

    def test_wrong_package_identity_fields(self):
        for field, value in (("name", "other"), ("version", "6.3.3"),
                             ("_id", "other@6.3.2"), ("name", "openpgp ")):
            with self.subTest(field=field, value=value):
                self.reject_meta(lambda m: m.update({field: value}))

    def test_wrong_distribution_fields(self):
        for field, value in (("integrity", f.INTEGRITY + " sha1-extra"),
                             ("integrity", "sha1-downgrade"),
                             ("tarball", "https://mirror.invalid/openpgp.tgz")):
            with self.subTest(field=field):
                self.reject_meta(lambda m: m["dist"].update({field: value}))

    def test_empty_or_incomplete_or_extra_signatures(self):
        for count in (0, 1, 3):
            with self.subTest(count=count):
                self.reject_meta(lambda m: m["dist"].update(
                    {"signatures": (m["dist"]["signatures"] * 2)[:count]}))

    def test_unknown_signature_keyid(self):
        self.reject_meta(lambda m: m["dist"]["signatures"][1].update({"keyid": "unknown"}))

    def test_signature_extra_fields(self):
        self.reject_meta(lambda m: m["dist"]["signatures"][0].update({"other": True}))

    def test_bad_signature_encodings_and_sizes(self):
        for value in ("", "!!!", "YQ==\n", "AB==", "A" * 600,
                      base64.b64encode(b"x" * 81).decode(), 3):
            with self.subTest(value=str(value)[:20]):
                self.reject_meta(lambda m: m["dist"]["signatures"][0].update({"sig": value}))

    def test_only_attestation_usage_is_not_signature_authorization(self):
        self.reject_key(lambda k: k["keys"][0].update({"keyUsage": "npm:attestations"}))

    def test_unknown_usage_is_not_accepted(self):
        self.reject_key(lambda k: k["keys"][0].update({"keyUsage": "unknown"}))

    def test_missing_and_duplicate_selected_key(self):
        self.reject_key(lambda k: k.update({"keys": []}))
        self.reject_key(lambda k: k["keys"].append(copy.deepcopy(k["keys"][0])))

    def test_same_key_separate_attestation_record_is_not_an_extra_root(self):
        def add(k):
            other = copy.deepcopy(k["keys"][0])
            other["keyUsage"] = "npm:attestations"
            k["keys"].append(other)
        prepared = self.prepared(change_keys=add)
        self.assertEqual(a._verify(prepared, lambda *args: None)["distinct_key_count"], 1)

    def test_wrong_keyid(self):
        self.reject_key(lambda k: k["keys"][0].update({"keyId": "SHA256:other"}))

    def test_wrong_scheme(self):
        self.reject_key(lambda k: k["keys"][0]["publicKey"].update({"keyDetails": "RSA"}))

    def test_public_key_exact_bytes_and_size(self):
        for raw in (f.KEY_DER[:-1], bytes([f.KEY_DER[0] ^ 1]) + f.KEY_DER[1:]):
            with self.subTest(length=len(raw)):
                self.reject_key(lambda k: k["keys"][0]["publicKey"].update(
                    {"rawBytes": base64.b64encode(raw).decode()}))

    def test_invalid_key_base64(self):
        self.reject_key(lambda k: k["keys"][0]["publicKey"].update({"rawBytes": "not base64"}))

    def test_key_start_inclusive_end_exclusive(self):
        ref = a.load_fixed_profile().reference_utc
        self.prepared(change_keys=lambda k: k["keys"][0]["publicKey"]["validFor"].update(
            {"start": ref}))
        self.reject_key(lambda k: k["keys"][0]["publicKey"]["validFor"].update({"end": ref}))

    def test_expired_and_future_and_missing_key_times(self):
        for interval in ({"start": "2099-01-01T00:00:00Z"},
                         {"start": "2020-01-01T00:00:00Z", "end": "2025-01-01T00:00:00Z"},
                         {}, {"start": "2025-01-01T00:00:00"}, {"start": None},
                         {"start": "2025-01-01T00:00:00Z", "end": None}):
            with self.subTest(interval=interval):
                self.reject_key(lambda k: k["keys"][0]["publicKey"].update({"validFor": interval}))

    def test_extra_key_or_validity_fields(self):
        self.reject_key(lambda k: k["keys"][0].update({"uri": "vault:untrusted"}))
        self.reject_key(lambda k: k["keys"][0]["publicKey"]["validFor"].update({"current": True}))

    def test_json_duplicate_keys_nonfinite_invalid_unicode_and_syntax(self):
        for raw in (b'{"a":1,"a":2}', b'{"x":NaN}', b'{"x":Infinity}',
                    b'{"x":1e999}', b'{"x":"\\ud800"}', b'\xff', b'{"a":', b'\xef\xbb\xbf{}'):
            with self.subTest(raw=raw), self.assertRaises(a.InputRejected):
                a._strict_json(raw)

    def test_json_depth_bytes_nodes_integer_and_string_caps(self):
        for raw in (b"[" * 9 + b"0" + b"]" * 9, b" " * 16385,
                    b"[" + b",".join([b"0"] * 512) + b"]",
                    b"123456789012345678901", b'"' + b"x" * 8193 + b'"'):
            with self.subTest(length=len(raw)), self.assertRaises(a.InputRejected):
                a._strict_json(raw)

    def test_depth_guard_ignores_brackets_inside_strings(self):
        value = {"x": '[[[[[[[[[[[[{brace}"quoted"\\tail'}
        self.assertEqual(a._strict_json(f.encode(value)), value)

    def test_all_policy_tests_have_no_sdk_import(self):
        self.assertFalse(any(name.startswith(("securesystemslib", "cryptography", "tuf"))
                             for name in sys.modules))

    def test_crypto_fixture_class_refuses_ordinary_test_discovery(self):
        with self.assertRaisesRegex(RuntimeError, "explicit fixture phase"):
            CryptoTests.setUpClass()
        self.assertFalse(any(name.startswith(("securesystemslib", "cryptography", "tuf"))
                             for name in sys.modules))

    def test_current_execution_stop_covers_all_sdk_entries(self):
        from registry_probe import backend, run_tests
        with patch.object(a, "prepare_fixed", return_value=self.prepared()):
            with self.assertRaises(a.ExecutionBlocked):
                a.verify_fixed(b"synthetic", b"synthetic")
        with self.assertRaises(a.ExecutionBlocked):
            backend.initialize()
        with patch(__name__ + "._CRYPTO_SELECTED", True):
            with self.assertRaises(a.ExecutionBlocked):
                CryptoTests.setUpClass()
        with patch.object(sys, "argv", ["runner", "--phase", "sdk"]), \
             patch.object(run_tests, "bounded") as launch:
            with self.assertRaises(SystemExit) as rejected:
                run_tests.main()
            self.assertEqual(rejected.exception.code, 78)
            launch.assert_not_called()
        self.assertFalse(any(name.startswith(("securesystemslib", "cryptography", "tuf"))
                             for name in sys.modules))

    def test_cleanup_checks_group_after_leader_exit(self):
        from registry_probe import run_tests as r
        proc = Mock(pid=12345)
        proc.poll.return_value = 0
        alive = [True]
        def kill(pgid, signum):
            self.assertEqual(pgid, proc.pid)
            if not alive[0]:
                raise ProcessLookupError
            if signum == r.signal.SIGTERM:
                alive[0] = False
        with patch.object(r.os, "killpg", side_effect=kill) as signals:
            self.assertTrue(r.stop_owned_group(proc))
            signals.assert_any_call(proc.pid, r.signal.SIGTERM)
        with patch.object(r, "_group_alive", return_value=True), \
             patch.object(r.os, "killpg") as signals, \
             patch.object(r.time, "monotonic", side_effect=[0, 4, 5, 8]):
            self.assertFalse(r.stop_owned_group(proc))
            self.assertEqual([c.args[1] for c in signals.call_args_list],
                             [r.signal.SIGTERM, r.signal.SIGKILL])

    def test_failed_or_incomplete_os_probe_never_calls_sdk_action(self):
        from registry_probe.run_tests import after_os_probe, OSPreflightBlocked, OS_CHECKS
        cases = [
            {"returncode": -6, "stdout": ""},
            {"returncode": 0, "stdout": "{}"},
            {"returncode": 0, "stdout": json.dumps({k: 1 for k in OS_CHECKS})},
            {"returncode": 0, "stdout": json.dumps({k: True for k in OS_CHECKS}),
             "termination_reason": "deadline"},
        ]
        for report in cases:
            called = []
            with self.subTest(report=report), self.assertRaises(OSPreflightBlocked):
                after_os_probe(report, lambda: called.append(True))
            self.assertEqual(called, [])

    def test_only_complete_os_boolean_fixture_passes_guard(self):
        from registry_probe.run_tests import after_os_probe, OS_CHECKS
        report = {"returncode": 0, "stdout": json.dumps({k: True for k in OS_CHECKS})}
        self.assertEqual(after_os_probe(report, lambda: "synthetic-action"), "synthetic-action")


class CryptoTests(unittest.TestCase):
    """Not run unless the separate OS checks and execution review are closed."""
    @classmethod
    def setUpClass(cls):
        if not _CRYPTO_SELECTED:
            raise RuntimeError("SDK tests require the explicit fixture phase and reviewed OS runner")
        a.require_execution_admission()
        check_sdk_environment()
        from registry_probe import backend
        before = time.monotonic()
        print("SDK_INIT_BEGIN", flush=True)
        backend.initialize()
        from securesystemslib.exceptions import UnverifiedSignatureError, VerificationError
        cls.failures = (UnverifiedSignatureError, VerificationError)
        cls.signatures = f.crypto_signatures()
        print("SDK_INIT_END " + json.dumps({
            "seconds": time.monotonic() - before,
            "maxrss_raw": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "loaded_local_modules": sorted(n for n in sys.modules if n.startswith("securesystemslib")),
        }), flush=True)
        cls.verify_one = staticmethod(backend.verify_one)

    def prepared(self, signatures=None):
        m, k = f.records(self.signatures if signatures is None else signatures)
        mr, kr = f.encode(m), f.encode(k)
        return a._prepare(mr, kr, f.profile(a.load_fixed_profile(), mr, kr))

    def test_independent_literal_producer_two_signatures(self):
        self.assertEqual(self.prepared().message, f.MESSAGE)
        self.assertEqual(a._verify(self.prepared(), self.verify_one)["verified_signature_count"], 2)

    def test_one_bad_signature_rejects_the_whole_collection(self):
        bad = self.signatures[1][:-1] + bytes([self.signatures[1][-1] ^ 1])
        with self.assertRaises(self.failures):
            a._verify(self.prepared([self.signatures[0], bad]), self.verify_one)

    def test_valid_signature_cannot_verify_a_different_message(self):
        with self.assertRaises(self.failures):
            self.verify_one(f.KEY_DER, self.signatures[0], f.MESSAGE + b"\n", f.KEY_ID)

    def test_signature_der_parse_failure_is_not_success(self):
        with self.assertRaises(self.failures):
            self.verify_one(f.KEY_DER, b"invalid DER", f.MESSAGE, f.KEY_ID)

    def test_actual_wrong_curve_is_rejected_by_mature_backend(self):
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.hazmat.primitives import hashes, serialization
        key = ec.derive_private_key(1, ec.SECP384R1())
        der = key.public_key().public_bytes(serialization.Encoding.DER,
                                            serialization.PublicFormat.SubjectPublicKeyInfo)
        sig = key.sign(f.MESSAGE, ec.ECDSA(hashes.SHA256()))
        with self.assertRaises(self.failures):
            self.verify_one(der, sig, f.MESSAGE, f.KEY_ID)


def check_sdk_environment():
    lock = json.loads((TOOLS / "tuf_probe/requirements.lock").read_text())
    expected = {w["name"].replace("_", "-").lower(): w["version"] for w in lock["wheels"]}
    actual = {d.metadata["Name"].replace("_", "-").lower(): d.version
              for d in importlib.metadata.distributions()}
    if actual != expected or sys.version_info[:3] != (3, 13, 16):
        raise RuntimeError("original six-package runtime closure drift")
    if not sys.flags.isolated or not sys.dont_write_bytecode or not sys.pycache_prefix:
        raise RuntimeError("isolated/no-bytecode/new prefix required")
    if Path(sys.prefix).resolve() != (TOOLS / "tuf_probe/.venv").resolve():
        raise RuntimeError("use the original dedicated six-package environment")
    checks = TOOLS.parent / "plans/contract_foundation/.checks/ct259-20261105"
    if checks.resolve() not in Path(sys.pycache_prefix).resolve().parents:
        raise RuntimeError("use an owned empty bytecode prefix")
    allowed = {"PATH", "LC_ALL", "LANG", "LC_CTYPE", "TMPDIR", "__CF_USER_TEXT_ENCODING"}
    if not set(os.environ) <= allowed or os.environ.get("PATH") != "/usr/bin:/bin":
        raise RuntimeError("unexpected inherited environment")
    if os.environ.get("LC_ALL") != "C" or os.environ.get("LANG") != "C":
        raise RuntimeError("explicit locale required")
    if checks.resolve() not in Path(os.environ.get("TMPDIR", "")).resolve().parents:
        raise RuntimeError("owned TMPDIR required")
    encoding = os.environ.get("__CF_USER_TEXT_ENCODING")
    if encoding is not None and not (
        re.fullmatch(r"0x[0-9A-Fa-f]+:0x[0-9A-Fa-f]+:0x[0-9A-Fa-f]+", encoding)
        and int(encoding.split(":")[0], 16) == os.getuid()
    ):
        raise RuntimeError("unexpected CF user encoding")


if __name__ == "__main__":
    crypto = sys.argv[1:] == ["--crypto"]
    if sys.argv[1:] and not crypto:
        raise SystemExit("only the reviewed fixture --crypto phase is supported")
    if crypto:
        _CRYPTO_SELECTED = True
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(CryptoTests if crypto else PolicyTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
