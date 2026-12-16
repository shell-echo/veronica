"""Veronica Application workspace (AP00 Option A first runnable business-loop prototype)."""

from __future__ import annotations

import os
from pathlib import Path
import sys


REPO_ROOT = Path(__file__).resolve().parents[2]
CONTRACT_SOURCE_INPUTS = REPO_ROOT / 'spec' / 'contract' / 'source_inputs'


def _ensure_contract_source_inputs_on_path() -> None:
    if os.environ.get('VERONICA_DISABLE_CONTRACT_PATH_BOOTSTRAP', '').strip().lower() in ('1', 'true', 'yes'):
        return
    candidates = []
    env_root = os.environ.get('VERONICA_CONTRACT_ROOT', '').strip()
    if env_root:
        p_env = Path(env_root).expanduser()
        candidates.append((p_env / 'source_inputs' if (p_env / 'source_inputs').is_dir() else p_env, True))
    candidates.append((CONTRACT_SOURCE_INPUTS, False))
    candidates.append((Path.cwd() / 'spec' / 'contract' / 'source_inputs', False))
    for candidate, prepend in candidates:
        if candidate.is_dir() and (candidate / 'shared_store_r36').is_dir():
            resolved = str(candidate.resolve())
            if resolved not in sys.path:
                if prepend:
                    sys.path.insert(0, resolved)
                else:
                    sys.path.append(resolved)
            return


_ensure_contract_source_inputs_on_path()

FORMAL_CONTRACT_GATE_PASSED = False
APPLICATION_DEPENDENCY_LOCK_PASSED = False
PLATFORM_INTEGRATION_GATE_PASSED = False
PRODUCTION_APPROVED = False
