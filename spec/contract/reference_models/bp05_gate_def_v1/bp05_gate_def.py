#!/usr/bin/env python3
"""CT425 bp05 gate-definitions/execution/independence limited C3 reference model."""
import hashlib
import json

VERDICTS = ("passed", "failed", "unresolved")
BRANCHES = (
    "contract_revision",
    "application_dependency_lock_revision",
    "application_baseline_revision",
    "platform_integration_revision",
    "extension_qualification_subject_revision",
    "kernel_baseline_revision",
    "module_package_revision",
    "deployment_revision",
    "evaluation_subject_revision",
)


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class GateDefinition:
    """Reference model only: no real source/current, storage, fencing or runtime.

    catalog_gate is an opaque fixture token: the closed 13-Gate catalog is not encoded.
    """

    def __init__(self):
        pass

    def definition(self, catalog_gate, subject_branch, dependencies):
        if not catalog_gate or subject_branch not in BRANCHES or not dependencies:
            raise Rejection("absent-dimension")
        if catalog_gate in dependencies:
            raise Rejection("self-dependency")
        return digest(["definition", catalog_gate, subject_branch, sorted(dependencies)])

    def execution(self, gate, verdicts, aggregate_used):
        if not gate or verdicts is None or not isinstance(aggregate_used, bool):
            raise Rejection("absent-dimension")
        if not verdicts:
            raise Rejection("no-verdicts")
        if aggregate_used:
            raise Rejection("aggregate-cannot-override")
        for branch, verdict in verdicts.items():
            if branch not in BRANCHES or verdict not in VERDICTS:
                raise Rejection("bad-verdict")
        return digest(["execution", gate, sorted(verdicts.items())])

    def independence(self, branch_a, branch_b, bindings):
        if branch_a not in BRANCHES or branch_b not in BRANCHES or branch_a == branch_b:
            raise Rejection("absent-dimension")
        if not isinstance(bindings, dict):
            raise Rejection("absent-dimension")
        required = ("source", "build", "state_model", "transport", "adapter_mapping", "failure")
        if any(not bindings.get(k) for k in required):
            raise Rejection("independence-binding-missing")
        return digest(["independence", branch_a, branch_b, sorted(bindings.items())])
