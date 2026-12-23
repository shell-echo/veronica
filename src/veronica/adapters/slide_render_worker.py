"""Render a scanned presentation inside the coding sandbox and bind its first-page preview."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def render(path, expected, count):
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        data = Path(path).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError('source_changed')
        (root / 'deck.pptx').write_bytes(data)
        env = {'HOME': temp, 'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8'}

        def run(*cmd):
            return subprocess.run(cmd, cwd=temp, env=env, timeout=30, capture_output=True, check=True).stdout

        run('soffice', '--headless', '--norestore', '--convert-to', 'pdf', 'deck.pptx')
        info = run('pdfinfo', 'deck.pdf')
        pages = int(re.search(rb'^Pages:\s+(\d+)', info, re.M)[1])
        if pages != int(count) or not 1 <= pages <= 100:
            raise ValueError('render-page-count')
        run('pdftoppm', '-scale-to', '1280', '-png', 'deck.pdf', 'page')
        files = sorted(root.glob('page-*.png'))
        if len(files) != pages or any(f.stat().st_size < 64 for f in files):
            raise ValueError('render-incomplete')
        return dict(source=expected, pages=pages, preview=hashlib.sha256(files[0].read_bytes()).hexdigest())


if __name__ == '__main__':
    print(json.dumps(render(*sys.argv[1:])))
