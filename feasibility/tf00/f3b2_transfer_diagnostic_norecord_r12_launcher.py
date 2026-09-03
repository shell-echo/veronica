"""Caller-owned r12 launcher with bounded authenticated child execution.

The external caller authenticates this source before compilation.  This module has no
source, bootstrap, manifest, candidate, r24 or self-Digest authority.  The child is
reviewed-code lifecycle isolation, not an operating-system sandbox.
"""

import builtins
import errno
import hashlib
import math
import os
import select
import signal
import stat
import struct
import subprocess
import sys
import tempfile
import time
from collections import namedtuple


MAX_CONTEXT_PAIRS = 24
MAX_GATE_PAIRS = 32
MAX_GATE_NAME_CHARS = 128
MAX_GATE_VALUE_CHARS = 4096
MAX_PATH_COMPONENTS = 16
MAX_PATH_COMPONENT_CHARS = 255
MAX_PATH_COMPONENT_BYTES = 255
MAX_ROOT_COMPONENTS = 64
MAX_ROOT_COMPONENT_CHARS = 255
MAX_ROOT_BYTES = 4096
MAX_MEMBER_BINDINGS = 64
MAX_MEMBER_BYTES = 2 * 1024 * 1024
MAX_BOOTSTRAP_BYTES = 2 * 1024 * 1024
MAX_FRAME_BYTES = MAX_BOOTSTRAP_BYTES + 131072
MAX_MEMBER_READ_CALLS = 32
MAX_PIPE_READ_CALLS = 128
MAX_PIPE_WRITE_CALLS = 128
MAX_CHILD_READ_CALLS = 64
MAX_CHILD_WRITE_CALLS = 128
MAX_CHILD_OUTPUT_BYTES = 65536
MAX_REQUEST_BYTES = 8192
MAX_BROKER_FRAMES = 128
MAX_BROKER_READ_CALLS = 32
MAX_BROKER_RESPONSE_BYTES = MAX_MEMBER_BYTES + 87
MIN_DEADLINE_SECONDS = 3.0
MAX_DEADLINE_SECONDS = 3600.0
TERM_RESERVE_SECONDS = 3.0
KILL_RESERVE_SECONDS = 2.0
REAP_RESERVE_SECONDS = 1.0
CHILD_ENTRY_NAME = "bootstrap_main"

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
    "expected_bootstrap_digest",
    "member_bindings",
    "expected_member_bindings",
    "bootstrap_entry",
    "expected_bootstrap_entry",
)

LauncherResult = namedtuple(
    "LauncherResult",
    (
        "bootstrap_value",
        "bootstrap_read_calls",
        "root_close_count",
        "intermediate_close_count",
        "final_close_count",
        "child_close_count",
    ),
)


class LauncherError(Exception):
    """Closed error code; no underlying exception is retained."""

    def __init__(self, code):
        Exception.__init__(self, code)
        self.code = code


def _abort(code):
    raise LauncherError(code)


def _error(code, caught):
    del caught
    return LauncherError(code)


def _bounded_text(value, max_chars, max_bytes, label):
    if type(value) is not str:
        return None, label + "-type"
    if len(value) > max_chars or "\x00" in value:
        return None, label + "-length"
    try:
        encoded = value.encode("utf-8")
    except BaseException as caught:
        del caught
        return None, label + "-encoding"
    if len(encoded) > max_bytes:
        return None, label + "-bytes"
    return encoded, None


def _digest(value, label):
    if type(value) is not str or len(value) != 71 or not value.startswith("sha256:"):
        return None, label + "-format"
    if any(char not in "0123456789abcdef" for char in value[7:]):
        return None, label + "-format"
    return value, None


def _ordered_pairs(value, label, max_items=MAX_GATE_PAIRS):
    if type(value) not in (tuple, list) or len(value) > max_items:
        return None, label + "-shape"
    result = []
    names = set()
    for pair in value:
        if type(pair) not in (tuple, list) or len(pair) != 2:
            return None, label + "-pair"
        name, item = pair
        encoded, error = _bounded_text(name, MAX_GATE_NAME_CHARS, MAX_GATE_NAME_CHARS, label + "-key")
        if error is not None or not encoded or name in names:
            return None, error or label + "-key"
        encoded, error = _bounded_text(item, MAX_GATE_VALUE_CHARS, MAX_GATE_VALUE_CHARS, label + "-value")
        if error is not None or not encoded:
            return None, error or label + "-value"
        names.add(name)
        result.append((name, item))
    return tuple(result), None


def _parts(value, label, max_components=MAX_PATH_COMPONENTS):
    if type(value) not in (tuple, list) or not value or len(value) > max_components:
        return None, label + "-shape"
    result = []
    for part in value:
        encoded, error = _bounded_text(
            part, MAX_PATH_COMPONENT_CHARS, MAX_PATH_COMPONENT_BYTES, label + "-component"
        )
        if error is not None:
            return None, error
        if not encoded or part in (".", "..") or "/" in part or "\\" in part:
            return None, label + "-component"
        result.append(part)
    return tuple(result), None


