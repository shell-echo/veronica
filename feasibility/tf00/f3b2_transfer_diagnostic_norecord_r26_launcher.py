"""r26 externally authenticated no-record launcher candidate.

The task-local supervisor authenticates and compiles these exact bytes before calling
``r26_entry``.  This module contains no self-Digest or acceptance authority.  It is a
reviewed-code lifecycle boundary, not a hostile-code sandbox.
"""

import base64
import hashlib
import json
import math
import os
import resource
import select
import signal
import stat
import struct
import sys
import tempfile
import time


RESULT_VERSION = "veronica-r26-result-v1"
CONTEXT_VERSION = "veronica-r26-launch-context-v1"
PREFLIGHT_VERSION = "veronica-r26-exclusive-reaper-preflight-v1"
CHILD_PROTOCOL = "veronica-r26-child-bundle-v1"
CHILD_ENTRY = "bootstrap_main"

R24_REVISION = "veronica-blueprint-kernel-v1-revision-0024"
R24_BLUEPRINT_DIGEST = "sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607"
R24_AUTHORITY = "veronica-repository-owner"
R24_RECORD_ID = "acc91327-c65a-45dd-a99b-c8e9f7ce74d0"
R24_RECORD_DIGEST = "sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332"

R24_VERIFY_ROLE = "r24_verifier"
R24_RECORD_ROLE = "r24_acceptance_record"
R24_PACKAGE_PREFIX = (
    "spec",
    "blueprint",
    "revisions",
    R24_REVISION,
)
CANDIDATE_PREFIX = ("feasibility", "tf00", "f3b2_transfer_diagnostic_norecord_r9")
BOOTSTRAP_PATH = ("feasibility", "tf00", "f3b2_transfer_diagnostic_norecord_r9_bootstrap.py")
MANIFEST_PATH = ("feasibility", "tf00", "f3b2_transfer_diagnostic_norecord_r9.manifest.json")
SOURCE_PATH = ("feasibility", "tf00", "f3b2_transfer_diagnostic_norecord_r26_launcher.py")
MARKER_NAME = "NO_RECORD_TERMINAL_REASON.json"
LEGACY_NAME = "TRANSFER_FAILURE_RECORD.json"

REVIEW_GATES = (
    ("project_control", "0/0/0"),
    ("previous_candidate", "0/0/0"),
    ("dispatch", "0/0/0"),
    ("technical_candidate", "0/0/0"),
)
OUTER_KEYS = ("schema_version", "interpreter_tuple", "source_binding", "launch_context")
INTERPRETER_KEYS = (
    "path",
    "device",
    "inode",
    "mode",
    "owner",
    "size",
    "sha256",
    "implementation",
    "version",
)
SOURCE_KEYS = ("path", "size", "sha256")
LAUNCH_KEYS = (
    "schema_version",
    "review_gates",
    "owner_authorization",
    "repository_root",
    "bootstrap_binding",
    "manifest_binding",
    "candidate_schedule",
    "material_schedule",
    "accepted_r24_tuple",
)
BINDING_KEYS = ("role", "path", "media_kind", "sha256")
R24_KEYS = ("revision_id", "blueprint_digest", "authority", "record_id", "record_digest", "adrs")
CUTOFF_KEYS = (
    "start",
    "context",
    "gate",
    "sentinel",
    "source",
    "work",
    "term",
    "kill",
    "reap",
    "final",
)
PREFLIGHT_KEYS = (
    "version",
    "python_thread",
    "native_thread",
    "sentinel_wait_calls",
    "source_read_calls",
    "sigchld_default",
    "sigchld_blocked",
)
RESULT_KEYS = (
    "version",
    "kind",
    "primary_gate",
    "region",
    "code",
    "cleanup_gates",
    "descriptor_generations",
    "descriptor_residue",
    "close_unknown",
    "process",
    "release",
    "pipe_eof",
    "temp_absent",
    "publication_absent",
    "child_result",
    "exit_code",
)
PROCESS_KEYS = (
    "reaper",
    "anchor",
    "pid_signal_latch",
    "group_term_latch",
    "group_kill_latch",
    "signal_cleanup",
    "wait_calls",
    "term_calls",
    "kill_calls",
    "probe_calls",
)

TERMINAL_PAIRS = (
    ("cli-argument", "argument-error"),
    ("signal-setup", "signal-setup-error"),
    ("preflight", "preflight-error"),
    ("acquisition-before-record", "acquisition-unrecordable"),
    ("cleanup-or-signal-restoration", "cleanup-error"),
    ("post-cleanup-proof", "proof-error"),
    ("record-construction-publication-rollback", "publication-or-rollback-error"),
    ("unexpected-main-result", "unexpected-result"),
    ("unknown", "unknown"),
)
FAILURE_CODES = frozenset(pair[1] for pair in TERMINAL_PAIRS)
EXIT_ZERO_PRIMARY_GATE_ALLOWLIST = ()
ACCEPTED_CHILD_RESULTS = (
    b"successful-acquisition-no-output",
    b"terminal-envelope-published",
)

CANDIDATE_LAYOUT = (
    ("candidate_readme", ("README.md",), "data"),
    ("terminal_reason_contract", ("TERMINAL_REASON_CONTRACT.md",), "data"),
    ("no_record_diagnostic_lock", ("NO_RECORD_DIAGNOSTIC_LOCK.md",), "data"),
    ("diagnostic_runner", ("execute_no_record_diagnostic.py",), "python"),
    ("candidate_verifier", ("verify_no_record_diagnostic_unit.py",), "python"),
    ("diagnostic_runner_test", ("tests", "test_execute_no_record_diagnostic.py"), "data"),
    ("candidate_verifier_test", ("tests", "test_verify_no_record_diagnostic_unit.py"), "data"),
)
REQUIRED_MATERIAL_ROLES = frozenset(
    (
        R24_VERIFY_ROLE,
        R24_RECORD_ROLE,
        "r24_readme",
        "r24_decisions",
        "f3a_lock",
        "f3b1_helper",
        "f3b1_contract",
        "f3b1_lock",
        "transfer_r4_runner",
        "transfer_r4_verifier",
        "transfer_r4_contract",
        "transfer_r4_lock",
    )
)
EXECUTABLE_MEDIA = frozenset(("python",))
DATA_MEDIA = frozenset(("data", "json", "text"))
ALL_MEDIA = EXECUTABLE_MEDIA | DATA_MEDIA

MAX_PATH_COMPONENTS = 64
MAX_COMPONENT_BYTES = 255
MAX_ROOT_BYTES = 4096
MAX_ROLE_BYTES = 128
MAX_BINDINGS = 96
MAX_FILE_BYTES = 4 * 1024 * 1024
MAX_BOOTSTRAP_BYTES = 262144
MAX_MANIFEST_BYTES = 65536
MAX_READ_REQUEST = 65536
MAX_FILE_READS = 65
MAX_DIRECTORY_ENTRIES = 32
MAX_BUNDLE_BYTES = 24 * 1024 * 1024
MAX_FRAME_BYTES = 32 * 1024 * 1024
MAX_PIPE_CALLS = 4096
MAX_OUTPUT_BYTES = 131072
MAX_CHILD_RESULT_BYTES = 65536
MAX_WAIT_CALLS = 4096
MAX_FD_CEILING = 1048576


class R26Failure(Exception):
    """Closed public failure pair plus a sanitized internal label."""

    def __init__(self, region, code, internal):
        Exception.__init__(self, code)
        if (region, code) not in TERMINAL_PAIRS:
            region, code, internal = "unknown", "unknown", "unknown"
        self.region = region
        self.code = code
        self.internal = _safe_label(internal)


def _safe_label(value):
    if type(value) is not str or not value or len(value) > 80:
        return "unknown"
    if any(character not in "abcdefghijklmnopqrstuvwxyz0123456789-" for character in value):
        return "unknown"
    return value


def _fail(region, code, internal):
    raise R26Failure(region, code, internal) from None


def _pairs(value, keys, label):
    if type(value) is not tuple or len(value) != len(keys):
        _fail("preflight", "preflight-error", label)
    names = []
    result = {}
    for pair in value:
        if type(pair) is not tuple or len(pair) != 2 or type(pair[0]) is not str:
            _fail("preflight", "preflight-error", label)
        name, item = pair
        if name in result:
            _fail("preflight", "preflight-error", label)
        names.append(name)
        result[name] = item
    if tuple(names) != keys:
        _fail("preflight", "preflight-error", label)
    return result


def _ascii(value, label, maximum=4096):
    if type(value) is not str or not value or "\x00" in value:
        _fail("preflight", "preflight-error", label)
    try:
        encoded = value.encode("ascii", "strict")
    except BaseException as error:
        del error
        _fail("preflight", "preflight-error", label)
    if len(encoded) > maximum:
        _fail("preflight", "preflight-error", label)
    return value


