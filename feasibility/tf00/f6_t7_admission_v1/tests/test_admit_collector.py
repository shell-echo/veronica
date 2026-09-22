import copy
import io
import json
import os
import shutil
import struct
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock


HERE = Path(__file__).resolve().parent
NAMESPACE = HERE.parent
sys.path.insert(0, str(NAMESPACE))

import admit_collector as subject
import verify_admission_tool as verifier


class FakeResponse:
    def __init__(self, status, body=b"", headers=None, fail_after=None):
        self.status = status
        self.body = body
        self.offset = 0
        self.headers = list(headers or [("Content-Type", "application/json")])
        self.peer_cert_der = b"fake-peer-certificate"
        self.closed = False
        self.fail_after = fail_after
        self.read_counts = []

    def read(self, count):
        self.read_counts.append(count)
        if self.fail_after is not None and self.offset >= self.fail_after:
            raise OSError("synthetic read failure")
        value = self.body[self.offset:self.offset + count]
        self.offset += len(value)
        return value

    def close(self):
        self.closed = True


class FakeTransport:
    def __init__(self, responses):
        self.responses = {key: list(value) for key, value in responses.items()}
        self.calls = []

    def open(self, url, headers, deadline, clock):
        self.calls.append((url, dict(headers), deadline))
        queue = self.responses.get(url)
        if not queue:
            raise AssertionError("unexpected request: %s" % url)
        return queue.pop(0)


class FakeClock:
    def __init__(self):
        self.value = 0.0

    def __call__(self):
        return self.value

    def sleep(self, amount):
        self.value += amount


class FakeProcessAdapter:
    def __init__(self, batches=None, setup_error=False, term_stops=True,
                 wait_succeeds=True, close_error=False, signal_error=False):
        self.batches = list(batches or [])
        self.setup_error = setup_error
        self.term_stops = term_stops
        self.wait_succeeds = wait_succeeds
        self.started = False
        self.waited = False
        self.group_present = False
        self.signals = []
        self.closed = False
        self.close_error = close_error
        self.signal_error = signal_error

    def start(self):
        self.started = True
        self.group_present = True
        if self.setup_error:
            raise OSError("synthetic setup failure")

    def has_streams(self):
        return bool(self.batches)

    def read_ready(self, timeout):
        batch = self.batches.pop(0)
        if batch == "idle":
            return []
        return batch

    def close_io(self):
        self.closed = True
        if self.close_error:
            raise OSError("synthetic close failure")

    def group_absent(self):
        return not self.group_present

    def signal_group(self, sig):
        if self.waited:
            raise AssertionError("signal after wait")
        if self.signal_error:
            raise PermissionError("synthetic signal failure")
        self.signals.append(sig)
        if sig == subject.signal.SIGKILL or self.term_stops:
            self.group_present = False
        return True

    def wait(self, timeout):
        if not self.wait_succeeds:
            raise TimeoutError("synthetic wait failure")
        self.waited = True
        self.group_present = False
        return 0


class AdmissionToolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = subject.load_policy(NAMESPACE / "REQUEST_POLICY.json")

    def test_strict_json_rejects_duplicate_keys(self):
        with self.assertRaises(ValueError):
            subject.strict_json_bytes(b'{"a":1,"a":2}')

    def test_policy_and_seed_are_exact(self):
        self.assertEqual(self.policy["schema"], subject.SCHEMA)
        seed = subject.validate_https_url(self.policy["seed_urls"][0], self.policy)
        self.assertEqual(seed, self.policy["seed_urls"][0])

    def test_url_rejects_scheme_credentials_host_path_and_query_secret(self):
        bad = [
            "http://api.github.com/repos/open-telemetry/opentelemetry-collector-releases/releases/latest",
            "https://u:p@api.github.com/repos/open-telemetry/opentelemetry-collector-releases/releases/latest",
            "https://example.com/repos/open-telemetry/opentelemetry-collector-releases/releases/latest",
            "https://api.github.com/repos/open-telemetry/../private",
            "https://api.github.com/repos/open-telemetry/%252e%252e/private",
            "https://api.github.com/repos/open-telemetry/opentelemetry-collector/releases?token=x",
        ]
        for url in bad:
            with self.subTest(url=url), self.assertRaises(subject.AdmissionFailure):
                subject.validate_https_url(url, self.policy)

    def test_redirect_revalidates_and_records_bodies(self):
        first = self.policy["seed_urls"][0]
        second = "https://api.github.com/repos/open-telemetry/opentelemetry-collector-releases/releases/1"
        transport = FakeTransport({
            first: [FakeResponse(302, b"move", [("Location", second),
                                                   ("Content-Type", "text/plain")])],
            second: [FakeResponse(200, b"{}")],
        })
        ledger = subject.EvidenceLedger(1024)
        client = subject.BoundedOfficialClient(self.policy, ledger, transport=transport)
        body, final = client.get_bytes(first)
        self.assertEqual(body, b"{}")
        self.assertEqual(final, second)
        self.assertEqual([entry["body"] for entry in ledger.entries], [b"move", b"{}"])
        self.assertTrue(all(call[1]["User-Agent"] for call in transport.calls))

    def test_redirect_to_unlisted_host_is_rejected(self):
        first = self.policy["seed_urls"][0]
        response = FakeResponse(302, b"", [("Location", "https://evil.invalid/a")])
        ledger = subject.EvidenceLedger(1024)
        client = subject.BoundedOfficialClient(
            self.policy, ledger,
            transport=FakeTransport({first: [response]}),
        )
        with self.assertRaises(subject.AdmissionFailure) as caught:
            client.get_bytes(first)
        self.assertEqual(caught.exception.reason, "acquisition-unknown")
        self.assertTrue(response.closed)
        self.assertEqual(len(ledger.entries), 1)
        self.assertEqual(ledger.entries[0]["status"], 302)
        self.assertEqual(ledger.entries[0]["headers"]["location_host"],
                         "evil.invalid")
        self.assertEqual(ledger.entries[0]["headers"]["header_validation_error"],
                         "location-rejected")

    def test_over_cap_headers_are_redacted_and_recorded_before_rejection(self):
        policy = copy.deepcopy(self.policy)
        policy["caps"]["header_bytes"] = 8
        first = policy["seed_urls"][0]
        secret = "header-secret-value"
        response = FakeResponse(200, b"body", [("X-Long", secret)])
        ledger = subject.EvidenceLedger(1024)
        client = subject.BoundedOfficialClient(
            policy, ledger, transport=FakeTransport({first: [response]})
        )
        with self.assertRaises(subject.AdmissionFailure) as caught:
            client.get_bytes(first)
        self.assertEqual(caught.exception.reason, "acquisition-unknown")
        self.assertEqual(len(ledger.entries), 1)
        headers = ledger.entries[0]["headers"]
        self.assertEqual(headers["header_validation_error"],
                         "header-cap-exceeded")
        self.assertGreater(headers["header_bytes_observed"], 8)
        self.assertNotIn(secret, json.dumps(headers, sort_keys=True))
        self.assertEqual(ledger.entries[0]["body"], b"body")

    def test_redirect_location_query_is_digested_not_retained(self):
        first = self.policy["seed_urls"][0]
        secret = "signed-secret-value"
        second = ("https://release-assets.githubusercontent.com/object"
                  "?a=1&sig=" + secret)
        transport = FakeTransport({
            first: [FakeResponse(302, b"move", [("Location", second)])],
            second: [FakeResponse(200, b"artifact")],
        })
        ledger = subject.EvidenceLedger(1024)
        client = subject.BoundedOfficialClient(
            self.policy, ledger, transport=transport
        )
        body, final = client.get_bytes(first)
        self.assertEqual(body, b"artifact")
        self.assertEqual(final, second)
        serialized = json.dumps(ledger.entries, default=lambda value: "<bytes>",
                                sort_keys=True)
        self.assertNotIn(secret, serialized)
        self.assertEqual(ledger.entries[0]["headers"]["location_url"],
                         "https://release-assets.githubusercontent.com/object")
        self.assertEqual(ledger.entries[0]["headers"]["location_query_names"],
                         ["a", "sig"])

    def test_canonical_url_is_never_requested_twice(self):
        first = self.policy["seed_urls"][0]
        transport = FakeTransport({first: [FakeResponse(200, b"{}"),
                                            FakeResponse(200, b"{}")]})
        client = subject.BoundedOfficialClient(
            self.policy, subject.EvidenceLedger(1024), transport=transport
        )
        client.get_bytes(first)
        with self.assertRaises(subject.AdmissionFailure):
            client.get_bytes(first)

    def test_metadata_and_total_caps_fail_closed(self):
        policy = copy.deepcopy(self.policy)
        policy["caps"]["metadata_response_bytes"] = 3
        first = policy["seed_urls"][0]
        client = subject.BoundedOfficialClient(
            policy, subject.EvidenceLedger(1024),
            transport=FakeTransport({first: [FakeResponse(200, b"1234")]}),
        )
        with self.assertRaises(subject.AdmissionFailure):
            client.get_bytes(first)

        policy = copy.deepcopy(self.policy)
        policy["caps"]["total_transfer_bytes"] = 3
        first = policy["seed_urls"][0]
        response = FakeResponse(200, b"1234")
        client = subject.BoundedOfficialClient(
            policy, subject.EvidenceLedger(1024),
            transport=FakeTransport({first: [response]}),
        )
        with self.assertRaises(subject.AdmissionFailure):
            client.get_bytes(first)
        self.assertEqual(client.ledger.entries[0]["body"], b"123")
        self.assertEqual(client.total_transfer, 3)
        self.assertTrue(all(count <= 3 for count in response.read_counts))

    def test_evidence_bundle_is_length_delimited_and_bounded(self):
        ledger = subject.EvidenceLedger(4)
        ledger.add_inline("https://example", 200, "text/plain", {}, b"cert", b"1234")
        bundle, offsets = ledger.bundle_bytes()
        self.assertTrue(bundle.startswith(b"veronica-official-evidence-bundle-v1\n"))
        self.assertEqual(len(offsets), 1)
        with self.assertRaises(subject.AdmissionFailure):
            ledger.add_inline("https://example/2", 200, "text/plain", {}, b"cert", b"x")

    def test_evidence_aggregate_cap_retains_triggering_response_externally(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "overflow"
            ledger = subject.EvidenceLedger(3, overflow_root=root)
            with self.assertRaises(subject.AdmissionFailure) as caught:
                ledger.add_inline("https://example.test/value", 200, "text/plain",
                                  {}, b"cert", b"four")
            self.assertEqual(caught.exception.reason, "evidence-bundle-incomplete")
            self.assertEqual(caught.exception.facts["body_size"], 4)
            retained = root / "official-response-0000.bin"
            self.assertEqual(retained.read_bytes(), b"four")
            self.assertEqual(ledger.entries[0]["body_external"], str(retained))
            self.assertEqual(ledger.entries[0]["body_sha256"],
                             subject.sha256_bytes(b"four"))

    def test_signed_query_is_digested_not_retained_in_evidence(self):
        fields = subject.evidence_url_fields(
            "https://release-assets.githubusercontent.com/object?a=1&sig=secret-value"
        )
        self.assertEqual(fields["url"],
                         "https://release-assets.githubusercontent.com/object")
        self.assertEqual(fields["url_query_names"], ["a", "sig"])
        self.assertNotIn("secret-value", json.dumps(fields, sort_keys=True))
        self.assertEqual(len(fields["url_query_sha256"]), 64)

    def test_download_read_failure_retains_bounded_partial_evidence(self):
        url = "https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/v1/a"
        response = FakeResponse(200, b"abcdef", fail_after=1)
        client = subject.BoundedOfficialClient(
            self.policy, subject.EvidenceLedger(1024),
            transport=FakeTransport({url: [response]}),
        )
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "artifact"
            with self.assertRaises(subject.AdmissionFailure) as caught:
                client.download_artifact(url, target)
            self.assertEqual(caught.exception.reason, "evidence-bundle-incomplete")
            self.assertFalse(target.exists())
            self.assertFalse(Path(str(target) + ".part").exists())
            retained = Path(str(target) + ".partial-evidence")
            self.assertEqual(retained.read_bytes(), b"abcdef")
            self.assertEqual(client.ledger.entries[-1]["body_external"], str(retained))

    def _tar(self, entries):
        handle = tempfile.NamedTemporaryFile(suffix=".tar.gz", delete=False)
        handle.close()
        with tarfile.open(handle.name, "w:gz") as archive:
            for entry in entries:
                info = tarfile.TarInfo(entry["name"])
                info.mode = entry.get("mode", 0o755)
                if entry.get("type") == "symlink":
                    info.type = tarfile.SYMTYPE
                    info.linkname = "target"
                    archive.addfile(info)
                else:
                    data = entry.get("data", b"x")
                    info.size = len(data)
                    archive.addfile(info, io.BytesIO(data))
        return Path(handle.name)

    def test_safe_tar_extracts_regular_file(self):
        archive = self._tar([{"name": "otelcol", "data": b"binary"}])
        try:
            with tempfile.TemporaryDirectory() as directory:
                destination = Path(directory) / "out"
                files = subject.safe_extract_tar(archive, destination, self.policy)
                self.assertEqual([path.name for path in files], ["otelcol"])
                self.assertEqual((destination / "otelcol").read_bytes(), b"binary")
        finally:
            archive.unlink()

    def test_tar_rejects_traversal_link_collision_and_setid(self):
        cases = [
            [{"name": "../escape"}],
            [{"name": "link", "type": "symlink"}],
            [{"name": "A"}, {"name": "a"}],
            [{"name": "setid", "mode": 0o4755}],
        ]
        for entries in cases:
            archive = self._tar(entries)
            try:
                with tempfile.TemporaryDirectory() as directory:
                    with self.assertRaises(subject.AdmissionFailure):
                        subject.safe_extract_tar(archive, Path(directory) / "out", self.policy)
            finally:
                archive.unlink()

    def test_tar_expansion_cap(self):
        policy = copy.deepcopy(self.policy)
        policy["archive"]["max_expanded_bytes"] = 1
        archive = self._tar([{"name": "otelcol", "data": b"xx"}])
        try:
            with tempfile.TemporaryDirectory() as directory:
                with self.assertRaises(subject.AdmissionFailure):
                    subject.safe_extract_tar(archive, Path(directory) / "out", policy)
        finally:
            archive.unlink()

    def test_tar_member_cap_is_checked_while_iterating(self):
        policy = copy.deepcopy(self.policy)
        policy["archive"]["max_members"] = 1
        archive = self._tar([{"name": "one"}, {"name": "two"}])
        try:
            with tempfile.TemporaryDirectory() as directory:
                with self.assertRaises(subject.AdmissionFailure) as caught:
                    subject.safe_extract_tar(archive, Path(directory) / "out", policy)
                self.assertEqual(caught.exception.reason, "archive-unsafe")
                self.assertFalse((Path(directory) / "out").exists())
        finally:
            archive.unlink()

    def test_checksum_requires_one_exact_match(self):
        body = b"a" * 64 + b"  artifact.tar.gz\n"
        self.assertEqual(subject.parse_checksum(body, "artifact.tar.gz"), "a" * 64)
        with self.assertRaises(subject.AdmissionFailure):
            subject.parse_checksum(body + body, "artifact.tar.gz")

    def test_sbom_must_bind_exact_artifact_name_or_digest(self):
        digest = "b" * 64
        spdx = json.dumps({
            "spdxVersion": "SPDX-2.3",
            "packages": [{
                "name": "otelcol_1.2.3_darwin_arm64.tar.gz",
                "checksums": [{"algorithm": "SHA256", "checksumValue": digest}],
            }],
            "files": [],
        }).encode("utf-8")
        self.assertTrue(subject.sbom_binds_artifact(
            spdx,
            "otelcol_1.2.3_darwin_arm64.tar.gz", digest,
        ))
        self.assertFalse(subject.sbom_binds_artifact(b'{"name":"other"}',
                                                     "artifact", digest))
        cross_object = json.dumps({
            "spdxVersion": "SPDX-2.3",
            "packages": [
                {"name": "otelcol_1.2.3_darwin_arm64.tar.gz",
                 "checksums": [{"algorithm": "SHA256", "checksumValue": "c" * 64}]},
                {"name": "other",
                 "checksums": [{"algorithm": "SHA256", "checksumValue": digest}]},
            ],
            "files": [],
        }).encode("utf-8")
        self.assertFalse(subject.sbom_binds_artifact(
            cross_object, "otelcol_1.2.3_darwin_arm64.tar.gz", digest
        ))

    def test_asset_name_release_notes_and_signature_detection_fail_closed(self):
        for name in ("../otelcol.sbom.json", "dir/file.spdx.json",
                     "encoded%2fname.spdx.json", ".."):
            with self.subTest(name=name), self.assertRaises(subject.AdmissionFailure):
                subject.safe_asset_basename(name)
        self.assertEqual(subject.safe_asset_basename("otelcol.spdx.json"),
                         "otelcol.spdx.json")
        self.assertFalse(subject.release_notes_cover_upgrade_exit("Upgrade notes only"))
        self.assertTrue(subject.release_notes_cover_upgrade_exit(
            "## Upgrade instructions\nsteps\n## Rollback procedure\nsteps"
        ))
        names = subject.signature_asset_names([
            {"name": "artifact.asc"}, {"name": "certificate.pem"},
            {"name": "build.intoto"}, {"name": "build.intoto.jsonl"},
            {"name": "artifact.sigstore.json"},
            {"name": "checksums.txt"},
        ])
        self.assertEqual(names,
                         ["artifact.asc", "artifact.sigstore.json",
                          "build.intoto", "build.intoto.jsonl",
                          "certificate.pem"])

    def test_structural_binary_component_and_listener_parsers(self):
        minimum = (13 << 16) | (2 << 8) | 1
        build = struct.pack("<6I", 0x32, 24, 1, minimum, minimum, 0)
        signature = struct.pack("<4I", 0x1D, 16, 0, 0)
        header = struct.pack("<8I", 0xFEEDFACF, 0x0100000C, 0, 2, 2,
                             len(build) + len(signature), 0, 0)
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / "otelcol"
            binary.write_bytes(header + build + signature)
            parsed = subject.parse_macho_arm64_executable(binary)
        self.assertEqual(parsed, {
            "architecture": "arm64",
            "file_type": "MH_EXECUTE",
            "has_code_signature": True,
            "minimum_macos": "13.2.1",
        })
        manifest = """
- gomod: go.opentelemetry.io/collector/receiver/otlpreceiver v1.2.3
- gomod: go.opentelemetry.io/collector/exporter/otlpexporter v1.2.3
"""
        self.assertEqual(subject.parse_component_manifest(manifest), [
            "go.opentelemetry.io/collector/exporter/otlpexporter",
            "go.opentelemetry.io/collector/receiver/otlpreceiver",
        ])
        with self.assertRaises(subject.AdmissionFailure):
            subject.parse_component_manifest(manifest.splitlines()[1])
        listener_source = """
func inheritedListener() {
    raw := os.Getenv("LISTEN_FDS")
    count, err := strconv.Atoi(raw)
    if count < 1 { return nil }
    file := os.NewFile(3, "listener")
    listener, err := net.FileListener(file)
    return listener
}
"""
        self.assertEqual(subject.listener_handoff_from_source(listener_source),
                         "inherited-fd")
        self.assertIsNone(subject.listener_handoff_from_source("net.Listen(\"tcp\", \":4317\")"))
        self.assertIsNone(subject.listener_handoff_from_source("""
// os.Getenv("LISTEN_FDS"); net.FileListener(file)
func one() { _ = os.Getenv("LISTEN_FDS") }
func two() { _ = net.FileListener(file) }
"""))

    def test_macho_commands_must_exactly_fill_declared_bounded_region(self):
        minimum = (13 << 16)
        command = struct.pack("<6I", 0x32, 24, 1, minimum, minimum, 0)
        header = struct.pack("<8I", 0xFEEDFACF, 0x0100000C, 0, 2, 1, 32, 0, 0)
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / "otelcol"
            binary.write_bytes(header + command + b"padding!")
            with self.assertRaises(subject.AdmissionFailure):
                subject.parse_macho_arm64_executable(binary)

    def test_asset_selection_rejects_draft_prerelease_and_ambiguity(self):
        release = {"draft": False, "prerelease": False, "tag_name": "v1.2.3",
                   "assets": [
                       {"name": "otelcol_1.2.3_darwin_arm64.tar.gz"},
                       {"name": "otelcol_1.2.3_checksums.txt"},
                   ]}
        tag, artifact, checksum, sboms = subject.select_assets(release, self.policy)
        self.assertEqual(tag, "v1.2.3")
        self.assertEqual(artifact["name"], "otelcol_1.2.3_darwin_arm64.tar.gz")
        self.assertEqual(checksum["name"], "otelcol_1.2.3_checksums.txt")
        self.assertEqual(sboms, [])
        release["prerelease"] = True
        with self.assertRaises(subject.AdmissionFailure):
            subject.select_assets(release, self.policy)

    def test_process_reducer_requires_wait_and_group_absence(self):
        self.assertFalse(subject.reduce_process_events(["leader-waited"])["cleanup_proven"])
        state = subject.reduce_process_events(["term-sent", "kill-sent",
                                               "leader-waited", "group-absent"])
        self.assertTrue(state["cleanup_proven"])
        self.assertTrue(state["term_sent"])
        self.assertTrue(state["kill_sent"])
        with self.assertRaises(ValueError):
            subject.reduce_process_events(["invented"])

    def test_fake_process_adapter_covers_term_kill_wait_and_setup_failure(self):
        clock = FakeClock()
        adapter = FakeProcessAdapter(
            batches=[[('stdout', b'ok', False), ('stderr', b'', True)]],
            term_stops=False,
        )
        output, state, returncode = subject.supervise_process(
            adapter, 16, 1.0, 0.05, clock=clock, sleeper=clock.sleep
        )
        self.assertEqual(bytes(output['stdout']), b'ok')
        self.assertTrue(state['leader_waited'])
        self.assertTrue(state['group_absent'])
        self.assertEqual(adapter.signals,
                         [subject.signal.SIGTERM, subject.signal.SIGKILL])
        self.assertEqual(returncode, 0)
        self.assertTrue(adapter.closed)

        clock = FakeClock()
        adapter = FakeProcessAdapter(setup_error=True)
        with self.assertRaises(subject.AdmissionFailure):
            subject.supervise_process(
                adapter, 16, 1.0, 0.05, clock=clock, sleeper=clock.sleep
            )
        self.assertTrue(adapter.waited)
        self.assertTrue(adapter.closed)
        self.assertEqual(adapter.signals, [subject.signal.SIGTERM])

    def test_fake_process_timeout_overflow_and_unreaped_are_fail_closed(self):
        clock = FakeClock()
        adapter = FakeProcessAdapter(batches=['idle', 'idle'])
        def advancing_read(timeout):
            clock.sleep(timeout)
            return []
        adapter.read_ready = advancing_read
        output, state, _returncode = subject.supervise_process(
            adapter, 8, 0.1, 0.05, clock=clock, sleeper=clock.sleep
        )
        self.assertTrue(state['timeout'])
        self.assertEqual(bytes(output['stdout']), b'')

        adapter = FakeProcessAdapter(batches=[[('stdout', b'0123456789', False)]])
        output, state, _returncode = subject.supervise_process(adapter, 4, 1, 0.01)
        self.assertTrue(state['overflow'])
        self.assertEqual(bytes(output['stdout']), b'0123')

        adapter = FakeProcessAdapter(batches=[], wait_succeeds=False)
        with self.assertRaises(subject.AdmissionFailure) as caught:
            subject.supervise_process(adapter, 4, 1, 0.01)
        self.assertEqual(caught.exception.reason, 'cleanup-unproven')

        for adapter in (FakeProcessAdapter(close_error=True),
                        FakeProcessAdapter(signal_error=True)):
            with self.subTest(adapter=type(adapter).__name__), \
                    self.assertRaises(subject.AdmissionFailure) as caught:
                subject.supervise_process(adapter, 4, 1, 0.01)
            self.assertEqual(caught.exception.reason, 'cleanup-unproven')

    def test_https_setup_and_artifact_durability_failures_are_cleanup_unknown(self):
        class BrokenConnection:
            def __init__(self, *_args, **_kwargs):
                self.sock = None

            def request(self, *_args, **_kwargs):
                raise OSError("request failed")

            def close(self):
                raise OSError("close failed")

        transport = subject.DirectHTTPSTransport()
        with mock.patch.object(subject.http.client, "HTTPSConnection", BrokenConnection):
            with self.assertRaises(subject.AdmissionFailure) as caught:
                transport.open("https://api.github.com/value", {}, 1.0, lambda: 0.0)
        self.assertEqual(caught.exception.reason, "cleanup-unproven")

        url = ("https://github.com/open-telemetry/"
               "opentelemetry-collector-releases/releases/download/v1/a")
        response = FakeResponse(200, b"artifact")
        client = subject.BoundedOfficialClient(
            self.policy, subject.EvidenceLedger(1024),
            transport=FakeTransport({url: [response]}),
        )
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "artifact"
            with mock.patch.object(subject, "_fsync_directory",
                                   side_effect=OSError("fsync failed")):
                with self.assertRaises(subject.AdmissionFailure) as caught:
                    client.download_artifact(url, target)
            self.assertEqual(caught.exception.reason, "cleanup-unproven")
            self.assertTrue(target.exists())

    def test_no_replace_publication_and_stale_temp(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            final = root / "X.json"
            subject.publish_no_replace(final, b"one", ".tmp-admission-run-1")
            self.assertEqual(final.read_bytes(), b"one")
            self.assertFalse((root / ".X.json.tmp-admission-run-1").exists())
            with self.assertRaises(FileExistsError):
                subject.publish_no_replace(final, b"two", ".tmp-admission-run-1")

    def test_publication_crash_windows_are_distinguishable(self):
        for stage, final_expected, temp_expected in [
            ('temp-fsynced', False, True),
            ('final-linked', True, True),
            ('temp-unlinked', True, False),
        ]:
            with self.subTest(stage=stage), tempfile.TemporaryDirectory() as directory:
                final = Path(directory) / 'X.json'
                def hook(current):
                    if current == stage:
                        raise RuntimeError('synthetic crash')
                with self.assertRaises(RuntimeError):
                    subject.publish_no_replace(final, b'x', '.tmp-admission-run-1', hook=hook)
                self.assertEqual(final.exists(), final_expected)
                self.assertEqual((Path(directory) / '.X.json.tmp-admission-run-1').exists(),
                                 temp_expected)

    def test_gate_order_forbids_scratch_and_network_before_attempt(self):
        order = subject.GateOrder()
        with self.assertRaises(RuntimeError):
            order.before_scratch()
        with self.assertRaises(RuntimeError):
            order.before_network()
        order.attempt_published()
        order.before_scratch()
        with self.assertRaises(RuntimeError):
            order.before_network()
        order.scratch_was_created()
        order.before_network()

    def test_reason_partitions_are_disjoint(self):
        controlled = set(self.policy['reason_codes']['controlled'])
        reconciliation = set(self.policy['reason_codes']['reconciliation_only'])
        self.assertFalse(controlled & reconciliation)
        self.assertEqual(reconciliation,
                         {'attempt-witness-publication-incomplete', 'cleanup-unproven'})

    def test_cache_manifest_captures_empty_directories_and_rejects_symlinks(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            empty = root / "empty"
            empty.mkdir()
            (root / "file").write_bytes(b"value")
            manifest = subject.cache_manifest(root)
            by_path = {record["path"]: record
                       for record in manifest["directories"]}
            self.assertEqual(set(by_path), {".", "empty"})
            self.assertEqual(by_path["empty"]["children"], [])
            self.assertEqual([record["path"] for record in manifest["files"]],
                             ["file"])
            (root / "unsafe").symlink_to("file")
            with self.assertRaises(ValueError):
                subject.cache_manifest(root)

    def test_execution_lock_manifest_binds_reviewed_and_upstream_bytes(self):
        source_root = NAMESPACE.parents[2]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative in sorted(subject.GATE_A_PATHS |
                                   set(subject.UPSTREAM_LOCKS)):
                source = source_root / relative
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(source), str(target))
            records = []
            for relative in sorted(subject.GATE_A_PATHS):
                digest, size = subject.sha256_file(root / relative)
                records.append({"bytes": size, "path": relative,
                                "sha256": digest})
            manifest = {
                "execution_baseline": subject.EXECUTION_BASELINE,
                "files": records,
                "schema": "veronica-f6-t7-gate-a-review-v2",
                "upstream": subject.UPSTREAM_LOCKS,
            }
            manifest_bytes = subject.canonical_json(manifest)
            manifest_digest = subject.sha256_bytes(manifest_bytes)
            review = root / "review.json"
            review.write_bytes(manifest_bytes)
            control = (root /
                       "plans/TF00_F6_T7_ARTIFACT_ADMISSION_OFFLINE_CANDIDATE.md")
            control.parent.mkdir(parents=True, exist_ok=True)
            control.write_text(
                "FinalPlanReviewCounts=0/0/0\n"
                "Action1DispatchAuthorization=consumed\n"
                "GateAReviewState=passed\n"
                "GateACorrectedManifestSHA256=sha256:%s\n" % manifest_digest,
                encoding="utf-8",
            )
            self.assertEqual(
                subject.verify_execution_locks(root, review, manifest_digest),
                manifest,
            )
            locked = root / sorted(subject.GATE_A_PATHS)[0]
            locked.write_bytes(locked.read_bytes() + b"\n")
            with self.assertRaises(ValueError):
                subject.verify_execution_locks(root, review, manifest_digest)

    def test_project_control_execution_manifest_binds_all_four_readers(self):
        gate_a_digest = "a" * 64
        tuple_text = (
            "CurrentF6T7ArtifactAdmissionOfflineCandidate="
            "{f6-t7-artifact-admission-offline-candidate, in_progress, "
            "gate-b-single-bounded-attempt, four-path-ProjectControl-plus-five-static}; "
            "token=f6-t7-artifact-admission-offline-candidate-action1-gate-b-v1"
        )
        detail = (
            "PlanInput=f6-t7-observability-readiness-accepted-v1; "
            "CurrentGate=Gate-B; GateAReviewState=passed; "
            "GateAFinalReviewCounts=0/0/0; "
            "GateAFinalCandidateManifestSHA256=sha256:%s; "
            "ProjectControlExecutionLock=external-manifest-required; "
            "NetworkAuthorization=consumed-single-attempt; NoRetry=true" %
            gate_a_digest
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            records = []
            for relative in sorted(subject.PROJECT_CONTROL_PATHS):
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("`%s`\n`%s`\n" % (tuple_text, detail),
                                encoding="utf-8")
                digest, size = subject.sha256_file(path)
                records.append({"bytes": size, "path": relative,
                                "sha256": digest})
            manifest = {
                "files": records,
                "gate_a_review_manifest_sha256": gate_a_digest,
                "schema": "veronica-f6-t7-project-control-execution-lock-v1",
            }
            data = subject.canonical_json(manifest)
            path = root / "project-control-lock.json"
            path.write_bytes(data)
            digest = subject.sha256_bytes(data)
            self.assertEqual(subject.verify_project_control_locks(
                root, path, digest, gate_a_digest
            ), manifest)
            changed = root / "STATUS.md"
            changed.write_bytes(changed.read_bytes() + b"drift")
            with self.assertRaises(ValueError):
                subject.verify_project_control_locks(
                    root, path, digest, gate_a_digest
                )

    def test_projection_rejects_outputs_scratch_candidate_and_extra(self):
        inventory = {name: {"bytes": 1, "sha256": "0" * 64}
                     for name in verifier.EXPECTED}
        self.assertEqual(verifier.verify_projection(inventory, [], False, False), [])
        errors = verifier.verify_projection(
            dict(inventory, **{"extra": {"bytes": 1, "sha256": "0" * 64}}),
            ["ATTEMPT_STARTED.json"], True, True,
        )
        self.assertIn("exact-tree-mismatch", errors)
        self.assertIn("conditional-output-present", errors)
        self.assertIn("scratch-present", errors)
        self.assertIn("candidate-root-present", errors)

    def test_sanitize_environment_removes_proxy_credential_and_ca_overrides(self):
        old = dict(os.environ)
        try:
            os.environ["HTTPS_PROXY"] = "http://proxy.invalid"
            os.environ["GITHUB_TOKEN"] = "sentinel"
            os.environ["SSL_CERT_FILE"] = "/sentinel"
            removed = subject.sanitize_environment()
            self.assertEqual(set(removed), {"GITHUB_TOKEN", "HTTPS_PROXY", "SSL_CERT_FILE"})
            self.assertNotIn("GITHUB_TOKEN", os.environ)
        finally:
            os.environ.clear()
            os.environ.update(old)

    def test_static_verifier_passes_current_tree_without_side_effects(self):
        project_root = NAMESPACE.parents[2]
        result = verifier.verify(project_root)
        self.assertEqual(result["state"], "passed")
        self.assertFalse(result["network_performed"])
        self.assertFalse(result["scratch_present"])
        self.assertFalse(result["candidate_root_present"])


if __name__ == "__main__":
    unittest.main()
