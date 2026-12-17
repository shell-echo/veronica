<p align="right"><a href="README.md"><strong>English</strong></a> · <a href="README.zh-CN.md">简体中文</a></p>

# Governance Archive Index

This directory preserves Veronica's formal architecture acceptance, kernel freeze sign-offs, deployment qualification runbooks, cloud observation evidence, and production approval archives. For daily developer and operator documentation, see [Project Overview](../README.md) and [Documentation Index](../docs/README.md).

## Active Governance Archives (`plans/contract_foundation/`)

| Archive File | Purpose |
| :--- | :--- |
| [R36_BLUEPRINT_ACCEPTANCE.md](contract_foundation/R36_BLUEPRINT_ACCEPTANCE.md) | Formal architecture blueprint acceptance record |
| [R36_49_REQUIREMENTS_COVERAGE_MAP.md](contract_foundation/R36_49_REQUIREMENTS_COVERAGE_MAP.md) | Core requirement-to-contract coverage map |
| [R36_C6_C7_PREFLIGHT_BASELINE.md](contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md) | Contract preflight and blocker closure baseline |
| [CANDIDATE_DISPOSITION.md](contract_foundation/CANDIDATE_DISPOSITION.md) | Candidate contract disposition decisions |
| [R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md](contract_foundation/R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md) | Kernel freeze sign-off packet & offline verification guide |
| [R36_8GATE_OWNER_FORMAL_SIGNOFF_RECORD.md](contract_foundation/R36_8GATE_OWNER_FORMAL_SIGNOFF_RECORD.md) | Repository owner formal kernel freeze sign-off record |
| [R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md](contract_foundation/R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md) | Production deployment qualification check & drill runbook |
| [K8S_CLOUD_DEPLOYMENT_OBSERVATION_EVIDENCE.md](contract_foundation/K8S_CLOUD_DEPLOYMENT_OBSERVATION_EVIDENCE.md) | 6-phase cloud Kubernetes observation evidence |
| [R36_PRODUCTION_APPROVAL_SIGNOFF_PACKET.md](contract_foundation/R36_PRODUCTION_APPROVAL_SIGNOFF_PACKET.md) | Production approval sign-off packet |
| [R36_OWNER_PRODUCTION_APPROVAL_RECORD.md](contract_foundation/R36_OWNER_PRODUCTION_APPROVAL_RECORD.md) | Repository owner formal production approval record |

## Signed & Traceability Assets

- `plans/contract_foundation/r36_8gate_signoff/`: Archived Ed25519 keyring (`trusted_keyring.json`) and signed gate bundle (`signed_gate_bundle.json`), cryptographically locked by offline verifiers—never edit manually.
- `plans/contract_foundation/traceability/`: Candidate selection, source input, and parent-disposition traceability tables automatically verified by contract integrity tests.