def _root_parts(value, label):
    result, error = _parts(value, label, max_components=MAX_ROOT_COMPONENTS)
    if error is not None:
        return None, error
    total_bytes = 1
    for part in result:
        encoded, error = _bounded_text(
            part, MAX_ROOT_COMPONENT_CHARS, MAX_ROOT_COMPONENT_CHARS, label + "-component"
        )
        if error is not None:
            return None, error
        total_bytes += len(encoded) + 1
        if total_bytes > MAX_ROOT_BYTES:
            return None, label + "-bytes"
    return result, None


def _path_bindings(value, label):
    if type(value) not in (tuple, list) or len(value) > MAX_MEMBER_BINDINGS:
        return None, label + "-shape"
    result = []
    seen = set()
    for pair in value:
        if type(pair) not in (tuple, list) or len(pair) != 2:
            return None, label + "-pair"
        path, error = _parts(pair[0], label + "-path")
        if error is not None:
            return None, error
        digest, error = _digest(pair[1], label + "-digest")
        if error is not None:
            return None, error
        if path in seen:
            return None, label + "-duplicate"
        seen.add(path)
        result.append((path, digest))
    return tuple(result), None


def _context(value):
    if (
        type(value) not in (tuple, list)
        or len(value) != len(_CONTEXT_KEYS)
        or len(value) > MAX_CONTEXT_PAIRS
    ):
        return None, "context-shape"
    names = []
    pairs = []
    for pair in value:
        if type(pair) not in (tuple, list) or len(pair) != 2:
            return None, "context-pair"
        name, item = pair
        encoded, error = _bounded_text(name, MAX_GATE_NAME_CHARS, MAX_GATE_NAME_CHARS, "context-key")
        if error is not None or not encoded or name in names:
            return None, error or "context-key"
        names.append(name)
        pairs.append((name, item))
    if tuple(names) != _CONTEXT_KEYS:
        return None, "context-order"
    return dict(pairs), None


def _same_pairs(actual, expected, label, max_items=MAX_GATE_PAIRS):
    actual_value, error = _ordered_pairs(actual, label, max_items=max_items)
    if error is not None:
        return None, error
    expected_value, error = _ordered_pairs(expected, label + "-expected", max_items=max_items)
    if error is not None:
        return None, error
    if actual_value != expected_value:
        return None, label + "-mismatch"
    return actual_value, None


def _same_text(actual, expected, label, max_chars, max_bytes):
    actual_encoded, error = _bounded_text(actual, max_chars, max_bytes, label)
    if error is not None:
        return None, error
    expected_encoded, error = _bounded_text(expected, max_chars, max_bytes, label + "-expected")
    if error is not None:
        return None, error
    if actual_encoded != expected_encoded:
        return None, label + "-mismatch"
    return actual, None


def _same_parts(actual, expected, label, root=False):
    parser = _root_parts if root else _parts
    actual_value, error = parser(actual, label)
    if error is not None:
        return None, error
    expected_value, error = parser(expected, label + "-expected")
    if error is not None:
        return None, error
    if actual_value != expected_value:
        return None, label + "-mismatch"
    return actual_value, None


def _same_bindings(actual, expected, label):
    actual_value, error = _path_bindings(actual, label)
    if error is not None:
        return None, error
    expected_value, error = _path_bindings(expected, label + "-expected")
    if error is not None:
        return None, error
    if actual_value != expected_value:
        return None, label + "-mismatch"
    return actual_value, None


def _validate_context(value):
    context, error = _context(value)
    if error is not None:
        return None, error
    if not context["review_gate_values"]:
        return None, "review-gates-empty"
    _, error = _same_pairs(context["review_gate_values"], context["expected_review_gate_values"], "review-gates")
    if error is not None:
        return None, error
    if not context["owner_authorization"]:
        return None, "owner-authorization-empty"
    _, error = _same_text(
        context["owner_authorization"],
        context["expected_owner_authorization"],
        "owner-authorization",
        MAX_GATE_VALUE_CHARS,
        MAX_GATE_VALUE_CHARS,
    )
    if error is not None:
        return None, error
    if not context["accepted_tuple"]:
        return None, "accepted-tuple-empty"
    _, error = _same_pairs(context["accepted_tuple"], context["expected_accepted_tuple"], "accepted-tuple")
    if error is not None:
        return None, error
    _, error = _same_parts(context["repository_root"], context["expected_repository_root"], "repository-root", root=True)
    if error is not None:
        return None, error
    _, error = _same_parts(context["bootstrap_path"], context["expected_bootstrap_path"], "bootstrap-path")
    if error is not None:
        return None, error
    bootstrap_digest, error = _digest(context["bootstrap_digest"], "bootstrap-digest")
    if error is not None:
        return None, error
    expected_digest, error = _digest(context["expected_bootstrap_digest"], "bootstrap-digest-expected")
    if error is not None or bootstrap_digest != expected_digest:
        return None, error or "bootstrap-digest-mismatch"
    bindings, error = _same_bindings(context["member_bindings"], context["expected_member_bindings"], "member-bindings")
    if error is not None:
        return None, error
    entry, error = _same_text(context["bootstrap_entry"], context["expected_bootstrap_entry"], "bootstrap-entry", 64, 64)
    if error is not None or entry != CHILD_ENTRY_NAME:
        return None, error or "bootstrap-entry-value"
    return {
        "review_gate_values": context["review_gate_values"],
        "owner_authorization": context["owner_authorization"],
        "accepted_tuple": context["accepted_tuple"],
        "repository_root": tuple(context["repository_root"]),
        "bootstrap_path": tuple(context["bootstrap_path"]),
        "bootstrap_digest": bootstrap_digest,
        "member_bindings": bindings,
        "bootstrap_entry": entry,
    }, None


