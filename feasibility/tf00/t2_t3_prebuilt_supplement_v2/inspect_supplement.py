"""Two-stage, fail-closed static inspection; default invocation is offline.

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
import re
import resource
import selectors
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LOCKS = HERE / "LOCKS.json"
LOCKS_SHA256 = "56daf2b6173070271ff03cde79b96056272592b18b4f036844dd7087f49481e5"
PYTHON = Path("/Applications/Xcode.app/Contents/Developer/Library/Frameworks/Python3.framework/Versions/3.9/bin/python3")
SANDBOX = Path("/usr/bin/sandbox-exec")
SCRATCH_ROOT = ROOT / "feasibility/tf00"
CHUNK = 1 << 20
REDIRECT_HOSTS = frozenset(("release-assets.githubusercontent.com", "files.pythonhosted.org"))
MACHO = frozenset((b"\xfe\xed\xfa\xce", b"\xce\xfa\xed\xfe", b"\xfe\xed\xfa\xcf", b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca", b"\xca\xfe\xba\xbf", b"\xbf\xba\xfe\xca"))
DECODER_RESULT = HERE / "DECODER_RESULT.md"
FINAL_RESULT = HERE / "RESULT.md"


class Halt(Exception):
    pass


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
    require(data.get("schema") == "tf00-t2-t3-prebuilt-supplement-v2", "lock-schema")
    ids = [x.get("id") for x in data["artifacts"]]
    require(ids == ["decoder_wheel", "decoder_sdist", "python_full", "cli", "protobuf"], "lock-artifact-order")
    require(sum(x["bytes"] for x in data["artifacts"]) == 99686503, "lock-byte-total")
    for item in data["artifacts"]:
        require(re.fullmatch(r"[0-9a-f]{64}", item["sha256"]), "lock-digest")
        require(item["phase"] in ("decoder", "assets"), "lock-phase")
    require(data["caps"]["zstd_window_kib"] == 65536, "lock-window")
    return data


def check_inputs(lock):
    inputs = lock["inputs"]
    require(digest_file(ROOT / inputs["recovery_result"]) == inputs["recovery_sha256"], "recovery-drift")
    require(digest_file(ROOT / inputs["runtime_lock"]) == inputs["runtime_sha256"], "runtime-drift")
    require(digest_file(inputs["dyld_profile"]) == inputs["dyld_profile_sha256"], "dyld-profile-drift")
    require(PYTHON.is_file() and SANDBOX.is_file(), "host-tool-missing")


def safe_https(url):
    item = urllib.parse.urlsplit(url)
    require(item.scheme == "https" and item.hostname and not item.username and not item.password and not item.fragment and item.port in (None, 443), "unsafe-url")
    return item


class RedirectPolicy(urllib.request.HTTPRedirectHandler):
    def __init__(self, host, hops, metadata):
        super().__init__()
        self.host = host
        self.hops = hops
        self.metadata = metadata
        self.seen = 0

    def redirect_request(self, request, fp, code, msg, headers, newurl):
        target = safe_https(newurl)
        self.seen += 1
        require(self.seen <= self.hops, "redirect-count")
        require(target.hostname in ({self.host} if self.metadata else REDIRECT_HOSTS), "redirect-host")
        return super().redirect_request(request, fp, code, msg, headers, newurl)


def open_public(url, hops, metadata=False):
    host = safe_https(url).hostname
    return urllib.request.build_opener(urllib.request.ProxyHandler({}), RedirectPolicy(host, hops, metadata))


def read_http(response, maximum, deadline):
    chunks = []
    used = 0
    while True:
        require(time.monotonic() <= deadline, "response-time")
        block = response.read(min(CHUNK, maximum - used + 1))
        require(time.monotonic() <= deadline, "response-time")
        if not block:
            return b"".join(chunks)
        used += len(block)
        require(used <= maximum, "response-size")
        chunks.append(block)


def metadata(url, lock, budget, deadline=None):
    caps = lock["caps"]
    accepted = {x["api"] for x in lock["artifacts"]} | {lock["decoder_release_api"], lock["decoder_tag_api"]}
    require(url in accepted and safe_https(url).hostname in ("api.github.com", "pypi.org"), "metadata-url")
    start = time.monotonic()
    request = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "Veronica-T2T3-supplement-v2"})
    try:
        with open_public(url, 0, metadata=True).open(request, timeout=caps["metadata_seconds"]) as response:
            require(response.status == 200 and response.geturl() == url, "metadata-status")
            raw = read_http(response, caps["metadata_each"], min(start + caps["metadata_seconds"], deadline or float("inf")))
    except (OSError, ValueError) as exc:
        raise Halt("metadata-network-" + type(exc).__name__) from exc
    budget["metadata"] += len(raw)
    require(budget["metadata"] <= caps["metadata_total"], "metadata-total")
    try:
        return json.loads(raw)
    except (UnicodeError, ValueError) as exc:
        raise Halt("metadata-json") from exc


def verify_publisher(lock, phase, budget, deadline=None):
    selected = [x for x in lock["artifacts"] if x["phase"] == phase]
    records = {x["api"]: None for x in selected}
    for url in records:
        records[url] = metadata(url, lock, budget, deadline)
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
    if phase == "decoder":
        release = metadata(lock["decoder_release_api"], lock, budget, deadline)
        for item in selected:
            matches = [x for x in release.get("assets", []) if x.get("name") == item["name"]]
            require(len(matches) == 1 and matches[0].get("size") == item["bytes"] and matches[0].get("digest") == "sha256:" + item["sha256"], "decoder-dual-digest")
        tag = metadata(lock["decoder_tag_api"], lock, budget, deadline)
        require(tag.get("object", {}).get("type") == "commit" and tag.get("object", {}).get("sha") == lock["decoder_tag_commit"], "decoder-tag")


def fetch_once(item, destination, lock, budget, phase_deadline):
    caps = lock["caps"]
    require(not destination.exists() and safe_https(item["url"]).hostname in ("github.com", "files.pythonhosted.org"), "artifact-target")
    require(budget["transfer"] + item["bytes"] <= caps["transfer_total"], "transfer-total")
    require(scratch_usage(destination.parent) + item["bytes"] <= caps["scratch"], "scratch-cap")
    deadline = min(time.monotonic() + caps["transfer_each_seconds"], phase_deadline)
    request = urllib.request.Request(item["url"], headers={"Accept": "application/octet-stream", "User-Agent": "Veronica-T2T3-supplement-v2"})
    fd = os.open(str(destination), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
    count = 0
    h = hashlib.sha256()
    try:
        with os.fdopen(fd, "wb") as out:
            with open_public(item["url"], caps["redirect_hops"]).open(request, timeout=15) as response:
                require(response.status == 200, "artifact-status")
                while True:
                    require(time.monotonic() <= deadline, "artifact-time")
                    block = response.read(min(caps["chunk"], item["bytes"] - count + 1))
                    require(time.monotonic() <= deadline, "artifact-time")
                    if not block:
                        break
                    count += len(block)
                    require(count <= item["bytes"] and budget["transfer"] + count <= caps["transfer_total"], "artifact-size")
                    out.write(block)
                    h.update(block)
        budget["transfer"] += count
        require(count == item["bytes"] and h.hexdigest() == item["sha256"], "artifact-digest")
    except BaseException:
        destination.unlink(missing_ok=True)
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
        require(key not in values, "pax-duplicate")
        values[key] = value.decode("utf-8", "strict")
        index += length
    return values


def license_path(name):
    return bool(re.search(r"(^|/)(LICENSE|LICENCE|COPYING|NOTICE)([./_-]|$)", name, re.I))


def scan_tar(source, caps, *, full=False, prefix="", capture=None, extract_root=None, extract_pred=None, deadline=None):
    """Read tar sequentially; every decompressed byte and extension is counted."""
    deadline = min(time.monotonic() + caps["phase_seconds"], deadline or float("inf"))
    reader = CountedReader(source, caps["full_expanded"] if full else caps["decoder_expanded"], deadline)
    entries, seen, licenses, extracted = [], set(), [], []
    pax_global, pax_next, pax_bytes = {}, {}, 0
    capture = capture or {}
    held = {}
    members, zero = 0, 0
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
        extract = bool(extract_root and extract_pred and extract_pred(name))
        require(not extract or kind in (b"0", b"\0"), "extract-type")
        destination = None
        if extract:
            require(scratch_usage(extract_root) + size <= caps["scratch"], "scratch-cap")
            destination = extract_root / ("native-" + str(len(extracted)).zfill(5))
        h = hashlib.sha256()
        chunks = []
        left = size
        with open(destination, "xb") if destination else io.BytesIO() as binary:
            while left:
                block = reader.exact(min(CHUNK, left))
                h.update(block)
                if wanted:
                    chunks.append(block)
                if destination:
                    binary.write(block)
                left -= len(block)
        reader.exact(pad)
        if item["kind"] == "regular":
            item["sha256"] = h.hexdigest()
        if wanted:
            value = b"".join(chunks)
            if license_path(name):
                licenses.append({"path": name, "bytes": len(value), "sha256": h.hexdigest(), "text": value.decode("utf-8", "replace")})
                require(len(licenses) <= caps["license_count"] and sum(x["bytes"] for x in licenses) <= caps["license_total"], "licenses-total")
            else:
                held[name] = value
        if destination:
            extracted.append({"path": name, "file": str(destination), "bytes": size, "sha256": h.hexdigest()})
        if prefix and name.startswith(prefix):
            item["path"] = "python/" + name[len(prefix):]
            entries.append(item)
        elif not prefix:
            entries.append(item)
    require(not pax_next, "pax-orphan")
    return {"manifest": entries, "licenses": licenses, "captured": held, "extracted": extracted, "members": members, "expanded": reader.count}


def scan_zip(path, caps, *, decoder=False, capture=None, extract_root=None, extract_pred=None, deadline=None):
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
            extract = bool(extract_root and extract_pred and extract_pred(name))
            destination = None
            if extract:
                require(scratch_usage(extract_root) + member.file_size <= caps["scratch"], "scratch-cap")
                destination = extract_root / ("native-" + str(len(extracted)).zfill(5))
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


def candidate_native(name):
    return name.endswith((".dylib", ".so")) or "/bin/python3.12" in name or name == "temporal"


def tool_command(argv, caps, budget, deadline=None):
    require(argv[0] in ("/usr/bin/lipo", "/usr/bin/otool", "/usr/local/go/bin/go", "/opt/homebrew/bin/go"), "tool-not-locked")
    require(Path(argv[0]).is_file(), "tool-unavailable")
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
        try:
            os.killpg(proc.pid, 9)
        except ProcessLookupError:
            pass
        proc.wait()
        raise
    finally:
        selector.close()
        proc.stdout.close()
        proc.stderr.close()
    budget["tool_output"] += len(output)
    return output.decode("utf-8", "replace")


def inspect_native(extracted, caps, budget, *, cli=False, deadline=None):
    results = []
    for entry in extracted:
        path = Path(entry["file"])
        with path.open("rb") as stream:
            magic = stream.read(4)
        require(magic in MACHO, "native-not-macho")
        archs = tool_command(["/usr/bin/lipo", "-archs", str(path)], caps, budget, deadline).strip().split()
        require(archs and set(archs) <= {"arm64", "x86_64"} and "arm64" in archs, "native-arch")
        deps = tool_command(["/usr/bin/otool", "-L", str(path)], caps, budget, deadline)
        commands = tool_command(["/usr/bin/otool", "-l", str(path)], caps, budget, deadline)
        loads, ids = [], []
        blocks = re.split(r"(?m)^Load command [0-9]+\s*$", commands)[1:]
        require(bool(blocks), "native-load-commands")
        for block in blocks:
            command = re.search(r"(?m)^\s*cmd (LC_[A-Z0-9_]+)\s*$", block)
            require(command is not None, "native-command-parse")
            if command.group(1) in ("LC_LOAD_DYLIB", "LC_LOAD_WEAK_DYLIB", "LC_REEXPORT_DYLIB", "LC_LOAD_UPWARD_DYLIB", "LC_ID_DYLIB"):
                name = re.search(r"(?m)^\s*name (.+?) \(offset [0-9]+\)\s*$", block)
                require(name is not None, "native-name-parse")
                (ids if command.group(1) == "LC_ID_DYLIB" else loads).append(name.group(1))
        results.append({"path": entry["path"], "sha256": entry["sha256"], "archs": archs,
                        "load_paths": loads, "id_paths": ids, "otool_L_sha256": hashlib.sha256(deps.encode()).hexdigest()})
    if cli:
        require(len(extracted) == 1, "cli-binary-count")
        go = next((x for x in ("/usr/local/go/bin/go", "/opt/homebrew/bin/go") if Path(x).is_file()), None)
        require(go is not None, "go-tool-unavailable")
        results[0]["go_build_info"] = tool_command([go, "version", "-m", extracted[0]["file"]], caps, budget, deadline)
    return results


def sandbox_profile(scratch, lock):
    path = str(scratch.resolve())
    require('"' not in path and "\n" not in path, "sandbox-path")
    require(digest_file(lock["inputs"]["dyld_profile"]) == lock["inputs"]["dyld_profile_sha256"], "sandbox-import-drift")
    runtime = str(PYTHON.parent.parent.parent)
    return "\n".join((
        "(version 1)", "(deny default)",
        '(import "' + lock["inputs"]["dyld_profile"] + '")',
        '(allow process-exec (literal "' + str(PYTHON.resolve()) + '"))',
        '(allow process-exec (literal "/Applications/Xcode.app/Contents/Developer/Library/Frameworks/Python3.framework/Versions/3.9/Resources/Python.app/Contents/MacOS/Python"))',
        "(allow syscall*)", "(allow sysctl-read)",
        '(allow file-read* (subpath "/System/Library") (subpath "/usr/lib") (subpath "' + runtime + '") (subpath "' + path + '") (literal "/dev/null") (literal "/dev/urandom") (literal "/dev/random"))',
        '(allow file-read-metadata (subpath "/Applications") (subpath "/System") (subpath "/usr") (subpath "' + path + '"))',
        '(allow file-test-existence (subpath "/Applications") (subpath "/System") (subpath "/usr") (subpath "' + path + '"))',
        '(allow file-write* (subpath "' + path + '"))', ""
    ))


def worker_limits(caps):
    for name, value in ((resource.RLIMIT_CPU, caps["worker_cpu_seconds"]),
                        (resource.RLIMIT_NOFILE, caps["worker_open_files"]),
                        (resource.RLIMIT_FSIZE, caps["worker_file_output"])):
        resource.setrlimit(name, (value, value))


def sample_worker(pid):
    sample = subprocess.run(["/bin/ps", "-o", "pid=,ppid=,pgid=,rss=", "-p", str(pid)],
                            stdin=subprocess.DEVNULL, capture_output=True, timeout=0.03,
                            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, close_fds=True)
    require(sample.returncode == 0, "rss-sample-failed")
    rows = sample.stdout.decode("ascii", "strict").strip().splitlines()
    require(len(rows) == 1, "rss-identity-rows")
    values = [int(x) for x in rows[0].split()]
    require(len(values) == 4 and values[0] == pid and values[1] == os.getpid() and values[2] == pid, "rss-identity")
    return values[3] * 1024


def kill_reap(proc):
    try:
        os.killpg(proc.pid, 9)
    except ProcessLookupError:
        pass
    proc.wait(timeout=5)


def supervised_worker(scratch, lock, args, *, threshold=None, env_extra=None, inherited_fd=None, deadline=None):
    """One reviewed launch path for canaries and decoder; no inherited credentials."""
    profile = scratch / "worker.sb"
    profile.write_text(sandbox_profile(scratch, lock), encoding="utf-8")
    script = scratch / "worker.py"
    shutil.copyfile(__file__, script)
    caps = lock["caps"]
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": "/var/empty", "TMPDIR": str(scratch), "PYTHONDONTWRITEBYTECODE": "1"}
    require(env_extra is None, "worker-environment-override")
    cmd = [str(SANDBOX), "-f", str(profile), str(PYTHON), "-I", "-S", str(script), "--worker", *args]
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            env=env, cwd=scratch, close_fds=True, pass_fds=(), start_new_session=True,
                            preexec_fn=lambda: worker_limits(caps))
    selector = selectors.DefaultSelector()
    outputs = {proc.stdout.fileno(): bytearray(), proc.stderr.fileno(): bytearray()}
    for stream in (proc.stdout, proc.stderr):
        os.set_blocking(stream.fileno(), False)
        selector.register(stream, selectors.EVENT_READ)
    deadline = min(time.monotonic() + caps["phase_seconds"], deadline or float("inf"))
    next_sample = time.monotonic()
    maximum = caps["rss_sample_threshold"] if threshold is None else threshold
    try:
        while selector.get_map() or proc.poll() is None:
            now = time.monotonic()
            require(now <= deadline, "worker-wall")
            if proc.poll() is None and now >= next_sample:
                require(sample_worker(proc.pid) <= maximum, "worker-rss")
                next_sample = time.monotonic() + caps["rss_sample_interval_ms"] / 1000 * 0.8
            for key, _ in selector.select(min(0.01, max(0, next_sample - time.monotonic()))):
                block = os.read(key.fileobj.fileno(), CHUNK)
                if not block:
                    selector.unregister(key.fileobj)
                    continue
                outputs[key.fileobj.fileno()].extend(block)
                require(len(outputs[key.fileobj.fileno()]) <= caps["tool_output_each"], "worker-pipe-cap")
            require(time.monotonic() - now <= caps["rss_sample_interval_ms"] / 1000, "rss-monitor-late")
        require(proc.wait(timeout=1) == 0, "worker-exit:" + outputs[proc.stderr.fileno()].decode("utf-8", "replace")[:200])
        return outputs[proc.stdout.fileno()].decode("utf-8", "strict")
    except BaseException:
        kill_reap(proc)
        raise
    finally:
        selector.close()
        proc.stdout.close()
        proc.stderr.close()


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
    target = scratch / "canary"
    target.write_text("ok", encoding="ascii")
    require(target.read_text(encoding="ascii") == "ok", "canary-scratch")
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
    return {"env": "exact", "fd": "closed", "stdin": "devnull", "stdlib": "ok", "scratch": "ok",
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


def worker_decode(scratch, lock, wheel, archive):
    item = lock["artifacts"][0]
    require(wheel.stat().st_size == item["bytes"] and digest_file(wheel) == item["sha256"], "worker-wheel-drift")
    package = prepare_worker_wheel(wheel, scratch, lock)
    sys.path.insert(0, str(package))
    import zstandard  # Exactly reviewed wheel, in deny-default sandbox only.
    source = lock["artifacts"][2]
    require(archive.stat().st_size == source["bytes"] and digest_file(archive) == source["sha256"], "worker-source-drift")
    with archive.open("rb") as compressed:
        decompressor = zstandard.ZstdDecompressor(max_window_size=lock["caps"]["zstd_window_kib"])
        with decompressor.stream_reader(compressed) as stream:
            scan = scan_tar(stream, lock["caps"], full=True, prefix="python/install/", extract_root=scratch,
                            extract_pred=candidate_native)
    pyjson = [x for n, x in scan["captured"].items() if n.endswith("/PYTHON.json")]
    require(len(pyjson) == 1 and len(pyjson[0]) <= lock["caps"]["python_json"], "python-json-count")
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
    with output.open("xb") as stream:
        stream.write(raw)
    return {"result": str(output), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def run_worker(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("canary", "rss-burn", "decode"))
    parser.add_argument("scratch")
    parser.add_argument("lock")
    parser.add_argument("extra", nargs="*")
    args = parser.parse_args(argv)
    scratch = Path(args.scratch)
    lock = json.loads(Path(args.lock).read_text(encoding="utf-8"))
    if args.mode == "canary":
        require(len(args.extra) == 1, "canary-arguments")
        result = worker_canary(scratch, int(args.extra[0]))
    elif args.mode == "rss-burn":
        hold = bytearray(80 << 20)
        for position in range(0, len(hold), 4096):
            hold[position] = 1
        time.sleep(10)
        raise Halt("rss-burn-survived")
    else:
        require(len(args.extra) == 2, "decode-arguments")
        result = worker_decode(scratch, lock, Path(args.extra[0]), Path(args.extra[1]))
    print(json.dumps(result, sort_keys=True))


def preflight(lock, deadline=None):
    require(securityd_lookup() == 0, "securityd-positive-control")
    with tempfile.TemporaryDirectory(prefix=".t2t3-prebuilt-v2-scratch-", dir=SCRATCH_ROOT) as dirname:
        scratch = Path(dirname)
        os.chmod(scratch, 0o700)
        local_lock = scratch / "LOCKS.json"
        shutil.copyfile(LOCKS, local_lock)
        read_fd, write_fd = os.pipe()
        fake_fd = fcntl.fcntl(read_fd, fcntl.F_DUPFD, 100)
        os.set_inheritable(fake_fd, True)
        try:
            output = supervised_worker(scratch, lock, ["canary", str(scratch), str(local_lock), str(fake_fd)], inherited_fd=fake_fd, deadline=deadline)
            result = json.loads(output)
            require(result["securityd"] == "lookup-denied" and result["fd"] == "closed", "canary-result")
        finally:
            os.close(read_fd)
            os.close(write_fd)
            os.close(fake_fd)
        try:
            supervised_worker(scratch, lock, ["rss-burn", str(scratch), str(local_lock)], threshold=50 << 20, deadline=deadline)
        except Halt as exc:
            require(str(exc) == "worker-rss", "rss-negative-outcome")
        else:
            raise Halt("rss-negative-survived")
        return result


def advisory_query(ecosystem, package, version, lock, budget, deadline=None):
    caps = lock["caps"]
    require(budget["advisory_requests"] < caps["advisory_requests"], "advisory-request-cap")
    url = "https://api.osv.dev/v1/query"
    body = json.dumps({"package": {"ecosystem": ecosystem, "name": package}, "version": version}, separators=(",", ":")).encode()
    request = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "User-Agent": "Veronica-T2T3-supplement-v2"}, method="POST")
    start = time.monotonic()
    with open_public(url, 0, metadata=True).open(request, timeout=caps["metadata_seconds"]) as response:
        require(response.status == 200 and response.geturl() == url, "advisory-status")
        raw = read_http(response, caps["advisory_each"], min(start + caps["metadata_seconds"], deadline or float("inf")))
    budget["advisory_requests"] += 1
    budget["advisory_bytes"] += len(raw)
    require(budget["advisory_bytes"] <= caps["advisory_total"], "advisory-total")
    data = json.loads(raw)
    require(isinstance(data.get("vulns", []), list) and not data.get("next_page_token"), "advisory-response")
    return {"ecosystem": ecosystem, "package": package, "version": version, "url": url,
            "response_sha256": hashlib.sha256(raw).hexdigest(), "ids": [x["id"] for x in data.get("vulns", [])]}


def read_result(path, maximum):
    require(path.is_file() and path.stat().st_size <= maximum, "record-absent-or-large")
    source = path.read_text(encoding="utf-8")
    match = re.fullmatch(r"# T2/T3 prebuilt supplement [^\n]+\n\n```json\n([\s\S]*?)\n```\n", source)
    require(match is not None, "record-format")
    return json.loads(match.group(1))


def write_result(path, data, maximum, *, first=False):
    raw = ("# T2/T3 prebuilt supplement " + ("decoder" if path == DECODER_RESULT else "assets") + "\n\n```json\n" +
           json.dumps(data, sort_keys=True, ensure_ascii=False, indent=2) + "\n```\n").encode("utf-8")
    require(len(raw) <= maximum, "record-cap")
    if first:
        fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    else:
        temp = path.with_name(path.name + ".tmp")
        try:
            fd = os.open(str(temp), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
            with os.fdopen(fd, "wb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def reviewed_gate(stage):
    source = (ROOT / "plans/TF00_T2_T3_PREBUILT_RESOURCE_BOUNDARY_SUCCESSOR.md").read_text(encoding="utf-8")
    technical = re.search(r"(?m)^TechnicalCandidateReview=passed; TechnicalCandidateSHA256=([0-9a-f]{64}); TechnicalLocksSHA256=([0-9a-f]{64})$", source)
    require(technical is not None and technical.group(1) == digest_file(Path(__file__)) and
            technical.group(2) == digest_file(LOCKS), "technical-review-required")
    if stage == "assets":
        decoder = re.search(r"(?m)^DecoderEvidenceReview=passed; DecoderEvidenceResultSHA256=([0-9a-f]{64})$", source)
        require(decoder is not None and DECODER_RESULT.is_file() and
                decoder.group(1) == digest_file(DECODER_RESULT), "decoder-review-required")


def budget_new():
    return {"metadata": 0, "transfer": 0, "tool_output": 0, "advisory_requests": 0, "advisory_bytes": 0}


def capture_wheel(path, caps, *, decoder, scratch, deadline=None):
    with zipfile.ZipFile(path) as archive:
        keys = [archive_name(x.filename, caps["path_bytes"]) for x in archive.infolist()
                if x.filename.endswith((".dist-info/RECORD", ".dist-info/METADATA"))]
    require(len(keys) == 2, "wheel-metadata-count")
    return scan_zip(path, caps, decoder=decoder, capture={x: 524288 for x in keys},
                    extract_root=scratch, extract_pred=candidate_native, deadline=deadline)


def decoder_evidence(lock):
    reviewed_gate("decoder")
    require(not DECODER_RESULT.exists() and not FINAL_RESULT.exists(), "decoder-one-shot")
    check_inputs(lock)
    deadline = time.monotonic() + lock["caps"]["phase_seconds"]
    canaries = preflight(lock, deadline)
    budget = budget_new()
    started = {"state": "started-one-shot", "qualification": "not-qualified", "artifact_gets": 0, "artifact_get_attempts": 0,
               "sampled_rss_hard_limit": False, "canaries": canaries}
    write_result(DECODER_RESULT, started, lock["caps"]["decoder_result"], first=True)
    quarantine = None
    try:
        verify_publisher(lock, "decoder", budget, deadline)
        with tempfile.TemporaryDirectory(prefix=".t2t3-prebuilt-v2-scratch-", dir=SCRATCH_ROOT) as dirname:
            scratch = Path(dirname)
            os.chmod(scratch, 0o700)
            transfers = []
            files = []
            for item in lock["artifacts"][:2]:
                target = scratch / item["name"]
                started["artifact_get_attempts"] += 1
                write_result(DECODER_RESULT, started, lock["caps"]["decoder_result"])
                transfers.append(fetch_once(item, target, lock, budget, deadline))
                started["artifact_gets"] += 1
                write_result(DECODER_RESULT, started, lock["caps"]["decoder_result"])
                files.append(target)
            wheel = capture_wheel(files[0], lock["caps"], decoder=True, scratch=scratch, deadline=deadline)
            record = wheel_record(wheel)
            info = metadata_fields(wheel)
            require(len(info) == 1 and info[0]["name"].lower() == "zstandard" and info[0]["version"] == "0.25.0", "decoder-metadata")
            native = inspect_native(wheel["extracted"], lock["caps"], budget, deadline=deadline)
            with gzip.open(files[1], "rb") as stream:
                source = scan_tar(stream, lock["caps"], deadline=deadline)
            require(source["members"] and source["licenses"], "decoder-source-license")
            advisories = [advisory_query("PyPI", "zstandard", "0.25.0", lock, budget, deadline)]
            quarantine = Path(tempfile.mkdtemp(prefix=".t2t3-prebuilt-v2-quarantine-", dir=SCRATCH_ROOT))
            os.chmod(quarantine, 0o700)
            held = quarantine / lock["artifacts"][0]["name"]
            shutil.copyfile(files[0], held)
            held.chmod(0o600)
            require(held.stat().st_size == lock["artifacts"][0]["bytes"] and digest_file(held) == lock["artifacts"][0]["sha256"], "quarantine-drift")
            record_data = {"state": "evidence-review-pending", "qualification": "not-qualified", "artifact_gets": 2, "artifact_get_attempts": 2,
                           "sampled_rss_hard_limit": False, "canaries": canaries, "transfers": transfers,
                           "source": {"publisher_tag_commit": lock["decoder_tag_commit"], "wheel_record": record,
                                      "wheel_metadata": info, "sdist_members": source["members"],
                                      "sdist_manifest_sha256": hashlib.sha256(json.dumps(source["manifest"], sort_keys=True).encode()).hexdigest()},
                           "licenses": wheel["licenses"] + source["licenses"], "native": native,
                           "advisories": advisories, "quarantine": str(held), "budgets": budget,
                           "unresolved": ["PyPI/GitHub association is not a reproducible build or attestation",
                                          "license and vulnerability review pending independent assessment"]}
            write_result(DECODER_RESULT, record_data, lock["caps"]["decoder_result"])
            return record_data
    except BaseException as exc:
        if quarantine is not None:
            shutil.rmtree(quarantine, ignore_errors=True)
        failure = {**started, "state": "terminal-failed", "qualification": "not-qualified", "reason": type(exc).__name__ + ":" + str(exc)[:200], "budgets": budget}
        write_result(DECODER_RESULT, failure, lock["caps"]["decoder_result"])
        raise


def validated_quarantine(lock, record):
    item = lock["artifacts"][0]
    path = Path(record.get("quarantine", ""))
    require(path.parent.parent == SCRATCH_ROOT and path.parent.name.startswith(".t2t3-prebuilt-v2-quarantine-"), "quarantine-location")
    require(path.name == item["name"] and not path.parent.is_symlink() and not path.is_symlink() and path.is_file(), "quarantine-type")
    info = path.stat()
    directory = path.parent.stat()
    require(directory.st_uid == os.getuid() and stat.S_IMODE(directory.st_mode) == 0o700 and
            info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o600 and
            stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size == item["bytes"] and
            digest_file(path) == item["sha256"], "quarantine-identity")
    return path


def validate_worker_files(scan, scratch):
    index = {x["path"]: x for x in scan["manifest"] if x["kind"] == "regular"}
    for entry in scan["extracted"]:
        path = Path(entry["file"])
        require(path.parent == scratch and path.name.startswith("native-") and not path.is_symlink(), "worker-output-path")
        require(entry["path"] in index and entry["sha256"] == index[entry["path"]]["sha256"], "worker-output-manifest")
        require(path.stat().st_size == entry["bytes"] and digest_file(path) == entry["sha256"], "worker-output-drift")


def asset_evidence(lock):
    reviewed_gate("assets")
    require(not FINAL_RESULT.exists(), "assets-one-shot")
    decoder = read_result(DECODER_RESULT, lock["caps"]["decoder_result"])
    require(decoder.get("state") == "evidence-review-pending" and decoder.get("artifact_gets") == 2, "decoder-evidence-state")
    quarantine = validated_quarantine(lock, decoder)
    check_inputs(lock)
    deadline = time.monotonic() + lock["caps"]["phase_seconds"]
    canaries = preflight(lock, deadline)
    budget = budget_new()
    budget["transfer"] = sum(x["bytes"] for x in decoder["transfers"])
    budget["metadata"] = decoder["budgets"]["metadata"]
    budget["tool_output"] = decoder["budgets"]["tool_output"]
    budget["advisory_requests"] = decoder["budgets"]["advisory_requests"]
    budget["advisory_bytes"] = decoder["budgets"]["advisory_bytes"]
    started = {"state": "started-one-shot", "qualification": "not-qualified", "artifact_gets": 2, "artifact_get_attempts": 2,
               "sampled_rss_hard_limit": False, "canaries": canaries, "decoder_result_sha256": digest_file(DECODER_RESULT)}
    write_result(FINAL_RESULT, started, lock["caps"]["final_result"], first=True)
    try:
        verify_publisher(lock, "assets", budget, deadline)
        with tempfile.TemporaryDirectory(prefix=".t2t3-prebuilt-v2-scratch-", dir=SCRATCH_ROOT) as dirname:
            scratch = Path(dirname)
            os.chmod(scratch, 0o700)
            files, transfers = {}, []
            for item in lock["artifacts"][2:]:
                path = scratch / item["name"]
                started["artifact_get_attempts"] += 1
                write_result(FINAL_RESULT, started, lock["caps"]["final_result"])
                transfers.append(fetch_once(item, path, lock, budget, deadline))
                started["artifact_gets"] += 1
                write_result(FINAL_RESULT, started, lock["caps"]["final_result"])
                files[item["id"]] = path
            wheel = scratch / lock["artifacts"][0]["name"]
            shutil.copyfile(quarantine, wheel)
            wheel.chmod(0o600)
            require(digest_file(wheel) == lock["artifacts"][0]["sha256"], "wheel-copy-drift")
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
            projection = compare_projection(python["manifest"], installed["manifest"], lock["caps"])
            python_native = inspect_native(python["extracted"], lock["caps"], budget, deadline=deadline)
            with gzip.open(files["cli"], "rb") as stream:
                cli = scan_tar(stream, lock["caps"], full=True, extract_root=scratch, extract_pred=candidate_native, deadline=deadline)
            cli_projection = compare_projection(cli["manifest"], recovery_scan(lock, lock["artifacts"][3]["name"])["manifest"], lock["caps"])
            cli_native = inspect_native(cli["extracted"], lock["caps"], budget, cli=True, deadline=deadline)
            protobuf = capture_wheel(files["protobuf"], lock["caps"], decoder=False, scratch=scratch, deadline=deadline)
            proto_record = wheel_record(protobuf)
            proto_info = metadata_fields(protobuf)
            require(len(proto_info) == 1 and proto_info[0]["name"].lower() == "protobuf" and proto_info[0]["version"] == "7.36.2", "protobuf-metadata")
            proto_projection = compare_projection(protobuf["manifest"], recovery_scan(lock, lock["artifacts"][4]["name"])["manifest"], lock["caps"])
            proto_native = inspect_native(protobuf["extracted"], lock["caps"], budget, deadline=deadline)
            require(scratch_usage(scratch) <= lock["caps"]["scratch"], "scratch-final-cap")
            advisories = [advisory_query("PyPI", "protobuf", "7.36.2", lock, budget, deadline)]
            go_info = cli_native[0]["go_build_info"]
            modules = re.findall(r"(?m)^\s*mod\s+(\S+)\s+(v\S+)", go_info)
            require(len(modules) == 1, "cli-go-module")
            advisories.append(advisory_query("Go", modules[0][0], modules[0][1], lock, budget, deadline))
            record = {"state": "result-review-pending", "qualification": "not-qualified", "artifact_gets": 5, "artifact_get_attempts": 5,
                      "sampled_rss_hard_limit": False, "canaries": canaries, "decoder_result_sha256": started["decoder_result_sha256"],
                      "transfers": decoder["transfers"] + transfers, "budgets": budget,
                      "python": {"projection": projection, "members": python["members"], "expanded": python["expanded"],
                                 "python_json": python["python_json"], "licenses": python["licenses"], "native": python_native},
                      "cli": {"projection": cli_projection, "licenses": cli["licenses"], "native": cli_native},
                      "protobuf": {"projection": proto_projection, "record": proto_record, "metadata": proto_info,
                                   "licenses": protobuf["licenses"], "native": proto_native},
                      "advisories": advisories,
                      "unresolved": ["Sampled RSS is not a hard memory bound", "Human license/component/source/advisory assessment pending",
                                     "Static artifact inspection is not T2/T3 runtime evidence"]}
            write_result(FINAL_RESULT, record, lock["caps"]["final_result"])
            return record
    except BaseException as exc:
        failure = {**started, "state": "terminal-failed", "qualification": "not-qualified", "reason": type(exc).__name__ + ":" + str(exc)[:200], "budgets": budget}
        write_result(FINAL_RESULT, failure, lock["caps"]["final_result"])
        raise
    finally:
        shutil.rmtree(quarantine.parent, ignore_errors=True)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "--worker":
        run_worker(argv[1:])
        return 0
    parser = argparse.ArgumentParser(description="T2/T3 bounded static evidence; offline by default")
    parser.add_argument("--stage", choices=("offline", "decoder", "assets"), default="offline")
    args = parser.parse_args(argv)
    lock = load_locks()
    check_inputs(lock)
    if args.stage == "decoder":
        result = decoder_evidence(lock)
    elif args.stage == "assets":
        result = asset_evidence(lock)
    else:
        result = {"state": "offline-validated", "artifact_gets": 0, "canaries": preflight(lock)}
    print(json.dumps({"state": result["state"], "artifact_gets": result["artifact_gets"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Halt as exc:
        print("HALT:" + str(exc), file=sys.stderr)
        sys.exit(2)
