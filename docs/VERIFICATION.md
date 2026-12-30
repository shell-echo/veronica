<p align="right"><a href="VERIFICATION.md"><strong>English</strong></a> · <a href="VERIFICATION.zh-CN.md">简体中文</a></p>

# Verification & Offline Audit Guide

Veronica provides tamper-evident canonical digests and offline cross-language verification across execution and governance artifacts. Independent auditors can verify all exports in air-gapped environments without live database connections or network access.

## Dual-Language Witness Architecture

To eliminate single-implementation blind spots, Veronica maintains two independent offline verifiers:

1. **Python Verifier (`veronica.cli`)**: Canonical digest, structural schema, and freeze-chain checks run on pure Python 3.14+ standard libraries; Ed25519 signature verification (`verify-signed-gate-bundle` and `verify-production-readiness --verify-archived-crypto`) uses optional `cryptography` (installed into isolated `tools/runtime/.venv` via `install_a2_container_wheels.py`).
2. **Go Witness (`tools/witness_go/`)**: Pure Go 1.26+ standard library implementation with zero external module dependencies, including native `crypto/ed25519` verification and optional `--enforce-separation-of-duties` keyring checks.

Both implementations enforce matching canonical JSON rules, strict field allowlists, rejection of non-finite numbers (`NaN` / `Infinity`), duplicate-key rejection, unpaired UTF-16 surrogate rejection, symmetric 4300-digit integer bounds, and symlink guards validated by cross-language conformance vectors.

## Offline Verification of Exported Audit Snapshots

After exporting a tenant's WorkOrder, Module, or Agent audit snapshot JSON file, verify it independently with both Python and Go:

```bash
# Python offline verification
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-audit-snapshot --file workorder_audit.json
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-module-audit-snapshot --file module_audit.json
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-agent-audit-snapshot --file agent_audit.json

# Go Witness offline verification
(cd tools/witness_go && go run . verify-workorder-audit /path/to/workorder_audit.json)
(cd tools/witness_go && go run . verify-module-audit /path/to/module_audit.json)
(cd tools/witness_go && go run . verify-agent-audit /path/to/agent_audit.json)
```

Passing checks return JSON containing `"verified": true` (`verify-agent-audit-snapshot` cryptographically checks the canonical snapshot digest over the session/turn-log, agent-grant, and budget-usage SQLite file digests and aggregate grant/turn/token counts). Any field mutation, ordering tamper, forged digest, or falsified maturity flag fails closed with a non-zero exit code.

## Engineering Gates & Pre-Release Self-Checks

| Check | Python CLI Command | Go Witness Subcommand |
| :--- | :--- | :--- |
| Reproducible `.git`-free runtime set | `veronica verify-reproducible` | — |
| Tamper-evident deploy bundle | `veronica verify-deploy-bundle --bundle-dir <dir>` | — |
| Container static contracts | `veronica verify-a3-container-stack --contracts-only` | `verify-a3-container-stack` |
| Kubernetes manifest contracts | `veronica verify-k8s-contracts` | — |
| Security / Reliability / Compatibility gates | `veronica verify-security-gate` (and peers) | `verify-gate-evidence` |
| Kernel freeze readiness dossier | `veronica build-freeze-readiness-dossier` | `verify-freeze-readiness-dossier` |
| Ed25519 external signed gate bundle | `veronica verify-signed-gate-bundle --file <bundle.json> --keyring-file <keyring.json> --enforce-separation-of-duties` | `verify-signed-gate-bundle --keyring <keyring.json> <bundle.json>` |
| Deployment qualification (8 checks) | `veronica verify-deployment-qualification` | `verify-deployment-qualification` |
| Production readiness (8 checks) | `veronica verify-production-readiness [--verify-archived-crypto]` | `verify-production-readiness` |

> **Clean-Checkout Baseline Reproducibility**: The signed 8-Gate contract baseline binds to 9 SHA-256 locked contract artifacts listed in `tools/contract/requirements.lock` (stored under gitignored `tools/contract/artifacts/`). Before running `verify-production-readiness` in a fresh `git clone` or `git archive`, hydrate and verify those 9 files first via `python3 -B tools/contract/setup.py --download-artifacts-only`. Combining `--verify-file` with `--verify-archived-crypto` is rejected fail-closed so offline checks never silently skip signature verification.

See [Go Witness Manual](../tools/witness_go/README.md) for all 13 Go subcommands and build steps.

## Observability & Langfuse Verification Tiers

Telemetry verification is intentionally split into two tiers to avoid confusing offline mock passes with live backend qualification:

1. **Offline CI Gate (Python 3.14 & 3.15)**: `tests/unit/test_telemetry_otlp.py` and `tests/integration/test_telemetry_trace_e2e.py` run in CI on `main` pushes and pull requests, verifying OTLP wire schema, `langfuse_v3` / `langfuse_v4` projection headers, closed-domain `prod_zero_pii`, `dev_whitebox` URL/secret redaction, post-TLS pre-write auth checks, egress IP classification, and fail-open lifecycle drain.
2. **Optional Live Langfuse v4 Qualification Gate**: `tests/integration/test_langfuse_live_smoke.py` verifies real OTLP v4 ingestion (`x-langfuse-ingestion-version: 4`) and `/api/public/v2/observations` readback against a live local or private-VPC Langfuse `4.107.0` instance (see [OTLP Trace & Langfuse Integration Guide](OBSERVABILITY_OTLP_LANGFUSE.md)).

## Honesty Boundaries

- **Self-Checks Do Not Replace Approval**: Built-in verifier outputs prove technical structural, security, and consistency invariants over the tested workspace or snapshot; built-in honesty markers (`prototype_only`, `production_approved`) never flip automatically on passing tests.
- **External Governance Sign-Off Archive**: Formal kernel freeze, deployment qualification, and production approvals are issued and archived independently through formal governance review (see [Governance Archive Index](../plans/README.md)).
