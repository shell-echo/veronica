"""Deterministic zero-dependency prototype module for CT649 governed module host."""

from __future__ import annotations

import hashlib
import json


def handle(payload: dict) -> dict:
    """Pure deterministic echo transform (zero network, zero filesystem mutation)."""
    if not isinstance(payload, dict):
        raise ValueError('module-payload-must-be-dict')
    message = payload.get('message')
    if not isinstance(message, str) or not message.strip() or len(message) > 256:
        raise ValueError('module-message-invalid')
    canonical = json.dumps({'message': message.strip()}, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return {
        'module_id': 'echo-governed-module',
        'capability': 'transform.echo',
        'echo': message.strip(),
        'payload_digest': 'sha256:' + hashlib.sha256(canonical.encode('utf-8')).hexdigest(),
    }