def _digest(value, label):
    _ascii(value, label, 71)
    if len(value) != 71 or not value.startswith("sha256:"):
        _fail("preflight", "preflight-error", label)
    if any(character not in "0123456789abcdef" for character in value[7:]):
        _fail("preflight", "preflight-error", label)
    return value


def _uint(value, label, maximum=(1 << 63) - 1):
    if type(value) is not int or value < 0 or value > maximum:
        _fail("preflight", "preflight-error", label)
    return value


def _identity(value, label):
    return _ascii(value, label, 256)


def _parts(value, label):
    if type(value) is not tuple or not value or len(value) > MAX_PATH_COMPONENTS:
        _fail("preflight", "preflight-error", label)
    parsed = []
    for part in value:
        _ascii(part, label, MAX_COMPONENT_BYTES)
        if part in (".", "..") or "/" in part:
            _fail("preflight", "preflight-error", label)
        parsed.append(part)
    return tuple(parsed)


def _absolute(value, label):
    _ascii(value, label, MAX_ROOT_BYTES)
    if not value.startswith("/") or value == "/" or value.endswith("/"):
        _fail("preflight", "preflight-error", label)
    return _parts(tuple(value.split("/")[1:]), label)


def _binding(value, label):
    table = _pairs(value, BINDING_KEYS, label)
    role = _ascii(table["role"], label, MAX_ROLE_BYTES)
    path = _parts(table["path"], label)
    media = _ascii(table["media_kind"], label, 16)
    if media not in ALL_MEDIA:
        _fail("preflight", "preflight-error", label)
    return (role, path, media, _digest(table["sha256"], label))


def _schedule(value, label, exact_length=None):
    if type(value) is not tuple or not value or len(value) > MAX_BINDINGS:
        _fail("preflight", "preflight-error", label)
    if exact_length is not None and len(value) != exact_length:
        _fail("preflight", "preflight-error", label)
    result = tuple(_binding(item, label) for item in value)
    roles = tuple(item[0] for item in result)
    paths = tuple(item[1] for item in result)
    if len(roles) != len(set(roles)) or len(paths) != len(set(paths)):
        _fail("preflight", "preflight-error", label)
    return result


def _interpreter(value):
    table = _pairs(value, INTERPRETER_KEYS, "interpreter")
    path = _ascii(table["path"], "interpreter-path", MAX_ROOT_BYTES)
    _absolute(path, "interpreter-path")
    result = (
        ("path", path),
        ("device", _uint(table["device"], "interpreter-device")),
        ("inode", _uint(table["inode"], "interpreter-inode")),
        ("mode", _uint(table["mode"], "interpreter-mode")),
        ("owner", _uint(table["owner"], "interpreter-owner")),
        ("size", _uint(table["size"], "interpreter-size", 64 * 1024 * 1024)),
        ("sha256", _digest(table["sha256"], "interpreter-digest")),
        ("implementation", _identity(table["implementation"], "interpreter-implementation")),
        ("version", _identity(table["version"], "interpreter-version")),
    )
    if dict(result)["size"] == 0:
        _fail("preflight", "preflight-error", "interpreter-size")
    return result


def _source(value):
    table = _pairs(value, SOURCE_KEYS, "source-binding")
    path = _parts(table["path"], "source-path")
    if path != SOURCE_PATH:
        _fail("preflight", "preflight-error", "source-path")
    size = _uint(table["size"], "source-size", 262144)
    if size == 0:
        _fail("preflight", "preflight-error", "source-size")
    return (("path", path), ("size", size), ("sha256", _digest(table["sha256"], "source-digest")))


def _r24(value):
    table = _pairs(value, R24_KEYS, "r24")
    exact = (
        table["revision_id"],
        table["blueprint_digest"],
        table["authority"],
        table["record_id"],
        table["record_digest"],
    )
    if exact != (
        R24_REVISION,
        R24_BLUEPRINT_DIGEST,
        R24_AUTHORITY,
        R24_RECORD_ID,
        R24_RECORD_DIGEST,
    ):
        _fail("preflight", "preflight-error", "r24-tuple")
    adrs = table["adrs"]
    if type(adrs) is not tuple or not adrs or len(adrs) > 128:
        _fail("preflight", "preflight-error", "r24-adrs")
    parsed = []
    seen = set()
    for pair in adrs:
        if type(pair) is not tuple or len(pair) != 2:
            _fail("preflight", "preflight-error", "r24-adrs")
        name = _identity(pair[0], "r24-adr")
        digest = _digest(pair[1], "r24-adr")
        if name in seen:
            _fail("preflight", "preflight-error", "r24-adrs")
        seen.add(name)
        parsed.append((name, digest))
    return exact + (tuple(parsed),)


def _cutoffs(value):
    table = _pairs(value, CUTOFF_KEYS, "cutoffs")
    values = []
    for key in CUTOFF_KEYS:
        item = table[key]
        if type(item) is not float or not math.isfinite(item):
            _fail("preflight", "preflight-error", "cutoffs")
        values.append(item)
    if any(right <= left for left, right in zip(values, values[1:])):
        _fail("preflight", "preflight-error", "cutoffs")
    return tuple((key, table[key]) for key in CUTOFF_KEYS)


def _preflight(value):
    table = _pairs(value, PREFLIGHT_KEYS, "preflight")
    if table["version"] != PREFLIGHT_VERSION:
        _fail("preflight", "preflight-error", "preflight-version")
    for key in ("python_thread", "native_thread", "sentinel_wait_calls", "source_read_calls"):
        if type(table[key]) is not int or table[key] <= 0 or table[key].bit_length() > 63:
            _fail("preflight", "preflight-error", "preflight-value")
    if table["sigchld_default"] is not True or table["sigchld_blocked"] is not True:
        _fail("preflight", "preflight-error", "preflight-signal")
    return tuple((key, table[key]) for key in PREFLIGHT_KEYS)


def _context(value):
    outer = _pairs(value, OUTER_KEYS, "outer")
    if outer["schema_version"] != CONTEXT_VERSION:
        _fail("preflight", "preflight-error", "outer-version")
    interpreter = _interpreter(outer["interpreter_tuple"])
    source = _source(outer["source_binding"])
    launch = _pairs(outer["launch_context"], LAUNCH_KEYS, "launch")
    if launch["schema_version"] != CONTEXT_VERSION:
        _fail("preflight", "preflight-error", "launch-version")
    if launch["review_gates"] != REVIEW_GATES:
        _fail("preflight", "preflight-error", "review-gates")
    if type(launch["owner_authorization"]) is not bool or launch["owner_authorization"] is not True:
        _fail("preflight", "preflight-error", "owner-authorization")
    root = launch["repository_root"]
    _absolute(root, "repository-root")
    bootstrap = _binding(launch["bootstrap_binding"], "bootstrap")
    manifest = _binding(launch["manifest_binding"], "manifest")
    if bootstrap[:3] != ("bootstrap", BOOTSTRAP_PATH, "python"):
        _fail("preflight", "preflight-error", "bootstrap-binding")
    if manifest[:3] != ("manifest", MANIFEST_PATH, "json"):
        _fail("preflight", "preflight-error", "manifest-binding")
    candidate = _schedule(launch["candidate_schedule"], "candidate", 7)
    expected_candidate = tuple(
        (role, CANDIDATE_PREFIX + suffix, media) for role, suffix, media in CANDIDATE_LAYOUT
    )
    if tuple(item[:3] for item in candidate) != expected_candidate:
        _fail("preflight", "preflight-error", "candidate-layout")
    material = _schedule(launch["material_schedule"], "material")
    if not REQUIRED_MATERIAL_ROLES.issubset(frozenset(item[0] for item in material)):
        _fail("preflight", "preflight-error", "material-roles")
    role_set = {bootstrap[0], manifest[0]}
    path_set = {bootstrap[1], manifest[1]}
    for binding in candidate + material:
        if binding[0] in role_set or binding[1] in path_set:
            _fail("preflight", "preflight-error", "binding-collision")
        role_set.add(binding[0])
        path_set.add(binding[1])
    by_role = {item[0]: item for item in material}
    if by_role[R24_VERIFY_ROLE][1:3] != (R24_PACKAGE_PREFIX + ("verify_revision.py",), "python"):
        _fail("preflight", "preflight-error", "r24-verifier")
    if by_role[R24_RECORD_ROLE][1] != R24_PACKAGE_PREFIX + ("ACCEPTANCE_RECORD",):
        _fail("preflight", "preflight-error", "r24-record")
    if by_role[R24_RECORD_ROLE][2] not in DATA_MEDIA:
        _fail("preflight", "preflight-error", "r24-record")
    return {
        "root": root,
        "interpreter": interpreter,
        "source": source,
        "bootstrap": bootstrap,
        "manifest": manifest,
        "candidate": candidate,
        "material": material,
        "r24": _r24(launch["accepted_r24_tuple"]),
    }


