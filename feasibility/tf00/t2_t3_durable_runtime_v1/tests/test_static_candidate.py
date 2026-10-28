import ast
import copy
import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
VERIFIER_PATH = ROOT / "feasibility/tf00/t2_t3_durable_runtime_v1/verify_static_candidate.py"
SPEC = importlib.util.spec_from_file_location("t2_t3_static_verifier", str(VERIFIER_PATH))
VERIFIER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFIER)


class StaticCandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package, cls.upstream = VERIFIER.filesystem_projection(ROOT)

    def manifest(self):
        return json.loads(self.package["CANDIDATE_MANIFEST.json"].decode("utf-8"))

    def projection_with_manifest(self, manifest):
        package = dict(self.package)
        package["CANDIDATE_MANIFEST.json"] = (
            json.dumps(manifest, ensure_ascii=True, indent=2).encode("utf-8") + b"\n"
        )
        return package

    def test_current_projection_passes_without_runtime_output(self):
        result = VERIFIER.verify_projection(self.package, self.upstream)
        self.assertEqual(result["state"], "passed")
        self.assertEqual(result["candidate_state"], "preexecution-blocked")
        self.assertFalse(result["network_performed"])
        self.assertEqual(result["runtime_outputs"], 0)

    def test_duplicate_json_key_is_rejected(self):
        with self.assertRaises(VERIFIER.VerificationError):
            VERIFIER.strict_json(b'{"schema":"a","schema":"b"}\n')

    def test_t2_and_t3_run_identity_overlap_is_rejected(self):
        manifest = self.manifest()
        manifest["hypotheses"]["T3"]["candidate_run_ids"]["temporal-server"][0] = "t2-temporal-00"
        with self.assertRaisesRegex(VERIFIER.VerificationError, "evidence identity drift"):
            VERIFIER.verify_projection(self.projection_with_manifest(manifest), self.upstream)

    def test_reference_cannot_be_promoted_to_mature_pass(self):
        manifest = self.manifest()
        manifest["reference_candidate"]["mature_pass_eligible"] = True
        with self.assertRaisesRegex(VERIFIER.VerificationError, "reference candidate lock drift"):
            VERIFIER.verify_projection(self.projection_with_manifest(manifest), self.upstream)

    def test_runtime_authorization_cannot_be_granted_in_static_manifest(self):
        manifest = self.manifest()
        manifest["authorization"]["runtime"] = "granted"
        with self.assertRaisesRegex(VERIFIER.VerificationError, "authorization state drift"):
            VERIFIER.verify_projection(self.projection_with_manifest(manifest), self.upstream)

    def test_non_loopback_listener_is_rejected(self):
        manifest = self.manifest()
        manifest["mature_candidate"]["topology"]["listeners"][0]["host"] = "0.0.0.0"
        with self.assertRaisesRegex(VERIFIER.VerificationError, "topology or resource envelope drift"):
            VERIFIER.verify_projection(self.projection_with_manifest(manifest), self.upstream)

    def test_python_compatibility_blocker_cannot_be_removed(self):
        manifest = self.manifest()
        manifest["preexecution_blockers"].remove("task-local-python-at-least-3.10-not-locked")
        with self.assertRaisesRegex(VERIFIER.VerificationError, "preexecution blocker set drift"):
            VERIFIER.verify_projection(self.projection_with_manifest(manifest), self.upstream)

    def test_reference_source_tamper_is_rejected(self):
        package = dict(self.package)
        package["reference_boundary.py"] += b"# drift\n"
        with self.assertRaisesRegex(VERIFIER.VerificationError, "content digest mismatch"):
            VERIFIER.verify_projection(package, self.upstream)

    def test_license_and_security_lock_drift_is_rejected(self):
        manifest = self.manifest()
        manifest["mature_candidate"]["cli"]["license"] = "PROPRIETARY"
        manifest["mature_candidate"]["cli"]["public_github_advisories_observed"] = ["GHSA-drift"]
        with self.assertRaisesRegex(VERIFIER.VerificationError, "component lock drift"):
            VERIFIER.verify_projection(self.projection_with_manifest(manifest), self.upstream)

    def test_official_source_inventory_cannot_be_removed(self):
        manifest = self.manifest()
        manifest["official_sources"] = []
        with self.assertRaisesRegex(VERIFIER.VerificationError, "official source inventory drift"):
            VERIFIER.verify_projection(self.projection_with_manifest(manifest), self.upstream)

    def test_duplicate_override_argv_is_rejected(self):
        manifest = self.manifest()
        argv = manifest["mature_candidate"]["topology"]["command_argv"]
        argv.extend(["--ip", "0.0.0.0", "--db-filename", "/Users/shared/foreign.sqlite"])
        with self.assertRaisesRegex(VERIFIER.VerificationError, "topology or resource envelope drift"):
            VERIFIER.verify_projection(self.projection_with_manifest(manifest), self.upstream)

    def test_schema_and_migration_lock_cannot_be_removed(self):
        manifest = self.manifest()
        manifest["mature_candidate"]["topology"]["persistence"]["schema_lock"] = {}
        with self.assertRaisesRegex(VERIFIER.VerificationError, "topology or resource envelope drift"):
            VERIFIER.verify_projection(self.projection_with_manifest(manifest), self.upstream)

    def test_authority_and_separation_rules_cannot_be_weakened(self):
        manifest = self.manifest()
        manifest["comparison"]["separate_observation_required"] = False
        manifest["comparison"]["f1_pass_rule"] = "reference-alone-pass"
        with self.assertRaisesRegex(VERIFIER.VerificationError, "comparison or separation rule drift"):
            VERIFIER.verify_projection(self.projection_with_manifest(manifest), self.upstream)

    def test_migration_fixture_tamper_is_rejected(self):
        package = dict(self.package)
        migration = json.loads(package["MIGRATION_FIXTURE.json"].decode("utf-8"))
        migration["target"]["identity"] = "unreviewed-v3"
        package["MIGRATION_FIXTURE.json"] = (
            json.dumps(migration, ensure_ascii=True, indent=2).encode("utf-8") + b"\n"
        )
        with self.assertRaisesRegex(VERIFIER.VerificationError, "content digest mismatch"):
            VERIFIER.verify_projection(package, self.upstream)

    def test_synchronized_migration_semantic_drift_is_rejected(self):
        package = dict(self.package)
        manifest = self.manifest()
        migration = json.loads(package["MIGRATION_FIXTURE.json"].decode("utf-8"))
        migration["target"]["checkpoint_schema"] = "unreviewed-v3"
        migration["transition"]["handoff"] = "skip-authoritative-watermark"
        data = json.dumps(migration, ensure_ascii=True, indent=2).encode("utf-8") + b"\n"
        package["MIGRATION_FIXTURE.json"] = data
        manifest["content_digests"]["MIGRATION_FIXTURE.json"] = VERIFIER.sha256(data)
        manifest["mature_candidate"]["migration_boundary"]["fixture_sha256"] = VERIFIER.sha256(data)
        package["CANDIDATE_MANIFEST.json"] = (
            json.dumps(manifest, ensure_ascii=True, indent=2).encode("utf-8") + b"\n"
        )
        with self.assertRaisesRegex(VERIFIER.VerificationError, "migration fixture drift"):
            VERIFIER.verify_projection(package, self.upstream)

    def test_operational_identity_and_envelope_are_exact(self):
        manifest = self.manifest()
        manifest["mature_candidate"]["selected_executable"] = "/usr/bin/evil-temporal"
        manifest["mature_candidate"]["topology"]["resource_envelope"]["aggregate_minutes"] = 999
        with self.assertRaisesRegex(VERIFIER.VerificationError, "selected executable drift"):
            VERIFIER.verify_projection(self.projection_with_manifest(manifest), self.upstream)

    def test_authority_and_consumed_static_authorizations_are_exact(self):
        manifest = self.manifest()
        manifest["authority"]["plan_id"] = "unreviewed-plan"
        manifest["authorization"]["official_source_research"] = "not-granted"
        with self.assertRaisesRegex(VERIFIER.VerificationError, "authority lock drift"):
            VERIFIER.verify_projection(self.projection_with_manifest(manifest), self.upstream)

    def test_evidence_ids_are_exact_not_merely_distinct(self):
        manifest = self.manifest()
        manifest["hypotheses"]["T2"]["candidate_run_ids"]["temporal-server"] = ["x", "y", "z"]
        manifest["hypotheses"]["T2"]["observation_schema"] = "arbitrary-schema"
        with self.assertRaisesRegex(VERIFIER.VerificationError, "evidence identity drift"):
            VERIFIER.verify_projection(self.projection_with_manifest(manifest), self.upstream)

    def test_reference_validation_does_not_compile_or_execute_source(self):
        verifier_source = self.package["verify_static_candidate.py"].decode("utf-8")
        tree = ast.parse(verifier_source)
        forbidden = [
            node.func.id
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in {"compile", "exec"}
        ]
        self.assertEqual(forbidden, [])
        projection = VERIFIER.load_reference(self.package["reference_boundary.py"])
        self.assertFalse(projection["executable"])


if __name__ == "__main__":
    unittest.main()
