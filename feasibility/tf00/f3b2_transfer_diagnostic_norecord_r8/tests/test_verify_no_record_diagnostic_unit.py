from __future__ import annotations

import json
import hashlib
import os
import shutil
import stat
import tempfile
import time
import types
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
ROOT = PACKAGE.parents[2]
import sys
from unittest import mock

EXPECTED_BOOTSTRAP_SHA256 = os.environ.get("TF00_R8_EXPECTED_BOOTSTRAP_SHA256")
EXPECTED_MANIFEST_SHA256 = os.environ.get("TF00_R8_EXPECTED_MANIFEST_SHA256")
runner = None
verifier = None
bootstrap = None
AUTHORITY = None
ROOT_FD = -1
BOOTSTRAP_AUDIT = []


def _launcher_read(root_fd: int, relative: str, limit: int) -> bytes:
    parts = relative.split("/")
    current = root_fd
    directories = []
    descriptor = -1
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    file_flags = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW
    if hasattr(os, "O_CLOEXEC"):
        directory_flags |= os.O_CLOEXEC
        file_flags |= os.O_CLOEXEC
    try:
        for part in parts[:-1]:
            current = os.open(part, directory_flags, dir_fd=current)
            directories.append(current)
        descriptor = os.open(parts[-1], file_flags, dir_fd=current)
        details = os.fstat(descriptor)
        if not stat.S_ISREG(details.st_mode) or details.st_nlink != 1 or details.st_size > limit:
            raise RuntimeError("launcher bootstrap path boundary failed")
        chunks = []
        remaining = limit + 1
        while remaining:
            chunk = os.read(descriptor, min(remaining, 65536))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        data = b"".join(chunks)
        if len(data) > limit:
            raise RuntimeError("launcher bootstrap byte limit failed")
        return data
    finally:
        if descriptor >= 0:
            os.close(descriptor)
        for opened in reversed(directories):
            os.close(opened)


def _load_bootstrap(root_fd: int, root: Path, expected_bootstrap_sha256: str):
    relative = "feasibility/tf00/f3b2_transfer_diagnostic_norecord_r8_bootstrap.py"
    source = _launcher_read(root_fd, relative, 256 * 1024)
    if "sha256:" + hashlib.sha256(source).hexdigest() != expected_bootstrap_sha256:
        raise RuntimeError("launcher bootstrap Digest mismatch")
    name = f"_tf00_r8_test_bootstrap_{id(source)}"
    module = types.ModuleType(name)
    module.__file__ = relative
    module.__package__ = ""
    sys.modules[name] = module
    try:
        exec(compile(source, relative, "exec", dont_inherit=True), module.__dict__)
    except Exception:
        sys.modules.pop(name, None)
        raise
    return module


def _open_root(root: Path) -> int:
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    return os.open(root, flags)


def _bootstrap_candidate(root: Path, *, audit=None):
    descriptor = _open_root(root)
    try:
        module = _load_bootstrap(descriptor, root, EXPECTED_BOOTSTRAP_SHA256)
        candidate = module.load_candidate(
            descriptor, root, EXPECTED_MANIFEST_SHA256, audit=audit,
        )
        return descriptor, module, candidate
    except BaseException:
        os.close(descriptor)
        raise


def setUpModule():
    global ROOT_FD, bootstrap, AUTHORITY, runner, verifier
    if EXPECTED_BOOTSTRAP_SHA256 is None or EXPECTED_MANIFEST_SHA256 is None:
        raise RuntimeError("TF00_R8 external bootstrap and manifest Digests are required")
    ROOT_FD = _open_root(ROOT)
    bootstrap = _load_bootstrap(ROOT_FD, ROOT, EXPECTED_BOOTSTRAP_SHA256)
    candidate = bootstrap.load_candidate(
        ROOT_FD, ROOT, EXPECTED_MANIFEST_SHA256, audit=BOOTSTRAP_AUDIT,
    )
    AUTHORITY = candidate.authority
    verifier = candidate.verifier
    runner = candidate.runner


def tearDownModule():
    global ROOT_FD
    if ROOT_FD >= 0:
        os.fstat(ROOT_FD)
        os.close(ROOT_FD)
        ROOT_FD = -1


