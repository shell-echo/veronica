import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path


PACKAGE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("successor_verify", PACKAGE / "verify_runtime_unit.py")
assert spec is not None and spec.loader is not None
verifier = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = verifier
spec.loader.exec_module(verifier)


class VerifierUnitTests(unittest.TestCase):
    @staticmethod
    def complete_events():
        events = [{"scope": "run", "item_ordinal": 0, "hop_ordinal": 0, "phase": "preflight"}]
        for ordinal in range(7):
            phases = (
                [(0, "connect"), (0, "request"), (0, "response-headers"), (0, "redirect-validation"),
                 (1, "connect"), (1, "request"), (1, "response-headers"), (1, "response-body"), (1, "artifact-validation")]
                if ordinal == 0
                else [(0, "connect"), (0, "request"), (0, "response-headers"), (0, "response-body"), (0, "artifact-validation")]
            )
            events.extend({"scope": "artifact", "item_ordinal": ordinal, "hop_ordinal": hop, "phase": phase} for hop, phase in phases)
        for ordinal in range(2):
            events.extend(
                [
                    {"scope": "archive", "item_ordinal": ordinal, "hop_ordinal": 0, "phase": "archive-inspection"},
                    {"scope": "archive", "item_ordinal": ordinal, "hop_ordinal": 0, "phase": "archive-extraction"},
                ]
            )
        events.extend(
            [
                {"scope": "runtime", "item_ordinal": 0, "hop_ordinal": 0, "phase": "runtime-probe"},
                {"scope": "dependency", "item_ordinal": 0, "hop_ordinal": 0, "phase": "dependency-probe"},
                {"scope": "cleanup", "item_ordinal": 0, "hop_ordinal": 0, "phase": "cleanup"},
            ]
        )
        return events

    @classmethod
    def valid_observation(cls):
        artifacts = []
        for artifact_id in verifier.EXPECTED_ARTIFACT_IDS:
            size, digest, host, redirects = verifier.EXPECTED_ARTIFACTS[artifact_id]
            artifacts.append(
                {
                    "artifact_id": artifact_id,
                    "final_host": "release-assets.githubusercontent.com" if redirects else host,
                    "final_path": verifier.EXPECTED_FINAL_PATHS[artifact_id],
                    "initial_host": host,
                    "redirect_count": redirects,
                    "sha256": digest,
                    "size": size,
                }
            )
        document = {
            "artifacts": artifacts,
            "bindings": {
                "acceptance_authority": verifier.BOUND_VALUES[2],
                "acceptance_record_digest": verifier.BOUND_VALUES[4],
                "acceptance_record_identity": verifier.BOUND_VALUES[3],
                "artifact_lock_digest": "sha256:" + verifier.ARTIFACT_LOCK_SHA256,
                "blueprint_digest": verifier.BOUND_VALUES[1],
                "blueprint_revision": verifier.BOUND_VALUES[0],
                "f1_families": {"T2": ["temporal-server", "python-state-machine-reference"], "T3": ["temporal-server", "python-state-machine-reference"]},
            },
            "cleanup": {"artifact_process_groups_empty": True, "child_invocations": 7, "global_state_unchanged": True, "listener_snapshot_unchanged": True, "scratch_removed": True, "service_command_executed": False},
            "commands": [{"id": command_id, "exit_code": 0, "output_digest": "sha256:" + "0" * 64} for command_id in verifier.EXPECTED_COMMANDS],
            "deviations": [],
            "environment": {"architecture": "arm64", "effective_user": "non-root", "host_os": "Darwin", "host_os_release": "synthetic"},
            "extraction": [{"artifact_id": artifact_id, "expanded_bytes": 1, "member_count": 1} for artifact_id in verifier.EXPECTED_ARTIFACT_IDS[:2]],
            "observation_digest_basis": verifier.OBSERVATION_DIGEST_BASIS,
            "observation_kind": "tf00-f3b1-runtime-version-inspection-v1",
            "phases": {"events": cls.complete_events(), "failures": []},
            "provenance": {
                "namespace": verifier.SUCCESSOR_NAMESPACE,
                "contract_id": "tf00-f3b1-successor-failure-phase-v4",
                "helper_sha256": "a" * 64,
                "contract_sha256": "b" * 64,
                "runtime_lock_sha256": "c" * 64,
                "verifier_sha256": "d" * 64,
                "tests_sha256": {"tests/test_acquire_runtime.py": "e" * 64, "tests/test_verify_runtime_unit.py": "f" * 64},
                "artifact_lock_sha256": verifier.ARTIFACT_LOCK_SHA256,
            },
            "schema_version": 1,
            "versions": verifier.EXPECTED_VERSIONS,
        }
        document["observation_sha256"] = verifier.observation_digest(document)
        return document

    def test_phase_graph_accepts_redirect_hop(self):
        verifier.validate_phase_events(self.complete_events())

    def test_observation_digest_is_canonical(self):
        document = {"observation_digest_basis": verifier.OBSERVATION_DIGEST_BASIS, "value": "x"}
        digest = verifier.observation_digest(document)
        document["observation_sha256"] = digest
        self.assertEqual(verifier.observation_digest(document), digest)

    def test_unknown_phase_fails_closed(self):
        with self.assertRaises(verifier.VerificationError):
            events = self.complete_events()
            events[1]["phase"] = "dns"
            verifier.validate_phase_events(events)

    def test_phase_skip_duplicate_and_archive_gap_fail_closed(self):
        for mutate in (
            lambda events: events.__setitem__(2, {**events[2], "phase": "response-headers"}),
            lambda events: events.__setitem__(6, {**events[6], "hop_ordinal": 0}),
            lambda events: events.__setitem__(-3, {**events[-3], "scope": "dependency"}),
        ):
            events = self.complete_events()
            mutate(events)
            with self.assertRaises(verifier.VerificationError):
                verifier.validate_phase_events(events)

    def test_observation_digest_and_provenance_shape_reject_mismatch(self):
        document = {
            "artifacts": [], "bindings": {}, "cleanup": {}, "commands": [], "deviations": [], "environment": {},
            "extraction": [], "observation_digest_basis": verifier.OBSERVATION_DIGEST_BASIS,
            "observation_kind": "tf00-f3b1-runtime-version-inspection-v1", "observation_sha256": "sha256:" + "0" * 64,
            "phases": {"events": self.complete_events(), "failures": []}, "provenance": {}, "schema_version": 1, "versions": {},
        }
        with self.assertRaises(verifier.VerificationError):
            verifier.verify_observation((json.dumps(document, indent=2, sort_keys=True) + "\n").encode(), contents={})

    def test_valid_observation_rejects_digest_lock_and_cleanup_drift(self):
        document = self.valid_observation()
        contents = {
            "acquire_runtime.py": b"a\n",
            "FAILURE_PHASE_CONTRACT.md": b"b\n",
            "RUNTIME_LOCK.md": b"c\n",
            "verify_runtime_unit.py": b"d\n",
            "tests/test_acquire_runtime.py": b"e\n",
            "tests/test_verify_runtime_unit.py": b"f\n",
        }
        document["provenance"] = verifier._expected_provenance(contents)
        document["observation_sha256"] = verifier.observation_digest(document)
        verifier.verify_observation(verifier.canonical_json_bytes(document), contents=contents)
        for mutate in (
            lambda value: value.__setitem__("observation_sha256", "sha256:" + "0" * 64),
            lambda value: value["provenance"].__setitem__("helper_sha256", "0" * 64),
            lambda value: value["provenance"].__setitem__("contract_sha256", "0" * 64),
            lambda value: value["provenance"].__setitem__("runtime_lock_sha256", "0" * 64),
            lambda value: value["provenance"].__setitem__("verifier_sha256", "0" * 64),
            lambda value: value["provenance"]["tests_sha256"].__setitem__("tests/test_acquire_runtime.py", "0" * 64),
            lambda value: value["provenance"]["tests_sha256"].__setitem__("tests/test_verify_runtime_unit.py", "0" * 64),
            lambda value: value["provenance"].__setitem__("artifact_lock_sha256", "0" * 64),
            lambda value: value["bindings"].__setitem__("artifact_lock_digest", "sha256:" + "0" * 64),
            lambda value: value["cleanup"].__setitem__("scratch_removed", False),
            lambda value: value["phases"]["failures"].append({"artifact_id": None, "initial_host": None, "phase": "response-body", "code": "io-error", "cleanup_complete": False}),
        ):
            candidate = json.loads(json.dumps(document))
            mutate(candidate)
            if candidate.get("observation_sha256") != "sha256:" + "0" * 64:
                candidate["observation_sha256"] = verifier.observation_digest(candidate)
            with self.assertRaises(verifier.VerificationError):
                verifier.verify_observation(verifier.canonical_json_bytes(candidate), contents=contents)

    def test_exit_code_bool_and_malformed_shapes_fail_closed(self):
        document = self.valid_observation()
        contents = {
            "acquire_runtime.py": b"a\n",
            "FAILURE_PHASE_CONTRACT.md": b"b\n",
            "RUNTIME_LOCK.md": b"c\n",
            "verify_runtime_unit.py": b"d\n",
            "tests/test_acquire_runtime.py": b"e\n",
            "tests/test_verify_runtime_unit.py": b"f\n",
        }
        document["provenance"] = verifier._expected_provenance(contents)
        document["observation_sha256"] = verifier.observation_digest(document)
        for mutate in (
            lambda value: value["commands"][0].__setitem__("exit_code", False),
            lambda value: value.__setitem__("artifacts", [None] * 7),
            lambda value: value.__setitem__("commands", [None] * 7),
            lambda value: value.__setitem__("environment", []),
            lambda value: value.__setitem__("extraction", [None, None]),
        ):
            candidate = json.loads(json.dumps(document))
            mutate(candidate)
            candidate["observation_sha256"] = verifier.observation_digest(candidate)
            with self.assertRaises(verifier.VerificationError):
                verifier.verify_observation(verifier.canonical_json_bytes(candidate), contents=contents)

    def test_no_git_exact_tree_projection_is_static_only(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package = root / verifier.SUCCESSOR_NAMESPACE
            package.mkdir(parents=True)
            (package / "tests").mkdir()
            for relative in verifier.STATIC_FILES:
                shutil.copy2(PACKAGE / relative, package / relative)
            contents = verifier.exact_tree(root, expect_observation=False)
        self.assertEqual(set(contents), set(verifier.STATIC_FILES))
        self.assertNotIn(verifier.OBSERVATION, contents)

    def test_stale_observation_is_rejected_by_exact_tree(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package = root / verifier.SUCCESSOR_NAMESPACE
            package.mkdir(parents=True)
            (package / "tests").mkdir()
            for relative in verifier.STATIC_FILES:
                shutil.copy2(PACKAGE / relative, package / relative)
            (package / verifier.OBSERVATION).write_text("{}\n", encoding="utf-8")
            with self.assertRaises(verifier.VerificationError):
                verifier.exact_tree(root, expect_observation=False)

    def test_artifact_lock_byte_drift_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            lock = Path(temporary) / "feasibility/tf00/f3/artifacts.lock.json"
            lock.parent.mkdir(parents=True)
            source = PACKAGE.parents[2] / "feasibility/tf00/f3/artifacts.lock.json"
            data = bytearray(source.read_bytes())
            data[-2] = ord("0") if data[-2] != ord("0") else ord("1")
            lock.write_bytes(data)
            with self.assertRaises(verifier.VerificationError):
                verifier._verify_artifact_lock(Path(temporary))

    def test_cleanup_boolean_scalars_reject_numeric_aliases(self):
        document = self.valid_observation()
        contents = {
            "acquire_runtime.py": b"a\n",
            "FAILURE_PHASE_CONTRACT.md": b"b\n",
            "RUNTIME_LOCK.md": b"c\n",
            "verify_runtime_unit.py": b"d\n",
            "tests/test_acquire_runtime.py": b"e\n",
            "tests/test_verify_runtime_unit.py": b"f\n",
        }
        document["provenance"] = verifier._expected_provenance(contents)
        document["observation_sha256"] = verifier.observation_digest(document)
        for key, value in (("artifact_process_groups_empty", 1), ("global_state_unchanged", 1), ("listener_snapshot_unchanged", 1), ("scratch_removed", 1), ("service_command_executed", 0)):
            candidate = json.loads(json.dumps(document))
            candidate["cleanup"][key] = value
            candidate["observation_sha256"] = verifier.observation_digest(candidate)
            with self.assertRaises(verifier.VerificationError):
                verifier.verify_observation(verifier.canonical_json_bytes(candidate), contents=contents)


if __name__ == "__main__":
    unittest.main()
