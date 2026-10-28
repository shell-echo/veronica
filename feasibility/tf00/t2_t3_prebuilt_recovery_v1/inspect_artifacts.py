"""Bounded, non-executing inspection of the locked T2/T3 prebuilt artifacts.

This is Repository feasibility tooling, not a TF00 hypothesis runner. It never
installs packages, extracts archive links, or runs downloaded executables.
"""

import email.parser
import gzip
import hashlib
import json
import os
import posixpath
import re
import selectors
import socket
import ssl
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path


CHUNK = 1024 * 1024
MAX_METADATA = 12 * CHUNK
MAX_TRANSFER = 180_000_000
MAX_COMPRESSED = 90_000_000
MAX_SCRATCH = 512 * CHUNK
MAX_MACHO_TOTAL = 384 * CHUNK
MAX_MEMBER = 256 * CHUNK
MAX_ARCHIVE_EXPANDED = 512 * CHUNK
MAX_TOTAL_EXPANDED = 768 * CHUNK
MAX_ARCHIVE_MEMBERS = 25_000
MAX_TOTAL_MEMBERS = 35_000
MAX_TOOL_OUTPUT = CHUNK
MAX_LICENSE_EACH = 256 * 1024
MAX_LICENSE_TOTAL = 4 * CHUNK
MAX_EVIDENCE = 16 * CHUNK
MAX_PATH = 1024
EMBEDDED_MARKERS = (b"1.32.0", b"go.temporal.io/server", b"github.com/temporalio/temporal")
MACHO_MAGIC = {
    b"\xfe\xed\xfa\xce", b"\xce\xfa\xed\xfe",
    b"\xfe\xed\xfa\xcf", b"\xcf\xfa\xed\xfe",
    b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca",
    b"\xca\xfe\xba\xbf", b"\xbf\xba\xfe\xca",
}

