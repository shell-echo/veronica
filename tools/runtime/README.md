# Optional Locked Runtime Stack (`tools/runtime/`)

Veronica's core Python kernel (`pyproject.toml`) has **zero mandatory external dependencies**. This directory provides SHA-256 locked optional wheel manifests and pure-stdlib installers for two optional deployment profiles:

- **Option A2 (`a2`)**: ASGI (`uvicorn`) + Ed25519 (`cryptography`) + HTTP client (`httpx`) with local SQLite storage.
- **Option A3 (`a3`)**: Everything in Option A2 plus PostgreSQL 18 (`asyncpg`) for multi-replica high availability.

## Files in This Directory

| File | Description |
| :--- | :--- |
| [requirements.a2.lock.json](requirements.a2.lock.json) | Locked 13-package Option A2 wheel manifest (`uvicorn`, `starlette`, `anyio`, `cryptography`, `httpx`, `httpcore`, `h11`, `cffi`, `pycparser`, `certifi`, `click`, `idna`, `typing-extensions`) for CPython 3.14 on `linux/amd64`, `linux/arm64`, and `darwin/arm64` |
| [requirements.a3.lock.json](requirements.a3.lock.json) | Locked 14-package Option A3 wheel manifest (Option A2 packages + `asyncpg` for PostgreSQL 18) for CPython 3.14 on `linux/amd64`, `linux/arm64`, and `darwin/arm64` |
| [setup_a2.py](setup_a2.py) | Local pure-stdlib Option A2 venv bootstrapper (`tools/runtime/.venv`). Validates `requirements.a2.lock.json`, downloads or verifies local wheels strictly from `https://files.pythonhosted.org/` by exact byte size and SHA-256, installs offline via `--without-pip` using the verified `installer` wheel from `tools/contract/artifacts/`, and runs an Ed25519 import/sign/verify smoke check. Supports `--verify-only` for offline verification. |
| [install_a2_container_wheels.py](install_a2_container_wheels.py) | Container build-stage installer used by [Dockerfile](../../Dockerfile) (`a2` / `a3` targets) on Linux `linux/amd64` and `linux/arm64`. Downloads locked wheels from `https://files.pythonhosted.org/`, verifies exact byte size and SHA-256, installs offline with `--no-index --no-deps --no-compile`, and removes `pip` from the resulting venv. |

## Usage

### Local Option A2 Virtualenv (macOS arm64 / Linux)

```bash
# Hydrate contract artifacts once on a fresh checkout (provides the verified `installer` wheel)
python3 -B tools/contract/setup.py --download-artifacts-only

# Bootstrap and smoke-test tools/runtime/.venv
PYTHONPATH=src:spec/contract/source_inputs python3 -B tools/runtime/setup_a2.py

# Re-verify offline without network downloads
PYTHONPATH=src:spec/contract/source_inputs python3 -B tools/runtime/setup_a2.py --verify-only
```

### Container / Linux Option A3 Virtualenv (ASGI + Ed25519 + PostgreSQL 18)

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B tools/runtime/install_a2_container_wheels.py \
  --lock-file tools/runtime/requirements.a3.lock.json \
  --venv-dir tools/runtime/.venv
```

## Honesty & Security Boundaries

- **No PyPI Resolution or Build Hooks**: Both scripts reject non-`files.pythonhosted.org` URLs, check byte sizes and SHA-256 digests before installation, and avoid live dependency resolution.
- **WebSocket Transport Note**: Locked Option A2/A3 manifests intentionally omit `websockets` and `wsproto`; mounting live network WebSocket transport on `MultiTenantAsgiAdapter` requires an external WebSocket-capable ASGI server.
- **Governance Honesty**: Bootstrapping a local or container A2/A3 environment produces engineering verification output only and does not alter formal governance gate status.

See [Verification & Audit Guide](../../docs/VERIFICATION.md) ([简体中文](../../docs/VERIFICATION.zh-CN.md)) and [Deployment & Operations](../../docs/DEPLOYMENT.md) for container and Kubernetes procedures.
