"""Stage verified upload bytes in the sandbox, without replacing an existing name."""
import base64
import fcntl
import hashlib
import os
import stat
import sys


def install(root, name, tmp, offset, data, digest):
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    top = os.open(root, flags)
    try:
        fcntl.flock(top, fcntl.LOCK_EX)
        if '/' in name or name in ('', '.', '..') or '/' in tmp or tmp in ('', '.', '..'):
            raise ValueError('invalid-path')
        if offset <= 0:
            try:
                os.unlink(tmp, dir_fd=top)
            except FileNotFoundError:
                pass
            if offset < 0:
                return
        try:
            os.mkdir('uploads', mode=0o700, dir_fd=top)
        except FileExistsError:
            pass
        dest = os.open('uploads', flags, dir_fd=top)
        try:
            create = os.O_CREAT | os.O_EXCL if offset == 0 else 0
            fd = os.open(tmp, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK | create, 0o600, dir_fd=top)
            with os.fdopen(fd, 'r+b') as handle:
                info = os.fstat(fd)
                if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size != offset:
                    raise ValueError('upload-drift')
                handle.seek(offset)
                handle.write(data)
                if digest:
                    handle.flush()
                    os.fsync(fd)
                    handle.seek(0)
                    if hashlib.file_digest(handle, 'sha256').hexdigest() != digest:
                        raise ValueError('upload-mismatch')
                    try:
                        os.link(tmp, name, src_dir_fd=top, dst_dir_fd=dest, follow_symlinks=False)
                    except FileExistsError:
                        # A previous final write may have committed before its response was lost.
                        current = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=dest)
                        with os.fdopen(current, 'rb') as prior:
                            st = os.fstat(current)
                            if (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_size != offset + len(data)
                                    or hashlib.file_digest(prior, 'sha256').hexdigest() != digest):
                                raise
                    os.unlink(tmp, dir_fd=top)
        finally:
            os.close(dest)
    finally:
        os.close(top)


if __name__ == '__main__':
    name, tmp, offset, data, digest = sys.argv[1:]
    install('/mnt/user-data', name, tmp, int(offset), base64.b64decode(data, validate=True), digest)
