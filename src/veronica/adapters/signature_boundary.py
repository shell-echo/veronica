"""Framework-free cryptographic signature verification port for Option A2 adapters (CT667).

Isolates request authentication behind `SignatureVerifierPort` so the current
HMAC-SHA256 verifier and future audited `cryptography` Ed25519 / mTLS verifiers
can be swapped without modifying domain or routing code.
"""

from __future__ import annotations

from typing import Mapping, Protocol, Sequence, runtime_checkable

from veronica.multi_process_topology import InterserviceAuthVerifier


class SignatureVerificationError(PermissionError):
    """Raised when request signature verification fails (maps to HTTP 401)."""


@runtime_checkable
class SignatureVerifierPort(Protocol):
    """Normalized request signature verification port."""

    def verify_request(
        self,
        method: str,
        path: str,
        headers: Mapping[str, str],
        body: bytes,
        *,
        extra_signed_headers: Sequence[str] = (),
    ) -> None:
        ...


class HmacSignatureAdapter:
    """Adapter wrapping Veronica's dual-secret HMAC-SHA256 request verifier."""

    def __init__(self, verifier: InterserviceAuthVerifier) -> None:
        self._verifier = verifier

    def verify_request(
        self,
        method: str,
        path: str,
        headers: Mapping[str, str],
        body: bytes,
        *,
        extra_signed_headers: Sequence[str] = (),
    ) -> None:
        try:
            self._verifier.verify(
                method,
                path,
                headers,
                body,
                extra_signed_headers=tuple(extra_signed_headers),
            )
        except PermissionError as exc:
            raise SignatureVerificationError(str(exc)) from exc
