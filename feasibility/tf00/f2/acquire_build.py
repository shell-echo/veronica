"""Acquire and temporarily build one exact PostgreSQL artifact for TF00 F2B1."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import signal
import ssl
import subprocess
import tarfile
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path, PurePosixPath
from typing import Dict, Iterable, List, Tuple


URL = "https://ftp.postgresql.org/pub/source/v18.6/postgresql-18.6.tar.gz"
EXPECTED_SIZE = 29_598_283
EXPECTED_SHA256 = "983ee554ec53dbeb9b70797bef9fcf4e67e117e7e48ca1463cc80b3ff8e8ff3f"
ARCHIVE_ROOT = "postgresql-18.6"
MAX_EXPANDED_BYTES = 750 * 1024 * 1024
MAX_MEMBERS = 20_000
MAX_JOBS = 6
CONFIGURE_FLAGS = ("--without-readline", "--without-icu", "--without-zlib")
SAFE_ENV_KEYS = ("PATH", "LANG", "LC_ALL", "TMPDIR")
VERSION_BINARIES = ("postgres", "initdb", "psql")


class BuildUnitError(RuntimeError):
    pass


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def make_opener() -> urllib.request.OpenerDirector:
    context = ssl.create_default_context()
    return urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        urllib.request.HTTPSHandler(context=context),
        NoRedirectHandler(),
    )


def download_exact(destination: Path) -> Tuple[int, str]:
    request = urllib.request.Request(
        URL,
        headers={"Accept": "application/octet-stream", "User-Agent": "veronica-tf00-f2b1/1"},
        method="GET",
    )
    digest = hashlib.sha256()
    size = 0
    try:
        response = make_opener().open(request, timeout=30)
        with response, destination.open("xb") as output:
            if response.geturl() != URL:
                raise BuildUnitError("download: final response URL drift")
            if response.status != 200:
                raise BuildUnitError(f"download: unexpected HTTP status {response.status}")
            content_length = response.headers.get("Content-Length")
            if content_length is None or int(content_length) != EXPECTED_SIZE:
                raise BuildUnitError("download: Content-Length mismatch")
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > EXPECTED_SIZE:
                    raise BuildUnitError("download: exceeds frozen size")
                digest.update(chunk)
                output.write(chunk)
    except (OSError, urllib.error.URLError, ValueError) as error:
        raise BuildUnitError(f"download failed: {error}") from error
    computed = digest.hexdigest()
    if size != EXPECTED_SIZE or computed != EXPECTED_SHA256:
        raise BuildUnitError("download: size or SHA-256 mismatch")
    return size, computed


def normalized_member_name(name: str) -> PurePosixPath:
    if not isinstance(name, str) or not name or "\x00" in name or "\\" in name or "//" in name:
        raise BuildUnitError("archive: invalid member name")
    path = PurePosixPath(name.rstrip("/"))
    if path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        raise BuildUnitError("archive: unsafe member path")
    if not path.parts or path.parts[0] != ARCHIVE_ROOT:
        raise BuildUnitError("archive: member outside frozen root")
    return path


def inspect_members(archive: tarfile.TarFile) -> List[Tuple[tarfile.TarInfo, PurePosixPath]]:
    result = []
    seen = set()
    expanded = 0
    members = archive.getmembers()
    if not members or len(members) > MAX_MEMBERS:
        raise BuildUnitError("archive: invalid member count")
    for member in members:
        path = normalized_member_name(member.name)
        key = path.as_posix()
        if key in seen:
            raise BuildUnitError("archive: duplicate normalized path")
        seen.add(key)
        if not (member.isdir() or member.isreg()):
            raise BuildUnitError("archive: links and special files are forbidden")
        if member.size < 0:
            raise BuildUnitError("archive: negative member size")
        expanded += member.size
        if expanded > MAX_EXPANDED_BYTES:
            raise BuildUnitError("archive: expanded size exceeds cap")
        result.append((member, path))
    return result


def extract_safe(archive_path: Path, destination: Path) -> Path:
    destination.mkdir(mode=0o700)
    with tarfile.open(archive_path, mode="r:gz") as archive:
        members = inspect_members(archive)
        for member, relative in members:
            target = destination.joinpath(*relative.parts)
            if member.isdir():
                target.mkdir(mode=0o755, parents=True, exist_ok=True)
                if not target.is_dir() or target.is_symlink():
                    raise BuildUnitError("archive: directory collision")
                continue
            target.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
            if target.exists() or target.is_symlink():
                raise BuildUnitError("archive: file collision")
            source = archive.extractfile(member)
            if source is None:
                raise BuildUnitError("archive: regular file has no data")
            with source, target.open("xb") as output:
                shutil.copyfileobj(source, output, length=1024 * 1024)
            target.chmod(0o755 if member.mode & 0o111 else 0o644)
    source_root = destination / ARCHIVE_ROOT
    if source_root.is_symlink() or not source_root.is_dir():
        raise BuildUnitError("archive: missing regular source root")
    return source_root


def safe_environment(task_root: Path) -> Dict[str, str]:
    return {
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
        "LANG": "C",
        "LC_ALL": "C",
        "TMPDIR": str(task_root / "tmp"),
    }


def read_log_tail(path: Path, limit: int = 32 * 1024) -> str:
    with path.open("rb") as stream:
        stream.seek(0, os.SEEK_END)
        size = stream.tell()
        stream.seek(max(0, size - limit))
        data = stream.read(limit)
    return data.decode("utf-8", errors="replace")


def run_command(
    command: Iterable[str],
    cwd: Path,
    env: Dict[str, str],
    timeout: int,
    log_path: Path,
    return_output: bool = False,
) -> str:
    command = tuple(command)
    with log_path.open("xb") as log:
        process = subprocess.Popen(
            command,
            cwd=str(cwd),
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired as error:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
            raise BuildUnitError(f"command timed out: {command[0]}") from error
    if process.returncode != 0:
        tail = "\n".join(read_log_tail(log_path).splitlines()[-20:])
        raise BuildUnitError(f"command failed ({process.returncode}): {command[0]}\n{tail}")
    if return_output:
        output = read_log_tail(log_path, limit=16 * 1024)
        if log_path.stat().st_size > 16 * 1024:
            raise BuildUnitError(f"command output exceeds version limit: {command[0]}")
        return output
    return ""


def version_command(binary: Path) -> Tuple[str, str]:
    if binary.name not in VERSION_BINARIES:
        raise BuildUnitError("version: unauthorized binary")
    return (str(binary), "--version")


def write_observation(path: Path, observation: Dict[str, object]) -> None:
    try:
        with path.open("x", encoding="utf-8", newline="\n") as output:
            json.dump(observation, output, ensure_ascii=True, indent=2, sort_keys=True)
            output.write("\n")
    except FileExistsError as error:
        raise BuildUnitError("output must not already exist") from error


def build_observation() -> Dict[str, object]:
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="veronica-tf00-f2b1-") as temporary:
        task_root = Path(temporary)
        (task_root / "tmp").mkdir(mode=0o700)
        archive_path = task_root / "postgresql-18.6.tar.gz"
        extract_root = task_root / "source"
        build_root = task_root / "build"
        install_root = task_root / "install"
        log_root = task_root / "logs"
        size, digest = download_exact(archive_path)
        source_root = extract_safe(archive_path, extract_root)
        build_root.mkdir(mode=0o700)
        log_root.mkdir(mode=0o700)
        env = safe_environment(task_root)
        configure = (
            str(source_root / "configure"),
            f"--prefix={install_root}",
            *CONFIGURE_FLAGS,
        )
        run_command(configure, build_root, env, timeout=1200, log_path=log_root / "configure.log")
        run_command(
            ("/usr/bin/make", f"-j{MAX_JOBS}"),
            build_root,
            env,
            timeout=3600,
            log_path=log_root / "make.log",
        )
        run_command(
            ("/usr/bin/make", "install"),
            build_root,
            env,
            timeout=1200,
            log_path=log_root / "install.log",
        )
        versions = {}
        for name in VERSION_BINARIES:
            binary = install_root / "bin" / name
            if binary.is_symlink() or not binary.is_file():
                raise BuildUnitError(f"version: missing regular binary {name}")
            versions[name] = run_command(
                version_command(binary),
                task_root,
                env,
                timeout=30,
                log_path=log_root / f"{name}-version.log",
                return_output=True,
            ).strip()
        elapsed = time.monotonic() - started
        observation = {
            "schema_version": "tf00-f2b1-build-observation-v1",
            "artifact": {
                "url": URL,
                "size_bytes": size,
                "sha256": digest,
            },
            "build": {
                "configure_flags": list(CONFIGURE_FLAGS),
                "make_jobs": MAX_JOBS,
                "elapsed_seconds_ceil": int(elapsed) + 1,
                "temporary_prefix": True,
                "unprivileged": os.geteuid() != 0,
            },
            "binary_versions": versions,
            "safety": {
                "redirect_followed": False,
                "proxy_used": False,
                "credential_values_read": False,
                "cluster_initialized": False,
                "service_started": False,
                "listener_bound": False,
                "database_created": False,
                "disposition_emitted": False,
            },
            "cleanup": {
                "temporary_directory_managed": True,
                "verified_after_context_exit": False,
            },
        }
    observation["cleanup"]["verified_after_context_exit"] = not task_root.exists()
    if not observation["cleanup"]["verified_after_context_exit"]:
        raise BuildUnitError("cleanup: temporary directory remains")
    return observation


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if not args.execute:
        raise SystemExit("F2B1 requires explicit --execute")
    observation = build_observation()
    write_observation(args.output, observation)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