def _deadline(cutoffs, key, region, code, internal):
    try:
        current = time.monotonic()
    except BaseException as error:
        del error
        _fail("unknown", "unknown", "clock")
    if not math.isfinite(current) or current >= dict(cutoffs)[key]:
        _fail(region, code, internal)
    return current


class RunState:
    def __init__(self):
        self.primary = None
        self.cleanup = []

    def set_primary(self, failure):
        if self.primary is None:
            self.primary = (failure.region, failure.code, failure.internal)

    def cleanup_gate(self, label):
        safe = _safe_label(label)
        if len(self.cleanup) >= 128:
            safe = "cleanup-overflow"
            if safe in self.cleanup:
                return
        self.cleanup.append(safe)


class DescriptorLedger:
    """A numeric fd is never retried after its generation becomes uncertain."""

    def __init__(self, run_state):
        self.run_state = run_state
        self.next_generation = 1
        self.by_number = {}
        self.entries = []
        self.blocked = False

    def acquire(self, descriptor, role):
        if self.blocked or type(descriptor) is not int or descriptor < 0 or descriptor in self.by_number:
            _fail("preflight", "preflight-error", "descriptor-acquire")
        generation = self.next_generation
        self.next_generation += 1
        entry = [generation, descriptor, _safe_label(role), "open"]
        self.entries.append(entry)
        self.by_number[descriptor] = entry
        return descriptor

    def acquire_pair(self, pair, left_role, right_role):
        if (
            self.blocked
            or type(pair) is not tuple
            or len(pair) != 2
            or type(pair[0]) is not int
            or type(pair[1]) is not int
            or pair[0] < 0
            or pair[1] < 0
            or pair[0] == pair[1]
            or pair[0] in self.by_number
            or pair[1] in self.by_number
        ):
            _fail("preflight", "preflight-error", "descriptor-pair")
        return (self.acquire(pair[0], left_role), self.acquire(pair[1], right_role))

    def close(self, descriptor, gate="descriptor-close-unknown"):
        entry = self.by_number.get(descriptor)
        if entry is None or entry[3] != "open":
            self.run_state.cleanup_gate("descriptor-close-state")
            return False
        try:
            os.close(descriptor)
        except BaseException as error:
            del error
            entry[3] = "close_unknown"
            self.by_number.pop(descriptor, None)
            self.blocked = True
            self.run_state.cleanup_gate(gate)
            return False
        entry[3] = "closed"
        self.by_number.pop(descriptor, None)
        return True

    def cleanup(self):
        for entry in tuple(reversed(self.entries)):
            if entry[3] == "open" and entry[1] in self.by_number:
                self.close(entry[1])

    def summary(self):
        return (
            tuple((item[0], item[2], item[3]) for item in self.entries),
            len(self.by_number),
            any(item[3] == "close_unknown" for item in self.entries),
        )


def _directory_flags():
    if not hasattr(os, "O_DIRECTORY") or not hasattr(os, "O_NOFOLLOW"):
        _fail("preflight", "preflight-error", "directory-flags")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    return flags


def _file_flags():
    if not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_NONBLOCK"):
        _fail("preflight", "preflight-error", "file-flags")
    flags = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    return flags


def _open_root(path, ledger):
    current = ledger.acquire(os.open("/", _directory_flags()), "repository-root")
    identity = None
    for part in _absolute(path, "repository-root"):
        opened = ledger.acquire(os.open(part, _directory_flags(), dir_fd=current), "repository-component")
        info = os.fstat(opened)
        if not stat.S_ISDIR(info.st_mode):
            _fail("preflight", "preflight-error", "repository-root")
        if not ledger.close(current):
            _fail("cleanup-or-signal-restoration", "cleanup-error", "root-close")
        current = opened
        identity = (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_nlink)
    if identity is None:
        _fail("preflight", "preflight-error", "repository-root")
    return current, identity


def _read_binding(root_fd, binding, ledger, cutoffs, maximum=MAX_FILE_BYTES):
    role, parts, _, expected_digest = binding
    current = root_fd
    opened_directories = []
    descriptor = None
    primary = None
    result = None
    try:
        for part in parts[:-1]:
            descriptor_value = os.open(part, _directory_flags(), dir_fd=current)
            opened = ledger.acquire(descriptor_value, "material-directory")
            opened_directories.append(opened)
            current = opened
        descriptor_value = os.open(parts[-1], _file_flags(), dir_fd=current)
        descriptor = ledger.acquire(descriptor_value, "material-file")
        before = os.fstat(descriptor)
        if (
            not stat.S_ISREG(before.st_mode)
            or before.st_nlink != 1
            or before.st_size <= 0
            or before.st_size > maximum
        ):
            _fail("preflight", "preflight-error", "material-identity")
        remaining = before.st_size
        chunks = []
        calls = 0
        while remaining:
            _deadline(cutoffs, "work", "preflight", "preflight-error", "material-deadline")
            if calls >= MAX_FILE_READS:
                _fail("preflight", "preflight-error", "material-read-budget")
            request = min(remaining, MAX_READ_REQUEST)
            try:
                chunk = os.read(descriptor, request)
            except InterruptedError:
                calls += 1
                continue
            except BaseException as error:
                del error
                _fail("preflight", "preflight-error", "material-read")
            calls += 1
            if not chunk or len(chunk) > request:
                _fail("preflight", "preflight-error", "material-short-read")
            chunks.append(chunk)
            remaining -= len(chunk)
        try:
            extra = os.read(descriptor, 1)
        except BaseException as error:
            del error
            _fail("preflight", "preflight-error", "material-eof")
        if extra:
            _fail("preflight", "preflight-error", "material-growth")
        after = os.fstat(descriptor)
        first_identity = (
            before.st_dev,
            before.st_ino,
            before.st_mode,
            before.st_uid,
            before.st_size,
            before.st_nlink,
        )
        second_identity = (
            after.st_dev,
            after.st_ino,
            after.st_mode,
            after.st_uid,
            after.st_size,
            after.st_nlink,
        )
        data = b"".join(chunks)
        if first_identity != second_identity or len(data) != before.st_size:
            _fail("preflight", "preflight-error", "material-drift")
        if "sha256:" + hashlib.sha256(data).hexdigest() != expected_digest:
            _fail("preflight", "preflight-error", "material-digest")
        result = (data, calls, first_identity)
    except R26Failure as failure:
        primary = failure
    except BaseException as error:
        del error
        primary = R26Failure("unknown", "unknown", "material-unexpected")
    finally:
        if descriptor is not None and descriptor in ledger.by_number:
            ledger.close(descriptor)
        for opened in reversed(opened_directories):
            if opened in ledger.by_number:
                ledger.close(opened)
    if primary is not None:
        raise primary
    if ledger.blocked:
        _fail("cleanup-or-signal-restoration", "cleanup-error", "material-close")
    return result


def _strict_manifest(data):
    if not data or len(data) > MAX_MANIFEST_BYTES or data.startswith(b"\xef\xbb\xbf"):
        _fail("preflight", "preflight-error", "manifest-format")
    if b"\r" in data or not data.endswith(b"\n"):
        _fail("preflight", "preflight-error", "manifest-format")

    def hook(pairs):
        result = {}
        for key, value in pairs:
            if type(key) is not str or key in result:
                _fail("preflight", "preflight-error", "manifest-duplicate")
            result[key] = value
        return result

    try:
        document = json.loads(data.decode("utf-8", "strict"), object_pairs_hook=hook)
    except R26Failure:
        raise
    except BaseException as error:
        del error
        _fail("preflight", "preflight-error", "manifest-parse")
    if type(document) is not dict or tuple(document) != ("schema_version", "candidate_namespace", "files"):
        _fail("preflight", "preflight-error", "manifest-schema")
    if document["schema_version"] != 1 or document["candidate_namespace"] != "/".join(CANDIDATE_PREFIX):
        _fail("preflight", "preflight-error", "manifest-identity")
    files = document["files"]
    if type(files) is not list or len(files) != 7:
        _fail("preflight", "preflight-error", "manifest-cardinality")
    parsed = []
    for item in files:
        if type(item) is not dict or tuple(item) != BINDING_KEYS:
            _fail("preflight", "preflight-error", "manifest-member")
        value = tuple(
            (key, tuple(item[key]) if key == "path" and type(item[key]) is list else item[key])
            for key in BINDING_KEYS
        )
        parsed.append(_binding(value, "manifest-member"))
    if len({item[0] for item in parsed}) != 7 or len({item[1] for item in parsed}) != 7:
        _fail("preflight", "preflight-error", "manifest-duplicate")
    return tuple(parsed)


