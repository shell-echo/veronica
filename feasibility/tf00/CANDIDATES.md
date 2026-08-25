# TF00 F1 candidate research

> Checked against official primary sources on 2026-08-25. Research entry does not mean admission,
> selection, dependency lock, compatibility, or maturity.

Every artifact actually used after F1 must be locked by exact version and artifact Digest, have its
license and security status rechecked, and pass the unit-specific supply-chain and cleanup review.
`pending` means the artifact is not admitted and must not be executed.

## Candidate matrix

| Candidate | Intended T items | F1 version fact | License/source | Security and supply-chain boundary | Artifact lock | F1 disposition |
|---|---|---|---|---|---|---|
| PostgreSQL | T1, T4 | Current supported release `18.6`; local executable absent | [release notes](https://www.postgresql.org/docs/release/), [version policy](https://www.postgresql.org/support/versioning/), [PostgreSQL License](https://www.postgresql.org/about/licence/) | Use only a supported minor release; lock official package/image provenance and Digest before F2; no beta 19 input | `pending` | researched, not admitted |
| Temporal Server | T2, T3 | Latest official release observed as `v1.31.2`; local executable absent | [official releases](https://github.com/temporalio/temporal/releases), [MIT license](https://github.com/temporalio/temporal/blob/main/LICENSE) | `v1.31.2` addresses CVE-2026-5724 and has schema/upgrade constraints; lock server artifact/image Digest and exact persistence mode before F3 | `pending` | researched, not admitted |
| Explicit Python state-machine reference | T1-T4 | Repository-owned future harness, Python `3.9.6` standard library | Python runtime already present; no third-party package | Reference can expose architecture boundaries but cannot count as the mature candidate required for T-level pass | source bytes will be tracked in its later unit | reference only |
| Local HTTP/SSE provider and subprocess/stdio provider pair | T5 | Future standard-library implementations with materially different transport and lifecycle models | Repository-owned future harness | Both members must independently satisfy the same harness-local seam; changing only endpoint/model/config is rejected | source bytes will be tracked in F4 | pair definition only |
| Apple container | T6 | Official latest release observed as `1.2.2`; installed CLI is `1.1.0` build `5973b9c` | [official releases](https://github.com/apple/container/releases), [Apache-2.0 source](https://github.com/apple/container) | `1.2.0` contains multiple security fixes. Installed `1.1.0` is below that floor and must not execute T6. Upgrading the global installation is outside F1 and requires a separately reviewed, authorized path | installed binary `sha256:1286e238b3184142dabfc5f1f9092a1d09371ddc9d05f5bf80ebafbf361fe43f`; usable artifact `pending` | installed artifact excluded from execution |
| BoxLite | T6 | Exact current release unresolved in F1; local executable/package absent | [Apache-2.0 official source](https://github.com/boxlite-ai/boxlite), [security advisories](https://github.com/boxlite-ai/boxlite/security/advisories) | Versions below `0.9.0` are affected by critical read-only mount bypass; other timeout/network issues require current-version review. No artifact may run until exact current version, advisories and Digest are closed | `pending` | unresolved, not admitted |
| OpenTelemetry Collector | T7 | Latest official release observed as `v0.159.0`; local collector absent | [official releases](https://github.com/open-telemetry/opentelemetry-collector-releases/releases), [Apache-2.0 source](https://github.com/open-telemetry/opentelemetry-collector) | Release publishes checksums, SBOMs and signed artifacts; exact Darwin arm64 or container artifact and signature policy must be locked before F6. Collector IDs/config never become Veronica facts | `pending` | researched, not admitted |
| Standard-library in-memory telemetry sink | T7 | Repository-owned future reference sink | Python runtime already present; no third-party package | Can prove exporter failure isolation and non-authority only; cannot select a backend or alone satisfy the open-standard comparison | source bytes will be tracked in F6 | reference only |

## Host observation

- macOS `26.6.2` build `25G83`, Darwin `25.6.0`, Apple Silicon `arm64`.
- 8 logical CPUs, 16 GiB physical RAM, APFS, approximately 343.7 GB free at F1 observation.
- Python `3.9.6` is present.
- `docker`, `podman`, `colima`, `psql`, `postgres`, `temporal`, `otelcol`, and
  `otelcol-contrib` are absent.
- Apple `container` is present at `/usr/local/bin/container`, version `1.1.0`; the path is an
  environment observation, not a report identity or trusted input.

The environment probe recomputes these facts without reading credential values. Drift is expected;
later units must re-probe and freeze their own execution baseline rather than treating this section as
a live system inventory.

## Candidate-family rule

The F1-frozen family identifiers are:

| T item | Exact required family identifiers |
|---|---|
| T1 | `postgresql`, `python-state-machine-reference` |
| T2 | `temporal-server`, `python-state-machine-reference` |
| T3 | `temporal-server`, `python-state-machine-reference` |
| T4 | `postgresql`, `python-state-machine-reference` |
| T5 | `http-sse-provider`, `subprocess-stdio-provider` |
| T6 | `apple-container`, `boxlite` |
| T7 | `otel-collector`, `in-memory-telemetry-reference` |

The runner owns this exact mapping; a result producer cannot substitute a smaller or caller-chosen
family set. A later family change is input drift and requires updating and re-reviewing this baseline
before any affected result is reduced.

The F1-frozen pass eligibility rule is exact: T1 and T4 require a passing `postgresql` candidate; T2
and T3 require a passing `temporal-server` candidate; T5 requires both `http-sse-provider` and
`subprocess-stdio-provider` to pass independently; T6 requires a passing `apple-container` or
`boxlite` candidate; and T7 requires a passing `otel-collector` candidate. Reference-only families
can satisfy a mandatory comparison and remain visible in results, but can never supply the mature
candidate pass condition.

F2-F6 must execute the applicable exact F1-frozen families and candidates declared by their reviewed
dispatch before the first run. A candidate exclusion is kept
as a result of that candidate and never directly routes to Blueprint revision. A T-level failure is
available only when every family frozen for that T item and its custom/reference boundary reproduce
the same accepted BP04 failure and an independent reviewer confirms the architecture route. Otherwise
the T item is unknown unless an eligible mature candidate meets the exact pass rule.
