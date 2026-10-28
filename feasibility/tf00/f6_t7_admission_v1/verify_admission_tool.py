#!/usr/bin/env python3
"""Offline verifier for the Gate A five-file admission-tool candidate."""

import argparse
import ast
import hashlib
import importlib.util
import json
import os
import socket
import stat
import subprocess
import sys
from pathlib import Path
from unittest import mock


EXPECTED = {
    "README.md",
    "REQUEST_POLICY.json",
    "admit_collector.py",
    "verify_admission_tool.py",
    "tests/test_admit_collector.py",
}
FORBIDDEN_IMPORT_ROOTS = {
    "aiohttp", "boto3", "curl", "git", "paramiko", "requests", "urllib3",
}
FORBIDDEN_OUTPUTS = {
    "ADMISSION_SUCCESS.json", "ATTEMPT_STARTED.json", "EVIDENCE_MANIFEST.json",
    "OFFICIAL_EVIDENCE.bundle", "PREEXECUTION_OUTCOME.json",
    "RECONCILIATION_EVIDENCE.json",
}
FORBIDDEN_OUTPUTS |= {
    ".ADMISSION_SUCCESS.json.tmp-admission-run-1",
    ".ATTEMPT_STARTED.json.tmp-admission-run-1",
    ".EVIDENCE_MANIFEST.json.tmp-admission-run-1",
    ".OFFICIAL_EVIDENCE.bundle.tmp-admission-run-1",
    ".PREEXECUTION_OUTCOME.json.tmp-admission-run-1",
    ".RECONCILIATION_EVIDENCE.json.tmp-admission-run-1",
}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def regular_file(path):
    info = os.lstat(str(path))
    return stat.S_ISREG(info.st_mode) and not stat.S_ISLNK(info.st_mode)


def exact_inventory(namespace):
    inventory = {}
    directories = set()
    for directory, dirnames, filenames in os.walk(str(namespace), followlinks=False):
        for dirname in dirnames:
            path = Path(directory) / dirname
            if path.is_symlink():
                raise ValueError("symlink directory: %s" % path)
            directories.add(str(path.relative_to(namespace)))
        for filename in filenames:
            path = Path(directory) / filename
            relative = str(path.relative_to(namespace))
            if not regular_file(path):
                raise ValueError("non-regular file: %s" % relative)
            data = path.read_bytes()
            data.decode("utf-8")
            if b"\r" in data:
                raise ValueError("non-LF file: %s" % relative)
            inventory[relative] = {"bytes": len(data), "sha256": sha256(data)}
    if directories != {"tests"}:
        raise ValueError("exact directory tree mismatch: %r" % sorted(directories))
    return inventory


def verify_projection(inventory, output_presence, scratch_present,
                      candidate_present):
    errors = []
    names = set(inventory)
    if names != EXPECTED:
        errors.append("exact-tree-mismatch")
    if names & FORBIDDEN_OUTPUTS:
        errors.append("runtime-output-present")
    if output_presence:
        errors.append("conditional-output-present")
    if scratch_present:
        errors.append("scratch-present")
    if candidate_present:
        errors.append("candidate-root-present")
    for name, record in inventory.items():
        if set(record) != {"bytes", "sha256"}:
            errors.append("inventory-record-schema:%s" % name)
        elif type(record["bytes"]) is not int or record["bytes"] <= 0:
            errors.append("inventory-byte-domain:%s" % name)
        elif not isinstance(record["sha256"], str) or len(record["sha256"]) != 64:
            errors.append("inventory-digest-domain:%s" % name)
    return sorted(errors)


def import_roots(path):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    return roots


def verify_inert_top_level(path):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef,
                             ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            if any(isinstance(child, ast.Call) for child in ast.walk(node)):
                raise ValueError("top-level assignment contains a call")
            continue
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            continue
        if (isinstance(node, ast.If) and
                isinstance(node.test, ast.Compare) and
                isinstance(node.test.left, ast.Name) and
                node.test.left.id == "__name__"):
            continue
        raise ValueError("effectful or unknown top-level statement: %s" %
                         type(node).__name__)


def load_inert_module(path):
    spec = importlib.util.spec_from_file_location("f6_t7_admit_collector_static", str(path))
    if spec is None or spec.loader is None:
        raise ValueError("cannot load admission module")
    module = importlib.util.module_from_spec(spec)
    before = dict(os.environ)
    def forbidden(*_args, **_kwargs):
        raise AssertionError("import attempted external effect")
    with mock.patch("socket.socket", forbidden), \
            mock.patch("subprocess.Popen", forbidden), \
            mock.patch("http.client.HTTPSConnection", forbidden):
        spec.loader.exec_module(module)
    if dict(os.environ) != before:
        raise ValueError("module import changed environment")
    return module


def verify(project_root):
    root = Path(project_root).resolve()
    namespace = root / "feasibility/tf00/f6_t7_admission_v1"
    if namespace.is_symlink() or not namespace.is_dir():
        raise ValueError("namespace is absent or unsafe")
    inventory = exact_inventory(namespace)
    output_presence = sorted(name for name in FORBIDDEN_OUTPUTS
                             if (namespace / name).exists() or (namespace / name).is_symlink())
    errors = verify_projection(
        inventory,
        output_presence,
        (Path("/tmp/veronica-tf00-f6-t7-v1").exists() or
         Path("/tmp/veronica-tf00-f6-t7-v1").is_symlink()),
        ((root / "feasibility/tf00/f6_t7_v1").exists() or
         (root / "feasibility/tf00/f6_t7_v1").is_symlink()),
    )
    roots = import_roots(namespace / "admit_collector.py")
    forbidden = sorted(roots & FORBIDDEN_IMPORT_ROOTS)
    if forbidden:
        errors.append("forbidden-imports:" + ",".join(forbidden))
    source = (namespace / "admit_collector.py").read_text(encoding="utf-8")
    if "shell=True" in source or "os.system(" in source:
        errors.append("shell-execution-present")
    verify_inert_top_level(namespace / "admit_collector.py")
    module = load_inert_module(namespace / "admit_collector.py")
    self_check = module.self_check(root)
    if self_check != {
        "policy_schema": "veronica-f6-t7-request-policy-v1",
        "state": "gate-a-static-valid",
    }:
        errors.append("self-check-result-drift")
    if errors:
        raise ValueError(";".join(sorted(errors)))
    return {
        "candidate_root_present": False,
        "files": inventory,
        "network_performed": False,
        "scratch_present": False,
        "schema": "veronica-f6-t7-gate-a-verification-v1",
        "state": "passed",
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", required=True)
    args = parser.parse_args(argv)
    result = verify(args.project_root)
    print(json.dumps(result, ensure_ascii=True, separators=(",", ":"),
                     sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