def _inventory(root_fd, ledger):
    current = root_fd
    owned = []
    for part in CANDIDATE_PREFIX:
        opened = ledger.acquire(os.open(part, _directory_flags(), dir_fd=current), "candidate-directory")
        owned.append(opened)
        current = opened
    tests_fd = None
    primary = None
    inventory = None
    try:
        with os.scandir(current) as iterator:
            root_entries = []
            for entry in iterator:
                if len(root_entries) >= MAX_DIRECTORY_ENTRIES:
                    _fail("preflight", "preflight-error", "candidate-inventory")
                info = entry.stat(follow_symlinks=False)
                root_entries.append((entry.name, info.st_mode, info.st_nlink, entry.is_symlink()))
        expected = {
            "README.md",
            "TERMINAL_REASON_CONTRACT.md",
            "NO_RECORD_DIAGNOSTIC_LOCK.md",
            "execute_no_record_diagnostic.py",
            "verify_no_record_diagnostic_unit.py",
            "tests",
        }
        if {item[0] for item in root_entries} != expected:
            _fail("preflight", "preflight-error", "candidate-inventory")
        for name, mode, links, is_link in root_entries:
            if is_link or (name == "tests" and not stat.S_ISDIR(mode)):
                _fail("preflight", "preflight-error", "candidate-inventory")
            if name != "tests" and (not stat.S_ISREG(mode) or links != 1):
                _fail("preflight", "preflight-error", "candidate-inventory")
        tests_fd = ledger.acquire(os.open("tests", _directory_flags(), dir_fd=current), "tests-directory")
        with os.scandir(tests_fd) as iterator:
            tests = []
            for entry in iterator:
                if len(tests) >= MAX_DIRECTORY_ENTRIES:
                    _fail("preflight", "preflight-error", "tests-inventory")
                info = entry.stat(follow_symlinks=False)
                tests.append((entry.name, info.st_mode, info.st_nlink, entry.is_symlink()))
        expected_tests = {"test_execute_no_record_diagnostic.py", "test_verify_no_record_diagnostic_unit.py"}
        if {item[0] for item in tests} != expected_tests:
            _fail("preflight", "preflight-error", "tests-inventory")
        if any(link or not stat.S_ISREG(mode) or links != 1 for _, mode, links, link in tests):
            _fail("preflight", "preflight-error", "tests-inventory")
        inventory = tuple(CANDIDATE_PREFIX + suffix for _, suffix, _ in CANDIDATE_LAYOUT)
    except R26Failure as failure:
        primary = failure
    except BaseException as error:
        del error
        primary = R26Failure("unknown", "unknown", "inventory-unexpected")
    finally:
        if tests_fd is not None and tests_fd in ledger.by_number:
            ledger.close(tests_fd)
        for opened in reversed(owned):
            if opened in ledger.by_number:
                ledger.close(opened)
    if primary is not None:
        raise primary
    if ledger.blocked:
        _fail("cleanup-or-signal-restoration", "cleanup-error", "inventory-close")
    return inventory


def _authenticate_material(context, ledger, cutoffs):
    root_fd, root_identity = _open_root(context["root"], ledger)
    bootstrap = _read_binding(root_fd, context["bootstrap"], ledger, cutoffs, MAX_BOOTSTRAP_BYTES)[0]
    manifest = _read_binding(root_fd, context["manifest"], ledger, cutoffs, MAX_MANIFEST_BYTES)[0]
    parsed_manifest = _strict_manifest(manifest)
    if parsed_manifest != context["candidate"]:
        _fail("preflight", "preflight-error", "manifest-schedule")
    if _inventory(root_fd, ledger) != tuple(item[1] for item in context["candidate"]):
        _fail("preflight", "preflight-error", "inventory-order")
    candidate_objects = []
    for binding in context["candidate"]:
        candidate_objects.append((binding, _read_binding(root_fd, binding, ledger, cutoffs)[0]))
    material_objects = []
    for binding in context["material"]:
        material_objects.append((binding, _read_binding(root_fd, binding, ledger, cutoffs)[0]))
    current = os.fstat(root_fd)
    if (current.st_dev, current.st_ino, current.st_mode, current.st_uid, current.st_nlink) != root_identity:
        _fail("preflight", "preflight-error", "repository-root-drift")
    _deadline(cutoffs, "work", "preflight", "preflight-error", "material-deadline")
    return {
        "root_fd": root_fd,
        "bootstrap": bootstrap,
        "manifest": manifest,
        "candidate": tuple(candidate_objects),
        "material": tuple(material_objects),
        "publication_absent": True,
    }


def _reprove_supervisor(preflight):
    table = dict(preflight)
    try:
        frames = sys._current_frames()
        handler = signal.getsignal(signal.SIGCHLD)
        mask = signal.pthread_sigmask(signal.SIG_BLOCK, set())
    except BaseException as error:
        del error
        _fail("preflight", "preflight-error", "supervisor-reproof")
    if tuple(frames) != (table["python_thread"],):
        _fail("preflight", "preflight-error", "python-thread-drift")
    if sys.platform != "linux" or not os.path.isdir("/proc/self/task"):
        _fail("preflight", "preflight-error", "native-thread-proof-unavailable")
    try:
        native = tuple(sorted(int(name) for name in os.listdir("/proc/self/task") if name.isdecimal()))
    except BaseException as error:
        del error
        _fail("preflight", "preflight-error", "native-thread-proof")
    if native != (table["native_thread"],):
        _fail("preflight", "preflight-error", "native-thread-drift")
    if handler != signal.SIG_DFL or signal.SIGCHLD not in mask:
        _fail("preflight", "preflight-error", "sigchld-drift")


def _publication_capability():
    # No accepted Python primitive supplies identity-preserving atomic no-replace last commit on
    # the locked Darwin runtime.  rename/replace and link-plus-unlink are not substitutes.
    return False