def _deadline_value(value):
    if type(value) is int:
        if value.bit_length() > 31 or value <= MIN_DEADLINE_SECONDS or value > MAX_DEADLINE_SECONDS:
            return None, "deadline-range"
        return float(value), None
    if type(value) is float:
        if not math.isfinite(value) or value <= MIN_DEADLINE_SECONDS or value > MAX_DEADLINE_SECONDS:
            return None, "deadline-range"
        return value, None
    return None, "deadline-type"


def _new_state():
    return {
        "first_gate": None,
        "opened": {},
        "closed": set(),
        "root_close_count": 0,
        "intermediate_close_count": 0,
        "final_close_count": 0,
        "child_close_count": 0,
        "root_fd": -1,
        "root_identity": None,
        "child": None,
        "child_dir": None,
        "child_streams": (),
        "stdin_fd": -1,
        "stdout_fd": -1,
        "stderr_fd": -1,
        "bootstrap_read_calls": 0,
        "broker_frames": 0,
        "terminal_seen": False,
        "stdout_eof": False,
        "stderr_eof": False,
        "child_reaped": False,
    }


def _gate(state, code):
    if state["first_gate"] is None:
        state["first_gate"] = code


def _track(state, fd, kind):
    state["closed"].discard(fd)
    state["opened"][fd] = kind
    return fd


def _close_fd(state, fd):
    if fd is None or fd < 0 or fd in state["closed"]:
        return
    kind = state["opened"].get(fd, "child")
    state["closed"].add(fd)
    try:
        os.close(fd)
    except BaseException as caught:
        del caught
        _gate(state, kind + "-close")
    if kind == "root":
        state["root_close_count"] += 1
    elif kind == "intermediate":
        state["intermediate_close_count"] += 1
    elif kind == "final":
        state["final_close_count"] += 1
    else:
        state["child_close_count"] += 1


def _fd_identity(fd):
    try:
        info = os.fstat(fd)
    except BaseException as caught:
        del caught
        return None, "descriptor-fstat"
    if not stat.S_ISDIR(info.st_mode) or info.st_nlink < 1:
        return None, "root-type"
    return (info.st_dev, info.st_ino, info.st_nlink), None


def _open_root(parts, state):
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW
    current = -1
    try:
        current = _track(state, os.open("/", flags), "intermediate")
        for part in parts:
            try:
                next_fd = _track(state, os.open(part, flags, dir_fd=current), "root")
            except BaseException as caught:
                result = _error("root-component-open", caught)
                raise result from None
            _close_fd(state, current)
            current = next_fd
        identity, error = _fd_identity(current)
        if error is not None:
            _abort(error)
        state["root_fd"] = current
        state["root_identity"] = identity
        return current
    except LauncherError:
        raise
    except BaseException as caught:
        result = _error("root-open", caught)
        raise result from None
    finally:
        if current >= 0 and current != state["root_fd"]:
            _close_fd(state, current)


def _read_descriptor(fd, limit, state, kind):
    chunks = []
    total = 0
    calls = 0
    while total < limit and calls < MAX_MEMBER_READ_CALLS:
        request = min(65536, limit - total)
        try:
            block = os.read(fd, request)
        except BaseException as caught:
            result = _error(kind + "-read", caught)
            raise result from None
        calls += 1
        if not block:
            break
        if len(block) > request or total + len(block) > limit:
            _abort(kind + "-read-overrun")
        chunks.append(block)
        total += len(block)
    if total >= limit:
        try:
            probe = os.read(fd, 1)
        except BaseException as caught:
            result = _error(kind + "-probe", caught)
            raise result from None
        if probe:
            _abort(kind + "-oversized")
        calls += 1
    return b"".join(chunks), calls


def _read_member(root_fd, parts, limit, state, kind):
    current = -1
    final_fd = -1
    try:
        current = _track(state, os.dup(root_fd), "intermediate")
        for part in parts[:-1]:
            try:
                next_fd = _track(
                    state,
                    os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW, dir_fd=current),
                    "intermediate",
                )
            except BaseException as caught:
                result = _error(kind + "-component-open", caught)
                raise result from None
            _close_fd(state, current)
            current = next_fd
        try:
            final_fd = _track(
                state,
                os.open(
                    parts[-1],
                    os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC | os.O_NOFOLLOW,
                    dir_fd=current,
                ),
                "final",
            )
        except BaseException as caught:
            result = _error(kind + "-open", caught)
            raise result from None
        try:
            before = os.fstat(final_fd)
        except BaseException as caught:
            result = _error(kind + "-fstat", caught)
            raise result from None
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            _abort(kind + "-type")
        if before.st_size > limit:
            _abort(kind + "-size")
        data, calls = _read_descriptor(final_fd, limit, state, kind)
        if len(data) != before.st_size:
            _abort(kind + "-short-read")
        try:
            after = os.fstat(final_fd)
        except BaseException as caught:
            result = _error(kind + "-post-fstat", caught)
            raise result from None
        if (
            after.st_dev != before.st_dev
            or after.st_ino != before.st_ino
            or after.st_nlink != before.st_nlink
            or after.st_size != before.st_size
        ):
            _abort(kind + "-identity")
        return data, "sha256:" + hashlib.sha256(data).hexdigest(), calls
    finally:
        _close_fd(state, final_fd)
        _close_fd(state, current)


