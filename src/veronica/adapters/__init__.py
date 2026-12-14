"""Veronica Option A2 strict Adapter boundary package (CT667).

All HTTP/ASGI transport objects and cryptographic signature implementations are
strictly confined behind normalized, framework-free DTOs and port interfaces here.
No third-party framework private objects may cross this boundary into domain logic.
"""

from veronica.adapters.ed25519_boundary import (
    Ed25519SignatureAdapter,
    sign_ed25519_request,
)
from veronica.adapters.http_boundary import (
    DEFAULT_MAX_BODY_BYTES,
    HttpAdapterRequest,
    HttpAdapterResponse,
    MaxRequestBodyExceededError,
    MultiTenantAsgiAdapter,
)
from veronica.adapters.signature_boundary import (
    HmacSignatureAdapter,
    SignatureVerificationError,
    SignatureVerifierPort,
)

__all__ = (
    'DEFAULT_MAX_BODY_BYTES',
    'Ed25519SignatureAdapter',
    'HmacSignatureAdapter',
    'HttpAdapterRequest',
    'HttpAdapterResponse',
    'MaxRequestBodyExceededError',
    'MultiTenantAsgiAdapter',
    'SignatureVerificationError',
    'SignatureVerifierPort',
    'sign_ed25519_request',
)
