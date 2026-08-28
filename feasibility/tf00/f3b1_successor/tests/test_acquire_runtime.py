import importlib.util
import json
import sys
import unittest
from pathlib import Path


PACKAGE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("successor_acquire", PACKAGE / "acquire_runtime.py")
assert spec is not None and spec.loader is not None
acquire = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = acquire
spec.loader.exec_module(acquire)


class PhaseTraceTests(unittest.TestCase):
    def test_complete_graph_accepts_redirect_and_new_items(self):
        trace = acquire.PhaseTrace()
        trace.emit("run", 0, 0, "preflight")
        trace.register_item("artifact", 0, "temporal-cli-1.8.2-darwin-arm64", "github.com")
        trace.emit("artifact", 0, 0, "connect")
        trace.emit("artifact", 0, 0, "request")
        trace.emit("artifact", 0, 0, "response-headers")
        trace.emit("artifact", 0, 0, "redirect-validation")
        trace.emit("artifact", 0, 1, "connect")
        trace.emit("artifact", 0, 1, "request")
        trace.emit("artifact", 0, 1, "response-headers")
        trace.emit("artifact", 0, 1, "response-body")
        trace.emit("artifact", 0, 1, "artifact-validation")
        for ordinal in range(1, 7):
            trace.register_item("artifact", ordinal, f"artifact-{ordinal}", "files.pythonhosted.org")
            for phase in ("connect", "request", "response-headers", "response-body", "artifact-validation"):
                trace.emit("artifact", ordinal, 0, phase)
        for ordinal in range(2):
            trace.register_item("archive", ordinal, f"archive-{ordinal}", "files.pythonhosted.org")
            trace.emit("archive", ordinal, 0, "archive-inspection")
            trace.emit("archive", ordinal, 0, "archive-extraction")
        trace.register_item("runtime", 0, None, None)
        trace.emit("runtime", 0, 0, "runtime-probe")
        trace.register_item("dependency", 0, None, None)
        trace.emit("dependency", 0, 0, "dependency-probe")
        trace.register_item("cleanup", 0, None, None)
        trace.emit("cleanup", 0, 0, "cleanup")
        self.assertTrue(trace.valid())
        acquire.validate_complete_phase_trace(trace)

    def test_invalid_back_edge_skip_and_second_redirect_fail_closed(self):
        trace = acquire.PhaseTrace()
        trace.emit("run", 0, 0, "preflight")
        trace.register_item("artifact", 0, "a", "github.com")
        trace.emit("artifact", 0, 0, "connect")
        trace.emit("artifact", 0, 0, "request")
        trace.emit("artifact", 0, 0, "response-headers")
        with self.assertRaises(acquire.PhaseTraceError):
            trace.emit("artifact", 0, 0, "connect")
        trace = acquire.PhaseTrace()
        trace.emit("run", 0, 0, "preflight")
        trace.register_item("artifact", 0, "a", "github.com")
        trace.emit("artifact", 0, 0, "connect")
        trace.emit("artifact", 0, 0, "request")
        trace.emit("artifact", 0, 0, "response-headers")
        trace.emit("artifact", 0, 0, "redirect-validation")
        trace.emit("artifact", 0, 1, "connect")
        with self.assertRaises(acquire.PhaseTraceError):
            trace.emit("artifact", 0, 1, "redirect-validation")
        trace = acquire.PhaseTrace()
        trace.emit("run", 0, 0, "preflight")
        with self.assertRaises(acquire.PhaseTraceError):
            trace.emit("runtime", 0, 0, "runtime-probe")

    def test_failure_record_redacts_exception_text(self):
        trace = acquire.PhaseTrace()
        trace.emit("run", 0, 0, "preflight")
        trace.register_item("artifact", 0, "temporal-cli", "github.com")
        trace.emit("artifact", 0, 0, "connect")
        trace.fail("io-error", "https://secret.example/signed?token=hidden Authorization: token response body")
        record = trace.failures[0]
        self.assertEqual(
            set(record),
            {"artifact_id", "initial_host", "phase", "code", "cleanup_complete"},
        )
        self.assertEqual(record["artifact_id"], "temporal-cli")
        self.assertEqual(record["initial_host"], "github.com")
        self.assertNotIn("secret", json.dumps(record))
        self.assertNotIn("Authorization", json.dumps(record))
        self.assertNotIn("response body", json.dumps(record))

    def test_all_failure_codes_are_bounded(self):
        for code in acquire.FAILURE_CODES:
            trace = acquire.PhaseTrace()
            trace.emit("run", 0, 0, "preflight")
            trace.fail(code, "raw exception /private/tmp/secret")
            self.assertEqual(trace.failures[0]["code"], code)
            self.assertNotIn("raw", json.dumps(trace.failures))


class ObservationDigestTests(unittest.TestCase):
    def test_digest_basis_omits_only_self_digest(self):
        document = {"observation_digest_basis": acquire.OBSERVATION_DIGEST_BASIS, "value": "x"}
        digest = acquire.observation_digest(document)
        document["observation_sha256"] = digest
        self.assertEqual(acquire.observation_digest(document), digest)


if __name__ == "__main__":
    unittest.main()
