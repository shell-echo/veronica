#!/usr/bin/env python3
"""Acquire the exact T2/T3 toolchain without starting a Temporal runtime."""

from __future__ import annotations

import argparse
import contextlib
import email.parser
import hashlib
import http.client
import ipaddress
import json
import os
import platform
import re
import resource
import shutil
import signal
import socket
import ssl
import stat
import subprocess
import sys
import tarfile
import threading
import time
import unicodedata
import zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import urljoin, urlsplit


CANDIDATE_DIR = Path(__file__).resolve().parent
REPOSITORY_ROOT = CANDIDATE_DIR.parents[2]
LOCKS_PATH = CANDIDATE_DIR / "LOCKS.json"
RECORD_NAME = "ACQUISITION_RECORD.json"
READ_CHUNK = 1024 * 1024
USER_AGENT = "veronica-tf00-t2-t3-acquisition-v1/1"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9_.+@-]+$")
FORBIDDEN_PROCESS_NAMES = {
    "apt",
    "apt-get",
    "brew",
    "curl",
    "dnf",
    "git",
    "npm",
    "port",
    "wget",
    "yum",
}
ALLOWED_TOP_LEVEL_PROGRAMS = {
    "./configure",
    "/usr/bin/make",
    "/usr/bin/otool",
    "/usr/sbin/lsof",
    "/usr/bin/sw_vers",
    "/usr/bin/uname",
    "/usr/bin/xcrun",
    "/usr/bin/tar",
    "/tmp/veronica-tf00-t2-t3-acquisition-v1/python-3.14.7/bin/python3.14",
    "/tmp/veronica-tf00-t2-t3-acquisition-v1/temporal-cli-1.9.1/temporal",
    "/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/clang",
}
FORBIDDEN_AMBIENT_ENV = {
    "all_proxy",
    "curl_ca_bundle",
    "git_askpass",
    "http_proxy",
    "https_proxy",
    "netrc",
    "no_proxy",
    "pip_cert",
    "pip_config_file",
    "pip_extra_index_url",
    "pip_index_url",
    "pip_trusted_host",
    "pythonhome",
    "pythonpath",
    "requests_ca_bundle",
    "ssh_askpass",
    "ssl_cert_dir",
    "ssl_cert_file",
    "sslkeylogfile",
}


class AcquisitionError(RuntimeError):
    """A fail-closed acquisition error whose details are not published."""


class ExecutionGateClosed(AcquisitionError):
    """The independently reviewed execution authorization is absent."""


class ResourceLimitError(AcquisitionError):
    """A bounded resource envelope was exceeded."""


class ProcessError(AcquisitionError):
    """An owned process failed or could not be reaped."""


def reject_duplicate_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise AcquisitionError("duplicate JSON key")
        result[key] = value
    return result


def load_json(path):
    raw = checked_regular_bytes(path, text=True)
    try:
        value = json.loads(raw, object_pairs_hook=reject_duplicate_pairs)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise AcquisitionError("invalid JSON") from error
    if not isinstance(value, dict):
        raise AcquisitionError("JSON root must be an object")
    return value


def canonical_json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def sha256_bytes(value):
    return hashlib.sha256(value).hexdigest()


def sha256_path(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while True:
            block = stream.read(READ_CHUNK)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def checked_regular_bytes(path, text=False):
    details = path.lstat()
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISREG(details.st_mode) or details.st_nlink != 1:
        raise AcquisitionError("required file is not a single-link regular file")
    data = path.read_bytes()
    if text:
        if not data.endswith(b"\n") or b"\r" in data or b"\x00" in data:
            raise AcquisitionError("text file is not canonical LF text")
        data.decode("utf-8")
    return data


def safe_absolute(path):
    absolute = Path(os.path.abspath(os.fspath(path)))
    if absolute != path:
        raise AcquisitionError("path is not exact absolute path")
    return absolute


def ensure_below(path, root):
    absolute = Path(os.path.abspath(os.fspath(path)))
    expected_root = Path(os.path.abspath(os.fspath(root)))
    try:
        absolute.relative_to(expected_root)
    except ValueError as error:
        raise AcquisitionError("path escapes owned root") from error
    return absolute


def candidate_manifest(locks, require_preexecution=False):
    names = tuple(locks["candidate"]["allowed_files_before_execution"])
    actual = tuple(sorted(path.name for path in CANDIDATE_DIR.iterdir()))
    allowed = [tuple(sorted(names))]
    if not require_preexecution:
        allowed.append(tuple(sorted(names + (RECORD_NAME,))))
    if actual not in allowed:
        raise ExecutionGateClosed("candidate namespace is not the exact preexecution three-file set")
    files = []
    for name in names:
        path = CANDIDATE_DIR / name
        raw = checked_regular_bytes(path, text=True)
        files.append({"path": name, "bytes": len(raw), "sha256": sha256_bytes(raw)})
    subject = {"acquisition_id": locks["acquisition_id"], "files": files}
    return "sha256:" + sha256_bytes(canonical_json_bytes(subject)), subject


def parse_detail_fields(text):
    candidates = []
    for match in re.finditer(r"`([^`]*AcquisitionTechnicalCandidateState=[^`]*)`", text):
        fields = {}
        for item in match.group(1).split("; "):
            if "=" in item:
                key, value = item.split("=", 1)
                fields[key] = value
        candidates.append(fields)
    if len(candidates) != 1:
        raise ExecutionGateClosed("reader candidate detail is absent or repeated")
    return candidates[0]


def require_execution_gate(locks):
    manifest_digest, manifest = candidate_manifest(locks, require_preexecution=True)
    expected_tuple = locks["candidate"]["execution_reader_tuple"]
    required_fields = locks["candidate"]["required_reader_fields"]
    required_manifest = manifest_digest
    for relative in locks["readers"]:
        raw = checked_regular_bytes(REPOSITORY_ROOT / relative, text=True)
        text = raw.decode("utf-8")
        if text.count(expected_tuple) != 1:
            raise ExecutionGateClosed("reader execution tuple is absent or repeated")
        fields = parse_detail_fields(text)
        for key, value in required_fields.items():
            if fields.get(key) != value:
                raise ExecutionGateClosed("reader authorization field mismatch")
        if fields.get("AcquisitionTechnicalCandidateManifestSHA256") != required_manifest:
            raise ExecutionGateClosed("reader candidate manifest binding mismatch")
    return manifest_digest, manifest


def validate_immutable_inputs(locks):
    authority = locks["authority"]
    for path_key, digest_key in (
        ("static_manifest_path", "static_manifest_sha256"),
        ("correction_locks_path", "correction_locks_sha256"),
    ):
        path = REPOSITORY_ROOT / authority[path_key]
        if sha256_bytes(checked_regular_bytes(path)) != authority[digest_key]:
            raise AcquisitionError("immutable authority input drift")
    record = REPOSITORY_ROOT / locks["paths"]["record"]
    if record.exists() or record.is_symlink():
        raise AcquisitionError("acquisition record already exists")
    root = Path(locks["paths"]["root"])
    if root.exists() or root.is_symlink():
        raise AcquisitionError("acquisition root is foreign or already exists")
    if shutil.disk_usage(root.parent).free < locks["resources"]["root_bytes"]:
        raise ResourceLimitError("insufficient bounded scratch capacity")
    ambient = {key.casefold() for key, value in os.environ.items() if value}
    if ambient.intersection(FORBIDDEN_AMBIENT_ENV):
        raise AcquisitionError("ambient network or credential configuration is forbidden")


def clean_probe_environment():
    return {
        "HOME": "/var/empty",
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
        "PYTHONNOUSERSITE": "1",
        "PYTHONPATH": "",
    }


def kill_and_reap(process, grace):
    if process.poll() is None:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGTERM)
        deadline = time.monotonic() + grace
        while process.poll() is None and time.monotonic() < deadline:
            time.sleep(0.05)
        if process.poll() is None:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGKILL)
    try:
        process.wait(timeout=max(grace, 1))
    except subprocess.TimeoutExpired as error:
        raise ProcessError("owned process was not reaped") from error


