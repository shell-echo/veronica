"""r18 externally authenticated no-record launcher boundary.

The dedicated supervisor compiles these retained bytes and calls ``r18_entry``.  This
module contains no source, bootstrap, manifest, r24, candidate, or self-Digest authority.
It is reviewed-code lifecycle isolation, not a hostile-code sandbox.
"""

import argparse
import base64
import builtins
import errno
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


RESULT_VERSION = "veronica-r18-result-v1"
CONTEXT_VERSION = "veronica-r18-launch-context-v1"
PREFLIGHT_VERSION = "veronica-r18-exclusive-reaper-preflight-v1"
MANIFEST_VERSION = 1
CHILD_PROTOCOL = "veronica-r18-child-bundle-v1"
CHILD_ENTRY = "bootstrap_main"
R24_VERIFY_ROLE = "r24_verifier"
R24_RECORD_ROLE = "r24_acceptance_record"
R24_PACKAGE_PREFIX = (
    "spec",
    "blueprint",
    "revisions",
    "veronica-blueprint-kernel-v1-revision-0024",
)
CANDIDATE_PREFIX = ("feasibility", "tf00", "f3b2_transfer_diagnostic_norecord_r9")
BOOTSTRAP_PATH = ("feasibility", "tf00", "f3b2_transfer_diagnostic_norecord_r9_bootstrap.py")
MANIFEST_PATH = ("feasibility", "tf00", "f3b2_transfer_diagnostic_norecord_r9.manifest.json")
MARKER_NAME = "NO_RECORD_TERMINAL_REASON.json"
LEGACY_NAME = "TRANSFER_FAILURE_RECORD.json"