def _pack_frame(kind, payload):
    if type(kind) is not bytes or len(kind) != 1 or type(payload) is not bytes:
        _abort("frame-build")
    if len(payload) > MAX_FRAME_BYTES:
        _abort("frame-size")
    return kind + struct.pack(">I", len(payload)) + payload


def _write_all(state, fd, data, deadline, max_calls=MAX_PIPE_WRITE_CALLS):
    offset = 0
    calls = 0
    while offset < len(data):
        if calls >= max_calls:
            return "pipe-write-budget"
        try:
            remaining = deadline - time.monotonic()
        except BaseException as caught:
            del caught
            return "clock"
        if remaining <= 0:
            return "deadline-write"
        try:
            _, writable, _ = select.select([], [fd], [], remaining)
        except BaseException as caught:
            del caught
            return "pipe-select"
        if not writable:
            return "deadline-write"
        try:
            count = os.write(fd, data[offset:])
        except (BlockingIOError, InterruptedError):
            calls += 1
            continue
        except BaseException as caught:
            del caught
            return "pipe-write"
        calls += 1
        if count <= 0 or count > len(data) - offset:
            return "pipe-write"
        offset += count
    return None


def _read_exact(state, fd, length, deadline, extra_fd=-1, max_calls=MAX_PIPE_READ_CALLS):
    chunks = []
    total = 0
    calls = 0
    output_total = 0
    while total < length:
        if calls >= max_calls:
            return None, "pipe-read-budget"
        try:
            remaining = deadline - time.monotonic()
        except BaseException as caught:
            del caught
            return None, "clock"
        if remaining <= 0:
            return None, "deadline-read"
        read_fds = [fd]
        if extra_fd >= 0:
            read_fds.append(extra_fd)
        try:
            readable, _, _ = select.select(read_fds, [], [], remaining)
        except BaseException as caught:
            del caught
            return None, "pipe-select"
        if extra_fd >= 0 and extra_fd in readable:
            try:
                noise = os.read(extra_fd, min(8192, MAX_CHILD_OUTPUT_BYTES - output_total))
            except (BlockingIOError, InterruptedError):
                noise = b""
            except BaseException as caught:
                del caught
                return None, "child-output-read"
            if noise:
                output_total += len(noise)
                _gate(state, "child-output")
                if output_total >= MAX_CHILD_OUTPUT_BYTES:
                    return None, "child-output"
            else:
                state["stderr_eof"] = True
                extra_fd = -1
        if fd not in readable:
            continue
        try:
            block = os.read(fd, min(65536, length - total))
        except (BlockingIOError, InterruptedError):
            calls += 1
            continue
        except BaseException as caught:
            del caught
            return None, "pipe-read"
        calls += 1
        if not block:
            return None, "pipe-eof"
        if len(block) > length - total:
            return None, "pipe-read-overrun"
        chunks.append(block)
        total += len(block)
    return b"".join(chunks), None


def _read_frame(state, fd, deadline, extra_fd=-1, max_calls=MAX_CHILD_READ_CALLS):
    header, error = _read_exact(
        state, fd, 5, deadline, extra_fd=extra_fd, max_calls=max_calls
    )
    if error is not None:
        return None, None, error
    length = struct.unpack(">I", header[1:])[0]
    if length > MAX_FRAME_BYTES:
        return None, None, "frame-size"
    payload, error = _read_exact(
        state, fd, length, deadline, extra_fd=extra_fd, max_calls=max_calls
    )
    if error is not None:
        return None, None, error
    return header[:1], payload, None


def _encode_bindings(bindings):
    result = bytearray(struct.pack(">H", len(bindings)))
    for path, digest in bindings:
        if len(path) > MAX_PATH_COMPONENTS:
            _abort("member-frame-path")
        result.append(len(path))
        for part in path:
            encoded, error = _bounded_text(part, MAX_PATH_COMPONENT_CHARS, MAX_PATH_COMPONENT_BYTES, "member-frame-component")
            if error is not None:
                _abort(error)
            result.extend(struct.pack(">H", len(encoded)))
            result.extend(encoded)
        result.extend(digest.encode("ascii"))
    return _pack_frame(b"M", bytes(result))[5:]


def _parse_request(payload):
    if len(payload) < 9 or len(payload) > MAX_REQUEST_BYTES:
        return None, "broker-request-size"
    sequence = struct.unpack(">Q", payload[:8])[0]
    count = payload[8]
    if count == 0 or count > MAX_PATH_COMPONENTS:
        return None, "broker-request-count"
    offset = 9
    parts = []
    for _ in range(count):
        if offset + 2 > len(payload):
            return None, "broker-request-truncated"
        size = struct.unpack(">H", payload[offset : offset + 2])[0]
        offset += 2
        if size == 0 or size > MAX_PATH_COMPONENT_BYTES or offset + size > len(payload):
            return None, "broker-request-component"
        raw = payload[offset : offset + size]
        offset += size
        try:
            part = raw.decode("utf-8")
        except BaseException as caught:
            del caught
            return None, "broker-request-encoding"
        parsed, error = _parts((part,), "broker-request-path", max_components=1)
        if error is not None:
            return None, error
        parts.append(parsed[0])
    if offset != len(payload):
        return None, "broker-request-trailing"
    return (sequence, tuple(parts)), None


