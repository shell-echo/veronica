#!/usr/bin/env python3
"""Offline verifier for the TF00 T2/T3 static candidate manifest."""

import argparse
import ast
import hashlib
import json
import re
import stat
import sys
from pathlib import Path


PACKAGE_FILES = (
    "README.md",
    "CANDIDATE_MANIFEST.json",
    "MIGRATION_FIXTURE.json",
    "reference_boundary.py",
    "verify_static_candidate.py",
    "tests/test_static_candidate.py",
)
HASHED_FILES = tuple(path for path in PACKAGE_FILES if path != "CANDIDATE_MANIFEST.json")
DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
EXPECTED_FAMILIES = ("temporal-server", "python-state-machine-reference")
EXPECTED_VERSIONS = {
    "server": "1.32.0",
    "cli": "1.9.1",
    "python_sdk": "1.33.0",
}
EXPECTED_ARTIFACT_DIGESTS = {
    "server": "sha256:f95748376241f5941327fa4c4e8e76641e8c4a9acabf77de9c86eb3d8238f4d7",
    "cli": "sha256:41e0425378fcb4fb5766340b97435e20fe47bbff2d7bf644ec2d51f7662b7c56",
    "python_sdk": "sha256:a46970c35acf77dfe142ee2aa3504462a3ff7aa12abdada57e7e8e2488930cbc",
}
EXPECTED_COMPONENT_LOCKS = {
    "server": {
        "version": "1.32.0",
        "tag": "v1.32.0",
        "tag_commit": "d94e34a1ebba5410a2e7d07119a76896909591aa",
        "published_at": "2026-09-11T16:10:29Z",
        "release_url": "https://github.com/temporalio/temporal/releases/tag/v1.32.0",
        "artifact": {
            "name": "temporal_1.32.0_darwin_arm64.tar.gz",
            "bytes": 96287042,
            "sha256": EXPECTED_ARTIFACT_DIGESTS["server"],
            "url": "https://github.com/temporalio/temporal/releases/download/v1.32.0/temporal_1.32.0_darwin_arm64.tar.gz",
            "role": "provenance-comparison-not-selected",
        },
        "checksums": {
            "bytes": 606,
            "sha256": "sha256:6ebfe6b2fe39afa83f63dded84603ce7c4113db26564815c599173074b8ba6e9",
            "url": "https://github.com/temporalio/temporal/releases/download/v1.32.0/checksums.txt",
        },
        "license": "MIT",
        "license_sha256": "sha256:6aab9afd99ceb1dcaf6a0d91386b46baef9bce17ae4006044e0f231e31430b69",
        "security_scope": "public-github-repository-advisory-endpoint-only-not-complete-vulnerability-clearance",
        "public_github_advisories_observed": [],
    },
    "cli": {
        "version": "1.9.1",
        "tag": "v1.9.1",
        "tag_commit": "1de87a9f26991bf4f5c0a5ff96f2cea8d7a3cbde",
        "published_at": "2026-09-14T21:33:35Z",
        "release_url": "https://github.com/temporalio/cli/releases/tag/v1.9.1",
        "embedded_server_version": "1.32.0",
        "embedded_api_version": "1.63.5",
        "embedded_go_sdk_version": "1.47.0",
        "build_go_version": "1.26.8",
        "artifact": {
            "name": "temporal_cli_1.9.1_darwin_arm64.tar.gz",
            "bytes": 43195714,
            "sha256": EXPECTED_ARTIFACT_DIGESTS["cli"],
            "url": "https://github.com/temporalio/cli/releases/download/v1.9.1/temporal_cli_1.9.1_darwin_arm64.tar.gz",
            "role": "selected-future-executable",
        },
        "checksums": {
            "bytes": 836,
            "sha256": "sha256:cc22cb0df0a9bab358500dce212616e8622b0649df68317d9858867d7dc69bd2",
            "url": "https://github.com/temporalio/cli/releases/download/v1.9.1/checksums.txt",
        },
        "license": "MIT",
        "license_sha256": "sha256:692992f9a78f825b332d03f9b98aeb6cd5823ae884572af02e79f17327aa0612",
        "security_scope": "public-github-repository-advisory-endpoint-only-not-complete-vulnerability-clearance",
        "public_github_advisories_observed": [],
    },
    "python_sdk": {
        "package": "temporalio",
        "version": "1.33.0",
        "tag": "1.33.0",
        "tag_commit": "ab52fdde33ee8ed193402625bfdba25d240a762d",
        "published_at": "2026-09-15T00:52:53.980715Z",
        "release_url": "https://pypi.org/project/temporalio/1.33.0/",
        "requires_python": ">=3.10",
        "artifact": {
            "name": "temporalio-1.33.0-cp310-abi3-macosx_11_0_arm64.whl",
            "bytes": 13572589,
            "sha256": EXPECTED_ARTIFACT_DIGESTS["python_sdk"],
            "url": "https://files.pythonhosted.org/packages/dd/89/91e8ed945b6e35f948e4cb01335bd8db0aa973f94d5ed86ead3c0f1fa6c2/temporalio-1.33.0-cp310-abi3-macosx_11_0_arm64.whl",
        },
        "source_distribution": {
            "name": "temporalio-1.33.0.tar.gz",
            "bytes": 3065348,
            "sha256": "sha256:a1e506bcad08c995df7ec083bfd953f3c85bd1e2f6accbbb7562ef39386b3afb",
        },
        "license": "MIT",
        "license_sha256": "sha256:d7706f28d144dabf07e4946553a4d117d1dab5cda6bf34a602959b4a2fa86b38",
        "security_scope": "public-github-repository-advisory-endpoint-only-not-complete-vulnerability-clearance",
        "public_github_advisories_observed": [],
    },
}
EXPECTED_ARGV = (
    "temporal", "server", "start-dev", "--ip", "127.0.0.1",
    "--port", "7233", "--http-port", "7243", "--metrics-port", "9090",
    "--headless", "--db-filename",
    "/tmp/veronica-tf00-t2-t3-v1/tf00-t2-t3-runtime-v1/temporal.sqlite",
    "--namespace", "veronica-tf00-t2t3-v1",
)
EXPECTED_LISTENERS = (
    ("127.0.0.1", 7233, "grpc-frontend"),
    ("127.0.0.1", 7243, "http-frontend"),
    ("127.0.0.1", 9090, "metrics"),
)
EXPECTED_SCHEMA_LOCK = {
    "execution_version": "0.11",
    "visibility_version": "0.1",
    "execution_schema_sha256": "sha256:f727af79ce05d2456dc0ee24a3aa7080b30cf8986ef6324f01b09d028602875f",
    "visibility_schema_sha256": "sha256:d0044d38916c173388dd6c7d62032a788970c5be819f69ea4e1aea9ad97a101f",
    "setup_source_sha256": "sha256:04521b8daea98c1d43d587ee4f18e43c054753c7fd239aaa16ba1730f3bda111",
    "version_source_sha256": "sha256:19531c9d4fd6e880f4c8a51d6fef8af30ba5744f421220cb9f58e4722b95d2da",
    "latest_execution_migration": {
        "source": "0.10",
        "target": "0.11",
        "manifest_sha256": "sha256:9a61d9268df79f02acabf607cb326b1171efa78c069d1698f45faec17355edb9",
    },
    "selected_database_transition": {
        "source": "absent-file",
        "target_execution": "0.11",
        "target_visibility": "0.1",
    },
}
EXPECTED_DATABASE_PATH = "/tmp/veronica-tf00-t2-t3-v1/tf00-t2-t3-runtime-v1/temporal.sqlite"
EXPECTED_TOPOLOGY = {
    "platform": "darwin-arm64",
    "command_argv": list(EXPECTED_ARGV),
    "listeners": [
        {"host": host, "port": port, "purpose": purpose}
        for host, port, purpose in EXPECTED_LISTENERS
    ],
    "namespace": "veronica-tf00-t2t3-v1",
    "implicit_namespace": "default-unused",
    "task_queues": {
        "T2": "veronica-tf00-t2-v1",
        "T3": "veronica-tf00-t3-v1",
    },
    "persistence": {
        "engine": "sqlite",
        "mode": "new-file-per-invocation",
        "database_path": EXPECTED_DATABASE_PATH,
        "schema_setup": "only-when-file-absent",
        "schema_upgrade": "unsupported-delete-and-recreate",
        "history_shards": 1,
        "schema_lock": EXPECTED_SCHEMA_LOCK,
    },
    "resource_envelope": {
        "logical_cpu": 2,
        "memory_gib": 4,
        "scratch_gib": 4,
        "child_processes": 6,
        "containers": 0,
        "vms": 0,
        "listener_count": 3,
        "aggregate_minutes": 90,
        "credential_values_read": False,
        "public_network_access_during_runtime": False,
    },
}
EXPECTED_MIGRATION_SHA256 = "sha256:56f228ca07dc1e92b455cecaec0000b4803f190a24db4343b674e222c7e50dfc"
EXPECTED_MIGRATION_BOUNDARY = {
    "included": "worker-workflow-version-change-on-locked-server-with-exportable-veronica-watermark",
    "fixture_path": "feasibility/tf00/t2_t3_durable_runtime_v1/MIGRATION_FIXTURE.json",
    "fixture_sha256": EXPECTED_MIGRATION_SHA256,
    "source_identity": "t2-worker-workflow-v1",
    "target_identity": "t2-worker-workflow-v2",
    "excluded": [
        "sqlite-file-schema-upgrade",
        "server-minor-version-upgrade",
        "production-persistence-migration",
    ],
    "reason": "file-backed-sqlite-upgrade-unsupported-and-cli-only-initializes-absent-file",
}
EXPECTED_EXIT_COST = {
    "portable_inputs": [
        "veronica-lifecycle-revision",
        "lease-generation-fencing",
        "cancellation-revision",
        "delivery-and-usage-revisions",
        "exportable-platform-watermark",
    ],
    "nonportable_observations": [
        "workflow-history",
        "temporal-run-id",
        "timer-state",
        "task-queue-state",
        "runtime-metrics",
    ],
    "cleanup": "stop-worker-stop-server-hash-observations-remove-private-scratch-prove-listeners-and-processes-absent",
}
EXPECTED_MIGRATION_FIXTURE = {
    "schema": "veronica-tf00-t2-worker-workflow-migration-boundary-v1",
    "fixture_id": "t2-worker-workflow-version-migration",
    "kind": "worker-workflow-version-change",
    "server_lock": {
        "server_version": "1.32.0",
        "cli_version": "1.9.1",
        "execution_schema_version": "0.11",
        "visibility_schema_version": "0.1",
        "database_identity": "new-file-single-invocation",
    },
    "source": {
        "identity": "t2-worker-workflow-v1",
        "workflow_type": "veronica-tf00-t2-lifecycle-v1",
        "checkpoint_schema": "veronica-tf00-t2-checkpoint-v1",
        "task_queue": "veronica-tf00-t2-v1",
        "implementation_state": "future-runtime-implementation-not-authored",
    },
    "target": {
        "identity": "t2-worker-workflow-v2",
        "workflow_type": "veronica-tf00-t2-lifecycle-v1",
        "checkpoint_schema": "veronica-tf00-t2-checkpoint-v2",
        "accepts_checkpoint_schemas": [
            "veronica-tf00-t2-checkpoint-v1",
            "veronica-tf00-t2-checkpoint-v2",
        ],
        "task_queue": "veronica-tf00-t2-v1",
        "implementation_state": "future-runtime-implementation-not-authored",
    },
    "transition": {
        "start": "source-worker-processes-through-checkpoint-v1",
        "handoff": "source-worker-stops-after-veronica-watermark-export",
        "resume": "target-worker-replays-and-resumes-from-veronica-authorized-input",
        "success": "target-worker-observation-matches-authoritative-revision-generation-fencing-and-watermark",
    },
    "authority_inputs": [
        "lifecycle_revision", "lease_id", "generation", "fencing_token",
        "cancellation_revision", "completion_revision", "platform_watermark",
    ],
    "observation_only": [
        "workflow-history", "workflow-id", "run-id", "history-event-id",
        "timer-state", "worker-build-identity",
    ],
    "excluded_claims": [
        "sqlite-schema-migration", "server-version-migration",
        "production-persistence-migration", "workflow-history-as-authority",
    ],
}
EXPECTED_AUTHORITY = {
    "blueprint_revision": "veronica-blueprint-kernel-v1-revision-0024",
    "blueprint_reliability_digest": "sha256:385261cd70ade908578b2ba0d4a58cb8a3b4ca2b9f0d663d8a20a1b948879c25",
    "acceptance_record_digest": "sha256:ab132fb5b578214885ebcfa7f58caa8e2730bdaa47620f9bfeb4bb88d92276fd",
    "plan_id": "tf00-t2-t3-combined-durable-runtime-route",
    "f1_candidate_matrix_digest": "sha256:fb6a0dc3730a94be899fdcc69533a46ee166a66b45be9c652d58c9cf334358f4",
    "f1_reducer_digest": "sha256:94835c5ddc79220cf2b0075ae285224297e84e812ce5022efcf4519df25f9323",
}
EXPECTED_REFERENCE_SHA256 = "sha256:b347917748a09c73f3befb8d6b8621b2f242a902896e0e80cd170f3fc01c1ac6"
EXPECTED_REFERENCE = {
    "family_id": "python-state-machine-reference",
    "candidate_id": "python-state-machine-reference-t2-t3-v1",
    "source_path": "feasibility/tf00/t2_t3_durable_runtime_v1/reference_boundary.py",
    "source_sha256": EXPECTED_REFERENCE_SHA256,
    "executable": False,
    "implementation_state": "comparison-boundary-only-no-fixture-runner",
    "runtime": "python-3.9.6-standard-library-observed",
    "mature_pass_eligible": False,
}
EXPECTED_HOST = {
    "os": "macOS-26.6.2",
    "architecture": "arm64",
    "active_python": "3.9.6",
    "sdk_python_requirement_satisfied": False,
}
EXPECTED_BLOCKERS = (
    "task-local-python-at-least-3.10-not-locked",
    "artifacts-not-acquired",
    "sdk-not-installed",
    "runtime-not-authorized",
    "fixture-runner-not-authored",
    "independent-runtime-review-not-started",
)
EXPECTED_AUTHORIZATION = {
    "official_source_research": "consumed",
    "static_candidate_write": "consumed",
    "artifact_acquisition": "not-granted",
    "install": "not-granted",
    "runtime": "not-granted",
    "network_during_runtime": "not-granted",
    "credential": "not-granted",
    "result_publication": "not-granted",
    "bp05": "not-granted",
    "commit": "not-granted",
}
EXPECTED_OFFICIAL_SOURCES = (
    ("sha256:944dc43a04e3f7da2133cfd291bb598f09af5bc550ff2beab90711c1b1cd592f", "https://raw.githubusercontent.com/temporalio/cli/v1.9.1/internal/temporalcli/commands.gen.go"),
    ("sha256:ce30bd73dd025fb98c94aabfa339d66763e332a34400c94989a1d05fb083060c", "https://raw.githubusercontent.com/temporalio/cli/v1.9.1/internal/temporalcli/commands.server.go"),
    ("sha256:d14ca353fdc658911e4b19546f5d89cb580c6b3fa1a1aea4c5a4f17483fc6006", "https://raw.githubusercontent.com/temporalio/cli/v1.9.1/internal/devserver/server.go"),
    ("sha256:3b58c15460884fd7a360db285a7c78677b7d8ccac779d197343a8f2839988613", "https://raw.githubusercontent.com/temporalio/cli/v1.9.1/go.mod"),
    ("sha256:eddcec7c27dcb3a1f63226e4a51b43adde6e3f7c7cea62d70d4ed2a127651ad5", "https://raw.githubusercontent.com/temporalio/sdk-python/1.33.0/pyproject.toml"),
    ("sha256:6aab9afd99ceb1dcaf6a0d91386b46baef9bce17ae4006044e0f231e31430b69", "https://raw.githubusercontent.com/temporalio/temporal/v1.32.0/LICENSE"),
    ("sha256:692992f9a78f825b332d03f9b98aeb6cd5823ae884572af02e79f17327aa0612", "https://raw.githubusercontent.com/temporalio/cli/v1.9.1/LICENSE"),
    ("sha256:d7706f28d144dabf07e4946553a4d117d1dab5cda6bf34a602959b4a2fa86b38", "https://raw.githubusercontent.com/temporalio/sdk-python/1.33.0/LICENSE"),
    ("sha256:2ba33ca0557f1bb5b7ba88d67f9d0093c7185a36ec51fe2b7bd9372d3e001d6d", "https://api.github.com/repos/temporalio/temporal/security-advisories"),
    ("sha256:2ba33ca0557f1bb5b7ba88d67f9d0093c7185a36ec51fe2b7bd9372d3e001d6d", "https://api.github.com/repos/temporalio/cli/security-advisories"),
    ("sha256:2ba33ca0557f1bb5b7ba88d67f9d0093c7185a36ec51fe2b7bd9372d3e001d6d", "https://api.github.com/repos/temporalio/sdk-python/security-advisories"),
    ("sha256:19531c9d4fd6e880f4c8a51d6fef8af30ba5744f421220cb9f58e4722b95d2da", "https://raw.githubusercontent.com/temporalio/temporal/v1.32.0/schema/sqlite/version.go"),
    ("sha256:04521b8daea98c1d43d587ee4f18e43c054753c7fd239aaa16ba1730f3bda111", "https://raw.githubusercontent.com/temporalio/temporal/v1.32.0/schema/sqlite/setup.go"),
    ("sha256:f727af79ce05d2456dc0ee24a3aa7080b30cf8986ef6324f01b09d028602875f", "https://raw.githubusercontent.com/temporalio/temporal/v1.32.0/schema/sqlite/v3/temporal/schema.sql"),
    ("sha256:d0044d38916c173388dd6c7d62032a788970c5be819f69ea4e1aea9ad97a101f", "https://raw.githubusercontent.com/temporalio/temporal/v1.32.0/schema/sqlite/v3/visibility/schema.sql"),
    ("sha256:9a61d9268df79f02acabf607cb326b1171efa78c069d1698f45faec17355edb9", "https://raw.githubusercontent.com/temporalio/temporal/v1.32.0/schema/sqlite/v3/temporal/versioned/v0.11/manifest.json"),
    ("sha256:5d48f835b1a2e7696e266616b1cc00e59cdf16fcac505dc76add8d2163ae64e8", "https://raw.githubusercontent.com/temporalio/documentation/f82283a598e0afc2a757a27bbd53098026b2da5c/docs/cli/command-reference/server.mdx"),
    ("sha256:73cef077893496679f6db73ec77309e215e64e16d846dfcb51c2d36d16fad1f3", "https://raw.githubusercontent.com/temporalio/documentation/f82283a598e0afc2a757a27bbd53098026b2da5c/docs/develop/run-a-development-server.mdx"),
    ("sha256:36d5d5645fb826c5b757cede0f6591ab1f2da60b43913d6264a4d00953a94569", "https://raw.githubusercontent.com/temporalio/documentation/f82283a598e0afc2a757a27bbd53098026b2da5c/docs/production-deployment/self-hosted-guide/embedded-server.mdx"),
    ("sha256:68a2a8ce0dbc33d173b40e5bc7b06f42ac7b6c56d398275033eecc04fcaf7bb6", "https://raw.githubusercontent.com/temporalio/documentation/f82283a598e0afc2a757a27bbd53098026b2da5c/docs/production-deployment/self-hosted-guide/upgrade-server.mdx"),
    ("sha256:b1108ffd4fe094b091f6e3ef6e982c3b0ca9126335b2f6568f4d096b0354ca0b", "https://raw.githubusercontent.com/temporalio/documentation/f82283a598e0afc2a757a27bbd53098026b2da5c/docs/production-deployment/self-hosted-guide/visibility/sqlite.mdx"),
)
EXPECTED_OBSERVATION_ONLY = (
    "temporal_workflow_id", "temporal_run_id", "temporal_history_event_id",
    "temporal_timer_state", "temporal_task_queue_state",
    "temporal_callback_state", "temporal_metric",
)
EXPECTED_COMPARISON = {
    "runs_per_candidate_per_hypothesis": 3,
    "shared_runtime_candidate": True,
    "separate_run_identity_required": True,
    "separate_observation_required": True,
    "separate_reducer_required": True,
    "f1_pass_rule": "temporal-server-pass-plus-reference-boundary-ok",
    "reference_can_satisfy_mature_pass": False,
}
SECRET_PATTERNS = (
    re.compile(rb"BEGIN [A-Z ]*PRIVATE KEY"),
    re.compile(rb"AKIA[0-9A-Z]{16}"),
    re.compile(rb"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(rb"sk-[A-Za-z0-9]{20,}"),
)


class VerificationError(ValueError):
    pass


def fail(message):
    raise VerificationError("T2/T3 static candidate verification failed: " + message)


def sha256(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def strict_json(data):
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        fail("manifest is not UTF-8: %s" % error)

    def pairs_hook(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                fail("duplicate JSON key: %s" % key)
            result[key] = value
        return result

    try:
        value = json.loads(text, object_pairs_hook=pairs_hook)
    except json.JSONDecodeError as error:
        fail("manifest JSON invalid: %s" % error.msg)
    if not isinstance(value, dict):
        fail("manifest must be an object")
    return value


def checked_file(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or path.is_symlink():
        fail("non-regular package path: %s" % path)
    data = path.read_bytes()
    if not data or not data.endswith(b"\n") or b"\r" in data or b"\x00" in data:
        fail("invalid text bytes: %s" % path)
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        fail("non-UTF-8 package path: %s" % path)
    for pattern in SECRET_PATTERNS:
        if pattern.search(data):
            fail("secret-like bytes: %s" % path)
    return data


def load_reference(data):
    if sha256(data) != EXPECTED_REFERENCE_SHA256:
        fail("reference source is not the reviewed exact source")
    try:
        tree = ast.parse(data.decode("utf-8"), filename="reference_boundary.py")
    except (UnicodeDecodeError, SyntaxError) as error:
        fail("reference source cannot be parsed: %s" % error)
    constants = {}
    projection_count = 0
    for node in tree.body:
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Str):
            continue
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if not name.isupper():
                fail("reference has non-constant top-level assignment")
            try:
                constants[name] = ast.literal_eval(node.value)
            except (ValueError, TypeError):
                fail("reference constant is not literal: %s" % name)
            continue
        if isinstance(node, ast.FunctionDef) and node.name == "projection":
            projection_count += 1
            continue
        fail("reference has unsupported top-level syntax: %s" % type(node).__name__)
    required = {
        "SCHEMA", "BOUNDARY_ID", "FAMILY_ID", "EXECUTABLE", "T2_FIXTURES",
        "T3_FIXTURES", "T2_AUTHORITY_FIELDS", "T3_AUTHORITY_FIELDS",
        "OBSERVATION_ONLY_FIELDS", "T2_VETO_CODES", "T3_VETO_CODES",
    }
    if set(constants) != required or projection_count != 1:
        fail("reference exact constant/function inventory drift")
    return {
        "boundary_id": constants["BOUNDARY_ID"],
        "executable": constants["EXECUTABLE"],
        "family_id": constants["FAMILY_ID"],
        "observation_only_fields": list(constants["OBSERVATION_ONLY_FIELDS"]),
        "schema": constants["SCHEMA"],
        "t2": {
            "authority_fields": list(constants["T2_AUTHORITY_FIELDS"]),
            "fixtures": list(constants["T2_FIXTURES"]),
            "veto_codes": list(constants["T2_VETO_CODES"]),
        },
        "t3": {
            "authority_fields": list(constants["T3_AUTHORITY_FIELDS"]),
            "fixtures": list(constants["T3_FIXTURES"]),
            "veto_codes": list(constants["T3_VETO_CODES"]),
        },
    }


def verify_projection(package, upstream):
    if set(package) != set(PACKAGE_FILES):
        fail("package inventory mismatch")
    for relative in PACKAGE_FILES:
        data = package[relative]
        if not isinstance(data, bytes):
            fail("package projection must contain bytes: %s" % relative)
    manifest = strict_json(package["CANDIDATE_MANIFEST.json"])
    if manifest.get("schema") != "veronica-tf00-t2-t3-static-candidate-v1":
        fail("schema drift")
    if manifest.get("manifest_id") != "tf00-t2-t3-durable-runtime-static-candidate-v1":
        fail("manifest identity drift")
    if manifest.get("state") != "preexecution-blocked":
        fail("candidate state drift")
    if manifest.get("observed_at") != "2026-09-20":
        fail("observation date drift")
    if tuple(manifest.get("candidate_families", ())) != EXPECTED_FAMILIES:
        fail("candidate family drift")
    if set(manifest.get("content_digests", {})) != set(HASHED_FILES):
        fail("content digest inventory mismatch")
    for relative in HASHED_FILES:
        if manifest["content_digests"][relative] != sha256(package[relative]):
            fail("content digest mismatch: %s" % relative)

    authority = manifest.get("authority", {})
    if authority != EXPECTED_AUTHORITY:
        fail("authority lock drift")
    expected_upstream = {
        "feasibility/tf00/CANDIDATES.md": authority.get("f1_candidate_matrix_digest"),
        "feasibility/tf00/runner.py": authority.get("f1_reducer_digest"),
        "spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md": authority.get("blueprint_reliability_digest"),
        "spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/ACCEPTANCE_RECORD": authority.get("acceptance_record_digest"),
    }
    if set(upstream) != set(expected_upstream):
        fail("upstream projection inventory mismatch")
    for relative, expected in expected_upstream.items():
        if not DIGEST.fullmatch(expected or "") or sha256(upstream[relative]) != expected:
            fail("upstream digest mismatch: %s" % relative)

    mature = manifest.get("mature_candidate", {})
    if mature.get("family_id") != "temporal-server":
        fail("mature family drift")
    if mature.get("candidate_id") != "temporal-server-1.32.0-via-cli-1.9.1-sqlite-v1":
        fail("mature candidate identity drift")
    if mature.get("selected_executable") != "temporal-cli-darwin-arm64-1.9.1":
        fail("selected executable drift")
    for component, version in EXPECTED_VERSIONS.items():
        if mature.get(component) != EXPECTED_COMPONENT_LOCKS[component]:
            fail("exact component lock drift: %s" % component)
    if mature["cli"].get("embedded_server_version") != mature["server"].get("version"):
        fail("CLI/server compatibility lock drift")
    if mature["python_sdk"].get("requires_python") != ">=3.10":
        fail("SDK Python requirement drift")

    topology = mature.get("topology", {})
    if topology != EXPECTED_TOPOLOGY:
        fail("exact topology or resource envelope drift")
    listeners = tuple(
        (item.get("host"), item.get("port"), item.get("purpose"))
        for item in topology.get("listeners", ())
    )
    if listeners != EXPECTED_LISTENERS:
        fail("listener set drift")
    argv = topology.get("command_argv", [])
    if tuple(argv) != EXPECTED_ARGV:
        fail("bounded command argv drift")
    persistence = topology.get("persistence", {})
    if persistence.get("mode") != "new-file-per-invocation":
        fail("persistence mode drift")
    if persistence.get("schema_upgrade") != "unsupported-delete-and-recreate":
        fail("SQLite upgrade boundary drift")
    if persistence.get("engine") != "sqlite" or persistence.get("schema_setup") != "only-when-file-absent":
        fail("SQLite persistence identity drift")
    if persistence.get("database_path") != EXPECTED_ARGV[13]:
        fail("database path drift")
    if persistence.get("schema_lock") != EXPECTED_SCHEMA_LOCK:
        fail("schema lock drift")
    resources = topology.get("resource_envelope", {})
    if resources.get("credential_values_read") is not False:
        fail("credential boundary drift")
    if resources.get("public_network_access_during_runtime") is not False:
        fail("runtime network boundary drift")
    if resources.get("containers") != 0 or resources.get("vms") != 0:
        fail("container or VM boundary drift")

    reference = manifest.get("reference_candidate", {})
    if reference != EXPECTED_REFERENCE:
        fail("exact reference candidate lock drift")
    reference_projection = load_reference(package["reference_boundary.py"])
    if reference.get("family_id") != reference_projection.get("family_id"):
        fail("reference family drift")
    if reference.get("candidate_id") != reference_projection.get("boundary_id"):
        fail("reference identity drift")
    if reference.get("source_sha256") != sha256(package["reference_boundary.py"]):
        fail("reference source digest drift")
    if reference.get("executable") is not False or reference_projection.get("executable") is not False:
        fail("reference must remain non-runnable")
    if reference.get("mature_pass_eligible") is not False:
        fail("reference pass eligibility drift")
    if tuple(reference_projection.get("observation_only_fields", ())) != EXPECTED_OBSERVATION_ONLY:
        fail("reference observation-only boundary drift")

    migration = strict_json(package["MIGRATION_FIXTURE.json"])
    migration_boundary = mature.get("migration_boundary", {})
    if migration != EXPECTED_MIGRATION_FIXTURE:
        fail("exact migration fixture drift")
    if migration_boundary != EXPECTED_MIGRATION_BOUNDARY:
        fail("exact migration boundary drift")
    if mature.get("exit_cost") != EXPECTED_EXIT_COST:
        fail("exit or cleanup boundary drift")
    if migration_boundary.get("fixture_sha256") != sha256(package["MIGRATION_FIXTURE.json"]):
        fail("migration fixture digest drift")
    if migration_boundary.get("source_identity") != migration["source"]["identity"]:
        fail("migration source binding drift")
    if migration_boundary.get("target_identity") != migration["target"]["identity"]:
        fail("migration target binding drift")
    if migration.get("authority_inputs") != reference_projection["t2"]["authority_fields"]:
        fail("migration authority input drift")
    if "workflow-history-as-authority" not in migration.get("excluded_claims", ()):
        fail("migration authority exclusion absent")

    hypotheses = manifest.get("hypotheses", {})
    expected_hypotheses = {
        "T2": {
            "fixtures": reference_projection["t2"]["fixtures"],
            "candidate_run_ids": {
                "temporal-server": ["t2-temporal-00", "t2-temporal-01", "t2-temporal-02"],
                "python-state-machine-reference": ["t2-reference-00", "t2-reference-01", "t2-reference-02"],
            },
            "observation_schema": "veronica-tf00-t2-observation-v1",
            "reducer_record": "veronica-tf00-t2-reduction-v1",
            "authority_fields": reference_projection["t2"]["authority_fields"],
            "veto_codes": reference_projection["t2"]["veto_codes"],
        },
        "T3": {
            "fixtures": reference_projection["t3"]["fixtures"],
            "candidate_run_ids": {
                "temporal-server": ["t3-temporal-00", "t3-temporal-01", "t3-temporal-02"],
                "python-state-machine-reference": ["t3-reference-00", "t3-reference-01", "t3-reference-02"],
            },
            "observation_schema": "veronica-tf00-t3-observation-v1",
            "reducer_record": "veronica-tf00-t3-reduction-v1",
            "authority_fields": reference_projection["t3"]["authority_fields"],
            "veto_codes": reference_projection["t3"]["veto_codes"],
        },
    }
    if hypotheses != expected_hypotheses:
        fail("exact T2/T3 evidence identity drift")

    comparison = manifest.get("comparison", {})
    if comparison != EXPECTED_COMPARISON:
        fail("comparison or separation rule drift")
    host = manifest.get("host_observation", {})
    if host != EXPECTED_HOST:
        fail("host compatibility finding drift")
    blockers = tuple(manifest.get("preexecution_blockers", ()))
    if blockers != EXPECTED_BLOCKERS:
        fail("preexecution blocker set drift")

    authorization = manifest.get("authorization", {})
    if authorization != EXPECTED_AUTHORIZATION:
        fail("authorization state drift")
    if manifest.get("runtime_outputs") != []:
        fail("runtime output present")
    official_sources = tuple(
        (source.get("sha256"), source.get("url"))
        for source in manifest.get("official_sources", ())
        if isinstance(source, dict)
    )
    if official_sources != EXPECTED_OFFICIAL_SOURCES:
        fail("official source inventory drift")
    return {
        "candidate_state": manifest["state"],
        "families": list(EXPECTED_FAMILIES),
        "network_performed": False,
        "runtime_outputs": 0,
        "schema": "veronica-tf00-t2-t3-static-verification-v1",
        "state": "passed",
    }


def filesystem_projection(root):
    package_root = root / "feasibility/tf00/t2_t3_durable_runtime_v1"
    if package_root.is_symlink() or not package_root.is_dir():
        fail("package root absent or unsafe")
    actual = set()
    for path in package_root.rglob("*"):
        if path.is_file() or path.is_symlink():
            actual.add(str(path.relative_to(package_root)))
    if actual != set(PACKAGE_FILES):
        fail("filesystem inventory mismatch")
    package = {relative: checked_file(package_root / relative) for relative in PACKAGE_FILES}
    upstream_paths = (
        "feasibility/tf00/CANDIDATES.md",
        "feasibility/tf00/runner.py",
        "spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md",
        "spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/ACCEPTANCE_RECORD",
    )
    upstream = {relative: checked_file(root / relative) for relative in upstream_paths}
    return package, upstream


def verify(root):
    package, upstream = filesystem_projection(root)
    return verify_projection(package, upstream)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    args = parser.parse_args(argv)
    result = verify(Path(args.root).resolve())
    print(json.dumps(result, ensure_ascii=True, separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
