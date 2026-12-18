"""r36 External 8-Gate Ed25519 Cryptographically Signed Gate Bundle & Verifier (CT731).

Pure Python 3.9+ standard library orchestration; delegates Ed25519 primitives strictly to
`veronica.adapters.ed25519_boundary` (lazy `cryptography` import, zero default deps in
`pyproject.toml`) and matches Go `1.26.10` `crypto/ed25519` byte-for-byte.

Defines 3 immutable, fail-closed JSON contracts:
  - `veronica-r36-gate-keyring-v1`: per-Gate separation-of-duties authority keyring
  - `veronica-r36-signed-gate-result-v1`: Ed25519-signed `veronica-r36-gate-result-v1`
  - `veronica-r36-signed-gate-bundle-v1`: complete signed 8+1 chain bundle bound to
    `KernelBaselineRevision` and verified against `evaluate_kernel_freeze_chain()`

Honesty boundary (r36 `12_EXTENSION_AND_KERNEL_FREEZE.md`):
  Even when all 8+1 gates carry valid external Ed25519 signatures and
  `chain_evaluation.eligible_for_freeze_decision == true`, this bundle NEVER performs
  public activation or production approval (`public_activation_created: false`,
  `production_approved: false`, and all 8 subject maturity flags preserved unchanged).
"""

from __future__ import annotations

from datetime import timedelta
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import Any, Dict, List, Mapping, Optional, Sequence
import unicodedata

from veronica.adapters.ed25519_boundary import (
    derive_ed25519_public_bytes,
    sign_ed25519_message,
    verify_ed25519_message,
)
from veronica.gate_evidence_verifiers import _canonical_digest, load_gate_evidence_file
from veronica.kernel_freeze_chain import (
    ALL_KERNEL_FREEZE_CHAIN_GATES,
    GATE_REQUIRED_PREDECESSORS,
    _honest_maturity,
    _parse_utc_iso8601,
    build_kernel_baseline_revision,
    evaluate_kernel_freeze_chain,
    verify_gate_result,
    verify_kernel_baseline_revision,
    verify_kernel_freeze_chain_report,
)


GATE_KEYRING_FORMAT = 'veronica-r36-gate-keyring-v1'
SIGNED_GATE_RESULT_FORMAT = 'veronica-r36-signed-gate-result-v1'
SIGNED_GATE_BUNDLE_FORMAT = 'veronica-r36-signed-gate-bundle-v1'
SIGNOFF_REHEARSAL_FORMAT = 'veronica-r36-8gate-signoff-rehearsal-v1'
GATE_SIGNATURE_DOMAIN_PREFIX = 'veronica-r36-gate-result-sig-v1'
GATE_SIGNATURE_ALGORITHM = 'ed25519'

_KEY_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z')
_PUBKEY_HEX_RE = re.compile(r'^[0-9a-f]{64}\Z')
_SIG_HEX_RE = re.compile(r'^[0-9a-f]{128}\Z')
_SHA256_RE = re.compile(r'^sha256:[0-9a-f]{64}\Z')
_ALL_GATES_SET = frozenset(ALL_KERNEL_FREEZE_CHAIN_GATES)

_KEYRING_BODY_KEYS = frozenset(('format', 'keys'))
_KEY_ENTRY_KEYS = frozenset(('public_key_hex', 'issuer_authority', 'allowed_gates', 'revoked'))
_SIGNED_RESULT_KEYS = frozenset((
    'format',
    'gate_result',
    'issuer_key_id',
    'signature_algorithm',
    'signature_hex',
))
_SIGNED_BUNDLE_BODY_KEYS = frozenset((
    'format',
    'as_of_utc',
    'kernel_baseline',
    'authority_keyring',
    'signed_gate_results',
    'chain_evaluation',
    'signed_result_count',
    'all_signatures_verified',
    'public_activation_created',
    'production_approved',
    'maturity',
))
_REHEARSAL_REPORT_BODY_KEYS = frozenset((
    'format',
    'as_of_utc',
    'kernel_baseline_digest',
    'rehearsal_authority_count',
    'rehearsal_signed_gate_count',
    'rehearsal_keyring_digest',
    'rehearsal_bundle_digest',
    'separation_of_duties_verified',
    'python_cli_verified',
    'tamper_rejection_verified',
    'rogue_keyring_rejection_verified',
    'go_witness_executed',
    'go_witness_verified',
    'rehearsal_only',
    'prototype_only',
    'formal_kernel_freeze_passed',
    'public_activation_created',
    'production_approved',
    'maturity',
))
MAX_PRIVATE_KEY_FILE_BYTES = 4096


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def _validate_key_id(key_id: Any) -> str:
    _require(
        type(key_id) is str and _KEY_ID_RE.fullmatch(key_id) is not None and '..' not in key_id,
        'signed-gate-invalid-key-id',
    )
    return key_id


def load_ed25519_private_key_hex_file(path: Path) -> bytes:
    """Strictly load a 32-byte raw Ed25519 private key from a non-symlink regular hex file."""
    target = Path(path)
    if target.is_symlink():
        raise ValueError('ed25519-key-file-symlink-rejected')
    flags = os.O_RDONLY
    if hasattr(os, 'O_NOFOLLOW'):
        flags |= os.O_NOFOLLOW
    if hasattr(os, 'O_NONBLOCK'):
        flags |= os.O_NONBLOCK
    try:
        fd = os.open(str(target), flags)
    except OSError as exc:
        if exc.errno in (errno.ELOOP, errno.EMLINK):
            raise ValueError('ed25519-key-file-symlink-rejected') from exc
        if exc.errno == errno.EISDIR:
            raise ValueError('ed25519-key-file-must-be-regular') from exc
        raise
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise ValueError('ed25519-key-file-must-be-regular')
        if st.st_size > MAX_PRIVATE_KEY_FILE_BYTES:
            raise ValueError('ed25519-key-file-too-large')
        chunks: List[bytes] = []
        total = 0
        while True:
            chunk = os.read(fd, 4096)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_PRIVATE_KEY_FILE_BYTES:
                raise ValueError('ed25519-key-file-too-large')
            chunks.append(chunk)
        raw_bytes = b''.join(chunks)
        try:
            hex_str = raw_bytes.decode('utf-8').strip().lower()
        except UnicodeDecodeError:
            raise ValueError('ed25519-private-key-hex-invalid') from None
    finally:
        os.close(fd)
    if _PUBKEY_HEX_RE.fullmatch(hex_str) is None:
        raise ValueError('ed25519-private-key-hex-invalid')
    return bytes.fromhex(hex_str)


