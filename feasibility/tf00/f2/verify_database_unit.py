"""Verify F2B2 assets and retained observations without database or network access."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parents[1]))
from runner import RunOutcome, ValidationError, make_fault_schedule, parse_run


FILES = (
    "DB_EXECUTION_LOCK.md",
    "schema.sql",
    "postgres_experiment.py",
    "POSTGRES_OBSERVATION.json",
    "verify_database_unit.py",
    "tests/test_postgres_experiment.py",
)
URL = "https://ftp.postgresql.org/pub/source/v18.6/postgresql-18.6.tar.gz"
SIZE = 29_598_283
SHA256 = "983ee554ec53dbeb9b70797bef9fcf4e67e117e7e48ca1463cc80b3ff8e8ff3f"
SEED = 20_260_825
R24 = {
    "blueprint_revision": "veronica-blueprint-kernel-v1-revision-0024",
    "blueprint_digest": "sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607",
    "acceptance_record_id": "acc91327-c65a-45dd-a99b-c8e9f7ce74d0",
    "acceptance_record_digest": "sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332",
}
EXACT_VERSIONS = {
    "postgres": "postgres (PostgreSQL) 18.6",
    "initdb": "initdb (PostgreSQL) 18.6",
    "psql": "psql (PostgreSQL) 18.6",
}
T1_PASS = {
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
    "attempt_digest_mismatch_rejected": True,
    "payload_conflict_rejected": True,
    "generated_outbox_conflict_rolled_back": True,
    "source_digest_mismatch_rejected": True,
    "receipt_immutable": True,
}
T4_PASS = {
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
}
SECRET_PATTERNS = (
    re.compile(rb"BEGIN [A-Z ]*PRIVATE KEY"),
    re.compile(rb"AKIA[0-9A-Z]{16}"),
    re.compile(rb"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(rb"sk-[A-Za-z0-9]{20,}"),
)


def fail(message: str) -> None:
    raise SystemExit(f"TF00 F2B2 verification failed: {message}")


def exact_keys(value, expected, label: str) -> None:
    if not isinstance(value, dict) or set(value) != set(expected):
        fail(f"{label}: exact keys required")


def checked_file(package: Path, relative: str) -> bytes:
    path = package
    parts = Path(relative).parts
    for index, part in enumerate(parts):
        path /= part
        try:
            mode = path.lstat().st_mode
        except OSError as error:
            fail(f"cannot resolve {relative}: {error}")
        if stat.S_ISLNK(mode):
            fail(f"symlink path component: {relative}")
        if index < len(parts) - 1 and not stat.S_ISDIR(mode):
            fail(f"non-directory path component: {relative}")
        if index == len(parts) - 1 and not stat.S_ISREG(mode):
            fail(f"non-regular file: {relative}")
    data = path.read_bytes()
    if not data or not data.endswith(b"\n") or data.endswith(b"\n\n"):
        fail(f"invalid final LF: {relative}")
    if b"\r" in data or b"\x00" in data:
        fail(f"invalid text bytes: {relative}")
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        fail(f"not UTF-8: {relative}")
    for pattern in SECRET_PATTERNS:
        if pattern.search(data):
            fail(f"secret-like bytes: {relative}")
    return data


def strict_json(data: bytes):
    def hook(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                fail(f"duplicate JSON key: {key}")
            value[key] = item
        return value

    try:
        return json.loads(data, object_pairs_hook=hook)
    except json.JSONDecodeError as error:
        fail(f"invalid observation JSON: {error}")


def canonical_digest(value: object) -> str:
    encoded = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


def verify_observation(observation, schema_digest: str) -> None:
    exact_keys(observation, ("schema_version", "inputs", "setup", "runs", "cleanup"), "observation")
    if observation["schema_version"] != "tf00-f2b2-postgres-observation-v1":
        fail("unknown observation schema")
    if observation["inputs"] != R24:
        fail("r24 input binding mismatch")
    setup = observation["setup"]
    exact_keys(
        setup,
        (
            "artifact", "official_public_https_acquisition", "response_closed_before_runs",
            "run_public_network_access", "build", "cluster", "schema_sha256", "limits",
            "scratch_peak_bytes", "elapsed_seconds_ceil",
        ),
        "setup",
    )
    if setup["artifact"] != {"url": URL, "size_bytes": SIZE, "sha256": SHA256}:
        fail("setup artifact mismatch")
    if setup["official_public_https_acquisition"] is not True:
        fail("setup must retain official public HTTPS fact")
    if setup["response_closed_before_runs"] is not True or setup["run_public_network_access"] is not False:
        fail("setup/run network phase separation invalid")
    if setup["build"] != {
        "configure_flags": ["--without-readline", "--without-icu", "--without-zlib"],
        "make_jobs": 6,
        "binary_versions": EXACT_VERSIONS,
    }:
        fail("build observation mismatch")
    cluster = setup["cluster"]
    exact_keys(
        cluster,
        (
            "owner", "encoding", "locale", "auth_local", "auth_host", "listen_addresses",
            "namespace_port", "max_connections", "shared_buffers", "work_mem", "unix_socket_path",
            "tcp_listener",
        ),
        "cluster",
    )
    expected_cluster = {
        "owner": "tf00_owner", "encoding": "UTF8", "locale": "C", "auth_local": "trust",
        "auth_host": "reject", "listen_addresses": "", "namespace_port": 65432,
        "max_connections": 8, "shared_buffers": "64MB", "work_mem": "4MB", "tcp_listener": False,
    }
    for key, value in expected_cluster.items():
        if cluster[key] != value:
            fail(f"cluster setting mismatch: {key}")
    socket_path = cluster["unix_socket_path"]
    if not isinstance(socket_path, str) or not socket_path.startswith("/"):
        fail("Unix socket path must be absolute")
    if "veronica-tf00-f2b2-" not in socket_path or not socket_path.endswith("/.s.PGSQL.65432"):
        fail("Unix socket path is not task-local/frozen")
    if "127.0.0.1" in socket_path:
        fail("loopback endpoint cannot masquerade as Unix socket")
    if setup["schema_sha256"] != schema_digest:
        fail("schema Digest mismatch")
    if setup["limits"] != {
        "deadline_seconds": 5400,
        "scratch_limit_bytes": 30 * 1024 * 1024 * 1024,
        "child_processes": 24,
        "memory_gib": 12,
    }:
        fail("setup limits mismatch")
    peak = setup["scratch_peak_bytes"]
    if not isinstance(peak, int) or isinstance(peak, bool) or not 1 <= peak <= 30 * 1024 * 1024 * 1024:
        fail("scratch peak invalid")
    elapsed = setup["elapsed_seconds_ceil"]
    if not isinstance(elapsed, int) or isinstance(elapsed, bool) or not 1 <= elapsed <= 5400:
        fail("elapsed observation invalid")

    runs = observation["runs"]
    if not isinstance(runs, list) or len(runs) != 6:
        fail("exactly six run observations required")
    seen = set()
    for item in runs:
        exact_keys(item, ("record", "fixtures", "fixtures_digest", "unix_socket"), "run item")
        try:
            record = parse_run(item["record"])
        except ValidationError as error:
            fail(f"invalid RunRecord: {error}")
        key = (record.hypothesis_id, record.run_index)
        if key in seen:
            fail("duplicate hypothesis/run index")
        seen.add(key)
        if record.hypothesis_id not in ("T1", "T4") or record.run_index not in (0, 1, 2):
            fail("unexpected hypothesis/run index")
        if record.family_id != "postgresql" or record.candidate_id != "postgresql-18.6-source":
            fail("run family/candidate mismatch")
        if record.run_id != f"{record.hypothesis_id.lower()}-postgresql-{record.run_index:03d}":
            fail("run identity mismatch")
        if record.seed != SEED or record.fault_schedule != make_fault_schedule(SEED, record.run_index, 6):
            fail("run seed/fault schedule mismatch")
        resources = item["record"]["resources"]
        if resources != {
            "logical_cpu": 6, "memory_gib": 12, "scratch_gib": 30, "child_processes": 24,
            "containers": 0, "vms": 0, "listener_endpoints": [], "run_minutes": 90,
            "credential_values_read": False, "public_network_access": False,
        }:
            fail("run resource/network facts mismatch")
        if item["fixtures_digest"] != canonical_digest(item["fixtures"]):
            fail("fixture Digest mismatch")
        if record.observations_digest != item["fixtures_digest"]:
            fail("RunRecord/fixture Digest mismatch")
        if record.outcome is RunOutcome.PASS:
            expected = dict(T1_PASS if record.hypothesis_id == "T1" else T4_PASS)
            expected["execution_order"] = list(record.fault_schedule)
            if item["fixtures"] != expected or record.failure_code is not None:
                fail("pass record lacks exact mandatory observations")
        elif record.outcome is RunOutcome.FAIL:
            if record.failure_code != "fixture-invariant-violation" or item["fixtures"] != {
                "completed": False, "failure_category": "fixture-invariant-violation"
            }:
                fail("unknown fail code")
        else:
            if record.failure_code not in ("database-execution-incomplete", "server-protocol-uncertain"):
                fail("unknown unknown-code")
            if item["fixtures"] != {"completed": False, "failure_category": record.failure_code}:
                fail("unknown record lacks exact non-pass observations")
        unix_socket = item["unix_socket"]
        if unix_socket != {"path": socket_path, "namespace_port": 65432, "tcp_listener": False}:
            fail("run Unix-socket observation mismatch")
    if seen != {(hypothesis, index) for hypothesis in ("T1", "T4") for index in range(3)}:
        fail("run matrix incomplete")
    if observation["cleanup"] != {
        "server_process_group_stopped": True,
        "unix_socket_removed_after_context": True,
        "temporary_root_removed_after_context": True,
    }:
        fail("cleanup observation invalid")


def verify(root: Path, run_tests: bool = True) -> None:
    package = root / "feasibility" / "tf00" / "f2"
    path = root
    for part in ("feasibility", "tf00", "f2"):
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode) or not stat.S_ISDIR(mode):
            fail("root/package path component must be a regular directory")
        path /= part
    mode = package.lstat().st_mode
    if stat.S_ISLNK(mode) or not stat.S_ISDIR(mode):
        fail("F2 package must be a regular directory")
    contents = {name: checked_file(package, name) for name in FILES}
    lock_text = contents["DB_EXECUTION_LOCK.md"].decode("utf-8")
    for value in (URL, str(SIZE), SHA256, "Unix socket", "F2B3"):
        if value not in lock_text:
            fail(f"database execution lock missing: {value}")
    schema_digest = "sha256:" + hashlib.sha256(contents["schema.sql"]).hexdigest()
    observation = strict_json(contents["POSTGRES_OBSERVATION.json"])
    verify_observation(observation, schema_digest)
    raw = contents["POSTGRES_OBSERVATION.json"].decode("utf-8")
    for forbidden in ("CandidateDisposition", "HypothesisDisposition", "GateResult", "EvidenceBundle"):
        if forbidden in raw:
            fail(f"unauthorized result type in observation: {forbidden}")
    if run_tests:
        completed = subprocess.run(
            [sys.executable, str(package / "tests" / "test_postgres_experiment.py")],
            cwd=str(root),
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=90,
            env={
                "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LANG": "C", "LC_ALL": "C",
                "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(package),
            },
        )
        if completed.returncode != 0:
            fail("F2B2 unit tests failed:\n" + completed.stdout)
    print("TF00 F2B2 PostgreSQL observations verified; no candidate or hypothesis disposition")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--skip-tests", action="store_true")
    args = parser.parse_args()
    verify(args.root.absolute(), run_tests=not args.skip_tests)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
