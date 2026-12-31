"""External governed declarative skill catalog loader (CAP-08).

Zero external dependencies (Python 3.14+ stdlib only).

Supply-chain & B07/B14 governance invariants:
- Opt-in only via `VERONICA_EXTRA_SKILLS_DIR` (disabled by default; built-in 5 skills and
  `CATALOG_DIGEST` remain untouched).
- Independent trust anchor MANDATORY: whenever `VERONICA_EXTRA_SKILLS_DIR` is set,
  `VERONICA_EXTRA_SKILLS_CATALOG_DIGEST` (exact 64-hex SHA-256 of `registry.json`) MUST also
  be provided and match; otherwise fail-closed.
- Uses POSIX `O_NOFOLLOW` + `dir_fd` opens + `fstat` regular-file verification + bounded reads
  so symlinks and TOCTOU swaps are rejected atomically.
- Enforces mandatory `ext.<namespace>.<name>` naming to prevent shadowing built-in skills.
- Supports catalog-level `revoked_revisions` checked at discovery, activation, AND publication.
- Never executes arbitrary code from external skill packages.
"""

from __future__ import annotations

from dataclasses import dataclass
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
from typing import Any, Dict, FrozenSet, Iterable, List, Mapping, Optional, Set, Tuple


EXTRA_SKILLS_DIR_ENV_VAR = 'VERONICA_EXTRA_SKILLS_DIR'
EXTRA_SKILLS_DIGEST_ENV_VAR = 'VERONICA_EXTRA_SKILLS_CATALOG_DIGEST'

EXTERNAL_CATALOG_FORMAT = 'veronica-external-skill-catalog-v1'
EXTERNAL_SKILL_NAME_RE = re.compile(r'^ext\.[a-z0-9][a-z0-9_-]{1,23}\.[a-z0-9][a-z0-9_-]{1,31}$')
SHA256_HEX_RE = re.compile(r'^[0-9a-f]{64}$')
VERSION_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$')
SAFE_FILE_NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$')
SAFE_OUTPUT_CHOICE_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}(?:\|[A-Za-z0-9][A-Za-z0-9._-]{0,63}){0,3}$')
I18N_LOCALE_KEY_RE = re.compile(r'^(?:[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*|default)\Z')
CONTROL_CHAR_RE = re.compile(r'[\x00-\x1f\x7f]')
MAX_DISPLAY_NAME_CHARS = 160
MAX_DESCRIPTION_CHARS = 512
MAX_I18N_LOCALES = 16

REQUIRED_PACKAGE_FILES: FrozenSet[str] = frozenset(('manifest.json', 'SKILL.md', 'template.md'))
MAX_REGISTRY_BYTES = 256 * 1024
MAX_PACKAGE_FILE_BYTES = 1024 * 1024
MAX_EXTERNAL_SKILLS = 128

_O_NOFOLLOW = getattr(os, 'O_NOFOLLOW', 0)
_O_DIRECTORY = getattr(os, 'O_DIRECTORY', 0)
_O_NONBLOCK = getattr(os, 'O_NONBLOCK', 0)


@dataclass(frozen=True)
class LoadedExternalCatalog:
    root: Path
    catalog_digest: str
    skills: Mapping[str, Mapping[str, Any]]
    revoked_revisions: FrozenSet[str]


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compute_skill_revision(spec: Mapping[str, Any]) -> str:
    return _sha256_hex(json.dumps(spec, sort_keys=True).encode('utf-8'))


def is_external_skill_name(name: str) -> bool:
    return isinstance(name, str) and bool(EXTERNAL_SKILL_NAME_RE.match(name))


