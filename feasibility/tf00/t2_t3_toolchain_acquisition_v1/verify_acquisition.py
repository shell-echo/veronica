#!/usr/bin/env python3
"""Offline verifier for the T2/T3 acquisition candidate and final record."""

from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path


CANDIDATE_DIR = Path(__file__).resolve().parent
REPOSITORY_ROOT = CANDIDATE_DIR.parents[2]
LOCKS_PATH = CANDIDATE_DIR / "LOCKS.json"
ACQUIRE_PATH = CANDIDATE_DIR / "acquire_toolchain.py"
VERIFY_PATH = CANDIDATE_DIR / "verify_acquisition.py"
RECORD_PATH = CANDIDATE_DIR / "ACQUISITION_RECORD.json"
STATIC_FILES = ("LOCKS.json", "acquire_toolchain.py", "verify_acquisition.py")
FINAL_FILES = STATIC_FILES + ("ACQUISITION_RECORD.json",)
EXPECTED_PLAN_SUBJECT = "96d00b02695a519f4be2c42bed6ef45975e999dcb232e815324208e035b0cf59"
EXPECTED_STATIC_MANIFEST = "cea45a71e3ed83cd4638d25dd772831f729eb53d5c85aeefe481d1b521587586"
EXPECTED_CORRECTION_LOCKS = "dbc54ed785fe44b94fadfa4741e4c885036d9e32cda24b16bf6fe611a32765dd"
EXPECTED_ARTIFACTS = {
    "python-source-3.14.7": (
        "Python-3.14.7.tar.xz",
        24053924,
        "3b48dac8fb59f62eaa67ac83c1eb12bda1b7a08406dd286e252c11a66be27f81",
        "www.python.org",
        0,
    ),
    "temporal-cli-checksums-1.9.1": (
        "checksums.txt",
        836,
        "cc22cb0df0a9bab358500dce212616e8622b0649df68317d9858867d7dc69bd2",
        "github.com",
        1,
    ),
    "temporal-cli-1.9.1-darwin-arm64": (
        "temporal_cli_1.9.1_darwin_arm64.tar.gz",
        43195714,
        "41e0425378fcb4fb5766340b97435e20fe47bbff2d7bf644ec2d51f7662b7c56",
        "github.com",
        1,
    ),
    "temporalio-1.33.0": (
        "temporalio-1.33.0-cp310-abi3-macosx_11_0_arm64.whl",
        13572589,
        "a46970c35acf77dfe142ee2aa3504462a3ff7aa12abdada57e7e8e2488930cbc",
        "files.pythonhosted.org",
        0,
    ),
    "nexus-rpc-1.4.0": (
        "nexus_rpc-1.4.0-py3-none-any.whl",
        29645,
        "14c953d3519113f8ccec533a9efdb6b10c28afef75d11cdd6d422640c40b3a49",
        "files.pythonhosted.org",
        0,
    ),
    "protobuf-7.36.2": (
        "protobuf-7.36.2-cp310-abi3-macosx_10_9_universal2.whl",
        456039,
        "cbc70b17ee27e28894c7fee8bb04be1abead49e936bc70eb60052531eee2079e",
        "files.pythonhosted.org",
        0,
    ),
    "types-protobuf-7.35.1.20260906": (
        "types_protobuf-7.35.1.20260906-py3-none-any.whl",
        86419,
        "5155e48569e0dabff303fdf578db96cd31ea9a4a63b18018a4ceac6b0ae17462",
        "files.pythonhosted.org",
        0,
    ),
    "typing-extensions-4.16.0": (
        "typing_extensions-4.16.0-py3-none-any.whl",
        45571,
        "481caa481374e813c1b176ada14e97f1f67a4539ce9cfeb3f350d78d6370c2e8",
        "files.pythonhosted.org",
        0,
    ),
}
EXPECTED_SYMLINKS = {
    "Python-3.14.7/Misc/mypy/_colorize.py": "../../Lib/_colorize.py",
    "Python-3.14.7/Misc/mypy/_pyrepl": "../../Lib/_pyrepl",
    "Python-3.14.7/Misc/mypy/token.py": "../../Lib/token.py",
    "Python-3.14.7/Misc/mypy/tomllib": "../../Lib/tomllib",
}
EXPECTED_READERS = (
    "plans/TF00_T2_T3_TOOLCHAIN_ARTIFACT_ACQUISITION.md",
    "plans/TF00_T2_T3_RUNTIME_CANDIDATE_CORRECTION.md",
    "plans/TF00_T2_T3_TOOLCHAIN_ARTIFACT_FIXTURE_BOUNDED_RUNTIME_SUCCESSOR.md",
    "plans/TF00_T2_T3_COMBINED_DURABLE_RUNTIME_ROUTE.md",
    "plans/README.md",
    "plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md",
    "STATUS.md",
)
EXPECTED_SUBPATHS = (
    "artifacts",
    "source",
    "build",
    "python-3.14.7",
    "temporal-cli-1.9.1",
    "sdk-site",
    "home",
    "tmp",
    "logs",
)
EXPECTED_IMPORTS = {"_ssl", "_hashlib", "readline", "_sqlite3", "zlib"}
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class VerificationError(RuntimeError):
    pass