def run_probe(argv, timeout=15):
    process = subprocess.Popen(
        argv,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=clean_probe_environment(),
        start_new_session=True,
    )
    try:
        stdout, stderr = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired as error:
        kill_and_reap(process, 5)
        raise ProcessError("host probe deadline") from error
    if len(stdout) > 1024 * 1024 or len(stderr) > 1024 * 1024:
        raise ResourceLimitError("host probe output cap")
    if process.returncode != 0:
        raise ProcessError("host probe failed")
    return stdout.decode("utf-8", "strict").strip(), stderr.decode("utf-8", "strict").strip()


def observe_host(locks):
    host = locks["host"]
    product, _ = run_probe(["/usr/bin/sw_vers", "-productVersion"])
    build, _ = run_probe(["/usr/bin/sw_vers", "-buildVersion"])
    machine, _ = run_probe(["/usr/bin/uname", "-m"])
    clang, _ = run_probe([host["clang"]["path"], "--version"])
    sdk, _ = run_probe(["/usr/bin/xcrun", "--sdk", "macosx", "--show-sdk-version"])
    make, _ = run_probe([host["make"]["path"], "--version"])
    tar, _ = run_probe([host["tar"]["path"], "--version"])
    if product != host["macos"] or build != host["build"] or machine != host["architecture"]:
        raise AcquisitionError("host platform lock drift")
    if "Apple clang version " + host["clang"]["version"] not in clang:
        raise AcquisitionError("clang lock drift")
    if sdk != host["sdk"]["version"] or not Path(host["sdk"]["path"]).is_dir():
        raise AcquisitionError("SDK lock drift")
    if "GNU Make " + host["make"]["version"] not in make:
        raise AcquisitionError("make lock drift")
    if "bsdtar " + host["tar"]["version"] not in tar:
        raise AcquisitionError("tar lock drift")
    for item in host["homebrew_inputs"].values():
        path = Path(item["path"])
        if not path.is_dir() or path.name != item["version"]:
            raise AcquisitionError("read-only Homebrew input drift")
    return {
        "architecture": machine,
        "clang_output_sha256": "sha256:" + sha256_bytes((clang + "\n").encode()),
        "macos": product,
        "macos_build": build,
        "make_output_sha256": "sha256:" + sha256_bytes((make + "\n").encode()),
        "sdk": sdk,
        "tar_output_sha256": "sha256:" + sha256_bytes((tar + "\n").encode()),
    }


def validated_url(url, allowed_hosts):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.username is not None or parsed.password is not None:
        raise AcquisitionError("URL authority is not permitted")
    if parsed.port not in (None, 443) or parsed.hostname not in allowed_hosts:
        raise AcquisitionError("URL host or port is not permitted")
    try:
        ipaddress.ip_address(parsed.hostname)
    except ValueError:
        pass
    else:
        raise AcquisitionError("IP-literal URL is forbidden")
    if not parsed.path.startswith("/") or parsed.fragment:
        raise AcquisitionError("URL path or fragment is invalid")
    return parsed


def public_hop(url, status):
    parsed = urlsplit(url)
    return {
        "host": parsed.hostname,
        "path": parsed.path,
        "query_present": bool(parsed.query),
        "scheme": parsed.scheme,
        "status": status,
    }


def https_response(method, url, allowed_hosts, body=None, headers=None, connect_timeout=15):
    parsed = validated_url(url, allowed_hosts)
    context = ssl.create_default_context()
    connection = http.client.HTTPSConnection(parsed.hostname, 443, timeout=connect_timeout, context=context)
    target = parsed.path + (("?" + parsed.query) if parsed.query else "")
    request_headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if headers:
        request_headers.update(headers)
    connection.request(method, target, body=body, headers=request_headers)
    response = connection.getresponse()
    if connection.sock is not None:
        connection.sock.settimeout(30)
    return connection, response


def read_capped_response(response, cap, expected_size=None, deadline=None):
    header = response.getheader("Content-Length")
    if expected_size is not None:
        if header is None or not header.isdigit() or int(header) != expected_size:
            raise AcquisitionError("artifact Content-Length mismatch")
    elif header is not None and (not header.isdigit() or int(header) > cap):
        raise ResourceLimitError("metadata Content-Length cap")
    result = bytearray()
    while True:
        if deadline is not None and time.monotonic() >= deadline:
            raise AcquisitionError("network phase deadline")
        try:
            block = response.read(min(READ_CHUNK, cap + 1 - len(result)))
        except socket.timeout as error:
            raise AcquisitionError("network no-progress deadline") from error
        if not block:
            break
        result.extend(block)
        if len(result) > cap:
            raise ResourceLimitError("network response cap")
    if expected_size is not None and len(result) != expected_size:
        raise AcquisitionError("artifact body size mismatch")
    return bytes(result)


def request_metadata(method, url, body, locks, ledger, deadline):
    if time.monotonic() >= deadline:
        raise AcquisitionError("preflight metadata deadline")
    network = locks["network"]
    connection = None
    try:
        connection, response = https_response(
            method,
            url,
            set(network["metadata_hosts"]),
            body=body,
            headers={"Content-Type": "application/json"} if body is not None else None,
            connect_timeout=network["connect_timeout_seconds"],
        )
        if response.status != 200:
            raise AcquisitionError("metadata response status mismatch")
        data = read_capped_response(response, network["metadata_response_bytes"], deadline=deadline)
        ledger.append(
            {
                "body_bytes": len(data),
                "body_sha256": "sha256:" + sha256_bytes(data),
                "hop": public_hop(url, response.status),
                "method": method,
            }
        )
        if sum(item["body_bytes"] for item in ledger) > network["metadata_aggregate_bytes"]:
            raise ResourceLimitError("metadata aggregate cap")
        return data
    finally:
        if connection is not None:
            connection.close()


def metadata_license(info):
    expression = info.get("license_expression")
    if isinstance(expression, str) and expression.strip():
        return expression.strip()
    license_value = info.get("license")
    if isinstance(license_value, str):
        return license_value.strip()
    return ""


def requirement_name(value):
    match = re.match(r"^\s*([A-Za-z0-9_.-]+)", value)
    if not match:
        raise AcquisitionError("invalid Requires-Dist entry")
    return match.group(1).lower().replace("_", "-")


def normalized_requirement(value):
    name = requirement_name(value)
    requirement, separator, marker = value.partition(";")
    head = requirement[len(re.match(r"^\s*([A-Za-z0-9_.-]+)", requirement).group(0)):]
    if "[" in head or "]" in head:
        raise AcquisitionError("dependency extras are not selected")
    specifiers = []
    for operator, version in re.findall(r"(===|==|!=|~=|<=|>=|<|>)\s*([A-Za-z0-9.*+!-]+)", head):
        pieces = version.split(".")
        while len(pieces) > 1 and pieces[-1] == "0":
            pieces.pop()
        specifiers.append((operator, ".".join(pieces)))
    marker_value = re.sub(r"\s+", " ", marker.replace('"', "'").strip()) if separator else ""
    return name, tuple(sorted(specifiers)), marker_value


