<p align="right"><a href="README.md"><strong>English</strong></a> · <a href="README.zh-CN.md">简体中文</a></p>

# Veronica Go Witness (Offline Independent Verifier)

`tools/witness_go/` is a **zero-external-dependency** offline verifier written in pure Go standard library to independently validate Veronica's exported audit snapshots, gate evidence packages, Ed25519 external signed gate bundles, and deployment/production readiness reports across language boundaries.

## Requirements

- Go 1.24 or later (`go.mod` contains zero external `require` dependencies)

## Build & Test

```bash
cd tools/witness_go
go vet ./...
go test -count=1 ./...
go build -o veronica-witness .
```

## Supported Subcommands (13 Total)

```bash
./veronica-witness <subcommand> <json-file>
# For Ed25519 external signed gate bundles, also supply --keyring:
./veronica-witness verify-signed-gate-bundle --keyring <trusted_keyring.json> <signed_gate_bundle.json>
```

| Subcommand | Verification Target |
| :--- | :--- |
| `verify-workorder-audit` | Tamper-evident verification of WorkOrder audit snapshots |
| `verify-module-audit` | Tamper-evident verification of governed module audit snapshots |
| `verify-agent-audit` | Verification of Agent 3-store audit snapshots (grants, usage ledger, and turn log; does not verify session erasure tombstones) |
| `verify-gate-submission` | Gate submission bundle schema and integrity verification |
| `verify-handoff-packet` | Engineering handoff packet verification |
| `verify-a3-container-stack` | PostgreSQL + Ed25519 production-like container stack report and embedded contract digest verification (run Python `verify-k8s-contracts` separately for Kubernetes manifests) |
| `verify-c7-blockers` | Contract preflight blocker closure dossier verification |
| `verify-kernel-freeze-chain` | Kernel freeze dependency chain verification |
| `verify-gate-evidence` | Security / Reliability / Compatibility gate evidence verification |
| `verify-freeze-readiness-dossier` | Freeze readiness dossier verification |
| `verify-signed-gate-bundle` | Ed25519 multi-key external signed bundle verification (`--keyring`) |
| `verify-deployment-qualification` | Deployment qualification 8-check verification |
| `verify-production-readiness` | Production readiness 8-check verification |

## Verification Discipline

- **Strict Fail-Closed**: Rejects unknown fields, type mismatches, duplicate keys, non-finite numbers, unpaired UTF-16 surrogates, integers exceeding 4300 digits, digest mismatches, invalid signatures, and falsified honesty markers.
- **Integer Range Contract**: Generic canonical JSON serialization accepts integers up to 4300 digits, while structured numeric counters and timestamps decoded into Go `int64` fields enforce signed 64-bit bounds (`[-2^63, 2^63 - 1]`) across Python and Go.
- **Cross-Language Parity**: Canonical JSON serialization and SHA-256 computation match Python byte-for-byte, guarded continuously by `tests/integration/test_go_witness_cross_language.py`.
