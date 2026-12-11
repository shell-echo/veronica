"""Tests for BP01 Conversation Authority ConversationStore (B06 conversation_v1 & conversation_governance_v1)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
import hashlib
import hmac
from pathlib import Path
import secrets
import sqlite3
import sys
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

SOURCE_INPUTS = Path(__file__).resolve().parents[2]
if str(SOURCE_INPUTS) not in sys.path:
    sys.path.insert(0, str(SOURCE_INPUTS))

from data_handling_r36 import common as dhc
from data_handling_r36 import handling_store as dhs
from evidence_trust_r36.authenticated_inline import VerificationFrame
from evidence_trust_r36.current_verification import (
    AuthorizationObservation,
    HandlingObservation,
    ReadRequest,
)
from evidence_trust_r36.model import Evidence, Ref, TrustCut, TrustPolicy, proof_message
from evidence_trust_r36.policy_store import Change, PolicyStore
from memory_r36 import conversation_store as cs


def _ref(owner: str, identity: str, revision: str = '1') -> Ref:
    raw = f'{owner}|{identity}|{revision}'.encode('utf-8')
    return Ref(owner, identity, revision, 'sha256:' + hashlib.sha256(raw).hexdigest())


class ConversationStoreTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.db_path = self.root / 'bp01_conversation.sqlite'

        self.scope = _ref('BP01 Conversation Scope', 'conv-scope-1')
        self.authority = _ref(cs.CONVERSATION_OWNER, 'bp01-conv-auth-1')
        self.bp03_issuer = _ref(dhc.BP03_AUTH_OWNER, 'bp03-issuer-1')
        self.privacy_auth = _ref(dhs.PRIVACY_OWNER, 'bp03r2-priv-auth-1')
        self.lineage = dhc.DataLineage(
            _ref(dhc.LINEAGE_OWNER, 'biz-1'),
            _ref(dhc.LINEAGE_OWNER, 'client-1'),
            _ref(dhc.LINEAGE_OWNER, 'tenant-1'),
            _ref(dhc.LINEAGE_OWNER, 'principal-1'),
        )
        self.other_lineage = dhc.DataLineage(
            _ref(dhc.LINEAGE_OWNER, 'biz-2'),
            _ref(dhc.LINEAGE_OWNER, 'client-2'),
            _ref(dhc.LINEAGE_OWNER, 'tenant-2'),
            _ref(dhc.LINEAGE_OWNER, 'principal-2'),
        )
        self.keys = {}
        self.seq = 0
        self.store = cs.ConversationStore(
            self.db_path, scope=self.scope, authority=self.authority, lineage=self.lineage, create=True,
        )

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        secret = self.keys.get((request.evidence.scope, key))
        if secret is None or method != 'fixture-hmac-sha256':
            return False
        return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)

    def make_frame(self, *, artifact, artifact_class, issuer, execution, purpose, reader=None, now=20):
        self.seq += 1
        uid = f'cs{self.seq}'
        db = sqlite3.connect(':memory:', isolation_level=None)
        self.addCleanup(db.close)
        policy_actor = _ref('BP05 Evidence Trust Authority', f'actor-{uid}')
        bp03_policy = _ref(dhc.BP03_AUTH_OWNER, f'bp03-{uid}')
        key = _ref('Fixture Key Custodian', f'key-{uid}')
        secret = secrets.token_bytes(32)
        policy = TrustPolicy(
            _ref('BP05 Evidence Trust Authority', f'pol-{uid}'),
            artifact_class, purpose, issuer, 'fixture-hmac-sha256',
            key, _ref('Fixture Key Custodian', f'ver-{uid}'), bp03_policy,
            _ref('BP05 Evidence Trust Authority', 'rev-rule'), 0, 100_000,
        )
        pstore = PolicyStore(db, identity=f'pol-{uid}', artifact_class=artifact_class, authority=policy_actor, create=True)
        change = Change('issue', 'issue', policy, None, 0, policy_actor, _ref('Fixture Auth', f'iss-{uid}'), bp03_policy)
        cp = pstore.apply(selected=change, observed=change).checkpoint
        evidence = Evidence(artifact, artifact_class, issuer, self.authority, self.scope, execution, purpose)
        req = ReadRequest(
            _ref('Fixture Runner', f'req-{uid}'),
            self.authority if reader is None else reader,
            self.lineage.principal,
            'verify-artifact-proof', purpose, 'proof-projection', 'local-runner',
            _ref('BP05 Assessment Environment Authority', 'env'),
            evidence, policy.verification, cp,
        )
        handling = HandlingObservation(_ref('Data Handling Authority', f'h-{uid}'), req, now, now + 5, 'allowed')
        authz = AuthorizationObservation(_ref(dhc.BP03_AUTH_OWNER, f'a-{uid}'), req, handling.reference, bp03_policy, now, now + 5, 'allowed')
        cut = TrustCut(policy.reference, policy.issuer, policy.key, policy.verification, bp03_policy,
                       policy.revocation, now, now + 5, 'current', 'current', 'allowed')
        tag = hmac.digest(secret, proof_message(policy, evidence), 'sha256')
        self.keys[(policy.scope, policy.key)] = secret
        return VerificationFrame(pstore, policy, evidence, evidence, cut, tag, req, handling, handling, authz, authz)

    def auth_pair(self, cmd, purpose, now=20):
        auth = dhc.seal_record(
            dhc.ActionAuthorization(
                _ref(dhc.BP03_AUTH_OWNER, 'auth-' + cmd.reference.identity),
                self.bp03_issuer, cmd.reference, self.lineage, now, now + 50, 'allowed',
            ),
            cs.CONVERSATION_FORMAT,
        )
        frame = self.make_frame(
            artifact=auth.reference, artifact_class=cs.CONVERSATION_AUTH_CLASS,
            issuer=self.bp03_issuer, execution=cmd.reference, purpose=purpose, now=now,
        )
        return auth, frame

    def make_privacy_decision(self, *, outcome='permitted', revoked=False, valid_from=10, expires_at=100,
                              purpose='conversation-read', lineage=None, identity='priv-dec-1',
                              subject_ref=None):
        lin = self.lineage if lineage is None else lineage
        return dhc.seal_record(
            dhs.PrivacyAccessDecision(
                reference=_ref(dhs.PRIVACY_OWNER, identity),
                decision_identity=identity,
                subject_ref=_ref('Subject Owner', 'conv-subj-1') if subject_ref is None else subject_ref,
                purpose=purpose,
                consent_ref=_ref(dhs.CONSENT_OWNER, 'consent-1'),
                handling_ref=_ref(dhc.HANDLING_OWNER, 'dh-1'),
                lineage=lin,
                outcome=outcome,
                valid_from=valid_from,
                expires_at=expires_at,
                revoked=revoked,
                revocation_reason='revoked-by-owner' if revoked else None,
                previous_ref=None,
                source_command_ref=_ref(dhs.PRIVACY_OWNER, 'cmd-' + identity),
            ),
            dhs.PRIVACY_FORMAT,
        )

    def test_open_append_govern_read_b13_guards_idempotency_and_reopen(self):
        # 1. Open conversation
        c_open = dhc.seal_record(
            cs.OpenConversationCommand(
                reference=_ref(cs.CONVERSATION_OWNER, 'cmd-open-1'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                conversation_identity='conv-1',
                work_order_ref=_ref('BP01 Execution Authority', 'wo-1'),
                subject_ref=_ref('Subject Owner', 'conv-subj-1'),
                request='req-open-1', issued_at=20,
            ),
            cs.CONVERSATION_FORMAT,
        )
        a_open, f_open = self.auth_pair(c_open, cs.OPEN_CONVERSATION_PURPOSE, now=20)
        r_open = self.store.open_conversation(
            selected=c_open, observed=c_open, authorization=a_open, auth_frame=f_open,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        self.assertEqual(r_open.entity.turn_count, 0)
        self.assertFalse(r_open.historical)
        self.assertFalse(r_open.memory_record_mutated or r_open.privacy_policy_issued or r_open.execution_mutated or r_open.billing_settled)

        # Idempotent replay returns historical=True
        r_open_replay = self.store.open_conversation(
            selected=c_open, observed=c_open, authorization=a_open, auth_frame=f_open,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        self.assertEqual(r_open_replay, replace(r_open, historical=True))

        # Negative boundary flags are init=False (cannot be overridden via replace)
        with self.assertRaises((ValueError, TypeError)):
            replace(r_open, memory_record_mutated=True)

        # Conflicting request payload fails closed
        c_open_conflict = dhc.seal_record(
            cs.OpenConversationCommand(
                reference=_ref(cs.CONVERSATION_OWNER, 'cmd-open-conflict'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                conversation_identity='conv-other',
                work_order_ref=_ref('BP01 Execution Authority', 'wo-1'),
                subject_ref=_ref('Subject Owner', 'conv-subj-1'),
                request='req-open-1', issued_at=20,
            ),
            cs.CONVERSATION_FORMAT,
        )
        ac_c, fc_c = self.auth_pair(c_open_conflict, cs.OPEN_CONVERSATION_PURPOSE, now=20)
        with self.assertRaisesRegex(ValueError, 'conversation-request-conflict'):
            self.store.open_conversation(
                selected=c_open_conflict, observed=c_open_conflict, authorization=ac_c, auth_frame=fc_c,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            )

        # Cross-lineage lineage_ref fails closed on write
        with self.assertRaisesRegex(ValueError, 'conversation-lineage-mismatch'):
            self.store.open_conversation(
                selected=c_open, observed=c_open, authorization=a_open, auth_frame=f_open,
                lineage_ref=self.other_lineage.principal, now=20, verify=self.verify,
            )

        # Tampered auth_frame tag fails closed
        bad_tag = bytes([f_open.tag[0] ^ 0xFF]) + f_open.tag[1:]
        with self.assertRaisesRegex(ValueError, 'evidence-proof-unverified'):
            self.store.open_conversation(
                selected=c_open, observed=c_open, authorization=a_open,
                auth_frame=replace(f_open, tag=bad_tag),
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            )

        # Vector Store / Search Index / Search Projection cannot substitute MemorySourceCut
        for bad_owner in ('Vector Store', 'Search Index', 'Search Projection'):
            bad_turn = dhc.seal_record(
                cs.AppendConversationTurnCommand(
                    reference=_ref(cs.CONVERSATION_OWNER, f'cmd-turn-bad-{bad_owner.split()[0].lower()}'),
                    scope=self.scope, authority=self.authority, lineage=self.lineage,
                    conversation_identity='conv-1', expected_previous=r_open.entity.reference,
                    turn_identity=f'turn-bad-{bad_owner.split()[0].lower()}', role='user',
                    content_ref=_ref('Content Store', 'msg-1'),
                    source_cut_ref=_ref(bad_owner, 'vec-hit-1'),
                    request=f'req-turn-bad-{bad_owner.split()[0].lower()}', issued_at=21,
                ),
                cs.CONVERSATION_FORMAT,
            )
            ab, fb = self.auth_pair(bad_turn, cs.APPEND_TURN_PURPOSE, now=21)
            with self.assertRaisesRegex(ValueError, 'conversation-command-scope'):
                self.store.append_turn(
                    selected=bad_turn, observed=bad_turn, authorization=ab, auth_frame=fb,
                    lineage_ref=self.lineage.principal, now=21, verify=self.verify,
                )

        # Time regression fails closed
        c_turn_past = dhc.seal_record(
            cs.AppendConversationTurnCommand(
                reference=_ref(cs.CONVERSATION_OWNER, 'cmd-turn-past'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                conversation_identity='conv-1', expected_previous=r_open.entity.reference,
                turn_identity='turn-past', role='user',
                content_ref=_ref('Content Store', 'msg-1'),
                source_cut_ref=_ref('BP01 Context Authority', 'cut-1'),
                request='req-turn-past', issued_at=19,
            ),
            cs.CONVERSATION_FORMAT,
        )
        ap, fp = self.auth_pair(c_turn_past, cs.APPEND_TURN_PURPOSE, now=20)
        with self.assertRaisesRegex(ValueError, 'conversation-time-regression'):
            self.store.append_turn(
                selected=c_turn_past, observed=c_turn_past, authorization=ap, auth_frame=fp,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            )

        # 2. Valid turn append with exact MemorySourceCut
        c_turn = dhc.seal_record(
            cs.AppendConversationTurnCommand(
                reference=_ref(cs.CONVERSATION_OWNER, 'cmd-turn-1'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                conversation_identity='conv-1', expected_previous=r_open.entity.reference,
                turn_identity='turn-1', role='user',
                content_ref=_ref('Content Store', 'msg-1'),
                source_cut_ref=_ref('BP01 Context Authority', 'cut-1'),
                request='req-turn-1', issued_at=21,
            ),
            cs.CONVERSATION_FORMAT,
        )
        at, ft = self.auth_pair(c_turn, cs.APPEND_TURN_PURPOSE, now=21)
        r_turn = self.store.append_turn(
            selected=c_turn, observed=c_turn, authorization=at, auth_frame=ft,
            lineage_ref=self.lineage.principal, now=21, verify=self.verify,
        )
        self.assertEqual(r_turn.entity.turn_count, 1)
        self.assertEqual(r_turn.entity.reference.revision, '2')

        # 3. B13 PrivacyAccessDecision negative guards: denied / unresolved / revoked / expired / wrong purpose / cross-lineage
        for label, priv_kwargs, expected_err in (
            ('denied', dict(outcome='denied', identity='priv-denied'), 'conversation-privacy-blocks-read'),
            ('unresolved', dict(outcome='unresolved', identity='priv-unres'), 'conversation-privacy-blocks-read'),
            ('revoked', dict(outcome='permitted', revoked=True, identity='priv-rev'), 'conversation-privacy-blocks-read'),
            ('expired', dict(outcome='permitted', valid_from=5, expires_at=20, identity='priv-exp'), 'conversation-privacy-blocks-read'),
            ('wrong-purpose', dict(outcome='permitted', purpose='other-purpose', identity='priv-purp'), 'conversation-privacy-blocks-read'),
            ('cross-lineage', dict(outcome='permitted', lineage=self.other_lineage, identity='priv-lin'), 'conversation-privacy-input'),
            ('cross-subject', dict(outcome='permitted', subject_ref=_ref('Subject Owner', 'other-subj'), identity='priv-subj'), 'conversation-privacy-subject-mismatch'),
        ):
            priv = self.make_privacy_decision(**priv_kwargs)
            g_cmd = dhc.seal_record(
                cs.GovernConversationReadCommand(
                    reference=_ref(cs.CONVERSATION_OWNER, f'cmd-gov-{label}'),
                    scope=self.scope, authority=self.authority, lineage=self.lineage,
                    conversation_identity='conv-1', expected_previous=r_turn.entity.reference,
                    purpose='conversation-read', privacy_decision_ref=priv.reference,
                    request=f'req-gov-{label}', issued_at=22,
                ),
                cs.CONVERSATION_FORMAT,
            )
            ag, fg = self.auth_pair(g_cmd, cs.GOVERN_READ_PURPOSE, now=22)
            pf = self.make_frame(
                artifact=priv.reference, artifact_class=cs.PRIVACY_DECISION_CLASS,
                issuer=self.privacy_auth, execution=g_cmd.reference, purpose=cs.GOVERN_READ_PURPOSE, now=22,
            )
            with self.assertRaisesRegex(ValueError, expected_err, msg=label):
                self.store.govern_conversation_read(
                    selected=g_cmd, observed=g_cmd,
                    privacy_decision=priv, privacy_authority=self.privacy_auth, privacy_frame=pf,
                    authorization=ag, auth_frame=fg, lineage_ref=self.lineage.principal, now=22, verify=self.verify,
                )

        # 4. Permitted active B13 PrivacyAccessDecision succeeds
        priv_ok = self.make_privacy_decision(outcome='permitted', identity='priv-ok')
        g_ok = dhc.seal_record(
            cs.GovernConversationReadCommand(
                reference=_ref(cs.CONVERSATION_OWNER, 'cmd-gov-ok'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                conversation_identity='conv-1', expected_previous=r_turn.entity.reference,
                purpose='conversation-read', privacy_decision_ref=priv_ok.reference,
                request='req-gov-ok', issued_at=22,
            ),
            cs.CONVERSATION_FORMAT,
        )
        ag_ok, fg_ok = self.auth_pair(g_ok, cs.GOVERN_READ_PURPOSE, now=22)
        pf_ok = self.make_frame(
            artifact=priv_ok.reference, artifact_class=cs.PRIVACY_DECISION_CLASS,
            issuer=self.privacy_auth, execution=g_ok.reference, purpose=cs.GOVERN_READ_PURPOSE, now=22,
        )
        r_gov = self.store.govern_conversation_read(
            selected=g_ok, observed=g_ok,
            privacy_decision=priv_ok, privacy_authority=self.privacy_auth, privacy_frame=pf_ok,
            authorization=ag_ok, auth_frame=fg_ok, lineage_ref=self.lineage.principal, now=22, verify=self.verify,
        )
        self.assertEqual(r_gov.entity.last_governed_read_ref, priv_ok.reference)
        self.assertEqual(r_gov.entity.reference.revision, '3')

        # 5. Cold reopen + protected read_current + recover
        reopened = cs.ConversationStore(
            self.db_path, scope=self.scope, authority=self.authority, lineage=self.lineage, create=False,
        )
        reader = _ref('Consumer Authority', 'reader-1')
        rf = self.make_frame(
            artifact=r_gov.entity.reference, artifact_class='conversation-state-current',
            issuer=self.authority, execution=r_gov.entity.reference,
            purpose=cs.READ_CURRENT_PURPOSE, reader=reader, now=23,
        )
        self.assertEqual(
            reopened.read_current(expected=r_gov.entity.reference, frame=rf, reader=reader,
                                  lineage_ref=self.lineage.principal, now=23, verify=self.verify),
            r_gov.entity,
        )
        recf = self.make_frame(
            artifact=r_gov.reference, artifact_class='conversation-history-event',
            issuer=self.authority, execution=g_ok.reference,
            purpose=cs.RECOVER_PURPOSE, reader=reader, now=23,
        )
        # Cross-lineage_ref fails closed on read_current & recover
        with self.assertRaisesRegex(ValueError, 'conversation-lineage-mismatch'):
            reopened.read_current(expected=r_gov.entity.reference, frame=rf, reader=reader,
                                  lineage_ref=self.other_lineage.principal, now=23, verify=self.verify)
        with self.assertRaisesRegex(ValueError, 'conversation-lineage-mismatch'):
            reopened.recover(command=g_ok, expected=r_gov.reference, frame=recf, reader=reader,
                             lineage_ref=self.other_lineage.principal, now=23, verify=self.verify)

        self.assertEqual(
            reopened.recover(command=g_ok, expected=r_gov.reference, frame=recf, reader=reader,
                             lineage_ref=self.lineage.principal, now=23, verify=self.verify),
            replace(r_gov, historical=True),
        )

    def test_concurrent_turn_race_and_on_disk_tamper_fail_closed(self):
        c_open = dhc.seal_record(
            cs.OpenConversationCommand(
                reference=_ref(cs.CONVERSATION_OWNER, 'cmd-open-race'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                conversation_identity='conv-race',
                work_order_ref=_ref('BP01 Execution Authority', 'wo-r'),
                subject_ref=_ref('Subject Owner', 'subj-r'),
                request='req-open-race', issued_at=20,
            ),
            cs.CONVERSATION_FORMAT,
        )
        ao, fo = self.auth_pair(c_open, cs.OPEN_CONVERSATION_PURPOSE, now=20)
        r_open = self.store.open_conversation(
            selected=c_open, observed=c_open, authorization=ao, auth_frame=fo,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )

        barrier = Barrier(2, timeout=5)

        def race(idx):
            local = ConversationStoreTest()
            local.setUp()
            try:
                local.db_path = self.db_path
                local.store = cs.ConversationStore(
                    self.db_path, scope=self.scope, authority=self.authority, lineage=self.lineage, create=False,
                )
                cmd = dhc.seal_record(
                    cs.AppendConversationTurnCommand(
                        reference=_ref(cs.CONVERSATION_OWNER, f'cmd-race-{idx}'),
                        scope=self.scope, authority=self.authority, lineage=self.lineage,
                        conversation_identity='conv-race', expected_previous=r_open.entity.reference,
                        turn_identity=f'turn-race-{idx}', role='user',
                        content_ref=_ref('Content Store', f'msg-{idx}'),
                        source_cut_ref=_ref('BP01 Context Authority', f'cut-{idx}'),
                        request=f'req-race-{idx}', issued_at=21,
                    ),
                    cs.CONVERSATION_FORMAT,
                )
                a, f = local.auth_pair(cmd, cs.APPEND_TURN_PURPOSE, now=21)
                barrier.wait()
                try:
                    return local.store.append_turn(
                        selected=cmd, observed=cmd, authorization=a, auth_frame=f,
                        lineage_ref=self.lineage.principal, now=21, verify=local.verify,
                    ).kind
                except ValueError as exc:
                    return str(exc)
            finally:
                local.doCleanups()

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = tuple(pool.map(race, (1, 2)))
        self.assertCountEqual(outcomes, ('conversation-turn-appended', 'conversation-stale-previous'))

        # Corrupt persisted event payload -> reopen must fail closed
        with closing(sqlite3.connect(self.db_path)) as db:
            db.execute("UPDATE events SET content = X'bad0' WHERE sequence = 1")
            db.commit()
        with self.assertRaisesRegex(ValueError, 'conversation-record-content'):
            cs.ConversationStore(
                self.db_path, scope=self.scope, authority=self.authority, lineage=self.lineage, create=False,
            )


if __name__ == '__main__':
    unittest.main()