def canonical_gate_result_signing_input(
    issuer_key_id: str,
    gate_name: str,
    kernel_baseline_digest: str,
    gate_result_digest: str,
) -> bytes:
    """Deterministic domain-separated UTF-8 signing payload shared with Go `crypto/ed25519`."""
    _validate_key_id(issuer_key_id)
    _require(type(gate_name) is str and gate_name in _ALL_GATES_SET, 'signed-gate-invalid-gate-name')
    _require(
        type(kernel_baseline_digest) is str and _SHA256_RE.fullmatch(kernel_baseline_digest) is not None,
        'signed-gate-invalid-baseline-digest',
    )
    _require(
        type(gate_result_digest) is str and _SHA256_RE.fullmatch(gate_result_digest) is not None,
        'signed-gate-invalid-result-digest',
    )
    payload = '\n'.join((
        GATE_SIGNATURE_DOMAIN_PREFIX,
        issuer_key_id,
        gate_name,
        kernel_baseline_digest,
        gate_result_digest,
    ))
    return payload.encode('utf-8')


def build_gate_keyring(keys: Mapping[str, Mapping[str, Any]]) -> dict:
    """Build a canonical tamper-evident `veronica-r36-gate-keyring-v1` document."""
    _require(isinstance(keys, Mapping) and len(keys) > 0, 'gate-keyring-empty')
    validated_kids = [_validate_key_id(k) for k in keys.keys()]
    normalized: Dict[str, Dict[str, Any]] = {}
    for kid in sorted(validated_kids):
        entry = keys[kid]
        _require(isinstance(entry, Mapping), f'gate-keyring-entry-invalid:{kid}')
        _require(
            set(entry.keys()).issubset(_KEY_ENTRY_KEYS),
            f'gate-keyring-entry-unexpected-keys:{kid}',
        )
        pub = entry.get('public_key_hex')
        _require(
            type(pub) is str and _PUBKEY_HEX_RE.fullmatch(pub) is not None and pub != ('0' * 64),
            f'gate-keyring-pubkey-invalid:{kid}',
        )
        auth = entry.get('issuer_authority')
        _require(
            type(auth) is str and bool(auth.strip()) and '\n' not in auth and '\r' not in auth,
            f'gate-keyring-authority-invalid:{kid}',
        )
        raw_gates = entry.get('allowed_gates')
        _require(
            isinstance(raw_gates, (list, tuple)) and len(raw_gates) > 0,
            f'gate-keyring-allowed-gates-invalid:{kid}',
        )
        gate_list: List[str] = []
        for g in raw_gates:
            _require(type(g) is str and g in _ALL_GATES_SET, f'gate-keyring-allowed-gate-unknown:{kid}')
            gate_list.append(g)
        sorted_gates = sorted(set(gate_list))
        _require(len(sorted_gates) == len(gate_list), f'gate-keyring-duplicate-allowed-gate:{kid}')
        revoked = entry.get('revoked', False)
        _require(type(revoked) is bool, f'gate-keyring-revoked-must-be-bool:{kid}')
        normalized[kid] = {
            'public_key_hex': pub,
            'issuer_authority': auth,
            'allowed_gates': sorted_gates,
            'revoked': revoked,
        }
    body = {'format': GATE_KEYRING_FORMAT, 'keys': normalized}
    return {**body, 'keyring_digest': _canonical_digest(body)}


def verify_gate_keyring(keyring: Any) -> dict:
    """Offline fail-closed verification of a `veronica-r36-gate-keyring-v1` document."""
    _require(type(keyring) is dict, 'gate-keyring-must-be-object')
    _require('keyring_digest' in keyring, 'gate-keyring-missing-digest')
    claimed = keyring['keyring_digest']
    _require(type(claimed) is str and _SHA256_RE.fullmatch(claimed) is not None, 'gate-keyring-invalid-digest-format')
    body = {k: v for k, v in keyring.items() if k != 'keyring_digest'}
    _require(set(body.keys()) == _KEYRING_BODY_KEYS, 'gate-keyring-unexpected-or-missing-keys')
    _require(type(body['format']) is str and body['format'] == GATE_KEYRING_FORMAT, 'gate-keyring-format-mismatch')
    keys = body['keys']
    _require(type(keys) is dict and len(keys) > 0, 'gate-keyring-keys-invalid')
    for kid, entry in keys.items():
        _validate_key_id(kid)
        _require(type(entry) is dict and set(entry.keys()) == _KEY_ENTRY_KEYS, f'gate-keyring-entry-keys-invalid:{kid}')
        pub = entry['public_key_hex']
        _require(
            type(pub) is str and _PUBKEY_HEX_RE.fullmatch(pub) is not None and pub != ('0' * 64),
            f'gate-keyring-pubkey-invalid:{kid}',
        )
        auth = entry['issuer_authority']
        _require(
            type(auth) is str and bool(auth.strip()) and '\n' not in auth and '\r' not in auth,
            f'gate-keyring-authority-invalid:{kid}',
        )
        gates = entry['allowed_gates']
        _require(type(gates) is list and len(gates) > 0, f'gate-keyring-allowed-gates-invalid:{kid}')
        for idx, g in enumerate(gates):
            _require(type(g) is str and g in _ALL_GATES_SET, f'gate-keyring-allowed-gate-unknown:{kid}')
            if idx > 0:
                _require(gates[idx - 1] < g, f'gate-keyring-allowed-gates-not-sorted-unique:{kid}')
        _require(type(entry['revoked']) is bool, f'gate-keyring-revoked-must-be-bool:{kid}')
    recomputed = _canonical_digest(body)
    _require(recomputed == claimed, 'gate-keyring-digest-tampered')
    return {'verified': True, 'format': GATE_KEYRING_FORMAT, 'key_count': len(keys), 'keyring_digest': claimed}