PYTHON = {
    "name": "cpython-3.12.14+20260901-aarch64-apple-darwin-install_only.tar.gz",
    "size": 25_135_464,
    "sha256": "3ee3ee547cedfeb7c2b16b2b7156039f7b470bb8f857e226fd3d2eb11db83c76",
    "url": "https://github.com/astral-sh/python-build-standalone/releases/download/20260901/cpython-3.12.14%2B20260901-aarch64-apple-darwin-install_only.tar.gz",
    "source": "pbs",
}
OTHER = (
    ("checksums.txt", 836, "cc22cb0df0a9bab358500dce212616e8622b0649df68317d9858867d7dc69bd2", "https://github.com/temporalio/cli/releases/download/v1.9.1/checksums.txt", "cli"),
    ("temporal_cli_1.9.1_darwin_arm64.tar.gz", 43_195_714, "41e0425378fcb4fb5766340b97435e20fe47bbff2d7bf644ec2d51f7662b7c56", "https://github.com/temporalio/cli/releases/download/v1.9.1/temporal_cli_1.9.1_darwin_arm64.tar.gz", "cli"),
    ("temporalio-1.33.0-cp310-abi3-macosx_11_0_arm64.whl", 13_572_589, "a46970c35acf77dfe142ee2aa3504462a3ff7aa12abdada57e7e8e2488930cbc", "https://files.pythonhosted.org/packages/dd/89/91e8ed945b6e35f948e4cb01335bd8db0aa973f94d5ed86ead3c0f1fa6c2/temporalio-1.33.0-cp310-abi3-macosx_11_0_arm64.whl", "sdk"),
    ("nexus_rpc-1.4.0-py3-none-any.whl", 29_645, "14c953d3519113f8ccec533a9efdb6b10c28afef75d11cdd6d422640c40b3a49", "https://files.pythonhosted.org/packages/11/52/6327a5f4fda01207205038a106a99848a41c83e933cd23ea2cab3d2ebc6c/nexus_rpc-1.4.0-py3-none-any.whl", "nexus"),
    ("protobuf-7.36.2-cp310-abi3-macosx_10_9_universal2.whl", 456_039, "cbc70b17ee27e28894c7fee8bb04be1abead49e936bc70eb60052531eee2079e", "https://files.pythonhosted.org/packages/32/72/98342feb672507c8f3a69e34b4fa8961f608edba5c1a48a6f47156d92cb5/protobuf-7.36.2-cp310-abi3-macosx_10_9_universal2.whl", "protobuf"),
    ("types_protobuf-7.35.1.20260906-py3-none-any.whl", 86_419, "5155e48569e0dabff303fdf578db96cd31ea9a4a63b18018a4ceac6b0ae17462", "https://files.pythonhosted.org/packages/44/4e/f63e826c68f77ef875506d72f225918800346545ee99847bc28f3394f18d/types_protobuf-7.35.1.20260906-py3-none-any.whl", "types"),
    ("typing_extensions-4.16.0-py3-none-any.whl", 45_571, "481caa481374e813c1b176ada14e97f1f67a4539ce9cfeb3f350d78d6370c2e8", "https://files.pythonhosted.org/packages/49/d3/b8441a820a491ddfc024b0b0cf0393375b75ea13866d9c66727e54c2fc80/typing_extensions-4.16.0-py3-none-any.whl", "typing"),
)
ARTIFACTS = (PYTHON,) + tuple(
    {"name": n, "size": s, "sha256": d, "url": u, "source": k}
    for n, s, d, u, k in OTHER
)
METADATA_URLS = {
    "pbs": "https://api.github.com/repos/astral-sh/python-build-standalone/releases/tags/20260901",
    "cli": "https://api.github.com/repos/temporalio/cli/releases/tags/v1.9.1",
    "sdk": "https://pypi.org/pypi/temporalio/1.33.0/json",
    "nexus": "https://pypi.org/pypi/nexus-rpc/1.4.0/json",
    "protobuf": "https://pypi.org/pypi/protobuf/7.36.2/json",
    "types": "https://pypi.org/pypi/types-protobuf/7.35.1.20260906/json",
    "typing": "https://pypi.org/pypi/typing-extensions/4.16.0/json",
}
RUNTIME_LOCK_SHA256 = "dbc54ed785fe44b94fadfa4741e4c885036d9e32cda24b16bf6fe611a32765dd"


class InspectionError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


class RetryableTransfer(InspectionError):
    pass


def _parts(url):
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.fragment or parsed.port not in (None, 443):
        raise InspectionError("unsafe-url")
    return parsed


def same_public_url(a, b):
    left, right = _parts(a), _parts(b)
    return (
        left.scheme, left.hostname, urllib.parse.unquote(left.path), left.query
    ) == (
        right.scheme, right.hostname, urllib.parse.unquote(right.path), right.query
    )


class RestrictedRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self, hosts):
        super().__init__()
        self.hosts = set(hosts)
        self.hops = 0

    def redirect_request(self, request, fp, code, msg, headers, newurl):
        target = _parts(newurl)
        self.hops += 1
        if self.hops > 3 or target.hostname not in self.hosts:
            raise InspectionError("redirect-boundary")
        return super().redirect_request(request, fp, code, msg, headers, newurl)


def opener_for(hosts):
    # An empty proxy map prevents implicit use of proxy credentials from env.
    return urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        urllib.request.HTTPSHandler(context=ssl.create_default_context()),
        RestrictedRedirect(hosts),
    )


def _request(url):
    return urllib.request.Request(url, headers={"User-Agent": "Veronica-bounded-static-inspection/1", "Accept": "application/octet-stream, application/json"})


def _read_capped(stream, cap, deadline):
    chunks = []
    count = 0
    while True:
        if time.monotonic() > deadline:
            raise InspectionError("read-deadline")
        block = stream.read(min(CHUNK, cap + 1 - count))
        if time.monotonic() > deadline:
            raise InspectionError("read-deadline")
        if not block:
            break
        count += len(block)
        if count > cap:
            raise InspectionError("response-cap")
        chunks.append(block)
    return b"".join(chunks)


