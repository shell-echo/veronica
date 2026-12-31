# Kubernetes Preview & Conversion Overlay (`deploy/k8s-preview/`)

This directory layers the 3-boundary preview, conversion worker, and optional Office engine stack on top of the frozen Option A3 core manifests in `deploy/k8s/` without modifying any file inside `deploy/k8s/`.

## Architecture & Boundary Alignment

- **Core Control Plane (`deploy/k8s/`)**: Remained byte-identical to preserve the Option A3 freeze-chain contracts. `veronica-a3-preview-patch.yaml` adds the `/tmp` `emptyDir`, RWX PVC (`veronica-shared-preview-pvc` at `/mnt/shared-preview` with `fsGroup: 10001`), `VERONICA_SHARED_PREVIEW_DIR`, `VERONICA_WOPI_HOST_BASE_URL=http://veronica-a3:80`, and Worker/Office environment bindings.
- **Cookieless Preview Frame (`veronica-cookieless-frame`)**: Separate HTTPS site deployment (`ghcr.io/shell-echo/veronica-cookieless-frame:0.1.0-ap00`), read-only rootfs, non-root UID `65532`, zero egress, `readinessProbe`, `livenessProbe`, and `PodDisruptionBudget`.
- **Isolated Conversion Worker (`veronica-preview-worker`)**: Isolated conversion worker (`ghcr.io/shell-echo/veronica-preview-worker:0.1.0-ap00`), non-root UID `10002`, `python -B -m veronica.preview_worker_service`, zero egress, ingress strictly from `app.kubernetes.io/name: veronica-a3`, both `ClusterIP` and Headless (`clusterIP: None`) Services for multi-replica Pod fan-out, `readinessProbe`, `livenessProbe`, and `PodDisruptionBudget`.
- **Pluggable Office Engine (`veronica-office-engine`)**: Pinned Collabora Online image (`collabora/code:24.04.13.3.1`), `aliasgroup1: http://veronica-a3:80`, egress strictly restricted to `app.kubernetes.io/name: veronica-a3` port `8080` and kube-system DNS, `readinessProbe`, `livenessProbe`, and `PodDisruptionBudget`.
- **Additive Control-Plane Egress (`veronica-a3-preview-egress`)**: Extends `app.kubernetes.io/name: veronica-a3` egress exclusively to Worker TCP `8091` and Office Engine TCP `9980`.

## Assembly & Verification

1. Verify static contracts before deployment:

```bash
python3 -B -m veronica.cli verify-k8s-preview-contracts --repo-root .
```

2. Render the combined manifest stream (or use `kubectl apply -k deploy/k8s-preview`):

```bash
python3 -B deploy/k8s-preview/render_preview_manifests.py --output /tmp/veronica-preview-rendered.yaml
```

> **Honesty notice**: These manifests are operational deployment templates and do NOT represent formal `PlatformIntegrationGate`, `DeploymentQualificationGate`, or `ProductionApproval`. Create `veronica-a3-secrets`, `veronica-preview-worker-secret`, and `veronica-preview-config` externally before applying.
