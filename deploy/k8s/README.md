# Veronica Option A3 Kubernetes Deployment Manifests

> **Honesty boundary**: These manifests package the AP00 Option A3 runtime (`Dockerfile.a3`, non-root UID `10001`, read-only rootfs, Ed25519 auth, RBAC separation of duties, zero-PII `GET /ready` PostgreSQL `SELECT 1` probe, and per-tenant `pg_advisory_lock` distributed fencing). They do **not** represent passed formal `ContractArtifactGate`, `ApplicationDependencyLockGate`, `PlatformIntegrationGate`, `DeploymentQualificationGate`, or `ProductionApproval`.

## Security & High-Availability Guarantees

- **Zero inline credentials**: `VERONICA_AGENT_POSTGRES_DSN` is referenced exclusively via Kubernetes `Secret` (`veronica-a3-secrets`, key `agent-postgres-dsn`). Create the secret out-of-band before applying:
  ```bash
  kubectl create secret generic veronica-a3-secrets \
    --from-literal=agent-postgres-dsn='postgresql://<user>:<password>@<pg-host>:5432/<db>'
  ```
- **Hardened container security context**: `runAsNonRoot: true` (UID/GID `10001`), `readOnlyRootFilesystem: true`, `allowPrivilegeEscalation: false`, `capabilities.drop: [ALL]`, `seccompProfile: RuntimeDefault`, `automountServiceAccountToken: false`.
- **Zero-downtime multi-replica rollout**: `replicas: 2`, `maxUnavailable: 0`, `PodDisruptionBudget` (`minAvailable: 1`), `podAntiAffinity` across nodes, `livenessProbe` on `GET /health`, and `readinessProbe` on `GET /ready` (fail-closed `503` when PostgreSQL is unreachable).
- **Network least privilege**: `NetworkPolicy` restricts ingress to TCP `8080` and egress to DNS (`53`), PostgreSQL (`5432`), and HTTPS (`443`) for upstream LLM endpoints.

## Static Contract Verification (Zero Third-Party Deps)

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-k8s-contracts
```