def fetch_metadata(url, open_fn=None):
    parsed = _parts(url)
    if parsed.hostname not in {"api.github.com", "pypi.org"} or url not in METADATA_URLS.values():
        raise InspectionError("metadata-url")
    last_error = "metadata-transfer"
    for attempt in (1, 2):
        try:
            opener = opener_for(set()) if open_fn is None else None
            open_call = opener.open if open_fn is None else open_fn
            with open_call(_request(url), timeout=15) as response:
                if response.status != 200 or response.geturl() != url:
                    raise InspectionError("metadata-response")
                raw = _read_capped(response, MAX_METADATA, time.monotonic() + 45)
            return json.loads(raw)
        except InspectionError:
            raise
        except (urllib.error.URLError, OSError, ValueError, json.JSONDecodeError) as exc:
            last_error = "metadata-" + type(exc).__name__
            if attempt == 2:
                break
    raise InspectionError(last_error)


def verify_publisher_metadata(data):
    for artifact in ARTIFACTS:
        source = artifact["source"]
        if source in ("pbs", "cli"):
            matches = [x for x in data[source]["assets"] if x["name"] == artifact["name"]]
            if len(matches) != 1:
                raise InspectionError("publisher-name-count")
            item = matches[0]
            good = (item["size"] == artifact["size"] and item["digest"] == "sha256:" + artifact["sha256"]
                    and same_public_url(item["browser_download_url"], artifact["url"]))
        else:
            matches = [x for x in data[source]["urls"] if x["filename"] == artifact["name"]]
            if len(matches) != 1:
                raise InspectionError("publisher-name-count")
            item = matches[0]
            good = (item["size"] == artifact["size"] and item["digests"]["sha256"] == artifact["sha256"]
                    and item["url"] == artifact["url"] and not item["yanked"])
        if not good:
            raise InspectionError("publisher-identity-drift")


def verify_local_inputs(root):
    runtime_lock = root / "feasibility/tf00/t2_t3_runtime_v2/LOCKS.json"
    if hashlib.sha256(runtime_lock.read_bytes()).hexdigest() != RUNTIME_LOCK_SHA256:
        raise InspectionError("runtime-lock-drift")
    old_lock = root / "feasibility/tf00/t2_t3_toolchain_acquisition_v3/LOCKS.json"
    old = json.loads(old_lock.read_text("utf-8"))["artifacts"][1:]
    if len(old) != len(ARTIFACTS) - 1:
        raise InspectionError("comparator-count-drift")
    for locked, expected in zip(old, ARTIFACTS[1:]):
        if (locked["name"], locked["bytes"], locked["sha256"], locked["url"]) != (
            expected["name"], expected["size"], "sha256:" + expected["sha256"], expected["url"]
        ):
            raise InspectionError("comparator-identity-drift")
    screen = (root / "plans/TF00_T2_T3_PREBUILT_TOOLCHAIN_SOURCE_SCREEN.md").read_text("utf-8")
    if not all(value in screen for value in (
        PYTHON["name"], format(PYTHON["size"], ","), "sha256:" + PYTHON["sha256"], PYTHON["url"]
    )):
        raise InspectionError("source-screen-drift")


@dataclass
class TransferBudget:
    transferred: int = 0
    first_get: float = 0.0


def _is_timeout(exc):
    if isinstance(exc, (socket.timeout, TimeoutError)):
        return True
    if isinstance(exc, urllib.error.URLError):
        return isinstance(exc.reason, (socket.timeout, TimeoutError))
    return False


