"""Pure deterministic structured JSON compliance & canonical digest B08 module (CT717).

Zero filesystem access, zero network calls, zero third-party deps.
Supports bounded (`<= 32 KiB`, nesting depth `<= 16`) actions:
  - `digest`: compute Veronica canonical UTF-8 JSON SHA-256 digest
  - `check_required_keys`: validate required & forbidden keys in a JSON document
  - `diff_keys`: deterministic structural key/value diff between two JSON objects
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, List


_MAX_JSON_BYTES = 32768
_MAX_DEPTH = 16
_MAX_KEY_LIST = 64


def _check_depth(obj: Any, depth: int = 0) -> None:
    if depth > _MAX_DEPTH:
        raise ValueError('json-policy-max-depth-exceeded')
    if isinstance(obj, dict):
        for k, v in obj.items():
            if not isinstance(k, str):
                raise ValueError('json-policy-non-string-key')
            _check_depth(v, depth + 1)
    elif isinstance(obj, list):
        for item in obj:
            _check_depth(item, depth + 1)


def _canonical_bytes_and_digest(obj: Any) -> tuple:
    _check_depth(obj)
    try:
        raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode('utf-8')
    except (TypeError, ValueError) as exc:
        raise ValueError('json-policy-not-strict-json') from exc
    if len(raw) > _MAX_JSON_BYTES:
        raise ValueError('json-policy-payload-too-large')
    return len(raw), 'sha256:' + hashlib.sha256(raw).hexdigest()


def _validate_key_list(raw: Any, name: str, *, allow_empty: bool) -> List[str]:
    if not isinstance(raw, list) or len(raw) > _MAX_KEY_LIST:
        raise ValueError(f'json-policy-invalid-{name}')
    if not allow_empty and len(raw) == 0:
        raise ValueError(f'json-policy-invalid-{name}')
    out: List[str] = []
    for item in raw:
        if not isinstance(item, str) or not item.strip() or len(item) > 128:
            raise ValueError(f'json-policy-invalid-{name}')
        out.append(item)
    return sorted(set(out))


def handle(payload: dict) -> dict:
    """Execute deterministic structured JSON policy evaluation or canonical digest."""
    if not isinstance(payload, dict):
        raise ValueError('module-payload-must-be-dict')
    action = payload.get('action')
    if action not in ('digest', 'check_required_keys', 'diff_keys'):
        raise ValueError('json-policy-invalid-action')

    if action == 'digest':
        if 'document' not in payload or not isinstance(payload['document'], dict):
            raise ValueError('json-policy-document-must-be-dict')
        nbytes, dig = _canonical_bytes_and_digest(payload['document'])
        return {
            'module_id': 'json-policy-eval-module',
            'capability': 'policy.json_check',
            'action': 'digest',
            'canonical_bytes': nbytes,
            'document_digest': dig,
        }

    if action == 'check_required_keys':
        doc = payload.get('document')
        if not isinstance(doc, dict):
            raise ValueError('json-policy-document-must-be-dict')
        _, dig = _canonical_bytes_and_digest(doc)
        req_keys = _validate_key_list(payload.get('required_keys'), 'required-keys', allow_empty=False)
        forb_raw = payload.get('forbidden_keys', [])
        forb_keys = _validate_key_list(forb_raw, 'forbidden-keys', allow_empty=True)
        missing = [k for k in req_keys if k not in doc]
        forbidden_present = [k for k in forb_keys if k in doc]
        passed = (len(missing) == 0) and (len(forbidden_present) == 0)
        return {
            'module_id': 'json-policy-eval-module',
            'capability': 'policy.json_check',
            'action': 'check_required_keys',
            'passed': passed,
            'missing_keys': missing,
            'forbidden_present_keys': forbidden_present,
            'document_digest': dig,
        }

    left = payload.get('left')
    right = payload.get('right')
    if not isinstance(left, dict) or not isinstance(right, dict):
        raise ValueError('json-policy-diff-objects-must-be-dict')
    _, left_dig = _canonical_bytes_and_digest(left)
    _, right_dig = _canonical_bytes_and_digest(right)
    left_keys = set(left.keys())
    right_keys = set(right.keys())
    added = sorted(right_keys - left_keys)
    removed = sorted(left_keys - right_keys)
    shared = sorted(left_keys & right_keys)
    changed: List[str] = []
    unchanged: List[str] = []
    for k in shared:
        if left[k] == right[k] and type(left[k]) is type(right[k]):
            unchanged.append(k)
        else:
            changed.append(k)
    return {
        'module_id': 'json-policy-eval-module',
        'capability': 'policy.json_check',
        'action': 'diff_keys',
        'equal': left_dig == right_dig,
        'added_keys': added,
        'removed_keys': removed,
        'changed_keys': changed,
        'unchanged_keys': unchanged,
        'left_digest': left_dig,
        'right_digest': right_dig,
    }
