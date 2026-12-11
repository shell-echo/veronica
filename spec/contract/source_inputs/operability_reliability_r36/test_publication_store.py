"""Tests for BP04 Publication Authority PublicationStore (B16 publication_v1 & completion_publication_v1)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
import hashlib
import hmac
from pathlib import Path
import secrets
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

from data_handling_r36 import common as dhc
from evidence_trust_r36.authenticated_inline import VerificationFrame
from evidence_trust_r36.current_verification import (
    AuthorizationObservation,
    HandlingObservation,
    ReadRequest,
)
from evidence_trust_r36.model import Evidence, Ref, TrustCut, TrustPolicy, proof_message
from evidence_trust_r36.policy_store import Change, PolicyStore
from operability_reliability_r36 import publication_store as ps


def _ref(owner: str, identity: str, revision: str = '1') -> Ref:
    raw = f'{owner}|{identity}|{revision}'.encode('utf-8')
    return Ref(owner, identity, revision, 'sha256:' + hashlib.sha256(raw).hexdigest())


class PublicationStoreTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.db_path = self.root / 'bp04_publication.sqlite'

        self.scope = _ref('BP04 Publication Scope', 'pub-scope-1')
        self.authority = _ref(ps.PUBLICATION_OWNER, 'bp04-pub-auth-1')
        self.bp03_issuer = _ref(dhc.BP03_AUTH_OWNER, 'bp03-issuer-1')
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
        self.store = ps.PublicationStore(
            self.db_path, scope=self.scope, authority=self.authority, lineage=self.lineage, create=True,
        )

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        secret = self.keys.get((request.evidence.scope, key))
        if secret is None or method != 'fixture-hmac-sha256':
            return False
        return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)

    def make_frame(self, *, artifact, artifact_class, issuer, execution, purpose, reader=None, now=20):
        self.seq += 1
        uid = f'ps{self.seq}'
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
            ps.PUBLICATION_FORMAT,
        )
        frame = self.make_frame(
            artifact=auth.reference, artifact_class=ps.PUBLICATION_AUTH_CLASS,
            issuer=self.bp03_issuer, execution=cmd.reference, purpose=purpose, now=now,
        )
        return auth, frame

    def test_domain_and_completion_publication_dead_letter_republish_and_guards(self):
        # 1. Generic domain_event publication
        c_pub = dhc.seal_record(
            ps.PublishEventCommand(
                reference=_ref(ps.PUBLICATION_OWNER, 'cmd-pub-1'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                publication_identity='pub-1', publication_kind='domain_event',
                delivery_route='primary_outbox', channel='wo-events',
                source_fact_ref=_ref('BP01 Execution Authority', 'wo-ev-1'),
                completion_fact_ref=None,
                payload_digest='sha256:' + ('a' * 64),
                request='req-pub-1', issued_at=20,
            ),
            ps.PUBLICATION_FORMAT,
        )
        a1, f1 = self.auth_pair(c_pub, ps.PUBLISH_EVENT_PURPOSE, now=20)
        r_pub = self.store.publish_event(
            selected=c_pub, observed=c_pub, authorization=a1, auth_frame=f1,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        self.assertEqual((r_pub.entity.state, r_pub.entity.attempt_count), ('published', 1))
        self.assertFalse(r_pub.historical)
        self.assertFalse(
            r_pub.source_fact_mutated or r_pub.consumer_settled
            or r_pub.operation_authorized or r_pub.billing_settled
        )
        # init=False flags cannot be overridden
        with self.assertRaises((ValueError, TypeError)):
            replace(r_pub, consumer_settled=True)

        # Idempotent replay returns historical=True
        self.assertEqual(
            self.store.publish_event(
                selected=c_pub, observed=c_pub, authorization=a1, auth_frame=f1,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            ),
            replace(r_pub, historical=True),
        )

        # Conflict payload fails closed
        c_conf = dhc.seal_record(
            ps.PublishEventCommand(
                reference=_ref(ps.PUBLICATION_OWNER, 'cmd-pub-conf'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                publication_identity='pub-other', publication_kind='domain_event',
                delivery_route='primary_outbox', channel='wo-events',
                source_fact_ref=_ref('BP01 Execution Authority', 'wo-ev-1'),
                completion_fact_ref=None,
                payload_digest='sha256:' + ('a' * 64),
                request='req-pub-1', issued_at=20,
            ),
            ps.PUBLICATION_FORMAT,
        )
        ac, fc = self.auth_pair(c_conf, ps.PUBLISH_EVENT_PURPOSE, now=20)
        with self.assertRaisesRegex(ValueError, 'publication-request-conflict'):
            self.store.publish_event(
                selected=c_conf, observed=c_conf, authorization=ac, auth_frame=fc,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            )

        # Cross-lineage_ref & tampered frame tag fail closed
        with self.assertRaisesRegex(ValueError, 'publication-lineage-mismatch'):
            self.store.publish_event(
                selected=c_pub, observed=c_pub, authorization=a1, auth_frame=f1,
                lineage_ref=self.other_lineage.principal, now=20, verify=self.verify,
            )
        bad_tag = bytes([f1.tag[0] ^ 0xFF]) + f1.tag[1:]
        with self.assertRaisesRegex(ValueError, 'evidence-proof-unverified'):
            self.store.publish_event(
                selected=c_pub, observed=c_pub, authorization=a1, auth_frame=replace(f1, tag=bad_tag),
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            )

        # Forbidden derived source owner, malformed digest & route/field mismatches fail closed
        for bad_kwargs in (
            dict(
                publication_kind='domain_event', delivery_route='primary_outbox',
                source_fact_ref=_ref('Observation View', 'view-1'), completion_fact_ref=None,
                payload_digest='sha256:' + ('b' * 64), request='req-bad-src',
            ),
            dict(
                publication_kind='domain_event', delivery_route='primary_outbox',
                source_fact_ref=_ref('BP01 Execution Authority', 'wo-ev-2'), completion_fact_ref=None,
                payload_digest='md5:1234', request='req-bad-dg',
            ),
            dict(
                publication_kind='domain_event', delivery_route='dual_route_completion',
                source_fact_ref=_ref('BP01 Execution Authority', 'wo-ev-3'), completion_fact_ref=None,
                payload_digest='sha256:' + ('b' * 64), request='req-bad-route-dom',
            ),
            dict(
                publication_kind='completion_publication', delivery_route='primary_outbox',
                source_fact_ref=_ref('BP01 Workspace Authority', 'ws-1'),
                completion_fact_ref=_ref('BP01 Execution Authority', 'wo-c-1'),
                payload_digest='sha256:' + ('b' * 64), request='req-bad-route-comp',
            ),
            dict(
                publication_kind='completion_publication', delivery_route='dual_route_completion',
                source_fact_ref=_ref('BP01 Workspace Authority', 'ws-1'), completion_fact_ref=None,
                payload_digest='sha256:' + ('b' * 64), request='req-bad-comp-none',
            ),
            dict(
                publication_kind='completion_publication', delivery_route='dual_route_completion',
                source_fact_ref=_ref('BP01 Workspace Authority', 'ws-1'),
                completion_fact_ref=_ref('Cache', 'cache-c-1'),
                payload_digest='sha256:' + ('b' * 64), request='req-bad-comp-owner',
            ),
        ):
            bad_cmd = dhc.seal_record(
                ps.PublishEventCommand(
                    reference=_ref(ps.PUBLICATION_OWNER, 'cmd-' + bad_kwargs['request']),
                    scope=self.scope, authority=self.authority, lineage=self.lineage,
                    publication_identity='pub-bad',
                    publication_kind=bad_kwargs['publication_kind'],
                    delivery_route=bad_kwargs['delivery_route'], channel='wo-events',
                    source_fact_ref=bad_kwargs['source_fact_ref'],
                    completion_fact_ref=bad_kwargs['completion_fact_ref'],
                    payload_digest=bad_kwargs['payload_digest'],
                    request=bad_kwargs['request'], issued_at=20,
                ),
                ps.PUBLICATION_FORMAT,
            )
            ab, fb = self.auth_pair(bad_cmd, ps.PUBLISH_EVENT_PURPOSE, now=20)
            with self.assertRaisesRegex(ValueError, 'publication-command-scope'):
                self.store.publish_event(
                    selected=bad_cmd, observed=bad_cmd, authorization=ab, auth_frame=fb,
                    lineage_ref=self.lineage.principal, now=20, verify=self.verify,
                )

        # 2. Completion publication (dual_route_completion) -> dead_lettered -> republished -> acknowledged
        c_comp = dhc.seal_record(
            ps.PublishEventCommand(
                reference=_ref(ps.PUBLICATION_OWNER, 'cmd-comp-1'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                publication_identity='comp-pub-1', publication_kind='completion_publication',
                delivery_route='dual_route_completion', channel='completion-outbox',
                source_fact_ref=_ref('BP01 Workspace Authority', 'ws-commit-1'),
                completion_fact_ref=_ref('BP01 Execution Authority', 'wo-complete-1'),
                payload_digest='sha256:' + ('b' * 64),
                request='req-comp-1', issued_at=21,
            ),
            ps.PUBLICATION_FORMAT,
        )
        acomp, fcomp = self.auth_pair(c_comp, ps.PUBLISH_EVENT_PURPOSE, now=21)
        r_comp = self.store.publish_event(
            selected=c_comp, observed=c_comp, authorization=acomp, auth_frame=fcomp,
            lineage_ref=self.lineage.principal, now=21, verify=self.verify,
        )

        # Time regression fails closed
        c_dl_past = dhc.seal_record(
            ps.RecordDeliveryAckCommand(
                reference=_ref(ps.PUBLICATION_OWNER, 'cmd-dl-past'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                publication_identity='comp-pub-1', expected_previous=r_comp.entity.reference,
                consumer_ref=_ref('Consumer', 'sub-1'), outcome='dead_lettered',
                reason='timeout', request='req-dl-past', issued_at=20,
            ),
            ps.PUBLICATION_FORMAT,
        )
        apast, fpast = self.auth_pair(c_dl_past, ps.DELIVERY_ACK_PURPOSE, now=21)
        with self.assertRaisesRegex(ValueError, 'publication-time-regression'):
            self.store.record_delivery_ack(
                selected=c_dl_past, observed=c_dl_past, authorization=apast, auth_frame=fpast,
                lineage_ref=self.lineage.principal, now=21, verify=self.verify,
            )

        # Dead-letter -> republish (attempt_count=2) -> acknowledged
        c_dl = dhc.seal_record(
            ps.RecordDeliveryAckCommand(
                reference=_ref(ps.PUBLICATION_OWNER, 'cmd-dl-1'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                publication_identity='comp-pub-1', expected_previous=r_comp.entity.reference,
                consumer_ref=_ref('Consumer', 'sub-1'), outcome='dead_lettered',
                reason='downstream-503', request='req-dl-1', issued_at=22,
            ),
            ps.PUBLICATION_FORMAT,
        )
        adl, fdl = self.auth_pair(c_dl, ps.DELIVERY_ACK_PURPOSE, now=22)
        r_dl = self.store.record_delivery_ack(
            selected=c_dl, observed=c_dl, authorization=adl, auth_frame=fdl,
            lineage_ref=self.lineage.principal, now=22, verify=self.verify,
        )
        self.assertEqual(r_dl.entity.state, 'dead_lettered')

        c_rep = dhc.seal_record(
            ps.RepublishDeadLetterCommand(
                reference=_ref(ps.PUBLICATION_OWNER, 'cmd-rep-1'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                publication_identity='comp-pub-1', expected_previous=r_dl.entity.reference,
                reason='operator-retry', request='req-rep-1', issued_at=23,
            ),
            ps.PUBLICATION_FORMAT,
        )
        arep, frep = self.auth_pair(c_rep, ps.REPUBLISH_PURPOSE, now=23)
        r_rep = self.store.republish_after_dead_letter(
            selected=c_rep, observed=c_rep, authorization=arep, auth_frame=frep,
            lineage_ref=self.lineage.principal, now=23, verify=self.verify,
        )
        self.assertEqual((r_rep.entity.state, r_rep.entity.attempt_count), ('published', 2))

        c_ack = dhc.seal_record(
            ps.RecordDeliveryAckCommand(
                reference=_ref(ps.PUBLICATION_OWNER, 'cmd-ack-1'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                publication_identity='comp-pub-1', expected_previous=r_rep.entity.reference,
                consumer_ref=_ref('Consumer', 'sub-1'), outcome='acknowledged',
                reason='delivered', request='req-ack-1', issued_at=24,
            ),
            ps.PUBLICATION_FORMAT,
        )
        aack, fack = self.auth_pair(c_ack, ps.DELIVERY_ACK_PURPOSE, now=24)
        r_ack = self.store.record_delivery_ack(
            selected=c_ack, observed=c_ack, authorization=aack, auth_frame=fack,
            lineage_ref=self.lineage.principal, now=24, verify=self.verify,
        )
        self.assertEqual(r_ack.entity.state, 'acknowledged')

        # Terminal acknowledged state cannot be republished or re-acked
        c_rep_bad = dhc.seal_record(
            ps.RepublishDeadLetterCommand(
                reference=_ref(ps.PUBLICATION_OWNER, 'cmd-rep-bad'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                publication_identity='comp-pub-1', expected_previous=r_ack.entity.reference,
                reason='try-reopen', request='req-rep-bad', issued_at=25,
            ),
            ps.PUBLICATION_FORMAT,
        )
        arb, frb = self.auth_pair(c_rep_bad, ps.REPUBLISH_PURPOSE, now=25)
        with self.assertRaisesRegex(ValueError, 'publication-invalid-transition'):
            self.store.republish_after_dead_letter(
                selected=c_rep_bad, observed=c_rep_bad, authorization=arb, auth_frame=frb,
                lineage_ref=self.lineage.principal, now=25, verify=self.verify,
            )

        c_ack_bad = dhc.seal_record(
            ps.RecordDeliveryAckCommand(
                reference=_ref(ps.PUBLICATION_OWNER, 'cmd-ack-bad'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                publication_identity='comp-pub-1', expected_previous=r_ack.entity.reference,
                consumer_ref=_ref('Consumer', 'sub-2'), outcome='dead_lettered',
                reason='late-dl', request='req-ack-bad', issued_at=25,
            ),
            ps.PUBLICATION_FORMAT,
        )
        aab, fab = self.auth_pair(c_ack_bad, ps.DELIVERY_ACK_PURPOSE, now=25)
        with self.assertRaisesRegex(ValueError, 'publication-invalid-transition'):
            self.store.record_delivery_ack(
                selected=c_ack_bad, observed=c_ack_bad, authorization=aab, auth_frame=fab,
                lineage_ref=self.lineage.principal, now=25, verify=self.verify,
            )

        # 3. Cold reopen + read_current + recover + cross-lineage_ref rejection
        reopened = ps.PublicationStore(
            self.db_path, scope=self.scope, authority=self.authority, lineage=self.lineage, create=False,
        )
        reader = _ref('Consumer Authority', 'reader-1')
        rf = self.make_frame(
            artifact=r_ack.entity.reference, artifact_class='publication-record-current',
            issuer=self.authority, execution=r_ack.entity.reference,
            purpose=ps.READ_CURRENT_PURPOSE, reader=reader, now=25,
        )
        self.assertEqual(
            reopened.read_current(expected=r_ack.entity.reference, frame=rf, reader=reader,
                                  lineage_ref=self.lineage.principal, now=25, verify=self.verify),
            r_ack.entity,
        )
        with self.assertRaisesRegex(ValueError, 'publication-lineage-mismatch'):
            reopened.read_current(expected=r_ack.entity.reference, frame=rf, reader=reader,
                                  lineage_ref=self.other_lineage.principal, now=25, verify=self.verify)

        recf = self.make_frame(
            artifact=r_ack.reference, artifact_class='publication-history-event',
            issuer=self.authority, execution=c_ack.reference,
            purpose=ps.RECOVER_PURPOSE, reader=reader, now=25,
        )
        self.assertEqual(
            reopened.recover(command=c_ack, expected=r_ack.reference, frame=recf, reader=reader,
                             lineage_ref=self.lineage.principal, now=25, verify=self.verify),
            replace(r_ack, historical=True),
        )
        with self.assertRaisesRegex(ValueError, 'publication-lineage-mismatch'):
            reopened.recover(command=c_ack, expected=r_ack.reference, frame=recf, reader=reader,
                             lineage_ref=self.other_lineage.principal, now=25, verify=self.verify)

    def test_concurrent_ack_race_and_on_disk_tamper_fail_closed(self):
        c_pub = dhc.seal_record(
            ps.PublishEventCommand(
                reference=_ref(ps.PUBLICATION_OWNER, 'cmd-pub-race'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                publication_identity='pub-race', publication_kind='domain_event',
                delivery_route='primary_outbox', channel='wo-events',
                source_fact_ref=_ref('BP01 Execution Authority', 'wo-r'),
                completion_fact_ref=None,
                payload_digest='sha256:' + ('c' * 64),
                request='req-pub-race', issued_at=20,
            ),
            ps.PUBLICATION_FORMAT,
        )
        ap, fp = self.auth_pair(c_pub, ps.PUBLISH_EVENT_PURPOSE, now=20)
        r_pub = self.store.publish_event(
            selected=c_pub, observed=c_pub, authorization=ap, auth_frame=fp,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )

        barrier = Barrier(2, timeout=5)

        def race(idx):
            local = PublicationStoreTest()
            local.setUp()
            try:
                local.db_path = self.db_path
                local.store = ps.PublicationStore(
                    self.db_path, scope=self.scope, authority=self.authority, lineage=self.lineage, create=False,
                )
                cmd = dhc.seal_record(
                    ps.RecordDeliveryAckCommand(
                        reference=_ref(ps.PUBLICATION_OWNER, f'cmd-ack-r-{idx}'),
                        scope=self.scope, authority=self.authority, lineage=self.lineage,
                        publication_identity='pub-race', expected_previous=r_pub.entity.reference,
                        consumer_ref=_ref('Consumer', f'sub-{idx}'), outcome='acknowledged',
                        reason='ok', request=f'req-ack-r-{idx}', issued_at=21,
                    ),
                    ps.PUBLICATION_FORMAT,
                )
                a, f = local.auth_pair(cmd, ps.DELIVERY_ACK_PURPOSE, now=21)
                barrier.wait()
                try:
                    return local.store.record_delivery_ack(
                        selected=cmd, observed=cmd, authorization=a, auth_frame=f,
                        lineage_ref=self.lineage.principal, now=21, verify=local.verify,
                    ).kind
                except ValueError as exc:
                    return str(exc)
            finally:
                local.doCleanups()

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = tuple(pool.map(race, (1, 2)))
        self.assertCountEqual(outcomes, ('publication-acknowledged', 'publication-stale-previous'))

        with closing(sqlite3.connect(self.db_path)) as db:
            db.execute("UPDATE events SET content = X'bad0' WHERE sequence = 1")
            db.commit()
        with self.assertRaisesRegex(ValueError, 'publication-record-content'):
            ps.PublicationStore(
                self.db_path, scope=self.scope, authority=self.authority, lineage=self.lineage, create=False,
            )


if __name__ == '__main__':
    unittest.main()
