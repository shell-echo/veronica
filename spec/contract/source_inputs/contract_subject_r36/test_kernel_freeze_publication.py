from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
import hmac
import sqlite3
from threading import Barrier
import unittest

from evidence_trust_r36 import test_authenticated_inline
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.test_model import ref

from . import kernel_freeze_decision_store as freeze
from . import kernel_freeze_publication as pub
from . import test_kernel_freeze_decision_store as decision_fixture
from . import test_kernel_freeze_revocation as revocation_fixture
from .subject import digest_bytes


def seal(record):
    return decision_fixture.predecessors.seal(record, pub.content_digest)


class FreezePublicationAndConsumptionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        revocation_fixture.FreezeRevocationTest.setUpClass()

    def setUp(self):
        self.rev = revocation_fixture.FreezeRevocationTest()
        self.rev.setUp()
        self.addCleanup(self.rev.doCleanups)
        self.case = self.rev.case
        self.pub_authority = ref(pub.BP04_OWNER, 'bp04-publisher')
        self.consumer = ref(pub.BP02_OWNER, 'bp02-activation-consumer')
        self.pub_path = self.case.path.with_name('bp04-publication.sqlite3')
        self.bp02_path = self.case.path.with_name('bp02-consumer.sqlite3')
        self.pub_store = self.open_pub(create=True)
        self.bp02_store = self.open_bp02(create=True)
        self.purposes = (
            freeze.PUBLICATION_READ_PURPOSE,
            pub.BP04_PUBLISH_PURPOSE,
            pub.BP04_DELIVERY_READ_PURPOSE,
            pub.BP02_APPLY_PURPOSE,
            pub.BP02_CURRENT_PURPOSE,
            pub.BP02_HISTORY_PURPOSE,
        )

    def open_pub(self, *, create=False):
        return pub.FreezePublicationStore(
            self.pub_path, scope=self.case.scope, freeze_authority=self.case.authority,
            publication_authority=self.pub_authority, consumer=self.consumer, create=create,
        )

    def open_bp02(self, *, create=False):
        return pub.FreezeActivationConsumerStore(
            self.bp02_path, scope=self.case.scope, freeze_authority=self.case.authority,
            publication_authority=self.pub_authority, consumer=self.consumer, create=create,
        )

    def frame(self, *, policy, subject, execution, artifact, artifact_class, issuer, purpose, reader, now=21):
        proof = test_authenticated_inline.AuthenticatedInline()
        self.addCleanup(proof.doCleanups)
        proof.evaluation = Evaluation(policy, subject, execution, purpose)
        proof.authority = ref('BP05 Evidence Trust Authority', 'policy-actor')
        proof.bp03 = ref('BP03 Authorization Authority', 'bp03-policy')
        proof.reader = reader
        proof.lineage = self.case.case.lineage
        proof.secrets, proof.store_by_class = {}, {}
        proof.policy_for = lambda kind, signer: self.case.case.policy_for(proof, purpose, kind, signer, None)
        frame = proof.frame(artifact_class, artifact, execution, issuer)
        request = replace(frame.request, purpose=purpose,
                          reference=ref(frame.request.reference.owner, f'{artifact_class}-{execution.identity}-read'))
        handling = replace(frame.handling, request=request, observed_at=now, expires_at=now + 2,
                           reference=ref(frame.handling.reference.owner, f'{artifact_class}-{execution.identity}-h'))
        authorization = replace(
            frame.authorization, request=request, handling=handling.reference, observed_at=now, expires_at=now + 2,
            reference=ref(frame.authorization.reference.owner, f'{artifact_class}-{execution.identity}-a'),
        )
        cut = replace(frame.cut, observed_at=now, expires_at=now + 2)
        self.case.case.keys[(frame.policy.scope, frame.policy.key)] = proof.secrets[frame.policy.key]
        return replace(frame, request=request, cut=cut, handling=handling, selected_handling=handling,
                       authorization=authorization, selected_authorization=authorization)

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        if request.purpose in self.purposes:
            secret = self.case.case.keys[(request.evidence.scope, key)]
            return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)
        return self.case.verify(request, handling, authorization, method, key, verification, message, tag)

    def publish_args(self, receipt, *, request='pub-1', delivery_id='delivery-1', expected_previous=None,
                     now=21, source_purpose=freeze.PUBLICATION_READ_PURPOSE, auth_outcome='allowed'):
        revoked = type(receipt) is freeze.RevocationReceipt
        kind = 'kernel-freeze-decision-revoked' if revoked else 'kernel-freeze-decision-recorded'
        decision_ref = receipt.command.expected_previous if revoked else receipt.reference
        command = seal(pub.PublishCommand(
            ref(pub.BP04_OWNER, 'pub-cmd-' + request), self.case.scope, self.case.authority,
            self.pub_authority, self.consumer, receipt.reference, kind, receipt.command.kernel,
            decision_ref, digest_bytes(receipt.publication), delivery_id, request, expected_previous, now,
        ))
        authorization = decision_fixture.seal(freeze.FreezeAuthorization(
            ref(self.case.issuer.owner, 'pub-auth-' + request), self.case.issuer, command.reference,
            now, now + 2, auth_outcome,
        ))
        auth_frame = self.frame(
            policy=self.pub_authority, subject=command.kernel, execution=command.reference,
            artifact=authorization.reference, artifact_class='freeze-publication-authorization',
            issuer=authorization.issuer, purpose=pub.BP04_PUBLISH_PURPOSE, reader=self.pub_authority, now=now,
        )
        source_frame = self.frame(
            policy=receipt.command.policy, subject=receipt.command.kernel, execution=receipt.command.reference,
            artifact=receipt.reference, artifact_class='freeze-decision-publication',
            issuer=receipt.command.authority, purpose=source_purpose, reader=self.pub_authority, now=now,
        )
        return dict(
            source_store=self.case.store, selected=command, observed=command,
            source_command=receipt.command, expected_source=receipt.reference, source_frame=source_frame,
            authorization=authorization, auth_frame=auth_frame, lineage=self.case.case.lineage,
            now=now, verify=self.verify,
        )

    def apply_args(self, delivery, *, request='apply-1', app_id='app-1', expected_previous=None,
                   activations=(), now=21, delivery_purpose=pub.BP04_DELIVERY_READ_PURPOSE, auth_outcome='allowed'):
        command = seal(pub.ApplyCommand(
            ref(pub.BP02_OWNER, 'apply-cmd-' + request), self.case.scope, self.case.authority,
            self.pub_authority, self.consumer, delivery.reference, delivery.command.source_reference,
            delivery.command.kind, delivery.command.kernel, delivery.command.decision,
            delivery.command.payload_digest, activations, app_id, request, expected_previous, now,
        ))
        authorization = decision_fixture.seal(freeze.FreezeAuthorization(
            ref(self.case.issuer.owner, 'apply-auth-' + request), self.case.issuer, command.reference,
            now, now + 2, auth_outcome,
        ))
        auth_frame = self.frame(
            policy=self.consumer, subject=command.kernel, execution=command.reference,
            artifact=authorization.reference, artifact_class='bp02-activation-authorization',
            issuer=authorization.issuer, purpose=pub.BP02_APPLY_PURPOSE, reader=self.consumer, now=now,
        )
        delivery_frame = self.frame(
            policy=self.pub_authority, subject=delivery.command.kernel, execution=delivery.command.reference,
            artifact=delivery.reference, artifact_class='freeze-publication-delivery',
            issuer=self.pub_authority, purpose=delivery_purpose, reader=self.consumer, now=now,
        )
        return dict(
            publication_store=self.pub_store, selected=command, observed=command,
            publish_command=delivery.command, expected_delivery=delivery.reference,
            delivery_frame=delivery_frame, authorization=authorization, auth_frame=auth_frame,
            lineage=self.case.case.lineage, now=now, verify=self.verify,
        )

    def bp02_read_args(self, receipt, *, purpose, artifact_class, now=22):
        reader = ref('Fixture Consumer', 'bp02-reader')
        frame = self.frame(
            policy=self.consumer, subject=receipt.command.kernel, execution=receipt.command.reference,
            artifact=receipt.reference, artifact_class=artifact_class,
            issuer=self.consumer, purpose=purpose, reader=reader, now=now,
        )
        return dict(
            command=receipt.command, expected=receipt.reference, frame=frame, reader=reader,
            lineage=self.case.case.lineage, now=now, verify=self.verify,
        )

    def test_end_to_end_freeze_and_revocation_publication_consumption_and_reopen(self):
        # 1. BP04 publishes committed BP05 freeze intent without applying it to BP02.
        pub1_args = self.publish_args(self.rev.receipt)
        delivery1 = self.pub_store.publish(**pub1_args)
        self.assertFalse(delivery1.historical)
        self.assertFalse(delivery1.bp02_applied)
        self.assertFalse(delivery1.domain_operation_granted)
        self.assertFalse(delivery1.module_admission_granted)
        self.assertFalse(delivery1.production_grant_created)

        # Duplicate same-payload BP04 publish returns historical receipt without duplicating rows.
        self.assertEqual(self.pub_store.publish(**pub1_args), replace(delivery1, historical=True))

        # 2. BP02 consumes BP04 delivery with zero public activations and no separate grants.
        apply1_args = self.apply_args(delivery1)
        app1 = self.bp02_store.apply(**apply1_args)
        self.assertEqual((app1.state, app1.activations, app1.historical), ('active', (), False))
        self.assertFalse(app1.operation_authorization_created)
        self.assertFalse(app1.module_admission_created)
        self.assertFalse(app1.production_grant_created)

        # Duplicate same-payload BP02 application does not activate twice.
        self.assertEqual(self.bp02_store.apply(**apply1_args), replace(app1, historical=True))

        # Cold reopen verifies BP02 current active state.
        reopened_bp02 = self.open_bp02()
        current_args = self.bp02_read_args(app1, purpose=pub.BP02_CURRENT_PURPOSE,
                                           artifact_class='bp02-activation-current')
        self.assertEqual(reopened_bp02.read_current(**current_args), app1)

        # 3. BP05 revokes -> BP04 publishes invalidation -> BP02 applies revocation.
        revoked = self.case.store.revoke(**self.rev.revoke_options(now=22))
        pub2_args = self.publish_args(revoked, request='pub-2', delivery_id='delivery-2',
                                      expected_previous=delivery1.reference, now=22)
        delivery2 = self.open_pub().publish(**pub2_args)
        self.assertFalse(delivery2.bp02_applied)

        apply2_args = self.apply_args(delivery2, request='apply-2', app_id='app-2',
                                      expected_previous=app1.reference, now=22)
        app2 = reopened_bp02.apply(**apply2_args)
        self.assertEqual((app2.state, app2.activations, app2.historical), ('revoked', (), False))

        # After revocation, BP02 current read is blocked while historical freeze remains recoverable.
        after_bp02 = self.open_bp02()
        with self.assertRaisesRegex(ValueError, 'bp02-activation-not-active'):
            after_bp02.read_current(**current_args)
        history_args = self.bp02_read_args(app1, purpose=pub.BP02_HISTORY_PURPOSE,
                                           artifact_class='bp02-activation-history', now=23)
        self.assertEqual(after_bp02.recover(**history_args), replace(app1, historical=True))

    def test_rejects_unverified_source_target_conflicts_stale_head_and_request_conflicts(self):
        # BP04 rejects non-FreezeDecisionStore or wrong read purpose.
        bad_store_args = self.publish_args(self.rev.receipt)
        bad_store_args['source_store'] = object()
        with self.assertRaisesRegex(ValueError, 'freeze-publication-source-store'):
            self.pub_store.publish(**bad_store_args)

        wrong_purpose_args = self.publish_args(self.rev.receipt, source_purpose=freeze.HISTORY_PURPOSE)
        with self.assertRaisesRegex(ValueError, 'freeze-decision-proof-context'):
            self.pub_store.publish(**wrong_purpose_args)

        delivery1 = self.pub_store.publish(**self.publish_args(self.rev.receipt))
        # Conflicting payload for same BP04 request fails.
        conflict_pub = self.publish_args(self.rev.receipt, request='pub-1', delivery_id='delivery-other')
        with self.assertRaisesRegex(ValueError, 'freeze-publication-request-conflict'):
            self.pub_store.publish(**conflict_pub)

        # BP02 rejects non-FreezePublicationStore, non-empty targets, and wrong delivery proof purpose.
        bad_pub_store = self.apply_args(delivery1)
        bad_pub_store['publication_store'] = object()
        with self.assertRaisesRegex(ValueError, 'bp02-activation-publication-store'):
            self.bp02_store.apply(**bad_pub_store)

        nonempty_targets = self.apply_args(delivery1, activations=('extra-public-port',))
        with self.assertRaisesRegex(ValueError, 'bp02-activation-target-conflict'):
            self.bp02_store.apply(**nonempty_targets)

        wrong_delivery_purpose = self.apply_args(delivery1, delivery_purpose=pub.BP02_HISTORY_PURPOSE)
        with self.assertRaisesRegex(ValueError, 'freeze-delivery-read-proof'):
            self.bp02_store.apply(**wrong_delivery_purpose)

        # BP02 rejects stale expected head before initial application and conflicting request payload after.
        stale_initial = self.apply_args(delivery1, expected_previous=ref(pub.BP02_OWNER, 'nonexistent-head'))
        with self.assertRaisesRegex(ValueError, 'bp02-activation-stale-head'):
            self.bp02_store.apply(**stale_initial)

        app1 = self.bp02_store.apply(**self.apply_args(delivery1))
        conflict_apply = self.apply_args(delivery1, request='apply-1', app_id='app-other')
        with self.assertRaisesRegex(ValueError, 'bp02-activation-request-conflict'):
            self.bp02_store.apply(**conflict_apply)

        # BP02 rejects revoking when expected_previous is stale.
        revoked = self.case.store.revoke(**self.rev.revoke_options(now=22))
        delivery2 = self.pub_store.publish(**self.publish_args(
            revoked, request='pub-2', delivery_id='delivery-2', expected_previous=delivery1.reference, now=22,
        ))
        stale_revoke = self.apply_args(delivery2, request='apply-2', app_id='app-2',
                                       expected_previous=None, now=22)
        with self.assertRaisesRegex(ValueError, 'bp02-activation-stale-head'):
            self.bp02_store.apply(**stale_revoke)
        self.assertEqual(self.open_bp02().read_current(**self.bp02_read_args(
            app1, purpose=pub.BP02_CURRENT_PURPOSE, artifact_class='bp02-activation-current', now=22,
        )), app1)

    def test_sqlite_rollback_extra_table_detection_and_history_version_conflict(self):
        # Inject write failure in BP04 and verify full rollback.
        with closing(sqlite3.connect(self.pub_path)) as db, db:
            db.execute("""CREATE TRIGGER fail_bp04 AFTER UPDATE ON binding
                          BEGIN SELECT RAISE(ABORT, 'bp04-fault'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'bp04-fault'):
            self.pub_store.publish(**self.publish_args(self.rev.receipt))
        with closing(sqlite3.connect(self.pub_path)) as db, db:
            self.assertEqual(db.execute('SELECT count(*) FROM deliveries').fetchone(), (0,))
            db.execute('DROP TRIGGER fail_bp04')

        delivery1 = self.pub_store.publish(**self.publish_args(self.rev.receipt))

        # Inject write failure in BP02 and verify full rollback.
        with closing(sqlite3.connect(self.bp02_path)) as db, db:
            db.execute("""CREATE TRIGGER fail_bp02 AFTER UPDATE ON binding
                          BEGIN SELECT RAISE(ABORT, 'bp02-fault'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'bp02-fault'):
            self.bp02_store.apply(**self.apply_args(delivery1))
        with closing(sqlite3.connect(self.bp02_path)) as db, db:
            self.assertEqual(db.execute('SELECT count(*) FROM activations').fetchone(), (0,))
            db.execute('DROP TRIGGER fail_bp02')

        app1 = self.bp02_store.apply(**self.apply_args(delivery1))

        # History version conflict in BP02 read_current is rejected.
        bad_read = self.bp02_read_args(app1, purpose=pub.BP02_CURRENT_PURPOSE,
                                       artifact_class='bp02-activation-current')
        conflict_ref = replace(app1.authorization, digest='sha256:' + 'c' * 64)
        bad_read['frame'] = decision_fixture.with_request_ref(bad_read['frame'], conflict_ref)
        with self.assertRaisesRegex(ValueError, 'bp02-activation-current-version-conflict'):
            self.bp02_store.read_current(**bad_read)

        # Extra unexpected table fails closed on reopen.
        with closing(sqlite3.connect(self.bp02_path)) as db, db:
            db.execute('CREATE TABLE unexpected (id INTEGER PRIMARY KEY)')
        with self.assertRaisesRegex(ValueError, 'bp02-activation-store-tables'):
            self.open_bp02()

    def test_competing_bp02_consumers_commit_only_one_initial_application(self):
        delivery1 = self.pub_store.publish(**self.publish_args(self.rev.receipt))
        barrier = Barrier(2, timeout=5)

        def contend(tag):
            local = FreezePublicationAndConsumptionTest()
            local.setUp()
            try:
                local.pub_path = self.pub_path
                local.bp02_path = self.bp02_path
                local.pub_store = local.open_pub()
                local.bp02_store = local.open_bp02()
                args = local.apply_args(delivery1, request='race-' + tag, app_id='app-' + tag)
                barrier.wait()
                try:
                    return local.bp02_store.apply(**args).state
                except ValueError as error:
                    return str(error)
            finally:
                local.doCleanups()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = tuple(pool.map(contend, ('a', 'b')))
        self.assertCountEqual(results, ('active', 'bp02-activation-stale-head'))

    def test_rejects_cross_scope_upstream_output_identity_collision_and_replay_frame_conflict(self):
        # P1-1: BP04 rejects intent from a FreezeDecisionStore bound to a different scope.
        other_scope = ref(decision_fixture.OWNER, 'other-freeze-scope')
        other_pub_path = self.case.path.with_name('other-scope-bp04.sqlite3')
        other_pub = pub.FreezePublicationStore(
            other_pub_path, scope=other_scope, freeze_authority=self.case.authority,
            publication_authority=self.pub_authority, consumer=self.consumer, create=True,
        )
        cross_pub_args = self.publish_args(self.rev.receipt)
        cross_cmd = seal(replace(cross_pub_args['observed'], scope=other_scope))
        cross_auth = decision_fixture.seal(replace(cross_pub_args['authorization'], command=cross_cmd.reference))
        cross_auth_frame = self.frame(
            policy=self.pub_authority, subject=cross_cmd.kernel, execution=cross_cmd.reference,
            artifact=cross_auth.reference, artifact_class='freeze-publication-authorization',
            issuer=cross_auth.issuer, purpose=pub.BP04_PUBLISH_PURPOSE, reader=self.pub_authority,
        )
        cross_pub_args.update(selected=cross_cmd, observed=cross_cmd, authorization=cross_auth,
                              auth_frame=cross_auth_frame)
        with self.assertRaisesRegex(ValueError, 'freeze-publication-intent-mismatch'):
            other_pub.publish(**cross_pub_args)

        # P2-1: BP04 rejects output identity colliding with publication_authority.
        collision_pub = self.publish_args(self.rev.receipt, delivery_id=self.pub_authority.identity)
        with self.assertRaisesRegex(ValueError, 'freeze-publication-output-identity-conflict'):
            self.pub_store.publish(**collision_pub)

        pub1_args = self.publish_args(self.rev.receipt)
        delivery1 = self.pub_store.publish(**pub1_args)

        # P2-2: BP04 idempotent replay rejects conflicting frame reference against persisted history.
        bad_pub_replay = dict(pub1_args)
        conflict_pub_ref = replace(delivery1.authorization, digest='sha256:' + 'a' * 64)
        bad_pub_replay['auth_frame'] = decision_fixture.with_request_ref(pub1_args['auth_frame'], conflict_pub_ref)
        with self.assertRaisesRegex(ValueError, 'freeze-publication-version-conflict'):
            self.pub_store.publish(**bad_pub_replay)

        # P1-1: BP02 rejects delivery from a FreezePublicationStore bound to a different scope.
        other_bp02_path = self.case.path.with_name('other-scope-bp02.sqlite3')
        other_bp02 = pub.FreezeActivationConsumerStore(
            other_bp02_path, scope=other_scope, freeze_authority=self.case.authority,
            publication_authority=self.pub_authority, consumer=self.consumer, create=True,
        )
        cross_apply_args = self.apply_args(delivery1)
        cross_apply_cmd = seal(replace(cross_apply_args['observed'], scope=other_scope))
        cross_apply_auth = decision_fixture.seal(
            replace(cross_apply_args['authorization'], command=cross_apply_cmd.reference)
        )
        cross_apply_frame = self.frame(
            policy=self.consumer, subject=cross_apply_cmd.kernel, execution=cross_apply_cmd.reference,
            artifact=cross_apply_auth.reference, artifact_class='bp02-activation-authorization',
            issuer=cross_apply_auth.issuer, purpose=pub.BP02_APPLY_PURPOSE, reader=self.consumer,
        )
        cross_apply_args.update(selected=cross_apply_cmd, observed=cross_apply_cmd, authorization=cross_apply_auth,
                                auth_frame=cross_apply_frame)
        with self.assertRaisesRegex(ValueError, 'bp02-activation-delivery-mismatch'):
            other_bp02.apply(**cross_apply_args)

        # P2-1: BP02 rejects output identity colliding with consumer.
        collision_apply = self.apply_args(delivery1, app_id=self.consumer.identity)
        with self.assertRaisesRegex(ValueError, 'bp02-activation-output-identity-conflict'):
            self.bp02_store.apply(**collision_apply)

        apply1_args = self.apply_args(delivery1)
        app1 = self.bp02_store.apply(**apply1_args)

        # P2-2: BP02 idempotent replay rejects conflicting frame reference against persisted history.
        bad_apply_replay = dict(apply1_args)
        conflict_app_ref = replace(app1.authorization, digest='sha256:' + 'b' * 64)
        bad_apply_replay['auth_frame'] = decision_fixture.with_request_ref(apply1_args['auth_frame'], conflict_app_ref)
        with self.assertRaisesRegex(ValueError, 'bp02-activation-version-conflict'):
            self.bp02_store.apply(**bad_apply_replay)


if __name__ == '__main__':
    unittest.main()
