# Veronica unified multi-target container image (`core` | `a2` | `a3`).
# Targets:
#   - `core`: pure Python 3.14 stdlib runtime (zero unlocked third-party deps)
#   - `a2`:   Option A2 read-only ASGI + Ed25519 runtime (13 SHA256-locked wheels)
#   - `a3`:   Option A3 read-only ASGI + Ed25519 + PostgreSQL (`asyncpg`, 14 SHA256-locked wheels; default)
#
# Honesty boundary: operational packaging only; does NOT represent formal
# ContractArtifactGate, ApplicationDependencyLockGate, PlatformIntegrationGate,
# DeploymentQualificationGate, or ProductionApproval.

FROM python:3.14-slim AS app-base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src:/app/spec/contract/source_inputs

WORKDIR /app

COPY pyproject.toml /app/pyproject.toml
COPY src/veronica /app/src/veronica
COPY spec/contract/source_inputs /app/spec/contract/source_inputs
COPY modules /app/modules
COPY extensions/skills /app/extensions/skills
COPY plans/contract_foundation/R36_49_REQUIREMENTS_COVERAGE_MAP.md /app/plans/contract_foundation/R36_49_REQUIREMENTS_COVERAGE_MAP.md

RUN useradd --create-home --uid 10001 veronica \
    && mkdir -p /var/lib/veronica /etc/veronica /mnt/shared-preview \
    && chown -R veronica:veronica /var/lib/veronica /mnt/shared-preview

USER veronica

EXPOSE 8080

FROM app-base AS core

HEALTHCHECK --interval=5s --timeout=3s --start-period=2s --retries=3 \
    CMD ["python", "-B", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=2)"]

ENTRYPOINT ["python", "-B", "-m", "veronica.cli"]
CMD ["serve", "--data-dir", "/var/lib/veronica", "--host", "0.0.0.0", "--port", "8080"]

FROM python:3.14-slim AS builder-base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/build/src:/build/spec/contract/source_inputs

WORKDIR /build

COPY src/veronica/__init__.py /build/src/veronica/__init__.py
COPY src/veronica/dependency_lock_verifier.py /build/src/veronica/dependency_lock_verifier.py
COPY spec/contract/source_inputs /build/spec/contract/source_inputs
COPY tools/runtime/install_a2_container_wheels.py /build/tools/runtime/install_a2_container_wheels.py

FROM builder-base AS builder-a2

COPY tools/runtime/requirements.a2.lock.json /build/tools/runtime/requirements.a2.lock.json

RUN python -B /build/tools/runtime/install_a2_container_wheels.py \
    --lock-file /build/tools/runtime/requirements.a2.lock.json \
    --venv-dir /opt/veronica-a2-venv

FROM app-base AS a2

COPY --from=builder-a2 /opt/veronica-a2-venv /opt/veronica-a2-venv
COPY tools/runtime/requirements.a2.lock.json /app/tools/runtime/requirements.a2.lock.json

HEALTHCHECK --interval=5s --timeout=3s --start-period=2s --retries=3 \
    CMD ["/opt/veronica-a2-venv/bin/python", "-B", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=2)"]

ENTRYPOINT ["/opt/veronica-a2-venv/bin/python", "-B", "-m", "veronica.cli"]
CMD ["serve-asgi", "--data-dir", "/var/lib/veronica", "--host", "0.0.0.0", "--port", "8080", "--modules-root", "/app/modules"]

FROM builder-base AS builder-a3

COPY tools/runtime/requirements.a3.lock.json /build/tools/runtime/requirements.a3.lock.json

RUN python -B /build/tools/runtime/install_a2_container_wheels.py \
    --lock-file /build/tools/runtime/requirements.a3.lock.json \
    --venv-dir /opt/veronica-a3-venv

FROM app-base AS a3

COPY --from=builder-a3 /opt/veronica-a3-venv /opt/veronica-a3-venv
COPY tools/runtime/requirements.a3.lock.json /app/tools/runtime/requirements.a3.lock.json

HEALTHCHECK --interval=5s --timeout=3s --start-period=2s --retries=3 \
    CMD ["/opt/veronica-a3-venv/bin/python", "-B", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=2)"]

ENTRYPOINT ["/opt/veronica-a3-venv/bin/python", "-B", "-m", "veronica.cli"]
CMD ["serve-asgi", "--data-dir", "/var/lib/veronica", "--host", "0.0.0.0", "--port", "8080", "--modules-root", "/app/modules"]
