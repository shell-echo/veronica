#!/usr/bin/env python3
"""Controlled zero-dependency renderer for the Option A3 + Preview Kubernetes overlay.

Combines the frozen `deploy/k8s/` core manifests with `deploy/k8s-preview/` without
modifying any file under `deploy/k8s/`. Validates all static contracts before emitting.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys


REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / 'src'
CONTRACT_INPUTS_DIR = REPO_ROOT / 'spec' / 'contract' / 'source_inputs'
for _p in (str(SRC_DIR), str(CONTRACT_INPUTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from veronica.container_verifier import validate_k8s_preview_contracts


def _inject_after_marker(base_text: str, marker: str, addition: str) -> str:
    if marker not in base_text:
        raise ValueError(f'k8s-preview-render-missing-marker:{marker.strip()}')
    return base_text.replace(marker, marker + addition, 1)


def render_combined_manifests(repo_root: Path = REPO_ROOT) -> str:
    root = Path(repo_root).resolve()
    validate_k8s_preview_contracts(root)

    k8s_dir = root / 'deploy' / 'k8s'
    preview_dir = root / 'deploy' / 'k8s-preview'

    dep = (k8s_dir / 'deployment.yaml').read_text(encoding='utf-8')
    env_addition = (
        '\n            - name: VERONICA_POSTGRES_DSN\n'
        '              valueFrom:\n'
        '                secretKeyRef:\n'
        '                  name: veronica-a3-secrets\n'
        '                  key: agent-postgres-dsn\n'
        '                  optional: false\n'
        '            - name: VERONICA_SHARED_PREVIEW_DIR\n'
        '              value: /mnt/shared-preview\n'
        '            - name: VERONICA_PREVIEW_REQUIRE_SHARED_PG\n'
        '              value: "1"\n'
        '            - name: VERONICA_PREVIEW_USE_AESGCM\n'
        '              value: "1"\n'
        '            - name: VERONICA_PREVIEW_WORKER_MODE\n'
        '              value: remote_required\n'
        '            - name: VERONICA_PREVIEW_WORKER_URL\n'
        '              value: http://veronica-preview-worker:8091\n'
        '            - name: VERONICA_PREVIEW_WORKER_HEADLESS_HOST\n'
        '              value: veronica-preview-worker-headless\n'
        '            - name: VERONICA_PREVIEW_WORKER_SECRET\n'
        '              valueFrom:\n'
        '                secretKeyRef:\n'
        '                  name: veronica-preview-worker-secret\n'
        '                  key: shared_secret\n'
        '                  optional: false\n'
        '            - name: VERONICA_WOPI_HOST_BASE_URL\n'
        '              value: http://veronica-a3:80\n'
        '            - name: VERONICA_OFFICE_ENGINE_URL\n'
        '              value: http://veronica-office-engine:9980'
    )
    mount_addition = (
        '\n            - name: veronica-tmp\n'
        '              mountPath: /tmp\n'
        '            - name: shared-preview\n'
        '              mountPath: /mnt/shared-preview'
    )
    volume_addition = (
        '\n        - name: veronica-tmp\n'
        '          emptyDir:\n'
        '            sizeLimit: 256Mi\n'
        '        - name: shared-preview\n'
        '          persistentVolumeClaim:\n'
        '            claimName: veronica-shared-preview-pvc'
    )

    patched_dep = _inject_after_marker(
        dep,
        '                  key: agent-postgres-dsn\n                  optional: false',
        env_addition,
    )
    patched_dep = _inject_after_marker(
        patched_dep,
        '            - name: veronica-data\n              mountPath: /var/lib/veronica',
        mount_addition,
    )
    patched_dep = _inject_after_marker(
        patched_dep,
        '        - name: veronica-data\n          emptyDir:\n            sizeLimit: 1Gi',
        volume_addition,
    )

    parts = [
        patched_dep.strip(),
        (k8s_dir / 'service.yaml').read_text(encoding='utf-8').strip(),
        (k8s_dir / 'pdb.yaml').read_text(encoding='utf-8').strip(),
        (k8s_dir / 'networkpolicy.yaml').read_text(encoding='utf-8').strip(),
        (preview_dir / 'preview-stack.yaml').read_text(encoding='utf-8').strip(),
    ]
    return '\n---\n'.join(parts) + '\n'


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Render verified Option A3 + Preview Kubernetes manifests.')
    parser.add_argument('--repo-root', type=Path, default=REPO_ROOT)
    parser.add_argument('--output', type=Path, default=None)
    args = parser.parse_args(argv)
    rendered = render_combined_manifests(args.repo_root)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding='utf-8')
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
