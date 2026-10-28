"""Fail-closed assets static inspection; default invocation is offline.

The code never runs downloaded executables. A native Zstandard wheel may be
imported only by the reviewed second-stage sandbox worker. The resulting
records are evidence for human review, never an automatic qualification.
"""

import argparse
import base64
import binascii
import csv
import ctypes
import email.parser
import fcntl
import gzip
import hashlib
import io
import json
import os
import platform
import plistlib
import re
import resource
import selectors
import shutil
import stat
import subprocess
import sys
import tempfile
import traceback
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LOCKS = HERE / "LOCKS.json"
LOCKS_SHA256 = "79d24b844b1e3f389df1404cd8871d22d81f80871be0c78a1c559c501eb6e9bb"
PYTHON = Path("/Applications/Xcode.app/Contents/Developer/Library/Frameworks/Python3.framework/Versions/3.9/bin/python3")
SANDBOX = Path("/usr/bin/sandbox-exec")
SCRATCH_ROOT = ROOT / "feasibility/tf00"
CHUNK = 1 << 20
MACHO = frozenset((b"\xfe\xed\xfa\xce", b"\xce\xfa\xed\xfe", b"\xfe\xed\xfa\xcf", b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca", b"\xca\xfe\xba\xbf", b"\xbf\xba\xfe\xca"))
DECODER_RESULT = ROOT / "feasibility/tf00/t2_t3_prebuilt_supplement_v3/DECODER_RESULT.md"
FINAL_RESULT = HERE / "RESULT.md"
WHEEL_RESULT = HERE / "WHEEL_RECOVERY_RESULT.md"
PLAN = ROOT / "plans/TF00_T2_T3_PAX_PARSER_CORRECTION.md"
INCIDENT_RESULT = ROOT / "feasibility/tf00/t2_t3_prebuilt_supplement_v4/RESULT.md"
SLOT_COUNT = 22
SLOT_BYTES = 16 << 20


class Halt(Exception):
    pass


class WorkerFailure(Halt):
    def __init__(self, diagnostic):
        self.diagnostic = diagnostic
        super().__init__("worker-exit:" + str(diagnostic["returncode"]) + ":" + diagnostic["phase"])


def worker_phase(name):
    print("WORKER_PHASE:" + name, file=sys.stderr, flush=True)


def worker_diagnostic(code, stdout, stderr, lock):
    phases = re.findall(rb"(?m)^WORKER_PHASE:([a-z0-9-]{1,64})$", stderr)
    limits = lock["diagnostics"]
    return {"returncode": code, "phase": phases[-1].decode("ascii") if phases else "unknown",
            "stderr_bytes": len(stderr), "stderr_sha256": hashlib.sha256(stderr).hexdigest(),
            "stderr_tail": bytes(stderr[-limits["stderr_tail_bytes"]:]).decode("utf-8", "replace"),
            "stdout_bytes": len(stdout), "stdout_sha256": hashlib.sha256(stdout).hexdigest(),
            "stdout_tail": bytes(stdout[-limits["stdout_tail_bytes"]:]).decode("utf-8", "replace")}



def require(condition, code):
    if not condition:
        raise Halt(code)


def digest_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def scratch_usage(root):
    total = 0
    for base, directories, files in os.walk(root, followlinks=False):
        for name in directories + files:
            item = Path(base) / name
            info = item.lstat()
            require(not stat.S_ISLNK(info.st_mode), "scratch-symlink")
            if stat.S_ISREG(info.st_mode):
                total += info.st_size
    return total


def load_locks():
    require(digest_file(LOCKS) == LOCKS_SHA256, "lock-drift")
    data = json.loads(LOCKS.read_text(encoding="utf-8"))
    require(data.get("schema") == "tf00-t2-t3-prebuilt-supplement-v9", "lock-schema")
    ids = [x.get("id") for x in data["artifacts"]]
    require(ids == ["decoder_wheel", "decoder_sdist", "python_full", "cli", "protobuf"], "lock-artifact-order")
    require(sum(x["bytes"] for x in data["artifacts"]) == 99686503, "lock-byte-total")
    for item in data["artifacts"]:
        require(re.fullmatch(r"[0-9a-f]{64}", item["sha256"]), "lock-digest")
        require(item["phase"] in ("decoder", "assets"), "lock-phase")
    require(data["caps"]["zstd_window_bytes"] == data["archive_window_bytes"] == 134217728, "lock-window")
    require(data["caps"]["rss_sample_interval_ms"] == 50 and
            data["caps"]["sampler_response_ms"] == 30 and
            data["caps"]["sampler_ready_seconds"] == 2 and
            data["caps"]["sampler_output_each"] == 1024, "sampler-budget")
    worker_inputs = sum(x["bytes"] for x in data["artifacts"][2:]) + data["artifacts"][0]["bytes"]
    require(worker_inputs + data["caps"]["decoder_expanded"] + data["caps"]["worker_file_output"] +
            SLOT_COUNT * SLOT_BYTES + (2 << 20) <= data["caps"]["scratch"], "hard-scratch-envelope")
    return data


def check_inputs(lock):
    inputs = lock["inputs"]
    require(Path(inputs["repository_root"]).resolve() == ROOT.resolve(), "repository-root-drift")
    require(digest_file(ROOT / inputs["recovery_result"]) == inputs["recovery_sha256"], "recovery-drift")
    require(digest_file(ROOT / inputs["runtime_lock"]) == inputs["runtime_sha256"], "runtime-drift")
    require(digest_file(ROOT / inputs["decoder_result"]) == inputs["decoder_result_sha256"], "decoder-result-drift")
    require(digest_file(inputs["dyld_profile"]) == inputs["dyld_profile_sha256"], "dyld-profile-drift")
    require(digest_file(ROOT / inputs["incident_result"]) == inputs["incident_result_sha256"], "incident-drift")
    for path, expected in lock["reference_files"].items():
        require(digest_file(ROOT / path) == expected, "reference-drift")
    require(PYTHON.is_file() and SANDBOX.is_file(), "host-tool-missing")
    check_host(lock)
    for tool in lock["static_tools"].values():
        require(Path(tool["path"]).is_file() and digest_file(tool["path"]) == tool["sha256"], "static-tool-drift")


def safe_https(url):
    item = urllib.parse.urlsplit(url)
    require(item.scheme == "https" and item.hostname and not item.username and not item.password and not item.fragment and item.port in (None, 443), "unsafe-url")
    return item


class RedirectPolicy(urllib.request.HTTPRedirectHandler):
    def __init__(self, rule):
        super().__init__()
        self.rule, self.seen = rule, 0

    def redirect_request(self, request, fp, code, msg, headers, newurl):
        target = safe_https(newurl)
        self.seen += 1
        require(self.seen <= self.rule["redirect_hops"], "redirect-count")
        require(target.hostname in self.rule["redirect_hosts"], "redirect-host")
        return super().redirect_request(request, fp, code, msg, headers, newurl)


def open_public(rule):
    safe_https(rule["url"])
    return urllib.request.build_opener(urllib.request.ProxyHandler({}), RedirectPolicy(rule))


class RequestLedger:
    """Persist attempts before opening sockets, including partial/failed bodies.

    A persisted started result is the one-shot marker. A crash leaves an
    incomplete request, never permission to retry it. Counts are logical
    requests; allowed artifact redirect hops are within the same request.
    """
    def __init__(self, lock, phase, path, record, budget):
        self.lock, self.phase, self.path = lock, phase, path
        self.record, self.budget = record, budget
        self.claim = {}
        self.record["network"] = {"phase": phase, "requests": [], "counts": {}}
        self.record["budgets"] = budget

    def persist(self):
        counts = {}
        for kind in ("metadata", "artifact", "advisory"):
            entries = [x for x in self.record["network"]["requests"] if x["kind"] == kind]
            counts[kind] = {"attempts": len(entries), "successes": sum(x["state"] == "succeeded" for x in entries),
                            "bytes": sum(x["bytes"] for x in entries)}
        self.record["network"]["counts"] = counts
        write_result(self.path, self.record, self.lock["caps"]["final_result"], claim=self.claim)

    def begin(self, kind, url):
        rules = [x for x in self.lock["network"] if x["phase"] == self.phase and x["kind"] == kind and x["url"] == url]
        require(len(rules) == 1, "network-route")
        rule = rules[0]
        entries = self.record["network"]["requests"]
        require(sum(x["url"] == url for x in entries) < rule["max_requests"], "network-request-cap")
        if kind == "advisory":
            require(self.budget["advisory_requests"] < self.lock["caps"]["advisory_requests"], "advisory-request-cap")
            self.budget["advisory_requests"] += 1
        entry = {"kind": kind, "method": rule["method"], "url": url, "state": "attempted", "bytes": 0}
        entries.append(entry)
        self.persist()  # Failure here must prevent the actual request.
        return rule, entry

    def consume(self, entry, block):
        entry["bytes"] += len(block)
        field = {"metadata": "metadata", "artifact": "transfer", "advisory": "advisory_bytes"}[entry["kind"]]
        self.budget[field] += len(block)
        self.persist()  # Count even bytes which subsequently fail a cap.
        cap = {"metadata": "metadata_total", "artifact": "transfer_total", "advisory": "advisory_total"}[entry["kind"]]
        require(self.budget[field] <= self.lock["caps"][cap], "network-total-cap")

    def finish(self, entry, error=None):
        entry["state"] = "failed" if error else "succeeded"
        if error:
            entry["reason"] = type(error).__name__ + ":" + str(error)[:200]
        self.persist()


def read_http(response, maximum, deadline, ledger, entry, sink=None):
    chunks, used = [], 0
    while True:
        require(time.monotonic() <= deadline, "response-time")
        # read1 returns received bytes instead of hiding partial data in a
        # large buffered read when a later transport read fails.
        reader = getattr(response, "read1", response.read)
        try:
            block = reader(min(CHUNK, maximum - used + 1))
        except __import__("http.client", fromlist=["IncompleteRead"]).IncompleteRead as exc:
            ledger.consume(entry, exc.partial)
            raise
        if block:
            used += len(block)
            ledger.consume(entry, block)
        require(time.monotonic() <= deadline, "response-time")
        require(used <= maximum, "response-size")
        if not block:
            return used if sink else b"".join(chunks)
        if sink:
            sink(block)
        else:
            chunks.append(block)


def request_body(url, kind, lock, ledger, deadline=None, body=None, maximum=None, sink=None):
    caps = lock["caps"]
    start = time.monotonic()
    timeout = caps["transfer_each_seconds"] if kind == "artifact" else caps["metadata_seconds"]
    end = min(start + timeout, deadline if deadline is not None else float("inf"))
    require(start < end, "request-deadline")
    rule, entry = ledger.begin(kind, url)
    headers = {"User-Agent": "Veronica-T2T3-supplement-v9", "Accept": "application/octet-stream" if kind == "artifact" else "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=body, headers=headers, method=rule["method"])
    try:
        with open_public(rule).open(request, timeout=min(15, end - time.monotonic())) as response:
            require(response.status == 200, "response-status")
            final_url = response.geturl()
            require(final_url == url or (rule["redirect_hops"] and safe_https(final_url).hostname in rule["redirect_hosts"]), "response-url")
            raw = read_http(response, maximum, end, ledger, entry, sink)
    except BaseException as exc:
        ledger.finish(entry, exc)
        raise
    # Caller marks success only after JSON/schema or exact artifact validation.
    return raw, entry


def metadata(url, lock, budget, deadline=None, *, ledger):
    raw, entry = request_body(url, "metadata", lock, ledger, deadline, maximum=lock["caps"]["metadata_each"])
    try:
        data = json.loads(raw)
        require(isinstance(data, dict), "metadata-json")
    except BaseException as exc:
        ledger.finish(entry, exc)
        raise
    ledger.finish(entry)
    return data


def verify_publisher(lock, phase, budget, deadline=None, *, ledger):
    selected = lock["artifacts"][:1] if phase == "wheel-recovery" else lock["artifacts"][2:]
    require(phase in ("wheel-recovery", "assets"), "publisher-phase")
    records = {x["api"]: None for x in selected}
    for url in records:
        records[url] = metadata(url, lock, budget, deadline, ledger=ledger)
    for item in selected:
        record = records[item["api"]]
        if safe_https(item["api"]).hostname == "pypi.org":
            matches = [x for x in record.get("urls", []) if x.get("filename") == item["name"]]
            require(len(matches) == 1, "publisher-asset-count")
            observed = matches[0]
            require(observed.get("size") == item["bytes"] and observed.get("digests", {}).get("sha256") == item["sha256"] and observed.get("url") == item["url"] and observed.get("yanked") is False, "publisher-drift")
        else:
            matches = [x for x in record.get("assets", []) if x.get("name") == item["name"]]
            require(len(matches) == 1, "publisher-asset-count")
            observed = matches[0]
            require(observed.get("size") == item["bytes"] and observed.get("digest") == "sha256:" + item["sha256"] and observed.get("browser_download_url") == item["url"], "publisher-drift")
    if phase == "wheel-recovery":
        release = metadata(lock["decoder_release_api"], lock, budget, deadline, ledger=ledger)
        for item in selected:
            matches = [x for x in release.get("assets", []) if x.get("name") == item["name"]]
            require(len(matches) == 1 and matches[0].get("size") == item["bytes"] and matches[0].get("digest") == "sha256:" + item["sha256"], "decoder-dual-digest")
        tag = metadata(lock["decoder_tag_api"], lock, budget, deadline, ledger=ledger)
        require(tag.get("object", {}).get("type") == "commit" and tag.get("object", {}).get("sha") == lock["decoder_tag_commit"], "decoder-tag")


def fetch_once(item, destination, lock, budget, phase_deadline, *, ledger):
    caps = lock["caps"]
    require(not destination.exists() and not destination.is_symlink(), "artifact-target")
    require(budget["transfer"] + item["bytes"] <= caps["transfer_total"], "transfer-total")
    require(scratch_usage(destination.parent) + item["bytes"] <= caps["scratch"], "scratch-cap")
    fd = os.open(str(destination), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
    identity = os.fstat(fd)
    h, entry = hashlib.sha256(), None
    try:
        with os.fdopen(fd, "wb") as out:
            def sink(block):
                out.write(block)
                h.update(block)
            count, entry = request_body(item["url"], "artifact", lock, ledger, phase_deadline,
                                        maximum=item["bytes"], sink=sink)
            out.flush()
            os.fsync(out.fileno())
        require(count == item["bytes"] and h.hexdigest() == item["sha256"], "artifact-digest")
        ledger.finish(entry)
    except BaseException as exc:
        if destination.exists() or destination.is_symlink():
            observed = destination.lstat()
            require((observed.st_dev, observed.st_ino) == (identity.st_dev, identity.st_ino) and
                    stat.S_ISREG(observed.st_mode) and observed.st_nlink == 1, "partial-identity")
            destination.unlink()
        require(not destination.exists() and not destination.is_symlink(), "partial-cleanup")
        ledger.record["partial_cleanup"] = "verified-absent"
        if entry is not None:
            ledger.finish(entry, exc)
        else:
            ledger.persist()
        raise
    return {"name": item["name"], "bytes": count, "sha256": h.hexdigest(), "url": item["url"]}


def archive_name(name, cap):
    require(isinstance(name, str) and 0 < len(name.encode("utf-8")) <= cap, "archive-path-size")
    require("\0" not in name and "\\" not in name and not name.startswith("/"), "archive-path")
    parts = name.rstrip("/").split("/")
    require(all(x not in ("", ".", "..") for x in parts), "archive-traversal")
    return "/".join(parts)


def archive_link(path, target, cap):
    require(isinstance(target, str) and 0 < len(target.encode("utf-8")) <= cap, "archive-link-size")
    require("\0" not in target and "\\" not in target and not target.startswith("/"), "archive-link")
    stack = path.split("/")[:-1]
    for part in target.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            require(bool(stack), "archive-link-escape")
            stack.pop()
        else:
            stack.append(part)
    return target


def recovery_scan(lock, artifact):
    source = (ROOT / lock["inputs"]["recovery_result"]).read_text(encoding="utf-8")
    match = re.fullmatch(r"[\s\S]*?```json\n([\s\S]*?)\n```[\s\S]*", source)
    require(match is not None, "recovery-shape")
    data = json.loads(match.group(1))
    matches = [x for x in data["scan"] if x["artifact"] == artifact]
    require(len(matches) == 1, "recovery-artifact")
    return matches[0]


def compare_projection(actual, expected, cap):
    want = {x["path"]: x for x in expected}
    got = {x["path"]: x for x in actual}
    mismatches = []
    for path in sorted(want.keys() | got.keys()):
        if want.get(path) != got.get(path):
            mismatches.append({"path": path, "expected": want.get(path), "actual": got.get(path)})
            require(len(mismatches) <= cap["mismatch_count"] and len(json.dumps(mismatches).encode()) <= cap["mismatch_bytes"], "projection-mismatch-cap")
    require(not mismatches, "projection-mismatch:" + str(len(mismatches)))
    return {"members": len(actual), "sha256": hashlib.sha256(json.dumps(actual, sort_keys=True, separators=(",", ":")).encode()).hexdigest()}


def install_only_projection(manifest, identity, lock):
    """Apply the locked publisher conversion to already prefix-renamed entries."""
    rules = lock["install_only_projection"]
    require(isinstance(identity, dict) and isinstance(identity.get("python_paths"), dict) and
            identity["python_paths"].get("stdlib") == rules["stdlib"], "projection-stdlib")
    packages = identity.get("python_stdlib_test_packages")
    require(isinstance(packages, list) and len(packages) <= 128 and
            all(isinstance(p, str) and re.fullmatch(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*", p) for p in packages),
            "projection-test-packages")
    require(len(set(packages)) == len(packages), "projection-test-packages-duplicate")
    stdlib = "python/" + rules["stdlib"][len("install/"):]
    prefixes = [stdlib + "/" + p.replace(".", "/") + "/" for p in packages]
    build = identity.get("build_info")
    require(isinstance(build, dict) and isinstance(build.get("extensions"), dict), "projection-extensions")
    drop_paths = set()
    for extension in rules["drop_extensions"]:
        variants = build["extensions"].get(extension, [])
        require(isinstance(variants, list) and len(variants) <= 128, "projection-extension-shape")
        for variant in variants:
            require(isinstance(variant, dict), "projection-extension-shape")
            path = variant.get("shared_lib")
            if path is None:
                continue
            require(isinstance(path, str) and path.startswith("install/") and
                    archive_name(path, lock["caps"]["path_bytes"]) == path, "projection-shared-lib-path")
            path = "python/" + path[len("install/"):]
            require(path not in drop_paths, "projection-shared-lib-duplicate")
            drop_paths.add(path)
    kept, excluded = [], []
    for item in manifest:
        path = item["path"]
        reason = ("libpython-static" if "/libpython" in path and path.endswith(".a") else
                  "stdlib-test-package" if any(path.startswith(p) for p in prefixes) else
                  "test-extension" if path in drop_paths else None)
        if reason:
            excluded.append({"path": path, "rule": reason})
        else:
            kept.append(item)
    return kept, {"source_sha256": rules["source_sha256"], "before": len(manifest), "retained": len(kept),
                  "excluded_count": len(excluded), "exclusions": excluded}


class CountedReader:
    def __init__(self, source, maximum, deadline):
        self.source, self.maximum, self.deadline, self.count = source, maximum, deadline, 0

    def read(self, size):
        require(0 <= size <= CHUNK, "read-chunk")
        require(time.monotonic() <= self.deadline, "archive-time")
        data = self.source.read(size)
        require(time.monotonic() <= self.deadline, "archive-time")
        self.count += len(data)
        require(self.count <= self.maximum, "archive-expanded")
        return data

    def exact(self, size):
        out = bytearray()
        while len(out) < size:
            block = self.read(min(CHUNK, size - len(out)))
            require(bool(block), "archive-truncated")
            out.extend(block)
        return bytes(out)


def tar_number(field):
    require(field and not field[0] & 0x80, "tar-number-encoding")
    text = field.rstrip(b"\0 ").lstrip(b" ")
    require(not text or re.fullmatch(rb"[0-7]+", text), "tar-number")
    return int(text or b"0", 8)


def pax_parse(raw):
    values = {}
    index = 0
    while index < len(raw):
        space = raw.find(b" ", index)
        require(space > index and re.fullmatch(rb"[0-9]+", raw[index:space]), "pax-record")
        length = int(raw[index:space])
        require(length > 0 and index + length <= len(raw), "pax-length")
        item = raw[space + 1:index + length]
        require(item.endswith(b"\n") and b"=" in item, "pax-item")
        key, value = item[:-1].split(b"=", 1)
        require(key in (b"path", b"linkpath", b"size", b"mtime", b"uid", b"gid", b"uname", b"gname", b"atime", b"ctime", b"SCHILY.devmajor", b"SCHILY.devminor"), "pax-unsupported")
        key = key.decode("ascii")
        require(key not in values, "pax-duplicate")
        values[key] = value.decode("utf-8", "strict")
        index += length
    return values


def license_path(name):
    parts = name.lower().split("/")
    base = parts[-1]
    return any(part in ("licenses", "licences") for part in parts[:-1]) or bool(
        re.match(r"^(license|licence|copying|notice|copyright)([._-]|$)", base))


class SlotWriter:
    def __init__(self, root, next_slot):
        self.root, self.next_slot, self.parts = root, next_slot, []
        self.stream = None
        self.length = 0
        self.digest = hashlib.sha256()

    def _open(self):
        require(self.next_slot < SLOT_COUNT, "native-slot-count")
        path = self.root / ("native-slot-" + str(self.next_slot).zfill(2))
        fd = os.open(str(path), os.O_RDWR | getattr(os, "O_NOFOLLOW", 0))
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size == 0, "native-slot-type")
        self.stream = os.fdopen(fd, "r+b")
        self.path = path
        self.next_slot += 1

    def _close(self):
        if self.stream is not None:
            self.stream.flush()
            self.stream.close()
            self.parts.append({"file": str(self.path), "bytes": self.length, "sha256": self.digest.hexdigest()})
            self.stream = None
            self.length = 0
            self.digest = hashlib.sha256()

    def write(self, block):
        offset = 0
        while offset < len(block):
            if self.stream is None:
                self._open()
            room = SLOT_BYTES - self.length
            piece = block[offset:offset + room]
            self.stream.write(piece)
            self.digest.update(piece)
            self.length += len(piece)
            offset += len(piece)
            if self.length == SLOT_BYTES:
                self._close()

    def finish(self):
        self._close()
        return self.parts, self.next_slot


def native_filename(label, index):
    require(label in ("generic", "decoder", "cli", "protobuf"), "native-label")
    return "native-" + label + "-" + str(index).zfill(5)


def scan_tar(source, caps, *, full=False, prefix="", capture=None, extract_root=None, detect_native=False, slot_mode=False, native_label="generic", deadline=None):
    """Read tar sequentially; every decompressed byte and extension is counted."""
    deadline = min(time.monotonic() + caps["phase_seconds"], deadline or float("inf"))
    reader = CountedReader(source, caps["full_expanded"] if full else caps["decoder_expanded"], deadline)
    entries, seen, licenses, extracted, non_install_native = [], set(), [], [], []
    pax_global, pax_next, pax_bytes = {}, {}, 0
    pax_counts = {"extension_headers": 0, "records": 0, "path_overrides_applied": 0,
                  "linkpath_overrides_applied": 0, "equal_size_checks": 0}
    capture = capture or {}
    held = {}
    members, zero, next_slot = 0, 0, 0
    while True:
        header = reader.read(512)
        if header and len(header) < 512:
            header += reader.exact(512 - len(header))
        require(len(header) in (0, 512), "tar-header-truncated")
        if not header:
            require(zero >= 2, "tar-missing-end")
            break
        if header == b"\0" * 512:
            zero += 1
            continue
        require(zero == 0, "tar-after-end")
        chk = tar_number(header[148:156])
        require(sum(header[:148] + b"        " + header[156:]) == chk, "tar-checksum")
        name = header[:100].split(b"\0", 1)[0]
        if header[345:500].split(b"\0", 1)[0]:
            name = header[345:500].split(b"\0", 1)[0] + b"/" + name
        size = tar_number(header[124:136])
        kind = header[156:157]
        link = header[157:257].split(b"\0", 1)[0]
        pad = (512 - size % 512) % 512
        if kind in (b"x", b"g"):
            require(size <= caps["pax_each"], "pax-each")
            pax_bytes += size
            require(pax_bytes <= caps["pax_total"], "pax-total")
            values = pax_parse(reader.exact(size))
            pax_counts["extension_headers"] += 1
            pax_counts["records"] += len(values)
            reader.exact(pad)
            if kind == b"g":
                pax_global.update(values)
            else:
                require(not pax_next, "pax-pending")
                pax_next = values
            continue
        members += 1
        require(members <= (caps["full_members"] if full else caps["decoder_members"]), "tar-member-count")
        params = {**pax_global, **pax_next}
        pax_next = {}
        require("size" not in params or int(params["size"]) == size, "pax-size")
        pax_counts["path_overrides_applied"] += int("path" in params)
        pax_counts["linkpath_overrides_applied"] += int("linkpath" in params)
        pax_counts["equal_size_checks"] += int("size" in params)
        name = params.get("path", name.decode("utf-8", "strict"))
        link = params.get("linkpath", link.decode("utf-8", "strict"))
        name = archive_name(name, caps["path_bytes"])
        require(size <= (caps["full_member"] if full else caps["decoder_member"]), "tar-member-size")
        require(name not in seen, "tar-duplicate")
        seen.add(name)
        require(kind in (b"0", b"\0", b"5", b"2"), "tar-unsafe-type")
        if kind == b"5":
            require(size == 0, "tar-directory-data")
            item = {"path": name, "kind": "directory"}
        elif kind == b"2":
            require(size == 0, "tar-link-data")
            item = {"path": name, "kind": "symlink", "target": archive_link(name, link, caps["path_bytes"])}
        else:
            item = {"path": name, "kind": "regular", "bytes": size}
        wanted = name in capture or license_path(name) or name.endswith("/PYTHON.json")
        limit = caps["python_json"] if name.endswith("/PYTHON.json") else caps["license_each"] if license_path(name) else capture.get(name, 0)
        if wanted:
            require(kind in (b"0", b"\0") and size <= limit, "captured-file-size")
        destination = None
        binary = None
        slot_writer = None
        native_magic = False
        h = hashlib.sha256()
        chunks = []
        left = size
        try:
            while left:
                block = reader.exact(min(CHUNK, left))
                if left == size and detect_native and extract_root and block[:4] in MACHO:
                    native_magic = True
                    require(kind in (b"0", b"\0"), "extract-type")
                    if prefix and not name.startswith(prefix):
                        pass
                    elif slot_mode:
                        slot_writer = SlotWriter(extract_root, next_slot)
                    else:
                        require(scratch_usage(extract_root) + size <= caps["scratch"], "scratch-cap")
                        destination = extract_root / native_filename(native_label, len(extracted))
                        binary = open(destination, "xb")
                h.update(block)
                if wanted:
                    chunks.append(block)
                if slot_writer:
                    slot_writer.write(block)
                elif binary:
                    binary.write(block)
                left -= len(block)
        finally:
            if binary:
                binary.close()
        reader.exact(pad)
        if item["kind"] == "regular":
            item["sha256"] = h.hexdigest()
        if native_magic and prefix and not name.startswith(prefix):
            non_install_native.append({"path": name, "bytes": size, "sha256": h.hexdigest()})
        if wanted:
            value = b"".join(chunks)
            if license_path(name):
                licenses.append({"path": name, "bytes": len(value), "sha256": h.hexdigest(), "text": value.decode("utf-8", "replace")})
                require(len(licenses) <= caps["license_count"] and sum(x["bytes"] for x in licenses) <= caps["license_total"], "licenses-total")
            else:
                held[name] = value
        projected_name = "python/" + name[len(prefix):] if prefix and name.startswith(prefix) else name
        if slot_writer:
            parts, next_slot = slot_writer.finish()
            extracted.append({"path": projected_name, "parts": parts, "bytes": size, "sha256": h.hexdigest()})
        elif destination:
            extracted.append({"path": projected_name, "file": str(destination), "bytes": size, "sha256": h.hexdigest()})
        if prefix and name.startswith(prefix):
            item["path"] = projected_name
            entries.append(item)
        elif not prefix:
            entries.append(item)
    require(not pax_next, "pax-orphan")
    return {"manifest": entries, "licenses": licenses, "captured": held, "extracted": extracted,
            "non_install_native": non_install_native, "members": members, "expanded": reader.count,
            "pax": pax_counts}


def scan_zip(path, caps, *, decoder=False, capture=None, extract_root=None, detect_native=False, native_label="generic", deadline=None):
    entries, seen, licenses, held, extracted = [], set(), [], {}, []
    maximum = caps["decoder_expanded"] if decoder else caps["full_expanded"]
    each = caps["decoder_member"] if decoder else caps["full_member"]
    count = 0
    capture = capture or {}
    with zipfile.ZipFile(path) as archive:
        info = archive.infolist()
        require(len(info) <= (caps["decoder_members"] if decoder else caps["full_members"]), "zip-member-count")
        for member in info:
            require(deadline is None or time.monotonic() <= deadline, "zip-time")
            name = archive_name(member.filename, caps["path_bytes"])
            require(name not in seen and member.file_size <= each, "zip-member")
            seen.add(name)
            mode = member.external_attr >> 16
            require(not stat.S_ISLNK(mode) and not (mode and stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR)), "zip-type")
            count += member.file_size
            require(count <= maximum, "zip-expanded")
            if member.is_dir():
                require(member.file_size == 0, "zip-directory-data")
                entries.append({"path": name, "kind": "directory"})
                continue
            limit = caps["license_each"] if license_path(name) else capture.get(name, 0)
            wanted = bool(limit)
            require(not wanted or member.file_size <= limit, "zip-capture-size")
            with archive.open(member) as probe:
                magic = probe.read(4)
            extract = bool(extract_root and detect_native and magic in MACHO)
            destination = None
            if extract:
                require(scratch_usage(extract_root) + member.file_size <= caps["scratch"], "scratch-cap")
                destination = extract_root / native_filename(native_label, len(extracted))
            h, chunks = hashlib.sha256(), []
            total = 0
            with archive.open(member) as stream, (open(destination, "xb") if destination else io.BytesIO()) as binary:
                while True:
                    require(deadline is None or time.monotonic() <= deadline, "zip-time")
                    block = stream.read(CHUNK)
                    require(deadline is None or time.monotonic() <= deadline, "zip-time")
                    if not block:
                        break
                    total += len(block)
                    require(total <= member.file_size, "zip-size")
                    h.update(block)
                    if wanted:
                        chunks.append(block)
                    if destination:
                        binary.write(block)
            require(total == member.file_size, "zip-truncated")
            entries.append({"path": name, "kind": "regular", "bytes": total, "sha256": h.hexdigest()})
            if wanted:
                value = b"".join(chunks)
                if license_path(name):
                    licenses.append({"path": name, "bytes": total, "sha256": h.hexdigest(), "text": value.decode("utf-8", "replace")})
                    require(len(licenses) <= caps["license_count"] and sum(x["bytes"] for x in licenses) <= caps["license_total"], "licenses-total")
                else:
                    held[name] = value
            if destination:
                extracted.append({"path": name, "file": str(destination), "bytes": total, "sha256": h.hexdigest()})
    return {"manifest": entries, "licenses": licenses, "captured": held, "extracted": extracted, "members": len(entries), "expanded": count}


def wheel_record(scan):
    records = [x for x in scan["manifest"] if x["path"].endswith(".dist-info/RECORD")]
    require(len(records) == 1, "wheel-record-count")
    name = records[0]["path"]
    raw = scan["captured"].get(name)
    require(raw is not None, "wheel-record-not-captured")
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8", "strict"))))
    index = {x["path"]: x for x in scan["manifest"] if x["kind"] == "regular"}
    require(len(rows) == len(index), "wheel-record-coverage")
    seen = set()
    for row in rows:
        require(len(row) == 3 and row[0] in index and row[0] not in seen, "wheel-record-row")
        seen.add(row[0])
        if row[0] == name:
            require(row[1:] == ["", ""], "wheel-record-self")
            continue
        require(row[1].startswith("sha256=") and row[2].isdigit(), "wheel-record-algorithm")
        try:
            raw_hash = base64.urlsafe_b64decode(row[1][7:] + "=" * (-len(row[1][7:]) % 4))
        except (ValueError, binascii.Error) as exc:
            raise Halt("wheel-record-hash") from exc
        require(raw_hash.hex() == index[row[0]]["sha256"] and int(row[2]) == index[row[0]]["bytes"], "wheel-record-drift")
    return {"entries": len(rows), "sha256": records[0]["sha256"]}


def metadata_fields(scan):
    items = []
    for name, raw in scan["captured"].items():
        if not name.endswith(".dist-info/METADATA"):
            continue
        require(len(raw) <= 524288, "package-metadata-cap")
        message = email.parser.BytesParser().parsebytes(raw, headersonly=True)
        items.append({"path": name, "name": message.get("Name"), "version": message.get("Version"),
                      "license_expression": message.get("License-Expression"), "license": message.get("License"),
                      "requires_dist": message.get_all("Requires-Dist", [])})
    return items


def tool_command(argv, caps, budget, deadline=None):
    locked = {x["path"]: x["sha256"] for x in load_locks()["static_tools"].values()}
    require(argv[0] in locked and Path(argv[0]).is_file() and
            digest_file(argv[0]) == locked[argv[0]], "tool-not-locked")
    deadline = min(time.monotonic() + caps["tool_seconds"], deadline or float("inf"))
    proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            close_fds=True, pass_fds=(), start_new_session=True,
                            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": "/var/empty"})
    output = bytearray()
    selector = selectors.DefaultSelector()
    for stream in (proc.stdout, proc.stderr):
        os.set_blocking(stream.fileno(), False)
        selector.register(stream, selectors.EVENT_READ)
    try:
        while selector.get_map():
            require(time.monotonic() <= deadline, "tool-time")
            for key, _ in selector.select(min(0.05, max(0, deadline - time.monotonic()))):
                block = os.read(key.fileobj.fileno(), CHUNK)
                if not block:
                    selector.unregister(key.fileobj)
                    continue
                output.extend(block)
                require(len(output) <= caps["tool_output_each"] and budget["tool_output"] + len(output) <= caps["tool_output_total"], "tool-output")
        require(proc.wait(timeout=max(0.1, deadline - time.monotonic())) == 0, "tool-exit")
    except BaseException:
        if proc.poll() is None:
            try:
                require(os.getpgid(proc.pid) == proc.pid, "tool-group-identity")
                os.killpg(proc.pid, 9)
            except (ProcessLookupError, PermissionError, Halt) as cleanup_error:
                proc.kill()
                proc.wait(timeout=5)
                raise Halt("tool-group-cleanup-unproven") from cleanup_error
        proc.wait(timeout=5)
        raise
    finally:
        selector.close()
        proc.stdout.close()
        proc.stderr.close()
    budget["tool_output"] += len(output)
    return output.decode("utf-8", "replace")


def materialize_native(entry, scratch, caps):
    if "parts" not in entry:
        return Path(entry["file"]), False
    require(scratch is not None and scratch_usage(scratch) + entry["bytes"] <= caps["scratch"], "scratch-reconstruct-cap")
    path = scratch / "reconstructed-native"
    require(not path.exists(), "reconstruct-exists")
    h = hashlib.sha256()
    used = 0
    try:
        with path.open("xb") as out:
            for part in entry["parts"]:
                with Path(part["file"]).open("rb") as stream:
                    for block in iter(lambda: stream.read(CHUNK), b""):
                        used += len(block)
                        require(used <= entry["bytes"], "reconstruct-size")
                        h.update(block)
                        out.write(block)
        require(used == entry["bytes"] and h.hexdigest() == entry["sha256"], "reconstruct-digest")
        return path, True
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def inspect_native(extracted, caps, budget, *, cli=False, deadline=None, scratch=None, expected_archs=None):
    results = []
    tools = load_locks()["static_tools"]
    for entry in extracted:
        path, temporary = materialize_native(entry, scratch, caps)
        try:
            with path.open("rb") as stream:
                magic = stream.read(4)
            require(magic in MACHO, "native-not-macho")
            archs = tool_command([tools["lipo"]["path"], "-archs", str(path)], caps, budget, deadline).strip().split()
            require(archs and set(archs) <= {"arm64", "x86_64"} and "arm64" in archs, "native-arch")
            if expected_archs is not None:
                require(set(archs) == set(expected_archs), "native-arch-identity")
            deps = tool_command([tools["otool"]["path"], "-L", str(path)], caps, budget, deadline)
            commands = tool_command([tools["otool"]["path"], "-l", str(path)], caps, budget, deadline)
            loads, ids, rpaths = [], [], []
            blocks = re.split(r"(?m)^Load command [0-9]+\s*$", commands)[1:]
            require(bool(blocks), "native-load-commands")
            for block in blocks:
                command = re.search(r"(?m)^\s*cmd (LC_[A-Z0-9_]+)\s*$", block)
                require(command is not None, "native-command-parse")
                if command.group(1) in ("LC_LOAD_DYLIB", "LC_LOAD_WEAK_DYLIB", "LC_REEXPORT_DYLIB", "LC_LOAD_UPWARD_DYLIB", "LC_ID_DYLIB"):
                    name = re.search(r"(?m)^\s*name (.+?) \(offset [0-9]+\)\s*$", block)
                    require(name is not None, "native-name-parse")
                    (ids if command.group(1) == "LC_ID_DYLIB" else loads).append(name.group(1))
                if command.group(1) == "LC_RPATH":
                    value = re.search(r"(?m)^\s*path (.+?) \(offset [0-9]+\)\s*$", block)
                    require(value is not None, "native-rpath-parse")
                    rpaths.append(value.group(1))
            results.append({"path": entry["path"], "sha256": entry["sha256"], "archs": archs,
                            "load_paths": loads, "id_paths": ids, "rpaths": rpaths,
                            "otool_L_sha256": hashlib.sha256(deps.encode()).hexdigest()})
        finally:
            if temporary:
                path.unlink(missing_ok=True)
    if cli:
        require(len(extracted) == 1, "cli-binary-count")
        results[0]["go_build_info"] = tool_command([tools["go"]["path"], "version", "-m", extracted[0]["file"]], caps, budget, deadline)
    return results


def sandbox_profile(scratch, lock, *, sampler=False):
    path = str(scratch.resolve())
    require('"' not in path and "\n" not in path, "sandbox-path")
    require(digest_file(lock["inputs"]["dyld_profile"]) == lock["inputs"]["dyld_profile_sha256"], "sandbox-import-drift")
    runtime = str(PYTHON.parent.parent.parent)
    repo = Path(lock["inputs"]["repository_root"])
    authority = [repo / lock["inputs"]["plan"], repo / "feasibility/tf00/t2_t3_prebuilt_supplement_v9/LOCKS.json",
                 repo / "feasibility/tf00/t2_t3_prebuilt_supplement_v9/inspect_supplement.py",
                 repo / "feasibility/tf00/t2_t3_prebuilt_supplement_v9/tests/test_inspection.py",
                 repo / lock["inputs"]["decoder_result"], repo / lock["inputs"]["incident_result"],
                 repo / lock["inputs"]["wheel_result"]]
    if sampler:
        authority += [Path(lock["host_abi"][name]) for name in ("resource_header", "libproc_header", "sdk_settings_json", "system_version_plist")]
    require(all('"' not in str(x) and "\n" not in str(x) for x in authority), "sandbox-authority-path")
    exact_reads = " ".join('(literal "' + str(x) + '")' for x in authority)
    output_files = [scratch / "worker-result.json"] + [scratch / ("native-slot-" + str(i).zfill(2)) for i in range(SLOT_COUNT)]
    exact_writes = " ".join('(literal "' + str(x) + '")' for x in output_files)
    permissions = [
        "(version 1)", "(deny default)",
        '(import "' + lock["inputs"]["dyld_profile"] + '")',
        '(allow process-exec (literal "' + str(PYTHON.resolve()) + '"))',
        '(allow process-exec (literal "/Applications/Xcode.app/Contents/Developer/Library/Frameworks/Python3.framework/Versions/3.9/Resources/Python.app/Contents/MacOS/Python"))',
        "(allow syscall*)", "(allow sysctl-read)",
        '(allow file-read* (subpath "/System/Library") (subpath "/usr/lib") (subpath "' + runtime + '") (subpath "' + path + '") (literal "/dev/null") (literal "/dev/urandom") (literal "/dev/random") ' + exact_reads + ')',
        '(allow file-read-metadata (subpath "/Applications") (subpath "/System") (subpath "/usr") (subpath "' + path + '"))',
        '(allow file-test-existence (subpath "/Applications") (subpath "/System") (subpath "/usr") (subpath "' + path + '"))',
    ]
    if not sampler:
        permissions.append('(allow file-write-data ' + exact_writes + ')')
    return "\n".join(permissions + [""])


def worker_limits(caps):
    for name, value in ((resource.RLIMIT_CPU, caps["worker_cpu_seconds"]),
                        (resource.RLIMIT_NOFILE, caps["worker_open_files"]),
                        (resource.RLIMIT_FSIZE, caps["worker_file_output"])):
        resource.setrlimit(name, (value, value))


class RusageV0(ctypes.Structure):
    _fields_ = [("ri_uuid", ctypes.c_uint8 * 16),
                ("ri_user_time", ctypes.c_uint64), ("ri_system_time", ctypes.c_uint64),
                ("ri_pkg_idle_wkups", ctypes.c_uint64), ("ri_interrupt_wkups", ctypes.c_uint64),
                ("ri_pageins", ctypes.c_uint64), ("ri_wired_size", ctypes.c_uint64),
                ("ri_resident_size", ctypes.c_uint64), ("ri_phys_footprint", ctypes.c_uint64),
                ("ri_proc_start_abstime", ctypes.c_uint64), ("ri_proc_exit_abstime", ctypes.c_uint64)]


def check_host(lock):
    """Validate host files and ABI without loading a native library."""
    host = lock["host_abi"]
    require(platform.machine() == host["architecture"] == "arm64", "sampler-arch-drift")
    version = plistlib.loads(Path(host["system_version_plist"]).read_bytes())
    require(version.get("ProductVersion") == host["macos_version"] and
            version.get("ProductBuildVersion") == host["os_build"], "sampler-os-drift")
    sdk = json.loads(Path(host["sdk_settings_json"]).read_text(encoding="utf-8"))
    require(sdk.get("Version") == host["sdk_version"], "sampler-sdk-drift")
    require(digest_file(host["resource_header"]) == host["resource_header_sha256"] and
            digest_file(host["libproc_header"]) == host["libproc_header_sha256"], "sampler-header-drift")
    require(host["library"] == "/usr/lib/libproc.dylib" and host["symbol"] == "proc_pid_rusage" and
            host["flavor"] == 0 and host["struct_size"] == ctypes.sizeof(RusageV0) == 96 and
            host["resident_offset"] == RusageV0.ri_resident_size.offset == 64 and
            host["start_offset"] == RusageV0.ri_proc_start_abstime.offset == 80, "sampler-abi-drift")


def native_sampler_function(lock):
    check_host(lock)
    host = lock["host_abi"]
    library = ctypes.CDLL(host["library"], use_errno=True)
    require(hasattr(library, host["symbol"]), "sampler-symbol-missing")
    function = getattr(library, host["symbol"])
    function.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
    function.restype = ctypes.c_int
    return function


def native_sample(function, pid, lock):
    require(os.getpgid(pid) == pid, "rss-identity")
    info = RusageV0()
    ctypes.set_errno(0)
    require(function(pid, lock["host_abi"]["flavor"], ctypes.byref(info)) == 0, "rss-sample-failed")
    require(info.ri_resident_size > 0 and info.ri_proc_start_abstime > 0, "rss-sample-invalid")
    return info.ri_resident_size, info.ri_proc_start_abstime


def read_frame(fd, deadline, maximum):
    data = bytearray()
    with selectors.DefaultSelector() as selector:
        selector.register(fd, selectors.EVENT_READ)
        while True:
            require(time.monotonic() <= deadline, "sampler-response-time")
            ready = selector.select(max(0, deadline - time.monotonic()))
            require(ready and time.monotonic() <= deadline, "sampler-response-time")
            block = os.read(fd, maximum - len(data) + 1)
            require(block, "sampler-response-eof")
            data.extend(block)
            require(len(data) <= maximum, "sampler-response-size")
            if b"\n" in data:
                require(data.endswith(b"\n") and data.count(b"\n") == 1, "sampler-response-frame")
                return bytes(data[:-1])


def write_frame(fd, data, deadline):
    require(len(data) <= 128 and data.endswith(b"\n"), "sampler-request-frame")
    with selectors.DefaultSelector() as selector:
        selector.register(fd, selectors.EVENT_WRITE)
        offset = 0
        while offset < len(data):
            require(time.monotonic() <= deadline, "sampler-request-time")
            ready = selector.select(max(0, deadline - time.monotonic()))
            require(ready and time.monotonic() <= deadline, "sampler-request-time")
            written = os.write(fd, data[offset:])
            require(written > 0, "sampler-request-write")
            offset += written


def sampler_loop(argv):
    require(len(argv) == 3, "sampler-arguments")
    scratch, lock_path, supervisor_pid = Path(argv[0]), Path(argv[1]), int(argv[2])
    require(os.getppid() == supervisor_pid and scratch.is_dir(), "sampler-parent")
    require(securityd_lookup() != 0, "sampler-sandbox-required")
    require(digest_file(lock_path) == LOCKS_SHA256, "sampler-lock-drift")
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    original = ROOT / "feasibility/tf00/t2_t3_prebuilt_supplement_v9/inspect_supplement.py"
    require(digest_file(original) == digest_file(Path(__file__)), "sampler-code-drift")
    function = native_sampler_function(lock)
    sys.stdout.write("READY\n")
    sys.stdout.flush()
    bound_pid, bound_start, sequence = None, None, 0
    while True:
        raw = sys.stdin.buffer.readline(129)
        require(raw and len(raw) <= 128 and raw.endswith(b"\n"), "sampler-request-frame")
        parts = raw[:-1].split(b" ")
        require(len(parts) == 2 and all(re.fullmatch(rb"[1-9][0-9]*", x) for x in parts), "sampler-request-format")
        requested_sequence, pid = int(parts[0]), int(parts[1])
        require(requested_sequence == sequence + 1 and (bound_pid is None or pid == bound_pid), "sampler-request-identity")
        resident, start = native_sample(function, pid, lock)
        require(bound_start is None or start == bound_start, "sampler-start-drift")
        bound_pid, bound_start, sequence = pid, start, requested_sequence
        response = json.dumps({"seq": sequence, "pid": pid, "pgid": pid, "start": start, "rss": resident},
                              separators=(",", ":"))
        require(len(response) <= lock["caps"]["sampler_output_each"] - 1, "sampler-output-size")
        sys.stdout.write(response + "\n")
        sys.stdout.flush()


def kill_reap(proc):
    if proc.poll() is None:
        try:
            require(os.getpgid(proc.pid) == proc.pid, "worker-group-identity")
            os.killpg(proc.pid, 9)
        except ProcessLookupError:
            if proc.poll() is None:
                proc.kill()
        except (PermissionError, Halt) as exc:
            try:
                proc.kill()
            except ProcessLookupError:
                pass
            proc.wait(timeout=5)
            raise Halt("worker-group-cleanup-unproven") from exc
    proc.wait(timeout=5)
    try:
        os.killpg(proc.pid, 0)
    except ProcessLookupError:
        return
    try:
        os.killpg(proc.pid, 9)
    except (ProcessLookupError, PermissionError) as exc:
        raise Halt("worker-group-cleanup-unproven") from exc
    raise Halt("worker-group-residual-killed-unreaped")


def sample_worker(proc, sampler, sequence, bound_start, lock, deadline):
    require(proc.poll() is None, "rss-worker-exited-before-request")
    require(sampler.poll() is None, "sampler-exited")
    try:
        require(os.getpgid(proc.pid) == proc.pid, "rss-identity")
    except ProcessLookupError as exc:
        # No sampler request has been written yet. Resolve the short gap
        # between kernel process disappearance and waitpid visibility here.
        try:
            proc.wait(timeout=0.005)
        except subprocess.TimeoutExpired:
            raise Halt("rss-identity") from exc
        raise Halt("rss-worker-exited-before-request") from exc
    expires = min(time.monotonic() + lock["caps"]["sampler_response_ms"] / 1000, deadline)
    write_frame(sampler.stdin.fileno(), (str(sequence) + " " + str(proc.pid) + "\n").encode("ascii"), expires)
    raw = read_frame(sampler.stdout.fileno(), expires, lock["caps"]["sampler_output_each"])
    require(sampler.poll() is None, "sampler-exited")
    try:
        record = json.loads(raw.decode("ascii", "strict"))
    except (UnicodeError, ValueError) as exc:
        raise Halt("sampler-response-json") from exc
    require(set(record) == {"seq", "pid", "pgid", "start", "rss"} and
            all(type(record[x]) is int for x in record), "sampler-response-shape")
    require(record["seq"] == sequence and record["pid"] == proc.pid and record["pgid"] == proc.pid and
            record["start"] > 0 and (bound_start is None or record["start"] == bound_start), "rss-identity")
    require(record["rss"] > 0, "rss-sample-invalid")
    return record["rss"], record["start"]


def launch_sampler(scratch, lock, script, env):
    profile = scratch / "sampler.sb"
    profile.write_text(sandbox_profile(scratch, lock, sampler=True), encoding="utf-8")
    command = [str(SANDBOX), "-f", str(profile), str(PYTHON), "-I", "-S", "-B", str(script),
               "--sampler", str(scratch), str(scratch / "LOCKS.json"), str(os.getpid())]
    sampler = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                               env=env, cwd=scratch, close_fds=True, pass_fds=(), start_new_session=True,
                               preexec_fn=lambda: worker_limits(lock["caps"]))
    try:
        os.set_blocking(sampler.stdin.fileno(), False)
        os.set_blocking(sampler.stdout.fileno(), False)
        ready = read_frame(sampler.stdout.fileno(), time.monotonic() + lock["caps"]["sampler_ready_seconds"],
                           lock["caps"]["sampler_output_each"])
        require(ready == b"READY" and sampler.poll() is None, "sampler-ready")
        return sampler
    except BaseException:
        try:
            kill_reap(sampler)
        finally:
            sampler.stdin.close()
            sampler.stdout.close()
        raise


def supervised_worker(scratch, lock, args, *, threshold=None, deadline=None):
    """Supervise the worker and a bounded native sampler without inherited credentials."""
    profile = scratch / "worker.sb"
    profile.write_text(sandbox_profile(scratch, lock), encoding="utf-8")
    script = scratch / "worker.py"
    shutil.copyfile(__file__, script)
    for index in range(SLOT_COUNT):
        slot = scratch / ("native-slot-" + str(index).zfill(2))
        if not slot.exists():
            slot.touch(mode=0o600)
        require(stat.S_ISREG(slot.stat().st_mode) and slot.stat().st_size == 0 and stat.S_IMODE(slot.stat().st_mode) == 0o600, "slot-preflight")
    result_file = scratch / "worker-result.json"
    if not result_file.exists():
        result_file.touch(mode=0o600)
    else:
        require(not result_file.is_symlink() and stat.S_ISREG(result_file.stat().st_mode), "result-preflight-type")
        result_file.write_bytes(b"")
    require(stat.S_ISREG(result_file.stat().st_mode) and result_file.stat().st_size == 0, "result-preflight")
    caps = lock["caps"]
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": "/var/empty", "TMPDIR": str(scratch), "PYTHONDONTWRITEBYTECODE": "1"}
    sampler = launch_sampler(scratch, lock, script, env)
    proc = None
    try:
        read_fd, write_fd = os.pipe()
        fake_fd = None
        try:
            fake_fd = fcntl.fcntl(read_fd, fcntl.F_DUPFD, 100)
            os.set_inheritable(fake_fd, True)
            cmd = [str(SANDBOX), "-f", str(profile), str(PYTHON), "-I", "-S", "-B", str(script), "--worker", *args, str(fake_fd)]
            proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    env=env, cwd=scratch, close_fds=True, pass_fds=(), start_new_session=True,
                                    preexec_fn=lambda: worker_limits(caps))
        finally:
            os.close(read_fd)
            os.close(write_fd)
            if fake_fd is not None:
                os.close(fake_fd)
        deadline = min(time.monotonic() + caps["phase_seconds"], deadline or float("inf"))
        interval = caps["rss_sample_interval_ms"] / 1000
        last_sample = time.monotonic() - interval * 0.6
        maximum = caps["rss_sample_threshold"] if threshold is None else threshold
        sequence, bound_start = 0, None
        with selectors.DefaultSelector() as selector:
            outputs = {proc.stdout.fileno(): bytearray(), proc.stderr.fileno(): bytearray()}
            for stream in (proc.stdout, proc.stderr):
                os.set_blocking(stream.fileno(), False)
                selector.register(stream, selectors.EVENT_READ)
            while selector.get_map() or proc.poll() is None:
                now = time.monotonic()
                require(now <= deadline, "worker-wall")
                running = proc.poll() is None
                if running:
                    require(now - last_sample <= interval, "rss-monitor-gap")
                if running and now - last_sample >= interval * 0.6:
                    sequence += 1
                    try:
                        rss, bound_start = sample_worker(proc, sampler, sequence, bound_start, lock,
                                                         min(deadline, last_sample + interval))
                    except Halt as exc:
                        if str(exc) != "rss-worker-exited-before-request" or proc.poll() is None:
                            raise
                        # Only a confirmed pre-request exit is harmless.
                        # Identity/EOF/helper failures after a request are
                        # always fatal, even if the worker also exits.
                        sequence -= 1
                    else:
                        require(rss <= maximum, "worker-rss")
                        finished = time.monotonic()
                        require(finished - last_sample <= interval, "rss-monitor-gap")
                        last_sample = finished
                for key, _ in selector.select(min(0.005, max(0, last_sample + interval * 0.6 - time.monotonic()))):
                    block = os.read(key.fileobj.fileno(), CHUNK)
                    if not block:
                        selector.unregister(key.fileobj)
                        continue
                    outputs[key.fileobj.fileno()].extend(block)
                    require(len(outputs[key.fileobj.fileno()]) <= caps["tool_output_each"], "worker-pipe-cap")
                if proc.poll() is None:
                    require(time.monotonic() - last_sample <= interval, "rss-monitor-gap")
        code = proc.wait(timeout=1)
        if code != 0:
            raise WorkerFailure(worker_diagnostic(code, outputs[proc.stdout.fileno()], outputs[proc.stderr.fileno()], lock))
        require(sequence > 0, "rss-no-sample")
        return outputs[proc.stdout.fileno()].decode("utf-8", "strict")
    finally:
        failures = []
        for process in (proc, sampler):
            if process is not None:
                try:
                    kill_reap(process)
                except BaseException as exc:
                    failures.append(exc)
        if proc is not None:
            proc.stdout.close()
            proc.stderr.close()
        sampler.stdin.close()
        sampler.stdout.close()
        if failures:
            raise Halt("supervision-cleanup-unproven") from failures[0]


def securityd_lookup():
    library = ctypes.CDLL("/usr/lib/libSystem.B.dylib")
    port = ctypes.c_uint.in_dll(library, "bootstrap_port").value
    service = ctypes.c_uint()
    call = library.bootstrap_look_up
    call.argtypes = (ctypes.c_uint, ctypes.c_char_p, ctypes.POINTER(ctypes.c_uint))
    call.restype = ctypes.c_int
    return call(port, b"com.apple.securityd.xpc", ctypes.byref(service))


def worker_canary(scratch, fake_fd):
    expected = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": "/var/empty", "TMPDIR": str(scratch), "PYTHONDONTWRITEBYTECODE": "1"}
    require(dict(os.environ) == expected, "canary-environment")
    require(os.read(0, 1) == b"" and stat.S_ISCHR(os.fstat(0).st_mode), "canary-stdin")
    try:
        os.fstat(fake_fd)
    except OSError as exc:
        require(exc.errno == 9, "canary-fd-error")
    else:
        raise Halt("canary-inherited-fd")
    target = scratch / "worker-result.json"
    with target.open("r+b") as stream:
        stream.write(b"ok")
        stream.flush()
        stream.seek(0)
        require(stream.read(2) == b"ok", "canary-scratch")
    try:
        (scratch / "unapproved-output").write_text("bad", encoding="ascii")
    except (PermissionError, OSError):
        pass
    else:
        raise Halt("canary-extra-scratch-write")
    import math
    require(math.sqrt(4) == 2, "canary-stdlib")
    try:
        Path("/private/etc/passwd").read_bytes()
    except (PermissionError, OSError):
        pass
    else:
        raise Halt("canary-outside-read")
    try:
        Path("/private/tmp/veronica-sandbox-denial-probe").write_text("bad", encoding="ascii")
    except (PermissionError, OSError):
        pass
    else:
        raise Halt("canary-outside-write")
    import socket
    try:
        socket.create_connection(("1.1.1.1", 443), timeout=0.2)
    except (PermissionError, OSError):
        pass
    else:
        raise Halt("canary-network")
    for executable in ("/usr/bin/true", str(PYTHON.resolve())):
        try:
            subprocess.run([executable, "-c", "pass"] if executable != "/usr/bin/true" else [executable],
                           check=True, timeout=1)
        except (PermissionError, OSError):
            pass
        else:
            raise Halt("canary-process")
    require(securityd_lookup() != 0, "canary-securityd")
    for name, limit in ((resource.RLIMIT_CPU, 600), (resource.RLIMIT_NOFILE, 32), (resource.RLIMIT_FSIZE, 16777216)):
        require(resource.getrlimit(name) == (limit, limit), "canary-limit")
    return {"env": "exact", "fd": "closed", "stdin": "devnull", "stdlib": "ok", "scratch": "fixed-output-only",
            "outside_read": "denied", "outside_write": "denied", "network": "denied", "process": "denied", "securityd": "lookup-denied"}


def prepare_worker_wheel(wheel, scratch, lock):
    """Only invoked after a reviewed decoder evidence record."""
    caps = lock["caps"]
    package = scratch / "package"
    package.mkdir(mode=0o700)
    with zipfile.ZipFile(wheel) as archive:
        infos = archive.infolist()
        require(len(infos) <= caps["decoder_members"], "wheel-member-count")
        total = 0
        for info in infos:
            name = archive_name(info.filename, caps["path_bytes"])
            require(info.file_size <= caps["decoder_member"], "wheel-member-cap")
            total += info.file_size
            require(total <= caps["decoder_expanded"], "wheel-total-cap")
            require(scratch_usage(scratch) + info.file_size <= caps["scratch"], "scratch-cap")
            dest = package.joinpath(*name.split("/"))
            require(dest.resolve().is_relative_to(package.resolve()), "wheel-escape")
            if info.is_dir():
                dest.mkdir(parents=True, exist_ok=True, mode=0o700)
                continue
            mode = info.external_attr >> 16
            require(not stat.S_ISLNK(mode), "wheel-symlink")
            dest.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            with archive.open(info) as source, dest.open("xb") as output:
                while True:
                    block = source.read(CHUNK)
                    if not block:
                        break
                    output.write(block)
            dest.chmod(0o600)
    return package


def import_decoder(scratch, lock, wheel):
    item = lock["artifacts"][0]
    require(wheel.stat().st_size == item["bytes"] and digest_file(wheel) == item["sha256"], "worker-wheel-drift")
    package = scratch / "package"
    require(package.is_dir() and not package.is_symlink(), "worker-package")
    # Bind all Python and native bytes before executing the package.
    with zipfile.ZipFile(wheel) as archive:
        expected = {}
        for info in archive.infolist():
            name = archive_name(info.filename, lock["caps"]["path_bytes"])
            require(name not in expected, "worker-wheel-duplicate")
            if not info.is_dir():
                require(info.file_size <= lock["caps"]["decoder_member"], "worker-wheel-member")
                expected[name] = hashlib.sha256(archive.read(info)).hexdigest()
        actual = {p.relative_to(package).as_posix(): digest_file(p) for p in package.rglob('*') if p.is_file()}
        require(actual == expected and not any(p.is_symlink() for p in package.rglob('*')), "worker-package-drift")
    require({k: actual.get(k) for k in lock["decoder_native"]} == lock["decoder_native"], "decoder-native-drift")
    require(not any(name == 'zstandard' or name.startswith('zstandard.') for name in sys.modules), "decoder-preloaded")
    sys.path.insert(0, str(package))
    worker_phase("decoder-import-started")
    import zstandard  # Exact reviewed wheel, only in the deny-default worker.
    worker_phase("decoder-imported")
    require(Path(zstandard.__file__).resolve() == package / 'zstandard/__init__.py', "decoder-module-origin")
    require(zstandard.__version__ == lock['decoder_probe']['version'] and
            zstandard.backend == lock['decoder_probe']['backend'], "decoder-module-identity")
    native = sys.modules.get('zstandard.backend_c')
    require(native is not None and Path(native.__file__).resolve() == package / 'zstandard/backend_c.cpython-39-darwin.so', "decoder-native-origin")
    return zstandard


def stream_probe(zstandard, compressed, window_bytes, expected_bytes):
    size, digest = 0, hashlib.sha256()
    with zstandard.ZstdDecompressor(max_window_size=window_bytes).stream_reader(io.BytesIO(compressed)) as reader:
        while True:
            chunk = reader.read(4096)
            if not chunk:
                break
            size += len(chunk)
            require(size <= expected_bytes, "probe-plain-cap")
            digest.update(chunk)
    return size, digest.hexdigest()


def archive_window(zstandard, archive, lock):
    with archive.open('rb') as source:
        header = source.read(18)
    params = zstandard.get_frame_parameters(header)
    # A diagnostic observation, never permission to raise the accepted cap.
    print('ARCHIVE_FRAME_WINDOW_BYTES:' + str(params.window_size), file=sys.stderr, flush=True)
    require(params.window_size == lock['archive_window_bytes'] and params.window_size <= lock['caps']['zstd_window_bytes'], 'archive-window-drift-or-over-limit')
    return params.window_size


def decoder_probe(scratch, lock, wheel):
    zstandard = import_decoder(scratch, lock, wheel)
    worker_phase("stream-window-probe-started")
    spec = lock['decoder_probe']
    plain = spec['plain_unit'].encode('ascii') * spec['plain_repeats']
    require(len(plain) == spec['plain_bytes'] == 262144, 'probe-plain-size')
    compressed = zstandard.ZstdCompressor().compress(plain)
    require(len(compressed) <= spec['compressed_cap'], "probe-frame-cap")
    params = zstandard.get_frame_parameters(compressed)
    require(params.window_size == spec['expected_window_bytes'], 'probe-frame-window')
    try:
        stream_probe(zstandard, compressed, spec['rejected_window_bytes'], len(plain))
    except zstandard.ZstdError as exc:
        require('Frame requires too much memory for decoding' in str(exc), 'probe-negative-reason')
    else:
        raise Halt('probe-old-limit-not-rejected')
    size, digest = stream_probe(zstandard, compressed, lock['caps']['zstd_window_bytes'], len(plain))
    require(size == len(plain) and digest == hashlib.sha256(plain).hexdigest(), 'probe-decode-mismatch')
    worker_phase("stream-window-probe-passed")
    return {'state':'passed', 'version':zstandard.__version__, 'backend':zstandard.backend,
            'plain_bytes':size, 'plain_sha256':digest, 'compressed_bytes':len(compressed),
            'frame_window_bytes':params.window_size, 'rejected_window_bytes':spec['rejected_window_bytes'],
            'accepted_window_bytes':lock['caps']['zstd_window_bytes'], 'api':'stream_reader',
            'native':lock['decoder_native'], 'network_requests':0}


def probe_decoder(lock, quarantine, deadline):
    with tempfile.TemporaryDirectory(prefix='.t2t3-prebuilt-v9-scratch-', dir=SCRATCH_ROOT) as dirname:
        scratch = Path(dirname)
        os.chmod(scratch, 0o700)
        wheel = scratch / lock['artifacts'][0]['name']
        shutil.copyfile(quarantine, wheel)
        wheel.chmod(0o600)
        prepare_worker_wheel(wheel, scratch, lock)
        local_lock = scratch / 'LOCKS.json'
        shutil.copyfile(LOCKS, local_lock)
        result = json.loads(supervised_worker(scratch, lock, ['decoder-probe', str(scratch), str(local_lock), str(wheel)], deadline=deadline))
        require(result.get('state') == 'passed' and result.get('native') == lock['decoder_native'], 'probe-result')
        return result


def worker_decode(scratch, lock, wheel, archive):
    zstandard = import_decoder(scratch, lock, wheel)
    source = lock["artifacts"][2]
    require(archive.stat().st_size == source["bytes"] and digest_file(archive) == source["sha256"], "worker-source-drift")
    worker_phase("archive-input-verified")
    frame_window = archive_window(zstandard, archive, lock)
    with archive.open("rb") as compressed:
        decompressor = zstandard.ZstdDecompressor(max_window_size=lock["caps"]["zstd_window_bytes"])
        with decompressor.stream_reader(compressed) as stream:
            worker_phase("archive-scan-started")
            scan = scan_tar(stream, lock["caps"], full=True, prefix="python/install/", extract_root=scratch,
                            detect_native=True, slot_mode=True)
    worker_phase("archive-scan-completed")
    pyjson = [x for n, x in scan["captured"].items() if n.endswith("/PYTHON.json")]
    require(len(pyjson) == 1 and len(pyjson[0]) <= lock["caps"]["python_json"], "python-json-count")
    scan["frame_window_bytes"] = frame_window
    scan["python_json"] = json.loads(pyjson[0])
    identity = scan["python_json"]
    require(identity.get("python_version") == "3.12.14" and identity.get("target_triple") == "aarch64-apple-darwin" and
            identity.get("python_tag") == "cp312" and "pgo" in identity.get("build_options", "") and
            "lto" in identity.get("build_options", ""), "python-json-identity")
    require(len(json.dumps(scan["python_json"]).encode()) <= lock["caps"]["component_total"], "component-cap")
    del scan["captured"]
    output = scratch / "worker-result.json"
    raw = json.dumps(scan, sort_keys=True, ensure_ascii=False).encode("utf-8")
    require(len(raw) <= lock["caps"]["final_result"], "worker-result-cap")
    with output.open("r+b") as stream:
        stream.seek(0)
        stream.write(raw)
        stream.truncate(len(raw))
    return {"result": str(output), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def run_worker(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("canary", "rss-burn", "gate-probe", "decoder-probe", "decode"))
    parser.add_argument("scratch")
    parser.add_argument("lock")
    parser.add_argument("extra", nargs="*")
    args = parser.parse_args(argv)
    worker_phase("worker-entry")
    scratch = Path(args.scratch)
    require(digest_file(args.lock) == LOCKS_SHA256, "worker-lock-drift")
    lock = json.loads(Path(args.lock).read_text(encoding="utf-8"))
    repo = Path(lock["inputs"]["repository_root"])
    original = repo / "feasibility/tf00/t2_t3_prebuilt_supplement_v9/inspect_supplement.py"
    require(original.is_file() and digest_file(original) == digest_file(Path(__file__)), "worker-code-drift")
    require(digest_file(repo / "feasibility/tf00/t2_t3_prebuilt_supplement_v9/LOCKS.json") == LOCKS_SHA256, "worker-original-lock-drift")
    worker_phase("code-and-lock-verified")
    if args.mode == "canary":
        require(len(args.extra) == 1, "canary-arguments")
        result = worker_canary(scratch, int(args.extra[0]))
        time.sleep(0.1)
    elif args.mode == "gate-probe":
        require(len(args.extra) == 1, "gate-probe-arguments")
        worker_phase("receipt-gate")
        reviewed_gate("assets", root=repo, source_path=original, locks_path=repo / "feasibility/tf00/t2_t3_prebuilt_supplement_v9/LOCKS.json")
        worker_phase("gate-passed")
        result = {"gate": "passed", "network_requests": 0, "decoder_import": False}
        time.sleep(0.1)
    elif args.mode == "decoder-probe":
        require(len(args.extra) == 2, "decoder-probe-arguments")
        worker_phase("receipt-gate")
        reviewed_gate("wheel-recovery", root=repo, source_path=original, locks_path=repo / "feasibility/tf00/t2_t3_prebuilt_supplement_v9/LOCKS.json")
        worker_phase("gate-passed")
        worker_canary(scratch, int(args.extra[1]))
        worker_phase("canary-passed")
        result = decoder_probe(scratch, lock, Path(args.extra[0]))
    elif args.mode == "rss-burn":
        hold = bytearray(80 << 20)
        for position in range(0, len(hold), 4096):
            hold[position] = 1
        time.sleep(10)
        raise Halt("rss-burn-survived")
    else:
        require(len(args.extra) == 3, "decode-arguments")
        worker_phase("receipt-gate")
        reviewed_gate("assets", root=repo, source_path=original, locks_path=repo / "feasibility/tf00/t2_t3_prebuilt_supplement_v9/LOCKS.json")
        worker_phase("gate-passed")
        worker_canary(scratch, int(args.extra[2]))
        worker_phase("canary-passed")
        result = worker_decode(scratch, lock, Path(args.extra[0]), Path(args.extra[1]))
    print(json.dumps(result, sort_keys=True))


def preflight(lock, deadline=None):
    require(securityd_lookup() == 0, "securityd-positive-control")
    with tempfile.TemporaryDirectory(prefix=".t2t3-prebuilt-v9-scratch-", dir=SCRATCH_ROOT) as dirname:
        scratch = Path(dirname)
        os.chmod(scratch, 0o700)
        local_lock = scratch / "LOCKS.json"
        shutil.copyfile(LOCKS, local_lock)
        output = supervised_worker(scratch, lock, ["canary", str(scratch), str(local_lock)], deadline=deadline)
        result = json.loads(output)
        require(result["securityd"] == "lookup-denied" and result["fd"] == "closed", "canary-result")
        try:
            supervised_worker(scratch, lock, ["rss-burn", str(scratch), str(local_lock)], threshold=50 << 20, deadline=deadline)
        except Halt as exc:
            require(str(exc) == "worker-rss", "rss-negative-outcome")
        else:
            raise Halt("rss-negative-survived")
        return result


def advisory_query(ecosystem, package, version, lock, budget, deadline=None, *, ledger):
    require(budget["advisory_requests"] < lock["caps"]["advisory_requests"], "advisory-request-cap")
    require((ecosystem, package, version) == ("PyPI", "protobuf", "7.36.2") or
            (ecosystem == "Go" and re.fullmatch(r"[A-Za-z0-9._/~+\-]+", package) and
             re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+(?:[-+][A-Za-z0-9.]+)?", version)), "advisory-subject")
    url = "https://api.osv.dev/v1/query"
    body = json.dumps({"package": {"ecosystem": ecosystem, "name": package}, "version": version}, separators=(",", ":")).encode()
    raw, entry = request_body(url, "advisory", lock, ledger, deadline, body=body, maximum=lock["caps"]["advisory_each"])
    entry["query"] = json.loads(body)
    try:
        data = json.loads(raw)
        require(isinstance(data.get("vulns", []), list) and not data.get("next_page_token"), "advisory-response")
        ids = [x["id"] for x in data.get("vulns", [])]
    except BaseException as exc:
        ledger.finish(entry, exc)
        raise
    ledger.finish(entry)
    return {"ecosystem": ecosystem, "package": package, "version": version, "url": url,
            "response_sha256": hashlib.sha256(raw).hexdigest(), "ids": ids}


def go_advisory_inventory(build_info, lock, budget, deadline=None, *, ledger):
    modules = re.findall(r"(?m)^\s*(?:mod|dep)\s+(\S+)\s+(\S+)", build_info)
    unique = sorted(set(modules))
    require(unique and any(name == "github.com/temporalio/cli" for name, _ in unique), "go-module-identity")
    cap = lock["caps"]["advisory_requests"] - budget["advisory_requests"]
    unknown = [{"name": name, "version": version} for name, version in unique if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+(?:[-+][A-Za-z0-9.]+)?", version)]
    if len(unique) > cap or unknown:
        return {"state": "not-closed", "reason": "request-cap" if len(unique) > cap else "version-unknown",
                "modules": [{"name": name, "version": version} for name, version in unique], "unresolved": unknown}
    return {"state": "queried-needs-human-review", "modules": [advisory_query("Go", name, version, lock, budget, deadline, ledger=ledger)
                                                          for name, version in unique]}


def python_component_inventory(identity, recovered_metadata):
    build = identity.get("build_info")
    require(isinstance(build, dict) and len(json.dumps(build).encode()) <= 8388608, "python-build-info")
    components = sorted(build.keys())
    packages = [{"name": x.get("name"), "version": x.get("version"), "license_expression": x.get("license_expression")}
                for x in recovered_metadata]
    return {"python_version": identity["python_version"], "build_info_keys": components,
            "build_info_sha256": hashlib.sha256(json.dumps(build, sort_keys=True).encode()).hexdigest(),
            "install_packages": packages, "state": "not-closed", "reason": "embedded-component-versions-and-advisories-unresolved"}


def read_result(path, maximum):
    require(path.is_file() and path.stat().st_size <= maximum, "record-absent-or-large")
    source = path.read_text(encoding="utf-8")
    match = re.fullmatch(r"# T2/T3 prebuilt supplement [^\n]+\n\n```json\n([\s\S]*?)\n```\n", source)
    require(match is not None, "record-format")
    return json.loads(match.group(1))


def write_result(path, data, maximum, *, first=False, claim=None):
    raw = ("# T2/T3 prebuilt supplement " + ("wheel-recovery" if path == WHEEL_RESULT else "assets") + "\n\n```json\n" +
           json.dumps(data, sort_keys=True, ensure_ascii=False, indent=2) + "\n```\n").encode("utf-8")
    require(len(raw) <= maximum, "record-cap")
    if first:
        fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
        if claim is not None:
            info = os.fstat(fd)
            claim.update(device=info.st_dev, inode=info.st_ino, uid=info.st_uid)
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    else:
        if claim is not None:
            require(bool(claim) and not path.is_symlink() and object_identity(path) == claim, "result-claim-drift")
        temp = path.with_name(path.name + ".tmp")
        try:
            fd = os.open(str(temp), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
            with os.fdopen(fd, "wb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp, path)
            if claim is not None:
                claim.update(object_identity(path))
        finally:
            temp.unlink(missing_ok=True)


def input_bindings(root, source_path, locks_path):
    lock = json.loads(locks_path.read_text(encoding="utf-8"))
    decoder = root / lock["inputs"]["decoder_result"]
    incident = root / lock["inputs"]["incident_result"]
    tests = root / "feasibility/tf00/t2_t3_prebuilt_supplement_v9/tests/test_inspection.py"
    require(digest_file(decoder) == lock["inputs"]["decoder_result_sha256"], "decoder-result-drift")
    require(digest_file(incident) == lock["inputs"]["incident_result_sha256"], "incident-drift")
    return {"CodeSHA256": digest_file(source_path), "LocksSHA256": digest_file(locks_path),
            "TestsSHA256": digest_file(tests),
            "DecoderSHA256": digest_file(decoder), "IncidentSHA256": digest_file(incident)}


def receipt_line(label, bindings):
    return label + "=passed; " + "; ".join(key + "=" + value for key, value in bindings.items())


def reviewed_gate(stage, *, root=None, source_path=None, locks_path=None):
    """Read-only gate. No claim, cleanup, result creation, or canary here."""
    require(stage in ("wheel-recovery", "assets"), "stage-closed")
    root = ROOT if root is None else root
    source_path = source_path or Path(__file__)
    locks_path = locks_path or LOCKS
    source = (root / "plans/TF00_T2_T3_PAX_PARSER_CORRECTION.md").read_text(encoding="utf-8")
    bindings = input_bindings(root, source_path, locks_path)
    def require_receipt(label, values, error):
        lines = [line for line in source.splitlines() if line.startswith(label + "=")]
        require(lines == [receipt_line(label, values)], error)
    require_receipt("V9TechnicalReview", bindings, "technical-review-required")
    if stage == "assets":
        wheel = root / "feasibility/tf00/t2_t3_prebuilt_supplement_v9/WHEEL_RECOVERY_RESULT.md"
        require(wheel.is_file(), "wheel-result-required")
        wheel_binding = {"WheelSHA256": digest_file(wheel)}
        require_receipt("V9WheelEvidenceReview", wheel_binding, "wheel-review-required")
        require_receipt("V9AssetsExecutionReview", {**bindings, **wheel_binding}, "assets-execution-review-required")
    else:
        require_receipt("V9WheelExecutionReview", bindings, "wheel-execution-review-required")
    return bindings


def stage_scope(lock, result):
    """All mutable paths belong to this physical v9 checkout."""
    require(ROOT == Path(lock["inputs"]["repository_root"]).resolve(), "repository-root-drift")
    require(HERE == ROOT / "feasibility/tf00/t2_t3_prebuilt_supplement_v9" and
            SCRATCH_ROOT == HERE.parent and result in (WHEEL_RESULT, FINAL_RESULT) and
            result.parent == HERE, "stage-output-scope")
    for path in (ROOT / "feasibility", SCRATCH_ROOT, HERE):
        require(path.is_dir() and not path.is_symlink(), "stage-parent-type")
    require(not result.exists() and not result.is_symlink() and
            not result.with_name(result.name + ".tmp").exists(), "stage-one-shot")


def inherited_budget(lock, wheel=None):
    decoder = read_result(DECODER_RESULT, lock["caps"]["decoder_result"])
    require(decoder.get("state") == "evidence-review-pending" and decoder.get("artifact_gets") == 2 and
            sum(x["bytes"] for x in decoder["transfers"]) == lock["historical"]["transfer"], "historical-evidence")
    budget = dict(decoder["budgets"])
    for key in ("metadata", "advisory_requests", "advisory_bytes"):
        require(budget[key] == lock["historical"][key], "historical-budget")
    budget["transfer"] = lock["historical"]["transfer"]
    # Historical bytes remain visible; this successor has an explicit new
    # bounded attempt allowance, not a silent reset of lifetime accounting.
    for key in ("transfer", "metadata", "advisory_requests", "advisory_bytes"):
        budget[key] += lock['prior_v5'][key]
    for key in ("transfer", "metadata", "advisory_requests", "advisory_bytes"):
        budget[key] += lock['prior_v6'][key]
    for key in ("transfer", "metadata", "advisory_requests", "advisory_bytes"):
        budget[key] += lock['prior_v7'][key]
    for key in ("transfer", "metadata", "advisory_requests", "advisory_bytes"):
        budget[key] += lock['prior_v8'][key] + lock['prior_audit_v1'][key]
    if wheel is not None:
        require(wheel.get('decoder_probe', {}).get('state') == 'passed', 'wheel-probe-required')
        require(wheel.get("stage") == "wheel-recovery" and wheel.get("state") == "wheel-recovery-review-pending" and
                wheel.get("bindings") == input_bindings(ROOT, Path(__file__), LOCKS), "wheel-evidence-state")
        requests = wheel["network"]["requests"]
        rules = [x for x in lock["network"] if x["phase"] == "wheel-recovery"]
        require(len(requests) == len(rules) == 4 and wheel["network"]["phase"] == "wheel-recovery", "wheel-request-count")
        for request, rule in zip(requests, rules):
            require(all(request[k] == rule[k] for k in ("kind", "url", "method")) and
                    request["state"] == "succeeded" and type(request["bytes"]) is int and request["bytes"] >= 0,
                    "wheel-request-identity")
        require(requests[-1]["bytes"] == lock["artifacts"][0]["bytes"] and
                wheel["transfers"] == [{k: lock["artifacts"][0][k] for k in ("name", "bytes", "sha256", "url")}], "wheel-transfer-identity")
        budget["metadata"] += sum(x["bytes"] for x in requests if x["kind"] == "metadata")
        budget["transfer"] += requests[-1]["bytes"]
        require(wheel["budgets"] == budget and budget["metadata"] <= lock["caps"]["metadata_total"], "wheel-budget")
    return budget


def object_identity(path):
    info = path.lstat()
    return {"device": info.st_dev, "inode": info.st_ino, "uid": info.st_uid}


def budget_new():
    return {"metadata": 0, "transfer": 0, "tool_output": 0, "advisory_requests": 0, "advisory_bytes": 0}


def capture_wheel(path, caps, *, decoder, scratch, deadline=None):
    with zipfile.ZipFile(path) as archive:
        keys = [archive_name(x.filename, caps["path_bytes"]) for x in archive.infolist()
                if x.filename.endswith((".dist-info/RECORD", ".dist-info/METADATA"))]
    require(len(keys) == 2, "wheel-metadata-count")
    return scan_zip(path, caps, decoder=decoder, capture={x: 524288 for x in keys},
                    extract_root=scratch, detect_native=True,
                    native_label="decoder" if decoder else "protobuf", deadline=deadline)


def validated_quarantine(lock, record):
    item = lock["artifacts"][0]
    path = Path(record.get("quarantine", ""))
    require(path.parent.parent == SCRATCH_ROOT and path.parent.name.startswith(".t2t3-prebuilt-v9-quarantine-"), "quarantine-location")
    require(path.name == item["name"] and not path.parent.is_symlink() and not path.is_symlink() and path.is_file(), "quarantine-type")
    info, directory = path.stat(), path.parent.stat()
    require(directory.st_uid == os.getuid() and stat.S_IMODE(directory.st_mode) == 0o700 and
            info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o600 and
            stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size == item["bytes"] and
            digest_file(path) == item["sha256"] and record.get("quarantine_identity") == object_identity(path.parent) and
            record.get("wheel_identity") == object_identity(path), "quarantine-identity")
    require(list(path.parent.iterdir()) == [path], "quarantine-contents")
    return path


def cleanup_quarantine(directory, identity):
    require(directory.parent == SCRATCH_ROOT and directory.name.startswith(".t2t3-prebuilt-v9-quarantine-") and
            not directory.is_symlink() and directory.is_dir(), "cleanup-quarantine-scope")
    info = directory.stat()
    require(info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o700 and
            object_identity(directory) == identity, "cleanup-quarantine-owner")
    shutil.rmtree(directory)
    require(not directory.exists() and not directory.is_symlink(), "cleanup-quarantine-absence")


def validate_worker_files(scan, scratch):
    index = {x["path"]: x for x in scan["manifest"] if x["kind"] == "regular"}
    seen_slots = set()
    for entry in scan["extracted"]:
        require(entry["path"] in index and entry["sha256"] == index[entry["path"]]["sha256"], "worker-output-manifest")
        h, size = hashlib.sha256(), 0
        for part in entry["parts"]:
            path = Path(part["file"])
            require(path.parent == scratch and path.name.startswith("native-slot-") and
                    path not in seen_slots and not path.is_symlink(), "worker-output-path")
            seen_slots.add(path)
            info = path.stat()
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.getuid() and
                    0 < info.st_size <= SLOT_BYTES and info.st_size == part["bytes"] and
                    digest_file(path) == part["sha256"], "worker-output-drift")
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(CHUNK), b""):
                    h.update(block)
                    size += len(block)
        require(size == entry["bytes"] and h.hexdigest() == entry["sha256"], "worker-output-member-drift")


def inspect_assets(lock, quarantine, ledger, deadline):
    budget = ledger.budget
    with tempfile.TemporaryDirectory(prefix=".t2t3-prebuilt-v9-scratch-", dir=SCRATCH_ROOT) as dirname:
        scratch = Path(dirname)
        os.chmod(scratch, 0o700)
        files, transfers = {}, []
        for item in lock["artifacts"][2:3]:
            path = scratch / item["name"]
            transfers.append(fetch_once(item, path, lock, budget, deadline, ledger=ledger))
            files[item["id"]] = path
        wheel = scratch / lock["artifacts"][0]["name"]
        shutil.copyfile(quarantine, wheel)
        wheel.chmod(0o600)
        require(digest_file(wheel) == lock["artifacts"][0]["sha256"], "wheel-copy-drift")
        prepare_worker_wheel(wheel, scratch, lock)
        local_lock = scratch / "LOCKS.json"
        shutil.copyfile(LOCKS, local_lock)
        output = supervised_worker(scratch, lock, ["decode", str(scratch), str(local_lock), str(wheel), str(files["python_full"])], deadline=deadline)
        announcement = json.loads(output)
        worker_path = Path(announcement["result"])
        require(scratch_usage(scratch) <= lock["caps"]["scratch"], "scratch-cap")
        require(worker_path == scratch / "worker-result.json" and not worker_path.is_symlink() and
                stat.S_ISREG(worker_path.stat().st_mode) and worker_path.stat().st_uid == os.getuid() and
                worker_path.stat().st_size == announcement["bytes"] and
                announcement["bytes"] <= lock["caps"]["final_result"] and digest_file(worker_path) == announcement["sha256"], "worker-result-drift")
        python = json.loads(worker_path.read_text(encoding="utf-8"))
        validate_worker_files(python, scratch)
        installed = recovery_scan(lock, "cpython-3.12.14+20260901-aarch64-apple-darwin-install_only.tar.gz")
        projected, transformation = install_only_projection(python["manifest"], python["python_json"], lock)
        expected = {x["path"]: x for x in installed["manifest"]}
        observed = {x["path"]: x for x in projected}
        different = sorted(p for p in expected.keys() | observed.keys() if expected.get(p) != observed.get(p))
        ledger.record["python_scan"] = {"members": python["members"], "expanded": python["expanded"],
                                        "pax": python["pax"], "frame_window_bytes": python["frame_window_bytes"],
                                        "publisher_transformation": transformation,
                                        "expected_install_members": len(expected), "observed_install_members": len(observed),
                                        "projection_mismatch_count": len(different),
                                        "projection_mismatch_sample": [{"path": p, "expected": expected.get(p),
                                                                         "observed": observed.get(p)} for p in different[:20]]}
        ledger.persist()
        projection = compare_projection(projected, installed["manifest"], lock["caps"])
        python_native = inspect_native([x for x in python["extracted"] if x["path"] in observed], lock["caps"], budget,
                                       deadline=deadline, scratch=scratch, expected_archs=("arm64",))
        # Defer other assets until the full Python archive has passed the
        # real decoder, bounded parser, projection and native inspection.
        for item in lock['artifacts'][3:]:
            path = scratch / item['name']
            transfers.append(fetch_once(item, path, lock, budget, deadline, ledger=ledger))
            files[item['id']] = path
        with gzip.open(files["cli"], "rb") as stream:
            cli = scan_tar(stream, lock["caps"], full=True, extract_root=scratch, detect_native=True,
                           native_label="cli", deadline=deadline)
        cli_projection = compare_projection(cli["manifest"], recovery_scan(lock, lock["artifacts"][3]["name"])["manifest"], lock["caps"])
        cli_native = inspect_native(cli["extracted"], lock["caps"], budget, cli=True, deadline=deadline, expected_archs=("arm64",))
        protobuf = capture_wheel(files["protobuf"], lock["caps"], decoder=False, scratch=scratch, deadline=deadline)
        proto_record = wheel_record(protobuf)
        proto_info = metadata_fields(protobuf)
        require(len(proto_info) == 1 and proto_info[0]["name"].lower() == "protobuf" and proto_info[0]["version"] == "7.36.2", "protobuf-metadata")
        proto_projection = compare_projection(protobuf["manifest"], recovery_scan(lock, lock["artifacts"][4]["name"])["manifest"], lock["caps"])
        proto_native = inspect_native(protobuf["extracted"], lock["caps"], budget, deadline=deadline, expected_archs=("arm64", "x86_64"))
        require(scratch_usage(scratch) <= lock["caps"]["scratch"], "scratch-final-cap")
        advisories = [advisory_query("PyPI", "protobuf", "7.36.2", lock, budget, deadline, ledger=ledger)]
        go_info = cli_native[0]["go_build_info"]
        go_advisories = go_advisory_inventory(go_info, lock, budget, deadline, ledger=ledger)
        components = python_component_inventory(python["python_json"], installed["metadata"])
        return {"transfers": transfers,
                  "python": {"projection": projection, "pax": python["pax"], "frame_window_bytes": python["frame_window_bytes"], "members": python["members"], "expanded": python["expanded"],
                             "python_json": python["python_json"], "licenses": python["licenses"], "native": python_native,
                             "non_install_native": python["non_install_native"]},
                  "cli": {"projection": cli_projection, "licenses": cli["licenses"], "native": cli_native},
                  "protobuf": {"projection": proto_projection, "record": proto_record, "metadata": proto_info,
                               "licenses": protobuf["licenses"], "native": proto_native},
                  "advisories": {"direct": advisories, "go": go_advisories, "python_components": components},
                  "unresolved": ["Sampled RSS is not a hard memory bound", "Human license/component/source/advisory assessment pending",
                                 "Static artifact inspection is not T2/T3 runtime evidence"]}


def execute_stage(lock, stage):
    require(lock == load_locks(), "stage-lock-drift")
    result_path = WHEEL_RESULT if stage == "wheel-recovery" else FINAL_RESULT
    bindings = reviewed_gate(stage)
    stage_scope(lock, result_path)
    check_inputs(lock)
    wheel_record_input = read_result(WHEEL_RESULT, lock["caps"]["final_result"]) if stage == "assets" else None
    budget = inherited_budget(lock, wheel_record_input)
    quarantine = validated_quarantine(lock, wheel_record_input) if stage == "assets" else None
    directory = quarantine.parent if quarantine else None
    identity = object_identity(directory) if directory else None
    record = {"stage": stage, "state": "started-one-shot", "qualification": "not-qualified", "bindings": bindings,
              "historical": lock["historical"], "prior_v5": lock["prior_v5"], "prior_v6": lock["prior_v6"], "prior_v7": lock["prior_v7"], "prior_v8": lock["prior_v8"], "prior_audit_v1": lock["prior_audit_v1"], "source_diagnostic": lock["source_diagnostic"], "projection_source_diagnostic": lock["projection_source_diagnostic"], "sampled_rss_hard_limit": False, "transfers": [],
              "wheel_recovery_network": wheel_record_input["network"] if wheel_record_input else None}
    ledger = RequestLedger(lock, stage, result_path, record, budget)
    error = cleanup_error = None
    try:
        # All claims are protected by this try/finally. The result is also
        # the durable single-attempt marker, before preflight or requests.
        write_result(result_path, record, lock["caps"]["final_result"], first=True, claim=ledger.claim)
        deadline = time.monotonic() + lock["caps"]["phase_seconds"]
        if stage in ("wheel-recovery", "assets"):
            record["canaries"] = preflight(lock, deadline)
            ledger.persist()
        verify_publisher(lock, stage, budget, deadline, ledger=ledger)
        if stage == "wheel-recovery":
            directory = Path(tempfile.mkdtemp(prefix=".t2t3-prebuilt-v9-quarantine-", dir=SCRATCH_ROOT))
            identity = object_identity(directory)
            os.chmod(directory, 0o700)
            quarantine = directory / lock["artifacts"][0]["name"]
            record["quarantine"] = str(quarantine)
            record["quarantine_identity"] = identity
            record["transfers"] = [fetch_once(lock["artifacts"][0], quarantine, lock, budget, deadline, ledger=ledger)]
            record["wheel_identity"] = object_identity(quarantine)
            validated_quarantine(lock, record)
            record["decoder_probe"] = probe_decoder(lock, quarantine, deadline)
            record["state"] = "wheel-recovery-review-pending"
            record["quarantine_cleanup"] = "retained-for-independent-review"
        else:
            record.update(inspect_assets(lock, quarantine, ledger, deadline))
            record["state"] = "result-review-pending"
    except BaseException as exc:
        error = exc
        record.update(state="terminal-failed", reason=type(exc).__name__ + ":" + str(exc)[:200])
        if isinstance(exc, WorkerFailure):
            record["worker_diagnostic"] = exc.diagnostic
    finally:
        if directory is not None and (stage == "assets" or error is not None):
            try:
                cleanup_quarantine(directory, identity)
                record["quarantine_cleanup"] = "verified-absent"
            except BaseException as exc:
                cleanup_error = exc
                record.update(state="terminal-cleanup-failed", quarantine_cleanup="failed",
                              cleanup_reason=type(exc).__name__ + ":" + str(exc)[:200])
        elif directory is None:
            record["quarantine_cleanup"] = "not-created"
        try:
            # Also finalizes a first write that failed after creating the file.
            if ledger.claim:
                ledger.persist()
            elif not result_path.exists() and not result_path.is_symlink():
                write_result(result_path, record, lock["caps"]["final_result"], first=True, claim=ledger.claim)
            else:
                raise Halt("result-not-owned")
        except BaseException as exc:
            # A retained wheel without a reliable result cannot be consumed.
            if stage == "wheel-recovery" and directory is not None and error is None:
                cleanup_quarantine(directory, identity)
            raise Halt("result-publication-failed") from exc
    if cleanup_error:
        raise Halt("quarantine-cleanup-failed") from cleanup_error
    if error:
        raise error
    return record


def asset_evidence(lock):
    return execute_stage(lock, "assets")


def wheel_recovery(lock):
    return execute_stage(lock, "wheel-recovery")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "--sampler":
        sampler_loop(argv[1:])
        return 0
    if argv and argv[0] == "--worker":
        require(securityd_lookup() != 0, "worker-sandbox-required")
        run_worker(argv[1:])
        return 0
    parser = argparse.ArgumentParser(description="T2/T3 bounded static evidence; offline by default")
    parser.add_argument("--stage", choices=("offline", "wheel-recovery", "assets"), default="offline")
    args = parser.parse_args(argv)
    lock = load_locks()
    if args.stage == "assets":
        result = asset_evidence(lock)
    elif args.stage == "wheel-recovery":
        result = wheel_recovery(lock)
    else:
        check_inputs(lock)
        result = {"state": "offline-static-validated", "network_requests": 0, "canary": "not-run"}
    print(json.dumps({"state": result["state"], "network": result.get("network", {}), "canary": result.get("canary", "see-record")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Halt as exc:
        if isinstance(exc, WorkerFailure):
            print(json.dumps(exc.diagnostic, sort_keys=True), file=sys.stderr)
        print("HALT:" + str(exc), file=sys.stderr)
        sys.exit(2)
    except Exception:
        traceback.print_exc()
        sys.exit(3)