def active_requirement(value):
    if ";" in value and "extra" in value.split(";", 1)[1].casefold():
        return False
    _, _, marker = normalized_requirement(value)
    if not marker:
        return True
    lowered = marker.casefold()
    if "extra" in lowered:
        return False
    if "python_full_version" in lowered and "< '3.11'" in lowered:
        return False
    raise AcquisitionError("unsupported dependency marker drift")


def validate_pypi_projection(name, expected, document, locks):
    info = document.get("info")
    urls = document.get("urls")
    if not isinstance(info, dict) or not isinstance(urls, list):
        raise AcquisitionError("PyPI projection structure mismatch")
    if info.get("version") != expected["version"]:
        raise AcquisitionError("PyPI version drift")
    if any(bool(item.get("yanked")) for item in urls if isinstance(item, dict)):
        raise AcquisitionError("PyPI artifact is yanked")
    locked_artifacts = [
        item
        for item in locks["artifacts"]
        if item["role"] in ("sdk-wheel", "sdk-dependency-wheel")
        and item["id"].startswith(name + "-")
    ]
    if name != "pip":
        if len(locked_artifacts) != 1:
            raise AcquisitionError("PyPI artifact projection lock missing")
        locked = locked_artifacts[0]
        matches = [
            item
            for item in urls
            if isinstance(item, dict)
            and item.get("filename") == locked["filename"]
            and item.get("size") == locked["bytes"]
            and isinstance(item.get("digests"), dict)
            and item["digests"].get("sha256") == locked["sha256"]
            and item.get("url") == locked["url"]
            and not item.get("yanked")
        ]
        if len(matches) != 1:
            raise AcquisitionError("PyPI exact file projection drift")
    observed_license = metadata_license(info)
    aliases = locks["licenses"]["accepted_metadata_aliases"].get(name, {})
    normalized_license = aliases.get(observed_license, observed_license)
    if normalized_license != expected["license"]:
        raise AcquisitionError("PyPI license drift")
    raw_requirements = info.get("requires_dist") or []
    if not isinstance(raw_requirements, list) or any(not isinstance(item, str) for item in raw_requirements):
        raise AcquisitionError("PyPI requirement metadata mismatch")
    expected_requirements = {normalized_requirement(item) for item in expected["requires_dist"]}
    observed_requirements = {
        normalized_requirement(item) for item in raw_requirements if "extra" not in item.casefold()
    }
    if observed_requirements != expected_requirements:
        raise AcquisitionError("dependency closure drift")
    active = {normalized_requirement(item) for item in raw_requirements if active_requirement(item)}
    expected_active = {normalized_requirement(item) for item in expected["requires_dist"] if active_requirement(item)}
    if active != expected_active:
        raise AcquisitionError("active dependency closure drift")
    if "requires_python" in expected and info.get("requires_python") != expected["requires_python"]:
        raise AcquisitionError("Requires-Python drift")
    if "license_file_count" in expected:
        license_files = info.get("license_files")
        if not isinstance(license_files, list) or len(license_files) != expected["license_file_count"]:
            raise AcquisitionError("license file projection drift")
    else:
        license_files = []
    if name == "temporalio" and "Programming Language :: Python :: 3.14" not in (info.get("classifiers") or []):
        raise AcquisitionError("Python 3.14 support classifier drift")
    return {
        "license": normalized_license,
        "license_files": sorted(license_files),
        "license_files_sha256": "sha256:" + sha256_bytes(canonical_json_bytes(sorted(license_files))),
        "requires_dist_sha256": "sha256:" + sha256_bytes(canonical_json_bytes(sorted(raw_requirements))),
        "version": info["version"],
    }


def collect_official_metadata(locks, preflight_deadline):
    if time.monotonic() > preflight_deadline:
        raise AcquisitionError("action deadline")
    ledger = []
    projections = {}
    packages = locks["metadata"]["packages"]
    for name, expected in packages.items():
        normalized = name.replace("-", "_")
        url = "https://pypi.org/pypi/{}/{}/json".format(normalized, expected["version"])
        raw = request_metadata("GET", url, None, locks, ledger, preflight_deadline)
        document = json.loads(raw, object_pairs_hook=reject_duplicate_pairs)
        projections[name] = validate_pypi_projection(name, expected, document, locks)
    raw_license = request_metadata(
        "GET", locks["metadata"]["python_license_url"], None, locks, ledger, preflight_deadline
    )
    if sha256_bytes(raw_license) != locks["metadata"]["python_license_sha256"]:
        raise AcquisitionError("CPython license digest drift")
    raw_release = request_metadata(
        "GET", locks["metadata"]["python_release_url"], None, locks, ledger, preflight_deadline
    )
    if b"Python 3.14.7" not in raw_release:
        raise AcquisitionError("CPython release page drift")
    github = {}
    for repository in locks["advisories"]["github_repositories"]:
        url = "https://api.github.com/repos/{}/security-advisories?per_page=100".format(repository)
        raw = request_metadata("GET", url, None, locks, ledger, preflight_deadline)
        value = json.loads(raw, object_pairs_hook=reject_duplicate_pairs)
        if value != []:
            raise AcquisitionError("GitHub advisory observation is positive")
        github[repository] = 0
    osv = {}
    for query in locks["advisories"]["osv_packages"]:
        body = canonical_json_bytes({"package": {"ecosystem": query["ecosystem"], "name": query["name"]}, "version": query["version"]})
        raw = request_metadata("POST", "https://api.osv.dev/v1/query", body, locks, ledger, preflight_deadline)
        value = json.loads(raw, object_pairs_hook=reject_duplicate_pairs)
        vulnerabilities = value.get("vulns", [])
        if vulnerabilities != []:
            raise AcquisitionError("OSV advisory observation is positive")
        osv[query["name"]] = 0
    return {"github": github, "ledger": ledger, "osv": osv, "packages": projections}


def write_exclusive_json(path, value):
    raw = canonical_json_bytes(value)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, "wb", closefd=False) as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        os.close(descriptor)


def write_all(descriptor, data):
    view = memoryview(data)
    while view:
        written = os.write(descriptor, view)
        if written <= 0:
            raise OSError("short file write")
        view = view[written:]


