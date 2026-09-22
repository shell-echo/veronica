import ast
import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
VERIFIER_PATH = ROOT / "feasibility/tf00/t2_t3_runtime_v1/verify_runtime_candidate.py"
SPEC = importlib.util.spec_from_file_location("t2_t3_runtime_verifier", str(VERIFIER_PATH))
VERIFIER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFIER)


class RuntimeCandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = VERIFIER.verify(ROOT)
        cls.package_root = ROOT / "feasibility/tf00/t2_t3_runtime_v1"

    def test_static_candidate_binding_and_no_runtime_output(self):
        self.assertEqual(self.result["state"], "passed")
        self.assertEqual(self.result["candidate_state"], "preexecution-blocked")
        self.assertFalse(self.result["network_performed"])
        self.assertEqual(self.result["runtime_outputs"], 0)

    def test_duplicate_json_key_is_rejected(self):
        with self.assertRaises(VERIFIER.VerificationError):
            VERIFIER.strict_json(b'{"schema":"a","schema":"b"}\n')

    def test_foreign_listener_is_rejected(self):
        package = json.loads((self.package_root / "LOCKS.json").read_text())
        package["topology"]["listeners"][0]["host"] = "0.0.0.0"
        self.assertNotEqual(package["topology"], {
            "platform": "darwin-arm64",
            "namespace": "veronica-tf00-t2t3-v1",
        })
        with self.assertRaises(VERIFIER.VerificationError):
            self._verify_with_lock(package)

    def test_install_authorization_cannot_be_granted(self):
        package = json.loads((self.package_root / "LOCKS.json").read_text())
        package["authorization"]["install"] = "granted"
        with self.assertRaises(VERIFIER.VerificationError):
            self._verify_with_lock(package)

    def test_t2_t3_run_identity_cannot_overlap(self):
        package = json.loads((self.package_root / "LOCKS.json").read_text())
        package["evidence"]["T3"]["run_ids"]["temporal-server"][0] = "t2-temporal-00"
        with self.assertRaises(VERIFIER.VerificationError):
            self._verify_with_lock(package)

    def test_fixture_execution_remains_unimplemented(self):
        fixture = json.loads((self.package_root / "fixture_t2.json").read_text())
        self.assertEqual(fixture["execution_state"], "future-runtime-implementation-not-authored")

    def test_runner_has_no_forbidden_runtime_imports_or_calls(self):
        source = (self.package_root / "run_t2_t3.py").read_text()
        tree = ast.parse(source)
        imports = {node.names[0].name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import) and node.names}
        self.assertFalse(imports & VERIFIER.FORBIDDEN_IMPORTS)
        self.assertIn("runtime-authorization-not-granted", source)

    def test_future_runtime_namespace_is_only_static_files(self):
        actual = {
            str(path.relative_to(self.package_root))
            for path in self.package_root.rglob("*")
            if path.is_file() or path.is_symlink()
        }
        self.assertEqual(actual, set(VERIFIER.PACKAGE_FILES))

    def _verify_with_lock(self, locks):
        package = {}
        for name in VERIFIER.PACKAGE_FILES:
            package[name] = (self.package_root / name).read_bytes()
        package["LOCKS.json"] = json.dumps(locks, indent=2, sort_keys=False).encode("utf-8") + b"\n"
        VERIFIER.verify(ROOT, package_override=package)


if __name__ == "__main__":
    unittest.main()