def load_gate_keyring_spec_file(path: Path) -> Dict[str, Dict[str, Any]]:
    """Strictly load a public-only keyring spec JSON (`{"keys": {...}}`) without private keys."""
    raw = load_gate_evidence_file(path)
    _require(type(raw) is dict and set(raw.keys()) == {'keys'}, 'gate-keyring-spec-keys-invalid')
    keys = raw['keys']
    _require(type(keys) is dict and len(keys) > 0, 'gate-keyring-spec-empty')
    for kid, entry in keys.items():
        _validate_key_id(kid)
        _require(type(entry) is dict, f'gate-keyring-entry-invalid:{kid}')
        _require(
            set(entry.keys()).issubset(_KEY_ENTRY_KEYS),
            f'gate-keyring-entry-unexpected-keys:{kid}',
        )
    return keys


def _normalize_sod_authority(authority: str, kid: str) -> str:
    for ch in authority:
        if unicodedata.category(ch) in ('Cc', 'Cf', 'Cs', 'Co', 'Cn'):
            raise ValueError(f'sod-authority-disallowed-characters:{kid}')
    norm = ' '.join(unicodedata.normalize('NFKC', authority).split()).casefold()
    _require(bool(norm), f'sod-authority-empty-after-normalization:{kid}')
    return norm


def validate_keyring_separation_of_duties(keyring: Any) -> dict:
    """Enforce r36 Separation of Duties on active keys in a verified `veronica-r36-gate-keyring-v1`."""
    kr_ver = verify_gate_keyring(keyring)
    keys = keyring['keys']
    active_entries: List[tuple] = []
    seen_pubkeys: Dict[str, str] = {}
    authority_gates: Dict[str, set] = {}

    for kid in sorted(keys.keys()):
        entry = keys[kid]
        if entry['revoked'] is True:
            continue
        active_entries.append((kid, entry))
        pub = entry['public_key_hex']
        _require(pub not in seen_pubkeys, f'sod-duplicate-active-public-key:{kid}')
        seen_pubkeys[pub] = kid

        gates_set = set(entry['allowed_gates'])
        _require(
            not ('KernelFreezeGate' in gates_set and len(gates_set) > 1),
            f'sod-key-cannot-combine-freeze-and-predecessor:{kid}',
        )
        norm_auth = _normalize_sod_authority(entry['issuer_authority'], kid)
        authority_gates.setdefault(norm_auth, set()).update(gates_set)

    _require(len(active_entries) >= 2, 'sod-insufficient-active-keys')
    _require(len(authority_gates) >= 2, 'sod-insufficient-active-authorities')
    for norm_auth in sorted(authority_gates.keys()):
        gset = authority_gates[norm_auth]
        _require(
            not ('KernelFreezeGate' in gset and len(gset) > 1),
            f'sod-authority-cannot-combine-freeze-and-predecessor:{norm_auth}',
        )

    covered_gates = sorted({g for gset in authority_gates.values() for g in gset})
    return {
        'verified': True,
        'format': GATE_KEYRING_FORMAT,
        'separation_of_duties_verified': True,
        'key_count': kr_ver['key_count'],
        'active_key_count': len(active_entries),
        'active_authority_count': len(authority_gates),
        'covered_gates': covered_gates,
        'keyring_digest': kr_ver['keyring_digest'],
    }


def sign_gate_result(
    gate_result: dict,
    *,
    issuer_key_id: str,
    private_key_bytes: bytes,
) -> dict:
    """Cryptographically sign a verified `veronica-r36-gate-result-v1` with Ed25519."""
    verify_gate_result(gate_result)
    kid = _validate_key_id(issuer_key_id)
    msg = canonical_gate_result_signing_input(
        kid,
        gate_result['gate_name'],
        gate_result['kernel_baseline_digest'],
        gate_result['gate_result_digest'],
    )
    sig_bytes = sign_ed25519_message(private_key_bytes, msg)
    return {
        'format': SIGNED_GATE_RESULT_FORMAT,
        'gate_result': gate_result,
        'issuer_key_id': kid,
        'signature_algorithm': GATE_SIGNATURE_ALGORITHM,
        'signature_hex': sig_bytes.hex(),
    }


def verify_signed_gate_result(
    signed_entry: Any,
    keyring: dict,
    *,
    expected_kernel_baseline_digest: Optional[str] = None,
    verify_crypto: bool = True,
) -> dict:
    """Verify a `veronica-r36-signed-gate-result-v1` against a verified authority keyring."""
    _require(type(verify_crypto) is bool, 'signed-gate-verify-crypto-must-be-bool')
    verify_gate_keyring(keyring)
    _require(type(signed_entry) is dict and set(signed_entry.keys()) == _SIGNED_RESULT_KEYS, 'signed-gate-result-keys-invalid')
    _require(
        type(signed_entry['format']) is str and signed_entry['format'] == SIGNED_GATE_RESULT_FORMAT,
        'signed-gate-result-format-mismatch',
    )
    gr = signed_entry['gate_result']
    verify_gate_result(gr)
    if expected_kernel_baseline_digest is not None:
        _require(
            gr['kernel_baseline_digest'] == expected_kernel_baseline_digest,
            f"signed-gate-baseline-mismatch:{gr['gate_name']}",
        )
    kid = _validate_key_id(signed_entry['issuer_key_id'])
    key_entry = keyring['keys'].get(kid)
    _require(key_entry is not None, f'signed-gate-unknown-key-id:{kid}')
    _require(key_entry['revoked'] is False, f'signed-gate-key-revoked:{kid}')
    _require(
        gr['gate_name'] in key_entry['allowed_gates'],
        f"signed-gate-key-not-authorized-for-gate:{kid}:{gr['gate_name']}",
    )
    _require(
        gr['issuer_authority'] == key_entry['issuer_authority'],
        f'signed-gate-issuer-authority-mismatch:{kid}',
    )
    _require(
        type(signed_entry['signature_algorithm']) is str
        and signed_entry['signature_algorithm'] == GATE_SIGNATURE_ALGORITHM,
        'signed-gate-unsupported-algorithm',
    )
    sig_hex = signed_entry['signature_hex']
    _require(type(sig_hex) is str and _SIG_HEX_RE.fullmatch(sig_hex) is not None, 'signed-gate-signature-hex-invalid')

    if verify_crypto:
        msg = canonical_gate_result_signing_input(
            kid,
            gr['gate_name'],
            gr['kernel_baseline_digest'],
            gr['gate_result_digest'],
        )
        verify_ed25519_message(bytes.fromhex(key_entry['public_key_hex']), msg, bytes.fromhex(sig_hex))
    return {
        'verified': True,
        'gate_name': gr['gate_name'],
        'issuer_key_id': kid,
        'gate_result_digest': gr['gate_result_digest'],
        'crypto_verified': verify_crypto,
    }


