<p align="right"><a href="VERIFICATION.md"><strong>English</strong></a> · <a href="VERIFICATION.zh-CN.md">简体中文</a></p>

# Verification & Offline Audit Guide

Veronica produces tamper-evident digests for execution and governance records so independent auditors can verify exported snapshots in air-gapped environments — with zero live database or network access.

---

## Dual-Language Witness Architecture

To avoid trusting a single implementation, Veronica ships two independent offline verifiers:

1. **Python Verifier (`veronica.cli`)**: Runs digest, schema, and freeze-chain checks on pure Python 3.14+ standard libraries. Ed25519 signature checks (`verify-signed-gate-bundle` and `--verify-archived-crypto`) use optional `cryptography` in `tools/runtime/.venv`.
2. **Go Witness (`tools/witness_go/`)**: Pure Go 1.26+ standard library binary with zero external dependencies, including native `crypto/ed25519` verification and optional `--enforce-separation-of-duties` checks.

Both verifiers enforce identical canonical JSON rules — rejecting unknown fields, duplicate keys, malformed Unicode surrogates, non-finite numbers (`NaN`/`Infinity`), oversized integers (>4300 digits), and symlinks.

---

## Verifying Exported Audit Snapshots Offline

After exporting a WorkOrder, Module, or Agent audit snapshot JSON file, verify it with both Python and Go:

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

Passing checks print JSON containing `"verified": true`. Any tampered field, digest mismatch, or falsified maturity flag fails closed with a non-zero exit code.

---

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

> **Clean-Checkout Requirement**: Before running `verify-production-readiness` in a fresh `git clone`, restore the 9 SHA-256 locked contract artifacts listed in `tools/contract/requirements.lock`:
> ```bash
> python3 -B tools/contract/setup.py --download-artifacts-only
> ```
> Combining `--verify-file` with `--verify-archived-crypto` is rejected fail-closed so offline checks never silently skip signature verification.

See [Go Witness Manual](../tools/witness_go/README.md) for all 13 Go subcommands and build steps.

---

## Observability & Langfuse Verification Tiers

1. **Offline CI Gate (Python 3.14 & 3.15)**: `tests/unit/test_telemetry_otlp.py` and `tests/integration/test_telemetry_trace_e2e.py` verify OTLP encoding, Langfuse v3/v4 projection headers, zero-PII and redacted profiles, egress IP classification, and fail-open shutdown draining.
2. **Optional Live Langfuse v4 Qualification Gate**: `tests/integration/test_langfuse_live_smoke.py` verifies real OTLP v4 ingestion (`x-langfuse-ingestion-version: 4`) and `/api/public/v2/observations` readback against a running Langfuse `4.107.0` instance ([OTLP & Langfuse Guide](OBSERVABILITY_OTLP_LANGFUSE.md)).

---

## Honesty Boundaries

- **Self-Checks Do Not Replace Formal Approval**: Passing verifiers prove technical integrity and security invariants over the tested snapshot; built-in governance markers (`prototype_only`, `production_approved`) never flip automatically.
- **External Governance Archive**: Formal freeze, qualification, and production approvals live separately under [Governance Archive Index](../plans/README.md).
