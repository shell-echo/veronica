"""Pure contract & validation rules for configurable Sandbox Interaction Policies.

Defines adapter-neutral visual & pacing preferences for browser/computer tool execution
(visible AI cursor trajectory, click feedback, typing cadence, smooth scrolling, and
pre-action hover pause) with:
  - Zero external dependencies
  - Zero extra LLM context / prompt tokens (injected strictly at the execution boundary)
  - Strict schema versioning (unknown future schema_version fails closed on overwrite)
  - Strictly bounded animation budgets so visual polish never causes action timeouts
  - Adapter-agnostic visibility semantics (`hidden` | `page` | `desktop_preferred`)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional, Tuple

from veronica.capability_policy import validate_policy_identifier


CURRENT_SCHEMA_VERSION = 1
TENANT_DEFAULT_SCOPE_KEY = '__tenant__'

VALID_PRESETS: Tuple[str, ...] = ('instant', 'balanced', 'humanized', 'custom')
VALID_CURSOR_VISIBILITIES: Tuple[str, ...] = ('hidden', 'page', 'desktop_preferred')
VALID_CURSOR_MOTIONS: Tuple[str, ...] = ('instant', 'smooth', 'bezier')
VALID_TYPING_CADENCES: Tuple[str, ...] = ('instant', 'chunked', 'human')
VALID_SCROLL_MOTIONS: Tuple[str, ...] = ('instant', 'smooth')

MAX_PRE_ACTION_PAUSE_MS = 500
MAX_REASON_LEN = 240

# Hard execution-layer ceiling constants (enforced by CDP driver alongside monotonic deadline)
INTERACTION_BUDGET_LIMITS: Mapping[str, int] = {
    'max_pre_action_pause_ms': MAX_PRE_ACTION_PAUSE_MS,
    'max_cursor_glide_ms': 360,
    'max_typing_total_ms': 650,
    'max_scroll_total_ms': 360,
    'min_tail_reserve_ms': 1600,
}

_PRESET_FIELDS: Mapping[str, Mapping[str, Any]] = {
    'instant': {
        'cursor_visibility': 'hidden',
        'cursor_motion': 'instant',
        'click_feedback': False,
        'typing_cadence': 'instant',
        'scroll_motion': 'instant',
        'pre_action_pause_ms': 0,
    },
    'balanced': {
        'cursor_visibility': 'page',
        'cursor_motion': 'smooth',
        'click_feedback': True,
        'typing_cadence': 'chunked',
        'scroll_motion': 'smooth',
        'pre_action_pause_ms': 0,
    },
    'humanized': {
        'cursor_visibility': 'desktop_preferred',
        'cursor_motion': 'bezier',
        'click_feedback': True,
        'typing_cadence': 'human',
        'scroll_motion': 'smooth',
        'pre_action_pause_ms': 120,
    },
}

_POLICY_FIELD_KEYS: Tuple[str, ...] = (
    'cursor_visibility',
    'cursor_motion',
    'click_feedback',
    'typing_cadence',
    'scroll_motion',
    'pre_action_pause_ms',
)


def scope_key_for_app(app_id: Optional[str]) -> Tuple[str, Optional[str]]:
    """Return canonical `(scope_key, normalized_app_id)` for tenant default or app override."""
    if app_id is None:
        return TENANT_DEFAULT_SCOPE_KEY, None
    if not isinstance(app_id, str) or not app_id.strip():
        raise ValueError('sandbox-interaction-invalid-app-id')
    norm = validate_policy_identifier(app_id.strip(), 'app_id')
    return f'app:{norm}', norm


def _infer_preset(fields: Mapping[str, Any]) -> str:
    for preset_name, spec in _PRESET_FIELDS.items():
        if all(fields[k] == spec[k] for k in _POLICY_FIELD_KEYS):
            return preset_name
    return 'custom'


def _require_bool(val: Any, field: str) -> bool:
    if type(val) is not bool:
        raise ValueError(f'sandbox-interaction-invalid-bool:{field}')
    return val


def _require_enum(val: Any, allowed: Tuple[str, ...], field: str) -> str:
    if not isinstance(val, str):
        raise ValueError(f'sandbox-interaction-invalid-enum:{field}')
    cleaned = val.strip().lower()
    if cleaned not in allowed:
        raise ValueError(f'sandbox-interaction-invalid-enum:{field}:{cleaned}')
    return cleaned


def _require_int_range(val: Any, low: int, high: int, field: str) -> int:
    if type(val) is not int or val < low or val > high:
        raise ValueError(f'sandbox-interaction-invalid-range:{field}')
    return val


@dataclass(frozen=True)
class SandboxInteractionPolicy:
    """Normalized, adapter-agnostic interaction policy for sandbox browser/computer execution."""

    schema_version: int = CURRENT_SCHEMA_VERSION
    preset: str = 'balanced'
    cursor_visibility: str = 'page'
    cursor_motion: str = 'smooth'
    click_feedback: bool = True
    typing_cadence: str = 'chunked'
    scroll_motion: str = 'smooth'
    pre_action_pause_ms: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            'schema_version': self.schema_version,
            'preset': self.preset,
            'cursor_visibility': self.cursor_visibility,
            'cursor_motion': self.cursor_motion,
            'click_feedback': self.click_feedback,
            'typing_cadence': self.typing_cadence,
            'scroll_motion': self.scroll_motion,
            'pre_action_pause_ms': self.pre_action_pause_ms,
        }

    def to_driver_dict(self) -> Dict[str, Any]:
        """Minimal execution-boundary payload injected into the container CDP driver."""
        return {
            'schema_version': self.schema_version,
            'cursor_visibility': self.cursor_visibility,
            'cursor_motion': self.cursor_motion,
            'click_feedback': self.click_feedback,
            'typing_cadence': self.typing_cadence,
            'scroll_motion': self.scroll_motion,
            'pre_action_pause_ms': self.pre_action_pause_ms,
        }

    @classmethod
    def default(cls) -> 'SandboxInteractionPolicy':
        return cls.from_preset('balanced')

    @classmethod
    def from_preset(cls, preset: str) -> 'SandboxInteractionPolicy':
        clean = _require_enum(preset, ('instant', 'balanced', 'humanized'), 'preset')
        spec = _PRESET_FIELDS[clean]
        return cls(
            schema_version=CURRENT_SCHEMA_VERSION,
            preset=clean,
            cursor_visibility=str(spec['cursor_visibility']),
            cursor_motion=str(spec['cursor_motion']),
            click_feedback=bool(spec['click_feedback']),
            typing_cadence=str(spec['typing_cadence']),
            scroll_motion=str(spec['scroll_motion']),
            pre_action_pause_ms=int(spec['pre_action_pause_ms']),
        )

    @classmethod
    def from_payload(
        cls,
        payload: Mapping[str, Any],
        *,
        base: Optional['SandboxInteractionPolicy'] = None,
    ) -> 'SandboxInteractionPolicy':
        """Parse and validate a policy payload.

        Resolution rules:
          1. Reject unknown future `schema_version > CURRENT_SCHEMA_VERSION` (fail closed).
          2. Start from the named `preset` (if `'instant'|'balanced'|'humanized'`), else `base`
             (or `'balanced'`).
          3. Apply any explicitly supplied individual fields (`cursor_visibility`, `cursor_motion`,
             `click_feedback`, `typing_cadence`, `scroll_motion`, `pre_action_pause_ms`).
          4. Normalize `preset` canonically: if all 6 expanded fields match a built-in preset,
             record that preset; otherwise record `'custom'`.
        """
        if not isinstance(payload, Mapping):
            raise ValueError('sandbox-interaction-payload-must-be-object')

        raw_sv = payload.get('schema_version', CURRENT_SCHEMA_VERSION)
        if type(raw_sv) is not int or raw_sv < 1:
            raise ValueError('sandbox-interaction-invalid-schema-version')
        if raw_sv > CURRENT_SCHEMA_VERSION:
            raise ValueError(f'sandbox-interaction-unsupported-schema-version:{raw_sv}')

        raw_preset = payload.get('preset')
        if raw_preset is not None:
            preset_name = _require_enum(raw_preset, VALID_PRESETS, 'preset')
        else:
            preset_name = None

        if preset_name in _PRESET_FIELDS:
            seed: Dict[str, Any] = dict(_PRESET_FIELDS[preset_name])
        elif base is not None:
            seed = {k: getattr(base, k) for k in _POLICY_FIELD_KEYS}
        else:
            seed = dict(_PRESET_FIELDS['balanced'])

        if 'cursor_visibility' in payload and payload['cursor_visibility'] is not None:
            seed['cursor_visibility'] = _require_enum(
                payload['cursor_visibility'], VALID_CURSOR_VISIBILITIES, 'cursor_visibility',
            )
        if 'cursor_motion' in payload and payload['cursor_motion'] is not None:
            seed['cursor_motion'] = _require_enum(
                payload['cursor_motion'], VALID_CURSOR_MOTIONS, 'cursor_motion',
            )
        if 'click_feedback' in payload and payload['click_feedback'] is not None:
            seed['click_feedback'] = _require_bool(payload['click_feedback'], 'click_feedback')
        if 'typing_cadence' in payload and payload['typing_cadence'] is not None:
            seed['typing_cadence'] = _require_enum(
                payload['typing_cadence'], VALID_TYPING_CADENCES, 'typing_cadence',
            )
        if 'scroll_motion' in payload and payload['scroll_motion'] is not None:
            seed['scroll_motion'] = _require_enum(
                payload['scroll_motion'], VALID_SCROLL_MOTIONS, 'scroll_motion',
            )
        if 'pre_action_pause_ms' in payload and payload['pre_action_pause_ms'] is not None:
            seed['pre_action_pause_ms'] = _require_int_range(
                payload['pre_action_pause_ms'], 0, MAX_PRE_ACTION_PAUSE_MS, 'pre_action_pause_ms',
            )

        # Keep hidden cursor internally coherent: hidden cursor does not waste time gliding.
        if seed['cursor_visibility'] == 'hidden' and 'cursor_motion' not in payload:
            seed['cursor_motion'] = 'instant'

        canonical_preset = _infer_preset(seed)
        return cls(
            schema_version=raw_sv,
            preset=canonical_preset,
            cursor_visibility=str(seed['cursor_visibility']),
            cursor_motion=str(seed['cursor_motion']),
            click_feedback=bool(seed['click_feedback']),
            typing_cadence=str(seed['typing_cadence']),
            scroll_motion=str(seed['scroll_motion']),
            pre_action_pause_ms=int(seed['pre_action_pause_ms']),
        )


def list_interaction_presets() -> Dict[str, Dict[str, Any]]:
    """Return canonical preset catalog for Control Plane display."""
    return {
        name: SandboxInteractionPolicy.from_preset(name).to_dict()
        for name in ('instant', 'balanced', 'humanized')
    }
