from __future__ import annotations

import importlib.util
import json
import marshal
import shutil
import struct
import sys
import tempfile
import unittest
from dataclasses import FrozenInstanceError
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from reference_model import (
    CancelOrigin,
    DurableExecutionModel,
    LifecycleState,
    ModelError,
    StreamState,
    StreamingLifecycleModel,
    UsageOwner,
)
from verify_preflight import F1_FILES, FILES, R24_PACKAGE, verify


class DurableExecutionTests(unittest.TestCase):
    def setUp(self):
        self.model = DurableExecutionModel()
        self.started = self.model.start("execution-a", "fence-a", 10)

    def test_wait_timer_uses_monotonic_logical_observation(self):
        waiting = self.model.observe_time("execution-a", self.started.revision, 4)
        self.assertEqual(waiting.state, LifecycleState.WAITING)
        with self.assertRaises(ModelError):
            self.model.observe_time("execution-a", waiting.revision, 3)
        ready = self.model.observe_time("execution-a", waiting.revision, 15)
        self.assertEqual(ready.state, LifecycleState.READY)
        self.assertEqual(ready.logical_watermark, 15)

    def test_crash_resume_and_recrash_rotate_generation_and_fence(self):
        ready = self.model.observe_time("execution-a", 1, 10)
        resumed = self.model.resume_after_crash(
            "execution-a", ready.revision, 1, "fence-a", "fence-b"
        )
        self.assertEqual(resumed.state, LifecycleState.RUNNING)
        self.assertEqual(resumed.generation, 2)
        self.model.record_effect("execution-a", 2, "fence-b", "effect-a")
        with self.assertRaises(ModelError):
            self.model.record_effect("execution-a", 1, "fence-a", "effect-b")
        resumed_again = self.model.resume_after_crash(
            "execution-a", resumed.revision, 2, "fence-b", "fence-c"
        )
        self.assertEqual(resumed_again.generation, 3)
        with self.assertRaises(ModelError):
            self.model.record_effect("execution-a", 2, "fence-b", "effect-c")

    def test_migration_preserves_deadline_and_watermark_and_fences_old_owner(self):
        waiting = self.model.observe_time("execution-a", 1, 6)
        migrated = self.model.migrate(
            "execution-a", waiting.revision, 1, "fence-a", "fence-migrated"
        )
        self.assertEqual(migrated.migration, 1)
        self.assertEqual(migrated.logical_deadline, 10)
        self.assertEqual(migrated.logical_watermark, 6)
        self.assertEqual(migrated.generation, 2)
        with self.assertRaises(ModelError):
            self.model.renew("execution-a", waiting.revision, 1, "fence-a", 20)

    def test_expiry_renew_race_has_one_exact_cas_winner(self):
        renewed = self.model.renew("execution-a", 1, 1, "fence-a", 20)
        with self.assertRaises(ModelError):
            self.model.observe_time("execution-a", 1, 10)
        expired = self.model.observe_time("execution-a", renewed.revision, 20)
        with self.assertRaises(ModelError):
            self.model.renew(
                "execution-a", expired.revision, 1, "fence-a", 30
            )

    def test_cancel_converges_and_blocks_resume_or_effect(self):
        requested = self.model.request_cancel("execution-a", 1)
        self.assertIs(self.model.request_cancel("execution-a", requested.revision), requested)
        cancelled = self.model.confirm_cancel("execution-a", requested.revision)
        self.assertEqual(cancelled.state, LifecycleState.CANCELLED)
        with self.assertRaises(ModelError):
            self.model.resume_after_crash(
                "execution-a", cancelled.revision, 1, "fence-a", "fence-b"
            )
        with self.assertRaises(ModelError):
            self.model.record_effect("execution-a", 1, "fence-a", "effect-a")

    def test_completion_is_terminal_and_requires_current_fence(self):
        ready = self.model.observe_time("execution-a", 1, 10)
        running = self.model.resume_after_crash(
            "execution-a", ready.revision, 1, "fence-a", "fence-b"
        )
        with self.assertRaises(ModelError):
            self.model.complete(
                "execution-a", running.revision, 1, "fence-a"
            )
        completed = self.model.complete(
            "execution-a", running.revision, 2, "fence-b"
        )
        self.assertEqual(completed.state, LifecycleState.COMPLETED)
        with self.assertRaises(ModelError):
            self.model.request_cancel("execution-a", completed.revision)

    def test_stale_revision_and_non_integer_cas_fail_closed(self):
        for invalid in (True, 1.0, "1", 0, -1):
            with self.assertRaises(ModelError, msg=repr(invalid)):
                self.model.observe_time("execution-a", invalid, 1)
        self.model.observe_time("execution-a", 1, 1)
        with self.assertRaises(ModelError):
            self.model.observe_time("execution-a", 1, 2)

    def test_decisions_are_immutable_and_history_is_successive(self):
        successor = self.model.observe_time("execution-a", 1, 1)
        with self.assertRaises(FrozenInstanceError):
            successor.state = LifecycleState.COMPLETED
        self.assertEqual(
            tuple(item.revision for item in self.model.history("execution-a")),
            (1, 2),
        )


class StreamingLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.model = StreamingLifecycleModel()
        self.started = self.model.start("stream-a", 1)
        self.payload = "sha256:" + "a" * 64

    def test_backpressure_requires_credit(self):
        self.model.deliver("stream-a", 1, 1, 1, "effect-a", self.payload)
        current = self.model.current("stream-a")
        with self.assertRaises(ModelError):
            self.model.deliver(
                "stream-a", current.revision, 1, 2, "effect-b", self.payload
            )
        credited = self.model.grant_credit("stream-a", current.revision, 1)
        self.model.deliver(
            "stream-a", credited.revision, 1, 2, "effect-b", self.payload
        )

    def test_disconnect_resume_requires_exact_cursor_and_new_generation(self):
        self.model.deliver("stream-a", 1, 1, 1, "effect-a", self.payload)
        disconnected = self.model.disconnect(
            "stream-a", self.model.current("stream-a").revision
        )
        with self.assertRaises(ModelError):
            self.model.resume(
                "stream-a", disconnected.revision, 1, 0
            )
        resumed = self.model.resume(
            "stream-a", disconnected.revision, 1, 1
        )
        self.assertEqual(resumed.generation, 2)
        self.assertEqual(resumed.state, StreamState.OPEN)
        with self.assertRaises(ModelError):
            self.model.grant_credit("stream-a", disconnected.revision, 1)

    def test_replayed_delivery_is_idempotent_but_conflict_fails(self):
        first = self.model.deliver(
            "stream-a", 1, 1, 1, "effect-a", self.payload
        )
        current = self.model.current("stream-a")
        replay = self.model.deliver(
            "stream-a", current.revision, 1, 1, "effect-a", self.payload
        )
        self.assertEqual(replay, first)
        with self.assertRaises(ModelError):
            self.model.deliver(
                "stream-a",
                current.revision,
                1,
                1,
                "effect-conflict",
                self.payload,
            )
        with self.assertRaises(ModelError):
            self.model.deliver(
                "stream-a",
                current.revision,
                1,
                1,
                "effect-a",
                "sha256:" + "b" * 64,
            )
        self.assertEqual(len(self.model.deliveries), 1)

    def test_partial_then_final_is_unique_and_terminal(self):
        self.model.deliver("stream-a", 1, 1, 1, "effect-a", self.payload)
        credited = self.model.grant_credit(
            "stream-a", self.model.current("stream-a").revision, 1
        )
        final = self.model.deliver(
            "stream-a",
            credited.revision,
            1,
            2,
            "effect-final",
            self.payload,
            final=True,
        )
        self.assertTrue(final.final)
        self.assertEqual(self.model.current("stream-a").state, StreamState.COMPLETED)
        with self.assertRaises(ModelError):
            self.model.grant_credit(
                "stream-a", self.model.current("stream-a").revision, 1
            )

    def test_stop_provider_cancel_and_usage_ownership_converge(self):
        self.model.deliver("stream-a", 1, 1, 1, "effect-a", self.payload)
        stopped = self.model.user_stop(
            "stream-a", self.model.current("stream-a").revision
        )
        pending = self.model.provider_cancel_sent("stream-a", stopped.revision)
        cancelled = self.model.provider_cancelled("stream-a", pending.revision)
        self.assertEqual(cancelled.state, StreamState.CANCELLED)
        self.assertEqual(cancelled.cancel_origin, CancelOrigin.USER)
        usage = self.model.record_usage("stream-a", "usage-a", 1, 1)
        self.assertEqual(usage.owner, UsageOwner.BEFORE_CANCEL)
        self.assertEqual(self.model.record_usage("stream-a", "usage-a", 1, 1), usage)
        late = self.model.record_usage("stream-a", "usage-late", 2, 1)
        self.assertEqual(late.owner, UsageOwner.PROVIDER_LATE)
        with self.assertRaises(ModelError):
            self.model.record_usage("stream-a", "usage-a", 2, 1)
        with self.assertRaises(ModelError):
            self.model.record_usage("stream-a", "usage-missing", 3, 2)

    def test_usage_identity_conflict_and_stale_generation_fail(self):
        self.model.deliver("stream-a", 1, 1, 1, "effect-a", self.payload)
        self.model.record_usage("stream-a", "usage-a", 1, 1)
        with self.assertRaises(ModelError):
            self.model.record_usage("stream-a", "usage-a", 2, 1)
        disconnected = self.model.disconnect(
            "stream-a", self.model.current("stream-a").revision
        )
        resumed = self.model.resume(
            "stream-a", disconnected.revision, 1, 1
        )
        with self.assertRaises(ModelError):
            self.model.deliver(
                "stream-a", resumed.revision, 1, 2, "effect-b", self.payload
            )
        historical = self.model.record_usage(
            "stream-a", "usage-after-resume-valid", 1, 1
        )
        self.assertEqual(historical.owner, UsageOwner.BEFORE_CANCEL)
        with self.assertRaises(ModelError):
            self.model.record_usage("stream-a", "usage-after-resume", 1, 2)

    def test_provider_originated_cancel_is_distinct_and_converges(self):
        pending = self.model.provider_cancel("stream-a", 1)
        self.assertEqual(pending.state, StreamState.CANCEL_PENDING)
        self.assertEqual(pending.cancel_origin, CancelOrigin.PROVIDER)
        cancelled = self.model.provider_cancelled("stream-a", pending.revision)
        self.assertEqual(cancelled.state, StreamState.CANCELLED)
        self.assertEqual(cancelled.cancel_origin, CancelOrigin.PROVIDER)
        with self.assertRaises(ModelError):
            self.model.user_stop("stream-a", cancelled.revision)

    def test_stream_decisions_and_facts_are_immutable(self):
        fact = self.model.deliver(
            "stream-a", 1, 1, 1, "effect-a", self.payload
        )
        with self.assertRaises(FrozenInstanceError):
            fact.sequence = 2
        with self.assertRaises(FrozenInstanceError):
            self.model.current("stream-a").cursor = 3


