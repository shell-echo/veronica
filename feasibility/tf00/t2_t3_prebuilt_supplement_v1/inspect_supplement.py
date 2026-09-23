"""Fail-closed static evidence collector for the T2/T3 supplemental route.

The default command is offline preflight. Artifact stages require explicit
review identifiers and are never run by tests. No downloaded program is run.
"""

import argparse
import base64
import csv
import email.parser
import gzip
import hashlib
import io
import json
import os
import posixpath
import re
import resource
import selectors
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LOCK_PATH = HERE / "LOCKS.json"
CHUNK = 1024 * 1024
SANDBOX = Path("/usr/bin/sandbox-exec")
PYTHON = Path("/Applications/Xcode.app/Contents/Developer/Library/Frameworks/Python3.framework/Versions/3.9/bin/python3")
ALLOWED_REDIRECTS = {"release-assets.githubusercontent.com", "files.pythonhosted.org"}
MACHO_MAGIC = {b"\xfe\xed\xfa\xce", b"\xce\xfa\xed\xfe", b"\xfe\xed\xfa\xcf", b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca", b"\xca\xfe\xba\xbf", b"\xbf\xba\xfe\xca"}
SOURCE_COMMIT = "7a77a7510b8ce068e4a103d29aea1b5ec829d8b6"


class Stop(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def must(ok, code):
    if not ok:
        raise Stop(code)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            block = f.read(CHUNK)
            if not block:
                return h.hexdigest()
            h.update(block)


def locks():
    raw = LOCK_PATH.read_bytes()
    value = json.loads(raw)
    must(value.get("schema") == "tf00-t2-t3-prebuilt-supplement-v1", "lock-schema")
    must(value.get("decoder_source_commit") == SOURCE_COMMIT, "source-commit-lock")
    ids = [a["id"] for a in value["artifacts"]]
    must(ids == ["decoder_wheel", "decoder_sdist", "python_full", "cli", "protobuf"], "artifact-ids")
    must(sum(a["bytes"] for a in value["artifacts"]) == 99686503, "artifact-sum")
    must(all(re.fullmatch(r"[0-9a-f]{64}", a["sha256"]) for a in value["artifacts"]), "artifact-digest-lock")
    return value


def check_inputs(lock):
    result = ROOT / lock["authority"]["recovery_result"]
    runtime = ROOT / "feasibility/tf00/t2_t3_runtime_v2/LOCKS.json"
    must(sha256(result) == lock["authority"]["recovery_result_sha256"], "recovery-result-drift")
    must(sha256(runtime) == lock["authority"]["runtime_lock_sha256"], "runtime-lock-drift")


def parsed_https(url):
    u = urllib.parse.urlsplit(url)
    must(u.scheme == "https" and bool(u.hostname) and not u.username and not u.password and not u.fragment and u.port in (None, 443), "unsafe-url")
    return u


class Redirects(urllib.request.HTTPRedirectHandler):
    def __init__(self, initial_host, maximum, metadata=False):
        super().__init__()
        self.initial_host = initial_host
        self.maximum = maximum
        self.metadata = metadata
        self.count = 0

    def redirect_request(self, request, fp, code, msg, headers, newurl):
        u = parsed_https(newurl)
        self.count += 1
        must(self.count <= self.maximum, "redirect-count")
        allowed = {self.initial_host} if self.metadata else ALLOWED_REDIRECTS
        must(u.hostname in allowed, "redirect-host")
        return super().redirect_request(request, fp, code, msg, headers, newurl)


def opener(url, limit, metadata=False):
    host = parsed_https(url).hostname
    return urllib.request.build_opener(urllib.request.ProxyHandler({}), Redirects(host, limit, metadata))


def bounded_response(response, cap, deadline):
    parts = []
    used = 0
    while True:
        must(time.monotonic() <= deadline, "response-deadline")
        block = response.read(min(CHUNK, cap - used + 1))
        must(time.monotonic() <= deadline, "response-deadline")
        if not block:
            return b"".join(parts)
        used += len(block)
        must(used <= cap, "response-cap")
        parts.append(block)


def metadata_get(url, lock, budget):
    limit = lock["limits"]
    must(url in {a["api"] for a in lock["artifacts"]} | {lock["decoder_release_api"], lock["decoder_tag_api"]}, "metadata-url")
    deadline = time.monotonic() + limit["metadata_deadline_seconds"]
    req = urllib.request.Request(url, headers={"User-Agent": "Veronica-T2T3-static-supplement/1", "Accept": "application/json"})
    try:
        with opener(url, 0, metadata=True).open(req, timeout=limit["metadata_deadline_seconds"]) as response:
            must(response.status == 200 and response.geturl() == url, "metadata-response")
            raw = bounded_response(response, limit["metadata_each"], deadline)
    except (OSError, ValueError) as e:
        raise Stop("metadata-transfer-" + type(e).__name__) from e
    budget["metadata"] += len(raw)
    must(budget["metadata"] <= limit["metadata_total"], "metadata-total")
    try:
        return json.loads(raw)
    except (UnicodeError, json.JSONDecodeError) as e:
        raise Stop("metadata-json") from e


def validate_publisher(lock, stage, budget):
    by_api = {}
    selected = [a for a in lock["artifacts"] if a["stage"] == stage]
    for a in selected:
        by_api.setdefault(a["api"], []).append(a)
    for url, artifacts in by_api.items():
        record = metadata_get(url, lock, budget)
        for a in artifacts:
            if parsed_https(url).hostname == "pypi.org":
                matches = [x for x in record.get("urls", []) if x.get("filename") == a["name"]]
                must(len(matches) == 1, "pypi-artifact")
                item = matches[0]
                must(item.get("size") == a["bytes"] and item.get("digests", {}).get("sha256") == a["sha256"] and item.get("url") == a["url"] and item.get("yanked") is False, "pypi-lock-drift")
            else:
                matches = [x for x in record.get("assets", []) if x.get("name") == a["name"]]
                must(len(matches) == 1, "github-artifact")
                item = matches[0]
                must(item.get("size") == a["bytes"] and item.get("digest") == "sha256:" + a["sha256"] and item.get("browser_download_url") == a["url"], "github-lock-drift")
    if stage == "decoder":
        release = metadata_get(lock["decoder_release_api"], lock, budget)
        for a in selected:
            matches = [x for x in release.get("assets", []) if x.get("name") == a["name"]]
            must(len(matches) == 1 and matches[0].get("size") == a["bytes"] and matches[0].get("digest") == "sha256:" + a["sha256"], "decoder-dual-channel")
        ref = metadata_get(lock["decoder_tag_api"], lock, budget)
        must(ref.get("object", {}).get("type") == "commit" and ref.get("object", {}).get("sha") == SOURCE_COMMIT, "decoder-tag-drift")


def download_once(a, target, lock, budget, stage_deadline):
    limit = lock["limits"]
    must(not target.exists(), "artifact-repeat")
    must(budget["transfer"] + a["bytes"] <= limit["transfer_total"], "transfer-total")
    must(parsed_https(a["url"]).hostname in {"github.com", "files.pythonhosted.org"}, "artifact-host")
    req = urllib.request.Request(a["url"], headers={"User-Agent": "Veronica-T2T3-static-supplement/1", "Accept": "application/octet-stream"})
    deadline = min(stage_deadline, time.monotonic() + limit["transfer_seconds_each"])
    h = hashlib.sha256()
    used = 0
    fd = os.open(str(target), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        with os.fdopen(fd, "wb") as out:
            with opener(a["url"], limit["redirects"]).open(req, timeout=15) as response:
                must(response.status == 200, "artifact-response")
                while True:
                    must(time.monotonic() <= deadline, "transfer-deadline")
                    block = response.read(min(CHUNK, a["bytes"] - used + 1))
                    must(time.monotonic() <= deadline, "transfer-deadline")
                    if not block:
                        break
                    used += len(block)
                    must(used <= a["bytes"] and budget["transfer"] + used <= limit["transfer_total"], "transfer-cap")
                    out.write(block)
                    h.update(block)
        budget["transfer"] += used
        must(used == a["bytes"] and h.hexdigest() == a["sha256"], "artifact-digest")
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    return {"name": a["name"], "bytes": used, "sha256": h.hexdigest(), "url": a["url"]}


def safe_name(name, seen=None, cap=4096):
    must(isinstance(name, str) and 0 < len(name.encode("utf-8")) <= cap, "archive-path-size")
    must(not name.startswith("/") and "\\" not in name and "\x00" not in name and ".." not in name.split("/"), "archive-path")
    normalized = posixpath.normpath(name)
    must(normalized not in ("", ".") and normalized == name.rstrip("/"), "archive-normalization")
    if seen is not None:
        must(normalized not in seen, "archive-duplicate")
        seen.add(normalized)
    return normalized


def safe_link(name, target, cap=4096):
    must(isinstance(target, str) and 0 < len(target.encode("utf-8")) <= cap, "archive-link-size")
    must(not target.startswith("/") and "\\" not in target and "\x00" not in target, "archive-link")
    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(name), target))
    must(resolved != ".." and not resolved.startswith("../"), "archive-link-escape")


def is_license(name):
    base = name.lower().split("/")[-1]
    return bool(re.match(r"^(license|licence|copying|notice|copyright)([._-]|$)", base)) or any(p.lower() in ("licenses", "licences") for p in name.split("/")[:-1])


class Counted:
    def __init__(self, source, cap, deadline):
        self.source = source
        self.cap = cap
        self.deadline = deadline
        self.count = 0

    def read(self, amount):
        must(isinstance(amount, int) and 0 <= amount <= CHUNK, "unbounded-read")
        must(time.monotonic() <= self.deadline, "archive-deadline")
        block = self.source.read(min(amount, self.cap - self.count + 1))
        must(time.monotonic() <= self.deadline, "archive-deadline")
        self.count += len(block)
        must(self.count <= self.cap, "archive-expanded-cap")
        return block


def exact_read(source, size):
    parts = []
    left = size
    while left:
        block = source.read(min(CHUNK, left))
        must(bool(block), "archive-truncated")
        parts.append(block)
        left -= len(block)
    return b"".join(parts)


def tar_number(field):
    must(not field or field[0] & 0x80 == 0, "tar-base256-unsupported")
    raw = field.split(b"\0", 1)[0].strip(b" \0")
    must(not raw or bool(re.fullmatch(rb"[0-7]+", raw)), "tar-number")
    return int(raw or b"0", 8)


def tar_text(field):
    try:
        return field.split(b"\0", 1)[0].decode("utf-8")
    except UnicodeDecodeError as e:
        raise Stop("tar-text") from e


def parse_pax(raw):
    result = {}
    at = 0
    while at < len(raw):
        sep = raw.find(b" ", at)
        must(sep > at and sep - at <= 8, "pax-length")
        length = int(raw[at:sep])
        must(length > sep - at + 2 and at + length <= len(raw), "pax-length")
        record = raw[sep + 1:at + length]
        must(record.endswith(b"\n") and b"=" in record, "pax-record")
        key, value = record[:-1].split(b"=", 1)
        try:
            key = key.decode("utf-8")
            value = value.decode("utf-8")
        except UnicodeDecodeError as e:
            raise Stop("pax-encoding") from e
        must(key not in result, "pax-duplicate")
        result[key] = value
        at += length
    must(at == len(raw), "pax-trailing")
    return result


def tar_entries(source, limit, deadline):
    """Read tar headers before payloads so PAX allocation is bounded."""
    counted = Counted(source, limit["full_expanded_bytes"] if limit.get("full") else limit["decoder_expanded_bytes"], deadline)
    seen = set()
    members = 0
    pax_total = 0
    pending = {}
    global_pax = {}
    while True:
        header = counted.read(512)
        if not header:
            break
        must(len(header) == 512, "tar-header-truncated")
        if header == bytes(512):
            second = counted.read(512)
            must(second in (b"", bytes(512)), "tar-end-marker")
            break
        members += 1
        must(members <= (limit["full_members"] if limit.get("full") else limit["decoder_members"]), "tar-member-count")
        checksum_field = header[148:156]
        expected = tar_number(checksum_field)
        actual = sum(header[:148]) + sum(b" " * 8) + sum(header[156:])
        must(expected == actual, "tar-checksum")
        size = tar_number(header[124:136])
        kind = header[156:157]
        must(size <= (limit["full_member_bytes"] if limit.get("full") else limit["decoder_member_bytes"]), "tar-member-size")
        prefix = tar_text(header[345:500])
        name = tar_text(header[:100])
        if prefix:
            name = prefix + "/" + name
        link = tar_text(header[157:257])
        if kind in (b"x", b"g"):
            must(size <= limit["pax_each"], "pax-each")
            pax_total += size
            must(pax_total <= limit["pax_total"], "pax-total")
            payload = exact_read(counted, size)
            pad = (-size) % 512
            if pad:
                exact_read(counted, pad)
            attributes = parse_pax(payload)
            if kind == b"g":
                global_pax.update(attributes)
            else:
                must(not pending, "pax-consecutive")
                pending = attributes
            continue
        attributes = dict(global_pax)
        attributes.update(pending)
        pending = {}
        if "size" in attributes:
            must(attributes["size"] == str(size), "pax-size-mismatch")
        name = attributes.get("path", name)
        link = attributes.get("linkpath", link)
        name = safe_name(name, seen, limit["path_bytes"])
        must(kind in (b"0", b"\0", b"5", b"2"), "tar-member-type")
        if kind == b"5":
            must(size == 0, "tar-directory-size")
            yield {"path": name, "kind": "directory"}, None
        elif kind == b"2":
            must(size == 0, "tar-link-size")
            safe_link(name, link, limit["path_bytes"])
            yield {"path": name, "kind": "symlink", "target": link}, None
        else:
            def content():
                left = size
                while left:
                    block = counted.read(min(CHUNK, left))
                    must(bool(block), "tar-content-truncated")
                    left -= len(block)
                    yield block
            chunks = content()
            yield {"path": name, "kind": "regular", "bytes": size}, chunks
            must(not list(chunks), "tar-content-not-consumed")
            pad = (-size) % 512
            if pad:
                exact_read(counted, pad)
    must(not pending, "pax-orphan")


def scan_tar(source, limit, deadline, project=None, extract=None):
    manifest = []
    retained = {"python_json": None, "licenses": []}
    license_total = 0
    seen_projected = set()
    for entry, chunks in tar_entries(source, limit, deadline):
        name = entry["path"]
        if chunks is not None:
            digest = hashlib.sha256()
            extracted = None
            if extract is not None and name == extract[0]:
                fd = os.open(str(extract[1]), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
                extracted = os.fdopen(fd, "wb")
            selected = name == "python/PYTHON.json" or name == "PYTHON.json" or is_license(name)
            buffer = bytearray()
            cap = limit["python_json_bytes"] if name.endswith("PYTHON.json") else limit["license_each"]
            try:
                for block in chunks:
                    digest.update(block)
                    if extracted:
                        extracted.write(block)
                    if selected:
                        must(len(buffer) + len(block) <= cap, "retained-member-cap")
                        buffer.extend(block)
            finally:
                if extracted:
                    extracted.close()
            entry["sha256"] = digest.hexdigest()
            if name.endswith("PYTHON.json"):
                must(retained["python_json"] is None, "python-json-duplicate")
                try:
                    metadata = json.loads(buffer)
                except (UnicodeError, json.JSONDecodeError) as e:
                    raise Stop("python-json-invalid") from e
                must(isinstance(metadata, dict), "python-json-shape")
                retained["python_json"] = metadata
            elif is_license(name):
                license_total += len(buffer)
                must(len(retained["licenses"]) < limit["license_count"] and license_total <= limit["license_total"], "license-total")
                retained["licenses"].append({"path": name, "bytes": len(buffer), "sha256": digest.hexdigest(), "text": buffer.decode("utf-8", "replace")})
        if project is not None:
            if name == "python/install" or name.startswith("python/install/"):
                normalized = "python" + name[len("python/install"):]
                entry = dict(entry, path=normalized)
                must(normalized not in seen_projected, "projection-duplicate")
                seen_projected.add(normalized)
                manifest.append(entry)
        else:
            manifest.append(entry)
    return manifest, retained


def recovery_manifest(lock):
    raw = (ROOT / lock["authority"]["recovery_result"]).read_bytes()
    must(len(raw) <= lock["limits"]["result_bytes"], "recovery-result-size")
    try:
        value = json.loads(raw.split(b"```json\n", 1)[1].split(b"\n```", 1)[0])
    except (IndexError, ValueError) as e:
        raise Stop("recovery-result-json") from e
    matches = [x for x in value["scan"] if x["artifact"] == "cpython-3.12.14+20260901-aarch64-apple-darwin-install_only.tar.gz"]
    must(len(matches) == 1, "recovery-python-manifest")
    return matches[0]["manifest"]


def compare_projection(actual, expected, limit):
    a = {x["path"]: x for x in actual}
    b = {x["path"]: x for x in expected}
    must(len(a) == len(actual) and len(b) == len(expected), "projection-duplicate")
    mismatch = []
    used = 0
    for name in sorted(a.keys() | b.keys()):
        if a.get(name) == b.get(name):
            continue
        entry = {"path": name, "actual": a.get(name), "expected": b.get(name)}
        encoded = json.dumps(entry, ensure_ascii=True).encode()
        if len(mismatch) >= limit["mismatch_count"] or used + len(encoded) > limit["mismatch_bytes"]:
            break
        mismatch.append(entry)
        used += len(encoded)
    return {"equal": a == b, "actual_count": len(a), "expected_count": len(b), "mismatch": mismatch}


def scan_wheel(path, limit, decoder=False, extract_to=None):
    seen = set()
    expanded = 0
    manifest = []
    retained = {"metadata": None, "licenses": [], "record": None, "native": []}
    license_total = 0
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        must(len(infos) <= limit["decoder_members"], "wheel-member-count")
        for info in infos:
            name = safe_name(info.filename, seen, limit["path_bytes"])
            kind = stat.S_IFMT(info.external_attr >> 16)
            must(kind in (0, stat.S_IFREG, stat.S_IFDIR), "wheel-member-type")
            if info.is_dir():
                manifest.append({"path": name, "kind": "directory"})
                continue
            must(kind in (0, stat.S_IFREG), "wheel-member-type")
            must(info.file_size <= limit["decoder_member_bytes"], "wheel-member-size")
            expanded += info.file_size
            must(expanded <= limit["decoder_expanded_bytes"], "wheel-expanded")
            digest = hashlib.sha256()
            content = bytearray()
            selected = name.endswith(".dist-info/METADATA") or name.endswith(".dist-info/RECORD") or is_license(name)
            keep_cap = limit["component_bytes"] if selected else 0
            destination = None
            if extract_to is not None and ((decoder and (name.startswith("zstandard/") or name.startswith("zstandard."))) or (not decoder and name.endswith((".so", ".dylib")))):
                dest = extract_to / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                fd = os.open(str(dest), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
                destination = os.fdopen(fd, "wb")
            count = 0
            try:
                with archive.open(info) as src:
                    while True:
                        block = src.read(min(CHUNK, info.file_size - count + 1))
                        if not block:
                            break
                        count += len(block)
                        must(count <= info.file_size, "wheel-expanded-drift")
                        digest.update(block)
                        if selected:
                            must(len(content) + len(block) <= keep_cap, "wheel-retained-cap")
                            content.extend(block)
                        if destination:
                            destination.write(block)
            finally:
                if destination:
                    destination.close()
            must(count == info.file_size, "wheel-truncated")
            entry = {"path": name, "kind": "regular", "bytes": count, "sha256": digest.hexdigest()}
            manifest.append(entry)
            if name.endswith(".dist-info/METADATA"):
                must(retained["metadata"] is None, "wheel-metadata-duplicate")
                parsed = email.parser.Parser().parsestr(content.decode("utf-8", "replace"))
                retained["metadata"] = {"name": parsed.get("Name"), "version": parsed.get("Version"), "license": parsed.get("License"), "license_expression": parsed.get("License-Expression"), "requires_dist": parsed.get_all("Requires-Dist", [])}
            if name.endswith(".dist-info/RECORD"):
                must(retained["record"] is None, "wheel-record-duplicate")
                retained["record"] = content.decode("utf-8")
            if is_license(name):
                license_total += len(content)
                must(len(retained["licenses"]) < limit["license_count"] and license_total <= limit["license_total"] and len(content) <= limit["license_each"], "wheel-license-cap")
                retained["licenses"].append({"path": name, "bytes": count, "sha256": digest.hexdigest(), "text": content.decode("utf-8", "replace")})
            if name.endswith((".so", ".dylib")):
                retained["native"].append(entry)
    must(retained["metadata"] is not None and retained["record"] is not None, "wheel-metadata-missing")
    verify_record(retained["record"], manifest)
    if decoder:
        must(retained["metadata"]["name"] == "zstandard" and retained["metadata"]["version"] == "0.25.0", "decoder-metadata")
        must(any("arm64" in x["path"] or x["path"].endswith(".so") for x in retained["native"]), "decoder-native-missing")
    return manifest, retained


def verify_record(raw, manifest):
    by_path = {x["path"]: x for x in manifest if x["kind"] == "regular"}
    listed = set()
    for row in csv.reader(io.StringIO(raw)):
        must(len(row) == 3 and row[0] in by_path and row[0] not in listed, "wheel-record-row")
        listed.add(row[0])
        if row[0].endswith(".dist-info/RECORD"):
            must(row[1] == "" and row[2] == "", "wheel-record-self")
            continue
        must(row[1].startswith("sha256=") and row[2].isdigit(), "wheel-record-hash")
        digest = base64.urlsafe_b64decode(row[1][7:] + "===").hex()
        must(digest == by_path[row[0]]["sha256"] and int(row[2]) == by_path[row[0]]["bytes"], "wheel-record-mismatch")
    must(listed == set(by_path), "wheel-record-incomplete")


def static_tool(argv, limit, budget):
    must(argv and argv[0] in ("/usr/bin/lipo", "/usr/bin/otool") or (argv and argv[0].endswith("/bin/go") and argv[1:3] == ["version", "-m"]), "static-tool-command")
    command = ["/usr/bin/sandbox-exec", "-n", "no-network"] + argv
    deadline = time.monotonic() + limit["tool_seconds"]
    process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": "/var/empty", "GOTOOLCHAIN": "local", "GOWORK": "off"}, start_new_session=True, close_fds=True)
    selector = selectors.DefaultSelector()
    output = []
    size = 0
    try:
        for pipe in (process.stdout, process.stderr):
            os.set_blocking(pipe.fileno(), False)
            selector.register(pipe, selectors.EVENT_READ)
        while selector.get_map():
            must(time.monotonic() <= deadline, "static-tool-timeout")
            for key, _ in selector.select(0.1):
                block = os.read(key.fd, min(65536, limit["tool_output_each"] - size + 1))
                if not block:
                    selector.unregister(key.fileobj)
                    key.fileobj.close()
                    continue
                size += len(block)
                must(size <= limit["tool_output_each"] and budget["tool_output"] + size <= limit["tool_output_total"], "static-tool-output")
                output.append(block)
        must(process.wait(timeout=max(0.01, deadline - time.monotonic())) == 0, "static-tool-exit")
        budget["tool_output"] += size
        return b"".join(output).decode("utf-8", "replace")
    except subprocess.TimeoutExpired as e:
        raise Stop("static-tool-timeout") from e
    finally:
        selector.close()
        if process.poll() is None:
            os.killpg(process.pid, 9)
        process.wait()
        for pipe in (process.stdout, process.stderr):
            if not pipe.closed:
                pipe.close()


def macho_loads(text):
    commands = {"LC_ID_DYLIB": [], "LC_LOAD_DYLIB": [], "LC_RPATH": []}
    current = None
    for line in text.splitlines():
        item = re.search(r"\bcmd (LC_ID_DYLIB|LC_LOAD_DYLIB|LC_RPATH)\b", line)
        if item:
            current = item.group(1)
        elif current and re.search(r"^\s*(name|path) ", line):
            value = line.strip().split(" ", 1)[1].split(" (offset", 1)[0]
            commands[current].append(value)
            current = None
    return commands


def sandbox_profile(scratch):
    path = str(scratch.resolve())
    must('"' not in path and "\n" not in path, "sandbox-path")
    return '\n'.join([
        '(version 1)', '(deny default)', '(import "bsd.sb")',
        '(allow file-read* (subpath "/usr") (subpath "/System") (subpath "/Library") (subpath "/Applications/Xcode.app") (subpath "/private/etc") (subpath "' + path + '"))',
        '(allow file-write* (subpath "' + path + '"))',
        '(allow process-exec (subpath "/Applications/Xcode.app"))',
        '(allow mach-lookup)', '(allow mach-per-user-lookup)',
        '(allow sysctl-read)', '(allow system-socket)', ''
    ])


def worker_limits(limit):
    resource.setrlimit(resource.RLIMIT_AS, (limit["worker_address_space_bytes"], limit["worker_address_space_bytes"]))
    resource.setrlimit(resource.RLIMIT_CPU, (limit["worker_cpu_seconds"], limit["worker_cpu_seconds"]))
    resource.setrlimit(resource.RLIMIT_NOFILE, (limit["worker_files"], limit["worker_files"]))
    resource.setrlimit(resource.RLIMIT_FSIZE, (limit["worker_output_bytes"], limit["worker_output_bytes"]))


def worker_command(scratch, mode, args, limit):
    must(SANDBOX.is_file() and PYTHON.is_file(), "sandbox-runtime-missing")
    profile = scratch / "worker.sb"
    profile.write_text(sandbox_profile(scratch), encoding="utf-8")
    os.chmod(profile, 0o600)
    script = scratch / "worker.py"
    shutil.copyfile(__file__, script)
    os.chmod(script, 0o600)
    command = [str(SANDBOX), "-f", str(profile), str(PYTHON), "-I", "-S", str(script), "--worker", mode] + args
    process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": "/var/empty", "TMPDIR": str(scratch), "PYTHONDONTWRITEBYTECODE": "1"}, start_new_session=True, preexec_fn=lambda: worker_limits(limit), close_fds=True)
    return process


def parent_rss(pid):
    result = subprocess.run(["/bin/ps", "-o", "rss=", "-p", str(pid)], stdin=subprocess.DEVNULL, capture_output=True, timeout=2, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
    if result.returncode != 0 or not result.stdout.strip():
        return 0
    return int(result.stdout.strip().split()[0]) * 1024


def collect_worker(process, limit, deadline):
    selector = selectors.DefaultSelector()
    chunks = []
    length = 0
    try:
        for pipe in (process.stdout, process.stderr):
            os.set_blocking(pipe.fileno(), False)
            selector.register(pipe, selectors.EVENT_READ)
        while selector.get_map():
            must(time.monotonic() <= deadline, "worker-wall")
            must(parent_rss(process.pid) <= limit["worker_address_space_bytes"], "worker-rss")
            for key, _ in selector.select(0.1):
                block = os.read(key.fd, min(65536, limit["worker_output_bytes"] - length + 1))
                if not block:
                    selector.unregister(key.fileobj)
                    key.fileobj.close()
                    continue
                length += len(block)
                must(length <= limit["worker_output_bytes"], "worker-output")
                chunks.append(block)
        must(process.wait(timeout=max(0.01, deadline - time.monotonic())) == 0, "worker-exit")
        return b"".join(chunks)
    except subprocess.TimeoutExpired as e:
        raise Stop("worker-wall") from e
    finally:
        selector.close()
        if process.poll() is None:
            os.killpg(process.pid, 9)
        process.wait()
        for pipe in (process.stdout, process.stderr):
            if not pipe.closed:
                pipe.close()


def worker_canary(scratch, outside_read, outside_write):
    import socket
    outcomes = {}
    test = scratch / "canary-allowed"
    test.write_text("ok")
    outcomes["scratch_rw"] = test.read_text() == "ok"
    outcomes["stdlib"] = json.loads('{"ok":true}')["ok"]
    for key, action in (
        ("outside_read_denied", lambda: Path(outside_read).read_bytes()),
        ("outside_write_denied", lambda: Path(outside_write).write_bytes(b"unsafe")),
        ("network_denied", lambda: socket.socket().connect(("127.0.0.1", 9))),
        ("spawn_denied", lambda: subprocess.run([str(PYTHON), "-c", "pass"], check=True)),
    ):
        try:
            action()
        except PermissionError:
            outcomes[key] = True
        except OSError as e:
            outcomes[key] = e.errno in (1, 13)
        else:
            outcomes[key] = False
    print(json.dumps(outcomes, sort_keys=True))


def worker_scan_python(scratch, archive, expected, destination, limit):
    sys.path.insert(0, str(scratch / "decoder"))
    import zstandard  # pylint: disable=import-outside-toplevel
    source = json.loads(Path(expected).read_text(encoding="utf-8"))
    with open(archive, "rb") as compressed:
        # The library documents max_window_size in KiB, not bytes.
        decoder = zstandard.ZstdDecompressor(max_window_size=limit["zstd_window_bytes"] // 1024)
        with decoder.stream_reader(compressed, read_size=CHUNK) as stream:
            local = dict(limit, full=True)
            manifest, retained = scan_tar(stream, local, time.monotonic() + 600, project=True)
    comparison = compare_projection(manifest, source, limit)
    report = {"projection": comparison, "python_metadata": retained["python_json"], "licenses": retained["licenses"]}
    encoded = json.dumps(report, ensure_ascii=True, sort_keys=True).encode("utf-8")
    must(len(encoded) <= limit["result_bytes"], "worker-result-cap")
    with open(destination, "xb") as out:
        out.write(encoded)


def preflight(lock):
    check_inputs(lock)
    limit = lock["limits"]
    base = ROOT / "feasibility/tf00"
    scratch = Path(tempfile.mkdtemp(prefix=".t2t3-prebuilt-supplement-", dir=str(base))).resolve()
    outside_write = base / (".t2t3-prebuilt-canary-denied-" + str(os.getpid()))
    must(not outside_write.exists(), "outside-canary-exists")
    try:
        process = worker_command(scratch, "canary", [str(scratch), str(ROOT / "AGENTS.md"), str(outside_write)], limit)
        raw = collect_worker(process, limit, time.monotonic() + 15)
        result = json.loads(raw)
        must(result == {"scratch_rw": True, "stdlib": True, "outside_read_denied": True, "outside_write_denied": True, "network_denied": True, "spawn_denied": True}, "sandbox-canary")
        must(not outside_write.exists(), "sandbox-outside-write")
        return result
    finally:
        outside_write.unlink(missing_ok=True)
        shutil.rmtree(scratch)


def _read_result(path, cap):
    raw = path.read_bytes()
    must(len(raw) <= cap, "result-size")
    try:
        return json.loads(raw.split(b"```json\n", 1)[1].split(b"\n```", 1)[0])
    except (IndexError, ValueError) as e:
        raise Stop("result-json") from e


def write_result(path, value, cap):
    raw = ("# T2/T3 supplemental static evidence\n\n```json\n" + json.dumps(value, ensure_ascii=True, sort_keys=True, indent=2) + "\n```\n").encode("utf-8")
    must(len(raw) <= cap, "result-size")
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "wb") as out:
        out.write(raw)


def review_state(required):
    plan = (ROOT / "plans/TF00_T2_T3_PREBUILT_SUPPLEMENTAL_QUALIFICATION.md").read_text(encoding="utf-8")
    must(required in plan, "review-state-missing")


def go_binary():
    candidates = [Path("/Users/echo/.local/share/mise/installs/go/1.26.5/bin/go"), Path("/opt/homebrew/bin/go")]
    found = [p for p in candidates if p.is_file()]
    must(bool(found), "go-tool-missing")
    return str(found[0])


def inspect_decoder_assets(wheel, source, scratch, lock, budget):
    limit = lock["limits"]
    extracted = scratch / "decoder"
    extracted.mkdir(mode=0o700)
    wheel_manifest, wheel_info = scan_wheel(wheel, limit, decoder=True, extract_to=extracted)
    with gzip.open(source, "rb") as stream:
        source_manifest, source_info = scan_tar(stream, limit, time.monotonic() + 600)
    native = []
    for item in wheel_info["native"]:
        target = extracted / item["path"]
        must(target.is_file() and sha256(target) == item["sha256"], "decoder-native-drift")
        if target.read_bytes()[:4] in MACHO_MAGIC:
            native.append({"path": item["path"], "architecture": static_tool(["/usr/bin/lipo", "-info", str(target)], limit, budget), "loads": macho_loads(static_tool(["/usr/bin/otool", "-l", str(target)], limit, budget)), "linked": static_tool(["/usr/bin/otool", "-L", str(target)], limit, budget)})
    must(bool(native), "decoder-native-unclassified")
    must(any(is_license(x["path"]) for x in source_manifest), "decoder-source-license-missing")
    return {"wheel_members": len(wheel_manifest), "source_members": len(source_manifest), "metadata": wheel_info["metadata"], "wheel_licenses": wheel_info["licenses"], "source_licenses": source_info["licenses"], "native": native, "wheel_sha256": sha256(wheel), "sdist_sha256": sha256(source), "source_tag_commit": SOURCE_COMMIT, "provenance_limit": "dual-channel-digest-and-source-tag-only; no-attestation; no-reproducible-build-claim", "advisory_state": "requires-independent-review"}


def stage_decoder(lock):
    review_state("TechnicalCandidateReview=passed")
    must(not (HERE / "DECODER_RESULT.md").exists() and not (HERE / "RESULT.md").exists(), "stage-already-attempted")
    preflight(lock)
    limit = lock["limits"]
    base = ROOT / "feasibility/tf00"
    scratch = Path(tempfile.mkdtemp(prefix=".t2t3-prebuilt-supplement-", dir=str(base))).resolve()
    quarantine = Path(tempfile.mkdtemp(prefix=".t2t3-prebuilt-decoder-quarantine-", dir=str(base))).resolve()
    os.chmod(quarantine, 0o700)
    budget = {"metadata": 0, "transfer": 0, "tool_output": 0}
    transfers = []
    deadline = time.monotonic() + limit["stage_seconds"]
    finished = False
    try:
        validate_publisher(lock, "decoder", budget)
        files = {}
        for a in lock["artifacts"][:2]:
            path = scratch / a["name"]
            transfers.append(download_once(a, path, lock, budget, deadline))
            files[a["id"]] = path
        findings = inspect_decoder_assets(files["decoder_wheel"], files["decoder_sdist"], scratch, lock, budget)
        preserved = quarantine / lock["artifacts"][0]["name"]
        shutil.copyfile(files["decoder_wheel"], preserved)
        os.chmod(preserved, 0o600)
        must(sha256(preserved) == lock["artifacts"][0]["sha256"] and preserved.stat().st_size == lock["artifacts"][0]["bytes"], "quarantine-drift")
        value = {"stage": "decoder-evidence-review-pending", "qualification": "not-qualified", "findings": findings, "transfers": transfers, "budget": budget, "quarantine": str(preserved), "review": "pending"}
        write_result(HERE / "DECODER_RESULT.md", value, limit["decoder_result_bytes"])
        finished = True
        return value
    except BaseException as e:
        shutil.rmtree(quarantine, ignore_errors=True)
        if not (HERE / "RESULT.md").exists():
            write_result(HERE / "RESULT.md", {"stage": "decoder", "qualification": "not-qualified", "stop": e.code if isinstance(e, Stop) else type(e).__name__, "transfers": transfers, "budget": budget}, limit["result_bytes"])
        raise
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
        if not finished:
            shutil.rmtree(quarantine, ignore_errors=True)


def inspect_cli(path, scratch, lock, budget):
    limit = dict(lock["limits"], full=True, full_expanded_bytes=512 * CHUNK, full_members=25000)
    extracted = scratch / "temporal-static-only"
    with gzip.open(path, "rb") as stream:
        manifest, retained = scan_tar(stream, limit, time.monotonic() + 600, extract=("temporal", extracted))
    must(extracted.is_file(), "cli-binary-missing")
    expected = next(x for x in json.loads((ROOT / lock["authority"]["recovery_result"]).read_text().split("```json\n", 1)[1].split("\n```", 1)[0])["scan"] if x["artifact"] == "temporal_cli_1.9.1_darwin_arm64.tar.gz")["manifest"]
    must({x["path"]: x for x in manifest} == {x["path"]: x for x in expected}, "cli-manifest-drift")
    must(extracted.stat().st_size <= lock["limits"]["scratch_bytes"], "cli-extract-size")
    must(extracted.open("rb").read(4) in MACHO_MAGIC, "cli-not-macho")
    go_text = static_tool([go_binary(), "version", "-m", str(extracted)], lock["limits"], budget)
    lipo = static_tool(["/usr/bin/lipo", "-info", str(extracted)], lock["limits"], budget)
    loads = macho_loads(static_tool(["/usr/bin/otool", "-l", str(extracted)], lock["limits"], budget))
    must("go.temporal.io/server" in go_text and "v1.32.0" in go_text and "github.com/temporalio/ui-server/v2" in go_text and "v2.54.1" in go_text, "cli-component-identity")
    return {"manifest_match": True, "go_build_info": go_text, "architectures": lipo, "loads": loads, "licenses": retained["licenses"]}


def inspect_protobuf(path, scratch, lock, budget):
    extracted = scratch / "protobuf-native"
    extracted.mkdir(mode=0o700)
    manifest, retained = scan_wheel(path, lock["limits"], extract_to=extracted)
    expected = next(x for x in json.loads((ROOT / lock["authority"]["recovery_result"]).read_text().split("```json\n", 1)[1].split("\n```", 1)[0])["scan"] if x["artifact"] == "protobuf-7.36.2-cp310-abi3-macosx_10_9_universal2.whl")["manifest"]
    must({x["path"]: x for x in manifest} == {x["path"]: x for x in expected}, "protobuf-manifest-drift")
    native = []
    for item in retained["native"]:
        binary = extracted / item["path"]
        must(binary.is_file() and sha256(binary) == item["sha256"], "protobuf-native-drift")
        with binary.open("rb") as f:
            must(f.read(4) in MACHO_MAGIC, "protobuf-not-macho")
        native.append({"path": item["path"], "architectures": static_tool(["/usr/bin/lipo", "-info", str(binary)], lock["limits"], budget), "loads": macho_loads(static_tool(["/usr/bin/otool", "-l", str(binary)], lock["limits"], budget)), "linked": static_tool(["/usr/bin/otool", "-L", str(binary)], lock["limits"], budget)})
    must(bool(native), "protobuf-native-missing")
    return {"manifest_match": True, "metadata": retained["metadata"], "licenses": retained["licenses"], "native": native}


def stage_assets(lock):
    review_state("TechnicalCandidateReview=passed")
    review_state("DecoderEvidenceReview=passed")
    must((HERE / "DECODER_RESULT.md").is_file() and not (HERE / "RESULT.md").exists(), "stage-state")
    decoder = _read_result(HERE / "DECODER_RESULT.md", lock["limits"]["decoder_result_bytes"])
    must(decoder["stage"] == "decoder-evidence-review-pending" and decoder["findings"]["wheel_sha256"] == lock["artifacts"][0]["sha256"], "decoder-result-state")
    quarantine_file = Path(decoder["quarantine"])
    must(quarantine_file.parent.name.startswith(".t2t3-prebuilt-decoder-quarantine-") and quarantine_file.parent.parent == ROOT / "feasibility/tf00", "quarantine-path")
    must(not quarantine_file.is_symlink() and quarantine_file.is_file() and quarantine_file.stat().st_nlink == 1 and quarantine_file.stat().st_size == lock["artifacts"][0]["bytes"] and sha256(quarantine_file) == lock["artifacts"][0]["sha256"], "quarantine-drift")
    preflight(lock)
    limit = lock["limits"]
    scratch = Path(tempfile.mkdtemp(prefix=".t2t3-prebuilt-supplement-", dir=str(ROOT / "feasibility/tf00"))).resolve()
    budget = dict(decoder["budget"])
    transfers = list(decoder["transfers"])
    deadline = time.monotonic() + limit["stage_seconds"]
    try:
        validate_publisher(lock, "assets", budget)
        shutil.copyfile(quarantine_file, scratch / lock["artifacts"][0]["name"])
        must(sha256(scratch / lock["artifacts"][0]["name"]) == lock["artifacts"][0]["sha256"], "decoder-copy-drift")
        decoder_tree = scratch / "decoder"
        decoder_tree.mkdir(mode=0o700)
        scan_wheel(scratch / lock["artifacts"][0]["name"], limit, decoder=True, extract_to=decoder_tree)
        paths = {}
        for a in lock["artifacts"][2:]:
            target = scratch / a["name"]
            transfers.append(download_once(a, target, lock, budget, deadline))
            paths[a["id"]] = target
        expected = recovery_manifest(lock)
        expected_file = scratch / "expected.json"
        expected_file.write_text(json.dumps(expected, ensure_ascii=True), encoding="utf-8")
        result_file = scratch / "python-scan.json"
        worker = worker_command(scratch, "scan-python", [str(scratch), str(paths["python_full"]), str(expected_file), str(result_file), json.dumps(limit)], limit)
        collect_worker(worker, limit, deadline)
        must(result_file.is_file() and result_file.stat().st_size <= limit["result_bytes"], "python-scan-result")
        python_evidence = json.loads(result_file.read_text(encoding="utf-8"))
        must(python_evidence["projection"]["equal"], "python-projection-mismatch")
        cli = inspect_cli(paths["cli"], scratch, lock, budget)
        protobuf = inspect_protobuf(paths["protobuf"], scratch, lock, budget)
        must(sum(p.stat().st_size for p in scratch.rglob("*") if p.is_file()) <= limit["scratch_bytes"], "scratch-size")
        value = {"stage": "static-assessment-pending-independent-review", "qualification": "not-qualified", "reason": "license-provenance-advisory-assessment-pending", "decoder_result_sha256": sha256(HERE / "DECODER_RESULT.md"), "transfers": transfers, "budget": budget, "python": python_evidence, "cli": cli, "protobuf": protobuf, "advisory_state": "unresolved; manual official-source review required"}
        write_result(HERE / "RESULT.md", value, limit["result_bytes"])
        return value
    except BaseException as e:
        if not (HERE / "RESULT.md").exists():
            write_result(HERE / "RESULT.md", {"stage": "assets", "qualification": "not-qualified", "stop": e.code if isinstance(e, Stop) else type(e).__name__, "decoder_result_sha256": sha256(HERE / "DECODER_RESULT.md"), "transfers": transfers, "budget": budget}, limit["result_bytes"])
        raise
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
        shutil.rmtree(quarantine_file.parent, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=("offline", "decoder", "assets"), default="offline")
    parser.add_argument("--worker", choices=("canary", "scan-python"))
    parser.add_argument("worker_args", nargs="*")
    args = parser.parse_args()
    if args.worker:
        if args.worker == "canary":
            must(len(args.worker_args) == 3, "worker-args")
            worker_canary(Path(args.worker_args[0]), args.worker_args[1], args.worker_args[2])
        else:
            must(len(args.worker_args) == 5, "worker-args")
            worker_scan_python(Path(args.worker_args[0]), args.worker_args[1], args.worker_args[2], args.worker_args[3], json.loads(args.worker_args[4]))
        return
    lock = locks()
    check_inputs(lock)
    if args.stage == "offline":
        print(json.dumps({"sandbox_canaries": preflight(lock), "authority": "matched", "artifact_gets": 0}, sort_keys=True))
    elif args.stage == "decoder":
        stage_decoder(lock)
    else:
        stage_assets(lock)


if __name__ == "__main__":
    try:
        main()
    except Stop as e:
        print("STOP:" + e.code, file=sys.stderr)
        sys.exit(2)