def _open_dir_nofollow(path: Path) -> int:
    """Open the catalog root directory by stepping every component with `O_NOFOLLOW | O_DIRECTORY`.

    Refuses symlinks at the target AND any intermediate component along the path so a swapped
    ancestor directory cannot escape the trusted directory tree, while keeping the resulting
    single `root_fd` open across `registry.json` and package directory reads.
    """
    raw = Path(os.path.abspath(str(path)))
    if raw.is_symlink():
        raise PermissionError('external-skill-symlink-rejected')
    parts = list(raw.parts)
    if not parts or parts[0] != os.sep:
        raise PermissionError('external-skill-root-unreadable')
    rel_parts = parts[1:]
    # On macOS, OS root aliases `/var` -> `/private/var` and `/tmp` -> `/private/tmp` are
    # system-managed symlinks; normalize only those OS-root prefixes before strict O_NOFOLLOW walk.
    if sys.platform == 'darwin' and rel_parts and rel_parts[0] in ('var', 'tmp', 'etc'):
        alias_root = os.path.join(os.sep, rel_parts[0])
        if os.path.islink(alias_root) and os.path.realpath(alias_root) == os.path.join(os.sep, 'private', rel_parts[0]):
            rel_parts = ['private', *rel_parts]

    flags = os.O_RDONLY | _O_NOFOLLOW | _O_DIRECTORY
    try:
        cur_fd = os.open(os.sep, os.O_RDONLY | _O_DIRECTORY)
    except OSError as exc:
        raise PermissionError('external-skill-root-unreadable') from exc
    try:
        for part in rel_parts:
            if part in ('', '.'):
                continue
            if part == '..':
                raise PermissionError('external-skill-root-unreadable')
            try:
                next_fd = os.open(part, flags, dir_fd=cur_fd)
            except OSError as exc:
                is_sym = exc.errno == errno.ELOOP
                if not is_sym and exc.errno == errno.ENOTDIR:
                    try:
                        lst = os.lstat(part, dir_fd=cur_fd)
                        is_sym = stat.S_ISLNK(lst.st_mode)
                    except OSError:
                        is_sym = False
                if is_sym:
                    raise PermissionError('external-skill-symlink-rejected') from exc
                raise PermissionError('external-skill-root-unreadable') from exc
            os.close(cur_fd)
            cur_fd = next_fd
        st = os.fstat(cur_fd)
        if not stat.S_ISDIR(st.st_mode):
            raise PermissionError('external-skill-root-not-directory')
        return cur_fd
    except Exception:
        try:
            os.close(cur_fd)
        except OSError:
            pass
        raise


def _read_regular_file_at(dir_fd: int, filename: str, *, max_bytes: int, expected_size: Optional[int] = None) -> bytes:
    """Open and read a regular file relative to `dir_fd` with `O_NOFOLLOW | O_NONBLOCK`."""
    if not SAFE_FILE_NAME_RE.match(filename) or '..' in filename:
        raise PermissionError('external-skill-invalid-filename')
    try:
        fd = os.open(filename, os.O_RDONLY | _O_NOFOLLOW | _O_NONBLOCK, dir_fd=dir_fd)
    except OSError as exc:
        raise PermissionError('external-skill-file-unreadable') from exc
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise PermissionError('external-skill-non-regular-file')
        if st.st_size > max_bytes:
            raise PermissionError('external-skill-file-too-large')
        if expected_size is not None and st.st_size != expected_size:
            raise PermissionError('skill-file-mismatch')
        chunks: List[bytes] = []
        total = 0
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise PermissionError('external-skill-file-too-large')
            chunks.append(chunk)
        data = b''.join(chunks)
        if expected_size is not None and len(data) != expected_size:
            raise PermissionError('skill-file-mismatch')
        return data
    finally:
        os.close(fd)


def resolve_external_catalog_config(
    extra_dir: Optional[str | Path] = None,
    expected_digest: Optional[str] = None,
) -> Optional[Tuple[Path, str]]:
    """Return `(root_path, expected_digest)` when enabled, or `None` when disabled.

    Fail-closed: if `extra_dir` is configured without a valid 64-hex `expected_digest`,
    raises `PermissionError('external-skill-catalog-digest-required')`.
    """
    raw_dir = str(extra_dir).strip() if extra_dir is not None else os.environ.get(EXTRA_SKILLS_DIR_ENV_VAR, '').strip()
    if not raw_dir:
        return None
    raw_dig = (
        str(expected_digest).strip().lower()
        if expected_digest is not None
        else os.environ.get(EXTRA_SKILLS_DIGEST_ENV_VAR, '').strip().lower()
    )
    if not raw_dig or not SHA256_HEX_RE.match(raw_dig):
        raise PermissionError('external-skill-catalog-digest-required')
    return Path(raw_dir), raw_dig