class PreflightVerifierTests(unittest.TestCase):
    def setUp(self):
        self.temporary = None
        self.reset_export()

    def reset_export(self):
        if self.temporary is not None:
            self.temporary.cleanup()
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.package = self.root / "feasibility/tf00/f3"
        repository = Path(__file__).resolve().parents[4]
        source = repository / "feasibility/tf00/f3"
        for relative in FILES:
            destination = self.package / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source / relative, destination)
        f1_source = repository / "feasibility/tf00"
        f1_destination = self.root / "feasibility/tf00"
        for relative in F1_FILES:
            destination = f1_destination / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f1_source / relative, destination)
        shutil.copytree(repository / R24_PACKAGE, self.root / R24_PACKAGE)

    def tearDown(self):
        if self.temporary is not None:
            self.temporary.cleanup()

    def assert_rejected(self):
        with self.assertRaises(SystemExit):
            verify(self.root, run_tests=False)

    def rewrite_lock(self, transform):
        path = self.package / "artifacts.lock.json"
        document = json.loads(path.read_text(encoding="utf-8"))
        transform(document)
        path.write_text(
            json.dumps(document, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    def test_clean_export_verifies_without_git(self):
        verify(self.root, run_tests=False)

    def test_missing_or_extra_file_fails_closed(self):
        (self.package / "LOCKS.md").unlink()
        self.assert_rejected()
        shutil.copy2(
            Path(__file__).resolve().parents[1] / "LOCKS.md",
            self.package / "LOCKS.md",
        )
        (self.package / "extra.txt").write_text("extra\n", encoding="utf-8")
        self.assert_rejected()

    def test_symlink_replacement_fails_closed(self):
        target = self.package / "LOCKS.md"
        target.unlink()
        target.symlink_to("README.md")
        self.assert_rejected()

    def test_missing_or_reordered_artifact_fails_closed(self):
        self.rewrite_lock(lambda document: document["artifacts"].pop())
        self.assert_rejected()
        self.reset_export()
        self.rewrite_lock(lambda document: document["artifacts"].reverse())
        self.assert_rejected()

    def test_hash_url_and_boolean_size_fail_closed(self):
        for field, value in (
            ("sha256", "0" * 63),
            ("url", "http://example.invalid/artifact"),
            ("size", True),
        ):
            with self.subTest(field=field):
                self.reset_export()
                def mutate(document, field=field, value=value):
                    document["artifacts"][0][field] = value

                self.rewrite_lock(mutate)
                self.assert_rejected()

    def test_embedded_server_drift_fails_closed(self):
        self.rewrite_lock(
            lambda document: document["embedded_server"].__setitem__("version", "1.31.1")
        )
        self.assert_rejected()

    def test_input_binding_drift_fails_closed(self):
        path = self.package / "README.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace(
                "veronica-blueprint-kernel-v1-revision-0024",
                "veronica-blueprint-kernel-v1-revision-0023",
            ),
            encoding="utf-8",
        )
        self.assert_rejected()

    def test_reference_disposition_output_fails_closed(self):
        path = self.package / "reference_model.py"
        path.write_text(
            path.read_text(encoding="utf-8") + "# RunOutcome\n",
            encoding="utf-8",
        )
        self.assert_rejected()

    def test_missing_and_drifted_f1_input_fail_closed(self):
        runner = self.root / "feasibility/tf00/runner.py"
        runner.unlink()
        self.assert_rejected()
        self.reset_export()
        runner = self.root / "feasibility/tf00/runner.py"
        runner.write_text(
            runner.read_text(encoding="utf-8").replace(
                '"T2": ("temporal-server", "python-state-machine-reference"),',
                '"T2": ("python-state-machine-reference",),',
                1,
            ),
            encoding="utf-8",
        )
        self.assert_rejected()

    def test_missing_and_drifted_r24_acceptance_fail_closed(self):
        record = self.root / R24_PACKAGE / "ACCEPTANCE_RECORD"
        record.unlink()
        self.assert_rejected()
        self.reset_export()
        record = self.root / R24_PACKAGE / "ACCEPTANCE_RECORD"
        record.write_text(
            record.read_text(encoding="utf-8").replace(
                "veronica-repository-owner", "unexpected-authority", 1
            ),
            encoding="utf-8",
        )
        self.assert_rejected()

    def test_unverified_helper_code_is_rejected_before_execution(self):
        targets = (
            self.root / "feasibility/tf00/runner.py",
            self.root / "feasibility/tf00/verify_baseline.py",
            self.root / R24_PACKAGE / "verify_revision.py",
        )
        for index, target in enumerate(targets):
            with self.subTest(target=target.name):
                self.reset_export()
                target = (
                    self.root / "feasibility/tf00/runner.py",
                    self.root / "feasibility/tf00/verify_baseline.py",
                    self.root / R24_PACKAGE / "verify_revision.py",
                )[index]
                marker = self.root / f"executed-{index}"
                target.write_text(
                    target.read_text(encoding="utf-8")
                    + "from pathlib import Path as _InjectedPath\n"
                    + f"_InjectedPath({str(marker)!r}).write_text('executed')\n",
                    encoding="utf-8",
                )
                self.assert_rejected()
                self.assertFalse(marker.exists())

    def test_timestamp_valid_malicious_bytecode_is_never_executed(self):
        runner = self.root / "feasibility/tf00/runner.py"
        marker = self.root / "malicious-pyc-executed"
        source_stat = runner.stat()
        malicious = compile(
            "from pathlib import Path\n"
            + f"Path({str(marker)!r}).write_text('executed')\n"
            + "FROZEN_REQUIRED_FAMILIES = {"
            + "'T2': ('temporal-server', 'python-state-machine-reference'), "
            + "'T3': ('temporal-server', 'python-state-machine-reference')}\n"
            + "FROZEN_PASS_RULES = {"
            + "'T2': ('any', ('temporal-server',)), "
            + "'T3': ('any', ('temporal-server',))}\n",
            str(runner),
            "exec",
        )
        bytecode = (
            importlib.util.MAGIC_NUMBER
            + struct.pack(
                "<III", 0, int(source_stat.st_mtime), source_stat.st_size
            )
            + marshal.dumps(malicious)
        )
        previous_cache_prefix = sys.pycache_prefix
        with tempfile.TemporaryDirectory(
            dir=self.root, prefix="malicious-pyc-cache-"
        ) as cache_prefix:
            cache_root = Path(cache_prefix).resolve()
            try:
                sys.pycache_prefix = str(cache_root)
                cache = Path(
                    importlib.util.cache_from_source(str(runner))
                ).resolve()
                self.assertTrue(cache.is_relative_to(cache_root))
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_bytes(bytecode)
                verify(self.root, run_tests=False)
                self.assertFalse(marker.exists())
                self.assertTrue(cache.exists())
            finally:
                sys.pycache_prefix = previous_cache_prefix
        self.assertFalse(cache_root.exists())


if __name__ == "__main__":
    unittest.main()