def claim_root(locks):
    root = safe_absolute(Path(locks["paths"]["root"]))
    try:
        os.mkdir(root, 0o700)
    except FileExistsError as error:
        raise AcquisitionError("foreign acquisition root") from error
    marker = root / ".owner.json"
    try:
        write_exclusive_json(
            marker,
            {"acquisition_id": locks["acquisition_id"], "plan_token": locks["authority"]["plan_token"]},
        )
        descriptor = os.open(root, os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    except BaseException:
        try:
            if list(root.iterdir()) == []:
                root.rmdir()
        finally:
            raise
    return root


def create_owned_subpaths(root, locks):
    current = sorted(path.name for path in root.iterdir())
    if current != [".owner.json"]:
        raise AcquisitionError("owner marker is not the first child")
    for name in locks["paths"]["subpaths"]:
        if not SAFE_NAME_RE.fullmatch(name) or "/" in name:
            raise AcquisitionError("invalid locked subpath")
        os.mkdir(root / name, 0o700)


def root_usage(root):
    total = 0
    for directory, directory_names, file_names in os.walk(root, followlinks=False):
        base = Path(directory)
        for name in directory_names + file_names:
            path = base / name
            details = path.lstat()
            total += details.st_size
    return total


def process_group_stats(pgid):
    output, _ = run_probe(["/bin/ps", "-axo", "pid=,pgid=,rss=,comm="], timeout=5)
    members = []
    for line in output.splitlines():
        parts = line.strip().split(None, 3)
        if len(parts) != 4:
            continue
        try:
            pid, group, rss_kib = int(parts[0]), int(parts[1]), int(parts[2])
        except ValueError:
            continue
        if group == pgid:
            members.append({"command": Path(parts[3]).name, "pid": pid, "rss_bytes": rss_kib * 1024})
    return members


def listening_pids(pids):
    if not pids:
        return []
    argv = ["/usr/sbin/lsof", "-nP", "-a", "-p", ",".join(str(pid) for pid in pids), "-iTCP", "-sTCP:LISTEN"]
    process = subprocess.Popen(
        argv,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=clean_probe_environment(),
        start_new_session=True,
    )
    try:
        stdout, stderr = process.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        kill_and_reap(process, 1)
        raise ProcessError("listener probe deadline")
    if len(stdout) > 1024 * 1024 or len(stderr) > 1024 * 1024:
        raise ResourceLimitError("listener probe output cap")
    if process.returncode not in (0, 1):
        raise ProcessError("listener probe failed")
    if process.returncode == 1:
        return []
    lines = stdout.decode("utf-8", "replace").splitlines()
    return lines[1:] if lines else []


class BoundedRunner:
    def __init__(self, root, locks, action_deadline):
        self.root = root
        self.locks = locks
        self.action_deadline = action_deadline
        self.log_bytes = 0
        self.processes = []
        self.counter = 0

    def _check_program(self, argv):
        if not argv or not isinstance(argv[0], str):
            raise ProcessError("empty process argv")
        if Path(argv[0]).name in FORBIDDEN_PROCESS_NAMES:
            raise ProcessError("forbidden package or network command")
        if argv[0] not in ALLOWED_TOP_LEVEL_PROGRAMS:
            raise ProcessError("top-level process is outside the allowlist")

    def run(self, label, argv, cwd, env, timeout, allow_codes=(0,)):
        self._check_program(argv)
        if time.monotonic() >= min(self.action_deadline, timeout):
            raise ProcessError("process deadline exhausted")
        self.counter += 1
        logs = self.root / "logs"
        stdout_path = logs / ("{:03d}-{}.stdout".format(self.counter, label))
        stderr_path = logs / ("{:03d}-{}.stderr".format(self.counter, label))
        stdout_file = stdout_path.open("xb")
        stderr_file = stderr_path.open("xb")
        per_stream = self.locks["resources"]["log_stream_bytes"]
        states = {
            "stdout": {"bytes": 0, "digest": hashlib.sha256(), "overflow": False},
            "stderr": {"bytes": 0, "digest": hashlib.sha256(), "overflow": False},
        }

        def preexec():
            os.umask(0o077)
            resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
            resource.setrlimit(resource.RLIMIT_FSIZE, (self.locks["resources"]["root_bytes"],) * 2)
            if hasattr(resource, "RLIMIT_AS"):
                resource.setrlimit(resource.RLIMIT_AS, (self.locks["resources"]["rss_bytes"],) * 2)

        process = subprocess.Popen(
            argv,
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
            preexec_fn=preexec,
        )
        identity = {
            "argv_sha256": "sha256:" + sha256_bytes(canonical_json_bytes(argv)),
            "label": label,
            "pgid": process.pid,
            "pid": process.pid,
        }
        self.processes.append(identity)

        def drain(stream, destination, state):
            while True:
                block = stream.read(65536)
                if not block:
                    break
                state["digest"].update(block)
                state["bytes"] += len(block)
                if state["bytes"] <= per_stream:
                    destination.write(block)
                else:
                    state["overflow"] = True

        threads = [
            threading.Thread(target=drain, args=(process.stdout, stdout_file, states["stdout"]), daemon=True),
            threading.Thread(target=drain, args=(process.stderr, stderr_file, states["stderr"]), daemon=True),
        ]
        for thread in threads:
            thread.start()
        breach = None
        next_monitor = 0.0
        try:
            while process.poll() is None:
                now = time.monotonic()
                if now >= min(self.action_deadline, timeout):
                    breach = "process deadline"
                    break
                if states["stdout"]["overflow"] or states["stderr"]["overflow"]:
                    breach = "per-stream log cap"
                    break
                if now >= next_monitor:
                    members = process_group_stats(process.pid)
                    if len(members) > self.locks["resources"]["max_concurrent_descendants"] + 1:
                        breach = "process descendant cap"
                        break
                    if sum(item["rss_bytes"] for item in members) > self.locks["resources"]["rss_bytes"]:
                        breach = "aggregate RSS cap"
                        break
                    if any(item["command"] in FORBIDDEN_PROCESS_NAMES for item in members):
                        breach = "forbidden descendant command"
                        break
                    if listening_pids([item["pid"] for item in members]):
                        breach = "listener activity"
                        break
                    if root_usage(self.root) > self.locks["resources"]["root_bytes"]:
                        breach = "owned root cap"
                        break
                    next_monitor = now + 1.0
                time.sleep(0.05)
            if breach is not None:
                kill_and_reap(process, self.locks["resources"]["termination_grace_seconds"])
        finally:
            if process.poll() is None:
                kill_and_reap(process, self.locks["resources"]["termination_grace_seconds"])
            for thread in threads:
                thread.join(timeout=5)
            stdout_file.flush()
            stderr_file.flush()
            os.fsync(stdout_file.fileno())
            os.fsync(stderr_file.fileno())
            stdout_file.close()
            stderr_file.close()
        members = process_group_stats(process.pid)
        if members:
            raise ProcessError("owned process group remains")
        for state in states.values():
            self.log_bytes += min(state["bytes"], per_stream)
        if self.log_bytes > self.locks["resources"]["log_aggregate_bytes"]:
            raise ResourceLimitError("aggregate log cap")
        identity.update(
            {
                "exit_code": process.returncode,
                "stderr_bytes": states["stderr"]["bytes"],
                "stderr_sha256": "sha256:" + states["stderr"]["digest"].hexdigest(),
                "stdout_bytes": states["stdout"]["bytes"],
                "stdout_sha256": "sha256:" + states["stdout"]["digest"].hexdigest(),
            }
        )
        if breach is not None:
            raise ResourceLimitError(breach)
        if process.returncode not in allow_codes:
            raise ProcessError("owned process failed")
        return identity, stdout_path.read_bytes(), stderr_path.read_bytes()


def download_artifact(artifact, destination, locks, transfer_deadline, ledger):
    if time.monotonic() >= transfer_deadline:
        raise AcquisitionError("transfer deadline")
    partial = destination.with_name(destination.name + ".partial")
    descriptor = os.open(partial, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    digest = hashlib.sha256()
    total = 0
    current_url = artifact["url"]
    hops = []
    try:
        for hop in range(artifact["redirects"] + 1):
            allowed = {artifact["initial_host"]} if hop == 0 else {artifact["final_host"]}
            connection = None
            try:
                connection, response = https_response(
                    "GET",
                    current_url,
                    allowed,
                    connect_timeout=locks["network"]["connect_timeout_seconds"],
                )
                hops.append(public_hop(current_url, response.status))
                if hop < artifact["redirects"]:
                    if response.status not in artifact["redirect_statuses"]:
                        raise AcquisitionError("release redirect status mismatch")
                    location = response.getheader("Location")
                    if not location:
                        raise AcquisitionError("release redirect location missing")
                    next_url = urljoin(current_url, location)
                    parsed = validated_url(next_url, {artifact["final_host"]})
                    if parsed.scheme != "https":
                        raise AcquisitionError("release redirect scheme downgrade")
                    current_url = next_url
                    continue
                if response.status != 200:
                    raise AcquisitionError("artifact response status mismatch")
                header = response.getheader("Content-Length")
                if header is None or not header.isdigit() or int(header) != artifact["bytes"]:
                    raise AcquisitionError("artifact Content-Length mismatch")
                while True:
                    if time.monotonic() >= transfer_deadline:
                        raise AcquisitionError("transfer deadline")
                    try:
                        block = response.read(min(READ_CHUNK, artifact["bytes"] + 1 - total))
                    except socket.timeout as error:
                        raise AcquisitionError("artifact no-progress deadline") from error
                    if not block:
                        break
                    total += len(block)
                    if total > artifact["bytes"]:
                        raise ResourceLimitError("artifact byte cap")
                    write_all(descriptor, block)
                    digest.update(block)
            finally:
                if connection is not None:
                    connection.close()
        os.fsync(descriptor)
    except BaseException:
        os.close(descriptor)
        with contextlib.suppress(OSError):
            partial.unlink()
        raise
    os.close(descriptor)
    if total != artifact["bytes"] or digest.hexdigest() != artifact["sha256"]:
        partial.unlink()
        raise AcquisitionError("artifact size or digest mismatch")
    os.rename(partial, destination)
    ledger.append(
        {
            "bytes": total,
            "hops": hops,
            "id": artifact["id"],
            "sha256": "sha256:" + digest.hexdigest(),
        }
    )


def download_artifacts(root, locks, action_started):
    transfer_deadline = min(
        time.monotonic() + locks["resources"]["transfer_deadline_seconds"],
        action_started + locks["resources"]["action_deadline_seconds"],
    )
    ledger = []
    for artifact in locks["artifacts"]:
        destination = root / "artifacts" / artifact["filename"]
        download_artifact(artifact, destination, locks, transfer_deadline, ledger)
        if root_usage(root) > locks["resources"]["root_bytes"]:
            raise ResourceLimitError("owned root cap")
    if sum(item["bytes"] for item in ledger) != locks["total_external_artifact_bytes"]:
        raise AcquisitionError("aggregate artifact byte lock mismatch")
    checksum_file = root / "artifacts" / "checksums.txt"
    checksum_text = checked_regular_bytes(checksum_file, text=True).decode("utf-8")
    expected_line = "{}  {}".format(
        next(item["sha256"] for item in locks["artifacts"] if item["role"] == "cli-archive"),
        next(item["filename"] for item in locks["artifacts"] if item["role"] == "cli-archive"),
    )
    if sum(line.strip() == expected_line for line in checksum_text.splitlines()) != 1:
        raise AcquisitionError("Temporal checksum projection mismatch")
    return ledger


def normalized_member_name(name):
    if not isinstance(name, str) or not name or "\x00" in name or "\\" in name:
        raise AcquisitionError("invalid archive member name")
    pure = PurePosixPath(name)
    if pure.is_absolute() or any(part in ("", ".", "..") for part in pure.parts):
        raise AcquisitionError("archive member path escape")
    normalized = unicodedata.normalize("NFC", pure.as_posix())
    if normalized != pure.as_posix():
        raise AcquisitionError("archive member Unicode drift")
    return pure


def lexical_symlink_target(member_name, target):
    if not target or target.startswith("/") or "\\" in target:
        raise AcquisitionError("unsafe archive symlink target")
    parts = list(PurePosixPath(member_name).parent.parts)
    for part in PurePosixPath(target).parts:
        if part in ("", "."):
            continue
        if part == "..":
            if not parts:
                raise AcquisitionError("archive symlink escapes root")
            parts.pop()
        else:
            parts.append(part)
    return PurePosixPath(*parts)


def inspect_archive(path, kind, locks, deadline):
    archive_lock = locks["archives"][kind]
    inventory = []
    seen = set()
    folded = set()
    executable_members = []
    with tarfile.open(path, "r:*") as archive:
        for member in archive.getmembers():
            if time.monotonic() >= deadline:
                raise AcquisitionError("archive inspection deadline")
            pure = normalized_member_name(member.name.rstrip("/") if member.isdir() else member.name)
            name = pure.as_posix()
            if name in seen or name.casefold() in folded:
                raise AcquisitionError("duplicate or case-colliding archive member")
            seen.add(name)
            folded.add(name.casefold())
            if archive_lock["top_level"] is not None and pure.parts[0] != archive_lock["top_level"]:
                raise AcquisitionError("archive top-level mismatch")
            if member.islnk():
                raise AcquisitionError("archive hard link forbidden")
            if member.issym():
                allowed = archive_lock["allowed_symlinks"]
                if allowed.get(name) != member.linkname:
                    raise AcquisitionError("archive symlink mismatch")
                resolved = lexical_symlink_target(name, member.linkname)
                if resolved.parts[0] != archive_lock["top_level"]:
                    raise AcquisitionError("archive symlink escapes top-level")
                kind_name = "symlink"
            elif member.isdir():
                kind_name = "directory"
            elif member.isfile():
                kind_name = "file"
                if kind == "cli" and pure.name == archive_lock["expected_executable_basename"]:
                    if not (member.mode & 0o111):
                        raise AcquisitionError("CLI member is not executable")
                    executable_members.append(name)
            else:
                raise AcquisitionError("special archive member forbidden")
            inventory.append(
                {
                    "linkname": member.linkname if member.issym() else "",
                    "mode": member.mode & 0o777,
                    "name": name,
                    "size": member.size,
                    "type": kind_name,
                }
            )
    if set(archive_lock["allowed_symlinks"]) != {
        item["name"] for item in inventory if item["type"] == "symlink"
    }:
        raise AcquisitionError("archive symlink inventory incomplete")
    if kind == "cli" and len(executable_members) != 1:
        raise AcquisitionError("CLI executable cardinality mismatch")
    return {
        "inventory": inventory,
        "inventory_sha256": "sha256:" + sha256_bytes(canonical_json_bytes(inventory)),
        "executable_member": executable_members[0] if executable_members else None,
    }


def safe_extract(path, destination, inspection, deadline, owned_root, root_cap):
    if destination.exists() or destination.is_symlink():
        if destination.is_symlink() or not destination.is_dir() or any(destination.iterdir()):
            raise AcquisitionError("archive extraction destination is not empty owned directory")
    else:
        os.mkdir(destination, 0o700)
    expected = {item["name"]: item for item in inspection["inventory"]}
    projected = root_usage(owned_root) + sum(
        item["size"] for item in inspection["inventory"] if item["type"] == "file"
    )
    if projected > root_cap:
        raise ResourceLimitError("archive extraction exceeds owned root cap")
    pending_symlinks = []
    with tarfile.open(path, "r:*") as archive:
        members = {member.name.rstrip("/") if member.isdir() else member.name: member for member in archive.getmembers()}
        if set(members) != set(expected):
            raise AcquisitionError("archive changed after inspection")
        for name in sorted(members, key=lambda value: (len(PurePosixPath(value).parts), value)):
            if time.monotonic() >= deadline:
                raise AcquisitionError("archive extraction deadline")
            member = members[name]
            target = ensure_below(destination / PurePosixPath(name), destination)
            if member.isdir():
                target.mkdir(mode=0o700, parents=True, exist_ok=True)
            elif member.isfile():
                target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                source = archive.extractfile(member)
                if source is None:
                    raise AcquisitionError("archive regular member unavailable")
                descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o700 if member.mode & 0o111 else 0o600)
                written = 0
                try:
                    while True:
                        if time.monotonic() >= deadline:
                            raise AcquisitionError("archive extraction deadline")
                        block = source.read(READ_CHUNK)
                        if not block:
                            break
                        written += len(block)
                        if written > member.size:
                            raise AcquisitionError("archive member size overflow")
                        write_all(descriptor, block)
                    os.fsync(descriptor)
                finally:
                    os.close(descriptor)
                    source.close()
                if written != member.size:
                    raise AcquisitionError("archive member size mismatch")
            elif member.issym():
                pending_symlinks.append((target, member.linkname))
            else:
                raise AcquisitionError("archive member type changed")
    for target, linkname in pending_symlinks:
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        os.symlink(linkname, target)


def verify_embedded_pip(root, locks, pip_projection):
    path = root / "source" / locks["embedded_pip"]["path"]
    if path.stat().st_size != locks["embedded_pip"]["bytes"] or sha256_path(path) != locks["embedded_pip"]["sha256"]:
        raise AcquisitionError("embedded pip wheel lock mismatch")
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        license_names = [name for name in names if ".dist-info/licenses/" in name and not name.endswith("/")]
        vendor_files = [name for name in names if name.endswith("pip/_vendor/vendor.txt")]
        if len(license_names) != locks["embedded_pip"]["license_file_count"] or len(vendor_files) != 1:
            raise AcquisitionError("embedded pip vendored license inventory mismatch")
        metadata_names = [name for name in names if name.endswith(".dist-info/METADATA")]
        if len(metadata_names) != 1:
            raise AcquisitionError("embedded pip metadata cardinality mismatch")
        message = email.parser.BytesParser().parsebytes(archive.read(metadata_names[0]))
        if (
            message.get("Name", "").lower() != "pip"
            or message.get("Version") != locks["embedded_pip"]["version"]
            or message.get("Requires-Python") != locks["embedded_pip"]["requires_python"]
            or message.get_all("Requires-Dist", []) != []
            or (message.get("License-Expression") or message.get("License", "")).strip()
            != locks["embedded_pip"]["license"]
        ):
            raise AcquisitionError("embedded pip metadata mismatch")
        wheel_license_paths = sorted(name.split(".dist-info/licenses/", 1)[1] for name in license_names)
        projected_license_paths = sorted(
            name[4:] if name.startswith("src/") else name for name in pip_projection["license_files"]
        )
        if wheel_license_paths != projected_license_paths:
            raise AcquisitionError("embedded pip license projection mismatch")
        inventory = []
        for name in sorted(license_names + vendor_files):
            data = archive.read(name)
            inventory.append({"path": name, "bytes": len(data), "sha256": "sha256:" + sha256_bytes(data)})
    return inventory


def build_environment(locks):
    environment = dict(locks["build"]["environment"])
    environment.update(locks["build"]["offline_blockers"])
    return environment


def build_python(root, locks, runner, build_deadline):
    source = root / "source" / "Python-3.14.7"
    if not source.is_dir() or source.is_symlink():
        raise AcquisitionError("CPython source root mismatch")
    environment = build_environment(locks)
    runner.run("configure", locks["build"]["configure_argv"], source, environment, build_deadline)
    runner.run("make", locks["build"]["make_argv"], source, environment, build_deadline)
    runner.run("make-install", locks["build"]["make_install_argv"], source, environment, build_deadline)
    python = root / "python-3.14.7" / "bin" / "python3.14"
    if not python.is_file() or python.is_symlink():
        raise AcquisitionError("task-local Python executable missing")
    return python


def python_environment(root, locks, sdk=False):
    environment = build_environment(locks)
    environment.update(locks["package_install"]["environment"])
    environment["PYTHONPATH"] = str(root / "sdk-site") if sdk else ""
    return environment


def parse_json_stdout(raw):
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=reject_duplicate_pairs)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise AcquisitionError("tool JSON output mismatch") from error


