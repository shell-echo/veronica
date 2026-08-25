from __future__ import annotations

import copy
import socket
import struct
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).absolute().parents[1]))

from postgres_experiment import (
    PORT,
    DatabaseCommandError,
    DatabaseProtocolError,
    QueryResult,
    WireClient,
    canonical_digest,
    checked_output_path,
    consumer_sql,
    decode_data_row,
    decode_error_response,
    execute_phases,
    reconcile_sql,
    record_json,
    recv_exact,
    require_sqlstate,
    resource_json,
    run_one,
    sql_literal,
)
from runner import RunOutcome, make_fault_schedule
from verify_database_unit import R24, T1_PASS, T4_PASS, canonical_digest as verifier_digest
from verify_database_unit import strict_json, verify_observation


SCHEMA_DIGEST = "sha256:" + "1" * 64
SOCKET_PATH = "/tmp/veronica-tf00-f2b2-fixture/socket/.s.PGSQL.65432"


def sample_run(hypothesis: str, index: int):
    fixtures = copy.deepcopy(T1_PASS if hypothesis == "T1" else T4_PASS)
    fixtures["execution_order"] = list(make_fault_schedule(20_260_825, index, 6))
    digest = canonical_digest(fixtures)
    return {
        "record": record_json(hypothesis, index, RunOutcome.PASS, None, digest),
        "fixtures": fixtures,
        "fixtures_digest": digest,
        "unix_socket": {"path": SOCKET_PATH, "namespace_port": PORT, "tcp_listener": False},
    }


def sample_observation():
    return {
        "schema_version": "tf00-f2b2-postgres-observation-v1",
        "inputs": copy.deepcopy(R24),
        "setup": {
            "artifact": {
                "url": "https://ftp.postgresql.org/pub/source/v18.6/postgresql-18.6.tar.gz",
                "size_bytes": 29598283,
                "sha256": "983ee554ec53dbeb9b70797bef9fcf4e67e117e7e48ca1463cc80b3ff8e8ff3f",
            },
            "official_public_https_acquisition": True,
            "response_closed_before_runs": True,
            "run_public_network_access": False,
            "build": {
                "configure_flags": ["--without-readline", "--without-icu", "--without-zlib"],
                "make_jobs": 6,
                "binary_versions": {
                    "postgres": "postgres (PostgreSQL) 18.6",
                    "initdb": "initdb (PostgreSQL) 18.6",
                    "psql": "psql (PostgreSQL) 18.6",
                },
            },
            "cluster": {
                "owner": "tf00_owner",
                "encoding": "UTF8",
                "locale": "C",
                "auth_local": "trust",
                "auth_host": "reject",
                "listen_addresses": "",
                "namespace_port": 65432,
                "max_connections": 8,
                "shared_buffers": "64MB",
                "work_mem": "4MB",
                "unix_socket_path": SOCKET_PATH,
                "tcp_listener": False,
            },
            "schema_sha256": SCHEMA_DIGEST,
            "limits": {
                "deadline_seconds": 5400,
                "scratch_limit_bytes": 30 * 1024 * 1024 * 1024,
                "child_processes": 24,
                "memory_gib": 12,
            },
            "scratch_peak_bytes": 1024,
            "elapsed_seconds_ceil": 90,
        },
        "runs": [sample_run(hypothesis, index) for hypothesis in ("T1", "T4") for index in range(3)],
        "cleanup": {
            "server_process_group_stopped": True,
            "unix_socket_removed_after_context": True,
            "temporary_root_removed_after_context": True,
        },
    }


