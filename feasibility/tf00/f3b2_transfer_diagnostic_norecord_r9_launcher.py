"""Caller-owned, pre-load launcher boundary for the accepted r9 plan.

The caller supplies every authority value. This module contains no candidate, bootstrap,
manifest, r24 or source digest. The public ``launch`` function accepts one ordered context
object so missing, extra, duplicate or reordered values fail before protected loading.
"""

import hashlib
import math
import os
import stat
import sys
import time
from collections import namedtuple
from types import MappingProxyType


SOURCE_MAX_BYTES = 262144
READ_CHUNK_BYTES = 65536
MAX_DATA_READ_CALLS = 8
EOF_PROBE_BYTES = 1
MAX_PATH_COMPONENTS = 16
MAX_PATH_COMPONENT_BYTES = 255
MAX_ROOT_PATH_BYTES = 4096
MAX_GATE_PAIRS = 32
MAX_GATE_NAME_BYTES = 128
MAX_GATE_VALUE_BYTES = 4096

_CONTEXT_KEYS = (
    "review_gate_values",
    "expected_review_gate_values",
    "owner_authorization",
    "expected_owner_authorization",
    "accepted_tuple",
    "expected_accepted_tuple",
    "repository_root",
    "expected_repository_root",
    "bootstrap_path",
    "expected_bootstrap_path",
    "bootstrap_digest",
    "manifest_digest",
    "bootstrap_entry",
    "expected_bootstrap_entry",
    "bootstrap_byte_limit",
    "expected_bootstrap_byte_limit",
)


