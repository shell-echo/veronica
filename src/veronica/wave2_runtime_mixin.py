"""Runtime mixin providing CAP-03 (Documents & Actions/HITL) and CAP-14 (Media Handoff).

Mixed into `MultiTenantPlatformRuntime` to keep `tenant_runtime.py` concise while sharing
authoritative tenant lifecycle, RBAC, session ownership, BP03R2 erasure, outbound preview
policy, and `ArtifactDelivery` verification.
"""

from __future__ import annotations

import hashlib
import logging
import os
import re
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

logger = logging.getLogger('veronica.wave2')

from veronica.adapters.control_plane_boundary import (
    TenantArchivedError,
    TenantSuspendedError,
)
from veronica.adapters.media_handoff_store import (
    MediaHandoffStorePort,
    PostgresMediaHandoffStore,
    SqliteMediaHandoffStore,
)
from veronica.adapters.session_action_store import (
    PostgresSessionActionStore,
    SessionActionStorePort,
    SqliteSessionActionStore,
)
from veronica.media_handoff import (
    ALLOWED_HANDOFF_REPRESENTATIONS,
    DEFAULT_HANDOFF_TTL_SECONDS,
    MAX_HANDOFF_SLOTS,
    MAX_HANDOFF_TTL_SECONDS,
    MAX_PLAIN_TEXT_CHARS,
    MAX_SINGLE_SLOT_BYTES,
    MAX_TITLE_CHARS,
    MAX_TOTAL_SOURCE_BYTES,
    MIN_HANDOFF_TTL_SECONDS,
    REVISION_ID_RE,
    MediaHandoffError,
    enforce_handoff_outbound_policy,
    parse_single_byte_range,
    verify_handoff_image_bytes,
)
from veronica.session_actions import (
    SessionActionConflictError,
    SessionActionErasedError,
    SessionActionForbiddenError,
    SessionActionNotFoundError,
    SessionActionValidationError,
    compute_canonical_digest,
    validate_action_id,
    validate_doc_id,
)
from veronica.tenant_authz import _honest_maturity, _validate_identifier


_SAFE_BRANCH_LEAF_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$')


def _validate_optional_branch_leaf(raw: Any) -> Optional[str]:
    if raw is None or raw == '':
        return None
    if not isinstance(raw, str):
        raise SessionActionValidationError('invalid-branch-leaf-id')
    clean = raw.strip()
    if not clean or '..' in clean or not _SAFE_BRANCH_LEAF_RE.match(clean):
        raise SessionActionValidationError('invalid-branch-leaf-id')
    return clean


