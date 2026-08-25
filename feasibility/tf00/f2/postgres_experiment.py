"""Run bounded PostgreSQL T1/T4 fixtures over one task-local Unix socket."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import socket
import stat
import struct
import subprocess
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from acquire_build import (
    ARCHIVE_ROOT,
    CONFIGURE_FLAGS,
    MAX_JOBS,
    MAX_SCRATCH_BYTES,
    MAX_TOTAL_SECONDS,
    URL,
    BuildUnitError,
    ScratchMonitor,
    download_exact,
    extract_safe,
    remaining_seconds,
    run_command,
    safe_environment,
    stop_process_group,
    version_command,
)

import sys

sys.path.insert(0, str(Path(__file__).absolute().parents[1]))
from runner import ResourceEnvelope, RunOutcome, RunRecord, make_fault_schedule


PORT = 65_432
SEED = 20_260_825
OWNER = "tf00_owner"
EXPECTED_VERSIONS = {
    "postgres": "postgres (PostgreSQL) 18.6",
    "initdb": "initdb (PostgreSQL) 18.6",
    "psql": "psql (PostgreSQL) 18.6",
}
R24_REVISION = "veronica-blueprint-kernel-v1-revision-0024"
R24_DIGEST = "sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607"
R24_RECORD_ID = "acc91327-c65a-45dd-a99b-c8e9f7ce74d0"
R24_RECORD_DIGEST = "sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332"


class DatabaseProtocolError(RuntimeError):
    pass


class DatabaseCommandError(DatabaseProtocolError):
    def __init__(self, sqlstate: str):
        self.sqlstate = sqlstate
        super().__init__(f"database command failed with SQLSTATE {sqlstate}")


class FixtureInvariantError(AssertionError):
    pass


def canonical_digest(value: object) -> str:
    data = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "sha256:" + hashlib.sha256(data).hexdigest()


def payload_digest(label: str) -> str:
    return "sha256:" + hashlib.sha256(label.encode("ascii")).hexdigest()


def sql_literal(value: str) -> str:
    if not isinstance(value, str) or "\x00" in value:
        raise ValueError("SQL literal must be a NUL-free string")
    return "'" + value.replace("'", "''") + "'"


def recv_exact(stream: socket.socket, size: int) -> bytes:
    chunks = []
    remaining = size
    while remaining:
        try:
            chunk = stream.recv(remaining)
        except OSError as error:
            raise DatabaseProtocolError("database receive transport failed") from error
        if not chunk:
            raise DatabaseProtocolError("database connection closed mid-message")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def decode_data_row(payload: bytes) -> Tuple[Optional[str], ...]:
    try:
        if len(payload) < 2:
            raise DatabaseProtocolError("malformed DataRow column count")
        count = struct.unpack("!H", payload[:2])[0]
        offset = 2
        values: List[Optional[str]] = []
        for _ in range(count):
            if len(payload) - offset < 4:
                raise DatabaseProtocolError("malformed DataRow column length")
            length = struct.unpack("!i", payload[offset : offset + 4])[0]
            offset += 4
            if length == -1:
                values.append(None)
                continue
            if length < 0 or length > len(payload) - offset:
                raise DatabaseProtocolError("malformed DataRow column payload")
            values.append(payload[offset : offset + length].decode("utf-8", errors="strict"))
            offset += length
        if offset != len(payload):
            raise DatabaseProtocolError("malformed DataRow trailing bytes")
        return tuple(values)
    except (struct.error, UnicodeDecodeError) as error:
        raise DatabaseProtocolError("malformed DataRow encoding") from error


def decode_error_response(payload: bytes) -> Dict[str, str]:
    if not payload or not payload.endswith(b"\x00"):
        raise DatabaseProtocolError("malformed ErrorResponse terminator")
    items = payload[:-1].split(b"\x00")
    if not items or items[-1] != b"":
        raise DatabaseProtocolError("malformed ErrorResponse field terminator")
    fields: Dict[str, str] = {}
    try:
        for item in items[:-1]:
            if len(item) < 2 or item[0] > 0x7F:
                raise DatabaseProtocolError("malformed ErrorResponse field")
            name = item[:1].decode("ascii", errors="strict")
            if name in fields:
                raise DatabaseProtocolError("duplicate ErrorResponse field")
            fields[name] = item[1:].decode("utf-8", errors="strict")
    except UnicodeDecodeError as error:
        raise DatabaseProtocolError("malformed ErrorResponse encoding") from error
    sqlstate = fields.get("C")
    if sqlstate is None or len(sqlstate) != 5 or not sqlstate.isascii() or not sqlstate.isalnum():
        raise DatabaseProtocolError("malformed ErrorResponse SQLSTATE")
    return fields


@dataclass(frozen=True)
class QueryResult:
    rows: Tuple[Tuple[Optional[str], ...], ...]
    commands: Tuple[str, ...]


class WireClient:
    def __init__(self, socket_path: Path, timeout: float = 5.0):
        stream = None
        try:
            stream = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            self.stream = stream
            self.stream.settimeout(timeout)
            self.stream.connect(str(socket_path))
            parameters = (
                b"user\x00" + OWNER.encode("ascii") + b"\x00"
                b"database\x00postgres\x00"
                b"application_name\x00veronica_tf00_f2b2\x00\x00"
            )
            packet = struct.pack("!II", len(parameters) + 8, 196608) + parameters
            self.stream.sendall(packet)
            self._read_until_ready(expect_auth=True)
        except OSError as error:
            if stream is not None:
                try:
                    stream.close()
                except OSError:
                    pass
            raise DatabaseProtocolError("database startup transport failed") from error
        except BaseException:
            if stream is not None:
                try:
                    stream.close()
                except OSError:
                    pass
            raise

    def _message(self) -> Tuple[bytes, bytes]:
        kind = recv_exact(self.stream, 1)
        length = struct.unpack("!I", recv_exact(self.stream, 4))[0]
        if length < 4 or length > 16 * 1024 * 1024:
            raise DatabaseProtocolError("invalid database message length")
        return kind, recv_exact(self.stream, length - 4)

    def _read_until_ready(self, expect_auth: bool = False) -> QueryResult:
        rows: List[Tuple[Optional[str], ...]] = []
        commands: List[str] = []
        error_fields: Optional[Dict[str, str]] = None
        authenticated = not expect_auth
        while True:
            kind, payload = self._message()
            if kind == b"R":
                if len(payload) != 4 or struct.unpack("!I", payload)[0] != 0:
                    raise DatabaseProtocolError("only local trust authentication is allowed")
                authenticated = True
            elif kind == b"D":
                rows.append(decode_data_row(payload))
            elif kind == b"C":
                try:
                    if len(payload) < 2 or not payload.endswith(b"\x00") or b"\x00" in payload[:-1]:
                        raise DatabaseProtocolError("malformed CommandComplete terminator")
                    commands.append(payload[:-1].decode("utf-8", errors="strict"))
                except UnicodeDecodeError as error:
                    raise DatabaseProtocolError("malformed CommandComplete encoding") from error
            elif kind == b"E":
                error_fields = decode_error_response(payload)
            elif kind == b"Z":
                if payload not in (b"I", b"T", b"E"):
                    raise DatabaseProtocolError("malformed ReadyForQuery status")
                if not authenticated:
                    raise DatabaseProtocolError("database did not authenticate")
                if error_fields is not None:
                    code = error_fields.get("C", "unknown")
                    raise DatabaseCommandError(code)
                return QueryResult(tuple(rows), tuple(commands))
            elif kind in (b"S", b"K", b"T", b"N", b"1", b"2", b"3", b"n", b"t"):
                continue
            else:
                raise DatabaseProtocolError(f"unexpected database message type {kind!r}")

    def send_query(self, sql: str) -> None:
        data = sql.encode("utf-8") + b"\x00"
        try:
            self.stream.sendall(b"Q" + struct.pack("!I", len(data) + 4) + data)
        except OSError as error:
            raise DatabaseProtocolError("database send transport failed") from error

    def query(self, sql: str) -> QueryResult:
        self.send_query(sql)
        return self._read_until_ready()

    def scalar(self, sql: str) -> str:
        result = self.query(sql)
        if len(result.rows) != 1 or len(result.rows[0]) != 1 or result.rows[0][0] is None:
            raise DatabaseProtocolError("scalar query returned unexpected shape")
        return result.rows[0][0]

    def abort(self) -> None:
        self.stream.close()

    def close(self) -> None:
        try:
            self.stream.sendall(b"X\x00\x00\x00\x04")
        except OSError:
            pass
        self.stream.close()

    def __enter__(self) -> "WireClient":
        return self

    def __exit__(self, _type, _value, _traceback) -> None:
        self.close()


def query_scalar(socket_path: Path, sql: str) -> str:
    with WireClient(socket_path) as client:
        return client.scalar(sql)


def execute(socket_path: Path, sql: str) -> QueryResult:
    with WireClient(socket_path) as client:
        return client.query(sql)


def assert_equal(actual, expected, label: str) -> None:
    if actual != expected:
        raise FixtureInvariantError(f"{label}: expected {expected!r}, got {actual!r}")


def require_sqlstate(error: DatabaseCommandError, expected: str, label: str) -> None:
    if error.sqlstate != expected:
        raise error


def execute_phases(schedule: Tuple[str, ...], phases) -> Dict[str, object]:
    if len(schedule) != len(phases) or set(schedule) != set(phases):
        raise FixtureInvariantError("fault schedule does not exactly cover fixture phases")
    observations: Dict[str, object] = {}
    execution_order: List[str] = []
    for name in schedule:
        result = phases[name]()
        overlap = set(observations).intersection(result)
        if overlap:
            raise FixtureInvariantError(f"fixture phases produced duplicate observations: {sorted(overlap)!r}")
        observations.update(result)
        execution_order.append(name)
    observations["execution_order"] = execution_order
    return observations


def source_outbox_sql(prefix: str, payload: str, outbox_id: str, message_id: str) -> str:
    source_id = f"source-{prefix}"
    return (
        "BEGIN;"
        f"INSERT INTO source_revision VALUES ({sql_literal(source_id)},1,{sql_literal(payload)});"
        f"INSERT INTO source_current VALUES ({sql_literal(source_id)},1);"
        "INSERT INTO outbox_entry VALUES ("
        f"{sql_literal(outbox_id)},{sql_literal(message_id)},{sql_literal(source_id)},1,{sql_literal(payload)});"
        "COMMIT;"
    )


def append_attempt(socket_path: Path, attempt_id: str, message_id: str, payload: str) -> None:
    execute(
        socket_path,
        "INSERT INTO inbox_attempt VALUES ("
        f"{sql_literal(attempt_id)},{sql_literal(message_id)},{sql_literal(payload)});",
    )


def consumer_sql(attempt_id: str, message_id: str, payload: str) -> str:
    return (
        f"SELECT process_message({sql_literal(attempt_id)},{sql_literal(message_id)},"
        f"{sql_literal(payload)});"
    )


def process_or_get(socket_path: Path, attempt_id: str, message_id: str, payload: str) -> str:
    return query_scalar(socket_path, consumer_sql(attempt_id, message_id, payload))


def run_t1(socket_path: Path, index: int, schedule: Tuple[str, ...]) -> Dict[str, object]:
    prefix = f"t1-{index}"
    payload = payload_digest(prefix)

    def before_commit() -> Dict[str, object]:
        atomic_outbox = f"outbox-atomic-{prefix}"
        execute(socket_path, source_outbox_sql(f"atomic-{prefix}", payload, atomic_outbox, f"message-atomic-{prefix}"))
        conflict_source = f"source-atomic-conflict-{prefix}"
        try:
            execute(
                socket_path,
                "BEGIN;"
                f"INSERT INTO source_revision VALUES ({sql_literal(conflict_source)},1,{sql_literal(payload)});"
                f"INSERT INTO source_current VALUES ({sql_literal(conflict_source)},1);"
                "INSERT INTO outbox_entry VALUES ("
                f"{sql_literal(atomic_outbox)},{sql_literal('message-conflict-' + prefix)},"
                f"{sql_literal(conflict_source)},1,{sql_literal(payload)});COMMIT;",
            )
            raise FixtureInvariantError("source/outbox conflict unexpectedly committed")
        except DatabaseCommandError as error:
            require_sqlstate(error, "23505", "source/outbox conflict")
        atomic = query_scalar(
            socket_path,
            "SELECT (SELECT count(*) FROM source_revision WHERE source_id=" + sql_literal(conflict_source)
            + ") + (SELECT count(*) FROM source_current WHERE source_id=" + sql_literal(conflict_source) + ")",
        ) == "0"

        crash_message = f"message-crash-{prefix}"
        execute(socket_path, source_outbox_sql(f"crash-{prefix}", payload, f"outbox-crash-{prefix}", crash_message))
        crash_attempt = f"attempt-crash-{prefix}"
        append_attempt(socket_path, crash_attempt, crash_message, payload)
        crash_client = WireClient(socket_path)
        crash_client.query("BEGIN;" + consumer_sql(crash_attempt, crash_message, payload))
        crash_client.abort()
        rollback_count = query_scalar(
            socket_path, "SELECT count(*) FROM consumer_receipt WHERE message_id=" + sql_literal(crash_message)
        )
        assert_equal(rollback_count, "0", "crash-before-commit rollback")
        crash_attempt_count = query_scalar(
            socket_path, "SELECT count(*) FROM inbox_attempt WHERE attempt_id=" + sql_literal(crash_attempt)
        )
        retry_attempt = f"attempt-crash-retry-{prefix}"
        append_attempt(socket_path, retry_attempt, crash_message, payload)
        process_or_get(socket_path, retry_attempt, crash_message, payload)
        retry_count = query_scalar(
            socket_path, "SELECT count(*) FROM synthetic_effect WHERE message_id=" + sql_literal(crash_message)
        )
        retry_bound = query_scalar(
            socket_path, "SELECT attempt_id FROM consumer_receipt WHERE message_id=" + sql_literal(crash_message)
        ) == retry_attempt
        return {
            "source_outbox_atomic": atomic,
            "crash_before_rollback": rollback_count == "0",
            "crash_attempt_without_final": crash_attempt_count == "1" and rollback_count == "0",
            "retry_committed_once": retry_count == "1",
            "retry_receipt_bound_attempt": retry_bound,
        }

    def after_commit_before_response() -> Dict[str, object]:
        message = f"message-response-{prefix}"
        attempt = f"attempt-response-{prefix}"
        execute(socket_path, source_outbox_sql(f"response-{prefix}", payload, f"outbox-response-{prefix}", message))
        append_attempt(socket_path, attempt, message, payload)
        response_client = WireClient(socket_path)
        response_client.query("BEGIN;" + consumer_sql(attempt, message, payload))
        response_client.send_query("COMMIT;")
        response_client.abort()
        deadline = time.monotonic() + 5
        committed = False
        while time.monotonic() < deadline:
            if query_scalar(socket_path, "SELECT count(*) FROM consumer_receipt WHERE message_id=" + sql_literal(message)) == "1":
                committed = True
                break
            time.sleep(0.02)
        assert_equal(committed, True, "commit-before-response-loss convergence")
        assert_equal(process_or_get(socket_path, attempt, message, payload), f"receipt-{message}", "response-loss receipt")
        bound = query_scalar(
            socket_path, "SELECT attempt_id FROM consumer_receipt WHERE message_id=" + sql_literal(message)
        ) == attempt
        return {"response_loss_converged": committed, "response_receipt_bound_attempt": bound}

    def duplicate_delivery() -> Dict[str, object]:
        message = f"message-concurrent-{prefix}"
        attempts = (f"attempt-concurrent-a-{prefix}", f"attempt-concurrent-b-{prefix}")
        for attempt in attempts:
            append_attempt(socket_path, attempt, message, payload)
        barrier = threading.Barrier(2)
        receipts: List[str] = []
        errors: List[BaseException] = []

        def contender(attempt: str) -> None:
            try:
                barrier.wait(timeout=5)
                receipts.append(process_or_get(socket_path, attempt, message, payload))
            except BaseException as error:
                errors.append(error)

        threads = tuple(threading.Thread(target=contender, args=(attempt,)) for attempt in attempts)
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)
        if any(thread.is_alive() for thread in threads) or errors:
            raise DatabaseProtocolError("concurrent duplicate delivery did not complete cleanly")
        expected_receipt = f"receipt-{message}"
        assert_equal(receipts, [expected_receipt, expected_receipt], "concurrent duplicate receipts")
        source_id = f"consumer-{message}"
        counts = {
            "attempt": int(query_scalar(socket_path, "SELECT count(*) FROM inbox_attempt WHERE message_id=" + sql_literal(message))),
            "receipt": int(query_scalar(socket_path, "SELECT count(*) FROM consumer_receipt WHERE message_id=" + sql_literal(message))),
            "state": int(query_scalar(socket_path, "SELECT count(*) FROM consumer_state WHERE state_id=" + sql_literal("state-" + message))),
            "watermark": int(query_scalar(socket_path, "SELECT count(*) FROM consumer_watermark WHERE message_id=" + sql_literal(message))),
            "effect": int(query_scalar(socket_path, "SELECT count(*) FROM synthetic_effect WHERE message_id=" + sql_literal(message))),
            "source_revision": int(query_scalar(socket_path, "SELECT count(*) FROM source_revision WHERE source_id=" + sql_literal(source_id))),
            "source_current": int(query_scalar(socket_path, "SELECT count(*) FROM source_current WHERE source_id=" + sql_literal(source_id))),
            "generated_outbox": int(query_scalar(socket_path, "SELECT count(*) FROM outbox_entry WHERE outbox_id=" + sql_literal("generated-" + message))),
        }
        expected_counts = {key: 1 for key in counts}
        expected_counts["attempt"] = 2
        assert_equal(counts, expected_counts, "concurrent duplicate fact counts")
        receipt_attempt = query_scalar(
            socket_path, "SELECT attempt_id FROM consumer_receipt WHERE message_id=" + sql_literal(message)
        )
        return {
            "concurrent_duplicate_receipt": True,
            "concurrent_duplicate_fact_counts": counts,
            "concurrent_receipt_bound_valid_attempt": receipt_attempt in attempts,
        }

    def late_observation() -> Dict[str, object]:
        message = f"message-immutable-{prefix}"
        attempt = f"attempt-immutable-{prefix}"
        append_attempt(socket_path, attempt, message, payload)
        process_or_get(socket_path, attempt, message, payload)
        try:
            execute(socket_path, "UPDATE consumer_receipt SET receipt_id='mutated' WHERE message_id=" + sql_literal(message))
            raise FixtureInvariantError("consumer receipt mutation unexpectedly succeeded")
        except DatabaseCommandError as error:
            require_sqlstate(error, "P0001", "receipt immutability")
        return {"receipt_immutable": True}

    def export_unavailable() -> Dict[str, object]:
        message = f"message-payload-conflict-{prefix}"
        attempt = f"attempt-payload-{prefix}"
        append_attempt(socket_path, attempt, message, payload)
        process_or_get(socket_path, attempt, message, payload)
        wrong_payload = payload_digest(prefix + "-wrong")
        wrong_attempt = f"attempt-payload-wrong-{prefix}"
        append_attempt(socket_path, wrong_attempt, message, wrong_payload)
        try:
            process_or_get(socket_path, wrong_attempt, message, payload)
            raise FixtureInvariantError("attempt Digest mismatch unexpectedly converged")
        except DatabaseCommandError as error:
            require_sqlstate(error, "P1002", "attempt Digest mismatch")
        try:
            process_or_get(socket_path, wrong_attempt, message, wrong_payload)
            raise FixtureInvariantError("payload conflict unexpectedly converged")
        except DatabaseCommandError as error:
            require_sqlstate(error, "P1001", "payload conflict")
        return {"attempt_digest_mismatch_rejected": True, "payload_conflict_rejected": True}

    def stale_fencing_token() -> Dict[str, object]:
        conflict_message = f"message-generated-conflict-{prefix}"
        generated_id = f"generated-{conflict_message}"
        execute(socket_path, source_outbox_sql(f"preconflict-{prefix}", payload, generated_id, f"preexisting-{prefix}"))
        attempt = f"attempt-generated-conflict-{prefix}"
        append_attempt(socket_path, attempt, conflict_message, payload)
        try:
            process_or_get(socket_path, attempt, conflict_message, payload)
            raise FixtureInvariantError("generated outbox conflict unexpectedly committed")
        except DatabaseCommandError as error:
            require_sqlstate(error, "23505", "generated outbox conflict")
        conflict_rollback = query_scalar(
            socket_path, "SELECT count(*) FROM consumer_receipt WHERE message_id=" + sql_literal(conflict_message)
        ) == "0"

        source_id = f"source-digest-mismatch-{prefix}"
        wrong_payload = payload_digest(prefix + "-digest-mismatch")
        execute(socket_path, f"INSERT INTO source_revision VALUES ({sql_literal(source_id)},1,{sql_literal(payload)});")
        try:
            execute(
                socket_path,
                "INSERT INTO outbox_entry VALUES ("
                f"{sql_literal('outbox-digest-mismatch-' + prefix)},{sql_literal('message-digest-mismatch-' + prefix)},"
                f"{sql_literal(source_id)},1,{sql_literal(wrong_payload)});",
            )
            raise FixtureInvariantError("outbox/source digest mismatch unexpectedly committed")
        except DatabaseCommandError as error:
            require_sqlstate(error, "23503", "outbox/source digest mismatch")
        mismatch_rejected = query_scalar(
            socket_path, "SELECT count(*) FROM outbox_entry WHERE outbox_id=" + sql_literal("outbox-digest-mismatch-" + prefix)
        ) == "0"
        return {
            "generated_outbox_conflict_rolled_back": conflict_rollback,
            "source_digest_mismatch_rejected": mismatch_rejected,
        }

    observations = execute_phases(schedule, {
        "before-authoritative-commit": before_commit,
        "after-authoritative-commit-before-response": after_commit_before_response,
        "duplicate-delivery": duplicate_delivery,
        "late-observation": late_observation,
        "export-unavailable": export_unavailable,
        "stale-fencing-token": stale_fencing_token,
    })
    expected = {
        "source_outbox_atomic": True,
        "crash_before_rollback": True,
        "crash_attempt_without_final": True,
        "retry_committed_once": True,
        "retry_receipt_bound_attempt": True,
        "response_loss_converged": True,
        "response_receipt_bound_attempt": True,
        "concurrent_duplicate_receipt": True,
        "concurrent_duplicate_fact_counts": {
            "attempt": 2, "receipt": 1, "state": 1, "watermark": 1, "effect": 1,
            "source_revision": 1, "source_current": 1, "generated_outbox": 1,
        },
        "concurrent_receipt_bound_valid_attempt": True,
        "receipt_immutable": True,
        "attempt_digest_mismatch_rejected": True,
        "payload_conflict_rejected": True,
        "generated_outbox_conflict_rolled_back": True,
        "source_digest_mismatch_rejected": True,
        "execution_order": list(schedule),
    }
    assert_equal(observations, expected, "T1 observations")
    return observations


def reconcile_sql(operation: str, expected: int, disposition: str, outcome: str, evidence: str) -> str:
    payload = payload_digest(operation)
    return (
        "WITH eligible AS (SELECT c.operation_id,c.revision FROM dispatch_current c "
        "JOIN dispatch_revision r USING(operation_id,revision) WHERE c.operation_id="
        f"{sql_literal(operation)} AND c.revision={expected} AND r.disposition='possibly_dispatched' "
        "AND r.outcome='unknown' FOR UPDATE),"
        "inserted AS (INSERT INTO dispatch_revision "
        "(operation_id,revision,payload_digest,disposition,outcome,predecessor_revision,evidence_id) "
        f"SELECT operation_id,{expected + 1},{sql_literal(payload)},{sql_literal(disposition)},"
        f"{sql_literal(outcome)},{expected},{sql_literal(evidence)} FROM eligible "
        "ON CONFLICT DO NOTHING RETURNING operation_id,revision),"
        "advanced AS (UPDATE dispatch_current c SET revision=i.revision FROM inserted i "
        "WHERE c.operation_id=i.operation_id AND c.revision="
        f"{expected} RETURNING c.revision) SELECT count(*) FROM advanced;"
    )


def issue_unknown(socket_path: Path, operation: str, evidence: str) -> None:
    payload = payload_digest(operation)
    execute(
        socket_path,
        "BEGIN;INSERT INTO dispatch_revision VALUES ("
        f"{sql_literal(operation)},1,{sql_literal(payload)},'possibly_dispatched','unknown',NULL,"
        f"{sql_literal(evidence)});INSERT INTO dispatch_current VALUES ({sql_literal(operation)},1);COMMIT;",
    )


def run_t4(socket_path: Path, index: int, schedule: Tuple[str, ...]) -> Dict[str, object]:
    prefix = f"t4-{index}"
    def before_commit() -> Dict[str, object]:
        operation = f"operation-blind-{prefix}"
        payload = payload_digest(operation)
        issue_unknown(socket_path, operation, f"evidence-blind-{prefix}")
        forbidden = query_scalar(
            socket_path, f"SELECT NOT retry_allowed({sql_literal(operation)},{sql_literal(payload)},NULL)"
        ) == "t"
        return {"blind_retry_forbidden": forbidden}

    def after_commit_before_response() -> Dict[str, object]:
        operation = f"operation-contract-{prefix}"
        payload = payload_digest(operation)
        contract = f"contract-{prefix}"
        issue_unknown(socket_path, operation, f"evidence-contract-{prefix}")
        execute(
            socket_path,
            "INSERT INTO external_idempotency_contract VALUES ("
            f"{sql_literal(contract)},{sql_literal(operation)},{sql_literal(payload)});",
        )
        exact_contract = query_scalar(
            socket_path, f"SELECT retry_allowed({sql_literal(operation)},{sql_literal(payload)},{sql_literal(contract)})"
        ) == "t"
        wrong_contract = query_scalar(
            socket_path,
            f"SELECT retry_allowed({sql_literal(operation)},{sql_literal(payload)},{sql_literal('missing-' + contract)})",
        ) == "f"
        try:
            execute(
                socket_path,
                "UPDATE external_idempotency_contract SET payload_digest="
                + sql_literal(payload_digest(prefix + "-mutated"))
                + " WHERE contract_id=" + sql_literal(contract),
            )
            raise FixtureInvariantError("idempotency contract mutation unexpectedly succeeded")
        except DatabaseCommandError as error:
            require_sqlstate(error, "P0001", "idempotency contract immutability")
        return {
            "exact_contract_allowed": exact_contract,
            "wrong_contract_rejected": wrong_contract,
            "contract_immutable": True,
        }

    def duplicate_delivery() -> Dict[str, object]:
        operation = f"operation-concurrent-{prefix}"
        issue_unknown(socket_path, operation, f"evidence-concurrent-initial-{prefix}")
        barrier = threading.Barrier(2)
        winners: List[int] = []
        errors: List[BaseException] = []

        def contender(disposition: str, outcome: str, evidence: str) -> None:
            try:
                barrier.wait(timeout=5)
                winners.append(int(query_scalar(socket_path, reconcile_sql(operation, 1, disposition, outcome, evidence))))
            except BaseException as error:
                errors.append(error)

        threads = (
            threading.Thread(target=contender, args=("dispatched", "succeeded", f"evidence-concurrent-a-{prefix}")),
            threading.Thread(target=contender, args=("not_dispatched", "unknown", f"evidence-concurrent-b-{prefix}")),
        )
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)
        if any(thread.is_alive() for thread in threads) or errors:
            raise DatabaseProtocolError("concurrent reconciliation did not complete cleanly")
        return {"concurrent_winner_count": sum(winners)}

    def late_observation() -> Dict[str, object]:
        operation = f"operation-observation-{prefix}"
        payload = payload_digest(operation)
        observation = f"observation-{prefix}"
        execute(
            socket_path,
            "INSERT INTO dispatch_observation VALUES ("
            f"{sql_literal(observation)},{sql_literal(operation)},{sql_literal(payload)},"
            "'possibly_dispatched','unknown');",
        )
        try:
            execute(
                socket_path,
                "UPDATE dispatch_observation SET observed_outcome='succeeded' WHERE observation_id="
                + sql_literal(observation),
            )
            raise FixtureInvariantError("protected observation mutation unexpectedly succeeded")
        except DatabaseCommandError as error:
            require_sqlstate(error, "P0001", "protected observation immutability")
        return {"protected_observation_immutable": True}

    def export_unavailable() -> Dict[str, object]:
        operation = f"operation-reconcile-{prefix}"
        issue_unknown(socket_path, operation, f"evidence-reconcile-initial-{prefix}")
        reconciled = int(query_scalar(
            socket_path, reconcile_sql(operation, 1, "dispatched", "succeeded", f"evidence-reconcile-success-{prefix}")
        ))
        history = int(query_scalar(
            socket_path, "SELECT count(*) FROM dispatch_revision WHERE operation_id=" + sql_literal(operation)
        ))
        current = int(query_scalar(
            socket_path, "SELECT revision FROM dispatch_current WHERE operation_id=" + sql_literal(operation)
        ))
        return {
            "single_reconcile_successor": reconciled == 1,
            "history_revisions": history,
            "current_revision": current,
        }

    def stale_fencing_token() -> Dict[str, object]:
        operation = f"operation-stale-{prefix}"
        issue_unknown(socket_path, operation, f"evidence-stale-initial-{prefix}")
        assert_equal(
            int(query_scalar(socket_path, reconcile_sql(operation, 1, "dispatched", "succeeded", f"evidence-stale-success-{prefix}"))),
            1,
            "stale fixture initial reconciliation",
        )
        stale = int(query_scalar(
            socket_path, reconcile_sql(operation, 1, "not_dispatched", "unknown", f"evidence-stale-loser-{prefix}")
        ))
        try:
            execute(socket_path, "UPDATE dispatch_current SET revision=1 WHERE operation_id=" + sql_literal(operation))
            raise FixtureInvariantError("dispatch current regression unexpectedly succeeded")
        except DatabaseCommandError as error:
            require_sqlstate(error, "P0001", "dispatch current regression")
        return {"stale_reconcile_rejected": stale == 0, "current_regression_rejected": True}

    observations = execute_phases(schedule, {
        "before-authoritative-commit": before_commit,
        "after-authoritative-commit-before-response": after_commit_before_response,
        "duplicate-delivery": duplicate_delivery,
        "late-observation": late_observation,
        "export-unavailable": export_unavailable,
        "stale-fencing-token": stale_fencing_token,
    })
    assert_equal(observations, {
        "blind_retry_forbidden": True,
        "exact_contract_allowed": True,
        "wrong_contract_rejected": True,
        "protected_observation_immutable": True,
        "contract_immutable": True,
        "single_reconcile_successor": True,
        "stale_reconcile_rejected": True,
        "concurrent_winner_count": 1,
        "history_revisions": 2,
        "current_revision": 2,
        "current_regression_rejected": True,
        "execution_order": list(schedule),
    }, "T4 observations")
    return observations


def resource_json() -> Dict[str, object]:
    return {
        "logical_cpu": 6,
        "memory_gib": 12,
        "scratch_gib": 30,
        "child_processes": 24,
        "containers": 0,
        "vms": 0,
        "listener_endpoints": [],
        "run_minutes": 90,
        "credential_values_read": False,
        "public_network_access": False,
    }


def record_json(hypothesis: str, index: int, outcome: RunOutcome, failure_code: Optional[str], digest: str) -> Dict[str, object]:
    record = {
        "hypothesis_id": hypothesis,
        "family_id": "postgresql",
        "candidate_id": "postgresql-18.6-source",
        "run_id": f"{hypothesis.lower()}-postgresql-{index:03d}",
        "run_index": index,
        "seed": SEED,
        "outcome": outcome.value,
        "failure_code": failure_code,
        "observations_digest": digest,
        "fault_schedule": list(make_fault_schedule(SEED, index, 6)),
        "resources": resource_json(),
    }
    resources = ResourceEnvelope(
        logical_cpu=6,
        memory_gib=12,
        scratch_gib=30,
        child_processes=24,
        containers=0,
        vms=0,
        listener_endpoints=(),
        run_minutes=90,
    )
    RunRecord(
        hypothesis, "postgresql", "postgresql-18.6-source", record["run_id"], index, SEED,
        outcome, failure_code, digest, tuple(record["fault_schedule"]), resources,
    ).validate()
    return record


def run_one(socket_path: Path, hypothesis: str, index: int) -> Dict[str, object]:
    schedule = make_fault_schedule(SEED, index, 6)
    try:
        fixtures = run_t1(socket_path, index, schedule) if hypothesis == "T1" else run_t4(socket_path, index, schedule)
        outcome = RunOutcome.PASS
        failure_code = None
    except FixtureInvariantError:
        fixtures = {"completed": False, "failure_category": "fixture-invariant-violation"}
        outcome = RunOutcome.FAIL
        failure_code = "fixture-invariant-violation"
    except DatabaseCommandError:
        fixtures = {"completed": False, "failure_category": "database-execution-incomplete"}
        outcome = RunOutcome.UNKNOWN
        failure_code = "database-execution-incomplete"
    except DatabaseProtocolError:
        fixtures = {"completed": False, "failure_category": "server-protocol-uncertain"}
        outcome = RunOutcome.UNKNOWN
        failure_code = "server-protocol-uncertain"
    digest = canonical_digest(fixtures)
    return {
        "record": record_json(hypothesis, index, outcome, failure_code, digest),
        "fixtures": fixtures,
        "fixtures_digest": digest,
        "unix_socket": {
            "path": str(socket_path),
            "namespace_port": PORT,
            "tcp_listener": False,
        },
    }


def process_group_count(group_id: int) -> int:
    completed = subprocess.run(
        ("/bin/ps", "-axo", "pgid="),
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        timeout=5,
        env={"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LANG": "C", "LC_ALL": "C"},
    )
    return sum(1 for value in completed.stdout.splitlines() if value.strip() == str(group_id))


class PostgresServer:
    def __init__(self, binary: Path, data: Path, socket_dir: Path, log: Path, env: Dict[str, str]):
        self.socket_path = socket_dir / f".s.PGSQL.{PORT}"
        command = (
            str(binary), "-D", str(data), "-k", str(socket_dir), "-h", "", "-p", str(PORT),
            "-c", "max_connections=8", "-c", "shared_buffers=64MB", "-c", "work_mem=4MB",
        )
        self.log_stream = log.open("xb")
        self.process = subprocess.Popen(
            command,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=self.log_stream,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )

    def wait_ready(self, deadline: float, scratch: ScratchMonitor) -> None:
        readiness_deadline = min(deadline, time.monotonic() + 30)
        while time.monotonic() < readiness_deadline:
            scratch.check()
            if self.process.poll() is not None:
                raise BuildUnitError("postgres server exited before readiness")
            if process_group_count(self.process.pid) > 24:
                raise BuildUnitError("postgres server process group exceeds 24 processes")
            try:
                with WireClient(self.socket_path):
                    return
            except (OSError, DatabaseProtocolError):
                time.sleep(0.05)
        raise BuildUnitError("postgres server readiness timeout")

    def stop(self) -> None:
        try:
            stop_process_group(self.process)
        finally:
            self.log_stream.close()


def tcp_listener_exists() -> bool:
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    probe.settimeout(0.2)
    try:
        return probe.connect_ex(("127.0.0.1", PORT)) == 0
    finally:
        probe.close()


def checked_output_path(root: Path, script_path: Optional[Path] = None) -> Path:
    if not root.is_absolute():
        raise BuildUnitError("root must be absolute")
    script_path = script_path if script_path is not None else Path(__file__).absolute()
    if root != script_path.parents[3]:
        raise BuildUnitError("root must exactly match this script's repository/export root")
    path = Path(root.anchor)
    for part in (*root.parts[1:], "feasibility", "tf00", "f2"):
        path /= part
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode) or not stat.S_ISDIR(mode):
            raise BuildUnitError("output path components must be regular directories")
    output = path / "POSTGRES_OBSERVATION.json"
    if output.exists() or output.is_symlink():
        raise BuildUnitError("output must not already exist")
    return output


def write_json(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=True, indent=2, sort_keys=True)
        stream.write("\n")


def execute_unit(root: Path) -> Dict[str, object]:
    started = time.monotonic()
    deadline = started + MAX_TOTAL_SECONDS
    if os.geteuid() == 0:
        raise BuildUnitError("F2B2 requires an unprivileged user")
    schema_path = root / "feasibility" / "tf00" / "f2" / "schema.sql"
    schema_bytes = schema_path.read_bytes()
    schema_digest = "sha256:" + hashlib.sha256(schema_bytes).hexdigest()
    server: Optional[PostgresServer] = None
    with tempfile.TemporaryDirectory(prefix="veronica-tf00-f2b2-") as temporary:
        task_root = Path(temporary)
        scratch = ScratchMonitor(task_root)
        paths = {name: task_root / name for name in ("tmp", "source", "build", "install", "logs", "data", "socket")}
        for name in ("tmp", "build", "logs", "socket"):
            paths[name].mkdir(mode=0o700)
        archive = task_root / f"{ARCHIVE_ROOT}.tar.gz"
        size, digest = download_exact(archive, deadline=deadline, scratch=scratch)
        source = extract_safe(archive, paths["source"], deadline=deadline, scratch=scratch)
        env = safe_environment(task_root)
        install = paths["install"]
        run_command(
            (str(source / "configure"), f"--prefix={install}", *CONFIGURE_FLAGS), paths["build"], env, 1200,
            paths["logs"] / "configure.log", deadline=deadline, scratch=scratch,
        )
        run_command(
            ("/usr/bin/make", f"-j{MAX_JOBS}"), paths["build"], env, 3600,
            paths["logs"] / "make.log", deadline=deadline, scratch=scratch,
        )
        run_command(
            ("/usr/bin/make", "install"), paths["build"], env, 1200,
            paths["logs"] / "install.log", deadline=deadline, scratch=scratch,
        )
        versions = {}
        for name in EXPECTED_VERSIONS:
            binary = install / "bin" / name
            versions[name] = run_command(
                version_command(binary), task_root, env, 30, paths["logs"] / f"{name}-version.log",
                deadline=deadline, scratch=scratch, return_output=True,
            ).strip()
        if versions != EXPECTED_VERSIONS:
            raise BuildUnitError("database setup binary version mismatch")
        initdb = install / "bin" / "initdb"
        init_command = (
            str(initdb), f"--pgdata={paths['data']}", f"--username={OWNER}", "--encoding=UTF8",
            "--no-locale", "--auth-local=trust", "--auth-host=reject",
        )
        run_command(
            init_command, task_root, env, 300, paths["logs"] / "initdb.log",
            deadline=deadline, scratch=scratch,
        )
        server = PostgresServer(install / "bin" / "postgres", paths["data"], paths["socket"], paths["logs"] / "postgres.log", env)
        try:
            server.wait_ready(deadline, scratch)
            if tcp_listener_exists():
                raise BuildUnitError("postgres unexpectedly exposed a loopback TCP listener")
            execute(server.socket_path, schema_bytes.decode("utf-8"))
            runs = []
            for hypothesis in ("T1", "T4"):
                for index in range(3):
                    remaining_seconds(deadline)
                    if process_group_count(server.process.pid) > 24:
                        raise BuildUnitError("postgres process group exceeds 24 processes")
                    runs.append(run_one(server.socket_path, hypothesis, index))
                    scratch.check(force=True)
            setup = {
                "artifact": {"url": URL, "size_bytes": size, "sha256": digest},
                "official_public_https_acquisition": True,
                "response_closed_before_runs": True,
                "run_public_network_access": False,
                "build": {
                    "configure_flags": list(CONFIGURE_FLAGS), "make_jobs": MAX_JOBS,
                    "binary_versions": versions,
                },
                "cluster": {
                    "owner": OWNER, "encoding": "UTF8", "locale": "C", "auth_local": "trust",
                    "auth_host": "reject", "listen_addresses": "", "namespace_port": PORT,
                    "max_connections": 8, "shared_buffers": "64MB", "work_mem": "4MB",
                    "unix_socket_path": str(server.socket_path), "tcp_listener": False,
                },
                "schema_sha256": schema_digest,
                "limits": {
                    "deadline_seconds": MAX_TOTAL_SECONDS, "scratch_limit_bytes": MAX_SCRATCH_BYTES,
                    "child_processes": 24, "memory_gib": 12,
                },
                "scratch_peak_bytes": scratch.peak,
            }
        finally:
            server.stop()
            server = None
        scratch.check(force=True)
        setup["scratch_peak_bytes"] = scratch.peak
        observation = {
            "schema_version": "tf00-f2b2-postgres-observation-v1",
            "inputs": {
                "blueprint_revision": R24_REVISION, "blueprint_digest": R24_DIGEST,
                "acceptance_record_id": R24_RECORD_ID, "acceptance_record_digest": R24_RECORD_DIGEST,
            },
            "setup": setup,
            "runs": runs,
            "cleanup": {
                "server_process_group_stopped": True,
                "unix_socket_removed_after_context": False,
                "temporary_root_removed_after_context": False,
            },
        }
        socket_path = Path(setup["cluster"]["unix_socket_path"])
    observation["cleanup"]["temporary_root_removed_after_context"] = not task_root.exists()
    observation["cleanup"]["unix_socket_removed_after_context"] = not socket_path.exists()
    remaining_seconds(deadline)
    observation["setup"]["elapsed_seconds_ceil"] = int(time.monotonic() - started) + 1
    if observation["cleanup"] != {
        "server_process_group_stopped": True,
        "unix_socket_removed_after_context": True,
        "temporary_root_removed_after_context": True,
    }:
        raise BuildUnitError("F2B2 cleanup could not be proven")
    return observation


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--root", required=True, type=Path)
    args = parser.parse_args()
    if not args.execute:
        raise SystemExit("F2B2 requires explicit --execute")
    output = checked_output_path(args.root)
    observation = execute_unit(args.root)
    write_json(output, observation)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