def _response_frame(sequence, digest, data):
    if len(data) > MAX_MEMBER_BYTES:
        _abort("broker-response-size")
    payload = struct.pack(">Q", sequence) + digest.encode("ascii") + struct.pack(">Q", len(data)) + data
    if len(payload) > MAX_BROKER_RESPONSE_BYTES:
        _abort("broker-response-size")
    return _pack_frame(b"D", payload)


def _set_nonblocking(fd):
    try:
        os.set_blocking(fd, False)
    except BaseException as caught:
        del caught
        return "nonblocking"
    return None


def _child_driver_text():
    return _CHILD_DRIVER


_CHILD_DRIVER = r'''
import builtins
import hashlib
import json
import os
import struct
import sys

MAX_FRAME = 2 * 1024 * 1024 + 131072
MAX_FRAME_READ_CALLS = 64
MAX_FRAME_WRITE_CALLS = 128
MAX_COMPONENTS = 16
MAX_COMPONENT_CHARS = 255
MAX_COMPONENT_BYTES = 255
MAX_MEMBERS = 64
MAX_MEMBER_BYTES = 2 * 1024 * 1024
MAX_BROKER_FRAMES = 128
ENTRY = "bootstrap_main"
_ALLOWED_CODE = None
_ALLOWED_SOURCE = None
_COMPILE_ARMED = False


def _read_exact(size):
    blocks = []
    total = 0
    calls = 0
    while total < size:
        if calls >= MAX_FRAME_READ_CALLS:
            raise RuntimeError("read-budget")
        block = os.read(0, min(65536, size - total))
        calls += 1
        if not block or len(block) > size - total:
            raise RuntimeError("read")
        blocks.append(block)
        total += len(block)
    return b"".join(blocks)


def _frame():
    header = _read_exact(5)
    size = struct.unpack(">I", header[1:])[0]
    if size > MAX_FRAME:
        raise RuntimeError("frame")
    return header[:1], _read_exact(size)


def _send(kind, payload):
    data = kind + struct.pack(">I", len(payload)) + payload
    if len(data) > MAX_FRAME + 5:
        raise RuntimeError("write-size")
    offset = 0
    calls = 0
    while offset < len(data):
        if calls >= MAX_FRAME_WRITE_CALLS:
            raise RuntimeError("write-budget")
        count = os.write(1, data[offset:])
        calls += 1
        if count <= 0 or count > len(data) - offset:
            raise RuntimeError("write")
        offset += count


def _audit(event, args):
    if event == "compile":
        if _COMPILE_ARMED and args and args[0] is _ALLOWED_SOURCE:
            return
        raise RuntimeError("ambient")
    if event == "exec":
        if args and args[0] is _ALLOWED_CODE:
            return
        raise RuntimeError("ambient")
    blocked = (
        "open",
        "os.",
        "socket",
        "subprocess",
        "fork",
        "exec",
        "chdir",
        "listdir",
        "scandir",
        "stat",
        "import",
    )
    if event.startswith(blocked):
        raise RuntimeError("ambient")


class _NullOutput:
    def write(self, value):
        del value
        raise RuntimeError("output")
    def flush(self):
        return None


def _safe_builtins():
    names = (
        "__build_class__", "BaseException", "Exception", "ValueError", "RuntimeError", "TypeError",
        "abs", "all", "any", "bool", "bytes", "dict", "enumerate", "float", "isinstance", "len",
        "list", "max", "memoryview", "min", "object", "range", "set", "sorted", "str", "sum",
        "tuple", "type", "zip",
    )
    return {name: getattr(builtins, name) for name in names}


def _decode_bindings(payload):
    if len(payload) < 2 or len(payload) > MAX_FRAME:
        raise RuntimeError("members")
    count = struct.unpack(">H", payload[:2])[0]
    if count > MAX_MEMBERS:
        raise RuntimeError("members")
    offset = 2
    result = {}
    for _ in range(count):
        if offset >= len(payload):
            raise RuntimeError("members")
        component_count = payload[offset]
        offset += 1
        if component_count == 0 or component_count > MAX_COMPONENTS:
            raise RuntimeError("members")
        path = []
        for _ in range(component_count):
            if offset + 2 > len(payload):
                raise RuntimeError("members")
            size = struct.unpack(">H", payload[offset:offset + 2])[0]
            offset += 2
            if size == 0 or size > MAX_COMPONENT_BYTES or offset + size > len(payload):
                raise RuntimeError("members")
            raw = payload[offset:offset + size]
            offset += size
            part = raw.decode("utf-8")
            if len(part) > MAX_COMPONENT_CHARS or part in (".", "..") or "/" in part or "\\" in part or "\x00" in part:
                raise RuntimeError("members")
            path.append(part)
        if offset + 71 > len(payload):
            raise RuntimeError("members")
        digest = payload[offset:offset + 71].decode("ascii")
        offset += 71
        if len(digest) != 71 or not digest.startswith("sha256:"):
            raise RuntimeError("members")
        if any(char not in "0123456789abcdef" for char in digest[7:]):
            raise RuntimeError("members")
        result[tuple(path)] = digest
    if offset != len(payload) or len(result) != count:
        raise RuntimeError("members")
    return result


def _request_member(expected, sequence, path):
    if type(path) not in (tuple, list) or not path or len(path) > MAX_COMPONENTS:
        raise RuntimeError("request")
    payload = bytearray(struct.pack(">Q", sequence))
    payload.append(len(path))
    for part in path:
        if type(part) is not str or not part or len(part) > MAX_COMPONENT_CHARS:
            raise RuntimeError("request")
        if part in (".", "..") or "/" in part or "\\" in part or "\x00" in part:
            raise RuntimeError("request")
        raw = part.encode("utf-8")
        if not raw or len(raw) > MAX_COMPONENT_BYTES:
            raise RuntimeError("request")
        payload.extend(struct.pack(">H", len(raw)))
        payload.extend(raw)
    if len(payload) > 8192:
        raise RuntimeError("request")
    _send(b"Q", bytes(payload))
    kind, response = _frame()
    if kind != b"D" or len(response) < 87 or len(response) > MAX_MEMBER_BYTES + 87:
        raise RuntimeError("response")
    got_sequence = struct.unpack(">Q", response[:8])[0]
    digest = response[8:79].decode("ascii")
    size = struct.unpack(">Q", response[79:87])[0]
    if got_sequence != sequence or path not in expected or digest != expected[path] or size > MAX_MEMBER_BYTES:
        raise RuntimeError("response")
    data = response[87:]
    if len(data) != size or "sha256:" + hashlib.sha256(data).hexdigest() != digest:
        raise RuntimeError("response")
    return data


def _run():
    expected_kind, expected_payload = _frame()
    if expected_kind != b"E" or len(expected_payload) != 71:
        raise RuntimeError("startup")
    expected_digest = expected_payload.decode("ascii")
    member_kind, member_payload = _frame()
    if member_kind != b"M":
        raise RuntimeError("startup")
    expected_members = _decode_bindings(member_payload)
    bootstrap_kind, bootstrap_payload = _frame()
    if bootstrap_kind != b"B" or len(bootstrap_payload) < 8:
        raise RuntimeError("bootstrap")
    size = struct.unpack(">Q", bootstrap_payload[:8])[0]
    data = bootstrap_payload[8:]
    if size != len(data) or size > MAX_MEMBER_BYTES:
        raise RuntimeError("bootstrap")
    actual_digest = "sha256:" + hashlib.sha256(data).hexdigest()
    if actual_digest != expected_digest:
        raise RuntimeError("bootstrap-digest")
    _send(b"A", actual_digest.encode("ascii") + struct.pack(">Q", size))
    permit_kind, permit_payload = _frame()
    if permit_kind != b"P" or permit_payload:
        raise RuntimeError("permit")
    sys.stdout = _NullOutput()
    sys.stderr = _NullOutput()
    sys.addaudithook(_audit)
    broker_sequence = [0]

    def request_member(path):
        broker_sequence[0] += 1
        if broker_sequence[0] > MAX_BROKER_FRAMES:
            raise RuntimeError("broker-budget")
        return _request_member(expected_members, broker_sequence[0], path)

    namespace = {
        "__name__": "__authenticated_bootstrap__",
        "__builtins__": _safe_builtins(),
        "request_member": request_member,
        "json": json,
        "hashlib": hashlib,
    }
    global _ALLOWED_CODE, _ALLOWED_SOURCE, _COMPILE_ARMED
    _ALLOWED_SOURCE = data
    _COMPILE_ARMED = True
    try:
        code = compile(data, "<authenticated-bootstrap>", "exec", dont_inherit=True)
    finally:
        _COMPILE_ARMED = False
        _ALLOWED_SOURCE = None
    _ALLOWED_CODE = code
    try:
        exec(code, namespace, namespace)
    finally:
        _ALLOWED_CODE = None
    entry = namespace.get(ENTRY)
    if not callable(entry):
        raise RuntimeError("entry")
    entry(request_member)
    _send(b"S", b"")


try:
    _run()
except BaseException as caught:
    try:
        _send(b"F", b"child-failure")
    except BaseException as ignored:
        del ignored
    del caught
    raise SystemExit(17)
'''