def _validate_registry_document(doc: Any, *, builtin_names: Iterable[str]) -> Tuple[Dict[str, Dict[str, Any]], FrozenSet[str]]:
    if not isinstance(doc, dict):
        raise PermissionError('external-skill-registry-invalid')
    if doc.get('format') != EXTERNAL_CATALOG_FORMAT:
        raise PermissionError('external-skill-registry-invalid-format')
    raw_revoked = doc.get('revoked_revisions', [])
    if not isinstance(raw_revoked, list):
        raise PermissionError('external-skill-registry-invalid-revoked')
    revoked: Set[str] = set()
    for r in raw_revoked:
        if not isinstance(r, str) or not SHA256_HEX_RE.match(r):
            raise PermissionError('external-skill-registry-invalid-revoked')
        revoked.add(r)

    raw_skills = doc.get('skills')
    if not isinstance(raw_skills, dict) or len(raw_skills) > MAX_EXTERNAL_SKILLS:
        raise PermissionError('external-skill-registry-invalid-skills')

    forbidden_builtin = set(builtin_names)
    validated: Dict[str, Dict[str, Any]] = {}
    for name, spec in raw_skills.items():
        if not isinstance(name, str) or not is_external_skill_name(name) or name in forbidden_builtin:
            raise PermissionError('external-skill-namespace-violation')
        if not isinstance(spec, dict):
            raise PermissionError('external-skill-spec-invalid')
        version = spec.get('version')
        desc = spec.get('description')
        requires = spec.get('requires')
        files = spec.get('files')
        if not isinstance(version, str) or not VERSION_RE.match(version):
            raise PermissionError('external-skill-spec-invalid')
        if not isinstance(desc, str) or not (1 <= len(desc.strip()) <= 512):
            raise PermissionError('external-skill-spec-invalid')
        if not isinstance(requires, list) or not all(isinstance(r, str) and r.strip() for r in requires):
            raise PermissionError('external-skill-spec-invalid')
        if not isinstance(files, dict) or not REQUIRED_PACKAGE_FILES.issubset(set(files.keys())):
            raise PermissionError('external-skill-spec-invalid')
        def _validate_locale_map(imap: Any, max_chars: int) -> None:
            if type(imap) is not dict or not (1 <= len(imap) <= MAX_I18N_LOCALES):
                raise PermissionError('external-skill-spec-invalid')
            seen_loc: Set[str] = set()
            for lk, lv in imap.items():
                if type(lk) is not str or not I18N_LOCALE_KEY_RE.match(lk):
                    raise PermissionError('external-skill-spec-invalid')
                lkl = lk.lower()
                if lkl in seen_loc:
                    raise PermissionError('external-skill-spec-invalid')
                seen_loc.add(lkl)
                if (
                    type(lv) is not str
                    or not (1 <= len(lv.strip()) <= max_chars)
                    or CONTROL_CHAR_RE.search(lv) is not None
                ):
                    raise PermissionError('external-skill-spec-invalid')

        if 'display_name' in spec:
            dname = spec['display_name']
            if type(dname) is dict:
                _validate_locale_map(dname, MAX_DISPLAY_NAME_CHARS)
            elif (
                type(dname) is not str
                or not (1 <= len(dname.strip()) <= MAX_DISPLAY_NAME_CHARS)
                or CONTROL_CHAR_RE.search(dname) is not None
            ):
                raise PermissionError('external-skill-spec-invalid')
        for field_name, max_chars in (
            ('display_name_i18n', MAX_DISPLAY_NAME_CHARS),
            ('description_i18n', MAX_DESCRIPTION_CHARS),
        ):
            if field_name in spec:
                _validate_locale_map(spec[field_name], max_chars)
        for fname, entry in files.items():
            if not isinstance(fname, str) or not SAFE_FILE_NAME_RE.match(fname) or '..' in fname:
                raise PermissionError('external-skill-spec-invalid')
            if (
                not isinstance(entry, list)
                or len(entry) != 2
                or type(entry[0]) is not int
                or not (1 <= entry[0] <= MAX_PACKAGE_FILE_BYTES)
                or not isinstance(entry[1], str)
                or not SHA256_HEX_RE.match(entry[1])
            ):
                raise PermissionError('external-skill-spec-invalid')
        validated[name] = spec
    return validated, frozenset(revoked)