class VerifyNoRecordTests(unittest.TestCase):
    def _assert_audit_balanced(self, events):
        balance = {}
        for action, label, descriptor in events:
            kind = action.removeprefix("open-").removeprefix("close-")
            key = (kind, label, descriptor)
            if action.startswith("open-"):
                balance[key] = balance.get(key, 0) + 1
            else:
                balance[key] = balance.get(key, 0) - 1
                self.assertGreaterEqual(balance[key], 0, key)
        self.assertTrue(balance)
        self.assertTrue(all(value == 0 for value in balance.values()), balance)

    def _copy_no_git_repository(self, parent: Path) -> Path:
        destination = parent / "repository"
        shutil.copytree(
            ROOT,
            destination,
            ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"),
        )
        self.assertFalse((destination / ".git").exists())
        return destination

    def _copy_r24(self, root: Path) -> Path:
        destination = root / verifier.R24_NAMESPACE
        destination.parent.mkdir(parents=True)
        shutil.copytree(ROOT / verifier.R24_NAMESPACE, destination)
        return destination

    def _verify_r24_in_bootstrapped_copy(self, root: Path) -> None:
        descriptor, _module, candidate = _bootstrap_candidate(root)
        try:
            candidate.verifier.verify_r24(root)
        finally:
            os.close(descriptor)

    def _load_authenticated_r24(self, name: str):
        relative = f"{verifier.R24_NAMESPACE}/verify_revision.py"
        source = AUTHORITY.read_protected(relative, verifier.MAX_PROTECTED_TEXT_BYTES)
        return verifier.load_module_bytes(
            source, relative, name, verifier.R24_VERIFIER_SHA256,
        )

    @staticmethod
    def _substitute_member(data: bytes) -> bytes:
        changed = bytearray(data)
        for index, value in enumerate(changed[:-1]):
            if 65 <= value <= 90 or 97 <= value <= 122:
                changed[index] = ord("X") if value != ord("X") else ord("Y")
                return bytes(changed)
        raise AssertionError("member has no substitutable ASCII byte")

    @staticmethod
    def _refresh_acceptance_digest(data: bytes, r24_module) -> bytes:
        lines = data.decode("utf-8").splitlines()
        index = next(
            position for position, line in enumerate(lines)
            if line.startswith("declared_record_digest: ")
        )
        lines[index] = "declared_record_digest: SELF_REFERENCE_EXCLUDED"
        canonical = ("\n".join(lines) + "\n").encode("utf-8")
        stream = (
            r24_module.ACCEPTANCE_CANONICALIZATION.encode("ascii")
            + b"\0"
            + str(len(canonical)).encode("ascii")
            + b"\0"
            + canonical
        )
        lines[index] = "declared_record_digest: sha256:" + hashlib.sha256(stream).hexdigest()
        return ("\n".join(lines) + "\n").encode("utf-8")

    def test_candidate_tree_and_all_upstream_bindings_verify_without_envelope(self):
        verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=False)
        self.assertEqual(len(verifier.candidate_digests(ROOT, EXPECTED_MANIFEST_SHA256)), 7)
        self.assertNotIn(verifier.RECORD_FILENAME, verifier.candidate_digests(ROOT, EXPECTED_MANIFEST_SHA256))

    def test_external_bootstrap_loads_only_authenticated_verifier_bytes(self):
        verifier.verify(
            ROOT,
            expected_manifest_sha256=EXPECTED_MANIFEST_SHA256,
            expect_envelope=False,
        )
        opened = [label for action, label, _descriptor in BOOTSTRAP_AUDIT if action == "open-file"]
        self.assertEqual(opened[0], bootstrap.FROZEN_MANIFEST_PATH)
        self.assertEqual(opened.count(bootstrap.FROZEN_MANIFEST_PATH), 1)
        self.assertEqual(
            opened.count(f"{bootstrap.CANDIDATE_NAMESPACE}/verify_no_record_diagnostic_unit.py"),
            1,
        )

    def test_external_bootstrap_rejects_verifier_drift_before_compile(self):
        with tempfile.TemporaryDirectory() as name:
            copied_root = self._copy_no_git_repository(Path(name))
            target = copied_root / verifier.CANDIDATE_NAMESPACE / "verify_no_record_diagnostic_unit.py"
            target.write_bytes(target.read_bytes() + b"# pre-load drift\n")
            with self.assertRaisesRegex(RuntimeError, "candidate file does not match"):
                _bootstrap_candidate(copied_root)

    def test_external_digest_inputs_and_direct_candidate_clis_fail_closed(self):
        with self.assertRaisesRegex(RuntimeError, "bootstrap Digest mismatch"):
            _load_bootstrap(ROOT_FD, ROOT, "sha256:" + "0" * 64)
        with self.assertRaisesRegex(RuntimeError, "manifest Digest is required"):
            bootstrap.load_candidate(ROOT_FD, ROOT, None)
        audit = []
        with self.assertRaisesRegex(RuntimeError, "manifest Digest mismatch"):
            bootstrap.load_candidate(
                ROOT_FD, ROOT, "sha256:" + "0" * 64, audit=audit,
            )
        os.fstat(ROOT_FD)
        self._assert_audit_balanced(audit)

        verifier_path = f"{bootstrap.CANDIDATE_NAMESPACE}/verify_no_record_diagnostic_unit.py"
        runner_path = f"{bootstrap.CANDIDATE_NAMESPACE}/execute_no_record_diagnostic.py"
        direct_verifier = bootstrap._load_module_bytes(
            AUTHORITY.candidate_bytes[verifier_path], verifier_path, "_tf00_r8_direct_verifier",
        )
        direct_runner = bootstrap._load_module_bytes(
            AUTHORITY.candidate_bytes[runner_path], runner_path, "_tf00_r8_direct_runner",
        )
        self.assertEqual(bootstrap.main([]), 1)
        self.assertEqual(direct_verifier.main([]), 1)
        self.assertEqual(direct_runner.main([]), 2)

    def test_same_bytes_authority_path_replacement_uses_pinned_bytes(self):
        with tempfile.TemporaryDirectory() as name:
            copied_root = self._copy_no_git_repository(Path(name))
            descriptor, _module, candidate = _bootstrap_candidate(copied_root)
            try:
                paths = (
                    bootstrap.FROZEN_MANIFEST_PATH,
                    f"{bootstrap.CANDIDATE_NAMESPACE}/verify_no_record_diagnostic_unit.py",
                    f"{bootstrap.CANDIDATE_NAMESPACE}/execute_no_record_diagnostic.py",
                )
                for relative in paths:
                    path = copied_root / relative
                    held = path.with_name(path.name + ".held")
                    path.rename(held)
                    path.write_bytes(held.read_bytes())
                candidate.verifier.verify(
                    copied_root,
                    expected_manifest_sha256=EXPECTED_MANIFEST_SHA256,
                    expect_envelope=False,
                )
            finally:
                os.close(descriptor)

    def test_descriptor_relative_ancestor_replacement_stays_on_pinned_tree(self):
        with tempfile.TemporaryDirectory() as name:
            copied_root = self._copy_no_git_repository(Path(name))
            descriptor = _open_root(copied_root)
            module = _load_bootstrap(descriptor, copied_root, EXPECTED_BOOTSTRAP_SHA256)
            original = (copied_root / module.FROZEN_MANIFEST_PATH).read_bytes()
            feasibility = copied_root / "feasibility"
            held = copied_root / "feasibility.held"
            replaced = {"done": False}
            real_open = module.os.open

            def replace_after_first_component(path, flags, *args, **kwargs):
                opened = real_open(path, flags, *args, **kwargs)
                if path == "feasibility" and not replaced["done"]:
                    replaced["done"] = True
                    feasibility.rename(held)
                    replacement = feasibility / "tf00"
                    replacement.mkdir(parents=True)
                    (replacement / Path(module.FROZEN_MANIFEST_PATH).name).write_bytes(
                        b"replacement-tree\n"
                    )
                return opened

            audit = []
            try:
                with mock.patch.object(module.os, "open", side_effect=replace_after_first_component):
                    data = module.read_protected_file(
                        descriptor, module.FROZEN_MANIFEST_PATH, module.MAX_MANIFEST_BYTES, audit,
                    )
                self.assertEqual(data, original)
                self.assertTrue(replaced["done"])
                os.fstat(descriptor)
                self._assert_audit_balanced(audit)
            finally:
                if feasibility.exists():
                    shutil.rmtree(feasibility)
                if held.exists():
                    held.rename(feasibility)
                os.close(descriptor)

    def test_fifo_is_rejected_nonblocking_before_read_with_balanced_cleanup(self):
        with tempfile.TemporaryDirectory() as name:
            copied_root = self._copy_no_git_repository(Path(name))
            fifo = copied_root / "authority.fifo"
            os.mkfifo(fifo)
            descriptor = _open_root(copied_root)
            module = _load_bootstrap(descriptor, copied_root, EXPECTED_BOOTSTRAP_SHA256)
            audit = []
            started = time.monotonic()
            try:
                with self.assertRaisesRegex(RuntimeError, "regular single-link"):
                    module.read_protected_file(descriptor, "authority.fifo", 1024, audit)
                self.assertLess(time.monotonic() - started, 1.0)
                os.fstat(descriptor)
                self._assert_audit_balanced(audit)
            finally:
                os.close(descriptor)

    def test_candidate_inventory_rejects_extra_directory_cache_pyc_and_special(self):
        variants = ("extra-directory", "cache", "pyc", "special")
        for variant in variants:
            with self.subTest(variant=variant), tempfile.TemporaryDirectory() as name:
                copied_root = self._copy_no_git_repository(Path(name))
                package = copied_root / verifier.CANDIDATE_NAMESPACE
                if variant == "extra-directory":
                    (package / "extra-directory").mkdir()
                elif variant == "cache":
                    (package / "__pycache__").mkdir()
                elif variant == "pyc":
                    (package / "unexpected.pyc").write_bytes(b"bytecode")
                else:
                    target = package / "README.md"
                    target.unlink()
                    os.mkfifo(target)
                with self.assertRaisesRegex(RuntimeError, "inventory"):
                    _bootstrap_candidate(copied_root)

    def test_envelope_round_trip_and_self_digest(self):
        marker = PACKAGE / verifier.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        document = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier, EXPECTED_MANIFEST_SHA256)
        marker.write_bytes(runner.canonical_json_bytes(document))
        try:
            verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=True)
        finally:
            marker.unlink(missing_ok=True)

    def test_exact_raw_byte_verifier_needs_no_final_marker(self):
        marker = PACKAGE / verifier.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        document = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier, EXPECTED_MANIFEST_SHA256)
        data = runner.canonical_json_bytes(document)
        verifier.verify_envelope_bytes(ROOT, EXPECTED_MANIFEST_SHA256, data)
        self.assertFalse(marker.exists())

    def test_parsed_mapping_cannot_substitute_for_raw_bytes(self):
        document = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier, EXPECTED_MANIFEST_SHA256)
        with self.assertRaises(verifier.VerificationError):
            verifier.validate_envelope_bytes(ROOT, document, EXPECTED_MANIFEST_SHA256)

    def test_raw_byte_verifier_rejects_extra_field_and_noncanonical_bytes(self):
        document = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier, EXPECTED_MANIFEST_SHA256)
        document["extra"] = "not allowed"
        with self.assertRaises(verifier.VerificationError):
            verifier.verify_envelope_bytes(ROOT, EXPECTED_MANIFEST_SHA256, runner.canonical_json_bytes(document))
        document.pop("extra")
        compact = json.dumps(document, separators=(",", ":"), ensure_ascii=False).encode() + b"\n"
        with self.assertRaises(verifier.VerificationError):
            verifier.verify_envelope_bytes(ROOT, EXPECTED_MANIFEST_SHA256, compact)

    def test_each_candidate_binding_mismatch_fails_raw_byte_verifier(self):
        original = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier, EXPECTED_MANIFEST_SHA256)
        for path in tuple(original["bindings"]["candidate"]["file_sha256"]):
            document = json.loads(json.dumps(original))
            document["bindings"]["candidate"]["file_sha256"][path] = "sha256:" + "0" * 64
            document["record_sha256"] = runner.digest(
                runner.canonical_json_bytes(document, omit_record_digest=True),
            )
            with self.subTest(path=path), self.assertRaises(verifier.VerificationError):
                verifier.verify_envelope_bytes(ROOT, EXPECTED_MANIFEST_SHA256, runner.canonical_json_bytes(document))

    def test_each_exact_f3b1_binding_mismatch_fails_raw_byte_verifier(self):
        original = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier, EXPECTED_MANIFEST_SHA256)
        keys = (
            "helper_sha256", "contract_sha256", "runtime_lock_sha256", "verifier_sha256",
            "test_execute_sha256", "test_verify_sha256",
        )
        for key in keys:
            document = json.loads(json.dumps(original))
            document["bindings"]["f3b1"][key] = "sha256:" + "0" * 64
            document["record_sha256"] = runner.digest(
                runner.canonical_json_bytes(document, omit_record_digest=True),
            )
            with self.subTest(key=key), self.assertRaises(verifier.VerificationError):
                verifier.verify_envelope_bytes(ROOT, EXPECTED_MANIFEST_SHA256, runner.canonical_json_bytes(document))

    def test_each_remaining_upstream_binding_stale_or_substituted_fails(self):
        original = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier, EXPECTED_MANIFEST_SHA256)
        keys = {
            "r24": tuple(original["bindings"]["r24"]),
            "f3a": tuple(original["bindings"]["f3a"]),
            "r4": tuple(original["bindings"]["r4"]),
        }
        for group, members in keys.items():
            for key in members:
                document = json.loads(json.dumps(original))
                value = document["bindings"][group][key]
                document["bindings"][group][key] = value + 1 if type(value) is int else "stale-substitution"
                document["record_sha256"] = runner.digest(
                    runner.canonical_json_bytes(document, omit_record_digest=True),
                )
                with self.subTest(group=group, key=key), self.assertRaises(
                    verifier.VerificationError,
                ):
                    verifier.verify_envelope_bytes(ROOT, EXPECTED_MANIFEST_SHA256, runner.canonical_json_bytes(document))

    def test_envelope_tamper_fails_closed(self):
        marker = PACKAGE / verifier.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        document = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier, EXPECTED_MANIFEST_SHA256)
        document["terminal"]["code"] = "unknown"
        marker.write_bytes(runner.canonical_json_bytes(document))
        try:
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=True)
        finally:
            marker.unlink(missing_ok=True)

    def test_envelope_missing_field_fails_closed(self):
        marker = PACKAGE / verifier.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        document = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier, EXPECTED_MANIFEST_SHA256)
        document.pop("bindings")
        marker.write_bytes(runner.canonical_json_bytes(document))
        try:
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=True)
        finally:
            marker.unlink(missing_ok=True)

    def test_envelope_reordered_fields_fails_canonical_boundary(self):
        marker = PACKAGE / verifier.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        document = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier, EXPECTED_MANIFEST_SHA256)
        encoded = json.dumps(document, separators=(",", ":"), ensure_ascii=False).encode("utf-8") + b"\n"
        marker.write_bytes(encoded)
        try:
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=True)
        finally:
            marker.unlink(missing_ok=True)

    def test_legacy_record_is_not_in_candidate_allowlist(self):
        with tempfile.TemporaryDirectory() as name:
            copied_root = self._copy_no_git_repository(Path(name))
            legacy = copied_root / verifier.CANDIDATE_NAMESPACE / verifier.LEGACY_RECORD_FILENAME
            legacy.write_text("{}\n", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "inventory"):
                _bootstrap_candidate(copied_root)

    def test_preexisting_legacy_record_outside_namespace_is_ignored_and_unchanged(self):
        legacy = PACKAGE.parent / verifier.LEGACY_RECORD_FILENAME
        original = b'{"legacy":true}\n'
        legacy.write_bytes(original)
        try:
            verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=False)
            self.assertEqual(legacy.read_bytes(), original)
        finally:
            legacy.unlink(missing_ok=True)

    def test_candidate_digest_map_is_exact_and_prefixed(self):
        digests = verifier.candidate_digests(ROOT, EXPECTED_MANIFEST_SHA256)
        self.assertEqual(set(digests), {f"{verifier.CANDIDATE_NAMESPACE}/{item}" for item in verifier.STATIC_FILES})
        self.assertTrue(all(value.startswith("sha256:") and len(value) == 71 for value in digests.values()))

    def test_complete_no_git_copy_rejects_each_candidate_file_drift(self):
        with tempfile.TemporaryDirectory() as name:
            copied_root = self._copy_no_git_repository(Path(name))
            descriptor, _module, candidate = _bootstrap_candidate(copied_root)
            try:
                candidate.verifier.verify(
                    copied_root,
                    expected_manifest_sha256=EXPECTED_MANIFEST_SHA256,
                    expect_envelope=False,
                )
            finally:
                os.close(descriptor)
            for relative in verifier.STATIC_FILES:
                target = copied_root / verifier.CANDIDATE_NAMESPACE / relative
                original = target.read_bytes()
                target.write_bytes(original + b"# frozen-manifest drift\n")
                try:
                    with self.subTest(relative=relative), self.assertRaisesRegex(
                        RuntimeError, "candidate file does not match",
                    ):
                        _bootstrap_candidate(copied_root)
                finally:
                    target.write_bytes(original)

    def test_no_git_manifest_byte_drift_and_current_tree_regeneration_fail(self):
        with tempfile.TemporaryDirectory() as name:
            copied_root = self._copy_no_git_repository(Path(name))
            manifest_path = copied_root / verifier.FROZEN_MANIFEST_PATH
            original_manifest = manifest_path.read_bytes()
            manifest_path.write_bytes(original_manifest + b" \n")
            with self.assertRaisesRegex(RuntimeError, "manifest Digest mismatch"):
                _bootstrap_candidate(copied_root)

            manifest_path.write_bytes(original_manifest)
            target = copied_root / verifier.CANDIDATE_NAMESPACE / "README.md"
            target.write_bytes(target.read_bytes() + b"# forged current tree\n")
            document = verifier.strict_json_loads(original_manifest)
            readme_path = f"{verifier.CANDIDATE_NAMESPACE}/README.md"
            for entry in document["files"]:
                if entry["path"] == readme_path:
                    entry["sha256"] = "sha256:" + verifier.sha256_bytes(target.read_bytes())
            forged_manifest = verifier.canonical_json_bytes(document)
            manifest_path.write_bytes(forged_manifest)
            self.assertNotEqual(
                "sha256:" + verifier.sha256_bytes(forged_manifest),
                EXPECTED_MANIFEST_SHA256,
            )
            with self.assertRaisesRegex(RuntimeError, "manifest Digest mismatch"):
                _bootstrap_candidate(copied_root)

    def test_no_git_manifest_filesystem_boundary_is_exact(self):
        variants = ("missing", "alternate", "symlink", "directory", "multi-link")
        for variant in variants:
            with self.subTest(variant=variant), tempfile.TemporaryDirectory() as name:
                copied_root = self._copy_no_git_repository(Path(name))
                manifest_path = copied_root / verifier.FROZEN_MANIFEST_PATH
                held = manifest_path.with_name(manifest_path.name + ".held")
                if variant == "missing":
                    manifest_path.unlink()
                elif variant == "alternate":
                    manifest_path.rename(held)
                elif variant == "symlink":
                    manifest_path.rename(held)
                    manifest_path.symlink_to(held.name)
                elif variant == "directory":
                    manifest_path.rename(held)
                    manifest_path.mkdir()
                else:
                    manifest_path.rename(held)
                    os.link(held, manifest_path)
                with self.assertRaisesRegex(
                    RuntimeError, "protected file|regular single-link",
                ):
                    _bootstrap_candidate(copied_root)

    def test_authenticated_manifest_parser_rejects_schema_and_path_matrix(self):
        original = AUTHORITY.manifest_bytes
        self.assertIs(original, verifier._controlled_manifest_bytes(ROOT))
        self.assertEqual(
            bootstrap.parse_frozen_manifest_bytes(original),
            verifier.parse_frozen_manifest_bytes(original),
        )
        base = verifier.strict_json_loads(original)
        variants = {}

        extra = json.loads(json.dumps(base))
        extra["extra"] = True
        variants["extra-field"] = verifier.canonical_json_bytes(extra)
        missing = json.loads(json.dumps(base))
        missing.pop("candidate_namespace")
        variants["missing-field"] = verifier.canonical_json_bytes(missing)
        schema = json.loads(json.dumps(base))
        schema["schema_version"] = 2
        variants["schema-version"] = verifier.canonical_json_bytes(schema)
        namespace = json.loads(json.dumps(base))
        namespace["candidate_namespace"] += "-substituted"
        variants["namespace"] = verifier.canonical_json_bytes(namespace)
        missing_entry = json.loads(json.dumps(base))
        missing_entry["files"].pop()
        variants["missing-entry"] = verifier.canonical_json_bytes(missing_entry)
        extra_entry = json.loads(json.dumps(base))
        extra_entry["files"].append(dict(extra_entry["files"][-1]))
        variants["extra-entry"] = verifier.canonical_json_bytes(extra_entry)
        duplicate = json.loads(json.dumps(base))
        duplicate["files"][1] = dict(duplicate["files"][0])
        variants["duplicate-entry"] = verifier.canonical_json_bytes(duplicate)
        reordered = json.loads(json.dumps(base))
        reordered["files"][0], reordered["files"][1] = (
            reordered["files"][1], reordered["files"][0],
        )
        variants["reordered-entry"] = verifier.canonical_json_bytes(reordered)
        for label, path in {
            "absolute-path": "/tmp/substituted",
            "dot-segment": f"{verifier.CANDIDATE_NAMESPACE}/../README.md",
            "empty-path": "",
            "doubled-separator": f"{verifier.CANDIDATE_NAMESPACE}//README.md",
            "backslash-path": f"{verifier.CANDIDATE_NAMESPACE}\\README.md",
            "path-substitution": f"{verifier.CANDIDATE_NAMESPACE}/SUBSTITUTED.md",
        }.items():
            document = json.loads(json.dumps(base))
            document["files"][0]["path"] = path
            variants[label] = verifier.canonical_json_bytes(document)
        malformed_digest = json.loads(json.dumps(base))
        malformed_digest["files"][0]["sha256"] = "sha256:not-a-digest"
        variants["malformed-digest"] = verifier.canonical_json_bytes(malformed_digest)

        for label, data in variants.items():
            with self.subTest(label=label), self.assertRaises(RuntimeError):
                bootstrap.parse_frozen_manifest_bytes(data)
            with self.subTest(label=f"verifier-{label}"), self.assertRaises(
                verifier.VerificationError,
            ):
                verifier.parse_frozen_manifest_bytes(data)

    def test_authenticated_manifest_parser_rejects_byte_matrix(self):
        original = AUTHORITY.manifest_bytes
        document = verifier.strict_json_loads(original)
        duplicate_key = original.replace(
            b'  "schema_version": 1\n',
            b'  "schema_version": 1,\n  "schema_version": 1\n',
            1,
        )
        variants = {
            "invalid-utf8": b"\xff\n",
            "crlf": original.replace(b"\n", b"\r\n", 1),
            "nul": original[:-1] + b"\x00\n",
            "noncanonical": json.dumps(document, separators=(",", ":")).encode("utf-8") + b"\n",
            "duplicate-key": duplicate_key,
            "missing-final-lf": original[:-1],
            "extra-final-lf": original + b"\n",
            "oversized": original + b" " * (verifier.MAX_FROZEN_MANIFEST_BYTES + 1),
        }
        for label, data in variants.items():
            with self.subTest(label=label), self.assertRaises(RuntimeError):
                bootstrap.parse_frozen_manifest_bytes(data)
            with self.subTest(label=f"verifier-{label}"), self.assertRaises(
                verifier.VerificationError,
            ):
                verifier.parse_frozen_manifest_bytes(data)

    def test_duplicate_json_fields_are_rejected(self):
        with self.assertRaises(verifier.VerificationError):
            verifier.strict_json_loads(b'{"terminal": {}, "terminal": {}}')

    def test_duplicate_envelope_fields_are_rejected(self):
        marker = PACKAGE / verifier.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        marker.write_bytes(b'{"record_kind": "x", "record_kind": "y"}\n')
        try:
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=True)
        finally:
            marker.unlink(missing_ok=True)

    def test_extra_candidate_path_fails_allowlist(self):
        with tempfile.TemporaryDirectory() as name:
            copied_root = self._copy_no_git_repository(Path(name))
            extra = copied_root / verifier.CANDIDATE_NAMESPACE / "extra.txt"
            extra.write_text("unexpected\n", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "inventory"):
                _bootstrap_candidate(copied_root)

    def test_symlink_candidate_file_fails_closed(self):
        with tempfile.TemporaryDirectory() as name:
            copied_root = self._copy_no_git_repository(Path(name))
            target = copied_root / verifier.CANDIDATE_NAMESPACE / "README.md"
            moved = copied_root / "README.md.real"
            target.rename(moved)
            target.symlink_to(moved.name)
            with self.assertRaisesRegex(RuntimeError, "inventory"):
                _bootstrap_candidate(copied_root)

    def test_upstream_digest_drift_fails_closed(self):
        with mock.patch.object(verifier, "upstream_digests", return_value={"helper_sha256": "sha256:" + "0" * 64}):
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=False)

    def test_each_upstream_digest_mismatch_fails_closed(self):
        expected = verifier.upstream_digests(ROOT)
        for key in expected:
            drifted = dict(expected)
            drifted[key] = "sha256:" + "0" * 64
            with self.subTest(key=key), mock.patch.object(verifier, "upstream_digests", return_value=drifted):
                with self.assertRaises(verifier.VerificationError):
                    verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=False)

    def test_f3a_and_r4_runner_digest_mismatches_fail_closed(self):
        with mock.patch.object(verifier, "F3A_ARTIFACT_LOCK_SHA256", "0" * 64):
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=False)
        with mock.patch.object(verifier, "R4_RUNNER_SHA256", "0" * 64):
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=False)

    def test_r4_lock_digest_mismatch_fails_closed_independently(self):
        with mock.patch.object(verifier, "R4_LOCK_SHA256", "0" * 64):
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=False)

    def test_r24_verifier_digest_mismatch_fails_closed(self):
        with mock.patch.object(verifier, "R24_VERIFIER_SHA256", "0" * 64):
            with self.assertRaises(verifier.VerificationError):
                verifier.verify_r24(ROOT)

    def test_each_r24_canonical_member_substitution_fails_no_git_verification(self):
        r24 = self._load_authenticated_r24("_tf00_r24_matrix")
        with tempfile.TemporaryDirectory() as name:
            copied_root = self._copy_no_git_repository(Path(name))
            copied = copied_root / verifier.R24_NAMESPACE
            for member in r24.MEMBER_FILENAMES:
                target = copied / member
                original = target.read_bytes()
                target.write_bytes(self._substitute_member(original))
                try:
                    with self.subTest(member=member), self.assertRaises(RuntimeError):
                        self._verify_r24_in_bootstrapped_copy(copied_root)
                finally:
                    target.write_bytes(original)

    def test_r24_missing_and_extra_member_fail_exact_tree(self):
        r24 = self._load_authenticated_r24("_tf00_r24_tree_matrix")
        with tempfile.TemporaryDirectory() as name:
            copied_root = self._copy_no_git_repository(Path(name))
            copied = copied_root / verifier.R24_NAMESPACE
            target = copied / r24.MEMBER_FILENAMES[0]
            held = copied_root / target.name
            target.rename(held)
            try:
                with self.assertRaisesRegex(RuntimeError, "upstream inventory"):
                    _bootstrap_candidate(copied_root)
            finally:
                held.rename(target)
            extra = copied / "EXTRA.md"
            extra.write_text("extra\n", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "upstream inventory"):
                _bootstrap_candidate(copied_root)

    def test_each_r24_adr_acceptance_binding_substitution_fails(self):
        r24 = self._load_authenticated_r24("_tf00_r24_adr_matrix")
        with tempfile.TemporaryDirectory() as name:
            copied_root = self._copy_no_git_repository(Path(name))
            copied = copied_root / verifier.R24_NAMESPACE
            record = copied / "ACCEPTANCE_RECORD"
            original = record.read_text(encoding="utf-8")
            for identity in r24.ADR_IDENTITIES:
                prefix = f"adr_decision_revision: {identity} "
                self.assertIn(prefix, original)
                changed = original.replace(
                    prefix + next(
                        line.removeprefix(prefix) for line in original.splitlines()
                        if line.startswith(prefix)
                    ),
                    prefix + "sha256:" + "0" * 64,
                    1,
                )
                record.write_text(changed, encoding="utf-8")
                try:
                    with self.subTest(identity=identity), self.assertRaises(RuntimeError):
                        self._verify_r24_in_bootstrapped_copy(copied_root)
                finally:
                    record.write_text(original, encoding="utf-8")

    def test_r24_acceptance_authority_id_digest_and_blueprint_digest_matrix(self):
        r24 = self._load_authenticated_r24("_tf00_r24_acceptance_matrix")
        with tempfile.TemporaryDirectory() as name:
            copied_root = self._copy_no_git_repository(Path(name))
            copied = copied_root / verifier.R24_NAMESPACE
            record = copied / "ACCEPTANCE_RECORD"
            original = record.read_bytes()
            substitutions = {
                "authority": original.replace(
                    b"authority_id: veronica-repository-owner",
                    b"authority_id: substituted-owner",
                    1,
                ),
                "record-id": original.replace(
                    verifier.ACCEPTANCE_RECORD_ID.encode("ascii"),
                    b"substituted-record-id",
                    1,
                ),
            }
            for label, changed in substitutions.items():
                record.write_bytes(self._refresh_acceptance_digest(changed, r24))
                try:
                    with self.subTest(label=label), self.assertRaises(RuntimeError):
                        self._verify_r24_in_bootstrapped_copy(copied_root)
                finally:
                    record.write_bytes(original)

            changed_digest = original.replace(
                verifier.ACCEPTANCE_RECORD_DIGEST.encode("ascii"),
                ("sha256:" + "0" * 64).encode("ascii"),
                1,
            )
            record.write_bytes(changed_digest)
            try:
                with self.assertRaises(RuntimeError):
                    self._verify_r24_in_bootstrapped_copy(copied_root)
            finally:
                record.write_bytes(original)

            descriptor, _module, candidate = _bootstrap_candidate(copied_root)
            try:
                with mock.patch.object(
                    candidate.verifier, "BLUEPRINT_DIGEST", "sha256:" + "0" * 64,
                ):
                    with self.assertRaises(RuntimeError):
                        candidate.verifier.verify_r24(copied_root)
            finally:
                os.close(descriptor)

    def test_candidate_namespace_substitution_fails_closed(self):
        with mock.patch.object(verifier, "CANDIDATE_NAMESPACE", "feasibility/tf00/f3b2_transfer_diagnostic_norecord_r99"):
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=False)

    def test_invalid_utf8_and_line_endings_fail_closed(self):
        with tempfile.TemporaryDirectory() as name:
            copied_root = self._copy_no_git_repository(Path(name))
            target = copied_root / verifier.CANDIDATE_NAMESPACE / "README.md"
            original = target.read_bytes()
            target.write_bytes(original[:-1] + b"\r\n")
            with self.assertRaisesRegex(RuntimeError, "candidate file does not match"):
                _bootstrap_candidate(copied_root)
            target.write_bytes(b"\xff\n")
            with self.assertRaisesRegex(RuntimeError, "candidate file does not match"):
                _bootstrap_candidate(copied_root)

    def test_r24_authority_tuple_is_not_git_dependent(self):
        verifier.verify_r24(ROOT)
        self.assertEqual(verifier.BLUEPRINT_REVISION, "veronica-blueprint-kernel-v1-revision-0024")
        self.assertTrue(verifier.ACCEPTANCE_RECORD_DIGEST.startswith("sha256:"))


if __name__ == "__main__":
    unittest.main()