def _send_child_frame(state, kind, payload, deadline):
    frame = _pack_frame(kind, payload)
    error = _write_all(
        state, state["stdin_fd"], frame, deadline, max_calls=MAX_CHILD_WRITE_CALLS
    )
    if error is not None:
        _gate(state, error)
        return False
    return True


def _spawn_child(state):
    try:
        child_dir = tempfile.mkdtemp(prefix="veronica-r12-child-")
    except BaseException as caught:
        result = _error("child-dir", caught)
        raise result from None
    state["child_dir"] = child_dir
    try:
        child = subprocess.Popen(
            [sys.executable, "-I", "-S", "-c", _child_driver_text()],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=child_dir,
            env={"LC_CTYPE": "C.UTF-8"},
            close_fds=True,
            start_new_session=True,
        )
    except BaseException as caught:
        result = _error("child-spawn", caught)
        raise result from None
    state["child"] = child
    state["child_streams"] = (child.stdin, child.stdout, child.stderr)
    state["stdin_fd"] = _track(state, child.stdin.fileno(), "child")
    state["stdout_fd"] = _track(state, child.stdout.fileno(), "child")
    state["stderr_fd"] = _track(state, child.stderr.fileno(), "child")
    for fd in (state["stdin_fd"], state["stdout_fd"], state["stderr_fd"]):
        error = _set_nonblocking(fd)
        if error is not None:
            _abort(error)
    return child


