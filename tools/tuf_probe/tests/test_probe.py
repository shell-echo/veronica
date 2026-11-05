"""Protocol failures use separately signed synthetic metadata, never real authority."""
from datetime import datetime, timedelta, timezone
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from probe import CHECKS, check_network_environment, verify_repository
from securesystemslib.signer import CryptoSigner
from tuf.api import exceptions
from tuf.api.metadata import (DelegatedRole, Delegations, Metadata, MetaFile, Root,
                              Snapshot, TargetFile, Targets, Timestamp)
from tuf.ngclient.fetcher import FetcherInterface

META = 'https://metadata.example/'
TARGETS = 'https://targets.example/'
PAYLOAD = b'synthetic fixture target\n'
TRUSTED_ROOT_PAYLOAD = b'{"synthetic":true}\n'
NPM_KEYS = 'registry.npmjs.org/keys.json'
NPM_PAYLOAD = b'{"synthetic":"npm-keys"}\n'


class MemoryFetcher(FetcherInterface):
    def __init__(self, files):
        self.files = files
        self.calls = []

    def _fetch(self, url):
        self.calls.append(url)
        if url not in self.files:
            raise exceptions.DownloadHTTPError('synthetic missing file', 404)
        yield self.files[url]


def repository(*, expired_timestamp=False, expired_final_root=False,
               missing_old_signature=False, expired_bootstrap=False,
               partial_old_threshold=False, missing_new_signature=False,
               target_name='artifact.pub', expired_targets=False, delegated=False,
               expired_delegation=False, bad_delegate_signature=False, wrong_delegation_path=False):
    now = datetime.now(timezone.utc)
    old = CryptoSigner.generate_ed25519()
    new = CryptoSigner.generate_ed25519()
    def root(version, root_signer, expires):
        r = Root(version=version, expires=expires, consistent_snapshot=False)
        for role in ['root', 'timestamp', 'snapshot', 'targets']:
            r.add_key((root_signer if role == 'root' else old).public_key, role)
        return Metadata(r)
    first = root(1, old, now + timedelta(days=-1 if expired_bootstrap else 2))
    if partial_old_threshold:
        extra = CryptoSigner.generate_ed25519()
        first.signed.add_key(extra.public_key, 'root')
        first.signed.roles['root'].threshold = 2
    first.sign(old)
    if partial_old_threshold:
        first.sign(extra, append=True)
    seed = first.to_bytes()
    second = root(2, new, now + timedelta(days=-1 if expired_final_root else 2))
    if not missing_old_signature:
        second.sign(old)
    if not missing_new_signature:
        second.sign(new, append=True)
    payload = {NPM_KEYS: NPM_PAYLOAD, 'trusted_root.json': TRUSTED_ROOT_PAYLOAD}.get(target_name, PAYLOAD)
    target = Metadata(Targets(expires=now + timedelta(days=-1 if expired_targets else 1),
                              targets={} if delegated else {target_name: TargetFile.from_data(target_name, payload)}))
    extra_files = {}
    if delegated:
        delegate = CryptoSigner.generate_ed25519()
        role = 'registry.npmjs.org'
        key = delegate.public_key
        target.signed.delegations = Delegations(
            keys={key.keyid: key},
            roles={role: DelegatedRole(role, [key.keyid], 1, True,
                                      paths=['other.example/*' if wrong_delegation_path else 'registry.npmjs.org/*'])})
        delegated_meta = Metadata(Targets(
            expires=now + timedelta(days=-1 if expired_delegation else 1),
            targets={target_name: TargetFile.from_data(target_name, payload)}))
        delegated_meta.sign(old if bad_delegate_signature else delegate)
        extra_files[META + role + '.json'] = delegated_meta.to_bytes()
    target.sign(old)
    target_bytes = target.to_bytes()
    snapshot_meta = {'targets.json': MetaFile.from_data(1, target_bytes, ['sha256'])}
    if delegated:
        snapshot_meta['registry.npmjs.org.json'] = MetaFile.from_data(
            1, extra_files[META + 'registry.npmjs.org.json'], ['sha256'])
    snap = Metadata(Snapshot(expires=now + timedelta(days=1), meta=snapshot_meta))
    snap.sign(old)
    snap_bytes = snap.to_bytes()
    timestamp = Metadata(Timestamp(expires=now + timedelta(days=-1 if expired_timestamp else 1), snapshot_meta=MetaFile.from_data(1, snap_bytes, ['sha256'])))
    timestamp.sign(old)
    files = {META + '2.root.json': second.to_bytes(), META + 'timestamp.json': timestamp.to_bytes(),
             META + 'snapshot.json': snap_bytes, META + 'targets.json': target_bytes,
             TARGETS + target_name: payload}
    files.update(extra_files)
    return seed, MemoryFetcher(files)


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='tuf-fixture-', dir=CHECKS)
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name) / 'new-cache'

    def verify(self, seed, fetcher, *, seed_sha=None, target_sha=None,
               target_name='artifact.pub', target_size=None):
        payload = {NPM_KEYS: NPM_PAYLOAD, 'trusted_root.json': TRUSTED_ROOT_PAYLOAD}.get(target_name, PAYLOAD)
        return verify_repository(seed, seed_sha or hashlib.sha256(seed).hexdigest(), META, TARGETS,
                                 target_name, len(payload) if target_size is None else target_size,
                                 target_sha or hashlib.sha256(payload).hexdigest(), self.work, fetcher)

    def test_old_and_new_root_signatures_allow_rotation(self):
        seed, fetcher = repository()
        result = self.verify(seed, fetcher)
        self.assertEqual(result['metadata']['root']['version'], 2)
        self.assertEqual(result['target']['sha256'], hashlib.sha256(PAYLOAD).hexdigest())
        self.assertIn(TARGETS + 'artifact.pub', fetcher.calls)

    def test_expired_bootstrap_can_rotate_to_current_root(self):
        seed, fetcher = repository(expired_bootstrap=True)
        self.assertEqual(self.verify(seed, fetcher)['metadata']['root']['version'], 2)

    def test_wrong_bootstrap_is_rejected_before_fetch(self):
        seed, fetcher = repository()
        with self.assertRaisesRegex(ValueError, 'bootstrap digest mismatch'):
            self.verify(seed, fetcher, seed_sha='0' * 64)
        self.assertEqual(fetcher.calls, [])
        self.assertFalse(self.work.exists())

    def test_rotation_without_old_root_threshold_is_rejected(self):
        seed, fetcher = repository(missing_old_signature=True)
        with self.assertRaises(exceptions.UnsignedMetadataError):
            self.verify(seed, fetcher)
        self.assertNotIn(META + 'timestamp.json', fetcher.calls)

    def test_expired_final_root_is_rejected(self):
        seed, fetcher = repository(expired_final_root=True)
        with self.assertRaisesRegex(exceptions.ExpiredMetadataError, 'Final root.json is expired'):
            self.verify(seed, fetcher)
        self.assertNotIn(META + 'snapshot.json', fetcher.calls)
        self.assertNotIn(TARGETS + 'artifact.pub', fetcher.calls)

    def test_rotation_without_new_root_threshold_is_rejected(self):
        seed, fetcher = repository(missing_new_signature=True)
        with self.assertRaises(exceptions.UnsignedMetadataError):
            self.verify(seed, fetcher)
        self.assertNotIn(META + 'timestamp.json', fetcher.calls)

    def test_partial_old_root_quorum_is_rejected(self):
        seed, fetcher = repository(partial_old_threshold=True)
        with self.assertRaises(exceptions.UnsignedMetadataError):
            self.verify(seed, fetcher)
        self.assertNotIn(META + 'timestamp.json', fetcher.calls)

    def test_validly_signed_expired_timestamp_is_rejected(self):
        seed, fetcher = repository(expired_timestamp=True)
        with self.assertRaises(exceptions.ExpiredMetadataError):
            self.verify(seed, fetcher)
        self.assertNotIn(TARGETS + 'artifact.pub', fetcher.calls)

    def test_same_size_target_tampering_is_rejected(self):
        seed, fetcher = repository()
        fetcher.files[TARGETS + 'artifact.pub'] = PAYLOAD[:-1] + bytes([PAYLOAD[-1] ^ 1])
        with self.assertRaises(exceptions.LengthOrHashMismatchError):
            self.verify(seed, fetcher)

    def test_independent_target_expectation_is_enforced(self):
        seed, fetcher = repository()
        with self.assertRaisesRegex(ValueError, 'independent target digest mismatch'):
            self.verify(seed, fetcher, target_sha='0' * 64)
        self.assertNotIn(TARGETS + 'artifact.pub', fetcher.calls)

    def test_credential_environment_is_rejected(self):
        clean = {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'TMPDIR': self.temp.name, 'no_proxy': '*'}
        with patch.dict(os.environ, clean, clear=True):
            check_network_environment()
        with patch.dict(os.environ, {**clean, 'AWS_SECRET_ACCESS_KEY': 'synthetic-value'}, clear=True):
            with self.assertRaisesRegex(ValueError, 'unexpected inherited environment'):
                check_network_environment()

    def test_other_task_work_directory_is_rejected_before_fetch(self):
        seed, fetcher = repository()
        outside = CHECKS.parent / (self.work.parent.name + '-outside')
        self.assertFalse(outside.exists())
        with self.assertRaisesRegex(ValueError, 'owned checks child'):
            verify_repository(seed, hashlib.sha256(seed).hexdigest(), META, TARGETS,
                              'artifact.pub', len(PAYLOAD), hashlib.sha256(PAYLOAD).hexdigest(), outside, fetcher)
        self.assertEqual(fetcher.calls, [])
        self.assertFalse(outside.exists())

    def test_other_task_temporary_directory_is_rejected(self):
        env = {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'TMPDIR': str(CHECKS.parent), 'no_proxy': '*'}
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(ValueError, 'owned checks temporary directory'):
                check_network_environment()

    def test_macos_system_encoding_is_limited_to_current_uid_and_format(self):
        clean = {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'TMPDIR': self.temp.name, 'no_proxy': '*'}
        with patch.dict(os.environ, {**clean, '__CF_USER_TEXT_ENCODING': f'0x{os.getuid():X}:0x0:0x0'}, clear=True):
            check_network_environment()
        for encoding in [f'0x{os.getuid()+1:X}:0x0:0x0', 'not-a-system-encoding']:
            with self.subTest(encoding=encoding), patch.dict(os.environ, {**clean, '__CF_USER_TEXT_ENCODING': encoding}, clear=True):
                with self.assertRaisesRegex(ValueError, 'unexpected system text encoding'):
                    check_network_environment()

    def test_trusted_root_is_selected_and_verified(self):
        seed, fetcher = repository(target_name='trusted_root.json')
        result = self.verify(seed, fetcher, target_name='trusted_root.json')
        self.assertEqual(result['target'], {'name': 'trusted_root.json', 'size': len(TRUSTED_ROOT_PAYLOAD),
                                          'sha256': hashlib.sha256(TRUSTED_ROOT_PAYLOAD).hexdigest()})
        self.assertEqual((self.work / 'targets/trusted_root.json').read_bytes(), TRUSTED_ROOT_PAYLOAD)
        self.assertNotIn(TARGETS + 'artifact.pub', fetcher.calls)

    def test_unapproved_target_is_rejected_before_fetch(self):
        seed, fetcher = repository()
        with self.assertRaisesRegex(ValueError, 'unapproved target name'):
            self.verify(seed, fetcher, target_name='../unexpected.json')
        self.assertEqual(fetcher.calls, [])
        self.assertFalse(self.work.exists())

    def test_cli_rejects_unselected_or_unapproved_target(self):
        script = Path(__file__).resolve().parents[1] / 'probe.py'
        for extra, message in [([], '--target'), (['--target', '../unexpected.json'], 'invalid choice')]:
            with self.subTest(extra=extra):
                result = subprocess.run([sys.executable, '-I', '-B', str(script), '--work-dir', str(self.work), *extra],
                                        capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 2)
                self.assertIn(message, result.stderr)
                self.assertEqual(result.stdout, '')
                self.assertFalse(self.work.exists())

    def test_other_allowed_target_cannot_substitute_for_trusted_root(self):
        seed, fetcher = repository()
        with self.assertRaisesRegex(ValueError, 'requested target absent'):
            self.verify(seed, fetcher, target_name='trusted_root.json')
        self.assertNotIn(TARGETS + 'artifact.pub', fetcher.calls)
        self.assertNotIn(TARGETS + 'trusted_root.json', fetcher.calls)

    def test_trusted_root_independent_length_is_enforced(self):
        seed, fetcher = repository(target_name='trusted_root.json')
        with self.assertRaisesRegex(ValueError, 'independent target length mismatch'):
            self.verify(seed, fetcher, target_name='trusted_root.json', target_size=len(TRUSTED_ROOT_PAYLOAD)+1)
        self.assertNotIn(TARGETS + 'trusted_root.json', fetcher.calls)

    def test_trusted_root_independent_digest_is_enforced(self):
        seed, fetcher = repository(target_name='trusted_root.json')
        with self.assertRaisesRegex(ValueError, 'independent target digest mismatch'):
            self.verify(seed, fetcher, target_name='trusted_root.json', target_sha='0'*64)
        self.assertNotIn(TARGETS + 'trusted_root.json', fetcher.calls)

    def test_trusted_root_same_size_tampering_is_rejected(self):
        seed, fetcher = repository(target_name='trusted_root.json')
        fetcher.files[TARGETS + 'trusted_root.json'] = TRUSTED_ROOT_PAYLOAD[:-1] + bytes([TRUSTED_ROOT_PAYLOAD[-1] ^ 1])
        with self.assertRaises(exceptions.LengthOrHashMismatchError):
            self.verify(seed, fetcher, target_name='trusted_root.json')

    def test_validly_signed_expired_targets_is_rejected(self):
        seed, fetcher = repository(target_name='trusted_root.json', expired_targets=True)
        with self.assertRaisesRegex(exceptions.ExpiredMetadataError, 'New targets is expired'):
            self.verify(seed, fetcher, target_name='trusted_root.json')
        self.assertNotIn(TARGETS + 'trusted_root.json', fetcher.calls)


    def test_npm_keys_delegated_target_is_verified_as_opaque_bytes(self):
        seed, fetcher = repository(target_name=NPM_KEYS, delegated=True)
        result = self.verify(seed, fetcher, target_name=NPM_KEYS)
        self.assertEqual(result['target'], {'name': NPM_KEYS, 'size': len(NPM_PAYLOAD),
                                          'sha256': hashlib.sha256(NPM_PAYLOAD).hexdigest()})
        self.assertEqual(result['metadata']['registry.npmjs.org']['version'], 1)
        self.assertIn(META + 'registry.npmjs.org.json', fetcher.calls)
        self.assertEqual((self.work / 'targets/registry.npmjs.org%2Fkeys.json').read_bytes(), NPM_PAYLOAD)
        self.assertNotIn(TARGETS + 'artifact.pub', fetcher.calls)

    def test_npm_keys_missing_target_does_not_fallback(self):
        seed, fetcher = repository()
        with self.assertRaisesRegex(ValueError, 'requested target absent'):
            self.verify(seed, fetcher, target_name=NPM_KEYS)
        self.assertNotIn(TARGETS + NPM_KEYS, fetcher.calls)
        self.assertNotIn(TARGETS + 'artifact.pub', fetcher.calls)

    def test_npm_keys_independent_size_and_digest_reject_before_download(self):
        for option in ['size', 'digest']:
            with self.subTest(option=option):
                seed, fetcher = repository(target_name=NPM_KEYS, delegated=True)
                kwargs = {'target_size': len(NPM_PAYLOAD)+1} if option == 'size' else {'target_sha': '0'*64}
                with tempfile.TemporaryDirectory(prefix='npm-mismatch-', dir=CHECKS) as tmp:
                    self.work = Path(tmp) / 'new-cache'
                    with self.assertRaisesRegex(ValueError, 'independent target .* mismatch'):
                        self.verify(seed, fetcher, target_name=NPM_KEYS, **kwargs)
                    self.assertNotIn(TARGETS + NPM_KEYS, fetcher.calls)

    def test_npm_keys_same_size_tamper_is_rejected(self):
        seed, fetcher = repository(target_name=NPM_KEYS, delegated=True)
        fetcher.files[TARGETS + NPM_KEYS] = NPM_PAYLOAD[:-1] + bytes([NPM_PAYLOAD[-1] ^ 1])
        with self.assertRaises(exceptions.LengthOrHashMismatchError):
            self.verify(seed, fetcher, target_name=NPM_KEYS)

    def test_npm_keys_expired_delegation_is_rejected(self):
        seed, fetcher = repository(target_name=NPM_KEYS, delegated=True, expired_delegation=True)
        with self.assertRaises(exceptions.ExpiredMetadataError):
            self.verify(seed, fetcher, target_name=NPM_KEYS)
        self.assertNotIn(TARGETS + NPM_KEYS, fetcher.calls)

    def test_npm_keys_unsigned_delegation_is_rejected(self):
        seed, fetcher = repository(target_name=NPM_KEYS, delegated=True, bad_delegate_signature=True)
        with self.assertRaises(exceptions.UnsignedMetadataError):
            self.verify(seed, fetcher, target_name=NPM_KEYS)
        self.assertNotIn(TARGETS + NPM_KEYS, fetcher.calls)

    def test_npm_keys_outside_delegation_path_is_rejected_before_role_fetch(self):
        seed, fetcher = repository(target_name=NPM_KEYS, delegated=True, wrong_delegation_path=True)
        with self.assertRaisesRegex(ValueError, 'requested target absent'):
            self.verify(seed, fetcher, target_name=NPM_KEYS)
        self.assertNotIn(META + 'registry.npmjs.org.json', fetcher.calls)
        self.assertNotIn(TARGETS + NPM_KEYS, fetcher.calls)


if __name__ == '__main__':
    unittest.main(verbosity=2)
