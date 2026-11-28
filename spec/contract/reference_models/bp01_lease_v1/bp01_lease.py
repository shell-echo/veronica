#!/usr/bin/env python3
"""CT403 bp01 lease-use/workspace merge/execution transition limited C3 reference model."""
import hashlib
import json


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class LeaseMergeTransition:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.history = {}

    def lease_use(self, admission, assignment, command, resource_key, lifecycle_decision):
        for value in (admission, assignment, command, resource_key, lifecycle_decision):
            if not value:
                raise Rejection("absent-dimension")
        key = (admission, assignment, command, resource_key, lifecycle_decision)
        if key in self.history:
            return self.history[key]
        result = digest(["lease", admission, assignment, command, resource_key, lifecycle_decision])
        self.history[key] = result
        return result

    def merge(self, authorized_merged, client_app, tenant, workspace, policy, lineage_compatible,
              file_order_only):
        if None in (authorized_merged, client_app, tenant, workspace, policy, lineage_compatible,
                    file_order_only):
            raise Rejection("absent-dimension")
        if not isinstance(workspace, dict) or "different" not in workspace:
            raise Rejection("absent-dimension")
        if not authorized_merged:
            raise Rejection("merge-not-authorized")
        if file_order_only:
            raise Rejection("file-order-not-authority")
        if client_app != workspace.get("client_app") or tenant != workspace.get("tenant"):
            raise Rejection("cross-tenant-or-app-merge")
        if workspace["different"] and not (policy and lineage_compatible):
            raise Rejection("cross-workspace-requires-policy")
        return digest(["merge", client_app, tenant, workspace.get("id")])

    def transition(self, source_phase, target_phase, allowed_from, allowed_to):
        if not source_phase or not target_phase or allowed_from is None or allowed_to is None:
            raise Rejection("absent-dimension")
        if source_phase not in allowed_from or target_phase not in allowed_to:
            raise Rejection("transition-not-allowed")
        return digest(["transition", source_phase, target_phase])

    def await_dependency(self, dependency_current):
        if dependency_current is None:
            raise Rejection("absent-dimension")
        if not dependency_current:
            raise Rejection("dependency-not-current")
        return True
