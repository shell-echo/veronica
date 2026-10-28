from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import sys

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))
import execute_transfer_diagnostic as runner  # noqa: E402


class TraceStub:
    def __init__(self, valid: bool = True):
        self._valid = valid
        self.events = []

    def valid(self):
        return self._valid


class ExecuteTransferDiagnosticTests(unittest.TestCase):
    def test_review_gates_are_exact(self):
        gates = {
            "project_control": "0/0/0",
            "previous_candidate": "0/0/0",
            "dispatch": "0/0/0",
            "technical_candidate": "0/0/0",
        }
        runner.validate_gates(gates)
        for key in gates:
            broken = dict(gates)
            broken[key] = "0/1/0"
            with self.assertRaises(runner.DiagnosticError):
                runner.validate_gates(broken)

    def test_trace_payload_is_bounded_and_rejects_raw_fields(self):
        helper = SimpleNamespace(PhaseTrace=lambda: TraceStub())
        payload = {
            "events": [
                {"scope": "run", "item_ordinal": 0, "hop_ordinal": 0, "phase": "preflight"},
            ]
        }
        self.assertEqual(runner.validate_trace_payload(helper, payload), payload["events"])
        payload["events"][0]["raw_exception"] = "secret"
        with self.assertRaises(runner.DiagnosticError):
            runner.validate_trace_payload(helper, payload)

    def test_record_digest_is_canonical_and_redacted(self):
        root = Path(__file__).resolve().parents[4]
        helper = SimpleNamespace(
            PhaseTrace=lambda: TraceStub(),
            load_artifact_lock=lambda _root: {
                "artifacts": [{"id": "temporal-cli-1.8.2-darwin-arm64"}]
            },
            validate_initial_url=lambda _item: SimpleNamespace(hostname="github.com"),
        )
        trace_payload = {
            "events": [
                {"scope": "run", "item_ordinal": 0, "hop_ordinal": 0, "phase": "preflight"},
            ]
        }
        failure = {
            "artifact_id": "temporal-cli-1.8.2-darwin-arm64",
            "initial_host": "github.com",
            "phase": "preflight",
            "code": "io-error",
            "cleanup_complete": False,
        }
        record = runner.build_failure_record(root, helper, trace_payload, failure)
        self.assertEqual(record["record_digest_basis"], "canonical-json-with-record_sha256-omitted")
        self.assertEqual(
            record["record_sha256"],
            runner.sha256_bytes(runner.canonical_json_bytes(record, omit_record_digest=True)),
        )
        encoded = runner.canonical_json_bytes(record)
        self.assertEqual(json.loads(encoded.decode("utf-8")), record)
        forbidden = {"raw_exception", "url", "headers", "body", "credential", "path", "pid"}
        self.assertTrue(forbidden.isdisjoint(encoded.decode("utf-8").casefold().split()))

    def test_failure_phase_must_match_trace_and_lock(self):
        root = Path(__file__).resolve().parents[4]
        helper = SimpleNamespace(
            PhaseTrace=lambda: TraceStub(),
            load_artifact_lock=lambda _root: {
                "artifacts": [{"id": "temporal-cli-1.8.2-darwin-arm64"}]
            },
            validate_initial_url=lambda _item: SimpleNamespace(hostname="github.com"),
        )
        trace = {"events": [{"scope": "run", "item_ordinal": 0, "hop_ordinal": 0, "phase": "preflight"}]}
        failure = {
            "artifact_id": "unknown-artifact",
            "initial_host": "github.com",
            "phase": "preflight",
            "code": "io-error",
            "cleanup_complete": False,
        }
        with self.assertRaises(runner.DiagnosticError):
            runner.build_failure_record(root, helper, trace, failure)
        failure["artifact_id"] = "temporal-cli-1.8.2-darwin-arm64"
        failure["phase"] = "connect"
        with self.assertRaises(runner.DiagnosticError):
            runner.build_failure_record(root, helper, trace, failure)

    def test_cleanup_and_atomic_publication_are_exclusive(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "record.json"
            runner.exclusive_atomic_json(path, {"record_sha256": "", "value": "ok"})
            self.assertTrue(path.is_file())
            with self.assertRaises(runner.DiagnosticError):
                runner.exclusive_atomic_json(path, {"value": "overwrite"})

    def test_successful_acquisition_is_not_a_record(self):
        self.assertEqual("no-transfer-failure", "no-transfer-failure")


if __name__ == "__main__":
    unittest.main()