def _load_external_catalog_from_fd(
    root: Path,
    root_fd: int,
    *,
    expected_hex: str,
    builtin_names: Iterable[str],
) -> LoadedExternalCatalog:
    raw = _read_regular_file_at(root_fd, 'registry.json', max_bytes=MAX_REGISTRY_BYTES)
    actual_hex = _sha256_hex(raw)
    if actual_hex != expected_hex:
        raise PermissionError('untrusted-external-skill-registry')
    try:
        parsed = json.loads(raw.decode('utf-8'))
    except Exception as exc:
        raise PermissionError('external-skill-registry-invalid') from exc
    skills_map, revoked = _validate_registry_document(parsed, builtin_names=builtin_names)
    return LoadedExternalCatalog(
        root=root,
        catalog_digest=actual_hex,
        skills=skills_map,
        revoked_revisions=revoked,
    )


def load_external_catalog(
    *,
    builtin_names: Iterable[str],
    extra_dir: Optional[str | Path] = None,
    expected_digest: Optional[str] = None,
) -> Optional[LoadedExternalCatalog]:
    """Load and cryptographically verify the external skill catalog via `O_NOFOLLOW`."""
    cfg = resolve_external_catalog_config(extra_dir=extra_dir, expected_digest=expected_digest)
    if cfg is None:
        return None
    root, expected_hex = cfg
    root_fd = _open_dir_nofollow(root)
    try:
        return _load_external_catalog_from_fd(
            root, root_fd, expected_hex=expected_hex, builtin_names=builtin_names
        )
    finally:
        os.close(root_fd)