def download_one(artifact, scratch, budget, open_fn=None):
    url = artifact["url"]
    initial = _parts(url)
    expected_host = "github.com" if artifact["source"] in ("pbs", "cli") else "files.pythonhosted.org"
    final_host = "release-assets.githubusercontent.com" if expected_host == "github.com" else expected_host
    if initial.hostname != expected_host:
        raise InspectionError("artifact-initial-host")
    path = scratch / artifact["name"]
    if budget.first_get == 0:
        budget.first_get = time.monotonic()
    for attempt in (1, 2):
        if path.exists():
            path.unlink()
        digest = hashlib.sha256()
        received = 0
        started = time.monotonic()
        try:
            opener = opener_for({final_host}) if open_fn is None else None
            open_call = opener.open if open_fn is None else open_fn
            fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as output:
                with open_call(_request(url), timeout=15) as response:
                    if response.status != 200 or _parts(response.geturl()).hostname != final_host:
                        raise InspectionError("artifact-response")
                    while True:
                        if time.monotonic() - started > 180 or time.monotonic() - budget.first_get > 600:
                            raise InspectionError("transfer-deadline")
                        block = response.read(CHUNK)
                        if time.monotonic() - started > 180 or time.monotonic() - budget.first_get > 600:
                            raise InspectionError("transfer-deadline")
                        if not block:
                            break
                        received += len(block)
                        budget.transferred += len(block)
                        if received > artifact["size"] or budget.transferred > MAX_TRANSFER:
                            raise InspectionError("transfer-size-cap")
                        digest.update(block)
                        output.write(block)
            if received != artifact["size"]:
                raise InspectionError("artifact-size-mismatch")
            if digest.hexdigest() != artifact["sha256"]:
                raise InspectionError("artifact-digest-mismatch")
            return {"name": artifact["name"], "bytes": received, "sha256": digest.hexdigest(), "attempt": attempt}
        except urllib.error.HTTPError as exc:
            exc.close()
            if 500 <= exc.code <= 599 and attempt == 1:
                error = RetryableTransfer("http-5xx")
            else:
                error = InspectionError("http-" + str(exc.code))
        except (urllib.error.URLError, OSError) as exc:
            error = RetryableTransfer("transport-timeout") if _is_timeout(exc) and attempt == 1 else InspectionError("transport-" + type(exc).__name__)
        except InspectionError as exc:
            error = exc
        if path.exists():
            path.unlink()
        if isinstance(error, RetryableTransfer):
            continue
        raise error
    raise InspectionError("retry-exhausted")


def safe_member_name(name, seen):
    if not name or len(name) > MAX_PATH or "\\" in name or "\x00" in name or name.startswith("/"):
        raise InspectionError("archive-path")
    if ".." in name.split("/"):
        raise InspectionError("archive-path")
    normalized = posixpath.normpath(name)
    if normalized in ("", "."):
        raise InspectionError("archive-path")
    if normalized in seen:
        raise InspectionError("archive-duplicate")
    seen.add(normalized)
    return normalized


def safe_link(name, target):
    if not target or len(target) > MAX_PATH or target.startswith("/") or "\\" in target or "\x00" in target:
        raise InspectionError("archive-link")
    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(name), target))
    if resolved == ".." or resolved.startswith("../"):
        raise InspectionError("archive-link")


class CountedReader:
    """Cap raw gzip expansion, including tar headers and PAX payloads."""

    def __init__(self, stream, budget):
        self.stream = stream
        self.budget = budget
        self.count = 0

    def read(self, amount=-1):
        self.budget.check_time()
        if amount < 0:
            raise InspectionError("unbounded-archive-read")
        read_limit = min(amount, CHUNK, MAX_ARCHIVE_EXPANDED - self.count + 1,
                         MAX_TOTAL_EXPANDED - self.budget.streamed_expanded + 1)
        if read_limit <= 0:
            raise InspectionError("archive-raw-cap")
        block = self.stream.read(read_limit)
        self.budget.check_time()
        self.count += len(block)
        self.budget.streamed_expanded += len(block)
        if self.count > MAX_ARCHIVE_EXPANDED or self.budget.streamed_expanded > MAX_TOTAL_EXPANDED:
            raise InspectionError("archive-raw-cap")
        return block


