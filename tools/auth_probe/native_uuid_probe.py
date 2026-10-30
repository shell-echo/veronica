"""One native UUID configuration run, without repository diagnostic classes."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import zipfile

SPEC = importlib.util.spec_from_file_location("runtime_properties_helpers", Path(__file__).with_name("runtime_properties_probe.py"))
r = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(r)
n, p = r.n, r.p
ROOT = p.ROOT
RUNS = ROOT / "plans/contract_foundation/.checks/ct197-20261030"
STARTUP_LOCK = Path(__file__).with_name("startup.lock.json")


def checked_root(path):
    n.require(path.parent.is_dir() and path.parent.resolve() == RUNS.resolve()
              and not path.exists() and not path.is_symlink()
              and not any(q.is_symlink() for q in (path.parent, *path.parent.parents)), "new direct CT197 private root required")
    return path.resolve()


def encoded_digest(value):
    return hashlib.sha256(json.dumps(value, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


def providers_snapshot(kc):
    directory = kc / "providers"
    n.require(directory.is_dir() and not any(q.is_symlink() for q in (directory, *directory.parents)), "unsafe providers directory")
    return p.tree_snapshot(directory)


def no_diagnostic_classes(kc):
    n.require(not any(q.is_symlink() for q in (kc, *kc.parents)), "unsafe Keycloak root")
    for path in kc.rglob("*"):
        n.require(not path.is_symlink(), "unexpected instance symlink")
        if path.is_file() and path.suffix == ".jar":
            with zipfile.ZipFile(path) as archive:
                n.require(not any(name.startswith("org/veronica/diagnostics/") for name in archive.namelist()),
                          "repository diagnostic class present")
        n.require("org/veronica/diagnostics/" not in str(path.relative_to(kc)), "loose diagnostic class present")


def verify_stock(kc, source_zip):
    n.require(kc.is_dir() and not any(q.is_symlink() for q in (kc, *kc.parents)), "unsafe stock directory")
    actual = p.tree_snapshot(kc)
    expected_files, expected_dirs, names = {}, set(), set()
    with zipfile.ZipFile(source_zip) as archive:
        for member in archive.infolist():
            name = p.checked_name(member.filename, "keycloak-26.8.1")
            n.require(name.casefold() not in names, "duplicate stock member")
            names.add(name.casefold())
            relative = PurePosixPath(name).relative_to("keycloak-26.8.1")
            if str(relative) == ".":
                continue
            expected_dirs.update(str(parent) for parent in relative.parents if str(parent) != ".")
            if member.is_dir():
                expected_dirs.add(str(relative))
            else:
                with archive.open(member) as stream:
                    digest = hashlib.file_digest(stream, "sha256").hexdigest()
                expected_files[str(relative)] = digest
    files = {name: info[1] for name, info in actual.items() if info[1] is not None}
    directories = {name for name, info in actual.items() if info[1] is None}
    n.require(files == expected_files and directories == expected_dirs, "instance differs from original ZIP")
    no_diagnostic_classes(kc)
    return dict(original_files=len(files), original_directories=len(directories), inventory_sha256=encoded_digest(actual),
                providers=providers_snapshot(kc), diagnostic_classes_absent=True)


def check_original_script(kc):
    lock = json.loads(STARTUP_LOCK.read_text())
    script = kc / "bin/kc.sh"
    n.require(lock["member"] == "keycloak-26.8.1/bin/kc.sh" and not script.is_symlink()
              and script.stat().st_size == lock["size"] and p.digest(script) == lock["sha256"], "original startup script drift")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--work-root", type=Path, required=True)
    args = parser.parse_args()
    root = checked_root(args.work_root)
    n.require(subprocess.check_output(["/usr/bin/uname", "-sm"], text=True).strip() == "Darwin arm64", "unadmitted platform")
    os.umask(0o077)
    root.mkdir(mode=0o700)
    kc, java = p.prepare(args.cache.resolve(), root)
    artifact = json.loads(p.CATALOG.read_text())["artifacts"][0]
    stock = verify_stock(kc, args.cache.resolve() / artifact["filename"])
    check_original_script(kc)
    r.components(kc)
    before = p.tree_snapshot(java)
    (root / "stock-before.json").write_text(json.dumps(stock, indent=2) + "\n")
    directory = root / "application"
    directory.mkdir(mode=0o700)
    flags = [*n.java_options(directory), "-D" + n.PROPERTY + "=" + r.UUID]
    port = p.free_port()
    argv, env = p.native_launch(kc, java, directory, port, flags)
    launch = dict(argv_sha256=hashlib.sha256(json.dumps(argv, separators=(",", ":")).encode()).hexdigest(),
                  env_sha256=hashlib.sha256(json.dumps(env, separators=(",", ":")).encode()).hexdigest(),
                  configured_implementation=r.UUID, diagnostic_options=False)
    with (root / "launch.json").open("x") as stream:
        json.dump(launch, stream, indent=2)
        stream.write("\n")
    result = dict(stock_before=stock, launch=launch, application=p.supervise(argv, env, directory, port, startup_timeout=120, grace=5),
                  boundary_unchanged=None, jdk_unchanged=None, error=None)
    application = result["application"]
    if application["cleanup_verified"]:
        try:
            n.require(providers_snapshot(kc) == stock["providers"], "providers changed during native run")
            no_diagnostic_classes(kc)
            r.components(kc)
            check_original_script(kc)
            result["boundary_unchanged"] = True
            result["jdk_unchanged"] = p.tree_snapshot(java) == before
        except Exception as error:
            result.update(boundary_unchanged=False, error=type(error).__name__ + ": " + str(error))
    result["passed"] = bool(application["passed"] and result["boundary_unchanged"] and result["jdk_unchanged"])
    (directory / "result.json").write_text(json.dumps(application, indent=2) + "\n")
    (root / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({key: result[key] for key in ("passed", "boundary_unchanged", "jdk_unchanged", "error")}))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