def fail(message):
    raise VerificationError(message)


def reject_duplicate_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            fail("duplicate JSON key")
        result[key] = value
    return result


def checked_bytes(path, text=True):
    details = path.lstat()
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISREG(details.st_mode) or details.st_nlink != 1:
        fail("candidate path is not a single-link regular file")
    data = path.read_bytes()
    if text:
        if not data.endswith(b"\n") or b"\r" in data or b"\x00" in data:
            fail("candidate text encoding or LF mismatch")
        try:
            data.decode("utf-8")
        except UnicodeDecodeError as error:
            raise VerificationError("candidate is not UTF-8") from error
        for line in data.splitlines():
            if line.endswith((b" ", b"\t")):
                fail("candidate contains trailing whitespace")
    return data


def load_json(path):
    raw = checked_bytes(path)
    try:
        value = json.loads(raw, object_pairs_hook=reject_duplicate_pairs)
    except json.JSONDecodeError as error:
        raise VerificationError("invalid JSON") from error
    if not isinstance(value, dict):
        fail("JSON root is not an object")
    return value


def canonical_json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def sha256_bytes(value):
    return hashlib.sha256(value).hexdigest()


def sha256_path(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while True:
            block = stream.read(1024 * 1024)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def require_equal(actual, expected, message):
    if actual != expected:
        fail(message)


def validate_artifacts(locks):
    artifacts = locks.get("artifacts")
    if not isinstance(artifacts, list) or len(artifacts) != 8:
        fail("external artifact cardinality mismatch")
    observed = {}
    filenames = set()
    urls = set()
    for artifact in artifacts:
        if not isinstance(artifact, dict):
            fail("artifact lock is not an object")
        artifact_id = artifact.get("id")
        if artifact_id in observed or artifact.get("filename") in filenames or artifact.get("url") in urls:
            fail("artifact identity, filename or URL repeated")
        filenames.add(artifact.get("filename"))
        urls.add(artifact.get("url"))
        observed[artifact_id] = (
            artifact.get("filename"),
            artifact.get("bytes"),
            artifact.get("sha256"),
            artifact.get("initial_host"),
            artifact.get("redirects"),
        )
        if not isinstance(artifact.get("url"), str) or not artifact["url"].startswith(
            "https://" + artifact.get("initial_host", "") + "/"
        ):
            fail("artifact URL authority mismatch")
        if artifact.get("redirects") == 1:
            require_equal(artifact.get("final_host"), "release-assets.githubusercontent.com", "release redirect host mismatch")
            require_equal(artifact.get("redirect_statuses"), [302, 307, 308], "release redirect status mismatch")
        elif "final_host" in artifact or "redirect_statuses" in artifact:
            fail("zero-redirect artifact has redirect fields")
    require_equal(observed, EXPECTED_ARTIFACTS, "exact artifact set drift")
    require_equal(sum(item["bytes"] for item in artifacts), 81440737, "aggregate artifact bytes mismatch")
    require_equal(locks.get("total_external_artifact_bytes"), 81440737, "aggregate byte lock mismatch")


def validate_locks(locks):
    require_equal(locks.get("schema_version"), 1, "lock schema mismatch")
    require_equal(locks.get("acquisition_id"), "tf00-t2-t3-toolchain-acquisition-v1", "acquisition ID mismatch")
    authority = locks.get("authority", {})
    require_equal(authority.get("plan_review_subject_sha256"), EXPECTED_PLAN_SUBJECT, "plan subject drift")
    require_equal(authority.get("static_manifest_sha256"), EXPECTED_STATIC_MANIFEST, "static manifest lock drift")
    require_equal(authority.get("correction_locks_sha256"), EXPECTED_CORRECTION_LOCKS, "correction lock drift")
    require_equal(
        authority.get("plan_token"),
        "tf00-t2-t3-toolchain-artifact-acquisition-plan-reviewed-v1",
        "plan token mismatch",
    )
    validate_artifacts(locks)
    embedded = locks.get("embedded_pip", {})
    require_equal(embedded.get("version"), "26.2.1", "embedded pip version mismatch")
    require_equal(embedded.get("bytes"), 1816632, "embedded pip size mismatch")
    require_equal(
        embedded.get("sha256"),
        "71138adf1f4ca900cdb7d289c21b7494329f2332b6d85f0e1c42108c0384ed3e",
        "embedded pip digest mismatch",
    )
    require_equal(embedded.get("license_file_count"), 22, "embedded pip license count mismatch")
    require_equal(embedded.get("external_dependencies"), [], "embedded pip dependency mismatch")
    archives = locks.get("archives", {})
    require_equal(archives.get("python_source", {}).get("allowed_symlinks"), EXPECTED_SYMLINKS, "CPython symlink lock drift")
    require_equal(archives.get("python_source", {}).get("tag"), "v3.14.7", "CPython tag drift")
    require_equal(
        archives.get("python_source", {}).get("commit"),
        "823f0323ee6ec1402088b73bce1a38473cac36dc",
        "CPython commit drift",
    )
    require_equal(
        archives.get("python_source", {}).get("tree"),
        "d046931f9fab3cb94b7179809be4961977819a8b",
        "CPython tree drift",
    )
    require_equal(archives.get("cli", {}).get("allowed_symlinks"), {}, "CLI symlink policy mismatch")
    require_equal(tuple(locks.get("readers", [])), EXPECTED_READERS, "ProjectControl reader set mismatch")
    require_equal(tuple(locks.get("paths", {}).get("subpaths", [])), EXPECTED_SUBPATHS, "owned subpath set mismatch")
    require_equal(locks.get("paths", {}).get("root"), "/tmp/veronica-tf00-t2-t3-acquisition-v1", "owned root mismatch")
    require_equal(
        locks.get("paths", {}).get("record"),
        "feasibility/tf00/t2_t3_toolchain_acquisition_v1/ACQUISITION_RECORD.json",
        "record path mismatch",
    )
    require_equal(
        locks.get("candidate", {}).get("allowed_files_before_execution"),
        list(STATIC_FILES),
        "candidate preexecution allowlist mismatch",
    )
    require_equal(
        locks.get("candidate", {}).get("candidate_reviewed_token"),
        "tf00-t2-t3-toolchain-artifact-acquisition-candidate-reviewed-v1",
        "candidate review token mismatch",
    )
    required_reader_fields = locks.get("candidate", {}).get("required_reader_fields", {})
    require_equal(required_reader_fields.get("AcquisitionTechnicalCandidateReviewCounts"), "0/0/0", "review count gate mismatch")
    require_equal(required_reader_fields.get("AcquisitionExecutionState"), "not-started", "execution state gate mismatch")
    require_equal(required_reader_fields.get("RuntimeAuthorization"), "not-granted", "runtime gate mismatch")
    require_equal(required_reader_fields.get("CredentialAuthorization"), "not-granted", "credential gate mismatch")
    authorization = locks.get("authorization", {})
    require_equal(authorization.get("artifact_acquisition"), "granted-pending-technical-candidate-review", "acquisition authorization mismatch")
    require_equal(authorization.get("install"), "granted-pending-technical-candidate-review", "install authorization mismatch")
    for name in ("bp05", "commit", "credential", "fixture_execution", "result_publication", "runtime", "runtime_network"):
        require_equal(authorization.get(name), "not-granted", "forbidden authorization drift")
    network = locks.get("network", {})
    require_equal(network.get("scheme"), "https", "network scheme mismatch")
    require_equal(network.get("ports"), [443], "network port mismatch")
    require_equal(network.get("connect_timeout_seconds"), 15, "connect timeout mismatch")
    require_equal(network.get("no_progress_timeout_seconds"), 30, "no-progress timeout mismatch")
    require_equal(network.get("transfer_deadline_seconds"), 600, "transfer deadline mismatch")
    require_equal(network.get("metadata_response_bytes"), 1048576, "metadata response cap mismatch")
    require_equal(network.get("metadata_aggregate_bytes"), 10485760, "metadata aggregate cap mismatch")
    resources = locks.get("resources", {})
    expected_resources = {
        "action_deadline_seconds": 4500,
        "build_install_deadline_seconds": 2700,
        "build_jobs": 2,
        "cleanup_deadline_seconds": 300,
        "log_aggregate_bytes": 67108864,
        "log_stream_bytes": 16777216,
        "max_concurrent_descendants": 8,
        "preflight_deadline_seconds": 600,
        "root_bytes": 4294967296,
        "rss_bytes": 4294967296,
        "termination_grace_seconds": 5,
        "transfer_deadline_seconds": 600,
        "verification_deadline_seconds": 300,
    }
    require_equal(resources, expected_resources, "resource envelope mismatch")
    build = locks.get("build", {})
    require_equal(build.get("make_argv"), ["/usr/bin/make", "-j2"], "build parallelism mismatch")
    require_equal(build.get("make_install_argv"), ["/usr/bin/make", "install"], "install command mismatch")
    require_equal(
        build.get("offline_blockers"),
        {
            "BREW": "/usr/bin/false",
            "CURL": "/usr/bin/false",
            "HOMEBREW_NO_AUTO_UPDATE": "1",
            "PIP_CONFIG_FILE": "/dev/null",
            "PIP_DISABLE_PIP_VERSION_CHECK": "1",
            "PIP_NO_INDEX": "1",
            "PORT": "/usr/bin/false",
            "WGET": "/usr/bin/false",
        },
        "offline command blockers mismatch",
    )
    require_equal(set(build.get("required_imports", [])), EXPECTED_IMPORTS, "required import set mismatch")
    require_equal(build.get("umask"), "077", "build umask mismatch")
    environment = build.get("environment", {})
    for key in (
        "AR",
        "CC",
        "CONFIG_SITE",
        "CPPFLAGS",
        "CXX",
        "HOME",
        "LANG",
        "LC_ALL",
        "LDFLAGS",
        "MACOSX_DEPLOYMENT_TARGET",
        "PATH",
        "PKG_CONFIG",
        "PKG_CONFIG_LIBDIR",
        "PKG_CONFIG_PATH",
        "PYTHONNOUSERSITE",
        "PYTHONPATH",
        "RANLIB",
        "SDKROOT",
        "STRIP",
        "TMPDIR",
    ):
        if key not in environment:
            fail("clean build environment incomplete")
    require_equal(environment.get("PYTHONPATH"), "", "ambient PYTHONPATH is not empty")
    require_equal(environment.get("CONFIG_SITE"), "/dev/null", "CONFIG_SITE mismatch")
    package_install = locks.get("package_install", {})
    require_equal(
        package_install.get("native_wheel_tags"),
        ["cp310-abi3-macosx_11_0_arm64", "cp310-abi3-macosx_10_9_universal2"],
        "native wheel tags mismatch",
    )
    install_prefix = package_install.get("argv_prefix", [])
    require_equal(
        install_prefix[:5],
        [
            "/tmp/veronica-tf00-t2-t3-acquisition-v1/python-3.14.7/bin/python3.14",
            "-m",
            "pip",
            "--isolated",
            "install",
        ],
        "pip install command prefix mismatch",
    )
    for flag in ("--no-index", "--no-deps", "--no-compile", "--disable-pip-version-check"):
        if flag not in install_prefix:
            fail("offline pip flag missing")
    require_equal(
        package_install.get("distributions"),
        {
            "nexus-rpc": "1.4.0",
            "protobuf": "7.36.2",
            "temporalio": "1.33.0",
            "types-protobuf": "7.35.1.20260906",
            "typing-extensions": "4.16.0",
        },
        "installed distribution closure mismatch",
    )
    advisories = locks.get("advisories", {})
    require_equal(len(advisories.get("github_repositories", [])), 3, "GitHub advisory query set mismatch")
    require_equal(len(advisories.get("osv_packages", [])), 6, "OSV query set mismatch")
    require_equal(advisories.get("required_result"), "zero-advisories-per-query", "advisory result policy mismatch")
    result = locks.get("result", {})
    require_equal(
        result.get("publication"),
        "same-directory-o_excl-fsync-hardlink-no-replace-unlink-fsync",
        "publication protocol mismatch",
    )


def validate_source(source_bytes):
    source = source_bytes.decode("utf-8")
    try:
        tree = ast.parse(source, filename=str(ACQUIRE_PATH))
        compile(source, str(ACQUIRE_PATH), "exec")
    except (SyntaxError, ValueError) as error:
        raise VerificationError("acquisition source does not compile") from error
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split(".")[0])
        elif isinstance(node, ast.Call):
            for keyword in node.keywords:
                if keyword.arg == "shell" and isinstance(keyword.value, ast.Constant) and keyword.value.value is True:
                    fail("shell=True is forbidden")
    allowed_imports = {
        "__future__",
        "argparse",
        "contextlib",
        "email",
        "hashlib",
        "http",
        "ipaddress",
        "json",
        "os",
        "platform",
        "re",
        "resource",
        "shutil",
        "signal",
        "socket",
        "ssl",
        "stat",
        "subprocess",
        "sys",
        "tarfile",
        "threading",
        "time",
        "unicodedata",
        "urllib",
        "zipfile",
        "pathlib",
    }
    if not imports.issubset(allowed_imports):
        fail("non-stdlib import in acquisition candidate")
    definitions = {node.name for node in tree.body if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
    required_functions = {
        "require_execution_gate",
        "validate_immutable_inputs",
        "collect_official_metadata",
        "claim_root",
        "download_artifacts",
        "inspect_archive",
        "safe_extract",
        "build_python",
        "install_sdk",
        "macho_inventory",
        "verify_no_residue",
        "cleanup_owned_root",
        "publish_record",
        "execute",
        "main",
    }
    if not required_functions.issubset(definitions):
        fail("required acquisition function missing")
    required_literals = (
        "os.O_WRONLY | os.O_CREAT | os.O_EXCL",
        "os.link(temporary, destination, follow_symlinks=False)",
        "os.fsync",
        "start_new_session=True",
        "os.killpg(process.pid, signal.SIGTERM)",
        "os.killpg(process.pid, signal.SIGKILL)",
        "resource.RLIMIT_AS",
        "artifact no-progress deadline",
        "archive hard link forbidden",
        "special archive member forbidden",
        "forbidden descendant command",
        "listener activity",
        "record replacement forbidden",
        "root_preserved_for_inspection",
    )
    for literal in required_literals:
        if literal not in source:
            fail("required source boundary is absent: " + literal)
    forbidden_literals = (
        "urllib.request",
        "requests.",
        "os.system(",
        "shell=True",
        "brew install",
        "brew upgrade",
        "pip install -U",
    )
    for literal in forbidden_literals:
        if literal in source:
            fail("forbidden source boundary present: " + literal)
    main_guards = [
        node
        for node in tree.body
        if isinstance(node, ast.If)
        and isinstance(node.test, ast.Compare)
        and "__name__" in ast.unparse(node.test)
        and "__main__" in ast.unparse(node.test)
    ]
    if len(main_guards) != 1:
        fail("main guard cardinality mismatch")
    return source


def candidate_manifest(locks):
    files = []
    for name in locks["candidate"]["allowed_files_before_execution"]:
        raw = checked_bytes(CANDIDATE_DIR / name)
        files.append({"path": name, "bytes": len(raw), "sha256": sha256_bytes(raw)})
    subject = {"acquisition_id": locks["acquisition_id"], "files": files}
    return "sha256:" + sha256_bytes(canonical_json_bytes(subject)), subject


def exact_namespace():
    actual = tuple(sorted(path.name for path in CANDIDATE_DIR.iterdir()))
    expected = tuple(sorted(FINAL_FILES if RECORD_PATH.exists() else STATIC_FILES))
    require_equal(actual, expected, "candidate namespace inventory mismatch")
    for name in actual:
        checked_bytes(CANDIDATE_DIR / name)


def validate_authority_inputs(locks):
    authority = locks["authority"]
    for path_key, digest_key in (
        ("static_manifest_path", "static_manifest_sha256"),
        ("correction_locks_path", "correction_locks_sha256"),
    ):
        path = REPOSITORY_ROOT / authority[path_key]
        require_equal(sha256_path(path), authority[digest_key], "accepted authority input drift")
    plan = checked_bytes(REPOSITORY_ROOT / authority["plan_path"]).decode("utf-8")
    if authority["plan_token"] not in plan and locks["candidate"]["candidate_reviewed_token"] not in plan:
        fail("current plan is outside the reviewed acquisition route")


def no_side_effect_probe(locks):
    root = Path(locks["paths"]["root"])
    root_before = root.exists() or root.is_symlink()
    record_before = RECORD_PATH.exists() or RECORD_PATH.is_symlink()
    namespace_before = sorted(path.name for path in CANDIDATE_DIR.iterdir())
    describe = subprocess.run(
        [sys.executable, str(ACQUIRE_PATH), "--describe"],
        cwd=REPOSITORY_ROOT,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=15,
        check=False,
        env={"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "PYTHONNOUSERSITE": "1", "PYTHONPATH": "", "LANG": "C", "LC_ALL": "C"},
    )
    if describe.returncode != 0 or describe.stderr or len(describe.stdout) > 65536:
        fail("safe describe mode failed")
    value = json.loads(describe.stdout, object_pairs_hook=reject_duplicate_pairs)
    manifest_digest, _ = candidate_manifest(locks)
    require_equal(value.get("candidate_manifest_sha256"), manifest_digest, "describe manifest mismatch")
    require_equal(value.get("execution_gate"), "closed-until-seven-readers-bind-review-0-0-0", "describe gate mismatch")
    gate = subprocess.run(
        [sys.executable, str(ACQUIRE_PATH), "--check-gate"],
        cwd=REPOSITORY_ROOT,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=15,
        check=False,
        env={"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "PYTHONNOUSERSITE": "1", "PYTHONPATH": "", "LANG": "C", "LC_ALL": "C"},
    )
    if gate.returncode not in (0, 2) or gate.stderr or gate.stdout not in (b"open\n", b"closed\n"):
        fail("execution gate probe mismatch")
    if gate.returncode == 0 and gate.stdout != b"open\n":
        fail("open gate output mismatch")
    if gate.returncode == 2 and gate.stdout != b"closed\n":
        fail("closed gate output mismatch")
    if root_before != (root.exists() or root.is_symlink()):
        fail("safe probes changed acquisition root state")
    if record_before != (RECORD_PATH.exists() or RECORD_PATH.is_symlink()):
        fail("safe probes changed record state")
    if namespace_before != sorted(path.name for path in CANDIDATE_DIR.iterdir()):
        fail("safe probes changed candidate namespace")
    return gate.stdout.decode().strip()


def negative_mutation_checks(locks, source):
    mutations = []
    mutated = copy.deepcopy(locks)
    mutated["artifacts"][0]["sha256"] = "0" * 64
    mutations.append(mutated)
    mutated = copy.deepcopy(locks)
    mutated["resources"]["rss_bytes"] += 1
    mutations.append(mutated)
    mutated = copy.deepcopy(locks)
    mutated["archives"]["python_source"]["allowed_symlinks"]["Python-3.14.7/escape"] = "../../../../escape"
    mutations.append(mutated)
    mutated = copy.deepcopy(locks)
    mutated["authorization"]["runtime"] = "granted"
    mutations.append(mutated)
    mutated = copy.deepcopy(locks)
    mutated["readers"] = mutated["readers"][:-1]
    mutations.append(mutated)
    for index, candidate in enumerate(mutations):
        try:
            validate_locks(candidate)
        except VerificationError:
            continue
        fail("lock negative mutation {} was accepted".format(index))
    source_mutations = (
        source.replace("start_new_session=True", "start_new_session=False"),
        source.replace("os.O_WRONLY | os.O_CREAT | os.O_EXCL", "os.O_WRONLY | os.O_CREAT"),
        source.replace("os.link(temporary, destination, follow_symlinks=False)", "os.rename(temporary, destination)"),
        source.replace("os.killpg(process.pid, signal.SIGKILL)", "pass"),
    )
    for index, mutated_source in enumerate(source_mutations):
        try:
            validate_source((mutated_source + ("" if mutated_source.endswith("\n") else "\n")).encode())
        except VerificationError:
            continue
        fail("source negative mutation {} was accepted".format(index))


def validate_record(locks, manifest_digest):
    if not RECORD_PATH.exists():
        root = Path(locks["paths"]["root"])
        if root.exists() or root.is_symlink():
            fail("preexecution acquisition root exists")
        return "absent-preexecution"
    record = load_json(RECORD_PATH)
    required = {
        "acquisition_id",
        "candidate_manifest",
        "candidate_manifest_sha256",
        "cleanup_complete",
        "disposition",
        "network_ledger",
        "outcome",
        "processes",
        "record_sha256",
        "schema_version",
    }
    if not required.issubset(record):
        fail("record required fields missing")
    require_equal(record["acquisition_id"], locks["acquisition_id"], "record acquisition ID mismatch")
    require_equal(record["candidate_manifest_sha256"], manifest_digest, "record candidate binding mismatch")
    digest_basis = dict(record)
    digest_basis.pop("record_sha256", None)
    expected_digest = "sha256:" + sha256_bytes(canonical_json_bytes(digest_basis))
    require_equal(record["record_sha256"], expected_digest, "record self-digest mismatch")
    if record["outcome"] == "passed":
        require_equal(record["cleanup_complete"], True, "successful record cleanup proof missing")
        require_equal(record["disposition"], "toolchain-only-no-runtime-disposition", "success disposition mismatch")
        root = Path(locks["paths"]["root"])
        if not root.is_dir() or root.is_symlink():
            fail("successful acquisition root missing")
        owner = load_json(root / ".owner.json")
        require_equal(owner.get("acquisition_id"), locks["acquisition_id"], "root ownership marker mismatch")
        for subpath in EXPECTED_SUBPATHS:
            path = root / subpath
            if not path.is_dir() or path.is_symlink():
                fail("successful acquisition subpath missing")
        for path in root.rglob("*"):
            if path.name.endswith(".partial"):
                fail("successful acquisition has partial file")
        if not record.get("installed_tree") or not record.get("macho_inventory") or not record.get("installed_metadata"):
            fail("successful record verification evidence incomplete")
    elif record["outcome"] == "failed":
        require_equal(record["disposition"], "t2-t3-unknown-no-retry", "failure disposition mismatch")
        if not isinstance(record.get("failure_code"), str):
            fail("failure code missing")
        root = Path(locks["paths"]["root"])
        if record["cleanup_complete"] is True and (root.exists() or root.is_symlink()):
            fail("failed acquisition cleanup proof conflicts with root")
        if record["cleanup_complete"] is False and record.get("root_preserved_for_inspection") is not True:
            fail("ambiguous failure root state not preserved")
    else:
        fail("record outcome outside closed set")
    temporary = RECORD_PATH.with_name(".{}.tmp.{}".format(RECORD_PATH.name, os.getpid()))
    if temporary.exists() or any(CANDIDATE_DIR.glob(".ACQUISITION_RECORD.json.tmp.*")):
        fail("record publication temporary remains")
    return record["outcome"]


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    arguments = parser.parse_args(argv)
    exact_namespace()
    locks = load_json(LOCKS_PATH)
    if checked_bytes(LOCKS_PATH) != canonical_json_bytes(locks):
        fail("LOCKS.json is not canonical sorted JSON")
    validate_locks(locks)
    validate_authority_inputs(locks)
    source = validate_source(checked_bytes(ACQUIRE_PATH))
    compile(checked_bytes(VERIFY_PATH).decode("utf-8"), str(VERIFY_PATH), "exec")
    manifest_digest, manifest = candidate_manifest(locks)
    gate_state = no_side_effect_probe(locks)
    negative_mutation_checks(locks, source)
    record_state = validate_record(locks, manifest_digest)
    result = {
        "candidate_files": len(STATIC_FILES),
        "candidate_manifest": manifest,
        "candidate_manifest_sha256": manifest_digest,
        "execution_gate": gate_state,
        "record_state": record_state,
        "status": "passed",
    }
    if arguments.json:
        sys.stdout.buffer.write(canonical_json_bytes(result))
    else:
        print("acquisition candidate verification: passed")
        print("candidate manifest: " + manifest_digest)
        print("execution gate: " + gate_state)
        print("record state: " + record_state)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, VerificationError) as error:
        print("acquisition candidate verification: failed: {}".format(error), file=sys.stderr)
        raise SystemExit(1)