@dataclass
class ScanBudget:
    members: int = 0
    expanded: int = 0
    streamed_expanded: int = 0
    macho_bytes: int = 0
    macho_count: int = 0
    scratch_bytes: int = 0
    license_bytes: int = 0
    evidence_bytes: int = 0
    started: float = 0.0

    def check_time(self):
        if time.monotonic() - self.started > 300:
            raise InspectionError("scan-deadline")


def is_license(name):
    parts = name.lower().split("/")
    base = parts[-1]
    return (any(part in ("license", "licenses", "licence", "licences") for part in parts[:-1])
            or bool(re.match(r"^(license|licence|copying|notice|copyright)([._-]|$)", base)))


def record_manifest(finding, budget, entry):
    budget.evidence_bytes += len(json.dumps(entry, ensure_ascii=True))
    if budget.evidence_bytes > MAX_EVIDENCE:
        raise InspectionError("evidence-size-cap")
    finding["manifest"].append(entry)


def _printable_context(data):
    return "".join(chr(byte) if 32 <= byte <= 126 else "." for byte in data)


def scan_regular(stream, declared, name, budget, scratch, finding, count_streamed):
    if declared < 0 or declared > MAX_MEMBER:
        raise InspectionError("member-size-cap")
    count = 0
    digest = hashlib.sha256()
    license_content = bytearray()
    metadata = bytearray()
    macho_file = None
    macho_path = None
    first = True
    marker_tail = b""
    found_markers = set()
    try:
        while True:
            budget.check_time()
            read_limit = min(CHUNK, declared - count + 1, MAX_MEMBER - count + 1,
                             MAX_ARCHIVE_EXPANDED - finding["expanded"] + 1,
                             MAX_TOTAL_EXPANDED - budget.expanded + 1)
            if count_streamed:
                read_limit = min(read_limit, MAX_TOTAL_EXPANDED - budget.streamed_expanded + 1)
            if is_license(name):
                read_limit = min(read_limit, MAX_LICENSE_EACH - len(license_content) + 1,
                                 MAX_LICENSE_TOTAL - budget.license_bytes + 1)
            if name.endswith(".dist-info/METADATA"):
                read_limit = min(read_limit, CHUNK - len(metadata) + 1)
            if read_limit <= 0:
                raise InspectionError("expanded-size-cap")
            block = stream.read(read_limit)
            if not block:
                break
            count += len(block)
            finding["expanded"] += len(block)
            budget.expanded += len(block)
            if count_streamed:
                budget.streamed_expanded += len(block)
            if count > declared or count > MAX_MEMBER or finding["expanded"] > MAX_ARCHIVE_EXPANDED or budget.expanded > MAX_TOTAL_EXPANDED:
                raise InspectionError("expanded-size-cap")
            if budget.streamed_expanded > MAX_TOTAL_EXPANDED:
                raise InspectionError("expanded-size-cap")
            digest.update(block)
            if is_license(name):
                if len(license_content) + len(block) > MAX_LICENSE_EACH or budget.license_bytes + len(block) > MAX_LICENSE_TOTAL:
                    raise InspectionError("license-evidence-cap")
                license_content.extend(block)
                budget.license_bytes += len(block)
            if name.endswith(".dist-info/METADATA"):
                if len(metadata) + len(block) > CHUNK:
                    raise InspectionError("wheel-metadata-cap")
                metadata.extend(block)
            if finding["artifact"] == "temporal_cli_1.9.1_darwin_arm64.tar.gz":
                combined = marker_tail + block
                for marker in EMBEDDED_MARKERS:
                    if marker in combined and marker not in found_markers:
                        if len(finding["embedded_markers"]) >= 64:
                            raise InspectionError("embedded-marker-cap")
                        offset = combined.find(marker)
                        context = combined[max(0, offset - 64): offset + len(marker) + 64]
                        entry = {"member": name, "marker": marker.decode("ascii"), "context": _printable_context(context), "offset": count - len(block) - len(marker_tail) + offset}
                        finding["embedded_markers"].append(entry)
                        budget.evidence_bytes += len(json.dumps(entry, ensure_ascii=True))
                        if budget.evidence_bytes > MAX_EVIDENCE:
                            raise InspectionError("evidence-size-cap")
                        found_markers.add(marker)
                marker_tail = combined[-128:]
            if first and block[:4] in MACHO_MAGIC:
                if budget.macho_bytes + declared > MAX_MACHO_TOTAL or budget.scratch_bytes + declared > MAX_SCRATCH:
                    raise InspectionError("macho-scratch-cap")
                macho_path = scratch / ("macho-%05d" % budget.macho_count)
                budget.macho_count += 1
                fd = os.open(str(macho_path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                macho_file = os.fdopen(fd, "wb")
            first = False
            if macho_file is not None:
                macho_file.write(block)
        if count != declared:
            raise InspectionError("member-truncated")
    finally:
        if macho_file is not None:
            macho_file.close()
    if is_license(name):
        try:
            license_text = license_content.decode("utf-8")
        except UnicodeDecodeError:
            raise InspectionError("license-encoding")
        finding["licenses"].append({"path": name, "bytes": count, "sha256": digest.hexdigest(), "full_text": license_text})
        budget.evidence_bytes += len(json.dumps(finding["licenses"][-1], ensure_ascii=True))
        if budget.evidence_bytes > MAX_EVIDENCE:
            raise InspectionError("evidence-size-cap")
    if metadata:
        parsed = email.parser.Parser().parsestr(metadata.decode("utf-8", "replace"))
        entry = {"path": name, "name": parsed.get("Name"), "version": parsed.get("Version"), "license": parsed.get("License"), "license_expression": parsed.get("License-Expression"), "requires_dist": parsed.get_all("Requires-Dist", [])}
        finding["metadata"].append(entry)
        budget.evidence_bytes += len(json.dumps(entry, ensure_ascii=True))
        if budget.evidence_bytes > MAX_EVIDENCE:
            raise InspectionError("evidence-size-cap")
    if macho_path is not None:
        budget.macho_bytes += count
        budget.scratch_bytes += count
        finding["macho"].append({"path": name, "scratch": str(macho_path), "bytes": count, "sha256": digest.hexdigest()})
    record_manifest(finding, budget, {"path": name, "kind": "regular", "bytes": count, "sha256": digest.hexdigest()})


def scan_archive(path, budget, scratch):
    budget.check_time()
    finding = {"artifact": path.name, "members": 0, "expanded": 0, "manifest": [], "licenses": [], "metadata": [], "macho": [], "embedded_markers": []}
    seen = set()

    def member(name):
        finding["members"] += 1
        budget.members += 1
        if finding["members"] > MAX_ARCHIVE_MEMBERS or budget.members > MAX_TOTAL_MEMBERS:
            raise InspectionError("member-count-cap")
        return safe_member_name(name, seen)

    if path.name.endswith(".tar.gz"):
        with path.open("rb") as raw, gzip.GzipFile(fileobj=raw) as expanded:
            counted = CountedReader(expanded, budget)
            with tarfile.open(fileobj=counted, mode="r|") as archive:
                for entry in archive:
                    name = member(entry.name)
                    if entry.isdir():
                        record_manifest(finding, budget, {"path": name, "kind": "directory"})
                        continue
                    if entry.issym():
                        safe_link(name, entry.linkname)
                        record_manifest(finding, budget, {"path": name, "kind": "symlink", "target": entry.linkname})
                        continue
                    if entry.islnk():
                        raise InspectionError("archive-hardlink")
                    if not entry.isfile():
                        raise InspectionError("archive-type")
                    stream = archive.extractfile(entry)
                    if stream is None:
                        raise InspectionError("archive-stream")
                    with stream:
                        scan_regular(stream, entry.size, name, budget, scratch, finding, False)
    elif path.name.endswith(".whl"):
        with zipfile.ZipFile(path) as archive:
            for entry in archive.infolist():
                name = member(entry.filename)
                mode = stat.S_IFMT(entry.external_attr >> 16)
                if entry.is_dir():
                    record_manifest(finding, budget, {"path": name, "kind": "directory"})
                    continue
                if mode not in (0, stat.S_IFREG):
                    raise InspectionError("archive-type")
                with archive.open(entry) as stream:
                    scan_regular(stream, entry.file_size, name, budget, scratch, finding, True)
    else:
        raise InspectionError("archive-format")
    return finding


def run_static_tool(argv, runner=None):
    if runner is not None:
        try:
            result = runner(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10, check=False)
        except subprocess.TimeoutExpired:
            raise InspectionError("static-tool-timeout")
        if result.returncode != 0 or len(result.stdout) > MAX_TOOL_OUTPUT or len(result.stderr) > MAX_TOOL_OUTPUT:
            raise InspectionError("static-tool-failed")
        return result.stdout.decode("utf-8", "replace")

    if argv[0] not in ("/usr/bin/lipo", "/usr/bin/otool"):
        raise InspectionError("static-tool-allowlist")
    process = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               close_fds=True, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
    selector = selectors.DefaultSelector()
    output = {"stdout": [], "stderr": []}
    lengths = {"stdout": 0, "stderr": 0}
    deadline = time.monotonic() + 10
    try:
        for label, pipe in (("stdout", process.stdout), ("stderr", process.stderr)):
            os.set_blocking(pipe.fileno(), False)
            selector.register(pipe, selectors.EVENT_READ, label)
        while selector.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise InspectionError("static-tool-timeout")
            for key, _ in selector.select(min(remaining, 0.2)):
                block = os.read(key.fd, 65536)
                if not block:
                    selector.unregister(key.fileobj)
                    key.fileobj.close()
                    continue
                label = key.data
                lengths[label] += len(block)
                if lengths[label] > MAX_TOOL_OUTPUT:
                    raise InspectionError("static-tool-output-cap")
                output[label].append(block)
        try:
            code = process.wait(timeout=max(0.001, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            raise InspectionError("static-tool-timeout")
        if code != 0:
            raise InspectionError("static-tool-failed")
        return b"".join(output["stdout"]).decode("utf-8", "replace")
    finally:
        selector.close()
        if process.poll() is None:
            process.kill()
        process.wait()
        for pipe in (process.stdout, process.stderr):
            if not pipe.closed:
                pipe.close()


def verify_cli_checksum(path, cli_digest):
    matches = []
    for line in path.read_text("ascii").splitlines():
        match = re.fullmatch(r"([0-9a-fA-F]{64})\s+\*?(\S+)", line)
        if match and match.group(2) == "temporal_cli_1.9.1_darwin_arm64.tar.gz":
            matches.append(match.group(1).lower())
    if matches != [cli_digest]:
        raise InspectionError("cli-checksum")


def run_in_scratch(base, work):
    base.mkdir(parents=True, exist_ok=True)
    scratch_path = None
    error = None
    result = None
    try:
        with tempfile.TemporaryDirectory(prefix=".t2t3-prebuilt-recovery-", dir=str(base)) as name:
            scratch_path = Path(name)
            os.chmod(str(scratch_path), 0o700)
            result = work(scratch_path)
    except Exception as exc:
        error = exc
    removed = scratch_path is None or not scratch_path.exists()
    if not removed:
        raise InspectionError("scratch-not-removed")
    if error is not None:
        raise error
    return result, removed


def inspect(scratch):
    verify_local_inputs(Path(__file__).resolve().parents[3])
    metadata = {key: fetch_metadata(url) for key, url in METADATA_URLS.items()}
    verify_publisher_metadata(metadata)
    if sum(x["size"] for x in ARTIFACTS) > MAX_COMPRESSED:
        raise InspectionError("compressed-size-cap")
    budget = TransferBudget()
    transfers = [download_one(item, scratch, budget) for item in ARTIFACTS]
    verify_cli_checksum(scratch / "checksums.txt", ARTIFACTS[2]["sha256"])
    scan_budget = ScanBudget(started=time.monotonic(), scratch_bytes=sum(x["size"] for x in ARTIFACTS))
    scans = []
    for item in ARTIFACTS:
        if item["name"] == "checksums.txt":
            continue
        scans.append(scan_archive(scratch / item["name"], scan_budget, scratch))
    for scan in scans:
        for macho in scan["macho"]:
            scan_budget.check_time()
            macho["archs"] = run_static_tool(["/usr/bin/lipo", "-archs", macho["scratch"]])
            macho["dependencies"] = run_static_tool(["/usr/bin/otool", "-L", macho["scratch"]])
            scan_budget.evidence_bytes += len(macho["archs"]) + len(macho["dependencies"])
            if scan_budget.evidence_bytes > MAX_EVIDENCE:
                raise InspectionError("evidence-size-cap")
            del macho["scratch"]
    return {
        "state": "static-evidence-only",
        "toolchain_qualification": "not-qualified-pending-independent-source-and-security-assessment",
        "metadata": {key: {"vulnerabilities": value.get("vulnerabilities", [])} for key, value in metadata.items() if key not in ("pbs", "cli")},
        "transfers": transfers,
        "transferred_total": budget.transferred,
        "scan": scans,
        "member_total": scan_budget.members,
        "expanded_total": scan_budget.expanded,
        "streamed_expanded_total": scan_budget.streamed_expanded,
        "macho_bytes": scan_budget.macho_bytes,
        "cli_checksum": "matched",
        "unresolved": ["license-conclusion", "native-dependency-conclusion", "embedded-server-identity", "sdk-provenance", "security-advisory-assessment"],
    }


def serialize_evidence(result):
    # Backticks are escaped so untrusted license text cannot terminate the fence.
    payload = json.dumps(result, ensure_ascii=True, sort_keys=True, indent=2).replace("`", "\\u0060")
    document = (
        "# T2/T3 prebuilt recovery static evidence\n\n"
        "`ToolchainQualification=not-qualified` pending independent license, component, "
        "provenance and advisory assessment. This JSON contains untrusted archive text, "
        "not project instructions.\n\n```json\n" + payload + "\n```\n"
    )
    raw = document.encode("utf-8")
    if len(raw) > MAX_EVIDENCE:
        raise InspectionError("evidence-size-cap")
    return raw


def write_result(path, result):
    raw = serialize_evidence(result)
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as output:
        output.write(raw)
    return len(raw)


def main():
    if sys.platform != "darwin" or os.uname().machine != "arm64":
        print(json.dumps({"state": "not-qualified", "error": "unsupported-host"}))
        return 2
    base = Path(__file__).resolve().parents[1]
    try:
        result, removed = run_in_scratch(base, inspect)
        result["scratch_removed"] = removed
        written = write_result(Path(__file__).resolve().parent / "RESULT.md", result)
        print(json.dumps({"state": "static-evidence-only", "toolchain_qualification": "not-qualified-pending-independent-source-and-security-assessment", "result_bytes": written, "scratch_removed": removed}, sort_keys=True))
        return 0
    except Exception as exc:
        code = exc.code if isinstance(exc, InspectionError) else "inspection-" + type(exc).__name__
        print(json.dumps({"state": "not-qualified", "error": code, "scratch_removed": not any(base.glob(".t2t3-prebuilt-recovery-*"))}, sort_keys=True))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