def _close_untracked_child_streams(state):
    tracked = {
        fd for fd in (state["stdin_fd"], state["stdout_fd"], state["stderr_fd"]) if fd >= 0
    }
    for stream in state["child_streams"]:
        try:
            fd = stream.fileno()
        except BaseException:
            fd = -1
        if fd in tracked:
            continue
        try:
            stream.close()
        except BaseException as caught:
            del caught
            _gate(state, "child-stream-close")
    state["child_streams"] = ()


def _wait_nonblocking(child, until):
    while True:
        try:
            now = time.monotonic()
        except BaseException:
            return False
        if now >= until:
            return False
        try:
            waited, _ = os.waitpid(child.pid, os.WNOHANG)
        except ChildProcessError:
            return True
        except BaseException:
            return False
        if waited == child.pid:
            return True
        try:
            time.sleep(min(0.01, max(0.0, until - time.monotonic())))
        except BaseException:
            return False


def _drain_pipe(state, key, until, code):
    fd = state[key]
    if fd < 0:
        return False
    total = 0
    calls = 0
    eof = False
    while calls < MAX_PIPE_READ_CALLS:
        try:
            if time.monotonic() >= until:
                break
        except BaseException:
            break
        try:
            block = os.read(fd, min(8192, MAX_CHILD_OUTPUT_BYTES - min(total, MAX_CHILD_OUTPUT_BYTES)))
        except (BlockingIOError, InterruptedError):
            try:
                select.select([fd], [], [], min(0.01, max(0.0, until - time.monotonic())))
            except BaseException:
                break
            calls += 1
            continue
        except BaseException as caught:
            del caught
            _gate(state, "child-output-read")
            break
        calls += 1
        if not block:
            eof = True
            break
        total += len(block)
        _gate(state, code)
        if total >= MAX_CHILD_OUTPUT_BYTES:
            break
    state[key.replace("_fd", "_eof")] = eof
    if not eof:
        _gate(state, "pipe-residue")
    return eof


def _group_gone(child):
    try:
        os.killpg(child.pid, 0)
    except ProcessLookupError:
        return True
    except PermissionError:
        return False
    except OSError as caught:
        result = getattr(caught, "errno", None)
        del caught
        return result == errno.ESRCH
    except BaseException:
        return False
    return False