def verify_python(root, locks, runner, python, deadline):
    code = (
        "import json,platform,site,ssl,sys,sysconfig;"
        "import _ssl,_hashlib,readline,_sqlite3,zlib;"
        "print(json.dumps({'version':list(sys.version_info[:3]),'machine':platform.machine(),"
        "'openssl':ssl.OPENSSL_VERSION,'user_site_enabled':site.ENABLE_USER_SITE,"
        "'prefix':sys.prefix,'base_prefix':sys.base_prefix,'paths':sysconfig.get_paths(),"
        "'site_packages':site.getsitepackages()},sort_keys=True))"
    )
    identity, stdout, _ = runner.run(
        "python-probe", [str(python), "-I", "-c", code], root, python_environment(root, locks), deadline
    )
    value = parse_json_stdout(stdout)
    expected_prefix = str(root / "python-3.14.7")
    for key, expected in {
        "base_prefix": expected_prefix,
        "machine": locks["host"]["architecture"],
        "openssl": locks["expected_versions"]["openssl"],
        "prefix": expected_prefix,
        "user_site_enabled": False,
        "version": [3, 14, 7],
    }.items():
        if value.get(key) != expected:
            raise AcquisitionError("task-local Python probe mismatch")
    writable_paths = list(value.get("paths", {}).values()) + list(value.get("site_packages", []))
    if not writable_paths or any(
        not os.path.abspath(item).startswith(expected_prefix + os.sep) for item in writable_paths
    ):
        raise AcquisitionError("task-local Python probe mismatch")
    return identity


