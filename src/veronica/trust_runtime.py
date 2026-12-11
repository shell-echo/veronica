"""Controlled HMAC-SHA256 verification and frame helper for the first runnable loop prototype."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace
import hmac
import secrets
import sqlite3

from evidence_trust_r36 import test_authenticated_inline
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.model import Ref, TrustPolicy
from evidence_trust_r36.policy_store import Change, PolicyStore
from evidence_trust_r36.test_model import ref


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
    ):
        self._seq += 1
        uid = f'vrt{self._seq}'
        proof = test_authenticated_inline.AuthenticatedInline()
        self._register_cleanup(proof.doCleanups)
        proof.evaluation = Evaluation(policy_ref, scope, execution, purpose)
        proof.authority = ref('BP05 Evidence Trust Authority', f'policy-actor-{uid}')
        proof.bp03 = ref(self._bp03_owner, f'bp03-policy-{uid}')
        proof.reader = reader
        proof.lineage = lineage_principal
        proof.secrets, proof.store_by_class = {}, {}

        def policy_for(kind, signer):
            db = sqlite3.connect(':memory:', isolation_level=None)
            self._register_cleanup(db.close)
            identity = f'{kind}-{uid}-policy'
            key = ref('Fixture Key Custodian', f'{kind}-{uid}-key')
            proof.secrets[key] = secrets.token_bytes(32)
            policy = TrustPolicy(
                ref('BP05 Evidence Trust Authority', identity),
                kind,
                purpose,
                signer,
                'fixture-hmac-sha256',
                key,
                ref('Fixture Key Custodian', f'{kind}-{uid}-ver'),
                proof.bp03,
                ref('BP05 Evidence Trust Authority', 'revocation-rule'),
                0,
                100_000,
            )
            store = PolicyStore(db, identity=identity, artifact_class=kind, authority=proof.authority, create=True)
            change = Change(
                'issue',
                'issue',
                policy,
                None,
                0,
                proof.authority,
                ref('Fixture Authorization', f'issue-{uid}'),
                proof.bp03,
            )
            checkpoint = store.apply(selected=change, observed=change).checkpoint
            return policy, store, checkpoint

        proof.policy_for = policy_for
        frame = proof.frame(artifact_class, artifact, execution, issuer)
        request = replace(
            frame.request,
            purpose=purpose,
            reference=ref(frame.request.reference.owner, f'{artifact_class}-{uid}-read'),
        )
        handling = replace(
            frame.handling,
            request=request,
            observed_at=now,
            expires_at=now + 5,
            reference=ref(frame.handling.reference.owner, f'{artifact_class}-{uid}-h'),
        )
        authorization = replace(
            frame.authorization,
            request=request,
            handling=handling.reference,
            observed_at=now,
            expires_at=now + 5,
            reference=ref(frame.authorization.reference.owner, f'{artifact_class}-{uid}-a'),
        )
        cut = replace(frame.cut, observed_at=now, expires_at=now + 5)
        self._register_key((frame.policy.scope, frame.policy.key), proof.secrets[frame.policy.key])
        return replace(
            frame,
            request=request,
            cut=cut,
            handling=handling,
            selected_handling=handling,
            authorization=authorization,
            selected_authorization=authorization,
        )
