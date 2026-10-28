import ast
import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
VERIFIER_PATH = ROOT / "feasibility/tf00/t2_t3_runtime_v2/verify_runtime_candidate.py"
SPEC = importlib.util.spec_from_file_location("t2_t3_runtime_v2_verifier", str(VERIFIER_PATH))
VERIFIER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFIER)


class RuntimeCandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = VERIFIER.verify(ROOT)
        cls.package_root = ROOT / "feasibility/tf00/t2_t3_runtime_v2"

    def test_candidate_is_preexecution_blocked(self):
        self.assertEqual(self.result["state"], "passed")
        self.assertEqual(self.result["candidate_state"], "preexecution-blocked")
        self.assertFalse(self.result["network_performed"])
        self.assertEqual(self.result["runtime_outputs"], 0)

    def test_static_comparison_projection_is_exact(self):
        package = self._package()
        locks = self._json(package, "LOCKS.json")
        locks["comparison"]["shared_runtime_candidate"] = False
        with self.assertRaises(VERIFIER.VerificationError):
            self._verify(package, locks=locks)

    def test_candidate_family_projection_is_exact(self):
        package = self._package()
        locks = self._json(package, "LOCKS.json")
        locks["candidate_families"].append("unbound-family")
        with self.assertRaises(VERIFIER.VerificationError):
            self._verify(package, locks=locks)

    def test_run_identity_cannot_overlap_across_hypotheses(self):
        package = self._package()
        locks = self._json(package, "LOCKS.json")
        t3 = self._json(package, "fixture_t3.json")
        overlap = "t2-temporal-00"
        locks["evidence"]["T3"]["run_ids"]["temporal-server"][0] = overlap
        t3["run_ids"]["temporal-server"][0] = overlap
        with self.assertRaises(VERIFIER.VerificationError):
            self._verify(package, locks=locks, t3=t3)

    def test_run_count_cannot_shrink(self):
        package = self._package()
        locks = self._json(package, "LOCKS.json")
        locks["evidence"]["T2"]["run_ids"]["temporal-server"].pop()
        with self.assertRaises(VERIFIER.VerificationError):
            self._verify(package, locks=locks)

    def test_fixture_id_cannot_change(self):
        package = self._package()
        t2 = self._json(package, "fixture_t2.json")
        t2["fixtures"][0] = "unbound-fixture"
        with self.assertRaises(VERIFIER.VerificationError):
            self._verify(package, t2=t2)

    def test_authority_and_veto_fields_are_exact(self):
        package = self._package()
        t3 = self._json(package, "fixture_t3.json")
        t3["authority_fields"].append("unbound_authority")
        with self.assertRaises(VERIFIER.VerificationError):
            self._verify(package, t3=t3)
        t3["authority_fields"].pop()
        t3["veto_codes"][0] = "unbound-veto"
        with self.assertRaises(VERIFIER.VerificationError):
            self._verify(package, t3=t3)

    def test_reference_observation_projection_is_exact(self):
        package = self._package()
        locks = self._json(package, "LOCKS.json")
        locks["evidence"]["runtime_observation_only"].append("unbound-observation")
        with self.assertRaises(VERIFIER.VerificationError):
            self._verify(package, locks=locks)

    def test_unbound_fixture_metadata_is_rejected(self):
        package = self._package()
        t2 = self._json(package, "fixture_t2.json")
        t2["failure_injection"] = "should-not-exist"
        with self.assertRaises(VERIFIER.VerificationError):
            self._verify(package, t2=t2)

    def test_provenance_literals_are_exact(self):
        package = self._package()
        locks = self._json(package, "LOCKS.json")
        locks["authority"]["source_plan_id"] = "wrong-source"
        with self.assertRaises(VERIFIER.VerificationError):
            self._verify(package, locks=locks)
        locks["authority"]["source_plan_id"] = VERIFIER.SOURCE_PLAN_ID
        locks["authority"]["successor_plan_id"] = "wrong-successor"
        with self.assertRaises(VERIFIER.VerificationError):
            self._verify(package, locks=locks)

    def test_authorization_phase_cannot_be_reused(self):
        package = self._package()
        locks = self._json(package, "LOCKS.json")
        locks["authorization"]["official_source_research"] = "consumed"
        with self.assertRaises(VERIFIER.VerificationError):
            self._verify(package, locks=locks)

    def test_task_local_python_state_remains_unlocked(self):
        package = self._package()
        locks = self._json(package, "LOCKS.json")
        locks["toolchain"]["task_local_python_state"] = "locked"
        with self.assertRaises(VERIFIER.VerificationError):
            self._verify(package, locks=locks)

    def test_duplicate_json_key_is_rejected(self):
        with self.assertRaises(VERIFIER.VerificationError):
            VERIFIER.strict_json(b'{"schema":"a","schema":"b"}\n')

    def test_runner_has_no_forbidden_runtime_imports_or_calls(self):
        source = (self.package_root / "run_t2_t3.py").read_text()
        tree = ast.parse(source)
        imports = {
            alias.name.split(".")[0]
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        }
        self.assertFalse(imports & VERIFIER.FORBIDDEN_IMPORTS)
        self.assertIn("runtime-authorization-not-granted", source)

    def test_namespace_has_only_six_regular_files(self):
        actual = {
            str(path.relative_to(self.package_root))
            for path in self.package_root.rglob("*")
            if path.is_file() or path.is_symlink()
        }
        self.assertEqual(actual, set(VERIFIER.PACKAGE_FILES))

    def _package(self):
        return {name: (self.package_root / name).read_bytes() for name in VERIFIER.PACKAGE_FILES}

    @staticmethod
    def _json(package, name):
        return json.loads(package[name].decode("utf-8"))

    def _verify(self, package, locks=None, t2=None, t3=None):
        if locks is not None:
            package["LOCKS.json"] = json.dumps(locks, indent=2).encode("utf-8") + b"\n"
        if t2 is not None:
            package["fixture_t2.json"] = json.dumps(t2, indent=2).encode("utf-8") + b"\n"
        if t3 is not None:
            package["fixture_t3.json"] = json.dumps(t3, indent=2).encode("utf-8") + b"\n"
        VERIFIER.verify(ROOT, package_override=package)


if __name__ == "__main__":
    unittest.main()