def supported_tags(root, locks, runner, python, deadline):
    code = (
        "import json;from pip._vendor.packaging.tags import sys_tags;"
        "print(json.dumps(sorted({str(tag) for tag in sys_tags()})))"
    )
    _, stdout, _ = runner.run(
        "python-tags", [str(python), "-I", "-c", code], root, python_environment(root, locks), deadline
    )
    tags = parse_json_stdout(stdout)
    if not isinstance(tags, list) or not set(locks["package_install"]["native_wheel_tags"]).issubset(tags):
        raise AcquisitionError("native wheel tag incompatibility")
    return tags


def install_sdk(root, locks, runner, python, deadline):
    argv = list(locks["package_install"]["argv_prefix"])
    for artifact in locks["artifacts"]:
        if artifact["role"] in ("sdk-wheel", "sdk-dependency-wheel"):
            argv.append(str(root / "artifacts" / artifact["filename"]))
    runner.run("pip-install", argv, root, python_environment(root, locks), deadline)
    _, stdout, _ = runner.run(
        "pip-check",
        [str(python), "-m", "pip", "--isolated", "check"],
        root,
        python_environment(root, locks, sdk=True),
        deadline,
    )
    if stdout.decode("utf-8", "strict").strip() != "No broken requirements found.":
        raise AcquisitionError("isolated pip check output mismatch")


def installed_metadata(root, locks):
    sdk_site = root / "sdk-site"
    expected = locks["package_install"]["distributions"]
    observed = {}
    license_inventory = []
    for dist_info in sorted(sdk_site.glob("*.dist-info")):
        metadata_path = dist_info / "METADATA"
        raw = checked_regular_bytes(metadata_path, text=False)
        message = email.parser.BytesParser().parsebytes(raw)
        name = message.get("Name", "").lower().replace("_", "-")
        version = message.get("Version", "")
        if name in observed:
            raise AcquisitionError("duplicate installed distribution")
        observed[name] = {
            "license": (message.get("License-Expression") or message.get("License", "")).strip(),
            "metadata_sha256": "sha256:" + sha256_bytes(raw),
            "requires_dist": message.get_all("Requires-Dist", []),
            "version": version,
        }
        for path in sorted(dist_info.rglob("*")):
            if path.is_file() and not path.is_symlink() and (
                "license" in path.name.lower() or "copying" in path.name.lower()
            ):
                data = path.read_bytes()
                license_inventory.append(
                    {
                        "distribution": name,
                        "path": path.relative_to(sdk_site).as_posix(),
                        "sha256": "sha256:" + sha256_bytes(data),
                    }
                )
    if {name: value["version"] for name, value in observed.items()} != expected:
        raise AcquisitionError("installed distribution set mismatch")
    if set(item["distribution"] for item in license_inventory) != set(expected):
        raise AcquisitionError("installed license inventory incomplete")
    expected_requirements = locks["metadata"]["packages"]
    for name, distribution in observed.items():
        observed_license = distribution["license"]
        aliases = locks["licenses"]["accepted_metadata_aliases"].get(name, {})
        if aliases.get(observed_license, observed_license) != expected_requirements[name]["license"]:
            raise AcquisitionError("installed license metadata mismatch")
        raw_requirements = distribution["requires_dist"]
        active = {normalized_requirement(item) for item in raw_requirements if active_requirement(item)}
        wanted = {
            normalized_requirement(item)
            for item in expected_requirements[name]["requires_dist"]
            if active_requirement(item)
        }
        if active != wanted:
            raise AcquisitionError("installed dependency metadata escaped closure")
    return {"distributions": observed, "licenses": license_inventory}