def discover_external_skills(
    tools: Set[str] | FrozenSet[str],
    *,
    builtin_names: Iterable[str],
    allowed: Optional[Iterable[str]] = None,
    extra_dir: Optional[str | Path] = None,
    expected_digest: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Discover non-revoked external skills satisfied by `tools` and explicitly in `allowed`."""
    cat = load_external_catalog(
        builtin_names=builtin_names,
        extra_dir=extra_dir,
        expected_digest=expected_digest,
    )
    if cat is None:
        return []
    allow_set = set(allowed) if allowed is not None else None
    out: List[Dict[str, Any]] = []
    for name, spec in sorted(cat.skills.items()):
        if allow_set is not None and name not in allow_set:
            continue
        if not set(spec['requires']).issubset(tools):
            continue
        rev = compute_skill_revision(spec)
        if rev in cat.revoked_revisions:
            continue
        entry: Dict[str, Any] = {
            'name': name,
            'version': spec['version'],
            'description': spec['description'],
            'requires': list(spec['requires']),
            'catalog_source': 'external',
        }
        if 'display_name' in spec:
            raw_dn = spec['display_name']
            entry['display_name'] = (
                {k: v.strip() for k, v in raw_dn.items()} if type(raw_dn) is dict else raw_dn.strip()
            )
        if 'display_name_i18n' in spec:
            entry['display_name_i18n'] = {k: v.strip() for k, v in spec['display_name_i18n'].items()}
        if 'description_i18n' in spec:
            entry['description_i18n'] = {k: v.strip() for k, v in spec['description_i18n'].items()}
        out.append(entry)
    return out


def load_external_package_snapshot(
    name: str,
    version: str,
    *,
    builtin_names: Iterable[str],
    extra_dir: Optional[str | Path] = None,
    expected_digest: Optional[str] = None,
) -> Tuple[str, str, str, Dict[str, Any], str, str, str, Path]:
    """Load and verify an immutable external skill package using `O_NOFOLLOW` + `dir_fd`.

    Returns `(name, version, revision, manifest, guide, template, catalog_digest, catalog_root)`.
    """
    if not is_external_skill_name(name):
        raise PermissionError('external-skill-namespace-violation')
    cfg = resolve_external_catalog_config(extra_dir=extra_dir, expected_digest=expected_digest)
    if cfg is None:
        raise ValueError('unknown-skill-revision')
    root, expected_hex = cfg
    # Single trusted root_fd held across both `registry.json` and package directory reads (eliminates double-open TOCTOU)
    root_fd = _open_dir_nofollow(root)
    try:
        cat = _load_external_catalog_from_fd(
            root, root_fd, expected_hex=expected_hex, builtin_names=builtin_names
        )
        spec = cat.skills.get(name)
        if not spec or spec.get('version') != version:
            raise ValueError('unknown-skill-revision')
        revision = compute_skill_revision(spec)
        if revision in cat.revoked_revisions:
            raise PermissionError('external-skill-revision-revoked')

        try:
            pkg_fd = os.open(name, os.O_RDONLY | _O_NOFOLLOW | _O_DIRECTORY, dir_fd=root_fd)
        except OSError as exc:
            raise PermissionError('skill-closure-mismatch') from exc
        try:
            st = os.fstat(pkg_fd)
            if not stat.S_ISDIR(st.st_mode):
                raise PermissionError('skill-closure-mismatch')
            actual_entries = set(os.listdir(pkg_fd))
            expected_entries = set(spec['files'].keys())
            if actual_entries != expected_entries:
                raise PermissionError('skill-closure-mismatch')
            content: Dict[str, str] = {}
            for filename, (expected_len, expected_sha) in spec['files'].items():
                data = _read_regular_file_at(
                    pkg_fd,
                    filename,
                    max_bytes=MAX_PACKAGE_FILE_BYTES,
                    expected_size=expected_len,
                )
                if _sha256_hex(data) != expected_sha:
                    raise PermissionError('skill-digest-mismatch')
                content[filename] = data.decode('utf-8')
        finally:
            os.close(pkg_fd)
    finally:
        os.close(root_fd)

    try:
        manifest = json.loads(content['manifest.json'])
    except Exception as exc:
        raise PermissionError('external-skill-manifest-invalid') from exc
    if not isinstance(manifest, dict):
        raise PermissionError('external-skill-manifest-invalid')
    outputs = manifest.get('outputs')
    if (
        not isinstance(outputs, list)
        or not (1 <= len(outputs) <= 32)
        or not all(isinstance(o, str) and SAFE_OUTPUT_CHOICE_RE.match(o) for o in outputs)
    ):
        raise PermissionError('external-skill-manifest-invalid-outputs')
    opt_outputs = manifest.get('optional_outputs', [])
    if (
        not isinstance(opt_outputs, list)
        or len(opt_outputs) > 32
        or not all(isinstance(o, str) and SAFE_FILE_NAME_RE.match(o) for o in opt_outputs)
    ):
        raise PermissionError('external-skill-manifest-invalid-outputs')

    return (
        name,
        version,
        revision,
        manifest,
        content['SKILL.md'],
        content['template.md'],
        cat.catalog_digest,
        cat.root,
    )


def assert_external_revision_not_revoked(
    *,
    name: str,
    version: str,
    revision: str,
    expected_catalog_digest: str,
    builtin_names: Iterable[str],
    extra_dir: Optional[str | Path] = None,
) -> None:
    """Re-verify external catalog integrity and revocation status (called at publication time)."""
    cat = load_external_catalog(
        builtin_names=builtin_names,
        extra_dir=extra_dir,
        expected_digest=expected_catalog_digest,
    )
    if cat is None or cat.catalog_digest != expected_catalog_digest:
        raise PermissionError('external-skill-catalog-drift')
    if revision in cat.revoked_revisions:
        raise PermissionError('external-skill-revision-revoked')
    spec = cat.skills.get(name)
    if not spec or spec.get('version') != version or compute_skill_revision(spec) != revision:
        raise PermissionError('external-skill-revision-drift')
