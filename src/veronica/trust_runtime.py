"""Controlled HMAC-SHA256 verification and frame helper for the first runnable loop prototype.

Zero test-module coupling: constructs canonical VerificationFrame objects directly over
the non-test evidence_trust_r36 runtime modules and reclaims temporary :memory: PolicyStore
connections and HMAC keys deterministically via frame_scope().
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace
import hashlib
import hmac
import secrets
import sqlite3

from evidence_trust_r36.authenticated_inline import VerificationFrame
from evidence_trust_r36.current_verification import (
    AuthorizationObservation,
    HandlingObservation,
    ReadRequest,
)
from evidence_trust_r36.model import Evidence, Ref, TrustCut, TrustPolicy, proof_message
from evidence_trust_r36.policy_store import Change, PolicyStore


def make_ref(owner: str, identity: str, revision: str = '1') -> Ref:
    """Construct a deterministic canonical Ref without importing any test fixture modules."""
    raw = f'{owner}|{identity}|{revision}'.encode('utf-8')
    return Ref(owner, identity, revision, 'sha256:' + hashlib.sha256(raw).hexdigest())


def seal_with(record, digest_fn):
    """Seal a dataclass record by binding its reference.digest to digest_fn(record)."""
    return replace(record, reference=replace(record.reference, digest=digest_fn(record)))


class LocalHmacTrustRuntime:
    """Issues real HMAC-SHA256 authenticated frames verified against an in-process PolicyStore.

    This is a controlled local prototype trust adapter (never a stub verify),
    not an externally provisioned production PKI/KMS root.
    """

    def __init__(self, *, bp03_policy_owner: str = 'BP03 Authorization Authority') -> None:
        self._bp03_owner = bp03_policy_owner
        self._keys: dict = {}
        self._seq: int = 0
        self._cleanups: list = []
        self._scope_stack: list = []

    @contextmanager
    def frame_scope(self):
        """Reclaim all temporary :memory: PolicyStore connections and HMAC keys on scope exit."""
        scope_cleanups: list = []
        scope_keys: list = []
        self._scope_stack.append((scope_cleanups, scope_keys))
        try:
            yield
        finally:
            self._scope_stack.pop()
            for key_id in scope_keys:
                self._keys.pop(key_id, None)
            while scope_cleanups:
                fn = scope_cleanups.pop()
                try:
                    fn()
                except Exception:
                    pass

    def _register_cleanup(self, fn) -> None:
        if self._scope_stack:
            self._scope_stack[-1][0].append(fn)
        else:
            self._cleanups.append(fn)

    def _register_key(self, key_id, secret: bytes) -> None:
        self._keys[key_id] = secret
        if self._scope_stack:
            self._scope_stack[-1][1].append(key_id)

    def close(self) -> None:
        self._keys.clear()
        while self._cleanups:
            fn = self._cleanups.pop()
            try:
                fn()
            except Exception:
                pass

    def verify(self, request, handling, authorization, method, key, verification, message, tag) -> bool:
        if method != 'fixture-hmac-sha256':
            return False
        if not isinstance(message, (bytes, bytearray)) or not isinstance(tag, (bytes, bytearray)):
            return False
        secret = self._keys.get((request.evidence.scope, key))
        if secret is None:
            return False
        return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)

    def make_frame(
        self,
        *,
        policy_ref: Ref,
        scope: Ref,
        execution: Ref,
        artifact: Ref,
        artifact_class: str,
        issuer: Ref,
        purpose: str,
        reader: Ref,
        lineage_principal: Ref,
        now: int,
    ) -> VerificationFrame:
        self._seq += 1
        uid = f'vrt{self._seq}'
        policy_actor = make_ref('BP05 Evidence Trust Authority', f'policy-actor-{uid}')
        bp03_policy = make_ref(self._bp03_owner, f'bp03-policy-{uid}')

        db = sqlite3.connect(':memory:', isolation_level=None)
        self._register_cleanup(db.close)

        identity = f'{artifact_class}-{uid}-policy'
        key = make_ref('Fixture Key Custodian', f'{artifact_class}-{uid}-key')
        secret = secrets.token_bytes(32)
        # Keep the bounded policy lifetime for both logical ticks and wall-clock issuance.
        issued = now if now >= 100_000 else 0
        policy = TrustPolicy(
            make_ref('BP05 Evidence Trust Authority', identity),
            artifact_class,
            purpose,
            issuer,
            'fixture-hmac-sha256',
            key,
            make_ref('Fixture Key Custodian', f'{artifact_class}-{uid}-ver'),
            bp03_policy,
            make_ref('BP05 Evidence Trust Authority', 'revocation-rule'),
            issued,
            issued + 100_000,
        )
        store = PolicyStore(db, identity=identity, artifact_class=artifact_class, authority=policy_actor, create=True)
        change = Change(
            'issue',
            'issue',
            policy,
            None,
            issued,
            policy_actor,
            make_ref('Fixture Authorization', f'issue-{uid}'),
            bp03_policy,
        )
        checkpoint = store.apply(selected=change, observed=change).checkpoint

        evidence = Evidence(artifact, artifact_class, issuer, policy_ref, scope, execution, purpose)
        request = ReadRequest(
            make_ref('Fixture Runner', f'{artifact_class}-{uid}-read'),
            reader,
            lineage_principal,
            'verify-artifact-proof',
            purpose,
            'proof-projection',
            'local-runner',
            make_ref('BP05 Assessment Environment Authority', 'environment'),
            evidence,
            policy.verification,
            checkpoint,
        )
        handling = HandlingObservation(
            make_ref('Data Handling Authority', f'{artifact_class}-{uid}-h'),
            request,
            now,
            now + 5,
            'allowed',
        )
        authorization = AuthorizationObservation(
            make_ref(self._bp03_owner, f'{artifact_class}-{uid}-a'),
            request,
            handling.reference,
            bp03_policy,
            now,
            now + 5,
            'allowed',
        )
        cut = TrustCut(
            policy.reference,
            policy.issuer,
            policy.key,
            policy.verification,
            bp03_policy,
            policy.revocation,
            now,
            now + 5,
            'current',
            'current',
            'allowed',
        )
        tag = hmac.digest(secret, proof_message(policy, evidence), 'sha256')
        self._register_key((policy.scope, policy.key), secret)
        return VerificationFrame(
            store,
            policy,
            evidence,
            evidence,
            cut,
            tag,
            request,
            handling,
            handling,
            authorization,
            authorization,
        )