def import_sdk(root, locks, runner, python, deadline):
    code = (
        "import importlib.metadata,json,sys;"
        "sys.path.insert(0," + repr(str(root / "sdk-site")) + ");"
        "import temporalio,nexus,google.protobuf,typing_extensions;"
        "print(json.dumps({'temporalio':importlib.metadata.version('temporalio'),"
        "'paths':[temporalio.__file__,nexus.__file__,google.protobuf.__file__,typing_extensions.__file__]},sort_keys=True))"
    )
    _, stdout, _ = runner.run(
        "sdk-import", [str(python), "-I", "-c", code], root, python_environment(root, locks), deadline
    )
    value = parse_json_stdout(stdout)
    if value.get("temporalio") != locks["expected_versions"]["sdk"]:
        raise AcquisitionError("SDK import version mismatch")
    sdk_root = str(root / "sdk-site") + os.sep
    if any(not os.path.abspath(path).startswith(sdk_root) for path in value.get("paths", [])):
        raise AcquisitionError("SDK import path escape")
    return value


def is_macho(path):
    if not path.is_file() or path.is_symlink():
        return False
    with path.open("rb") as stream:
        magic = stream.read(4)
    return magic in {
        b"\xca\xfe\xba\xbe",
        b"\xce\xfa\xed\xfe",
        b"\xcf\xfa\xed\xfe",
        b"\xfe\xed\xfa\xce",
        b"\xfe\xed\xfa\xcf",
    }


def macho_inventory(root, locks, runner, deadline):
    prefix = root / "python-3.14.7"
    inventory = []
    for path in sorted(prefix.rglob("*")):
        if not is_macho(path):
            continue
        _, stdout, _ = runner.run(
            "otool-{:04d}".format(len(inventory)),
            ["/usr/bin/otool", "-L", str(path)],
            root,
            python_environment(root, locks),
            deadline,
        )
        dependencies = []
        for line in stdout.decode("utf-8", "strict").splitlines()[1:]:
            dependency = line.strip().split(" ", 1)[0]
            if dependency:
                dependencies.append(dependency)
                if not any(dependency.startswith(prefix_value) for prefix_value in locks["build"]["allowed_linkage_prefixes"]):
                    raise AcquisitionError("Mach-O linkage escaped allowlist")
        inventory.append(
            {
                "dependencies": dependencies,
                "path": path.relative_to(root).as_posix(),
                "sha256": "sha256:" + sha256_path(path),
            }
        )
    if not inventory:
        raise AcquisitionError("Mach-O inventory is empty")
    extensions = [
        item for item in inventory if item["path"].endswith((".so", ".dylib"))
    ]
    if not extensions:
        raise AcquisitionError("extension-module inventory is empty")
    return {"extension_modules": extensions, "macho_files": inventory}


def install_cli(root, locks, cli_inspection, deadline):
    extracted = root / "build" / "cli-extracted"
    archive = next(item for item in locks["artifacts"] if item["role"] == "cli-archive")
    safe_extract(
        root / "artifacts" / archive["filename"],
        extracted,
        cli_inspection,
        deadline,
        root,
        locks["resources"]["root_bytes"],
    )
    source = extracted / cli_inspection["executable_member"]
    destination = root / "temporal-cli-1.9.1" / "temporal"
    shutil.copyfile(source, destination, follow_symlinks=False)
    os.chmod(destination, 0o700)
    if sha256_path(source) != sha256_path(destination):
        raise AcquisitionError("CLI installation digest mismatch")
    shutil.rmtree(extracted)
    return destination


def verify_cli(root, locks, runner, cli, deadline):
    _, stdout, stderr = runner.run(
        "cli-version", [str(cli), "--version"], root, clean_probe_environment(), deadline
    )
    output = (stdout + stderr).decode("utf-8", "strict")
    if locks["expected_versions"]["cli"] not in output or locks["expected_versions"]["embedded_server"] not in output:
        raise AcquisitionError("CLI or embedded server version mismatch")
    return "sha256:" + sha256_bytes((stdout + stderr))


def tree_inventory(root, relative_roots, deadline):
    inventory = []
    for relative_root in relative_roots:
        base = root / relative_root
        for path in sorted(base.rglob("*")):
            if time.monotonic() >= deadline:
                raise AcquisitionError("installed tree inventory deadline")
            details = path.lstat()
            relative = path.relative_to(root).as_posix()
            if stat.S_ISLNK(details.st_mode):
                inventory.append({"path": relative, "target": os.readlink(path), "type": "symlink"})
            elif stat.S_ISREG(details.st_mode):
                inventory.append(
                    {
                        "bytes": details.st_size,
                        "mode": stat.S_IMODE(details.st_mode),
                        "path": relative,
                        "sha256": "sha256:" + sha256_path(path),
                        "type": "file",
                    }
                )
            elif stat.S_ISDIR(details.st_mode):
                inventory.append({"mode": stat.S_IMODE(details.st_mode), "path": relative, "type": "directory"})
            else:
                raise AcquisitionError("installed tree contains special file")
    return {
        "entries": len(inventory),
        "sha256": "sha256:" + sha256_bytes(canonical_json_bytes(inventory)),
    }


def verify_no_residue(root, runner):
    temporary_root = root / "tmp"
    if any(temporary_root.iterdir()):
        shutil.rmtree(temporary_root)
        os.mkdir(temporary_root, 0o700)
    partials = []
    for path in root.rglob("*"):
        if path.name.endswith(".partial") or path.name.startswith(".ACQUISITION_RECORD.json.tmp."):
            partials.append(path)
    if partials:
        raise AcquisitionError("partial or publication temporary remains")
    if any(process_group_stats(item["pgid"]) for item in runner.processes):
        raise AcquisitionError("owned process remains")
    forbidden = []
    for path in (root / "temporal-cli-1.9.1", root / "sdk-site", root / "tmp"):
        for candidate in path.rglob("*"):
            lower = candidate.name.lower()
            if lower.startswith("temporal") and lower.endswith((".db", ".sqlite", ".sqlite3")):
                forbidden.append(candidate)
    if forbidden:
        raise AcquisitionError("runtime database residue exists")
    return {
        "owned_processes_remaining": 0,
        "partial_or_publication_temporaries": 0,
        "runtime_databases": 0,
        "runtime_listeners_observed": 0,
        "temporary_root_entries": 0,
    }


def cleanup_owned_root(root, locks, deadline):
    marker = root / ".owner.json"
    if not root.exists() or not marker.is_file() or marker.is_symlink():
        return False
    expected = {"acquisition_id": locks["acquisition_id"], "plan_token": locks["authority"]["plan_token"]}
    if load_json(marker) != expected:
        return False
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("cleanup deadline")

    def alarm_handler(_signum, _frame):
        raise TimeoutError("cleanup deadline")

    previous = signal.getsignal(signal.SIGALRM)
    signal.signal(signal.SIGALRM, alarm_handler)
    signal.setitimer(signal.ITIMER_REAL, remaining)
    try:
        shutil.rmtree(root)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
    return not root.exists()


