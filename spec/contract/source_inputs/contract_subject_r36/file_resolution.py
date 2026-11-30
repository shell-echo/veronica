"""Read the selected two-level local fixture before comparing its member graph."""

from contextlib import ExitStack, contextmanager
import errno
import os
from pathlib import Path
import stat

from .member_references import compare_member_references
from .subject import MemberBytes, ROLES, Result, _valid_subject


class RejectedLayout(ValueError):
    pass


@contextmanager
def _open_root(package):
    path = Path(package)
    if not path.is_absolute() or path.anchor != '/' or '..' in path.parts or path == Path('/'):
        raise RejectedLayout('contract-package-path')
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    directory = os.open('/', flags)
    try:
        for part in path.parts[1:]:
            child = os.open(part, flags, dir_fd=directory)
            os.close(directory)
            directory = child
        yield directory
    finally:
        os.close(directory)


def _check_names(directory, expected):
    missing = set(expected)
    with os.scandir(directory) as entries:
        for entry in entries:
            if entry.name not in missing:
                raise RejectedLayout('contract-package-layout')
            missing.remove(entry.name)
    if missing:
        raise FileNotFoundError('contract package member missing')


def _signature(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def _read_member(directory, name, length):
    before = os.stat(name, dir_fd=directory, follow_symlinks=False)
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise RejectedLayout('contract-package-member-type')
    if before.st_size != length or length > 1024:
        raise RejectedLayout('contract-package-member-length')

    signature = _signature(before)
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    file = os.open(name, flags, dir_fd=directory)
    try:
        if _signature(os.fstat(file)) != signature:
            raise RejectedLayout('contract-package-drift')
        data = bytearray()
        while len(data) <= length:
            chunk = os.read(file, length + 1 - len(data))
            if not chunk:
                break
            data.extend(chunk)
        if len(data) != length or _signature(os.fstat(file)) != signature:
            raise RejectedLayout('contract-package-drift')
        return bytes(data), signature
    finally:
        os.close(file)


def _read_package(package, members):
    names = {role: set() for role in ROLES}
    for member in members:
        names[member.role].add(member.name + '.json')

    with _open_root(package) as root, ExitStack() as directories:
        root_signature = _signature(os.fstat(root))
        _check_names(root, names)
        open_roles = {}
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        for role, expected_names in names.items():
            directory = os.open(role, flags, dir_fd=root)
            directories.callback(os.close, directory)
            open_roles[role] = directory, _signature(os.fstat(directory))
            _check_names(directory, expected_names)

        payloads, snapshots = [], []
        for member in members:
            directory, _ = open_roles[member.role]
            name = member.name + '.json'
            data, signature = _read_member(directory, name, member.length)
            payloads.append(MemberBytes(member.role, member.name, data))
            snapshots.append((directory, name, signature))

        for directory, name, signature in snapshots:
            if _signature(os.stat(name, dir_fd=directory, follow_symlinks=False)) != signature:
                raise RejectedLayout('contract-package-drift')
        for role, (_, signature) in open_roles.items():
            if _signature(os.stat(role, dir_fd=root, follow_symlinks=False)) != signature:
                raise RejectedLayout('contract-package-drift')
        with _open_root(package) as reopened:
            if _signature(os.fstat(reopened)) != root_signature:
                raise RejectedLayout('contract-package-drift')
        return tuple(payloads)


def resolve_member_files(expected, observed, *, root, package):
    """Resolve exact local fixture files and consume their bytes in the CT481 comparison."""
    if not _valid_subject(expected) or not _valid_subject(observed):
        return Result('unresolved', 'typed-contract-subject')
    if expected != observed:
        return Result('blocked', 'contract-subject-drift')
    keys = {(member.role, member.name) for member in expected.members}
    if len(keys) != len(expected.members) or {role for role, _ in keys} != ROLES:
        return Result('blocked', 'contract-member-declarations')
    try:
        payloads = _read_package(package, expected.members)
    except RejectedLayout as error:
        return Result('blocked', str(error))
    except OSError as error:
        if error.errno in (errno.ELOOP, errno.ENOTDIR):
            return Result('blocked', 'contract-package-member-type')
        return Result('unresolved', 'contract-package-read')
    except (TypeError, ValueError):
        return Result('unresolved', 'contract-package-read')
    return compare_member_references(expected, observed, payloads, root=root)
