# Veronica AP00 Option A prototype container image (zero unlocked third-party deps).
# Honesty boundary: local prototype packaging only; does NOT represent formal
# ContractArtifactGate, ApplicationDependencyLockGate, DeploymentQualificationGate,
# or ProductionApproval.

FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src:/app/spec/contract/source_inputs

WORKDIR /app

COPY pyproject.toml /app/pyproject.toml
COPY src/veronica /app/src/veronica
COPY spec/contract/source_inputs /app/spec/contract/source_inputs
COPY modules /app/modules
COPY plans/contract_foundation/R36_49_REQUIREMENTS_COVERAGE_MAP.md /app/plans/contract_foundation/R36_49_REQUIREMENTS_COVERAGE_MAP.md

RUN useradd --create-home --uid 10001 veronica \
    && mkdir -p /var/lib/veronica \
    && chown -R veronica:veronica /var/lib/veronica

USER veronica

EXPOSE 8080

HEALTHCHECK --interval=5s --timeout=3s --start-period=2s --retries=3 \
    CMD ["python", "-B", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=2)"]

ENTRYPOINT ["python", "-B", "-m", "veronica.cli"]
CMD ["serve", "--data-dir", "/var/lib/veronica", "--host", "0.0.0.0", "--port", "8080"]
