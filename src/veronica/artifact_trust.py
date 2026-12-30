"""Three-tier artifact trust classification for governed preview and delivery.

Formalizes the security boundary between:
  1. `static_document`: markdown, plain text, CSV, JSON, XML, SVG, PDF, PNG/JPEG, OOXML
     (strict static inspection; scriptless preview only).
  2. `interactive_app`: self-contained HTML (`utf8-html` / `utf8-htm`) that passed static
     inspection with zero external fetches/forms/iframes (up to 1 MiB preview without
     destructive 128 KiB mid-script truncation, served only on an isolated preview origin
     under strict CSP when explicitly approved by `_preview_policy`).
  3. `web_project`: source code bundles / scripts / stylesheets / archives (never executed
     inline on Studio origin; source preview and governed download only).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Optional

STATIC_DOCUMENT_PREVIEW_LIMIT_BYTES = 256 * 1024        # 256 KiB text preview cap
INTERACTIVE_APP_PREVIEW_LIMIT_BYTES = 1024 * 1024       # 1 MiB self-contained HTML cap
WEB_PROJECT_PREVIEW_LIMIT_BYTES = 256 * 1024            # 256 KiB source preview cap

STATIC_DOCUMENT_CSP = (
    "default-src 'none'; style-src 'unsafe-inline'; img-src data:; "
    "font-src data:; connect-src 'none'; form-action 'none'; "
    "frame-ancestors 'none'; base-uri 'none'"
)
INTERACTIVE_APP_CSP = (
    "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
    "img-src data: blob:; font-src data:; connect-src 'none'; "
    "form-action 'none'; frame-ancestors 'none'; base-uri 'none'"
)
WEB_PROJECT_CSP = (
    "default-src 'none'; connect-src 'none'; form-action 'none'; "
    "frame-ancestors 'none'; base-uri 'none'"
)

_WEB_PROJECT_REPS = frozenset(('utf8-py', 'utf8-js', 'utf8-mjs', 'utf8-ts', 'utf8-tsx', 'utf8-jsx', 'utf8-css', 'utf8-sh'))
_WEB_PROJECT_EXTS = frozenset(('.py', '.js', '.mjs', '.cjs', '.ts', '.tsx', '.jsx', '.css', '.sh', '.zip', '.tar', '.gz'))


@dataclass(frozen=True)
class ArtifactTrustClassification:
    trust_tier: str
    preview_byte_limit: int
    interactive_permitted: bool
    recommended_csp: str

    def to_dict(self) -> dict:
        return {
            'trust_tier': self.trust_tier,
            'preview_byte_limit': self.preview_byte_limit,
            'interactive_permitted': self.interactive_permitted,
            'recommended_csp': self.recommended_csp,
        }


def classify_artifact_trust_tier(
    representation: str,
    filename: Optional[str],
    byte_length: int,
    *,
    interactive_policy_approved: bool = False,
) -> ArtifactTrustClassification:
    """Classify a published artifact into one of the three governed trust tiers."""
    rep = str(representation or '').strip().lower()
    ext = PurePosixPath(str(filename or '')).suffix.lower() if filename else ''
    size = max(0, int(byte_length))

    if rep in ('utf8-html', 'utf8-htm'):
        permitted = bool(interactive_policy_approved) and (size <= INTERACTIVE_APP_PREVIEW_LIMIT_BYTES)
        return ArtifactTrustClassification(
            trust_tier='interactive_app',
            preview_byte_limit=INTERACTIVE_APP_PREVIEW_LIMIT_BYTES,
            interactive_permitted=permitted,
            recommended_csp=INTERACTIVE_APP_CSP if permitted else STATIC_DOCUMENT_CSP,
        )

    if rep in _WEB_PROJECT_REPS or ext in _WEB_PROJECT_EXTS:
        return ArtifactTrustClassification(
            trust_tier='web_project',
            preview_byte_limit=WEB_PROJECT_PREVIEW_LIMIT_BYTES,
            interactive_permitted=False,
            recommended_csp=WEB_PROJECT_CSP,
        )

    return ArtifactTrustClassification(
        trust_tier='static_document',
        preview_byte_limit=STATIC_DOCUMENT_PREVIEW_LIMIT_BYTES,
        interactive_permitted=False,
        recommended_csp=STATIC_DOCUMENT_CSP,
    )