class Wave2RuntimeMixin:
    """Domain-neutral CAP-03 and CAP-14 runtime service methods."""

    @property
    def session_action_store(self) -> SessionActionStorePort:
        with self._session_action_store_lock:
            if self._closed:
                raise RuntimeError('runtime-closed')
            if self._session_action_store is None:
                if self._agent_postgres_dsn is not None:
                    self._session_action_store = PostgresSessionActionStore(self._agent_postgres_dsn)
                else:
                    self._session_action_store = SqliteSessionActionStore(self.data_dir / 'session_actions.sqlite')
            return self._session_action_store

    @property
    def media_handoff_store(self) -> MediaHandoffStorePort:
        with self._media_handoff_store_lock:
            if self._closed:
                raise RuntimeError('runtime-closed')
            if self._media_handoff_store is None:
                if self._agent_postgres_dsn is not None:
                    self._media_handoff_store = PostgresMediaHandoffStore(self._agent_postgres_dsn)
                else:
                    self._media_handoff_store = SqliteMediaHandoffStore(self.data_dir / 'media_handoffs.sqlite')
            return self._media_handoff_store

    def _require_owned_live_session(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        *,
        is_write: bool,
    ) -> Tuple[Dict[str, Any], Optional[str], Optional[str], int]:
        c_tenant = _validate_identifier(caller_tenant_id, 'caller_tenant_id')
        c_principal = _validate_identifier(caller_principal_id, 'caller_principal_id')
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        sid = _validate_identifier(session_id, 'session_id')
        if c_tenant != t_tenant:
            raise PermissionError('cross-tenant-access-denied')
        self._enforce_tenant_lifecycle(t_tenant, is_write=is_write)

        eff_rbac = self._effective_tenant_rbac(t_tenant)
        if eff_rbac is not None:
            perms = eff_rbac.permissions_for(tenant_id=t_tenant, principal_id=c_principal)
            if is_write:
                if 'agent:turn:execute' not in perms:
                    raise PermissionError('rbac-permission-denied:agent:turn:execute')
            else:
                if 'agent:grant:read' not in perms and 'agent:turn:execute' not in perms:
                    raise PermissionError('rbac-permission-denied:agent:grant:read')

        if self.session_action_store.is_session_erased(tenant_id=t_tenant, session_id=sid):
            raise SessionActionErasedError('session-erased')
        if self._preview_service is not None and self._preview_service.keys.is_erased(t_tenant, f'session:{sid}'):
            raise SessionActionErasedError('session-erased')

        try:
            with self._lease_agent_runner(c_tenant, c_principal, t_tenant) as runner:
                sess = runner.get_session(
                    caller_tenant_id=c_tenant,
                    caller_principal_id=c_principal,
                    session_id=sid,
                )
        except PermissionError:
            raise SessionActionForbiddenError('session-owner-mismatch')
        except KeyError:
            raise SessionActionNotFoundError('session-not-found')

        if (
            not isinstance(sess, dict)
            or sess.get('state') != 'active'
            or sess.get('tombstone_digest')
            or sess.get('status') == 'erased'
        ):
            raise SessionActionErasedError('session-erased')
        if sess.get('principal_id') != c_principal:
            raise SessionActionForbiddenError('session-owner-mismatch')

        cap_store = self._get_capability_policy_store(create=False)
        bound_app = cap_store.get_session_application(t_tenant, sid) if cap_store is not None else None
        active_leaf = sess.get('active_leaf_id') if isinstance(sess.get('active_leaf_id'), str) else None
        sess_ver = int(sess.get('version') or 0)
        return sess, bound_app, active_leaf, sess_ver

    def _caller_has_sod_approver_permission(self, tenant_id: str, principal_id: str) -> bool:
        """Return True ONLY when RBAC is explicitly enabled and caller holds approval permission."""
        eff_rbac = self._effective_tenant_rbac(tenant_id)
        if eff_rbac is None:
            return False
        perms = eff_rbac.permissions_for(tenant_id=tenant_id, principal_id=principal_id)
        return bool({'action:approve', 'agent:grant:write'}.intersection(perms))

    def _is_session_alive_unowned(self, tenant_id: str, owner_principal_id: str, session_id: str) -> bool:
        if self._preview_service is not None and self._preview_service.keys.is_erased(tenant_id, f'session:{session_id}'):
            return False
        try:
            with self._lease_agent_runner(tenant_id, owner_principal_id, tenant_id) as runner:
                sess = runner.get_session(
                    caller_tenant_id=tenant_id,
                    caller_principal_id=owner_principal_id,
                    session_id=session_id,
                )
            return (
                isinstance(sess, dict)
                and sess.get('state') == 'active'
                and not sess.get('tombstone_digest')
                and sess.get('status') != 'erased'
            )
        except Exception:
            return False

    # ── CAP-03: Structured Documents ────────────────────────────────────────

    def list_session_documents(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
    ) -> Dict[str, Any]:
        _, bound_app, active_leaf, sess_ver = self._require_owned_live_session(
            caller_tenant_id, caller_principal_id, target_tenant_id, session_id, is_write=False
        )
        items = self.session_action_store.list_documents(
            tenant_id=target_tenant_id,
            owner_principal_id=caller_principal_id,
            session_id=session_id,
        )
        return {
            'session_id': session_id,
            'app_id': bound_app,
            'active_branch_leaf_id': active_leaf,
            'session_version': sess_ver,
            'documents': [d.to_dict() for d in items],
            'maturity': _honest_maturity(),
        }

    def get_session_document(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        doc_id: str,
    ) -> Dict[str, Any]:
        self._require_owned_live_session(
            caller_tenant_id, caller_principal_id, target_tenant_id, session_id, is_write=False
        )
        rec = self.session_action_store.get_document(
            tenant_id=target_tenant_id,
            owner_principal_id=caller_principal_id,
            session_id=session_id,
            doc_id=validate_doc_id(doc_id),
        )
        if rec is None:
            raise SessionActionNotFoundError('document-not-found')
        return {**rec.to_dict(), 'maturity': _honest_maturity()}

    def put_session_document(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        doc_id: str,
        payload: Mapping[str, Any],
        *,
        idempotency_key: str,
        if_match: Optional[str] = None,
    ) -> Dict[str, Any]:
        _, bound_app, active_leaf, sess_ver = self._require_owned_live_session(
            caller_tenant_id, caller_principal_id, target_tenant_id, session_id, is_write=True
        )
        if 'expected_revision' not in payload:
            raise SessionActionValidationError('document-expected-revision-required')
        if 'document_type' not in payload:
            raise SessionActionValidationError('document-type-required')
        if 'payload' not in payload:
            raise SessionActionValidationError('document-payload-required')
        exp_branch = _validate_optional_branch_leaf(payload.get('expected_branch_leaf_id'))
        rec, replayed = self.session_action_store.put_document(
            tenant_id=target_tenant_id,
            owner_principal_id=caller_principal_id,
            session_id=session_id,
            doc_id=doc_id,
            document_type=payload['document_type'],
            expected_revision=payload['expected_revision'],
            idempotency_key=idempotency_key,
            payload=payload['payload'],
            app_id=bound_app,
            branch_leaf_id=active_leaf,
            expected_branch_leaf_id=exp_branch,
            session_version=sess_ver,
            if_match=if_match,
        )
        return {
            **rec.to_dict(),
            'idempotent_replay': replayed,
            'maturity': _honest_maturity(),
        }

    # ── CAP-03: Server-Side Action & HITL Protocol ──────────────────────────

    def list_session_actions(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
    ) -> Dict[str, Any]:
        self._require_owned_live_session(
            caller_tenant_id, caller_principal_id, target_tenant_id, session_id, is_write=False
        )
        items = self.session_action_store.list_actions(
            tenant_id=target_tenant_id,
            owner_principal_id=caller_principal_id,
            session_id=session_id,
        )
        return {
            'session_id': session_id,
            'actions': [a.to_dict() for a in items],
            'maturity': _honest_maturity(),
        }

    def create_session_action(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        payload: Mapping[str, Any],
        *,
        idempotency_key: str,
    ) -> Tuple[Dict[str, Any], bool]:
        _, bound_app, active_leaf, _ = self._require_owned_live_session(
            caller_tenant_id, caller_principal_id, target_tenant_id, session_id, is_write=True
        )
        if 'action_type' not in payload:
            raise SessionActionValidationError('action-type-required')
        action_payload = payload.get('payload', {})
        exp_branch = _validate_optional_branch_leaf(payload.get('expected_branch_leaf_id'))
        rec, replayed = self.session_action_store.create_action(
            tenant_id=target_tenant_id,
            owner_principal_id=caller_principal_id,
            session_id=session_id,
            action_type=payload['action_type'],
            idempotency_key=idempotency_key,
            payload=action_payload,
            app_id=bound_app,
            branch_leaf_id=active_leaf,
            target_id=payload.get('target_id'),
            doc_id=payload.get('doc_id'),
            expected_revision=payload.get('expected_revision'),
            expected_branch_leaf_id=exp_branch,
            requires_approval=payload.get('requires_approval', False),
            enforce_sod=payload.get('enforce_sod', False),
            ttl_seconds=payload.get('ttl_seconds'),
        )
        return (
            {
                **rec.to_dict(),
                'idempotent_replay': replayed,
                'maturity': _honest_maturity(),
            },
            replayed,
        )

    def get_session_action_approval_view(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        action_id: str,
    ) -> Dict[str, Any]:
        """Minimal redacted SoD approver view (NEVER exposes full session messages or raw payload)."""
        c_tenant = _validate_identifier(caller_tenant_id, 'caller_tenant_id')
        c_principal = _validate_identifier(caller_principal_id, 'caller_principal_id')
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        sid = _validate_identifier(session_id, 'session_id')
        if c_tenant != t_tenant:
            raise PermissionError('cross-tenant-access-denied')
        self._enforce_tenant_lifecycle(t_tenant, is_write=False)

        rec = self.session_action_store.get_action(
            tenant_id=t_tenant,
            session_id=sid,
            action_id=validate_action_id(action_id),
        )
        if rec is None:
            raise SessionActionNotFoundError('action-not-found')
        if not self._is_session_alive_unowned(t_tenant, rec.owner_principal_id, sid):
            raise SessionActionErasedError('session-erased')
        if c_principal != rec.owner_principal_id:
            if not (rec.enforce_sod and self._caller_has_sod_approver_permission(t_tenant, c_principal)):
                raise SessionActionForbiddenError('action-approval-view-denied')
        else:
            eff_rbac = self._effective_tenant_rbac(t_tenant)
            if eff_rbac is not None:
                perms = eff_rbac.permissions_for(tenant_id=t_tenant, principal_id=c_principal)
                if 'agent:grant:read' not in perms and 'agent:turn:execute' not in perms:
                    raise PermissionError('rbac-permission-denied:agent:grant:read')
        return {**rec.to_approval_view(), 'maturity': _honest_maturity()}

    def approve_session_action(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        action_id: str,
        payload: Mapping[str, Any],
    ) -> Dict[str, Any]:
        c_tenant = _validate_identifier(caller_tenant_id, 'caller_tenant_id')
        c_principal = _validate_identifier(caller_principal_id, 'caller_principal_id')
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        sid = _validate_identifier(session_id, 'session_id')
        if c_tenant != t_tenant:
            raise PermissionError('cross-tenant-access-denied')
        self._enforce_tenant_lifecycle(t_tenant, is_write=True)

        existing = self.session_action_store.get_action(
            tenant_id=t_tenant, session_id=sid, action_id=validate_action_id(action_id)
        )
        if existing is None:
            raise SessionActionNotFoundError('action-not-found')
        if not self._is_session_alive_unowned(t_tenant, existing.owner_principal_id, sid):
            raise SessionActionErasedError('session-erased')

        allow_sod = self._caller_has_sod_approver_permission(t_tenant, c_principal)
        if not existing.enforce_sod:
            # Non-SoD: only session owner with `agent:turn:execute` may approve
            eff_rbac = self._effective_tenant_rbac(t_tenant)
            if eff_rbac is not None:
                perms = eff_rbac.permissions_for(tenant_id=t_tenant, principal_id=c_principal)
                if 'agent:turn:execute' not in perms:
                    raise PermissionError('rbac-permission-denied:agent:turn:execute')

        reason = payload.get('reason', '') if isinstance(payload, Mapping) else ''
        if not isinstance(reason, str):
            raise SessionActionValidationError('action-invalid-reason')
        rec, raw_token = self.session_action_store.approve_action(
            tenant_id=t_tenant,
            session_id=sid,
            action_id=action_id,
            approver_principal_id=c_principal,
            allow_cross_principal_sod=allow_sod,
            reason=reason,
        )
        # Plaintext `approval_token` is returned ONCE here and never stored or retrievable again.
        return {
            **(rec.to_approval_view() if c_principal != rec.owner_principal_id else rec.to_dict()),
            'approval_token': raw_token,
            'maturity': _honest_maturity(),
        }

    def reject_session_action(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        action_id: str,
        payload: Mapping[str, Any],
    ) -> Dict[str, Any]:
        c_tenant = _validate_identifier(caller_tenant_id, 'caller_tenant_id')
        c_principal = _validate_identifier(caller_principal_id, 'caller_principal_id')
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        sid = _validate_identifier(session_id, 'session_id')
        if c_tenant != t_tenant:
            raise PermissionError('cross-tenant-access-denied')
        self._enforce_tenant_lifecycle(t_tenant, is_write=True)

        existing = self.session_action_store.get_action(
            tenant_id=t_tenant, session_id=sid, action_id=validate_action_id(action_id)
        )
        if existing is None:
            raise SessionActionNotFoundError('action-not-found')
        if not self._is_session_alive_unowned(t_tenant, existing.owner_principal_id, sid):
            raise SessionActionErasedError('session-erased')
        allow_sod = self._caller_has_sod_approver_permission(t_tenant, c_principal)
        if c_principal == existing.owner_principal_id:
            eff_rbac = self._effective_tenant_rbac(t_tenant)
            if eff_rbac is not None:
                perms = eff_rbac.permissions_for(tenant_id=t_tenant, principal_id=c_principal)
                if 'agent:turn:execute' not in perms:
                    raise PermissionError('rbac-permission-denied:agent:turn:execute')
        reason = payload.get('reason', '') if isinstance(payload, Mapping) else ''
        if not isinstance(reason, str):
            raise SessionActionValidationError('action-invalid-reason')
        rec = self.session_action_store.reject_action(
            tenant_id=t_tenant,
            session_id=sid,
            action_id=action_id,
            actor_principal_id=c_principal,
            allow_cross_principal_sod=allow_sod,
            reason=reason,
        )
        return {
            **(rec.to_approval_view() if c_principal != rec.owner_principal_id else rec.to_dict()),
            'maturity': _honest_maturity(),
        }

    def cancel_session_action(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        action_id: str,
        payload: Mapping[str, Any],
    ) -> Dict[str, Any]:
        c_tenant = _validate_identifier(caller_tenant_id, 'caller_tenant_id')
        c_principal = _validate_identifier(caller_principal_id, 'caller_principal_id')
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        sid = _validate_identifier(session_id, 'session_id')
        if c_tenant != t_tenant:
            raise PermissionError('cross-tenant-access-denied')
        self._enforce_tenant_lifecycle(t_tenant, is_write=True)

        existing = self.session_action_store.get_action(
            tenant_id=t_tenant, session_id=sid, action_id=validate_action_id(action_id)
        )
        if existing is None:
            raise SessionActionNotFoundError('action-not-found')
        if not self._is_session_alive_unowned(t_tenant, existing.owner_principal_id, sid):
            raise SessionActionErasedError('session-erased')
        allow_approver = self._caller_has_sod_approver_permission(t_tenant, c_principal)
        if c_principal == existing.owner_principal_id:
            eff_rbac = self._effective_tenant_rbac(t_tenant)
            if eff_rbac is not None:
                perms = eff_rbac.permissions_for(tenant_id=t_tenant, principal_id=c_principal)
                if 'agent:turn:execute' not in perms:
                    raise PermissionError('rbac-permission-denied:agent:turn:execute')
        reason = payload.get('reason', '') if isinstance(payload, Mapping) else ''
        if not isinstance(reason, str):
            raise SessionActionValidationError('action-invalid-reason')
        rec = self.session_action_store.cancel_action(
            tenant_id=t_tenant,
            session_id=sid,
            action_id=action_id,
            actor_principal_id=c_principal,
            allow_approver_cancel=allow_approver,
            reason=reason,
        )
        return {
            **(rec.to_approval_view() if c_principal != rec.owner_principal_id else rec.to_dict()),
            'maturity': _honest_maturity(),
        }

    def consume_session_action(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        action_id: str,
        payload: Mapping[str, Any],
        *,
        expected_action_type: Optional[str] = None,
        expected_payload_digest: Optional[str] = None,
        expected_target_id: Optional[str] = None,
        require_explicit_approval: bool = False,
    ) -> Dict[str, Any]:
        _, bound_app, active_leaf, _ = self._require_owned_live_session(
            caller_tenant_id, caller_principal_id, target_tenant_id, session_id, is_write=True
        )
        token = payload.get('approval_token') if isinstance(payload, Mapping) else None
        rec = self.session_action_store.consume_action(
            tenant_id=target_tenant_id,
            owner_principal_id=caller_principal_id,
            session_id=session_id,
            action_id=action_id,
            approval_token=token,
            live_app_id=bound_app,
            live_branch_leaf_id=active_leaf,
            expected_action_type=expected_action_type,
            expected_payload_digest=expected_payload_digest,
            expected_target_id=expected_target_id,
            require_explicit_approval=require_explicit_approval,
        )
        return {**rec.to_dict(), 'maturity': _honest_maturity()}

    @staticmethod
    def _effective_turn_tool_names(
        tool_defs: Optional[Sequence[Any]],
        allowed_tools: Optional[Sequence[str]],
    ) -> List[str]:
        """Match `agent_tool_loop` effective tool set: stripped explicit `allowed_tools` if set, else declared `tool_defs`."""
        if allowed_tools is not None:
            if not isinstance(allowed_tools, (list, tuple, set, frozenset)) or not all(
                isinstance(t, str) for t in allowed_tools
            ):
                raise ValueError('agent-invalid-allowed-tools')
            return sorted({t.strip() for t in allowed_tools if t.strip()})
        return sorted(
            {
                str(getattr(td, 'name', '')).strip()
                for td in (tool_defs or ())
                if str(getattr(td, 'name', '')).strip()
            }
        )

    @staticmethod
    def _turn_requires_action_approval(effective_tools: Optional[Sequence[str]]) -> bool:
        raw = os.environ.get('VERONICA_REQUIRE_TURN_ACTION_APPROVAL_TOOLS', '').strip()
        if not raw:
            return False
        configured = {item.strip() for item in raw.split(',') if item.strip()}
        if '*' in configured:
            return True
        return any(str(t).strip() in configured for t in (effective_tools or ()) if str(t).strip())

    def _record_consumed_action_execution_failure(
        self,
        *,
        tenant_id: str,
        session_id: str,
        consumed_action: Optional[Mapping[str, Any]],
        reason: str,
    ) -> None:
        if not isinstance(consumed_action, Mapping):
            return
        aid = consumed_action.get('action_id')
        if not isinstance(aid, str) or not aid:
            return
        safe_reason = str(reason or 'execution-failed').strip()[:128]
        try:
            self.session_action_store.mark_action_execution_failed(
                tenant_id=tenant_id,
                session_id=session_id,
                action_id=aid,
                reason=safe_reason,
            )
        except Exception as exc:
            logger.error(
                'wave2 action execution_failed recording failed tenant=%s session=%s action=%s err_type=%s',
                tenant_id,
                session_id,
                aid,
                type(exc).__name__,
            )

    @staticmethod
    def _compute_turn_approval_digest(
        *,
        model: str,
        work_order_id: Any,
        message: Any,
        allowed_tools: Optional[Sequence[str]],
    ) -> str:
        msg_str = message if isinstance(message, str) else ''
        return compute_canonical_digest(
            {
                'model': str(model or ''),
                'work_order_id': str(work_order_id or ''),
                'message_sha256': hashlib.sha256(msg_str.encode('utf-8')).hexdigest(),
                'allowed_tools': sorted({str(t).strip() for t in (allowed_tools or ()) if str(t).strip()}),
            }
        )

    @staticmethod
    def _compute_handoff_approval_digest(
        *,
        revision_ids: Sequence[str],
        title: str,
        plain_text: str,
        ttl_seconds: int,
    ) -> str:
        return compute_canonical_digest(
            {
                'revision_ids': list(revision_ids),
                'title': title,
                'plain_text': plain_text,
                'ttl_seconds': int(ttl_seconds),
            }
        )

    def _consume_optional_action_approval(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        payload: Mapping[str, Any],
        *,
        expected_action_type: str,
        expected_payload_digest: str,
        expected_target_id: Optional[str] = None,
        required: bool = False,
    ) -> Optional[Dict[str, Any]]:
        """Atomically verify & consume `payload['action_approval']` bound to exact type, target & payload digest."""
        raw = payload.get('action_approval')
        if raw is None:
            if required:
                raise SessionActionForbiddenError('action-approval-required')
            return None
        if not isinstance(raw, Mapping):
            raise SessionActionValidationError('action-approval-invalid')
        action_id = raw.get('action_id')
        if not isinstance(action_id, str):
            raise SessionActionValidationError('action-approval-missing-action-id')
        return self.consume_session_action(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            session_id,
            action_id,
            {'approval_token': raw.get('approval_token')},
            expected_action_type=expected_action_type,
            expected_payload_digest=expected_payload_digest,
            expected_target_id=expected_target_id,
            require_explicit_approval=required,
        )

    # ── CAP-14: Isolated External Media Handoff ─────────────────────────────

    def _resolve_live_handoff_policy(self, tenant_id: str, app_id: Optional[str]) -> Any:
        policy, _, _, _, _ = self.preview_service.governance.resolve_effective_policy(tenant_id, app_id=app_id)
        return policy

    def list_session_media_handoffs(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
    ) -> Dict[str, Any]:
        self._require_owned_live_session(
            caller_tenant_id, caller_principal_id, target_tenant_id, session_id, is_write=False
        )
        items = self.media_handoff_store.list_handoffs(
            tenant_id=target_tenant_id,
            owner_principal_id=caller_principal_id,
            session_id=session_id,
        )
        return {
            'session_id': session_id,
            'handoffs': [h.to_tenant_dict() for h in items],
            'maturity': _honest_maturity(),
        }

    def create_session_media_handoff(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        payload: Mapping[str, Any],
    ) -> Dict[str, Any]:
        _, bound_app, _, _ = self._require_owned_live_session(
            caller_tenant_id, caller_principal_id, target_tenant_id, session_id, is_write=True
        )
        ttl_raw = payload.get('ttl_seconds', DEFAULT_HANDOFF_TTL_SECONDS)
        if type(ttl_raw) is not int or not (MIN_HANDOFF_TTL_SECONDS <= ttl_raw <= MAX_HANDOFF_TTL_SECONDS):
            raise MediaHandoffError(400, 'handoff-invalid-ttl')

        # Enforce full default-closed outbound sharing policy (P0-04)
        policy = self._resolve_live_handoff_policy(target_tenant_id, bound_app)
        eff_max_file_bytes, eff_max_total_bytes, eff_max_active = enforce_handoff_outbound_policy(
            policy, ttl_seconds=ttl_raw
        )

        # Fast-fail pre-check before reading artifact bytes (re-verified atomically under lock below)
        active_preview_shares = self.preview_share_service.count_active_shares(tenant_id=target_tenant_id)
        if (
            active_preview_shares + self.media_handoff_store.count_active_for_tenant(tenant_id=target_tenant_id)
            >= eff_max_active
        ):
            raise MediaHandoffError(403, 'handoff-active-quota-exceeded')

        title_raw = payload.get('title', '')
        if not isinstance(title_raw, str) or len(title_raw.strip()) > MAX_TITLE_CHARS:
            raise MediaHandoffError(400, 'handoff-invalid-title')
        title = title_raw.strip()

        text_raw = payload.get('plain_text', '')
        if not isinstance(text_raw, str) or len(text_raw) > MAX_PLAIN_TEXT_CHARS:
            raise MediaHandoffError(400, 'handoff-invalid-plain-text')

        raw_revs = payload.get('revision_ids')
        if not isinstance(raw_revs, list) or not (1 <= len(raw_revs) <= MAX_HANDOFF_SLOTS):
            raise MediaHandoffError(400, 'handoff-invalid-revision-ids')
        seen_revs: set[str] = set()
        revision_ids: List[str] = []
        for rev in raw_revs:
            if not isinstance(rev, str) or '..' in rev or not REVISION_ID_RE.match(rev.strip()):
                raise MediaHandoffError(400, 'handoff-invalid-revision-id')
            clean = rev.strip()
            if clean in seen_revs:
                raise MediaHandoffError(400, 'handoff-duplicate-revision-id')
            seen_revs.add(clean)
            revision_ids.append(clean)

        # Verify every slot belongs to active-branch verified ArtifactDelivery & passes PNG/JPEG + policy size caps
        catalog_res = self.session_artifacts(caller_tenant_id, caller_principal_id, target_tenant_id, session_id)
        by_rev: Dict[str, Dict[str, Any]] = {
            row['revision_id']: row
            for row in (catalog_res.get('artifacts') or ())
            if isinstance(row, dict) and isinstance(row.get('revision_id'), str)
        }
        slots_to_persist: List[Dict[str, Any]] = []
        total_bytes = 0
        for idx, rev in enumerate(revision_ids, 1):
            cat_row = by_rev.get(rev)
            if cat_row is None or cat_row.get('status') != 'available':
                raise MediaHandoffError(404, f'handoff-revision-unavailable:{rev}')
            if cat_row.get('acceptance') != 'passed':
                raise MediaHandoffError(403, 'handoff-revision-not-accepted')
            rep = str(cat_row.get('representation') or '')
            if rep not in ALLOWED_HANDOFF_REPRESENTATIONS:
                raise MediaHandoffError(415, 'handoff-unsupported-media-type')
            meta, raw_bytes = self.session_artifacts(
                caller_tenant_id, caller_principal_id, target_tenant_id, session_id, revision=rev, action='content'
            )
            data = bytes(raw_bytes)
            if len(data) > eff_max_file_bytes:
                raise MediaHandoffError(413, 'handoff-media-too-large')
            total_bytes += len(data)
            if total_bytes > eff_max_total_bytes:
                raise MediaHandoffError(413, 'handoff-total-media-too-large')
            mime, ext = verify_handoff_image_bytes(data, rep)
            sha_hex = hashlib.sha256(data).hexdigest()
            if meta.get('sha256') and str(meta['sha256']) != sha_hex:
                raise MediaHandoffError(409, 'handoff-media-digest-drift')
            slots_to_persist.append(
                {
                    'slot_index': idx,
                    'filename': f'{idx:02d}.{ext}',
                    'revision_id': rev,
                    'entry_id': str(cat_row.get('entry_id') or ''),
                    'sha256': sha_hex,
                    'media_type': mime,
                    'representation': rep,
                    'byte_length': len(data),
                }
            )

        # Atomic shared outbound quota reservation + approval consumption + handoff creation.
        # Runs under the SAME `_outbound_share_quota_lock` used by `PreviewShareService.create_share`
        # so bidirectional sequential and concurrent creates cannot exceed `max_active_shares_per_tenant`
        # and a quota failure NEVER burns an approved action token (P0-04 & P1-01).
        require_approval = os.environ.get('VERONICA_REQUIRE_HANDOFF_ACTION_APPROVAL', '').strip() == '1'
        handoff_digest = self._compute_handoff_approval_digest(
            revision_ids=revision_ids,
            title=title,
            plain_text=text_raw,
            ttl_seconds=ttl_raw,
        )
        with self._outbound_share_quota_lock:
            live_preview_shares = self.preview_share_service.count_active_shares(tenant_id=target_tenant_id)
            remaining_active_quota = eff_max_active - live_preview_shares
            if (
                remaining_active_quota <= 0
                or self.media_handoff_store.count_active_for_tenant(tenant_id=target_tenant_id) >= remaining_active_quota
            ):
                raise MediaHandoffError(403, 'handoff-active-quota-exceeded')

            consumed_action = self._consume_optional_action_approval(
                caller_tenant_id,
                caller_principal_id,
                target_tenant_id,
                session_id,
                payload,
                expected_action_type='handoff.create',
                expected_payload_digest=handoff_digest,
                expected_target_id=session_id,
                required=require_approval,
            )

            try:
                rec, raw_token = self.media_handoff_store.create_handoff(
                    tenant_id=target_tenant_id,
                    owner_principal_id=caller_principal_id,
                    session_id=session_id,
                    app_id=bound_app,
                    title=title,
                    plain_text=text_raw,
                    ttl_seconds=ttl_raw,
                    max_active_for_tenant=remaining_active_quota,
                    slots=slots_to_persist,
                )
            except BaseException as exc:
                err_code = exc.code if isinstance(exc, MediaHandoffError) else type(exc).__name__
                self._record_consumed_action_execution_failure(
                    tenant_id=target_tenant_id,
                    session_id=session_id,
                    consumed_action=consumed_action,
                    reason=f'handoff-create-failed:{err_code}',
                )
                raise
        out = {
            **rec.to_tenant_dict(),
            'handoff_token': raw_token,
            'public_path': f'/p/{raw_token}',
            'maturity': _honest_maturity(),
        }
        if consumed_action is not None:
            out['consumed_action_id'] = consumed_action['action_id']
        return out

    def revoke_session_media_handoff(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        handoff_id: str,
        payload: Mapping[str, Any],
    ) -> Dict[str, Any]:
        self._require_owned_live_session(
            caller_tenant_id, caller_principal_id, target_tenant_id, session_id, is_write=True
        )
        reason = payload.get('reason', 'user-revoked') if isinstance(payload, Mapping) else 'user-revoked'
        if not isinstance(reason, str):
            raise MediaHandoffError(400, 'handoff-invalid-reason')
        rec = self.media_handoff_store.revoke_handoff(
            tenant_id=target_tenant_id,
            owner_principal_id=caller_principal_id,
            session_id=session_id,
            handoff_id=handoff_id,
            reason=reason,
        )
        return {**rec.to_tenant_dict(), 'maturity': _honest_maturity()}

    def confirm_session_media_handoff(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        handoff_id: str,
    ) -> Dict[str, Any]:
        self._require_owned_live_session(
            caller_tenant_id, caller_principal_id, target_tenant_id, session_id, is_write=True
        )
        rec = self.media_handoff_store.confirm_handoff(
            tenant_id=target_tenant_id,
            owner_principal_id=caller_principal_id,
            session_id=session_id,
            handoff_id=handoff_id,
        )
        return {**rec.to_tenant_dict(), 'maturity': _honest_maturity()}

    def _assert_public_handoff_live_governance(self, rec: Any) -> None:
        try:
            self._enforce_tenant_lifecycle(rec.tenant_id, is_write=True)
        except (TenantSuspendedError, TenantArchivedError) as exc:
            raise MediaHandoffError(403, 'handoff-tenant-inactive') from exc
        if not self._is_session_alive_unowned(rec.tenant_id, rec.owner_principal_id, rec.session_id):
            raise MediaHandoffError(410, 'handoff-session-erased')
        policy = self._resolve_live_handoff_policy(rec.tenant_id, rec.app_id)
        eff_max_file, eff_max_total, _ = enforce_handoff_outbound_policy(policy)
        if int(rec.total_source_bytes) > eff_max_total:
            raise MediaHandoffError(403, 'handoff-policy-total-size-exceeded')
        if any(int(slot.byte_length) > eff_max_file for slot in rec.slots):
            raise MediaHandoffError(403, 'handoff-policy-file-size-exceeded')

    def get_public_media_handoff(self, token: str) -> Dict[str, Any]:
        rec = self.media_handoff_store.get_by_public_token(token)
        if rec is None:
            raise MediaHandoffError(404, 'handoff-not-found')
        self._assert_public_handoff_live_governance(rec)
        if rec.status == 'revoked':
            raise MediaHandoffError(403, 'handoff-revoked')
        if rec.status == 'expired':
            raise MediaHandoffError(410, 'handoff-expired')
        return rec.to_public_dict()

    def prepare_public_media_handoff(self, token: str) -> Dict[str, Any]:
        peek = self.media_handoff_store.get_by_public_token(token)
        if peek is None:
            raise MediaHandoffError(404, 'handoff-not-found')
        self._assert_public_handoff_live_governance(peek)
        rec, media_entries = self.media_handoff_store.prepare_by_public_token(token)
        return {
            **rec.to_public_dict(),
            'media': media_entries,
        }

    def fetch_public_handoff_media(
        self,
        *,
        cap_token: str,
        filename: str,
        is_head: bool,
        range_header: Optional[str] = None,
    ) -> Tuple[str, bytes, str, int]:
        # 1. Peek without debiting so inactive tenants, revoked policies, erased sessions, or bad Range fail cleanly
        peek_handoff, peek_slot = self.media_handoff_store.peek_media_cap(
            cap_token=cap_token,
            filename=filename,
        )
        self._assert_public_handoff_live_governance(peek_handoff)
        if not is_head and range_header:
            kind, _, _ = parse_single_byte_range(range_header, peek_slot.byte_length)
            if kind == 'unsatisfiable':
                return peek_slot.media_type, b'', peek_slot.sha256, peek_slot.byte_length

        # 2. Atomically debit parent-bound slot fetch count & total egress bytes inside DB transaction
        handoff, slot = self.media_handoff_store.resolve_and_debit_media_cap(
            cap_token=cap_token,
            filename=filename,
            debit_bytes=peek_slot.byte_length,
            is_head=is_head,
        )

        # 3. Re-resolve live ArtifactDelivery bytes & verify exact content digest + PNG/JPEG magic
        try:
            meta, raw_bytes = self.session_artifacts(
                handoff.tenant_id,
                handoff.owner_principal_id,
                handoff.tenant_id,
                handoff.session_id,
                revision=slot.revision_id,
                action='content',
            )
        except (FileNotFoundError, KeyError, PermissionError) as exc:
            raise MediaHandoffError(404, 'handoff-source-artifact-unavailable') from exc

        data = bytes(raw_bytes)
        actual_sha = hashlib.sha256(data).hexdigest()
        if actual_sha != slot.sha256 or len(data) != slot.byte_length:
            raise MediaHandoffError(409, 'handoff-media-integrity-mismatch')
        mime, _ = verify_handoff_image_bytes(data, slot.representation)
        return mime, data, actual_sha, len(data)

    # ── BP03R2 Erasure Cascade ──────────────────────────────────────────────

    def _erase_wave2_session_state(
        self,
        tenant_id: str,
        session_id: str,
        *,
        reason: str = 'session-erased',
    ) -> Dict[str, Any]:
        """Atomically write erasure barriers & purge CAP-03 / CAP-14 rows with explicit observability."""
        try:
            sa_rep = self.session_action_store.erase_session(
                tenant_id=tenant_id,
                session_id=session_id,
                reason=reason,
            ).to_dict()
        except Exception as exc:
            sa_rep = {
                'ok': False,
                'barrier_written': False,
                'purged_documents': 0,
                'purged_idempotency': 0,
                'purged_actions': 0,
                'error': f'store-error:{type(exc).__name__}',
            }
        try:
            mh_rep = self.media_handoff_store.erase_session(
                tenant_id=tenant_id,
                session_id=session_id,
                reason=reason,
            ).to_dict()
        except Exception as exc:
            mh_rep = {
                'ok': False,
                'barrier_written': False,
                'purged_handoffs': 0,
                'purged_slots': 0,
                'purged_caps': 0,
                'error': f'store-error:{type(exc).__name__}',
            }
        return {
            'session_actions': sa_rep,
            'media_handoffs': mh_rep,
            'barriers_written': bool(sa_rep.get('barrier_written') and mh_rep.get('barrier_written')),
            'physical_cleanup_complete': bool(sa_rep.get('ok') and mh_rep.get('ok')),
        }