CHILD_DRIVER = r'''import argparse
import base64
import hashlib
import json
import os
import shutil
import signal
import stat
import sys
import tempfile

PROTOCOL = "veronica-r26-child-bundle-v1"
R24_REVISION = "veronica-blueprint-kernel-v1-revision-0024"
R24_PREFIX = ("spec", "blueprint", "revisions", R24_REVISION)
CANDIDATE_PREFIX = ("feasibility", "tf00", "f3b2_transfer_diagnostic_norecord_r9")
BOOTSTRAP_PATH = ("feasibility", "tf00", "f3b2_transfer_diagnostic_norecord_r9_bootstrap.py")
MANIFEST_PATH = ("feasibility", "tf00", "f3b2_transfer_diagnostic_norecord_r9.manifest.json")
REQUIRED_MATERIAL_ROLES = frozenset((
    "r24_verifier", "r24_acceptance_record", "r24_readme", "r24_decisions", "f3a_lock",
    "f3b1_helper", "f3b1_contract", "f3b1_lock", "transfer_r4_runner",
    "transfer_r4_verifier", "transfer_r4_contract", "transfer_r4_lock",
))
ALL_MEDIA = frozenset(("python", "data", "json", "text"))
LAYOUT = (
    ("candidate_readme", ("README.md",), "data"),
    ("terminal_reason_contract", ("TERMINAL_REASON_CONTRACT.md",), "data"),
    ("no_record_diagnostic_lock", ("NO_RECORD_DIAGNOSTIC_LOCK.md",), "data"),
    ("diagnostic_runner", ("execute_no_record_diagnostic.py",), "python"),
    ("candidate_verifier", ("verify_no_record_diagnostic_unit.py",), "python"),
    ("diagnostic_runner_test", ("tests", "test_execute_no_record_diagnostic.py"), "data"),
    ("candidate_verifier_test", ("tests", "test_verify_no_record_diagnostic_unit.py"), "data"),
)
MAX_FRAME = 32 * 1024 * 1024
MAX_OBJECTS = 96
MAX_OBJECT_BYTES = 4 * 1024 * 1024
MAX_CALLS = 8192
OUT = os.dup(1)

class ChildFailure(Exception):
    pass

def fail():
    raise ChildFailure() from None

def read_exact(size):
    if type(size) is not int or size < 0 or size > MAX_FRAME:
        fail()
    result = bytearray()
    calls = 0
    while len(result) < size:
        if calls >= MAX_CALLS:
            fail()
        chunk = os.read(0, min(65536, size - len(result)))
        calls += 1
        if not chunk:
            fail()
        result.extend(chunk)
    return bytes(result)

def frame():
    header = read_exact(9)
    if header[:1] != b"B":
        fail()
    size = int.from_bytes(header[1:], "big")
    payload = read_exact(size)
    if os.read(0, 1):
        fail()
    return payload

def send(kind, payload):
    if kind not in (b"R", b"E") or type(payload) is not bytes or not payload or len(payload) > 65536:
        fail()
    message = kind + len(payload).to_bytes(8, "big") + payload
    offset = 0
    calls = 0
    while offset < len(message):
        if calls >= MAX_CALLS:
            fail()
        written = os.write(OUT, message[offset:])
        calls += 1
        if written <= 0:
            fail()
        offset += written

def strict_json(payload):
    def hook(pairs):
        result = {}
        for key, value in pairs:
            if type(key) is not str or key in result:
                fail()
            result[key] = value
        return result
    try:
        return json.loads(payload.decode("ascii", "strict"), object_pairs_hook=hook)
    except ChildFailure:
        raise
    except BaseException:
        fail()

def digest(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()

def digest_value(value):
    if type(value) is not str or len(value) != 71 or not value.startswith("sha256:"):
        fail()
    if any(character not in "0123456789abcdef" for character in value[7:]):
        fail()
    return value

def role_value(value):
    if type(value) is not str or not value or len(value.encode("ascii", "strict")) > 128:
        fail()
    if "\x00" in value:
        fail()
    return value

def media_value(value):
    if type(value) is not str or value not in ALL_MEDIA:
        fail()
    return value

def path_parts(value):
    if type(value) is not list or not value or len(value) > 64:
        fail()
    result = tuple(value)
    if any(type(part) is not str or not part or len(part.encode("ascii", "strict")) > 255 or part in (".", "..") or "/" in part or "\x00" in part for part in result):
        fail()
    return result

def decode_object(item):
    if type(item) is not dict or tuple(item) != ("role", "path", "media_kind", "sha256", "bytes"):
        fail()
    role = role_value(item["role"])
    path = path_parts(item["path"])
    media = media_value(item["media_kind"])
    expected = digest_value(item["sha256"])
    try:
        data = base64.b64decode(item["bytes"].encode("ascii", "strict"), validate=True)
    except BaseException:
        fail()
    if not data or len(data) > MAX_OBJECT_BYTES or digest(data) != expected:
        fail()
    return (role, path, media, expected, data)

def parse_schedule(value):
    if type(value) is not list or not value or len(value) > MAX_OBJECTS:
        fail()
    parsed = []
    for item in value:
        if type(item) is not dict or tuple(item) != ("role", "path", "media_kind", "sha256"):
            fail()
        parsed.append((
            role_value(item["role"]),
            path_parts(item["path"]),
            media_value(item["media_kind"]),
            digest_value(item["sha256"]),
        ))
    result = tuple(parsed)
    if len({item[0] for item in result}) != len(result) or len({item[1] for item in result}) != len(result):
        fail()
    return result

def parse_manifest(data):
    document = strict_json(data)
    if type(document) is not dict or tuple(document) != ("schema_version", "candidate_namespace", "files"):
        fail()
    if document["schema_version"] != 1 or document["candidate_namespace"] != "/".join(CANDIDATE_PREFIX):
        fail()
    result = parse_schedule(document["files"])
    expected = tuple((role, CANDIDATE_PREFIX + suffix, media) for role, suffix, media in LAYOUT)
    if tuple(item[:3] for item in result) != expected:
        fail()
    return result

def write_all(descriptor, data):
    offset = 0
    calls = 0
    while offset < len(data):
        if calls >= MAX_CALLS:
            fail()
        written = os.write(descriptor, data[offset:])
        calls += 1
        if written <= 0:
            fail()
        offset += written

def make_r24_projection(objects):
    root = tempfile.mkdtemp(prefix="r26-r24-", dir=".")
    try:
        for role, parts, media, expected, data in objects:
            if parts[:4] != R24_PREFIX:
                continue
            current = root
            for part in parts[:-1]:
                current = os.path.join(current, part)
                os.mkdir(current, 0o700) if not os.path.exists(current) else None
            target = os.path.join(current, parts[-1])
            descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
            try:
                write_all(descriptor, data)
            finally:
                os.close(descriptor)
        return root
    except BaseException:
        shutil.rmtree(root, ignore_errors=True)
        raise

def verify_r24(code, objects, accepted):
    if type(accepted) is not list or len(accepted) != 6:
        fail()
    exact = tuple(accepted[:5])
    if exact != (
        R24_REVISION,
        "sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607",
        "veronica-repository-owner",
        "acc91327-c65a-45dd-a99b-c8e9f7ce74d0",
        "sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332",
    ):
        fail()
    if type(accepted[5]) is not list or not accepted[5] or len(accepted[5]) > 128:
        fail()
    adrs = []
    seen = set()
    for item in accepted[5]:
        if type(item) is not list or len(item) != 2:
            fail()
        identity = role_value(item[0])
        expected = digest_value(item[1])
        if identity in seen:
            fail()
        seen.add(identity)
        adrs.append((identity, expected))
    adrs = tuple(adrs)
    root = make_r24_projection(objects)
    try:
        namespace = {"__name__": "__authenticated_r24__", "__file__": None, "__package__": None}
        exec(code, namespace, namespace)
        verifier = namespace.get("verify_candidate")
        parser = namespace.get("parse_record")
        if not callable(verifier) or not callable(parser):
            fail()
        args = argparse.Namespace(
            root=root,
            expected_revision_id=exact[0],
            expected_blueprint_digest=exact[1],
            require_accepted=True,
            trusted_authority_id=exact[2],
            trusted_record_id=exact[3],
            trusted_record_digest=exact[4],
            self_test=False,
        )
        metadata, records, computed = verifier(args)
        actual_adrs = tuple((item.identity, item.digest) for item in records)
        if (metadata.revision_id, metadata.declared_digest, computed, actual_adrs) != (exact[0], exact[1], exact[1], adrs):
            fail()
        matches = [item for item in objects if item[0] == "r24_acceptance_record"]
        if len(matches) != 1:
            fail()
        if parser(matches[0][4], metadata.revision_id, computed, records) != exact[2:5]:
            fail()
    finally:
        shutil.rmtree(root, ignore_errors=False)

class NullOutput:
    def write(self, value):
        return len(value) if type(value) is str else 0
    def flush(self):
        return None

def safe_builtins():
    names = (
        "BaseException", "Exception", "RuntimeError", "ValueError", "TypeError", "AssertionError",
        "bool", "bytes", "bytearray", "dict", "enumerate", "frozenset", "int", "isinstance",
        "len", "list", "map", "max", "min", "next", "object", "range", "set", "slice", "str",
        "sum", "tuple", "zip", "exec",
    )
    return {name: getattr(__builtins__, name) if not isinstance(__builtins__, dict) else __builtins__[name] for name in names}

def run():
    control = strict_json(frame())
    if type(control) is not dict or tuple(control) != ("protocol", "manifest_schedule", "object_schedule", "accepted_r24_tuple", "objects"):
        fail()
    if control["protocol"] != PROTOCOL or type(control["objects"]) is not list:
        fail()
    objects = tuple(decode_object(item) for item in control["objects"])
    if not objects or len(objects) > MAX_OBJECTS:
        fail()
    if len({item[0] for item in objects}) != len(objects) or len({item[1] for item in objects}) != len(objects):
        fail()
    object_schedule = parse_schedule(control["object_schedule"])
    manifest_schedule = parse_schedule(control["manifest_schedule"])
    if tuple(item[:4] for item in objects) != object_schedule:
        fail()
    manifests = [item for item in objects if item[0] == "manifest"]
    bootstraps = [item for item in objects if item[0] == "bootstrap"]
    verifiers = [item for item in objects if item[0] == "r24_verifier"]
    records = [item for item in objects if item[0] == "r24_acceptance_record"]
    if len(manifests) != 1 or len(bootstraps) != 1 or len(verifiers) != 1 or len(records) != 1:
        fail()
    if bootstraps[0][1:3] != (BOOTSTRAP_PATH, "python"):
        fail()
    if manifests[0][1:3] != (MANIFEST_PATH, "json"):
        fail()
    if verifiers[0][1:3] != (R24_PREFIX + ("verify_revision.py",), "python"):
        fail()
    if records[0][1] != R24_PREFIX + ("ACCEPTANCE_RECORD",) or records[0][2] not in ("data", "json", "text"):
        fail()
    if not REQUIRED_MATERIAL_ROLES.issubset(frozenset(item[0] for item in objects)):
        fail()
    if parse_manifest(manifests[0][4]) != manifest_schedule:
        fail()
    candidate = tuple(item[:4] for item in objects if item[1][:3] == CANDIDATE_PREFIX)
    if candidate != manifest_schedule:
        fail()
    compiled = {}
    for role, parts, media, expected, data in objects:
        if media == "python" or role == "bootstrap":
            if role in compiled:
                fail()
            compiled[role] = compile(data, "<authenticated-object>", "exec", dont_inherit=True)
    verify_r24(compiled["r24_verifier"], objects, control["accepted_r24_tuple"])
    permit_order = tuple(code for role, code in compiled.items() if role != "r24_verifier")
    permit_index = [0]
    audit_open = [True]
    def audit(event, args):
        if not audit_open[0]:
            fail()
        if (
            event == "exec"
            and type(args) is tuple
            and len(args) == 1
            and permit_index[0] < len(permit_order)
            and args[0] is permit_order[permit_index[0]]
        ):
            permit_index[0] += 1
            return
        fail()
    sys.addaudithook(audit)
    sys.stdout = NullOutput()
    sys.stderr = NullOutput()
    namespace = {
        "__name__": "__authenticated_bootstrap__",
        "__file__": None,
        "__package__": None,
        "__builtins__": safe_builtins(),
    }
    exec(compiled["bootstrap"], namespace, namespace)
    entry = namespace.get("bootstrap_main")
    if not callable(entry):
        fail()
    data_roles = tuple((role, data) for role, parts, media, expected, data in objects if media != "python" and role not in ("manifest", "r24_acceptance_record"))
    code_roles = tuple((role, code) for role, code in compiled.items() if role not in ("bootstrap", "r24_verifier"))
    result = entry(tuple(control["accepted_r24_tuple"][:5]), data_roles, code_roles)
    if permit_index[0] != len(permit_order):
        fail()
    audit_open[0] = False
    if type(result) is not bytes or not result or len(result) > 65536:
        fail()
    send(b"R", result)

try:
    run()
except BaseException:
    try:
        send(b"E", b"child-error")
    except BaseException:
        pass
while True:
    signal.pause()
'''


