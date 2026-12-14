"""Unified C5/C6/C7 same-revision gate preflight CLI helper (CT622).

Orchestrates:
  1. C5 self-contained .git-free ContractManifest generation (`contract_closure_r36.closure_manifest`);
  2. C6 same-revision Conformance execution (`contract_closure_r36.conformance_runner`);
  3. C7 fail-closed ContractArtifactGate preflight evaluation (`contract_closure_r36.gate_preflight`).

Zero unlocked third-party dependencies, zero test-module/unittest imports.
Honesty boundary: produces a reproducible preflight submission packet; does NOT
constitute formal ContractArtifactGate approval, kernel freeze, deployment qualification,
or ProductionApproval.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Optional

from contract_closure_r36.closure_manifest import build_closure_manifest
from contract_closure_r36.conformance_runner import run_conformance
from contract_closure_r36.gate_preflight import evaluate_gate_preflight

from veronica import (
    APPLICATION_DEPENDENCY_LOCK_PASSED,
    FORMAL_CONTRACT_GATE_PASSED,
    PLATFORM_INTEGRATION_GATE_PASSED,
    PRODUCTION_APPROVED,
)


GATE_PREFLIGHT_REPORT_FORMAT = 'veronica-c5-c6-c7-gate-preflight-report-v1'


def _canonical_digest(obj: dict) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _honest_maturity() -> dict:
    return {
        'ready_for_formal_gate': False,
        'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
        'contract_issued': False,
        'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
        'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
        'deployment_qualified': False,
        'production_approved': PRODUCTION_APPROVED,
        'original_parents_open': 8600,
        'r36_49_formal_status': 'not_executed',
    }


def run_gate_preflight_report(
    repo_root: Path,
    *,
    manifest_only: bool = False,
    package_names: Optional[list] = None,
    timeout_seconds: int = 180,
    max_workers: int = 8,
) -> dict:
    """Build C5 manifest and (unless manifest_only) run C6 conformance + C7 gate preflight."""
    if type(timeout_seconds) is not int or timeout_seconds < 1:
        raise ValueError('invalid-timeout-seconds')
    if type(max_workers) is not int or max_workers < 1:
        raise ValueError('invalid-max-workers')
    if manifest_only and package_names is not None:
        raise ValueError('manifest-only-cannot-combine-with-packages')

    root = Path(repo_root).resolve()
    manifest = build_closure_manifest(root)
    known_packages = {pkg['package'] for pkg in manifest['packages']}

    selected_packages = None
    if package_names is not None:
        if not package_names:
            raise ValueError('empty-package-selection')
        selected_packages = []
        for raw_name in package_names:
            name = str(raw_name).strip()
            if name not in known_packages:
                raise ValueError(f'unknown-contract-package:{name}')
            if name not in selected_packages:
                selected_packages.append(name)

    if manifest_only:
        body = {
            'format': GATE_PREFLIGHT_REPORT_FORMAT,
            'mode': 'manifest_only',
            'blueprint_revision': manifest['blueprint']['revision'],
            'blueprint_digest': manifest['blueprint']['digest'],
            'manifest_digest': manifest['manifest_digest'],
            'package_count': len(manifest['packages']),
            'package_names': sorted(known_packages),
            'c4_migration_summary': manifest['c4_migration_summary'],
            'maturity': _honest_maturity(),
        }
        return {
            **body,
            'report_digest': _canonical_digest(body),
        }

    conformance = run_conformance(
        root,
        packages=selected_packages,
        timeout_seconds=timeout_seconds,
        max_workers=max_workers,
    )
    preflight = evaluate_gate_preflight(root, manifest, conformance)

    if (
        conformance.get('manifest_digest') != manifest['manifest_digest']
        or preflight.get('manifest_digest') != manifest['manifest_digest']
    ):
        raise RuntimeError('gate-preflight-manifest-digest-drift')

    pkg_results = list(conformance.get('results', []))
    passed_count = int(conformance.get('passed_packages', 0))
    failed_count = int(conformance.get('failed_packages', 0))
    blocked_count = int(conformance.get('blocked_packages', 0))
    total_tests_run = int(conformance.get('total_tests_run', 0))

    body = {
        'format': GATE_PREFLIGHT_REPORT_FORMAT,
        'mode': 'full_31_packages' if selected_packages is None else 'subset_packages',
        'blueprint_revision': manifest['blueprint']['revision'],
        'blueprint_digest': manifest['blueprint']['digest'],
        'manifest_digest': manifest['manifest_digest'],
        'conformance_bundle_digest': conformance['bundle_digest'],
        'preflight_digest': preflight['preflight_digest'],
        'conformance_overall_status': conformance['overall_status'],
        'ready_for_formal_gate': bool(preflight.get('ready_for_formal_gate', False)),
        'blockers': list(preflight.get('blockers', [])),
        'package_counts': {
            'total_executed': len(pkg_results),
            'passed': passed_count,
            'failed': failed_count,
            'blocked_host_dependency': blocked_count,
        },
        'total_tests_run': total_tests_run,
        'results': pkg_results,
        'c4_migration_summary': manifest['c4_migration_summary'],
        'maturity': _honest_maturity(),
    }
    return {
        **body,
        'report_digest': _canonical_digest(body),
    }