def _cleanup_child(state, deadline):
    child = state["child"]
    if child is None:
        return
    try:
        term_cutoff = deadline - TERM_RESERVE_SECONDS
        kill_cutoff = deadline - KILL_RESERVE_SECONDS
        reap_cutoff = deadline - REAP_RESERVE_SECONDS
        try:
            alive = child.poll() is None
        except BaseException as caught:
            del caught
            _gate(state, "child-poll")
            alive = True
        if alive:
            try:
                if time.monotonic() >= term_cutoff:
                    _gate(state, "deadline-cleanup")
                os.killpg(child.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            except BaseException as caught:
                del caught
                _gate(state, "child-term")
            if not _wait_nonblocking(child, kill_cutoff):
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                except BaseException as caught:
                    del caught
                    _gate(state, "child-kill")
                if not _wait_nonblocking(child, reap_cutoff):
                    _gate(state, "child-residue")
            else:
                state["child_reaped"] = True
        else:
            state["child_reaped"] = True
        try:
            if child.poll() is None:
                _gate(state, "child-residue")
        except BaseException as caught:
            del caught
            _gate(state, "child-poll")
        if not state["child_reaped"]:
            _gate(state, "child-residue")
        _drain_pipe(state, "stdout_fd", reap_cutoff, "child-output")
        _drain_pipe(state, "stderr_fd", reap_cutoff, "child-output")
        if not _group_gone(child):
            _gate(state, "process-group-residue")
        _close_fd(state, state["stdin_fd"])
        _close_fd(state, state["stdout_fd"])
        _close_fd(state, state["stderr_fd"])
        _close_untracked_child_streams(state)
    except BaseException as caught:
        del caught
        _gate(state, "cleanup-error")


def _remove_child_dir(state):
    path = state["child_dir"]
    if not path:
        return
    try:
        os.rmdir(path)
    except BaseException as caught:
        del caught
        _gate(state, "child-dir-cleanup")
    state["child_dir"] = None


def _run_child(state, context, bootstrap_bytes, deadline):
    work_cutoff = deadline - TERM_RESERVE_SECONDS
    _spawn_child(state)
    expected = context["bootstrap_digest"].encode("ascii")
    if not _send_child_frame(state, b"E", expected, work_cutoff):
        return
    if not _send_child_frame(state, b"M", _encode_bindings(context["member_bindings"]), work_cutoff):
        return
    payload = struct.pack(">Q", len(bootstrap_bytes)) + bootstrap_bytes
    if not _send_child_frame(state, b"B", payload, work_cutoff):
        return
    kind, ack, error = _read_frame(
        state,
        state["stdout_fd"],
        work_cutoff,
        extra_fd=state["stderr_fd"],
        max_calls=MAX_CHILD_READ_CALLS,
    )
    if error is not None:
        _gate(state, error)
        return
    if kind != b"A" or len(ack) != 79:
        _gate(state, "bootstrap-ack")
        return
    ack_digest = ack[:71]
    ack_size = struct.unpack(">Q", ack[71:])[0]
    if ack_digest != expected or ack_size != len(bootstrap_bytes):
        _gate(state, "bootstrap-ack-mismatch")
        return
    if not _send_child_frame(state, b"P", b"", work_cutoff):
        return
    sequence = 0
    while state["first_gate"] is None:
        try:
            if time.monotonic() >= work_cutoff:
                _gate(state, "deadline-work")
                return
        except BaseException as caught:
            del caught
            _gate(state, "clock")
            return
        if state["broker_frames"] >= MAX_BROKER_FRAMES:
            _gate(state, "broker-frame-budget")
            return
        kind, payload, error = _read_frame(
            state,
            state["stdout_fd"],
            work_cutoff,
            extra_fd=state["stderr_fd"],
            max_calls=MAX_BROKER_READ_CALLS,
        )
        if error is not None:
            _gate(state, error)
            return
        state["broker_frames"] += 1
        if kind == b"Q":
            request, error = _parse_request(payload)
            if error is not None:
                _gate(state, error)
                return
            request_sequence, path = request
            sequence += 1
            if request_sequence != sequence:
                _gate(state, "broker-sequence")
                return
            expected_digest = None
            for bound_path, bound_digest in context["member_bindings"]:
                if bound_path == path:
                    expected_digest = bound_digest
                    break
            if expected_digest is None:
                _gate(state, "broker-path")
                return
            try:
                data, digest, _ = _read_member(state["root_fd"], path, MAX_MEMBER_BYTES, state, "broker-member")
            except LauncherError as caught:
                _gate(state, caught.code)
                del caught
                return
            if digest != expected_digest:
                _gate(state, "broker-digest")
                return
            frame = _response_frame(request_sequence, digest, data)
            if not _send_child_frame(state, frame[:1], frame[5:], work_cutoff):
                return
        elif kind == b"S" and not payload:
            state["terminal_seen"] = True
            return
        elif kind == b"F":
            _gate(state, "child-failure")
            return
        else:
            _gate(state, "child-protocol")
            return


def _launch_impl(context_value, deadline):
    state = _new_state()
    result = None
    try:
        context, error = _validate_context(context_value)
        if error is not None:
            _abort(error)
        try:
            if time.monotonic() >= deadline:
                _abort("deadline-entry")
        except BaseException as caught:
            del caught
            _abort("clock")
        root_fd = _open_root(context["repository_root"], state)
        bootstrap_bytes, digest, calls = _read_member(root_fd, context["bootstrap_path"], MAX_BOOTSTRAP_BYTES, state, "bootstrap")
        state["bootstrap_read_calls"] = calls
        if digest != context["bootstrap_digest"]:
            _abort("bootstrap-digest")
        try:
            if time.monotonic() >= deadline - TERM_RESERVE_SECONDS:
                _abort("deadline-work")
        except BaseException as caught:
            del caught
            _abort("clock")
        _run_child(state, context, bootstrap_bytes, deadline)
        if state["first_gate"] is None:
            if not state["terminal_seen"]:
                _abort("unexpected-result")
            try:
                current = os.fstat(root_fd)
            except BaseException as caught:
                result = None
                _gate(state, "root-fstat")
            else:
                if (current.st_dev, current.st_ino, current.st_nlink) != state["root_identity"]:
                    _abort("root-identity")
                result = LauncherResult(
                    None,
                    state["bootstrap_read_calls"],
                    state["root_close_count"],
                    state["intermediate_close_count"],
                    state["final_close_count"],
                    state["child_close_count"],
                )
    except LauncherError as caught:
        _gate(state, caught.code)
        del caught
    except (KeyboardInterrupt, SystemExit) as caught:
        _gate(state, "interrupt")
        del caught
    except BaseException as caught:
        _gate(state, "internal-error")
        del caught
    finally:
        _cleanup_child(state, deadline)
        _close_fd(state, state["root_fd"])
        _remove_child_dir(state)
        for fd in tuple(state["opened"]):
            if fd not in state["closed"]:
                _gate(state, "descriptor-residue")
    if state["first_gate"] is not None:
        return None, state["first_gate"]
    if result is None:
        return None, "unexpected-result"
    return result, None


def launch(context, deadline_seconds):
    start = time.monotonic()
    seconds, deadline_error = _deadline_value(deadline_seconds)
    deadline = start + (seconds if seconds is not None else 0.0)
    if deadline_error is not None:
        raise LauncherError(deadline_error) from None
    result, error = _launch_impl(context, deadline)
    if error is not None:
        raise LauncherError(error) from None
    return result


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if type(argv) not in (tuple, list) or len(argv) != 0:
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
