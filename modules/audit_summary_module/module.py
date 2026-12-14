"""Deterministic zero-dependency audit summary prototype module depending on echo-governed-module (CT650)."""

from __future__ import annotations

import hashlib
import json


def handle(payload: dict) -> dict:
    """Summarize structured audit event entries deterministically (zero network, zero filesystem mutation)."""
    if not isinstance(payload, dict):
        raise ValueError('module-payload-must-be-dict')
    entries = payload.get('entries')
    if not isinstance(entries, list) or len(entries) == 0 or len(entries) > 64:
        raise ValueError('module-entries-invalid')
    cleaned = []
    for item in entries:
        if not isinstance(item, str) or not item.strip():
            raise ValueError('module-entry-item-invalid')
        cleaned.append(item.strip())
    canonical = json.dumps({'entries': cleaned}, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return {
        'module_id': 'audit-summary-module',
        'capability': 'audit.summary',
        'entry_count': len(cleaned),
        'summary_digest': 'sha256:' + hashlib.sha256(canonical.encode('utf-8')).hexdigest(),
    }