class PureFunctionTests(unittest.TestCase):
    def test_sql_literal_escapes_quote_and_rejects_nul(self):
        self.assertEqual(sql_literal("a'b"), "'a''b'")
        with self.assertRaises(ValueError):
            sql_literal("bad\x00value")

    def test_consumer_sql_contains_one_atomic_fact_set(self):
        sql = consumer_sql("attempt-a", "message-a", "sha256:" + "a" * 64)
        self.assertEqual(sql.count("process_message"), 1)
        self.assertNotIn("INSERT", sql)
        self.assertNotIn("COMMIT", sql)

    def test_schema_has_current_pointer_and_immutable_fact_guards(self):
        schema = (Path(__file__).absolute().parents[1] / "schema.sql").read_text(encoding="utf-8")
        self.assertIn("CREATE TABLE source_current", schema)
        self.assertIn("CREATE FUNCTION reject_harness_fact_mutation", schema)
        self.assertEqual(schema.count("EXECUTE FUNCTION reject_harness_fact_mutation()"), 10)
        self.assertIn("CREATE TRIGGER dispatch_current_successor", schema)
        self.assertIn("CREATE TRIGGER source_current_successor", schema)
        self.assertIn("NEW.revision <> OLD.revision + 1", schema)
        self.assertIn("CREATE FUNCTION retry_allowed", schema)
        self.assertIn("request_contract IS NOT NULL", schema)
        self.assertIn("CREATE FUNCTION process_message", schema)
        self.assertIn("ERRCODE = 'P1001'", schema)
        self.assertIn("ERRCODE = 'P1002'", schema)
        self.assertIn("FOREIGN KEY (attempt_id, message_id, payload_digest)", schema)
        self.assertIn("FOREIGN KEY (source_id, source_revision, payload_digest)", schema)

    def test_reconcile_sql_is_exact_cas_with_one_successor(self):
        sql = reconcile_sql("operation-a", 1, "dispatched", "succeeded", "evidence-a")
        self.assertIn("FOR UPDATE", sql)
        self.assertIn("c.revision=1", sql)
        self.assertIn("SET revision=i.revision", sql)
        self.assertIn("ON CONFLICT DO NOTHING", sql)
        self.assertNotIn("DELETE", sql)

    def test_record_has_frozen_no_network_resource_envelope(self):
        fixtures = copy.deepcopy(T1_PASS)
        digest = canonical_digest(fixtures)
        record = record_json("T1", 0, RunOutcome.PASS, None, digest)
        self.assertEqual(record["resources"], resource_json())
        self.assertFalse(record["resources"]["public_network_access"])
        self.assertEqual(record["resources"]["listener_endpoints"], [])
        self.assertEqual(len(record["fault_schedule"]), 6)

    def test_canonical_digest_matches_verifier(self):
        value = {"b": [2, 1], "a": True}
        self.assertEqual(canonical_digest(value), verifier_digest(value))

    def test_output_is_fixed_to_executing_export_root(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            package = root / "feasibility" / "tf00" / "f2"
            package.mkdir(parents=True)
            script = package / "postgres_experiment.py"
            self.assertEqual(checked_output_path(root, script), package / "POSTGRES_OBSERVATION.json")
            with self.assertRaises(Exception):
                checked_output_path(root.parent, script)

    def test_fault_schedule_drives_phase_execution_order(self):
        called = []
        phases = {
            "a": lambda: (called.append("a") or {"a_result": True}),
            "b": lambda: (called.append("b") or {"b_result": True}),
        }
        result = execute_phases(("b", "a"), phases)
        self.assertEqual(called, ["b", "a"])
        self.assertEqual(result["execution_order"], ["b", "a"])

    def test_fault_schedule_requires_exact_phase_set(self):
        with self.assertRaises(Exception):
            execute_phases(("a",), {"a": lambda: {}, "b": lambda: {}})

    def test_expected_sqlstate_rejects_wrong_database_error(self):
        with self.assertRaises(DatabaseCommandError):
            require_sqlstate(DatabaseCommandError("42601"), "23505", "fixture")


class WireProtocolTests(unittest.TestCase):
    def test_recv_exact_rejects_truncated_message(self):
        left, right = socket.socketpair()
        try:
            right.sendall(b"ab")
            right.close()
            with self.assertRaises(DatabaseProtocolError):
                recv_exact(left, 3)
        finally:
            left.close()

    def test_recv_exact_normalizes_timeout_and_connection_reset(self):
        for error in (socket.timeout("timed out"), ConnectionResetError("reset")):
            stream = mock.Mock()
            stream.recv.side_effect = error
            with self.subTest(error=type(error).__name__), self.assertRaises(DatabaseProtocolError):
                recv_exact(stream, 1)

    def test_send_query_normalizes_broken_pipe(self):
        client = WireClient.__new__(WireClient)
        client.stream = mock.Mock()
        client.stream.sendall.side_effect = BrokenPipeError("broken pipe")
        with self.assertRaises(DatabaseProtocolError):
            client.send_query("SELECT 1")

    def test_startup_normalizes_connection_reset(self):
        stream = mock.Mock()
        stream.connect.side_effect = ConnectionResetError("reset")
        with mock.patch("postgres_experiment.socket.socket", return_value=stream):
            with self.assertRaises(DatabaseProtocolError):
                WireClient(Path("/tmp/fixture.sock"))
        stream.close.assert_called_once()

    def test_startup_normalizes_socket_construction_and_timeout_setup(self):
        with mock.patch("postgres_experiment.socket.socket", side_effect=OSError("fd exhausted")):
            with self.assertRaises(DatabaseProtocolError):
                WireClient(Path("/tmp/fixture.sock"))
        stream = mock.Mock()
        stream.settimeout.side_effect = OSError("timeout setup failed")
        with mock.patch("postgres_experiment.socket.socket", return_value=stream):
            with self.assertRaises(DatabaseProtocolError):
                WireClient(Path("/tmp/fixture.sock"))
        stream.close.assert_called_once()

    def test_query_decoder_reads_data_command_and_ready(self):
        left, right = socket.socketpair()
        client = WireClient.__new__(WireClient)
        client.stream = left
        payload = struct.pack("!H", 1) + struct.pack("!i", 1) + b"7"
        messages = (
            b"D" + struct.pack("!I", len(payload) + 4) + payload
            + b"C" + struct.pack("!I", 13) + b"SELECT 1\x00"
            + b"Z" + struct.pack("!I", 5) + b"I"
        )
        thread = threading.Thread(target=lambda: (right.sendall(messages), right.close()))
        thread.start()
        try:
            result = client._read_until_ready()
            self.assertEqual(result, QueryResult((("7",),), ("SELECT 1",)))
        finally:
            left.close()
            thread.join()

    def test_command_complete_rejects_embedded_nul(self):
        left, right = socket.socketpair()
        client = WireClient.__new__(WireClient)
        client.stream = left
        payload = b"A\x00B\x00"
        right.sendall(b"C" + struct.pack("!I", len(payload) + 4) + payload)
        try:
            with self.assertRaises(DatabaseProtocolError):
                client._read_until_ready()
        finally:
            left.close()
            right.close()

    def test_ready_for_query_rejects_invalid_status_frames(self):
        for payload in (b"", b"II", b"X"):
            left, right = socket.socketpair()
            client = WireClient.__new__(WireClient)
            client.stream = left
            right.sendall(b"Z" + struct.pack("!I", len(payload) + 4) + payload)
            try:
                with self.subTest(payload=payload), self.assertRaises(DatabaseProtocolError):
                    client._read_until_ready()
            finally:
                left.close()
                right.close()

    def test_data_row_decoder_fails_closed_on_malformed_frames(self):
        malformed = (
            b"",
            b"\x00",
            struct.pack("!H", 1),
            struct.pack("!H", 1) + struct.pack("!i", 2) + b"x",
            struct.pack("!H", 1) + struct.pack("!i", -2),
            struct.pack("!H", 1) + struct.pack("!i", 1) + b"\xff",
            struct.pack("!H", 0) + b"extra",
        )
        for payload in malformed:
            with self.subTest(payload=payload), self.assertRaises(DatabaseProtocolError):
                decode_data_row(payload)

    def test_error_response_decoder_fails_closed_on_framing_and_encoding(self):
        malformed = (
            b"C23505\x00",
            b"\xffbad\x00\x00",
            b"C23505\x00C40P01\x00\x00",
            b"C23\x00\x00",
            b"C23505\x00M\xff\x00\x00",
        )
        for payload in malformed:
            with self.subTest(payload=payload), self.assertRaises(DatabaseProtocolError):
                decode_error_response(payload)

    def test_error_response_decoder_accepts_exact_sqlstate(self):
        self.assertEqual(decode_error_response(b"SERROR\x00C23505\x00Mconflict\x00\x00")["C"], "23505")


class OutcomeClassificationTests(unittest.TestCase):
    def test_unexpected_database_sqlstates_are_unknown(self):
        for sqlstate in ("42601", "40P01", "XX000"):
            with self.subTest(sqlstate=sqlstate), mock.patch(
                "postgres_experiment.run_t1", side_effect=DatabaseCommandError(sqlstate)
            ):
                result = run_one(Path("/tmp/fixture.sock"), "T1", 0)
            self.assertEqual(result["record"]["outcome"], "unknown")
            self.assertEqual(result["record"]["failure_code"], "database-execution-incomplete")
            self.assertEqual(result["fixtures"], {
                "completed": False, "failure_category": "database-execution-incomplete"
            })

    def test_protocol_error_is_closed_unknown(self):
        with mock.patch("postgres_experiment.run_t1", side_effect=DatabaseProtocolError("transport")):
            result = run_one(Path("/tmp/fixture.sock"), "T1", 0)
        self.assertEqual(result["record"]["outcome"], "unknown")
        self.assertEqual(result["record"]["failure_code"], "server-protocol-uncertain")
        self.assertEqual(result["fixtures"], {
            "completed": False, "failure_category": "server-protocol-uncertain"
        })


class ObservationValidationTests(unittest.TestCase):
    def test_complete_sample_is_valid(self):
        verify_observation(sample_observation(), SCHEMA_DIGEST)

    def test_duplicate_json_key_fails(self):
        with self.assertRaises(SystemExit):
            strict_json(b'{"a":1,"a":2}\n')

    def test_setup_download_cannot_be_hidden(self):
        observation = sample_observation()
        observation["setup"]["official_public_https_acquisition"] = False
        with self.assertRaises(SystemExit):
            verify_observation(observation, SCHEMA_DIGEST)

    def test_run_public_network_true_fails(self):
        observation = sample_observation()
        observation["runs"][0]["record"]["resources"]["public_network_access"] = True
        with self.assertRaises(SystemExit):
            verify_observation(observation, SCHEMA_DIGEST)

    def test_unix_path_cannot_be_listener_host(self):
        observation = sample_observation()
        observation["runs"][0]["record"]["resources"]["listener_endpoints"] = [
            {"host": SOCKET_PATH, "port": PORT}
        ]
        with self.assertRaises(SystemExit):
            verify_observation(observation, SCHEMA_DIGEST)

    def test_fake_loopback_listener_fails(self):
        observation = sample_observation()
        observation["runs"][0]["record"]["resources"]["listener_endpoints"] = [
            {"host": "127.0.0.1", "port": PORT}
        ]
        with self.assertRaises(SystemExit):
            verify_observation(observation, SCHEMA_DIGEST)

    def test_forged_pass_fixture_fails(self):
        observation = sample_observation()
        observation["runs"][0]["fixtures"]["duplicate_effect_count"] = 2
        observation["runs"][0]["fixtures_digest"] = canonical_digest(observation["runs"][0]["fixtures"])
        observation["runs"][0]["record"]["observations_digest"] = observation["runs"][0]["fixtures_digest"]
        with self.assertRaises(SystemExit):
            verify_observation(observation, SCHEMA_DIGEST)

    def test_fault_execution_order_must_match_run_schedule(self):
        observation = sample_observation()
        fixture = observation["runs"][0]["fixtures"]
        fixture["execution_order"] = list(reversed(fixture["execution_order"]))
        observation["runs"][0]["fixtures_digest"] = canonical_digest(fixture)
        observation["runs"][0]["record"]["observations_digest"] = observation["runs"][0]["fixtures_digest"]
        with self.assertRaises(SystemExit):
            verify_observation(observation, SCHEMA_DIGEST)

    def test_nonpass_fixture_schema_is_closed(self):
        invalid_extras = (
            {"CandidateDisposition": "pass"},
            {"disposition": "pass"},
            {"details": {"failure_category": "database-execution-incomplete"}},
        )
        for extra in invalid_extras:
            with self.subTest(extra=extra):
                observation = sample_observation()
                run = observation["runs"][0]
                run["fixtures"] = {
                    "completed": False,
                    "failure_category": "database-execution-incomplete",
                    **extra,
                }
                digest = canonical_digest(run["fixtures"])
                run["record"] = record_json(
                    "T1", 0, RunOutcome.UNKNOWN, "database-execution-incomplete", digest
                )
                run["fixtures_digest"] = digest
                with self.assertRaises(SystemExit):
                    verify_observation(observation, SCHEMA_DIGEST)

    def test_cleanup_false_fails(self):
        observation = sample_observation()
        observation["cleanup"]["server_process_group_stopped"] = False
        with self.assertRaises(SystemExit):
            verify_observation(observation, SCHEMA_DIGEST)

    def test_duplicate_run_identity_fails(self):
        observation = sample_observation()
        observation["runs"][1] = copy.deepcopy(observation["runs"][0])
        with self.assertRaises(SystemExit):
            verify_observation(observation, SCHEMA_DIGEST)


if __name__ == "__main__":
    unittest.main()