OUTER_KEYS = ("schema_version", "interpreter_tuple", "source_binding", "launch_context")
INTERPRETER_TUPLE_KEYS = (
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
SOURCE_BINDING_KEYS = ("path", "size", "sha256")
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
CUTOFF_KEYS = ("start", "source", "gate", "sentinel", "work", "term", "kill", "reap", "final")
PREFLIGHT_KEYS = (
    "version",
    "python_thread",
    "native_thread",
    "sentinel_wait_calls",
    "source_read_calls",
    "sigchld_default",
    "sigchld_blocked",
)
REVIEW_GATES = (
    ("project_control", "0/0/0"),
    ("previous_candidate", "0/0/0"),
    ("dispatch", "0/0/0"),
    ("technical_candidate", "0/0/0"),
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
MAX_REAP_CALLS = 4096
MAX_FD_CEILING = 1048576


class R18Error(Exception):
    """Closed internal gate; caught details are never retained."""

    def __init__(self, code):
        Exception.__init__(self, code)
        self.code = code


def _fail(code):
    raise R18Error(code) from None


def _safe_code(value):
    if type(value) is not str or not value or len(value) > 64:
        return "launcher-error"
    if any(character not in "abcdefghijklmnopqrstuvwxyz0123456789-" for character in value):
        return "launcher-error"
    return value


def _pairs(value, keys, label):
    if type(value) is not tuple or len(value) != len(keys):
        _fail(label)
    names = []
    result = {}
    for pair in value:
        if type(pair) is not tuple or len(pair) != 2 or type(pair[0]) is not str:
            _fail(label)
        name, item = pair
        if name in result:
            _fail(label)
        names.append(name)
        result[name] = item
    if tuple(names) != keys:
        _fail(label)
    return result


def _text(value, label, maximum=4096):
    if type(value) is not str or not value or "\x00" in value:
        _fail(label)
    try:
        encoded = value.encode("ascii")
    except BaseException as caught:
        del caught
        _fail(label)
    if len(encoded) > maximum:
        _fail(label)
    return value


def _digest(value, label):
    value = _text(value, label, 71)
    if len(value) != 71 or not value.startswith("sha256:"):
        _fail(label)
    if any(character not in "0123456789abcdef" for character in value[7:]):
        _fail(label)
    return value


def _uint(value, label, maximum=(1 << 63) - 1):
    if type(value) is not int or value < 0 or value > maximum:
        _fail(label)
    return value


def _identity(value, label):
    value = _text(value, label, 200)
    allowed = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._:-"
    if value[0] not in allowed[:62] or any(character not in allowed for character in value):
        _fail(label)
    return value


def _parts(value, label):
    if type(value) is not tuple or not value or len(value) > MAX_PATH_COMPONENTS:
        _fail(label)
    result = []
    for part in value:
        part = _text(part, label, MAX_COMPONENT_BYTES)
        if part in (".", "..") or "/" in part or "\\" in part:
            _fail(label)
        result.append(part)
    return tuple(result)


def _absolute_parts(value, label):
    value = _text(value, label, MAX_ROOT_BYTES)
    if not value.startswith("/") or value == "/" or "//" in value or "\\" in value:
        _fail(label)
    parts = _parts(tuple(value[1:].split("/")), label)
    if "/" + "/".join(parts) != value:
        _fail(label)
    return parts


def _binding(value, label):
    table = _pairs(value, BINDING_KEYS, label)
    role = _text(table["role"], label + "-role", MAX_ROLE_BYTES)
    path = _parts(table["path"], label + "-path")
    media = _text(table["media_kind"], label + "-media", 16)
    if media not in ALL_MEDIA:
        _fail(label + "-media")
    return (role, path, media, _digest(table["sha256"], label + "-digest"))


def _schedule(value, label, exact_length=None):
    if type(value) is not tuple or not value or len(value) > MAX_BINDINGS:
        _fail(label)
    if exact_length is not None and len(value) != exact_length:
        _fail(label)
    result = []
    roles = set()
    paths = set()
    for item in value:
        binding = _binding(item, label)
        if binding[0] in roles or binding[1] in paths:
            _fail(label + "-duplicate")
        roles.add(binding[0])
        paths.add(binding[1])
        result.append(binding)
    return tuple(result)


def _interpreter_tuple(value):
    table = _pairs(value, INTERPRETER_TUPLE_KEYS, "interpreter-tuple")
    path = _text(table["path"], "interpreter-path", MAX_ROOT_BYTES)
    _absolute_parts(path, "interpreter-path")
    version = table["version"]
    if type(version) is not tuple or len(version) != 3:
        _fail("interpreter-version")
    version = tuple(_uint(item, "interpreter-version", 999) for item in version)
    result = (
        ("path", path),
        ("device", _uint(table["device"], "interpreter-device")),
        ("inode", _uint(table["inode"], "interpreter-inode")),
        ("mode", _uint(table["mode"], "interpreter-mode", 0o177777)),
        ("owner", _uint(table["owner"], "interpreter-owner", (1 << 31) - 1)),
        ("size", _uint(table["size"], "interpreter-size", 64 * 1024 * 1024)),
        ("sha256", _digest(table["sha256"], "interpreter-digest")),
        ("implementation", _text(table["implementation"], "interpreter-implementation", 32)),
        ("version", version),
    )
    values = dict(result)
    if values["size"] == 0 or values["owner"] != 0 or values["mode"] & 0o022:
        _fail("interpreter-protection")
    if not values["mode"] & 0o111:
        _fail("interpreter-executable")
    return result


def _source_binding(value):
    table = _pairs(value, SOURCE_BINDING_KEYS, "source-binding")
    path = _parts(table["path"], "source-path")
    expected_path = (
        "feasibility",
        "tf00",
        "f3b2_transfer_diagnostic_norecord_r18_launcher.py",
    )
    if path != expected_path:
        _fail("source-path")
    size = _uint(table["size"], "source-size", 262144)
    if size == 0:
        _fail("source-size")
    return (("path", path), ("size", size), ("sha256", _digest(table["sha256"], "source-digest")))


def _r24_tuple(value):
    table = _pairs(value, R24_KEYS, "r24-tuple")
    adrs = table["adrs"]
    if type(adrs) is not tuple or not adrs or len(adrs) > 128:
        _fail("r24-adrs")
    parsed_adrs = []
    seen = set()
    for pair in adrs:
        if type(pair) is not tuple or len(pair) != 2:
            _fail("r24-adrs")
        identity = _identity(pair[0], "r24-adr-identity")
        digest = _digest(pair[1], "r24-adr-digest")
        if identity in seen:
            _fail("r24-adrs-duplicate")
        seen.add(identity)
        parsed_adrs.append((identity, digest))
    return (
        _identity(table["revision_id"], "r24-revision"),
        _digest(table["blueprint_digest"], "r24-blueprint-digest"),
        _identity(table["authority"], "r24-authority"),
        _identity(table["record_id"], "r24-record"),
        _digest(table["record_digest"], "r24-record-digest"),
        tuple(parsed_adrs),
    )


def _validate_cutoffs(value):
    table = _pairs(value, CUTOFF_KEYS, "cutoffs")
    values = []
    for key in CUTOFF_KEYS:
        item = table[key]
        if type(item) is not float or not math.isfinite(item):
            _fail("cutoffs")
        values.append(item)
    if any(later <= earlier for earlier, later in zip(values, values[1:])):
        _fail("cutoffs")
    if time.monotonic() < table["start"] or time.monotonic() >= table["work"]:
        _fail("cutoffs")
    return tuple((key, table[key]) for key in CUTOFF_KEYS)


def _validate_preflight(value):
    table = _pairs(value, PREFLIGHT_KEYS, "preflight")
    if table["version"] != PREFLIGHT_VERSION:
        _fail("preflight-version")
    for key in ("python_thread", "native_thread", "sentinel_wait_calls", "source_read_calls"):
        item = table[key]
        if type(item) is not int or item <= 0 or item.bit_length() > 63:
            _fail("preflight-value")
    if table["sigchld_default"] is not True or table["sigchld_blocked"] is not True:
        _fail("preflight-sigchld")
    return tuple((key, table[key]) for key in PREFLIGHT_KEYS)


def _validate_context(value):
    outer = _pairs(value, OUTER_KEYS, "outer-context")
    if outer["schema_version"] != CONTEXT_VERSION:
        _fail("outer-version")
    interpreter = _interpreter_tuple(outer["interpreter_tuple"])
    source = _source_binding(outer["source_binding"])
    launch = _pairs(outer["launch_context"], LAUNCH_KEYS, "launch-context")
    if launch["schema_version"] != CONTEXT_VERSION:
        _fail("launch-version")
    if launch["review_gates"] != REVIEW_GATES:
        _fail("review-gates")
    if type(launch["owner_authorization"]) is not bool or launch["owner_authorization"] is not True:
        _fail("owner-authorization")
    root = launch["repository_root"]
    _absolute_parts(root, "repository-root")
    bootstrap = _binding(launch["bootstrap_binding"], "bootstrap-binding")
    manifest = _binding(launch["manifest_binding"], "manifest-binding")
    if bootstrap[:3] != ("bootstrap", BOOTSTRAP_PATH, "python"):
        _fail("bootstrap-binding")
    if manifest[:3] != ("manifest", MANIFEST_PATH, "json"):
        _fail("manifest-binding")
    candidate = _schedule(launch["candidate_schedule"], "candidate-schedule", exact_length=7)
    for actual, expected in zip(candidate, CANDIDATE_LAYOUT):
        expected_role, suffix, media = expected
        if actual[:3] != (expected_role, CANDIDATE_PREFIX + suffix, media):
            _fail("candidate-layout")
    material = _schedule(launch["material_schedule"], "material-schedule")
    material_roles = frozenset(binding[0] for binding in material)
    if not REQUIRED_MATERIAL_ROLES.issubset(material_roles):
        _fail("material-completeness")
    all_roles = {bootstrap[0], manifest[0]}
    all_paths = {bootstrap[1], manifest[1]}
    for binding in candidate + material:
        if binding[0] in all_roles or binding[1] in all_paths:
            _fail("schedule-collision")
        all_roles.add(binding[0])
        all_paths.add(binding[1])
    r24 = _r24_tuple(launch["accepted_r24_tuple"])
    by_role = {binding[0]: binding for binding in material}
    if by_role[R24_VERIFY_ROLE][2] != "python" or by_role[R24_RECORD_ROLE][2] not in DATA_MEDIA:
        _fail("r24-material")
    if by_role[R24_VERIFY_ROLE][1] != R24_PACKAGE_PREFIX + ("verify_revision.py",):
        _fail("r24-verifier-path")
    if by_role[R24_RECORD_ROLE][1] != R24_PACKAGE_PREFIX + ("ACCEPTANCE_RECORD",):
        _fail("r24-record-path")
    return {
        "root": root,
        "bootstrap": bootstrap,
        "manifest": manifest,
        "candidate": candidate,
        "material": material,
        "r24": r24,
        "interpreter": interpreter,
        "source": source,
    }


def _deadline(cutoffs, key, code):
    table = dict(cutoffs)
    try:
        current = time.monotonic()
    except BaseException as caught:
        del caught
        _fail("clock")
    if not math.isfinite(current) or current >= table[key]:
        _fail(code)
    return current


class _Ledger:
    """Generation-bearing ownership ledger with no close retry after uncertainty."""

    def __init__(self):
        self.next_generation = 1
        self.owned = {}
        self.entries = []
        self.close_unknown = False

    def acquire(self, descriptor, kind):
        if self.close_unknown or type(descriptor) is not int or descriptor < 0 or descriptor in self.owned:
            _fail("descriptor-acquire")
        generation = self.next_generation
        self.next_generation += 1
        self.owned[descriptor] = generation
        self.entries.append([generation, descriptor, kind, "open"])
        return descriptor

    def close(self, descriptor):
        generation = self.owned.get(descriptor)
        if generation is None:
            _fail("descriptor-close-state")
        entry = next(item for item in self.entries if item[0] == generation)
        try:
            os.close(descriptor)
        except BaseException as caught:
            del caught
            entry[3] = "close-unknown"
            self.close_unknown = True
            self.owned.pop(descriptor, None)
            _fail("descriptor-close-unknown")
        entry[3] = "closed"
        self.owned.pop(descriptor, None)

    def cleanup(self):
        for descriptor in tuple(reversed(tuple(self.owned))):
            try:
                self.close(descriptor)
            except R18Error:
                continue

    def summary(self):
        states = tuple((item[0], item[2], item[3]) for item in self.entries)
        return (states, len(self.owned), self.close_unknown)


def _directory_flags():
    if not hasattr(os, "O_DIRECTORY") or not hasattr(os, "O_NOFOLLOW"):
        _fail("directory-flags")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    return flags


def _file_flags():
    if not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_NONBLOCK"):
        _fail("file-flags")
    flags = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    return flags


def _open_root(path, ledger):
    parts = _absolute_parts(path, "repository-root")
    current = ledger.acquire(os.open("/", _directory_flags()), "root-component")
    for part in parts:
        opened = ledger.acquire(os.open(part, _directory_flags(), dir_fd=current), "root-component")
        info = os.fstat(opened)
        if not stat.S_ISDIR(info.st_mode):
            _fail("repository-root-type")
        ledger.close(current)
        current = opened
    return current, (info.st_dev, info.st_ino, info.st_mode, info.st_nlink)


def _open_directory(root_fd, parts, ledger, retain_intermediates=False):
    parts = _parts(parts, "directory-path")
    current = root_fd
    owned = []
    for part in parts:
        opened = ledger.acquire(os.open(part, _directory_flags(), dir_fd=current), "directory")
        info = os.fstat(opened)
        if not stat.S_ISDIR(info.st_mode):
            _fail("directory-type")
        owned.append(opened)
        if current != root_fd and not retain_intermediates:
            previous = owned[-2]
            ledger.close(previous)
            owned.remove(previous)
        current = opened
    return current, tuple(owned)


def _read_binding(root_fd, binding, ledger, cutoffs, limit=MAX_FILE_BYTES):
    role, parts, _, expected_digest = binding
    current = root_fd
    directories = []
    descriptor = -1
    try:
        for part in parts[:-1]:
            opened = ledger.acquire(os.open(part, _directory_flags(), dir_fd=current), "member-directory")
            directories.append(opened)
            current = opened
        descriptor = ledger.acquire(os.open(parts[-1], _file_flags(), dir_fd=current), "member-file")
        before = os.fstat(descriptor)
        if (
            not stat.S_ISREG(before.st_mode)
            or before.st_nlink != 1
            or before.st_size <= 0
            or before.st_size > limit
        ):
            _fail("member-identity")
        remaining = before.st_size
        chunks = []
        calls = 0
        while remaining:
            _deadline(cutoffs, "work", "member-deadline")
            if calls >= MAX_FILE_READS:
                _fail("member-read-budget")
            request = min(remaining, MAX_READ_REQUEST)
            try:
                chunk = os.read(descriptor, request)
            except InterruptedError:
                calls += 1
                continue
            except BlockingIOError as caught:
                del caught
                _fail("member-blocking")
            except BaseException as caught:
                del caught
                _fail("member-read")
            calls += 1
            if not chunk or len(chunk) > request:
                _fail("member-short")
            chunks.append(chunk)
            remaining -= len(chunk)
        try:
            extra = os.read(descriptor, 1)
        except BaseException as caught:
            del caught
            _fail("member-eof")
        if extra:
            _fail("member-growth")
        after = os.fstat(descriptor)
        identity_before = (
            before.st_dev,
            before.st_ino,
            before.st_mode,
            before.st_uid,
            before.st_size,
            before.st_nlink,
        )
        identity_after = (
            after.st_dev,
            after.st_ino,
            after.st_mode,
            after.st_uid,
            after.st_size,
            after.st_nlink,
        )
        if identity_before != identity_after:
            _fail("member-drift")
        data = b"".join(chunks)
        if len(data) != before.st_size:
            _fail("member-size")
        if "sha256:" + hashlib.sha256(data).hexdigest() != expected_digest:
            _fail("member-digest")
        return data, calls, identity_before
    finally:
        if descriptor >= 0 and descriptor in ledger.owned:
            ledger.close(descriptor)
        for opened in reversed(directories):
            if opened in ledger.owned:
                ledger.close(opened)


def _strict_manifest(data):
    if not data or len(data) > MAX_MANIFEST_BYTES or data.startswith(b"\xef\xbb\xbf"):
        _fail("manifest-format")
    if b"\r" in data or not data.endswith(b"\n"):
        _fail("manifest-format")

    def pairs_hook(pairs):
        result = {}
        for key, value in pairs:
            if type(key) is not str or key in result:
                _fail("manifest-duplicate")
            result[key] = value
        return result

    try:
        document = json.loads(data.decode("utf-8", "strict"), object_pairs_hook=pairs_hook)
    except R18Error:
        raise
    except BaseException as caught:
        del caught
        _fail("manifest-parse")
    if type(document) is not dict or tuple(document.keys()) != ("schema_version", "candidate_namespace", "files"):
        _fail("manifest-schema")
    if document["schema_version"] != MANIFEST_VERSION:
        _fail("manifest-version")
    if document["candidate_namespace"] != "/".join(CANDIDATE_PREFIX):
        _fail("manifest-namespace")
    files = document["files"]
    if type(files) is not list or len(files) != 7:
        _fail("manifest-cardinality")
    result = []
    roles = set()
    paths = set()
    for item in files:
        if type(item) is not dict or tuple(item.keys()) != BINDING_KEYS:
            _fail("manifest-member-schema")
        frozen = tuple((key, tuple(item[key]) if key == "path" and type(item[key]) is list else item[key]) for key in BINDING_KEYS)
        binding = _binding(frozen, "manifest-member")
        if binding[0] in roles or binding[1] in paths:
            _fail("manifest-member-duplicate")
        roles.add(binding[0])
        paths.add(binding[1])
        result.append(binding)
    return tuple(result)


def _inventory(root_fd, ledger):
    candidate_fd, candidate_owned = _open_directory(root_fd, CANDIDATE_PREFIX, ledger)
    tests_fd = -1
    try:
        try:
            with os.scandir(candidate_fd) as iterator:
                root_entries = []
                for entry in iterator:
                    if len(root_entries) >= MAX_DIRECTORY_ENTRIES:
                        _fail("candidate-inventory-bound")
                    info = entry.stat(follow_symlinks=False)
                    root_entries.append((entry.name, info.st_mode, info.st_nlink, entry.is_symlink()))
        except R18Error:
            raise
        except BaseException as caught:
            del caught
            _fail("candidate-inventory")
        expected_root = {
            "README.md",
            "TERMINAL_REASON_CONTRACT.md",
            "NO_RECORD_DIAGNOSTIC_LOCK.md",
            "execute_no_record_diagnostic.py",
            "verify_no_record_diagnostic_unit.py",
            "tests",
        }
        if {entry[0] for entry in root_entries} != expected_root:
            _fail("candidate-inventory")
        for name, mode, links, is_link in root_entries:
            if is_link:
                _fail("candidate-inventory")
            if name == "tests":
                if not stat.S_ISDIR(mode):
                    _fail("candidate-inventory")
            elif not stat.S_ISREG(mode) or links != 1:
                _fail("candidate-inventory")
        tests_fd = ledger.acquire(os.open("tests", _directory_flags(), dir_fd=candidate_fd), "tests-directory")
        with os.scandir(tests_fd) as iterator:
            tests = []
            for entry in iterator:
                if len(tests) >= MAX_DIRECTORY_ENTRIES:
                    _fail("tests-inventory-bound")
                info = entry.stat(follow_symlinks=False)
                tests.append((entry.name, info.st_mode, info.st_nlink, entry.is_symlink()))
        expected_tests = {"test_execute_no_record_diagnostic.py", "test_verify_no_record_diagnostic_unit.py"}
        if {entry[0] for entry in tests} != expected_tests:
            _fail("tests-inventory")
        if any(is_link or not stat.S_ISREG(mode) or links != 1 for _, mode, links, is_link in tests):
            _fail("tests-inventory")
        return tuple(binding[1] for binding in _candidate_without_digests())
    finally:
        if tests_fd >= 0 and tests_fd in ledger.owned:
            ledger.close(tests_fd)
        for opened in reversed(candidate_owned):
            if opened in ledger.owned:
                ledger.close(opened)


def _candidate_without_digests():
    return tuple((role, CANDIDATE_PREFIX + suffix, media) for role, suffix, media in CANDIDATE_LAYOUT)


def _authenticate_material(context, ledger, cutoffs):
    root_fd, root_identity = _open_root(context["root"], ledger)
    bootstrap_bytes = _read_binding(
        root_fd, context["bootstrap"], ledger, cutoffs, limit=MAX_BOOTSTRAP_BYTES
    )[0]
    manifest_bytes = _read_binding(
        root_fd, context["manifest"], ledger, cutoffs, limit=MAX_MANIFEST_BYTES
    )[0]
    parsed_manifest = _strict_manifest(manifest_bytes)
    if parsed_manifest != context["candidate"]:
        _fail("manifest-schedule-mismatch")

    inventory = _inventory(root_fd, ledger)
    if inventory != tuple(binding[1] for binding in context["candidate"]):
        _fail("candidate-inventory-order")

    candidate_objects = []
    for binding in context["candidate"]:
        data, calls, identity = _read_binding(root_fd, binding, ledger, cutoffs)
        candidate_objects.append((binding, data, calls, identity))
    material_objects = []
    for binding in context["material"]:
        data, calls, identity = _read_binding(root_fd, binding, ledger, cutoffs)
        material_objects.append((binding, data, calls, identity))
    all_roles = [context["bootstrap"][0], context["manifest"][0]]
    all_roles.extend(item[0][0] for item in candidate_objects)
    all_roles.extend(item[0][0] for item in material_objects)
    if len(all_roles) != len(set(all_roles)):
        _fail("material-role-completeness")
    _deadline(cutoffs, "work", "material-deadline")
    return {
        "root_fd": root_fd,
        "root_identity": root_identity,
        "bootstrap_bytes": bootstrap_bytes,
        "manifest_bytes": manifest_bytes,
        "candidate_objects": tuple(candidate_objects),
        "material_objects": tuple(material_objects),
    }


def _reprove_material_root(material):
    try:
        current = os.fstat(material["root_fd"])
    except BaseException as caught:
        del caught
        _fail("repository-root-reproof")
    identity = (current.st_dev, current.st_ino, current.st_mode, current.st_nlink)
    if identity != material["root_identity"] or not stat.S_ISDIR(current.st_mode):
        _fail("repository-root-drift")


def _reprove_supervisor(preflight):
    table = dict(preflight)
    try:
        frames = sys._current_frames()
        handler = signal.getsignal(signal.SIGCHLD)
        mask = signal.pthread_sigmask(signal.SIG_BLOCK, set())
    except BaseException as caught:
        del caught
        _fail("reaper-reproof")
    if len(frames) != 1 or table["python_thread"] not in frames:
        _fail("reaper-thread-drift")
    if sys.platform != "linux" or not os.path.isdir("/proc/self/task"):
        _fail("native-thread-proof-unavailable")
    try:
        native = tuple(int(name) for name in os.listdir("/proc/self/task") if name.isdecimal())
    except BaseException as caught:
        del caught
        _fail("reaper-native-thread")
    if native != (table["native_thread"],):
        _fail("reaper-native-thread-drift")
    if handler != signal.SIG_DFL or signal.SIGCHLD not in mask:
        _fail("reaper-signal-drift")


def _publication_capability():
    # The accepted publication order requires one identity-preserving atomic no-replace
    # move as the last operation.  Python on the locked Darwin runtime exposes no reviewed
    # primitive with that complete contract.  rename(), replace(), and link()+unlink are
    # deliberately not treated as substitutes.
    return False


_CHILD_DRIVER = r'''import argparse
import base64
import hashlib
import json
import os
import shutil
import signal
import stat
import sys
import tempfile
import time

PROTOCOL = "veronica-r18-child-bundle-v1"
MAX_FRAME = 32 * 1024 * 1024
MAX_OBJECTS = 128
MAX_OBJECT_BYTES = 4 * 1024 * 1024
OUT = os.dup(1)

class ChildFailure(Exception):
    pass

def fail():
    raise ChildFailure() from None

def read_exact(size):
    if type(size) is not int or size < 0 or size > MAX_FRAME:
        fail()
    data = bytearray()
    calls = 0
    while len(data) < size:
        if calls >= 8192:
            fail()
        chunk = os.read(0, min(65536, size - len(data)))
        calls += 1
        if not chunk:
            fail()
        data.extend(chunk)
    return bytes(data)

def frame():
    header = read_exact(9)
    if header[:1] != b"B":
        fail()
    length = int.from_bytes(header[1:], "big")
    payload = read_exact(length)
    if os.read(0, 1):
        fail()
    return payload

def send(kind, payload):
    if kind not in (b"A", b"R", b"E") or type(payload) is not bytes or len(payload) > 65536:
        fail()
    data = kind + len(payload).to_bytes(8, "big") + payload
    offset = 0
    while offset < len(data):
        written = os.write(OUT, data[offset:])
        if written <= 0:
            fail()
        offset += written

def strict_json(payload):
    def hook(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                fail()
            result[key] = value
        return result
    try:
        return json.loads(payload.decode("ascii"), object_pairs_hook=hook)
    except ChildFailure:
        raise
    except BaseException:
        fail()

def digest(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()

def decode_object(item):
    if type(item) is not dict or tuple(item) != ("role", "path", "media_kind", "sha256", "bytes"):
        fail()
    if type(item["role"]) is not str or type(item["path"]) is not list or type(item["media_kind"]) is not str:
        fail()
    try:
        data = base64.b64decode(item["bytes"].encode("ascii"), validate=True)
    except BaseException:
        fail()
    if not data or len(data) > MAX_OBJECT_BYTES or digest(data) != item["sha256"]:
        fail()
    path = tuple(item["path"])
    if not path or any(type(part) is not str or not part or part in (".", "..") or "/" in part for part in path):
        fail()
    return (item["role"], path, item["media_kind"], item["sha256"], data)

def parse_manifest(data):
    document = strict_json(data)
    if type(document) is not dict or tuple(document) != ("schema_version", "candidate_namespace", "files"):
        fail()
    files = document["files"]
    if document["schema_version"] != 1 or type(files) is not list or len(files) != 7:
        fail()
    result = []
    for item in files:
        if type(item) is not dict or tuple(item) != ("role", "path", "media_kind", "sha256"):
            fail()
        result.append((item["role"], tuple(item["path"]), item["media_kind"], item["sha256"]))
    return tuple(result)

def make_projection(objects):
    root = tempfile.mkdtemp(prefix="r18-r24-", dir=".")
    try:
        for role, parts, media, expected, data in objects:
            if not parts[:4] == ("spec", "blueprint", "revisions", "veronica-blueprint-kernel-v1-revision-0024"):
                continue
            current = root
            for part in parts[:-1]:
                current = os.path.join(current, part)
                os.makedirs(current, mode=0o700, exist_ok=True)
            path = os.path.join(current, parts[-1])
            descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            try:
                offset = 0
                while offset < len(data):
                    written = os.write(descriptor, data[offset:])
                    if written <= 0:
                        fail()
                    offset += written
            finally:
                os.close(descriptor)
        return root
    except BaseException:
        shutil.rmtree(root, ignore_errors=True)
        raise

class NullOutput:
    def write(self, value):
        return len(value) if type(value) is str else 0
    def flush(self):
        return None

def safe_builtins():
    names = (
        "BaseException", "Exception", "RuntimeError", "ValueError", "TypeError", "AssertionError",
        "bool", "bytes", "bytearray", "dict", "enumerate", "frozenset", "int", "isinstance",
        "len", "list", "map", "max", "min", "next", "object", "range", "repr", "set",
        "slice", "str", "sum", "tuple", "zip", "exec",
    )
    return {name: getattr(__builtins__, name) if not isinstance(__builtins__, dict) else __builtins__[name] for name in names}

def run_r24(verifier_code, objects, accepted):
    projection = make_projection(objects)
    try:
        namespace = {"__name__": "__authenticated_r24_verifier__", "__file__": None, "__package__": None}
        exec(verifier_code, namespace, namespace)
        verify_candidate = namespace.get("verify_candidate")
        parse_record = namespace.get("parse_record")
        if not callable(verify_candidate) or not callable(parse_record):
            fail()
        args = argparse.Namespace(
            root=projection,
            expected_revision_id=accepted[0],
            expected_blueprint_digest=accepted[1],
            require_accepted=True,
            trusted_authority_id=accepted[2],
            trusted_record_id=accepted[3],
            trusted_record_digest=accepted[4],
            self_test=False,
        )
        metadata, adrs, computed_blueprint_digest = verify_candidate(args)
        actual_adrs = tuple((adr.identity, adr.digest) for adr in adrs)
        if (
            metadata.revision_id,
            metadata.declared_digest,
            computed_blueprint_digest,
            actual_adrs,
        ) != (
            accepted[0], accepted[1], accepted[1], accepted[5]
        ):
            fail()
        record_objects = [item for item in objects if item[0] == "r24_acceptance_record"]
        if len(record_objects) != 1:
            fail()
        authority, record_id, record_digest = parse_record(
            record_objects[0][4], metadata.revision_id, computed_blueprint_digest, adrs
        )
        if (authority, record_id, record_digest) != accepted[2:5]:
            fail()
    finally:
        shutil.rmtree(projection, ignore_errors=False)

def run():
    payload = frame()
    control = strict_json(payload)
    if type(control) is not dict or tuple(control) != (
        "protocol", "manifest_schedule", "object_schedule", "accepted_r24_tuple", "objects"
    ):
        fail()
    if control["protocol"] != PROTOCOL or type(control["objects"]) is not list:
        fail()
    if not control["objects"] or len(control["objects"]) > MAX_OBJECTS:
        fail()
    objects = tuple(decode_object(item) for item in control["objects"])
    roles = tuple(item[0] for item in objects)
    if len(roles) != len(set(roles)):
        fail()
    object_schedule = tuple(
        (item["role"], tuple(item["path"]), item["media_kind"], item["sha256"])
        for item in control["object_schedule"]
    )
    if tuple(item[:4] for item in objects) != object_schedule:
        fail()
    manifest_objects = [item for item in objects if item[0] == "manifest"]
    bootstrap_objects = [item for item in objects if item[0] == "bootstrap"]
    verifier_objects = [item for item in objects if item[0] == "r24_verifier"]
    if len(manifest_objects) != 1 or len(bootstrap_objects) != 1 or len(verifier_objects) != 1:
        fail()
    parsed = parse_manifest(manifest_objects[0][4])
    schedule = tuple(
        (item["role"], tuple(item["path"]), item["media_kind"], item["sha256"])
        for item in control["manifest_schedule"]
    )
    if parsed != schedule:
        fail()
    candidate = tuple((item[0], item[1], item[2], item[3]) for item in objects if item[1][:3] == (
        "feasibility", "tf00", "f3b2_transfer_diagnostic_norecord_r9"
    ))
    if candidate != schedule:
        fail()
    compiled = {}
    for role, parts, media, expected, data in objects:
        if media == "python" or role == "bootstrap":
            if role in compiled:
                fail()
            compiled[role] = compile(data, "<authenticated-role>", "exec", dont_inherit=True)
    accepted_value = control["accepted_r24_tuple"]
    if type(accepted_value) is not list or len(accepted_value) != 6:
        fail()
    accepted = tuple(
        tuple(tuple(pair) for pair in item) if index == 5 else item
        for index, item in enumerate(accepted_value)
    )
    run_r24(compiled["r24_verifier"], objects, accepted)

    allowed = {id(code): False for role, code in compiled.items() if role != "r24_verifier"}
    denied_prefixes = (
        "compile", "import", "open", "os.chdir", "os.fork", "os.exec", "socket.",
        "subprocess.", "signal.", "threading.", "select.",
    )
    def audit(event, args):
        if event == "exec" and args and id(args[0]) in allowed and allowed[id(args[0])] is False:
            allowed[id(args[0])] = True
            return
        if event == "exec" or any(event.startswith(prefix) for prefix in denied_prefixes):
            fail()
    sys.addaudithook(audit)
    sys.stdout = NullOutput()
    sys.stderr = NullOutput()
    bootstrap_namespace = {
        "__name__": "__authenticated_bootstrap__",
        "__file__": None,
        "__package__": None,
        "__builtins__": safe_builtins(),
    }
    exec(compiled["bootstrap"], bootstrap_namespace, bootstrap_namespace)
    entry = bootstrap_namespace.get("bootstrap_main")
    if not callable(entry):
        fail()
    data_roles = tuple(
        (role, data) for role, parts, media, expected, data in objects
        if media != "python" and role not in ("manifest", "r24_acceptance_record")
    )
    code_roles = tuple(
        (role, code) for role, code in compiled.items()
        if role not in ("bootstrap", "r24_verifier")
    )
    result = entry(accepted, data_roles, code_roles)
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


def _bundle_payload(context, material):
    objects = [
        (context["bootstrap"], material["bootstrap_bytes"]),
        (context["manifest"], material["manifest_bytes"]),
    ]
    objects.extend((item[0], item[1]) for item in material["candidate_objects"])
    objects.extend((item[0], item[1]) for item in material["material_objects"])
    encoded_objects = []
    for binding, data in objects:
        role, path, media, digest = binding
        encoded_objects.append(
            {
                "role": role,
                "path": list(path),
                "media_kind": media,
                "sha256": digest,
                "bytes": base64.b64encode(data).decode("ascii"),
            }
        )
    r24 = context["r24"]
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
        "accepted_r24_tuple": [r24[0], r24[1], r24[2], r24[3], r24[4], [list(item) for item in r24[5]]],
        "objects": encoded_objects,
    }
    try:
        payload = json.dumps(document, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode("ascii")
    except BaseException as caught:
        del caught
        _fail("bundle-encode")
    if not payload or len(payload) > MAX_BUNDLE_BYTES:
        _fail("bundle-size")
    return payload


def _frame(kind, payload):
    if type(kind) is not bytes or len(kind) != 1 or type(payload) is not bytes or len(payload) > MAX_FRAME_BYTES:
        _fail("frame")
    return kind + struct.pack(">Q", len(payload)) + payload


def _set_nonblocking(descriptor):
    try:
        os.set_blocking(descriptor, False)
    except BaseException as caught:
        del caught
        _fail("pipe-nonblocking")


def _pipe(ledger, read_kind, write_kind):
    try:
        read_end, write_end = os.pipe()
    except BaseException as caught:
        del caught
        _fail("pipe-create")
    try:
        ledger.acquire(read_end, read_kind)
        ledger.acquire(write_end, write_kind)
    except BaseException:
        if read_end in ledger.owned:
            try:
                ledger.close(read_end)
            except R18Error:
                pass
        else:
            try:
                os.close(read_end)
            except BaseException as caught:
                del caught
        if write_end in ledger.owned:
            try:
                ledger.close(write_end)
            except R18Error:
                pass
        else:
            try:
                os.close(write_end)
            except BaseException as caught:
                del caught
        raise
    return read_end, write_end


def _write_all(descriptor, data, cutoff):
    offset = 0
    calls = 0
    while offset < len(data):
        if calls >= MAX_PIPE_CALLS:
            _fail("pipe-write-budget")
        remaining = cutoff - time.monotonic()
        if remaining <= 0:
            _fail("pipe-write-deadline")
        try:
            _, writable, _ = select.select((), (descriptor,), (), min(remaining, 0.05))
            if descriptor not in writable:
                calls += 1
                continue
            written = os.write(descriptor, data[offset : offset + MAX_READ_REQUEST])
        except InterruptedError:
            calls += 1
            continue
        except BaseException as caught:
            del caught
            _fail("pipe-write")
        calls += 1
        if written <= 0:
            _fail("pipe-write")
        offset += written
    return calls


def _fork_exec_child(context, ledger, child_dir):
    stdin_read, stdin_write = _pipe(ledger, "child-stdin-read", "parent-stdin-write")
    stdout_read, stdout_write = _pipe(ledger, "parent-stdout-read", "child-stdout-write")
    stderr_read, stderr_write = _pipe(ledger, "parent-stderr-read", "child-stderr-write")
    try:
        pid = os.fork()
    except BaseException as caught:
        del caught
        _fail("child-create")
    if pid == 0:
        try:
            os.setsid()
            os.dup2(stdin_read, 0)
            os.dup2(stdout_write, 1)
            os.dup2(stderr_write, 2)
            os.chdir(child_dir)
            soft_limit, _ = resource.getrlimit(resource.RLIMIT_NOFILE)
            if soft_limit == resource.RLIM_INFINITY or soft_limit > MAX_FD_CEILING:
                soft_limit = MAX_FD_CEILING
            os.closerange(3, int(soft_limit))
            interpreter = dict(context["interpreter"])["path"]
            os.execve(interpreter, [interpreter, "-I", "-S", "-c", _CHILD_DRIVER], {})
        except BaseException:
            os._exit(127)
    ledger.close(stdin_read)
    ledger.close(stdout_write)
    ledger.close(stderr_write)
    _set_nonblocking(stdin_write)
    _set_nonblocking(stdout_read)
    _set_nonblocking(stderr_read)
    return pid, stdin_write, stdout_read, stderr_read


def _parse_child_output(data):
    if len(data) < 9 or len(data) > MAX_OUTPUT_BYTES:
        _fail("child-output")
    kind = data[:1]
    length = struct.unpack(">Q", data[1:9])[0]
    if kind not in (b"R", b"E") or length != len(data) - 9:
        _fail("child-output")
    payload = data[9:]
    if kind == b"E":
        _fail("child-rejected")
    if not payload:
        _fail("child-output")
    return payload


def _drain(readers, cutoff):
    buffers = {descriptor: bytearray() for descriptor in readers}
    eof = set()
    calls = 0
    while len(eof) != len(readers):
        if calls >= MAX_PIPE_CALLS:
            _fail("pipe-read-budget")
        remaining = cutoff - time.monotonic()
        if remaining <= 0:
            break
        try:
            ready, _, _ = select.select(tuple(set(readers) - eof), (), (), min(remaining, 0.05))
        except InterruptedError:
            calls += 1
            continue
        except BaseException as caught:
            del caught
            _fail("pipe-read")
        calls += 1
        for descriptor in ready:
            try:
                chunk = os.read(descriptor, MAX_READ_REQUEST)
            except BlockingIOError:
                continue
            except BaseException as caught:
                del caught
                _fail("pipe-read")
            if not chunk:
                eof.add(descriptor)
                continue
            buffers[descriptor].extend(chunk)
            if len(buffers[descriptor]) > MAX_OUTPUT_BYTES:
                _fail("child-output-bound")
    return {key: bytes(value) for key, value in buffers.items()}, frozenset(eof), calls


def _remove_child_dir(path):
    try:
        entries = os.listdir(path)
        if entries:
            _fail("child-temp-residue")
        os.rmdir(path)
    except R18Error:
        raise
    except BaseException as caught:
        del caught
        _fail("child-temp-cleanup")


def _run_child(context, material, ledger, cutoffs):
    _reprove_supervisor(context["preflight"])
    if not _publication_capability():
        _fail("publication-capability-unavailable")
    # No temporary, marker, or child exists before the capability gate above.
    child_dir = tempfile.mkdtemp(prefix="veronica-r18-child-")
    pid = None
    pgid = None
    reaper_owned = False
    anchor_unknown = False
    stdin_write = stdout_read = stderr_read = -1
    reaped = False
    try:
        pid, stdin_write, stdout_read, stderr_read = _fork_exec_child(context, ledger, child_dir)
        reaper_owned = True
        try:
            actual_pgid = os.getpgid(pid)
        except BaseException as caught:
            del caught
            anchor_unknown = True
            _fail("child-pgid")
        if actual_pgid != pid:
            anchor_unknown = True
            _fail("child-pgid")
        pgid = actual_pgid
        _deadline(cutoffs, "work", "child-spawn-late")
        frame = _frame(b"B", _bundle_payload(context, material))
        _write_all(stdin_write, frame, dict(cutoffs)["work"])
        ledger.close(stdin_write)
        stdin_write = -1

        first_buffers, _, _ = _drain((stdout_read, stderr_read), dict(cutoffs)["work"])
        if first_buffers[stderr_read]:
            _fail("child-stderr")
        terminal_payload = _parse_child_output(first_buffers[stdout_read])

        _reprove_supervisor(context["preflight"])
        _deadline(cutoffs, "term", "term-deadline")
        try:
            os.killpg(pgid, signal.SIGTERM)
        except BaseException as caught:
            del caught
            anchor_unknown = True
            _fail("term-anchor")
        _deadline(cutoffs, "kill", "kill-deadline")
        try:
            os.killpg(pgid, signal.SIGKILL)
        except BaseException as caught:
            del caught
            anchor_unknown = True
            _fail("kill-anchor")

        final_buffers, eof, _ = _drain((stdout_read, stderr_read), dict(cutoffs)["reap"])
        if final_buffers[stdout_read] or final_buffers[stderr_read]:
            _fail("child-extra-output")
        if eof != frozenset((stdout_read, stderr_read)):
            _fail("child-pipe-residue")
        wait_calls = 0
        status = None
        while not reaped:
            _deadline(cutoffs, "reap", "reap-deadline")
            if wait_calls >= MAX_REAP_CALLS:
                _fail("reap-budget")
            try:
                found, status = os.waitpid(pid, os.WNOHANG)
            except BaseException as caught:
                del caught
                anchor_unknown = True
                _fail("reap-anchor")
            wait_calls += 1
            if found == pid:
                reaped = True
                reaper_owned = False
            elif found != 0:
                anchor_unknown = True
                _fail("reap-foreign")
            else:
                select.select((), (), (), 0.005)
        try:
            os.killpg(pgid, 0)
        except ProcessLookupError as caught:
            del caught
        except BaseException as caught:
            del caught
            _fail("post-reap-group-uncertain")
        else:
            _fail("post-reap-group-present")
        return terminal_payload, wait_calls, status
    finally:
        if reaper_owned and not anchor_unknown and pgid is not None:
            try:
                os.killpg(pgid, signal.SIGKILL)
            except BaseException as caught:
                del caught
                anchor_unknown = True
        if reaper_owned and pid is not None:
            cleanup_calls = 0
            final_cutoff = dict(cutoffs)["final"]
            while reaper_owned and cleanup_calls < MAX_REAP_CALLS:
                if time.monotonic() >= final_cutoff:
                    break
                try:
                    found, _ = os.waitpid(pid, os.WNOHANG)
                except BaseException as caught:
                    del caught
                    anchor_unknown = True
                    break
                cleanup_calls += 1
                if found == pid:
                    reaped = True
                    reaper_owned = False
                elif found != 0:
                    anchor_unknown = True
                    break
                else:
                    select.select((), (), (), 0.005)
        for descriptor in (stdin_write, stdout_read, stderr_read):
            if descriptor >= 0 and descriptor in ledger.owned:
                try:
                    ledger.close(descriptor)
                except R18Error:
                    pass
        try:
            _remove_child_dir(child_dir)
        except R18Error:
            pass


def _result(code, ledger, extra=()):
    code = _safe_code(code)
    ledger_summary = ledger.summary()
    evidence = (
        ("primary_gate", code),
        ("descriptor_generations", ledger_summary[0]),
        ("descriptor_residue", ledger_summary[1]),
        ("close_unknown", ledger_summary[2]),
    ) + tuple(extra)
    return (RESULT_VERSION, "capability-unavailable", evidence)


def r18_entry(context_value, cutoffs_value, preflight_value):
    """Run one bounded supervisor entry and return only closed, sanitized built-in data."""

    ledger = _Ledger()
    primary = None
    context = None
    material = None
    try:
        # The harness captured the only start clock and derived these cutoffs once.
        cutoffs = _validate_cutoffs(cutoffs_value)
        context = _validate_context(context_value)
        preflight = _validate_preflight(preflight_value)
        context["preflight"] = preflight
        _deadline(cutoffs, "work", "entry-deadline")
        _reprove_supervisor(preflight)
        material = _authenticate_material(context, ledger, cutoffs)
        _reprove_material_root(material)
        _reprove_supervisor(preflight)

        # Default Darwin cannot satisfy the accepted atomic no-replace publication
        # contract.  This gate is deliberately before child or temporary creation.
        if not _publication_capability():
            _fail("publication-capability-unavailable")
        _run_child(context, material, ledger, cutoffs)
        _fail("unreachable-publication-boundary")
    except R18Error as caught:
        primary = _safe_code(caught.code)
        del caught
    except BaseException as caught:
        del caught
        primary = "launcher-error"
    finally:
        ledger.cleanup()
    if ledger.owned or ledger.close_unknown:
        if primary is None:
            primary = "cleanup-error"
    if primary is None:
        primary = "launcher-error"
    return _result(primary, ledger)