def _bundle(context, material):
    objects = [(context["bootstrap"], material["bootstrap"]), (context["manifest"], material["manifest"])]
    objects.extend(material["candidate"])
    objects.extend(material["material"])
    encoded = []
    for binding, data in objects:
        encoded.append(
            {
                "role": binding[0],
                "path": list(binding[1]),
                "media_kind": binding[2],
                "sha256": binding[3],
                "bytes": base64.b64encode(data).decode("ascii"),
            }
        )
    document = {
        "protocol": CHILD_PROTOCOL,
        "manifest_schedule": [
            {"role": item[0], "path": list(item[1]), "media_kind": item[2], "sha256": item[3]}
            for item in context["candidate"]
        ],
        "object_schedule": [
            {"role": item[0][0], "path": list(item[0][1]), "media_kind": item[0][2], "sha256": item[0][3]}
            for item in objects
        ],
        "accepted_r24_tuple": list(context["r24"][:5]) + [[list(item) for item in context["r24"][5]]],
        "objects": encoded,
    }
    try:
        payload = json.dumps(document, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode("ascii")
    except BaseException as error:
        del error
        _fail("preflight", "preflight-error", "bundle-encode")
    if not payload or len(payload) > MAX_BUNDLE_BYTES:
        _fail("preflight", "preflight-error", "bundle-size")
    return payload


def _frame(kind, payload):
    if type(kind) is not bytes or len(kind) != 1 or type(payload) is not bytes or len(payload) > MAX_FRAME_BYTES:
        _fail("preflight", "preflight-error", "frame")
    return kind + struct.pack(">Q", len(payload)) + payload


def _pipe(ledger, left_role, right_role):
    if ledger.blocked:
        _fail("cleanup-or-signal-restoration", "cleanup-error", "pipe-ledger-blocked")
    try:
        pair = os.pipe()
    except BaseException as error:
        del error
        _fail("preflight", "preflight-error", "pipe-create")
    return ledger.acquire_pair(pair, left_role, right_role)


def _set_nonblocking(descriptor):
    try:
        os.set_blocking(descriptor, False)
    except BaseException as error:
        del error
        _fail("acquisition-before-record", "acquisition-unrecordable", "pipe-nonblocking")


def _write_all(descriptor, data, cutoff):
    offset = 0
    calls = 0
    while offset < len(data):
        if calls >= MAX_PIPE_CALLS or time.monotonic() >= cutoff:
            _fail("acquisition-before-record", "acquisition-unrecordable", "pipe-write")
        try:
            _, writable, _ = select.select((), (descriptor,), (), min(0.05, max(0.0, cutoff - time.monotonic())))
            if descriptor not in writable:
                calls += 1
                continue
            written = os.write(descriptor, data[offset : offset + MAX_READ_REQUEST])
        except InterruptedError:
            calls += 1
            continue
        except BaseException as error:
            del error
            _fail("acquisition-before-record", "acquisition-unrecordable", "pipe-write")
        calls += 1
        if written <= 0:
            _fail("acquisition-before-record", "acquisition-unrecordable", "pipe-write")
        offset += written


def _read_fixed(descriptor, size, cutoff):
    data = bytearray()
    calls = 0
    while len(data) < size:
        if calls >= MAX_PIPE_CALLS or time.monotonic() >= cutoff:
            _fail("acquisition-before-record", "acquisition-unrecordable", "pipe-read")
        try:
            ready, _, _ = select.select((descriptor,), (), (), min(0.05, max(0.0, cutoff - time.monotonic())))
            if descriptor not in ready:
                calls += 1
                continue
            chunk = os.read(descriptor, size - len(data))
        except InterruptedError:
            calls += 1
            continue
        except BaseException as error:
            del error
            _fail("acquisition-before-record", "acquisition-unrecordable", "pipe-read")
        calls += 1
        if not chunk:
            _fail("acquisition-before-record", "acquisition-unrecordable", "pipe-eof")
        data.extend(chunk)
    return bytes(data)


def _expect_eof(descriptor, cutoff, label):
    calls = 0
    while calls < MAX_PIPE_CALLS and time.monotonic() < cutoff:
        try:
            ready, _, _ = select.select(
                (descriptor,), (), (), min(0.05, max(0.0, cutoff - time.monotonic()))
            )
            if descriptor not in ready:
                calls += 1
                continue
            chunk = os.read(descriptor, 1)
        except InterruptedError:
            calls += 1
            continue
        except BaseException as error:
            del error
            _fail("acquisition-before-record", "acquisition-unrecordable", label)
        calls += 1
        if chunk:
            _fail("acquisition-before-record", "acquisition-unrecordable", label)
        return
    _fail("acquisition-before-record", "acquisition-unrecordable", label)


def _read_child_frame(output_descriptor, error_descriptor, cutoff):
    data = bytearray()
    expected = None
    calls = 0
    while calls < MAX_PIPE_CALLS and time.monotonic() < cutoff:
        try:
            ready, _, _ = select.select(
                (output_descriptor, error_descriptor),
                (),
                (),
                min(0.05, max(0.0, cutoff - time.monotonic())),
            )
        except InterruptedError:
            calls += 1
            continue
        except BaseException as error:
            del error
            _fail("acquisition-before-record", "acquisition-unrecordable", "child-output")
        calls += 1
        for descriptor in ready:
            try:
                chunk = os.read(descriptor, MAX_READ_REQUEST)
            except BlockingIOError:
                continue
            except BaseException as error:
                del error
                _fail("acquisition-before-record", "acquisition-unrecordable", "child-output")
            if descriptor == error_descriptor or not chunk:
                _fail("acquisition-before-record", "acquisition-unrecordable", "child-output")
            data.extend(chunk)
            if len(data) > 9 + MAX_CHILD_RESULT_BYTES:
                _fail("acquisition-before-record", "acquisition-unrecordable", "child-output")
            if expected is None and len(data) >= 9:
                if data[:1] not in (b"R", b"E"):
                    _fail("acquisition-before-record", "acquisition-unrecordable", "child-output")
                size = struct.unpack(">Q", data[1:9])[0]
                if size == 0 or size > MAX_CHILD_RESULT_BYTES:
                    _fail("acquisition-before-record", "acquisition-unrecordable", "child-output")
                expected = 9 + size
            if expected is not None:
                if len(data) > expected:
                    _fail("acquisition-before-record", "acquisition-unrecordable", "child-output")
                if len(data) == expected:
                    return bytes(data)
    _fail("acquisition-before-record", "acquisition-unrecordable", "child-output")


def _drain(descriptors, cutoff):
    buffers = {item: bytearray() for item in descriptors}
    eof = set()
    calls = 0
    while len(eof) != len(descriptors) and calls < MAX_PIPE_CALLS and time.monotonic() < cutoff:
        try:
            ready, _, _ = select.select(tuple(set(descriptors) - eof), (), (), min(0.05, max(0.0, cutoff - time.monotonic())))
        except InterruptedError:
            calls += 1
            continue
        except BaseException:
            return ({key: bytes(value) for key, value in buffers.items()}, frozenset(eof), False)
        calls += 1
        for descriptor in ready:
            try:
                chunk = os.read(descriptor, MAX_READ_REQUEST)
            except BlockingIOError:
                continue
            except BaseException:
                return ({key: bytes(value) for key, value in buffers.items()}, frozenset(eof), False)
            if not chunk:
                eof.add(descriptor)
            else:
                buffers[descriptor].extend(chunk)
                if len(buffers[descriptor]) > MAX_OUTPUT_BYTES:
                    return ({key: bytes(value) for key, value in buffers.items()}, frozenset(eof), False)
    complete = len(eof) == len(descriptors)
    return ({key: bytes(value) for key, value in buffers.items()}, frozenset(eof), complete)


class ProcessCapsule:
    def __init__(self, run_state):
        self.run_state = run_state
        self.reaper = "absent"
        self.anchor = "unanchored"
        self.pid_signal_latch = "unavailable"
        self.group_term_latch = "unavailable"
        self.group_kill_latch = "unavailable"
        self.signal_cleanup = "unattempted"
        self.release = "withheld"
        self.pid = None
        self.pgid = None
        self.wait_calls = 0
        self.term_calls = 0
        self.kill_calls = 0
        self.probe_calls = 0
        self.pipe_eof = False
        self.readers = ()

    def summary(self):
        return tuple(
            zip(
                PROCESS_KEYS,
                (
                    self.reaper,
                    self.anchor,
                    self.pid_signal_latch,
                    self.group_term_latch,
                    self.group_kill_latch,
                    self.signal_cleanup,
                    self.wait_calls,
                    self.term_calls,
                    self.kill_calls,
                    self.probe_calls,
                ),
            )
        )


def _child_pre_anchor(ends, interpreter, child_directory):
    ready_read, ready_write, release_read, release_write, data_read, data_write, output_read, output_write, error_read, error_write = ends
    try:
        for descriptor in (ready_read, release_write, data_write, output_read, error_read):
            os.close(descriptor)
        os.setsid()
        pid = os.getpid()
        frame = struct.pack(">cQQQ", b"A", pid, os.getpgrp(), os.getsid(0))
        offset = 0
        while offset < len(frame):
            written = os.write(ready_write, frame[offset:])
            if written <= 0:
                os._exit(123)
            offset += written
        if os.read(release_read, 1) != b"G" or os.read(release_read, 1):
            os._exit(124)
        os.close(release_read)
        consumed = struct.pack(">cQ", b"C", pid)
        offset = 0
        while offset < len(consumed):
            written = os.write(ready_write, consumed[offset:])
            if written <= 0:
                os._exit(126)
            offset += written
        os.close(ready_write)
        os.dup2(data_read, 0)
        os.dup2(output_write, 1)
        os.dup2(error_write, 2)
        os.chdir(child_directory)
        soft, _ = resource.getrlimit(resource.RLIMIT_NOFILE)
        if soft == resource.RLIM_INFINITY or soft > MAX_FD_CEILING:
            soft = MAX_FD_CEILING
        os.closerange(3, int(soft))
        os.execve(interpreter, [interpreter, "-I", "-S", "-c", CHILD_DRIVER], {})
    except BaseException:
        os._exit(125)


def _reap_exact(capsule, cutoff):
    if capsule.reaper != "exact_pid_owned_unreaped" or capsule.pid is None:
        return
    while capsule.wait_calls < MAX_WAIT_CALLS and time.monotonic() < cutoff:
        try:
            found, _ = os.waitpid(capsule.pid, os.WNOHANG)
        except ChildProcessError:
            capsule.reaper = "ownership_unknown"
            capsule.pid_signal_latch = "closed"
            capsule.group_term_latch = "closed"
            capsule.group_kill_latch = "closed"
            capsule.run_state.cleanup_gate("exact-reap-ownership-unknown")
            return
        except BaseException:
            capsule.reaper = "ownership_unknown"
            capsule.pid_signal_latch = "closed"
            capsule.group_term_latch = "closed"
            capsule.group_kill_latch = "closed"
            capsule.run_state.cleanup_gate("exact-reap-error")
            return
        capsule.wait_calls += 1
        if found == capsule.pid:
            capsule.reaper = "reaped"
            capsule.pid_signal_latch = "closed"
            capsule.group_term_latch = "closed"
            capsule.group_kill_latch = "closed"
            return
        if found != 0:
            capsule.reaper = "ownership_unknown"
            capsule.pid_signal_latch = "closed"
            capsule.group_term_latch = "closed"
            capsule.group_kill_latch = "closed"
            capsule.run_state.cleanup_gate("exact-reap-foreign")
            return
        select.select((), (), (), 0.005)
    capsule.run_state.cleanup_gate("exact-reap-deadline")


def _post_reap_probe(capsule):
    if capsule.pgid is None or capsule.reaper != "reaped" or capsule.probe_calls != 0:
        capsule.run_state.cleanup_gate("post-reap-probe-state")
        return
    capsule.probe_calls = 1
    try:
        os.killpg(capsule.pgid, 0)
    except ProcessLookupError:
        if capsule.signal_cleanup in ("term_anchor_contradiction", "kill_anchor_contradiction"):
            capsule.anchor = "post_reap_absent_with_signal_contradiction"
        elif capsule.signal_cleanup == "clean":
            capsule.anchor = "post_reap_absent"
        else:
            capsule.anchor = "post_reap_residue"
            capsule.run_state.cleanup_gate("post-reap-signal-state")
    except BaseException:
        capsule.anchor = "post_reap_residue"
        capsule.run_state.cleanup_gate("post-reap-probe-uncertain")
    else:
        capsule.anchor = "post_reap_residue"
        capsule.run_state.cleanup_gate("post-reap-group-present")


def _cleanup_process(capsule, ledger, cutoffs):
    limits = dict(cutoffs)
    if capsule.reaper != "exact_pid_owned_unreaped":
        return
    if capsule.anchor == "unanchored":
        if capsule.pid_signal_latch == "open" and capsule.pid is not None:
            capsule.pid_signal_latch = "closed"
            try:
                os.kill(capsule.pid, signal.SIGKILL)
            except ProcessLookupError:
                capsule.run_state.cleanup_gate("unanchored-pid-contradiction")
            except BaseException:
                capsule.run_state.cleanup_gate("unanchored-pid-signal-error")
        _reap_exact(capsule, limits["reap"])
        return
    if capsule.anchor != "group_anchored" or capsule.pgid is None:
        _reap_exact(capsule, limits["reap"])
        return
    if capsule.group_term_latch != "open":
        capsule.run_state.cleanup_gate("group-term-latch")
    else:
        capsule.group_term_latch = "closed"
        capsule.term_calls += 1
        if time.monotonic() >= limits["term"]:
            capsule.anchor = "group_identity_uncertain"
            capsule.group_kill_latch = "closed"
            capsule.signal_cleanup = "term_anchor_contradiction"
            capsule.run_state.cleanup_gate("group-term-anchor-contradiction")
        else:
            try:
                os.killpg(capsule.pgid, signal.SIGTERM)
            except BaseException:
                capsule.anchor = "group_identity_uncertain"
                capsule.group_kill_latch = "closed"
                capsule.signal_cleanup = "term_anchor_contradiction"
                capsule.run_state.cleanup_gate("group-term-anchor-contradiction")
            else:
                capsule.signal_cleanup = "term_succeeded_kill_required"
    if capsule.signal_cleanup == "term_succeeded_kill_required":
        if capsule.group_kill_latch != "open" or capsule.reaper != "exact_pid_owned_unreaped":
            capsule.run_state.cleanup_gate("mandatory-kill-state")
        elif time.monotonic() >= limits["kill"]:
            capsule.group_kill_latch = "closed"
            capsule.anchor = "group_identity_uncertain"
            capsule.signal_cleanup = "kill_anchor_contradiction"
            capsule.run_state.cleanup_gate("group-kill-anchor-contradiction")
        else:
            capsule.group_kill_latch = "closed"
            capsule.kill_calls += 1
            try:
                os.killpg(capsule.pgid, signal.SIGKILL)
            except BaseException:
                capsule.anchor = "group_identity_uncertain"
                capsule.signal_cleanup = "kill_anchor_contradiction"
                capsule.run_state.cleanup_gate("group-kill-anchor-contradiction")
            else:
                capsule.signal_cleanup = "clean"
    readers = tuple(item for item in capsule.readers if item is not None and item in ledger.by_number)
    if readers:
        residue, eof, clean_drain = _drain(readers, limits["reap"])
        capsule.pipe_eof = clean_drain and eof == frozenset(readers)
        if any(residue.values()):
            capsule.run_state.cleanup_gate("post-result-output")
        if not capsule.pipe_eof:
            capsule.run_state.cleanup_gate("post-signal-drain")
    _reap_exact(capsule, limits["reap"])
    if capsule.reaper == "reaped":
        _post_reap_probe(capsule)


def _parse_child_result(data):
    if len(data) < 9 or len(data) > MAX_OUTPUT_BYTES:
        _fail("acquisition-before-record", "acquisition-unrecordable", "child-output")
    kind = data[:1]
    size = struct.unpack(">Q", data[1:9])[0]
    if kind not in (b"R", b"E") or size != len(data) - 9:
        _fail("acquisition-before-record", "acquisition-unrecordable", "child-output")
    if kind == b"E" or data[9:] not in ACCEPTED_CHILD_RESULTS:
        _fail("acquisition-before-record", "acquisition-unrecordable", "child-rejected")
    return data[9:]


def _supervise_child(context, material, ledger, cutoffs, capsule, child_directory):
    pairs = (
        _pipe(ledger, "ready-read", "ready-write"),
        _pipe(ledger, "release-read", "release-write"),
        _pipe(ledger, "data-read", "data-write"),
        _pipe(ledger, "output-read", "output-write"),
        _pipe(ledger, "error-read", "error-write"),
    )
    ends = tuple(item for pair in pairs for item in pair)
    try:
        pid = os.fork()
    except BaseException as error:
        del error
        _fail("acquisition-before-record", "acquisition-unrecordable", "child-create")
    if pid == 0:
        _child_pre_anchor(ends, dict(context["interpreter"])["path"], child_directory)

    # These assignments are the first parent operations after fork and intentionally call nothing.
    capsule.pid = pid
    capsule.reaper = "exact_pid_owned_unreaped"
    capsule.anchor = "unanchored"
    capsule.pid_signal_latch = "open"
    capsule.group_term_latch = "unavailable"
    capsule.group_kill_latch = "unavailable"
    capsule.release = "withheld"

    ready_read, ready_write = pairs[0]
    release_read, release_write = pairs[1]
    data_read, data_write = pairs[2]
    output_read, output_write = pairs[3]
    error_read, error_write = pairs[4]
    capsule.readers = (output_read, error_read)
    for descriptor in (ready_write, release_read, data_read, output_write, error_write):
        if not ledger.close(descriptor):
            _fail("cleanup-or-signal-restoration", "cleanup-error", "parent-pipe-close")
    for descriptor in (ready_read, release_write, data_write, output_read, error_read):
        _set_nonblocking(descriptor)
    ready = _read_fixed(ready_read, struct.calcsize(">cQQQ"), dict(cutoffs)["work"])
    kind, ready_pid, ready_pgid, ready_sid = struct.unpack(">cQQQ", ready)
    if kind != b"A" or ready_pid != pid or ready_pgid != pid or ready_sid != pid:
        _fail("acquisition-before-record", "acquisition-unrecordable", "child-readiness")
    try:
        if os.getpgid(pid) != pid or os.getsid(pid) != pid:
            _fail("acquisition-before-record", "acquisition-unrecordable", "child-anchor")
    except R26Failure:
        raise
    except BaseException as error:
        del error
        _fail("acquisition-before-record", "acquisition-unrecordable", "child-anchor")
    capsule.pgid = pid
    capsule.anchor = "group_anchored"
    capsule.pid_signal_latch = "closed"
    capsule.group_term_latch = "open"
    capsule.group_kill_latch = "open"
    _write_all(release_write, b"G", dict(cutoffs)["work"])
    capsule.release = "delivered"
    if not ledger.close(release_write):
        _fail("cleanup-or-signal-restoration", "cleanup-error", "release-close")
    consumed = _read_fixed(ready_read, struct.calcsize(">cQ"), dict(cutoffs)["work"])
    consumed_kind, consumed_pid = struct.unpack(">cQ", consumed)
    if consumed_kind != b"C" or consumed_pid != pid:
        _fail("acquisition-before-record", "acquisition-unrecordable", "release-consumption")
    _expect_eof(ready_read, dict(cutoffs)["work"], "release-consumption")
    if not ledger.close(ready_read):
        _fail("cleanup-or-signal-restoration", "cleanup-error", "readiness-close")
    capsule.release = "consumed"
    _write_all(data_write, _frame(b"B", _bundle(context, material)), dict(cutoffs)["work"])
    if not ledger.close(data_write):
        _fail("cleanup-or-signal-restoration", "cleanup-error", "data-close")
    frame = _read_child_frame(output_read, error_read, dict(cutoffs)["work"])
    return _parse_child_result(frame)


def _remove_empty_directory(path, run_state):
    if path is None:
        return True
    try:
        if os.listdir(path):
            run_state.cleanup_gate("child-temp-residue")
            return False
        os.rmdir(path)
        return True
    except BaseException:
        run_state.cleanup_gate("child-temp-cleanup")
        return False


def _result(run_state, ledger, capsule, temp_absent, publication_absent, child_result):
    generations, descriptor_residue, close_unknown = ledger.summary()
    process = capsule.summary()
    process_clean = (
        capsule.reaper in ("absent", "reaped")
        and (capsule.reaper == "absent" or capsule.anchor == "post_reap_absent")
        and (capsule.reaper == "absent" or capsule.signal_cleanup == "clean")
        and capsule.pid_signal_latch in ("unavailable", "closed")
        and capsule.group_term_latch in ("unavailable", "closed")
        and capsule.group_kill_latch in ("unavailable", "closed")
    )
    clean = (
        run_state.primary is None
        and not run_state.cleanup
        and descriptor_residue == 0
        and not close_unknown
        and process_clean
        and temp_absent
        and publication_absent
        and child_result in ACCEPTED_CHILD_RESULTS
        and capsule.pipe_eof
    )
    if clean:
        kind = "success"
        primary_gate = region = code = None
        exit_code = 0
    else:
        kind = "failure"
        exit_code = 2
        if run_state.primary is None:
            primary_gate = None
            region, code = "cleanup-or-signal-restoration", "cleanup-error"
        else:
            region, code, _ = run_state.primary
            primary_gate = None if code == "cleanup-error" else code
    if primary_gate is not None and primary_gate not in FAILURE_CODES:
        kind, primary_gate, region, code, exit_code = "failure", "unknown", "unknown", "unknown", 2
    values = (
        RESULT_VERSION,
        kind,
        primary_gate,
        region,
        code,
        tuple(run_state.cleanup),
        generations,
        descriptor_residue,
        close_unknown,
        process,
        capsule.release,
        capsule.pipe_eof,
        temp_absent,
        publication_absent,
        child_result,
        exit_code,
    )
    return tuple(zip(RESULT_KEYS, values))


def r26_entry(context_value, cutoffs_value, preflight_value):
    """Run one bounded entry and return only closed, sanitized built-in data."""

    run_state = RunState()
    ledger = DescriptorLedger(run_state)
    capsule = ProcessCapsule(run_state)
    cutoffs = None
    child_directory = None
    child_result = None
    temp_absent = True
    publication_absent = False
    try:
        cutoffs = _cutoffs(cutoffs_value)
        context = _context(context_value)
        preflight = _preflight(preflight_value)
        _deadline(cutoffs, "work", "preflight", "preflight-error", "entry-deadline")
        _reprove_supervisor(preflight)
        material = _authenticate_material(context, ledger, cutoffs)
        publication_absent = material["publication_absent"]
        _reprove_supervisor(preflight)
        if not _publication_capability():
            _fail(
                "record-construction-publication-rollback",
                "publication-or-rollback-error",
                "publication-capability-unavailable",
            )
        child_directory = tempfile.mkdtemp(prefix="veronica-r26-child-")
        temp_absent = False
        child_result = _supervise_child(
            context, material, ledger, cutoffs, capsule, child_directory
        )
    except R26Failure as failure:
        run_state.set_primary(failure)
    except BaseException as error:
        del error
        run_state.set_primary(R26Failure("unknown", "unknown", "unexpected"))
    finally:
        try:
            if cutoffs is not None:
                _cleanup_process(capsule, ledger, cutoffs)
            elif capsule.reaper != "absent":
                run_state.cleanup_gate("missing-cleanup-cutoffs")
        except BaseException as error:
            del error
            run_state.cleanup_gate("process-cleanup-unexpected")
        try:
            for descriptor in capsule.readers:
                if descriptor in ledger.by_number:
                    ledger.close(descriptor)
        except BaseException as error:
            del error
            run_state.cleanup_gate("reader-cleanup-unexpected")
        try:
            ledger.cleanup()
        except BaseException as error:
            del error
            run_state.cleanup_gate("descriptor-cleanup-unexpected")
        temp_absent = _remove_empty_directory(child_directory, run_state)
    if capsule.reaper == "reaped" and capsule.release == "consumed":
        capsule.release = "closed"
    return _result(
        run_state,
        ledger,
        capsule,
        temp_absent,
        publication_absent,
        child_result,
    )