class LauncherError(Exception):
    """Stable, redacted failure; underlying exceptions are never published."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


AuthenticatedBytes = namedtuple(
    "AuthenticatedBytes",
    (
        "data",
        "digest",
        "data_read_calls",
        "final_descriptor_close_count",
        "intermediate_descriptor_close_count",
        "root_descriptor_close_count",
    ),
)

LaunchResult = namedtuple(
    "LaunchResult",
    (
        "value",
        "bootstrap_read_calls",
        "bootstrap_descriptor_close_count",
        "intermediate_descriptor_close_count",
        "root_descriptor_close_count",
    ),
)


def _fail(code):
    raise LauncherError(code)


def _bounded_utf8(value, maximum, label):
    try:
        size = len(value.encode("utf-8"))
    except UnicodeEncodeError:
        _fail(label + "-encoding")
    if size > maximum:
        _fail(label + "-length")


def _ordered_pairs(value, label, max_items=MAX_GATE_PAIRS):
    if type(value) not in (tuple, list):
        _fail(label + "-shape")
    if len(value) > max_items:
        _fail(label + "-count")
    result = []
    names = []
    for pair in value:
        if type(pair) not in (tuple, list) or len(pair) != 2:
            _fail(label + "-pair")
        name, item = pair
        if (
            type(name) is not str
            or not name
            or "\x00" in name
            or name in names
        ):
            _fail(label + "-key")
        _bounded_utf8(name, MAX_GATE_NAME_BYTES, label + "-key")
        if (
            type(item) is not str
            or not item
            or "\x00" in item
        ):
            _fail(label + "-value")
        _bounded_utf8(item, MAX_GATE_VALUE_BYTES, label + "-value")
        names.append(name)
        result.append((name, item))
    return tuple(result)


def _same_ordered_pairs(actual, expected, label, max_items=MAX_GATE_PAIRS):
    actual_pairs = _ordered_pairs(actual, label, max_items=max_items)
    expected_pairs = _ordered_pairs(expected, label + "-expected", max_items=max_items)
    if actual_pairs != expected_pairs:
        _fail(label + "-mismatch")
    return actual_pairs


def _context(value):
    if type(value) not in (tuple, list) or len(value) != len(_CONTEXT_KEYS):
        _fail("context-shape")
    pairs = []
    names = []
    for pair in value:
        if type(pair) not in (tuple, list) or len(pair) != 2:
            _fail("context-pair")
        name, item = pair
        if type(name) is not str or not name or "\x00" in name or name in names:
            _fail("context-key")
        _bounded_utf8(name, MAX_GATE_NAME_BYTES, "context-key")
        names.append(name)
        pairs.append((name, item))
    if tuple(names) != _CONTEXT_KEYS:
        _fail("context-order")
    return MappingProxyType(dict(pairs))


def _digest(value, label):
    if type(value) is not str or len(value) != 71 or not value.startswith("sha256:"):
        _fail(label + "-format")
    hexadecimal = value[7:]
    if any(char not in "0123456789abcdef" for char in hexadecimal):
        _fail(label + "-format")
    return value


def _path_parts(value, label):
    if type(value) not in (tuple, list) or not value:
        _fail(label + "-shape")
    if len(value) > MAX_PATH_COMPONENTS:
        _fail(label + "-count")
    parts = []
    for part in value:
        if (
            type(part) is not str
            or not part
            or part in (".", "..")
            or "/" in part
            or "\\" in part
            or "\x00" in part
        ):
            _fail(label + "-component")
        _bounded_utf8(part, MAX_PATH_COMPONENT_BYTES, label + "-component")
        parts.append(part)
    return tuple(parts)


def _root_path(value, label):
    if (
        type(value) is not str
        or not value
        or "\x00" in value
        or not os.path.isabs(value)
        or os.path.normpath(value) != value
    ):
        _fail(label + "-path")
    _bounded_utf8(value, MAX_ROOT_PATH_BYTES, label + "-path")
    return value


def _required_flags(*names):
    flags = 0
    for name in names:
        value = getattr(os, name, None)
        if value is None:
            _fail("primitive-" + name.lower())
        flags |= value
    return flags


def _regular_single_link(fd, label, expected_size=None, max_size=None):
    try:
        info = os.fstat(fd)
    except OSError:
        _fail(label + "-fstat")
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        _fail(label + "-type")
    if info.st_size < 0 or (max_size is not None and info.st_size > max_size):
        _fail(label + "-size")
    if expected_size is not None and info.st_size != expected_size:
        _fail(label + "-size-drift")
    return info


def _directory_identity(fd, label, expected=None):
    try:
        info = os.fstat(fd)
    except OSError:
        _fail(label + "-fstat")
    if not stat.S_ISDIR(info.st_mode):
        _fail(label + "-type")
    identity = (info.st_dev, info.st_ino)
    if expected is not None and identity != expected:
        _fail(label + "-identity-drift")
    return identity


def _read_once(fd, label, byte_limit, deadline=None):
    before = _regular_single_link(fd, label)
    if before.st_size > byte_limit:
        _fail(label + "-size")
    remaining = before.st_size
    output = bytearray()
    calls = 0
    while remaining:
        if deadline is not None:
            _check_deadline(deadline)
        if calls >= MAX_DATA_READ_CALLS:
            _fail(label + "-read-budget")
        request = min(READ_CHUNK_BYTES, remaining)
        try:
            part = os.read(fd, request)
        except OSError:
            _fail(label + "-read")
        calls += 1
        if not part:
            _fail(label + "-short-read")
        output.extend(part)
        if len(output) > before.st_size or len(output) > byte_limit:
            _fail(label + "-read-size")
        remaining = before.st_size - len(output)

    if deadline is not None:
        _check_deadline(deadline)
    try:
        growth = os.read(fd, EOF_PROBE_BYTES)
    except OSError:
        _fail(label + "-eof-probe")
    if growth:
        _fail(label + "-growth")
    after = _regular_single_link(fd, label, expected_size=before.st_size)
    if (after.st_dev, after.st_ino, after.st_nlink) != (
        before.st_dev,
        before.st_ino,
        before.st_nlink,
    ):
        _fail(label + "-identity-drift")
    return bytes(output), calls


def _open_root(repository_root):
    repository_root = _root_path(repository_root, "root")
    flags = _required_flags("O_RDONLY", "O_DIRECTORY", "O_NOFOLLOW", "O_CLOEXEC")
    try:
        return os.open(repository_root, flags)
    except OSError:
        _fail("root-open")


def _open_relative(root_fd, parts):
    directory_flags = _required_flags("O_RDONLY", "O_DIRECTORY", "O_NOFOLLOW", "O_CLOEXEC")
    final_flags = _required_flags("O_RDONLY", "O_NONBLOCK", "O_NOFOLLOW", "O_CLOEXEC")
    current_fd = root_fd
    owned_intermediates = []
    try:
        for component in parts[:-1]:
            try:
                next_fd = os.open(component, directory_flags, dir_fd=current_fd)
            except OSError:
                _fail("descriptor-component")
            owned_intermediates.append(next_fd)
            current_fd = next_fd
        try:
            final_fd = os.open(parts[-1], final_flags, dir_fd=current_fd)
        except OSError:
            _fail("descriptor-final-open")
        return final_fd, tuple(owned_intermediates)
    except BaseException:
        _close_all([(fd, "descriptor-close") for fd in reversed(owned_intermediates)])
        raise


def _close_all(entries):
    failure = None
    for fd, code in entries:
        if fd is None:
            continue
        try:
            os.close(fd)
        except OSError:
            if failure is None:
                failure = code
    if failure is not None:
        _fail(failure)


def authenticate_source(
    repository_root,
    expected_repository_root,
    source_path,
    expected_source_path,
    expected_digest,
):
    """Authenticate one caller-owned source descriptor and return its exact bytes."""

    repository_root = _root_path(repository_root, "root")
    frozen_root = _root_path(expected_repository_root, "root-expected")
    if repository_root != frozen_root:
        _fail("root-mismatch")
    parts = _path_parts(source_path, "source-path")
    frozen_parts = _path_parts(expected_source_path, "source-path-expected")
    if parts != frozen_parts:
        _fail("source-path-mismatch")
    expected = _digest(expected_digest, "source-digest")
    root_fd = _open_root(repository_root)
    final_fd = None
    intermediates = ()
    try:
        root_identity = _directory_identity(root_fd, "root")
        final_fd, intermediates = _open_relative(root_fd, parts)
        _regular_single_link(final_fd, "source", max_size=SOURCE_MAX_BYTES)
        data, calls = _read_once(final_fd, "source", SOURCE_MAX_BYTES)
        actual = "sha256:" + hashlib.sha256(data).hexdigest()
        if actual != expected:
            _fail("source-digest-mismatch")
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            _fail("source-encoding")
        if "\r" in text or not data.endswith(b"\n"):
            _fail("source-line-ending")
        _directory_identity(root_fd, "root", expected=root_identity)
        return AuthenticatedBytes(data, actual, calls, 1, len(intermediates), 1)
    finally:
        _close_all(
            [(final_fd, "source-close")]
            + [(fd, "descriptor-close") for fd in reversed(intermediates)]
            + [(root_fd, "root-close")]
        )


def _deadline(started, seconds):
    if type(seconds) not in (int, float):
        _fail("deadline-type")
    if not math.isfinite(seconds) or seconds <= 0:
        _fail("deadline-value")
    try:
        deadline = started + float(seconds)
    except (OverflowError, ValueError):
        _fail("deadline-overflow")
    if not math.isfinite(deadline) or deadline <= started:
        _fail("deadline-overflow")
    return deadline


def _check_deadline(deadline):
    if time.monotonic() >= deadline:
        _fail("deadline-expired")


def _validate_context(raw):
    context = _context(raw)
    review_gates = _same_ordered_pairs(
        context["review_gate_values"],
        context["expected_review_gate_values"],
        "review-gates",
    )
    if len(review_gates) != 4:
        _fail("review-gates-count")
    owner_authorization = _same_ordered_pairs(
        context["owner_authorization"],
        context["expected_owner_authorization"],
        "owner-authorization",
    )
    if not owner_authorization:
        _fail("owner-authorization-missing")
    accepted_tuple = _same_ordered_pairs(
        context["accepted_tuple"],
        context["expected_accepted_tuple"],
        "accepted-tuple",
    )
    if not accepted_tuple:
        _fail("accepted-tuple-missing")
    repository_root = _root_path(context["repository_root"], "root")
    expected_root = _root_path(context["expected_repository_root"], "root-expected")
    if repository_root != expected_root:
        _fail("root-mismatch")
    bootstrap_path = _path_parts(context["bootstrap_path"], "bootstrap-path")
    expected_path = _path_parts(context["expected_bootstrap_path"], "bootstrap-path-expected")
    if bootstrap_path != expected_path:
        _fail("bootstrap-path-mismatch")
    bootstrap_digest = _digest(context["bootstrap_digest"], "bootstrap-digest")
    manifest_digest = _digest(context["manifest_digest"], "manifest-digest")
    entry = context["bootstrap_entry"]
    if type(entry) is not str or not entry or "\x00" in entry or not entry.isidentifier():
        _fail("bootstrap-entry")
    _bounded_utf8(entry, MAX_GATE_NAME_BYTES, "bootstrap-entry")
    expected_entry = context["expected_bootstrap_entry"]
    if (
        type(expected_entry) is not str
        or not expected_entry
        or "\x00" in expected_entry
        or not expected_entry.isidentifier()
    ):
        _fail("bootstrap-entry-expected")
    _bounded_utf8(expected_entry, MAX_GATE_NAME_BYTES, "bootstrap-entry-expected")
    if entry != expected_entry:
        _fail("bootstrap-entry-mismatch")
    limit = context["bootstrap_byte_limit"]
    if type(limit) is not int or not 0 < limit <= SOURCE_MAX_BYTES:
        _fail("bootstrap-limit")
    expected_limit = context["expected_bootstrap_byte_limit"]
    if type(expected_limit) is not int or not 0 < expected_limit <= SOURCE_MAX_BYTES:
        _fail("bootstrap-limit-expected")
    if limit != expected_limit:
        _fail("bootstrap-limit-mismatch")
    return MappingProxyType(
        {
            "review_gate_values": review_gates,
            "owner_authorization": owner_authorization,
            "accepted_tuple": accepted_tuple,
            "repository_root": repository_root,
            "bootstrap_path": bootstrap_path,
            "bootstrap_digest": bootstrap_digest,
            "manifest_digest": manifest_digest,
            "bootstrap_entry": entry,
            "bootstrap_byte_limit": limit,
        }
    )


def _load_bootstrap(repository_root, bootstrap_path, byte_limit, deadline):
    root_fd = _open_root(repository_root)
    final_fd = None
    intermediates = ()
    try:
        final_fd, intermediates = _open_relative(root_fd, bootstrap_path)
        _regular_single_link(final_fd, "bootstrap")
        data, calls = _read_once(final_fd, "bootstrap", byte_limit, deadline=deadline)
        return data, calls, root_fd, final_fd, intermediates
    except BaseException:
        _close_all(
            [(final_fd, "bootstrap-close")]
            + [(fd, "descriptor-close") for fd in reversed(intermediates)]
            + [(root_fd, "root-close")]
        )
        raise


def _compile_and_invoke(data, filename, entry, call_context):
    try:
        compiled = compile(data, filename, "exec", dont_inherit=True, optimize=0)
    except BaseException:
        _fail("bootstrap-compile")
    namespace = {
        "__name__": "__veronica_authenticated_bootstrap__",
        "__file__": filename,
        "__package__": None,
    }
    try:
        exec(compiled, namespace, namespace)
    except BaseException:
        _fail("bootstrap-exec")
    callback = namespace.get(entry)
    if not callable(callback):
        _fail("bootstrap-entry-missing")
    try:
        return callback(call_context)
    except BaseException:
        _fail("bootstrap-return")


def launch(deadline_seconds, raw_context):
    """Validate external authority, authenticate, compile and invoke one bootstrap."""

    started = time.monotonic()
    deadline = _deadline(started, deadline_seconds)
    context = _validate_context(raw_context)
    byte_limit = context["bootstrap_byte_limit"]
    _check_deadline(deadline)
    bootstrap_path = _path_parts(context["bootstrap_path"], "bootstrap-path")
    bootstrap_digest = _digest(context["bootstrap_digest"], "bootstrap-digest")
    data = None
    calls = 0
    root_fd = None
    final_fd = None
    intermediates = ()
    try:
        data, calls, root_fd, final_fd, intermediates = _load_bootstrap(
            context["repository_root"], bootstrap_path, byte_limit, deadline
        )
        _check_deadline(deadline)
        actual = "sha256:" + hashlib.sha256(data).hexdigest()
        if actual != bootstrap_digest:
            _fail("bootstrap-digest-mismatch")
        root_identity = _directory_identity(root_fd, "root")
        call_context = MappingProxyType(
            {
                "review_gate_values": tuple(context["review_gate_values"]),
                "owner_authorization": tuple(context["owner_authorization"]),
                "accepted_tuple": tuple(context["accepted_tuple"]),
                "bootstrap_digest": bootstrap_digest,
                "manifest_digest": context["manifest_digest"],
                "bootstrap_path": bootstrap_path,
                "borrowed_root_descriptor": root_fd,
                "deadline": deadline,
            }
        )
        value = _compile_and_invoke(
            data,
            "/".join(bootstrap_path),
            context["bootstrap_entry"],
            call_context,
        )
        _directory_identity(root_fd, "root", expected=root_identity)
        return LaunchResult(value, calls, 1, len(intermediates), 1)
    except LauncherError:
        raise
    except BaseException:
        _fail("bootstrap-unexpected")
    finally:
        _close_all(
            [(final_fd, "bootstrap-close")]
            + [(fd, "descriptor-close") for fd in reversed(intermediates)]
            + [(root_fd, "root-close")]
        )


def main(argv=None):
    """CLI boundary: no arguments are accepted and no output is emitted."""

    if argv is None:
        argv = tuple(sys.argv[1:])
    if type(argv) not in (tuple, list) or argv:
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