def build_signed_gate_bundle(
    kernel_baseline: dict,
    authority_keyring: dict,
    signed_gate_results: Sequence[dict],
    *,
    as_of_utc: str,
    verify_crypto: bool = True,
) -> dict:
    """Build a tamper-evident `veronica-r36-signed-gate-bundle-v1` over signed GateResults."""
    _require(type(verify_crypto) is bool, 'signed-gate-verify-crypto-must-be-bool')
    kb_ver = verify_kernel_baseline_revision(kernel_baseline)
    kb_digest = kb_ver['kernel_baseline_digest']
    verify_gate_keyring(authority_keyring)
    _parse_utc_iso8601(as_of_utc, 'as-of-utc')
    _require(isinstance(signed_gate_results, (list, tuple)), 'signed-bundle-results-must-be-list')

    entries = list(signed_gate_results)
    _require(verify_crypto or len(entries) == 0, 'signed-bundle-crypto-verification-required')
    seen_digests = set()
    unwrapped: List[dict] = []
    for entry in entries:
        ver = verify_signed_gate_result(
            entry,
            authority_keyring,
            expected_kernel_baseline_digest=kb_digest,
            verify_crypto=verify_crypto,
        )
        gr_digest = ver['gate_result_digest']
        _require(gr_digest not in seen_digests, f'signed-bundle-duplicate-gate-result-digest:{gr_digest}')
        seen_digests.add(gr_digest)
        unwrapped.append(entry['gate_result'])

    chain_eval = evaluate_kernel_freeze_chain(kernel_baseline, unwrapped, as_of_utc=as_of_utc)
    verify_kernel_freeze_chain_report(chain_eval)

    body = {
        'format': SIGNED_GATE_BUNDLE_FORMAT,
        'as_of_utc': as_of_utc,
        'kernel_baseline': kernel_baseline,
        'authority_keyring': authority_keyring,
        'signed_gate_results': entries,
        'chain_evaluation': chain_eval,
        'signed_result_count': len(entries),
        'all_signatures_verified': True,
        'public_activation_created': False,
        'production_approved': False,
        'maturity': _honest_maturity(),
    }
    return {**body, 'signed_gate_bundle_digest': _canonical_digest(body)}


def verify_signed_gate_bundle(
    bundle: Any,
    *,
    trusted_keyring: Optional[dict] = None,
    verify_crypto: bool = True,
) -> dict:
    """Offline fail-closed verification of a `veronica-r36-signed-gate-bundle-v1` document."""
    _require(type(verify_crypto) is bool, 'signed-gate-verify-crypto-must-be-bool')
    _require(type(bundle) is dict, 'signed-bundle-must-be-object')
    _require('signed_gate_bundle_digest' in bundle, 'signed-bundle-missing-digest')
    claimed = bundle['signed_gate_bundle_digest']
    _require(type(claimed) is str and _SHA256_RE.fullmatch(claimed) is not None, 'signed-bundle-invalid-digest-format')

    body = {k: v for k, v in bundle.items() if k != 'signed_gate_bundle_digest'}
    _require(set(body.keys()) == _SIGNED_BUNDLE_BODY_KEYS, 'signed-bundle-unexpected-or-missing-keys')
    _require(type(body['format']) is str and body['format'] == SIGNED_GATE_BUNDLE_FORMAT, 'signed-bundle-format-mismatch')
    _parse_utc_iso8601(body['as_of_utc'], 'as-of-utc')

    kb = body['kernel_baseline']
    kb_ver = verify_kernel_baseline_revision(kb)
    kb_digest = kb_ver['kernel_baseline_digest']

    embedded_kr = body['authority_keyring']
    embedded_kr_ver = verify_gate_keyring(embedded_kr)
    active_kr = embedded_kr
    if trusted_keyring is not None:
        trusted_kr_ver = verify_gate_keyring(trusted_keyring)
        _require(
            embedded_kr_ver['keyring_digest'] == trusted_kr_ver['keyring_digest'],
            'signed-bundle-keyring-mismatch',
        )
        active_kr = trusted_keyring

    entries = body['signed_gate_results']
    _require(type(entries) is list, 'signed-bundle-results-must-be-list')
    _require(verify_crypto or len(entries) == 0, 'signed-bundle-crypto-verification-required')
    _require(
        type(body['signed_result_count']) is int and body['signed_result_count'] == len(entries),
        'signed-bundle-result-count-mismatch',
    )
    seen_digests = set()
    unwrapped: List[dict] = []
    for entry in entries:
        ver = verify_signed_gate_result(
            entry,
            active_kr,
            expected_kernel_baseline_digest=kb_digest,
            verify_crypto=verify_crypto,
        )
        gr_digest = ver['gate_result_digest']
        _require(gr_digest not in seen_digests, f'signed-bundle-duplicate-gate-result-digest:{gr_digest}')
        seen_digests.add(gr_digest)
        unwrapped.append(entry['gate_result'])

    chain_eval = body['chain_evaluation']
    chain_ver = verify_kernel_freeze_chain_report(chain_eval)
    recomputed_chain = evaluate_kernel_freeze_chain(kb, unwrapped, as_of_utc=body['as_of_utc'])
    _require(
        chain_ver['chain_evaluation_digest'] == recomputed_chain['chain_evaluation_digest'],
        'signed-bundle-chain-evaluation-mismatch',
    )

    _require(body['all_signatures_verified'] is True, 'signed-bundle-signatures-flag-invalid')
    _require(body['public_activation_created'] is False, 'signed-bundle-public-activation-must-be-false')
    _require(body['production_approved'] is False, 'signed-bundle-production-approved-must-be-false')

    mat = body['maturity']
    expected_mat = _honest_maturity()
    _require(type(mat) is dict and set(mat.keys()) == set(expected_mat.keys()), 'signed-bundle-maturity-keys-invalid')
    for mk, mv in expected_mat.items():
        _require(type(mat[mk]) is type(mv) and mat[mk] == mv, f'signed-bundle-maturity-mismatch:{mk}')

    recomputed = _canonical_digest(body)
    _require(recomputed == claimed, 'signed-bundle-digest-tampered')
    return {
        'verified': True,
        'format': SIGNED_GATE_BUNDLE_FORMAT,
        'kernel_baseline_digest': kb_digest,
        'keyring_digest': active_kr['keyring_digest'],
        'signed_result_count': len(entries),
        'passed_predecessor_count': chain_eval['passed_predecessor_count'],
        'eligible_for_freeze_decision': chain_eval['eligible_for_freeze_decision'],
        'all_signatures_verified': True,
        'crypto_verified': verify_crypto,
        'signed_gate_bundle_digest': claimed,
        'public_activation_created': False,
        'production_approved': False,
    }


