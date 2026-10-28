import importlib.util
import json
import os
import signal
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path


PACKAGE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("successor_acquire", PACKAGE / "acquire_runtime.py")
assert spec is not None and spec.loader is not None
acquire = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = acquire
spec.loader.exec_module(acquire)


class PhaseTraceTests(unittest.TestCase):
    def test_helper_disables_own_bytecode_writes(self):
        self.assertIs(acquire.sys.dont_write_bytecode, True)

    def test_guarded_execution_fails_closed_on_global_state_drift_without_observation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package = root / acquire.SUCCESSOR_NAMESPACE
            package.mkdir(parents=True)
            signatures = iter(("before", "after"))
            with (
                mock.patch.object(acquire, "check_environment"),
                mock.patch.object(acquire, "verify_pre_acquisition"),
                mock.patch.object(acquire, "load_artifact_lock", return_value={}),
                mock.patch.object(
                    acquire,
                    "perform_acquisition",
                    return_value=({}, mock.Mock(invocations=acquire.ACQUISITION_CHILD_INVOCATIONS)),
                ),
                mock.patch.object(acquire, "global_state_signature", side_effect=signatures),
            ):
                with self.assertRaisesRegex(acquire.AcquisitionError, "global cache or package state changed"):
                    acquire._execute_guarded(root)
            self.assertFalse((package / "RUNTIME_OBSERVATION.json").exists())

    def test_guarded_acquisition_failure_leaves_observation_absent(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package = root / acquire.SUCCESSOR_NAMESPACE
            package.mkdir(parents=True)
            signatures = iter(("same", "same"))
            failure = acquire.AcquisitionError("synthetic partial transfer")
            with (
                mock.patch.object(acquire, "check_environment"),
                mock.patch.object(acquire, "verify_pre_acquisition"),
                mock.patch.object(acquire, "load_artifact_lock", return_value={}),
                mock.patch.object(acquire, "perform_acquisition", side_effect=failure),
                mock.patch.object(acquire, "global_state_signature", side_effect=signatures),
            ):
                with self.assertRaisesRegex(acquire.AcquisitionError, "synthetic partial transfer"):
                    acquire._execute_guarded(root)
            self.assertFalse((package / "RUNTIME_OBSERVATION.json").exists())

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

    def test_deadline_interrupt_partial_and_protocol_mapping_is_sanitized(self):
        self.assertEqual(acquire.sanitized_failure_code(acquire.AcquisitionError("artifact deadline exceeded")), "deadline")
        self.assertEqual(acquire.sanitized_failure_code(TimeoutError("interrupted")), "deadline")
        self.assertEqual(acquire.sanitized_failure_code(acquire.AcquisitionError("partial transfer")), "validation-error")
        self.assertEqual(acquire.sanitized_failure_code(acquire.AcquisitionError("response header grammar mismatch")), "protocol-error")

    def test_stream_partial_transfer_removes_destination(self):
        class Response:
            def getheader(self, name):
                return {"Content-Length": "3", "Content-Encoding": None}[name]

            def read(self, _size):
                if not hasattr(self, "done"):
                    self.done = True
                    return b"ab"
                return b""

        response = Response()
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "artifact"
            with self.assertRaises(acquire.AcquisitionError):
                acquire.stream_verified_body(response, destination, 3, "0" * 64, acquire.time.monotonic() + 5)
            self.assertFalse(destination.exists())

    def test_stream_deadline_and_signal_interrupt_are_fail_closed(self):
        class Response:
            def getheader(self, name):
                return {"Content-Length": "1", "Content-Encoding": None}[name]

            def read(self, _size):
                return b"x"

        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaises(acquire.AcquisitionError):
                acquire.stream_verified_body(Response(), Path(temporary) / "artifact", 1, "0" * 64, acquire.time.monotonic() - 1)
        with self.assertRaises(acquire.AcquisitionError):
            with acquire.acquisition_signal_handlers():
                os.kill(os.getpid(), signal.SIGTERM)

    def test_failure_trace_contains_no_observation_payload(self):
        trace = acquire.PhaseTrace()
        trace.emit("run", 0, 0, "preflight")
        trace.fail("io-error", "raw /private/tmp/path")
        payload = trace.payload()
        self.assertTrue(payload["failures"])
        self.assertNotIn("observation", payload)


class ObservationDigestTests(unittest.TestCase):
    def test_digest_basis_omits_only_self_digest(self):
        document = {"observation_digest_basis": acquire.OBSERVATION_DIGEST_BASIS, "value": "x"}
        digest = acquire.observation_digest(document)
        document["observation_sha256"] = digest
        self.assertEqual(acquire.observation_digest(document), digest)


if __name__ == "__main__":
    unittest.main()
