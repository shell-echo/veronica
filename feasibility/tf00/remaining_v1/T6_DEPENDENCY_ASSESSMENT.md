# T6 bounded runtime input assessment

Current state: independent admission review passed (0 blocker / 0 major / 0 minor); no container/VM
mutation or build has occurred. Technical implementation may proceed; execution needs exact review. This is a feasibility dependency assessment, not technology selection or production approval.

The preferred candidate is the already installed Apple Container 1.4.1 with Containerization 0.45.0.
The existing daemon has a foreign running container. It must remain running and unchanged. Exact host
CLI, API service, image service, Linux runtime, and existing Go 1.26.8 compiler/linker/assembler bytes
are recorded in metadata/T6_HOST_TOOLS.json. These are existing trusted host inputs, not freshly
downloaded or independently reproduced vendor binaries. Installed version metadata agrees with the
selected release. No upgrade, daemon restart, installation, global cleanup or network mutation is allowed.

## Image and kernel

The preferred image is the existing `ghcr.io/apple/containerization/vminit:0.45.0`, used both as init
and as the small workload root filesystem. The workload command will be a separately mounted,
repository-authored static Linux/arm64 probe, not the image's init command. This is an experiment-only
use of the image; startup success is not assumed. The OCI index is
`aa6ab59d0938f7fadb54ac27e80959bdd2f1dafa8050011086d5f8ab1350fd6c`, arm64 manifest
`1fd7044462959fdb8851ceff94c172bb46f0e1635319f805e1ef9d8b1fe8bd73`, and compressed layer
`50e1dd7309c73c789047202bac5bcdfe045d5599e28b5b02129907d3f5f931b8` (69,077,685 bytes).
The cached manifest exactly matches the official GHCR response, read with a transient anonymous
public pull token; no account credential was used or retained and no layer was downloaded.
The image-list CLI deliberately filters infrastructure images; its empty output was not evidence
that this image was absent. Cached descriptors and selected layer inventory are retained in metadata.

The already unpacked vminit snapshot is 671,088,640 logical bytes / 188,776,448 allocated bytes,
SHA-256 `56439c6537dc4b5ac230093e649b2f10acf91017a7a4ad900dfc23372d903cce`.
Its snapshot-info descriptor points to that exact shared read-only source. Runtime must verify both
before each create, preserve their hashes afterwards, and never delete or rebuild this shared snapshot.
Its provenance boundary is the existing host cache: the ext4 snapshot was not independently rebuilt
from the publisher layer, so a matching OCI descriptor alone is not a proof of all ext4 contents.

Existing kernel: `vmlinux-6.18.35-197-debug`, 30,423,552 bytes, SHA-256
`fb2cfb79eb1ae19447a85d75682d7fa5cfec97e24beb2609a492b806e8072c8d`.
Host properties identify Kata 3.32.0's official arm64 archive (SHA-256
`8736c054d9223974735394f822000823baef509e1c33405ec798240fa9b6e4b5`). Publisher release metadata
matches that archive identity, but no independently verified per-file extraction receipt exists here.
Use the explicit already present kernel path; do not download/install or change a default kernel.

## Compared alternatives

- Cached Alpine 3.24.2 has a verified official index/arm64 descriptor and 16-package inventory.
  Its unpacked snapshot is absent. Exact Apple source automatically unpacks on this miss into a
  shared cache and sets ordinary image capacity to 512 GiB sparse. That is not 512 GiB of immediate
  physical allocation, but its shared cache mutation and cleanup cannot be attributed exclusively
  to this experiment. Do not create it in this scope.
- BoxLite 0.10.4 publishes a native CLI archive (40,817,564 bytes, SHA-256
  `4038615c2361152907f83a411fec18fa6767fd5be7b670bd876347a6e89efa1a`). Its source supports private
  home, prepared rootfs, disabled networking and disk sizing. It remains a fallback requiring new
  artifact/embedded-runtime admission and independent lifetime controls; no artifact was acquired.
  Core is Apache-2.0; the repository NOTICE explicitly distinguishes its mixed-license apps workspace.
- Docker Desktop remains unavailable/unqualified under the current exact baseline. No daemon or
  entitlement change is implied. A custom VM/runtime is rejected: mature candidates provide the
  necessary isolation. Custom code is limited to lease fixtures, normalized authorization adapter,
  observation/cleanup controller and a tiny guest probe.

## Licenses and security

Apple Container and Containerization are Apache-2.0; exact publisher texts are retained. Their
source Package.resolved files pin 36 distinct dependency revisions; corresponding license texts
were fetched from those exact revisions (LICENSE, LICENSE.txt or LICENSE.md), including Apache-2.0
with Swift runtime exception, MIT and zstd's dual-license text. This is a source-dependency review,
not a claim that a source lock file is a binary SBOM. Kernel licensing is Linux GPL-2.0-only with
the documented syscall note; existing Go is BSD-3-Clause. No redistributed modified vendor artifact
or end-user distribution is produced. Keep source notices and published-source references available.

The official Apple Container advisory feed includes GHSA-44v5-vx46-ghv6 affecting 1.4.1's Kubernetes
kubeconfig import path. This scope excludes every K8s/kubeconfig/kubectl command and arbitrary image.
The Containerization feed's listed affected ranges are below 0.45.0; this is a bounded feed result,
not a blanket vulnerability-free claim. Exact source-dependency OSV commit queries found two entries:

- CVE-2026-64785 / GHSA-q3g2-m552-3r9c: SwiftNIO HTTP/2-to-HTTP/1 codec header validation. The official
  advisory describes HTTP/1 backend translation exposure. This experiment has no HTTP gateway,
  no guest network interface, no registry pull and no untrusted header fixture.
- CVE-2026-43823 / GHSA-8q93-f6xh-4f6f: malformed RSA public-key DER/PEM parsing. This experiment
  introduces no RSA keys, TLS service or account credential and calls no key-import command.

These are exposure restrictions, not binary reachability proofs. They apply only to the bounded
trusted synthetic probe. Unknown future advisories, existing host/daemon compromise and hypervisor
defects remain outside this proof. New packages or real untrusted workloads require renewed review.

## Operational admission conditions

Exact Apple source permits cached-only fetch with `--max-concurrent-downloads 0`: a cache miss
throws before sending the image-pull request. It does not suppress snapshot unpack, so existing
snapshot verification is separately mandatory. Use `--network none --no-dns`, explicit init/kernel,
read-only workload root, `--cap-drop ALL`, one read-only task probe mount and a bounded tmpfs only.
No SSH/Rosetta/K8s, user mounts, port publishing, volumes, network creation or credential lookup.

Create exactly named and labelled task resources; consume no pre-existing container even on an ID
collision. The daemon's per-container bundle is an explicit transient experiment side effect outside
the source checkout, removed only through exact-ID container deletion after proving ownership.
Shared image/kernel/daemon/configuration inputs remain read-only. Compare foreign-state fingerprints
without recording business contents; any drift stops new actions and preserves owned cleanup duty.

The guest probe is compiled from one reviewed Go source file using the existing trusted compiler,
`GOOS=linux GOARCH=arm64 CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off GOSUMDB=off`, `-p=1`, and
task-local build/output caches. No Go module, downloaded dependency or user build cache is consumed.
Compiler and source/tool tree drift must be checked, with a bounded owned build process group.

Upgrade/exit: retain source/digest/fixture observations; delete only task-owned containers, build
cache and scratch. Future versions must repeat affected dependency and adapter reviews. Native IDs,
daemon receipts and image objects never become Veronica authority. If these conditions cannot be
enforced, the candidate remains unknown; do not silently broaden mutation or resource scope.