def record_digest(record):
    basis = dict(record)
    basis.pop("record_sha256", None)
    return "sha256:" + sha256_bytes(canonical_json_bytes(basis))


def publish_record(locks, record):
    destination = REPOSITORY_ROOT / locks["paths"]["record"]
    if destination.exists() or destination.is_symlink():
        raise AcquisitionError("record replacement forbidden")
    record["record_sha256"] = record_digest(record)
    raw = canonical_json_bytes(record)
    temporary = destination.with_name(".{}.tmp.{}".format(destination.name, os.getpid()))
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, "wb", closefd=False) as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        os.close(descriptor)
    try:
        os.link(temporary, destination, follow_symlinks=False)
        temporary.unlink()
        directory = os.open(destination.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    except BaseException:
        with contextlib.suppress(OSError):
            temporary.unlink()
        raise
    if temporary.exists() or not destination.is_file() or destination.is_symlink():
        raise AcquisitionError("record publication proof failed")


def sanitized_failure(error):
    if isinstance(error, ExecutionGateClosed):
        return "execution-gate-closed"
    if isinstance(error, ResourceLimitError):
        return "resource-limit"
    if isinstance(error, ProcessError):
        return "owned-process-failure"
    if isinstance(error, (socket.timeout, TimeoutError)):
        return "deadline"
    return "validation-failure"


def execute(locks):
    manifest_digest, manifest = require_execution_gate(locks)
    action_started = time.monotonic()
    action_deadline = action_started + locks["resources"]["action_deadline_seconds"]
    root = Path(locks["paths"]["root"])
    root_owned = False
    runner = None
    record = {
        "acquisition_id": locks["acquisition_id"],
        "candidate_manifest": manifest,
        "candidate_manifest_sha256": manifest_digest,
        "cleanup_complete": False,
        "disposition": "t2-t3-unknown-no-retry",
        "network_ledger": [],
        "outcome": "failed",
        "processes": [],
        "record_sha256": None,
        "schema_version": 1,
    }
    try:
        os.umask(0o077)
        validate_immutable_inputs(locks)
        host = observe_host(locks)
        preflight_deadline = min(
            action_deadline,
            action_started + locks["resources"]["preflight_deadline_seconds"],
        )
        metadata = collect_official_metadata(
            locks, preflight_deadline
        )
        record["host"] = host
        record["official_metadata"] = metadata
        root = claim_root(locks)
        root_owned = True
        create_owned_subpaths(root, locks)
        runner = BoundedRunner(root, locks, action_deadline)
        record["network_ledger"] = download_artifacts(root, locks, action_started)
        python_artifact = next(item for item in locks["artifacts"] if item["role"] == "python-source")
        cli_artifact = next(item for item in locks["artifacts"] if item["role"] == "cli-archive")
        python_inspection = inspect_archive(
            root / "artifacts" / python_artifact["filename"], "python_source", locks, action_deadline
        )
        cli_inspection = inspect_archive(
            root / "artifacts" / cli_artifact["filename"], "cli", locks, action_deadline
        )
        record["archive_inventories"] = {
            "cli": {
                "executable_member": cli_inspection["executable_member"],
                "inventory_sha256": cli_inspection["inventory_sha256"],
                "other_regular_members": [
                    item["name"]
                    for item in cli_inspection["inventory"]
                    if item["type"] == "file" and item["name"] != cli_inspection["executable_member"]
                ],
                "symlinks": [item for item in cli_inspection["inventory"] if item["type"] == "symlink"],
            },
            "python_source": {
                "inventory_sha256": python_inspection["inventory_sha256"],
                "member_count": len(python_inspection["inventory"]),
                "symlinks": [item for item in python_inspection["inventory"] if item["type"] == "symlink"],
            },
        }
        safe_extract(
            root / "artifacts" / python_artifact["filename"],
            root / "source",
            python_inspection,
            action_deadline,
            root,
            locks["resources"]["root_bytes"],
        )
        source_license = root / "source" / "Python-3.14.7" / "LICENSE"
        if sha256_path(source_license) != locks["metadata"]["python_license_sha256"]:
            raise AcquisitionError("extracted CPython license digest mismatch")
        record["embedded_pip_licenses"] = verify_embedded_pip(
            root, locks, metadata["packages"]["pip"]
        )
        build_deadline = min(action_deadline, time.monotonic() + locks["resources"]["build_install_deadline_seconds"])
        python = build_python(root, locks, runner, build_deadline)
        verify_python(root, locks, runner, python, build_deadline)
        record["supported_tags"] = supported_tags(root, locks, runner, python, build_deadline)
        install_sdk(root, locks, runner, python, build_deadline)
        record["installed_metadata"] = installed_metadata(root, locks)
        record["sdk_import"] = import_sdk(root, locks, runner, python, build_deadline)
        cli = install_cli(root, locks, cli_inspection, action_deadline)
        verify_deadline = min(action_deadline, time.monotonic() + locks["resources"]["verification_deadline_seconds"])
        record["cli_version_output_sha256"] = verify_cli(root, locks, runner, cli, verify_deadline)
        record["macho_inventory"] = macho_inventory(root, locks, runner, verify_deadline)
        record["installed_tree"] = tree_inventory(
            root, ["python-3.14.7", "temporal-cli-1.9.1", "sdk-site"], verify_deadline
        )
        if root_usage(root) > locks["resources"]["root_bytes"]:
            raise ResourceLimitError("owned root cap")
        record["absence_proofs"] = verify_no_residue(root, runner)
        record["processes"] = runner.processes
        record["cleanup_complete"] = True
        record["disposition"] = "toolchain-only-no-runtime-disposition"
        record["outcome"] = "passed"
    except BaseException as error:
        record["failure_code"] = sanitized_failure(error)
        if runner is not None:
            record["processes"] = runner.processes
        if root_owned:
            try:
                cleanup_deadline = min(
                    action_deadline,
                    time.monotonic() + locks["resources"]["cleanup_deadline_seconds"],
                )
                record["cleanup_complete"] = cleanup_owned_root(root, locks, cleanup_deadline)
            except BaseException:
                record["cleanup_complete"] = False
        else:
            record["cleanup_complete"] = True
        if record["cleanup_complete"] is False and root_owned:
            record["root_preserved_for_inspection"] = root.exists()
        publish_record(locks, record)
        return 2
    publish_record(locks, record)
    return 0


def describe(locks):
    manifest_digest, _ = candidate_manifest(locks, require_preexecution=False)
    value = {
        "acquisition_id": locks["acquisition_id"],
        "candidate_manifest_sha256": manifest_digest,
        "execution_gate": "closed-until-seven-readers-bind-review-0-0-0",
        "external_artifact_bytes": locks["total_external_artifact_bytes"],
        "external_artifacts": len(locks["artifacts"]),
        "runtime_authorization": locks["authorization"]["runtime"],
    }
    sys.stdout.buffer.write(canonical_json_bytes(value))


def main(argv=None):
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--describe", action="store_true")
    mode.add_argument("--check-gate", action="store_true")
    mode.add_argument("--execute", action="store_true")
    arguments = parser.parse_args(argv)
    locks = load_json(LOCKS_PATH)
    if arguments.describe:
        describe(locks)
        return 0
    if arguments.check_gate:
        try:
            require_execution_gate(locks)
        except ExecutionGateClosed:
            print("closed")
            return 2
        print("open")
        return 0
    return execute(locks)


if __name__ == "__main__":
    raise SystemExit(main())
