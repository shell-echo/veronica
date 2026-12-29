"""Render a scanned presentation inside the Office sandbox and bind its first-page preview."""
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import tempfile

MAX_DECK_BYTES = 16 * 1024 * 1024


def _read_regular_bounded(path: str) -> bytes:
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    fd = os.open(path, flags)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size > MAX_DECK_BYTES:
            raise ValueError('invalid-deck-source')
        chunks = []
        total = 0
        while True:
            buf = os.read(fd, 65536)
            if not buf:
                break
            total += len(buf)
            if total > MAX_DECK_BYTES:
                raise ValueError('deck-too-large')
            chunks.append(buf)
        return b''.join(chunks)
    finally:
        os.close(fd)


def _run_isolated(cmd, *, cwd: str, env: dict, timeout: int) -> bytes:
    proc = subprocess.Popen(
        cmd,
        cwd=cwd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    )
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            proc.kill()
        proc.wait(timeout=5)
        raise
    if proc.returncode != 0:
        raise subprocess.CalledProcessError(proc.returncode, cmd, output=stdout, stderr=stderr)
    return stdout


def render(path, expected, count):
    with tempfile.TemporaryDirectory(prefix='veronica-slide-') as temp:
        root = Path(temp)
        data = _read_regular_bounded(path)
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError('source_changed')
        (root / 'deck.pptx').write_bytes(data)
        lo_profile = root / 'lo-profile'
        lo_profile.mkdir(mode=0o700, exist_ok=True)
        env = {
            'HOME': temp,
            'TMPDIR': temp,
            'XDG_CONFIG_HOME': temp,
            'XDG_CACHE_HOME': temp,
            'PATH': '/usr/local/bin:/usr/bin:/bin',
            'LANG': 'C.UTF-8',
            'SAL_USE_VCLPLUGIN': 'svp',
        }

        _run_isolated(
            [
                'soffice',
                '--headless',
                '--nodefault',
                '--nolockcheck',
                '--nofirststartwizard',
                '--norestore',
                f'-env:UserInstallation=file://{lo_profile}',
                '--convert-to',
                'pdf',
                'deck.pptx',
            ],
            cwd=temp,
            env=env,
            timeout=55,
        )
        info = _run_isolated(['pdfinfo', 'deck.pdf'], cwd=temp, env=env, timeout=15)
        match = re.search(rb'^Pages:\s+(\d+)', info, re.M)
        if match is None:
            raise ValueError('render-page-count')
        pages = int(match[1])
        if pages != int(count) or not 1 <= pages <= 100:
            raise ValueError('render-page-count')
        _run_isolated(
            ['pdftoppm', '-scale-to', '1280', '-png', 'deck.pdf', 'page'],
            cwd=temp,
            env=env,
            timeout=55,
        )
        files = sorted(root.glob('page-*.png'))
        if len(files) != pages or any(f.stat().st_size < 64 for f in files):
            raise ValueError('render-incomplete')
        return dict(source=expected, pages=pages, preview=hashlib.sha256(files[0].read_bytes()).hexdigest())


if __name__ == '__main__':
    print(json.dumps(render(*sys.argv[1:])))