def _write_ephemeral_secret_hex_file(path: Path, secret_hex: str) -> None:
    payload = (secret_hex + '\n').encode('ascii')
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        view = memoryview(payload)
        written = 0
        while written < len(payload):
            n = os.write(fd, view[written:])
            if n <= 0:
                raise OSError('ephemeral-key-short-write')
            written += n
    finally:
        os.close(fd)


def _format_utc_iso8601(dt: Any) -> str:
    return f'{dt.year:04d}-{dt.month:02d}-{dt.day:02d}T{dt.hour:02d}:{dt.minute:02d}:{dt.second:02d}Z'


def _resolve_executable(spec: str) -> Optional[str]:
    if type(spec) is not str or not spec.strip():
        return None
    if os.sep in spec or (os.altsep is not None and os.altsep in spec):
        abs_path = os.path.abspath(spec)
        candidate = Path(abs_path)
        if candidate.is_file() and os.access(abs_path, os.X_OK):
            return abs_path
        return None
    found = shutil.which(spec)
    return os.path.abspath(found) if found is not None else None


def _probe_go_binary(go_exec: str, env: Dict[str, str]) -> bool:
    try:
        proc = subprocess.run(
            [go_exec, 'version'],
            capture_output=True, text=True, env=env, timeout=10, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return proc.returncode == 0


def _assert_no_secret_leaked(text: str, secret_hexes: Sequence[str]) -> None:
    lowered = text.lower()
    for secret_hex in secret_hexes:
        if secret_hex in lowered:
            raise RuntimeError('rehearsal-ephemeral-private-key-leaked')


def _rehearsal_subprocess_env(repo_root: Path) -> Dict[str, str]:
    env: Dict[str, str] = {}
    for key in ('PATH', 'HOME', 'TMPDIR', 'TEMP', 'TMP', 'LANG', 'LC_ALL', 'GOCACHE', 'GOPATH', 'GOMODCACHE', 'USER', 'LOGNAME'):
        val = os.environ.get(key)
        if val is not None:
            env[key] = val
    env['PYTHONPATH'] = f"{repo_root / 'src'}:{repo_root / 'spec' / 'contract' / 'source_inputs'}"
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    return env


def verify_8gate_signoff_rehearsal_report(report: Any) -> dict:
    """Pure-stdlib offline fail-closed verification of `veronica-r36-8gate-signoff-rehearsal-v1`."""
    _require(type(report) is dict, 'rehearsal-report-must-be-object')
    _require('rehearsal_report_digest' in report, 'rehearsal-report-missing-digest')
    claimed = report['rehearsal_report_digest']
    _require(type(claimed) is str and _SHA256_RE.fullmatch(claimed) is not None, 'rehearsal-report-invalid-digest-format')

    body = {k: v for k, v in report.items() if k != 'rehearsal_report_digest'}
    _require(set(body.keys()) == _REHEARSAL_REPORT_BODY_KEYS, 'rehearsal-report-unexpected-or-missing-keys')
    _require(type(body['format']) is str and body['format'] == SIGNOFF_REHEARSAL_FORMAT, 'rehearsal-report-format-mismatch')
    _parse_utc_iso8601(body['as_of_utc'], 'as-of-utc')

    for digest_key in ('kernel_baseline_digest', 'rehearsal_keyring_digest', 'rehearsal_bundle_digest'):
        val = body[digest_key]
        _require(type(val) is str and _SHA256_RE.fullmatch(val) is not None, f'rehearsal-report-invalid-{digest_key}')

    expected_gate_count = len(ALL_KERNEL_FREEZE_CHAIN_GATES)
    _require(
        type(body['rehearsal_authority_count']) is int and body['rehearsal_authority_count'] == expected_gate_count,
        'rehearsal-report-authority-count-invalid',
    )
    _require(
        type(body['rehearsal_signed_gate_count']) is int and body['rehearsal_signed_gate_count'] == expected_gate_count,
        'rehearsal-report-signed-gate-count-invalid',
    )
    for must_true_key in (
        'separation_of_duties_verified',
        'python_cli_verified',
        'tamper_rejection_verified',
        'rogue_keyring_rejection_verified',
        'rehearsal_only',
        'prototype_only',
    ):
        _require(body[must_true_key] is True, f'rehearsal-report-flag-must-be-true:{must_true_key}')
    for must_false_key in (
        'formal_kernel_freeze_passed',
        'public_activation_created',
        'production_approved',
    ):
        _require(body[must_false_key] is False, f'rehearsal-report-flag-must-be-false:{must_false_key}')

    go_exec = body['go_witness_executed']
    go_ver = body['go_witness_verified']
    _require(type(go_exec) is bool and type(go_ver) is bool, 'rehearsal-report-go-flags-must-be-bool')
    if go_exec:
        _require(go_ver is True, 'rehearsal-report-go-witness-must-be-verified-when-executed')
    else:
        _require(go_ver is False, 'rehearsal-report-go-witness-cannot-be-verified-when-not-executed')

    mat = body['maturity']
    expected_mat = _honest_maturity()
    _require(type(mat) is dict and set(mat.keys()) == set(expected_mat.keys()), 'rehearsal-report-maturity-keys-invalid')
    for mk, mv in expected_mat.items():
        _require(type(mat[mk]) is type(mv) and mat[mk] == mv, f'rehearsal-report-maturity-mismatch:{mk}')

    recomputed = _canonical_digest(body)
    _require(recomputed == claimed, 'rehearsal-report-digest-tampered')
    return {
        'verified': True,
        'format': SIGNOFF_REHEARSAL_FORMAT,
        'kernel_baseline_digest': body['kernel_baseline_digest'],
        'rehearsal_authority_count': expected_gate_count,
        'rehearsal_signed_gate_count': expected_gate_count,
        'go_witness_executed': go_exec,
        'go_witness_verified': go_ver,
        'rehearsal_only': True,
        'prototype_only': True,
        'formal_kernel_freeze_passed': False,
        'public_activation_created': False,
        'production_approved': False,
        'rehearsal_report_digest': claimed,
    }


def rehearse_8gate_signoff(
    repo_root: Path,
    *,
    as_of_utc: str = '2026-12-15T12:00:00Z',
    python_executable: Optional[str] = None,
    go_bin: Optional[str] = None,
    skip_go_witness: bool = False,
    require_go_witness: bool = False,
) -> dict:
    """Run a hermetic ephemeral-key 9-authority CLI + optional Go Witness 8-Gate signoff rehearsal.

    Strictly emits `rehearsal_only: true`, `prototype_only: true`, `formal_kernel_freeze_passed: false`,
    `public_activation_created: false`, and `production_approved: false`.
    """
    _require(type(skip_go_witness) is bool and type(require_go_witness) is bool, 'rehearsal-go-flags-must-be-bool')
    _require(not (skip_go_witness and require_go_witness), 'rehearsal-go-flags-mutually-exclusive')
    _require(not (skip_go_witness and go_bin is not None), 'rehearsal-go-bin-cannot-combine-with-skip')

    as_of_dt = _parse_utc_iso8601(as_of_utc, 'as-of-utc')
    try:
        valid_from_dt = as_of_dt - timedelta(days=1)
        valid_until_dt = as_of_dt + timedelta(days=180)
    except OverflowError:
        raise ValueError('as-of-utc-out-of-range') from None
    _require(1000 <= valid_from_dt.year and valid_until_dt.year <= 9999, 'as-of-utc-out-of-range')
    valid_from_utc = _format_utc_iso8601(valid_from_dt)
    valid_until_utc = _format_utc_iso8601(valid_until_dt)

    raw_py = python_executable if python_executable is not None else sys.executable
    _require(type(raw_py) is str and bool(raw_py.strip()), 'rehearsal-python-executable-invalid')
    py_exec = _resolve_executable(raw_py)
    _require(py_exec is not None, 'rehearsal-python-executable-not-found')

    root = Path(repo_root).resolve()
    env = _rehearsal_subprocess_env(root)
    cand_go: Optional[str] = None
    if not skip_go_witness:
        if go_bin is not None:
            _require(type(go_bin) is str and bool(go_bin.strip()), 'rehearsal-go-bin-invalid')
            cand_go = _resolve_executable(go_bin)
            _require(cand_go is not None, 'rehearsal-go-binary-not-found')
        else:
            cand_go = _resolve_executable('go')
            if cand_go is None and require_go_witness:
                raise ValueError('rehearsal-go-binary-not-found')

    # Fail fast before creating temporary files or spawning subprocesses if cryptography is absent.
    derive_ed25519_public_bytes(b'\x01' * 32)

    resolved_go: Optional[str] = None
    if cand_go is not None:
        if _probe_go_binary(cand_go, env):
            resolved_go = cand_go
        elif go_bin is not None or require_go_witness:
            raise ValueError('rehearsal-go-binary-not-found')
    if resolved_go is not None:
        _require((root / 'tools' / 'witness_go' / 'go.mod').is_file(), 'rehearsal-go-witness-dir-missing')

    kb = build_kernel_baseline_revision(root)
    kb_digest = kb['kernel_baseline_digest']

    subj_map: Dict[str, str] = {
        'ContractArtifactGate': kb['contract_manifest_digest'],
        'ApplicationDependencyLockGate': kb['lock_baseline_digest'],
        'ReliabilityGate': kb_digest,
        'SecurityGate': kb_digest,
        'CompatibilityEvolutionGate': kb_digest,
        'KernelFreezeGate': kb_digest,
    }
    for ext_gate in ('ApplicationBaselineGate', 'PlatformIntegrationGate', 'ExtensionFreezeGate'):
        subj_map[ext_gate] = 'sha256:' + hashlib.sha256(
            f'veronica-rehearsal-external-subject:{ext_gate}:{kb_digest}'.encode('utf-8')
        ).hexdigest()

    secret_hexes: List[str] = []

    with TemporaryDirectory(prefix='veronica-8gate-rehearsal-') as tmp:
        tdir = Path(tmp)
        spec_keys: Dict[str, Dict[str, Any]] = {}
        gate_key_meta: Dict[str, tuple] = {}

        for idx, gate in enumerate(ALL_KERNEL_FREEZE_CHAIN_GATES):
            sk_bytes = os.urandom(32)
            sk_hex = sk_bytes.hex()
            secret_hexes.append(sk_hex)
            pub_hex = derive_ed25519_public_bytes(sk_bytes).hex()
            kid = f'rehearsal-gate-{idx + 1:02d}-k1'
            auth = f'rehearsal-independent-board-{idx + 1:02d}'
            sk_path = tdir / f'{kid}.key.hex'
            _write_ephemeral_secret_hex_file(sk_path, sk_hex)
            spec_keys[kid] = {
                'public_key_hex': pub_hex,
                'issuer_authority': auth,
                'allowed_gates': [gate],
                'revoked': False,
            }
            gate_key_meta[gate] = (kid, auth, sk_path)

        spec_path = tdir / 'keyring_spec.json'
        spec_path.write_text(
            json.dumps({'keys': spec_keys}, indent=2, sort_keys=True, allow_nan=False) + '\n',
            encoding='utf-8',
        )

        # 1. Build and verify 9-authority SoD keyring via pure CLI
        kr_path = tdir / 'trusted_keyring.json'
        p_kr = subprocess.run(
            [
                py_exec, '-B', '-m', 'veronica.cli', 'build-gate-keyring',
                '--spec-file', str(spec_path),
                '--enforce-separation-of-duties',
                '--output', str(kr_path),
            ],
            capture_output=True, text=True, env=env, timeout=30, check=False,
        )
        _assert_no_secret_leaked(p_kr.stdout + p_kr.stderr, secret_hexes)
        _require(p_kr.returncode == 0, f'rehearsal-build-keyring-failed:{p_kr.stderr.strip()}')
        kr_doc = json.loads(p_kr.stdout)

        p_vkr = subprocess.run(
            [
                py_exec, '-B', '-m', 'veronica.cli', 'build-gate-keyring',
                '--verify-file', str(kr_path),
                '--enforce-separation-of-duties',
            ],
            capture_output=True, text=True, env=env, timeout=30, check=False,
        )
        _assert_no_secret_leaked(p_vkr.stdout + p_vkr.stderr, secret_hexes)
        _require(p_vkr.returncode == 0, f'rehearsal-verify-keyring-failed:{p_vkr.stderr.strip()}')
        vkr_doc = json.loads(p_vkr.stdout)
        _require(
            vkr_doc.get('verified') is True
            and vkr_doc.get('separation_of_duties_verified') is True
            and vkr_doc.get('active_authority_count') == len(ALL_KERNEL_FREEZE_CHAIN_GATES),
            'rehearsal-verify-keyring-unexpected-output',
        )

        # 2. Issue all 9 ordered GateResults via pure CLI
        issued_digests: Dict[str, str] = {}
        signed_paths: List[Path] = []
        for idx, gate in enumerate(ALL_KERNEL_FREEZE_CHAIN_GATES):
            kid, auth, sk_path = gate_key_meta[gate]
            out_p = tdir / f'{idx + 1:02d}_{gate}.signed.json'
            ev_digest = 'sha256:' + hashlib.sha256(
                f'veronica-rehearsal-evidence:{gate}:{kb_digest}'.encode('utf-8')
            ).hexdigest()
            cmd = [
                py_exec, '-B', '-m', 'veronica.cli', 'issue-gate-result',
                '--gate-name', gate,
                '--kernel-baseline-digest', kb_digest,
                '--subject-digest', subj_map[gate],
                '--issuer-authority', auth,
                '--issuer-key-id', kid,
                '--private-key-file', str(sk_path),
                '--evidence-manifest-digest', ev_digest,
                '--valid-from-utc', valid_from_utc,
                '--valid-until-utc', valid_until_utc,
                '--output', str(out_p),
            ]
            for pred_gate in GATE_REQUIRED_PREDECESSORS[gate]:
                cmd.extend(['--predecessor', f'{pred_gate}={issued_digests[pred_gate]}'])
            p_iss = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=30, check=False)
            _assert_no_secret_leaked(p_iss.stdout + p_iss.stderr, secret_hexes)
            _require(p_iss.returncode == 0, f'rehearsal-issue-gate-failed:{gate}:{p_iss.stderr.strip()}')
            signed_doc = json.loads(p_iss.stdout)
            issued_digests[gate] = signed_doc['gate_result']['gate_result_digest']
            signed_paths.append(out_p)

        # 3. Aggregate signed bundle via pure CLI
        bundle_path = tdir / 'signed_gate_bundle.json'
        b_cmd = [
            py_exec, '-B', '-m', 'veronica.cli', 'build-signed-gate-bundle',
            '--repo-root', str(root),
            '--keyring-file', str(kr_path),
            '--as-of-utc', as_of_utc,
            '--enforce-separation-of-duties',
            '--output', str(bundle_path),
        ]
        for sp in signed_paths:
            b_cmd.extend(['--signed-result', str(sp)])
        p_b = subprocess.run(b_cmd, capture_output=True, text=True, env=env, timeout=45, check=False)
        _assert_no_secret_leaked(p_b.stdout + p_b.stderr, secret_hexes)
        _require(p_b.returncode == 0, f'rehearsal-build-bundle-failed:{p_b.stderr.strip()}')
        bundle_doc = json.loads(p_b.stdout)
        _require(
            bundle_doc.get('signed_result_count') == len(ALL_KERNEL_FREEZE_CHAIN_GATES)
            and bundle_doc.get('chain_evaluation', {}).get('eligible_for_freeze_decision') is True
            and bundle_doc.get('public_activation_created') is False
            and bundle_doc.get('production_approved') is False,
            'rehearsal-build-bundle-unexpected-output',
        )

        # 4. Offline verify via Python CLI with external keyring anchor + SoD
        p_v = subprocess.run(
            [
                py_exec, '-B', '-m', 'veronica.cli', 'verify-signed-gate-bundle',
                '--file', str(bundle_path),
                '--keyring-file', str(kr_path),
                '--enforce-separation-of-duties',
            ],
            capture_output=True, text=True, env=env, timeout=30, check=False,
        )
        _assert_no_secret_leaked(p_v.stdout + p_v.stderr, secret_hexes)
        _require(p_v.returncode == 0, f'rehearsal-verify-bundle-failed:{p_v.stderr.strip()}')
        ver_doc = json.loads(p_v.stdout)
        _require(
            ver_doc.get('verified') is True
            and ver_doc.get('crypto_verified') is True
            and ver_doc.get('eligible_for_freeze_decision') is True
            and ver_doc.get('separation_of_duties_verified') is True
            and ver_doc.get('active_authority_count') == len(ALL_KERNEL_FREEZE_CHAIN_GATES)
            and ver_doc.get('signed_gate_bundle_digest') == bundle_doc['signed_gate_bundle_digest']
            and ver_doc.get('public_activation_created') is False
            and ver_doc.get('production_approved') is False,
            'rehearsal-verify-bundle-unexpected-output',
        )

        # 5. Negative probe 1: 1-bit Ed25519 signature tamper (outer digest recomputed) MUST fail closed
        tampered_doc = json.loads(bundle_path.read_text(encoding='utf-8'))
        orig_sig = tampered_doc['signed_gate_results'][0]['signature_hex']
        flipped_nibble = '1' if orig_sig[-1] == '0' else '0'
        tampered_doc['signed_gate_results'][0]['signature_hex'] = orig_sig[:-1] + flipped_nibble
        tampered_body = {k: v for k, v in tampered_doc.items() if k != 'signed_gate_bundle_digest'}
        tampered_doc['signed_gate_bundle_digest'] = _canonical_digest(tampered_body)
        tampered_path = tdir / 'tampered_bundle.json'
        tampered_path.write_text(
            json.dumps(tampered_doc, indent=2, sort_keys=True, allow_nan=False) + '\n',
            encoding='utf-8',
        )
        p_tamp = subprocess.run(
            [
                py_exec, '-B', '-m', 'veronica.cli', 'verify-signed-gate-bundle',
                '--file', str(tampered_path),
                '--keyring-file', str(kr_path),
            ],
            capture_output=True, text=True, env=env, timeout=30, check=False,
        )
        _assert_no_secret_leaked(p_tamp.stdout + p_tamp.stderr, secret_hexes)
        _require(
            p_tamp.returncode != 0 and 'ed25519-signature-invalid' in p_tamp.stderr,
            'rehearsal-tampered-signature-unexpectedly-accepted',
        )

        # 6. Negative probe 2: rogue external keyring MUST fail closed with keyring mismatch
        rogue_sk = os.urandom(32)
        secret_hexes.append(rogue_sk.hex())
        rogue_pub = derive_ed25519_public_bytes(rogue_sk).hex()
        rogue_spec = tdir / 'rogue_spec.json'
        rogue_spec.write_text(
            json.dumps({
                'keys': {
                    'rogue-k1': {
                        'public_key_hex': rogue_pub,
                        'issuer_authority': 'rehearsal-rogue-board',
                        'allowed_gates': ['SecurityGate'],
                        'revoked': False,
                    },
                },
            }, indent=2, sort_keys=True, allow_nan=False) + '\n',
            encoding='utf-8',
        )
        rogue_kr_path = tdir / 'rogue_keyring.json'
        p_rkr = subprocess.run(
            [
                py_exec, '-B', '-m', 'veronica.cli', 'build-gate-keyring',
                '--spec-file', str(rogue_spec),
                '--output', str(rogue_kr_path),
            ],
            capture_output=True, text=True, env=env, timeout=30, check=False,
        )
        _assert_no_secret_leaked(p_rkr.stdout + p_rkr.stderr, secret_hexes)
        _require(p_rkr.returncode == 0, f'rehearsal-rogue-keyring-build-failed:{p_rkr.stderr.strip()}')

        p_rogue = subprocess.run(
            [
                py_exec, '-B', '-m', 'veronica.cli', 'verify-signed-gate-bundle',
                '--file', str(bundle_path),
                '--keyring-file', str(rogue_kr_path),
            ],
            capture_output=True, text=True, env=env, timeout=30, check=False,
        )
        _assert_no_secret_leaked(p_rogue.stdout + p_rogue.stderr, secret_hexes)
        _require(
            p_rogue.returncode != 0 and 'signed-bundle-keyring-mismatch' in p_rogue.stderr,
            'rehearsal-rogue-keyring-unexpectedly-accepted',
        )

        # 7. Optional zero-dep Go Witness cross-language crypto/ed25519 verification (+ both negative probes)
        go_executed = False
        go_verified = False
        if resolved_go is not None:
            go_executed = True
            go_dir = root / 'tools' / 'witness_go'
            witness_bin = tdir / 'veronica_witness_go'
            p_gobuild = subprocess.run(
                [resolved_go, 'build', '-o', str(witness_bin), '.'],
                cwd=str(go_dir), capture_output=True, text=True, env=env, timeout=60, check=False,
            )
            _assert_no_secret_leaked(p_gobuild.stdout + p_gobuild.stderr, secret_hexes)
            _require(p_gobuild.returncode == 0, f'rehearsal-go-witness-build-failed:{p_gobuild.stderr.strip()}')

            p_go = subprocess.run(
                [str(witness_bin), 'verify-signed-gate-bundle', '--keyring', str(kr_path), str(bundle_path)],
                capture_output=True, text=True, env=env, timeout=30, check=False,
            )
            _assert_no_secret_leaked(p_go.stdout + p_go.stderr, secret_hexes)
            _require(p_go.returncode == 0, f'rehearsal-go-witness-failed:{p_go.stderr.strip()}')
            go_doc = json.loads(p_go.stdout)
            _require(
                go_doc.get('verified') is True
                and go_doc.get('crypto_verified') is True
                and go_doc.get('witness_language') == 'go'
                and go_doc.get('eligible_for_freeze_decision') is True
                and go_doc.get('signed_gate_bundle_digest') == bundle_doc['signed_gate_bundle_digest']
                and go_doc.get('public_activation_created') is False
                and go_doc.get('production_approved') is False,
                'rehearsal-go-witness-unexpected-output',
            )
            p_go_tamp = subprocess.run(
                [str(witness_bin), 'verify-signed-gate-bundle', '--keyring', str(kr_path), str(tampered_path)],
                capture_output=True, text=True, env=env, timeout=30, check=False,
            )
            _assert_no_secret_leaked(p_go_tamp.stdout + p_go_tamp.stderr, secret_hexes)
            _require(
                p_go_tamp.returncode != 0 and 'ed25519-signature-invalid' in p_go_tamp.stderr,
                'rehearsal-go-witness-tampered-accepted',
            )

            p_go_rogue = subprocess.run(
                [str(witness_bin), 'verify-signed-gate-bundle', '--keyring', str(rogue_kr_path), str(bundle_path)],
                capture_output=True, text=True, env=env, timeout=30, check=False,
            )
            _assert_no_secret_leaked(p_go_rogue.stdout + p_go_rogue.stderr, secret_hexes)
            _require(
                p_go_rogue.returncode != 0 and 'signed-bundle-keyring-mismatch' in p_go_rogue.stderr,
                'rehearsal-go-witness-rogue-keyring-accepted',
            )
            go_verified = True

    body = {
        'format': SIGNOFF_REHEARSAL_FORMAT,
        'as_of_utc': as_of_utc,
        'kernel_baseline_digest': kb_digest,
        'rehearsal_authority_count': len(ALL_KERNEL_FREEZE_CHAIN_GATES),
        'rehearsal_signed_gate_count': len(ALL_KERNEL_FREEZE_CHAIN_GATES),
        'rehearsal_keyring_digest': kr_doc['keyring_digest'],
        'rehearsal_bundle_digest': bundle_doc['signed_gate_bundle_digest'],
        'separation_of_duties_verified': True,
        'python_cli_verified': True,
        'tamper_rejection_verified': True,
        'rogue_keyring_rejection_verified': True,
        'go_witness_executed': go_executed,
        'go_witness_verified': go_verified,
        'rehearsal_only': True,
        'prototype_only': True,
        'formal_kernel_freeze_passed': False,
        'public_activation_created': False,
        'production_approved': False,
        'maturity': _honest_maturity(),
    }
    report = {**body, 'rehearsal_report_digest': _canonical_digest(body)}
    verify_8gate_signoff_rehearsal_report(report)
    _assert_no_secret_leaked(json.dumps(report, sort_keys=True, allow_nan=False), secret_hexes)
    return report
