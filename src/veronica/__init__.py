"""Veronica Application workspace (AP00 Option A first runnable business-loop prototype)."""

from __future__ import annotations

from pathlib import Path
import sys


REPO_ROOT = Path(__file__).resolve().parents[2]
CONTRACT_SOURCE_INPUTS = REPO_ROOT / 'spec' / 'contract' / 'source_inputs'
if CONTRACT_SOURCE_INPUTS.is_dir() and str(CONTRACT_SOURCE_INPUTS) not in sys.path:
    sys.path.insert(0, str(CONTRACT_SOURCE_INPUTS))

FORMAL_CONTRACT_GATE_PASSED = False
APPLICATION_DEPENDENCY_LOCK_PASSED = False
PLATFORM_INTEGRATION_GATE_PASSED = False
PRODUCTION_APPROVED = False
