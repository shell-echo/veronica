# Kubernetes Preview & Conversion Overlay (`deploy/k8s-preview/`)

This overlay layers Veronica's 3-boundary preview service, isolated conversion worker, and optional Office engine on top of the frozen PostgreSQL + Ed25519 core manifests in `deploy/k8s/` without modifying any file inside `deploy/k8s/`.

## Component Topology

| Component | Role & Security Boundary |
| :--- | :--- |
| **Core Control Plane Patch** (`veronica-a3-preview-patch.yaml`) | Keeps `deploy/k8s/` byte-identical while adding `/tmp` `emptyDir`, shared RWX PVC (`veronica-shared-preview-pvc` at `/mnt/shared-preview`, `fsGroup: 10001`), `VERONICA_SHARED_PREVIEW_DIR`, and Worker/Office environment bindings. |
| **Cookieless Preview Frame** (`veronica-cookieless-frame`) | Separate HTTPS site (`read_only` rootfs, non-root UID `65532`, zero egress, `PodDisruptionBudget`) isolating untrusted interactive HTML previews off the Studio origin. |
| **Isolated Conversion Worker** (`veronica-preview-worker`) | Non-root UID `10002`, zero egress, ingress strictly from `veronica-a3`, `ClusterIP` + Headless Services for multi-replica fan-out, and `PodDisruptionBudget`. |
| **Pluggable Office Engine** (`veronica-office-engine`) | Pinned Collabora Online (`collabora/code:24.04.13.3.1`), egress restricted exclusively to `veronica-a3:8080` and cluster DNS, with probes and `PodDisruptionBudget`. |
| **Additive Control-Plane Egress** (`veronica-a3-preview-egress`) | Extends `veronica-a3` egress exclusively to Worker TCP `8091` and Office Engine TCP `9980`. |

## Assembly & Verification

1. Verify static Kubernetes preview contracts before deploying:
   ```bash
   python3 -B -m veronica.cli verify-k8s-preview-contracts --repo-root .
   ```
2. Render the combined manifest stream (or deploy directly with `kubectl apply -k deploy/k8s-preview`):
   ```bash
   python3 -B deploy/k8s-preview/render_preview_manifests.py --output /tmp/veronica-preview-rendered.yaml
   ```

> **Governance Notice**: These manifests are operational deployment templates — they do not constitute formal deployment qualification or production approval. Provision `veronica-a3-secrets`, `veronica-preview-worker-secret`, and `veronica-preview-config` out-of-band before applying.
