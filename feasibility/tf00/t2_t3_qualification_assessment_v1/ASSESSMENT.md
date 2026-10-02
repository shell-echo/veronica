# T2/T3 toolchain qualification assessment

Current decision: **not-qualified / batch findings require follow-up review**.
This is a local feasibility-toolchain assessment, not Blueprint acceptance, Contract conformance,
Application readiness or a T2/T3 experiment result. T2/T3 remain unknown.

## Evidence and covered identities

The reviewed [v9 static result](../t2_t3_prebuilt_supplement_v9/RESULT.md) establishes full Python
PAX path handling, exact publisher install projection, CLI/protobuf projection and native load
inspection. The reviewed [recovery result](../t2_t3_prebuilt_recovery_v1/RESULT.md) supplies the
seven exact target distributions, direct metadata, manifests and SDK provenance.

[SDK_CARGO.lock](SDK_CARGO.lock) and [SDK_SBOM.json](SDK_SBOM.json) were selected from the exact
reviewed SDK wheel only after whole-file SHA verification. Their raw member bytes remain unchanged.
[SOURCES.json](SOURCES.json) preserves measured source requests and raw publisher text. The source
phase adds 33,731 bytes over four requests; including SDK metadata, this plan used five source GETs
and 152,992 bytes. The single wheel used 13,572,589 bytes, bringing lifetime artifact transfer to
477,819,343, below the unchanged 491,100,884 cap. All temporary wheel/scratch files were removed.

[INVENTORY.json](INVENTORY.json) has 647 component records, with the SBOM root's nested binary target
retained under its parent. Sources, checksums, scopes, local replacements and unresolved mappings
are retained; no Cargo entry is discarded because the SBOM omits it.

| Group | Identities | Association |
| --- | ---: | --- |
| Go modules | 219 | Actual CLI build info, including main and local cliext replacement |
| Go standard library | 1 | Compiler build-info version 1.26.8 |
| Cargo packages | 369 | 362 registry packages and 7 local workspace packages |
| Python distributions | 6 | Five direct target packages and bundled pip |
| pip vendored packages | 18 | Publisher vendor.txt matches installed manifest size/SHA exactly |
| Python native components | 13 | PYTHON.json/native paths plus publisher build declarations |
| macOS system dependencies | 21 | Native load paths; host versions are not inferred from build source |

The SBOM's 342 top-level components and root all occur in Cargo. The 26 Cargo-only identities
include aws-lc-rs, aws-lc-sys and aws-lc-fips-sys; this difference is not proof of compromise or
proof that those packages are build-only. Source membership and license association remain open.
The SDK core gitlink maps to source revision 85b71d7ecd4f2bf677fa1cee17f3fbc1ab10f1b9; the SDK
release provenance maps to ab52fdde33ee8ed193402625bfdba25d240a762d. These are external source
identities, not repository task commit history or byte-level reproducibility proof.

## License and native assessment

The direct target metadata identifies Temporal SDK/nexus-rpc/pip as MIT, protobuf as BSD-3-Clause,
types-protobuf as Apache-2.0 and typing_extensions as PSF-2.0. Actual bundled license texts are
retained in the reviewed results; preserve required notices in any future installation or copy.
The CLI main MIT license does not establish every embedded Go dependency's license.

The SDK SBOM declares licenses for its listed components, including alternative-license choices,
conjunctive expressions and embedded local-component license text. Those declarations are retained
verbatim. They do not cover all 26 Cargo-only entries, all transitive vendored native code or the
compiler standard library. No blanket permissive-license or redistribution conclusion is made.

Python static dependency license paths and captured text are available. SQLite's captured text
states public-domain dedication; the aggregate PYTHON.json Zlib label also includes linked zlib
and must not be assigned to SQLite itself. The source lists OpenSSL 3.5.8, while PYTHON.json retains
both OpenSSL license variants; build-source selection still needs association to the actual bytes.
Tcl/Itcl/Thread source/license attribution and native advisory coverage remain explicit questions.
System libz/libedit/ncurses versions must come from the host baseline, not Linux publisher inputs.

## Advisory scope

The inventory produces 608 unique queries, exactly 50,319 canonical JSON request bytes. Registry
queries retain real versions, including Go pseudo-versions. Local packages use their exact source
commits; a crates.io version with a similar name is not substituted. All component-to-query
associations are saved. The 34 native/system records without a verified OSV mapping remain open.

The reviewed single batch completed with 608 ordered results and 3,330 response bytes. Nine
component queries returned 17 distinct IDs; there was no pagination. [ADVISORIES.json](ADVISORIES.json)
preserves all raw bytes, query/component associations and the terminal-incomplete outcome. The
original 13-detail bound prevented any detail GET, so no severity, exploitability, fixed-version
or alias conclusion has been made from IDs alone.

| Affected query group | Component records | Returned IDs |
| --- | ---: | --- |
| Go OpenTelemetry packages | 3 | GHSA-8wmf-6v46-5gfg, GO-2026-6505 |
| golang.org/x/crypto | 1 | GO-2026-5932 |
| pip vendored msgpack | 1 | GHSA-6v7p-g79w-8964, PYSEC-2026-3625 |
| pip vendored setuptools/pkg_resources | 1 | GHSA-5rjg-fvgr-3xxf, GHSA-h35f-9h28-mq5c, PYSEC-2025-49, PYSEC-2026-3447 |
| pip vendored urllib3 | 1 | GHSA-8988-9cw3-xx77, GHSA-gh4c-6fx4-qh6g, GHSA-vxq7-64xx-v4gw, PYSEC-2026-4175, PYSEC-2026-4176, PYSEC-2026-4177 |
| SDK ringbuf | 1 | RUSTSEC-2026-0293 |
| SDK rustls | 1 | RUSTSEC-2026-0285 |

The plan explicitly proposes 17 detail GETs for all returned IDs, changing the lifetime request
cap from 16 to 20 while preserving the 16 MiB response cap (3,334 bytes already consumed).
No batch retry or automatic detail execution is allowed. The new helper, plan revision and batch
facts require exact independent review. Empty results for the other queries do not prove safety
or cover native/system components. Full records, if retrieved, will be preserved in FOLLOWUP.json.

## Open items and next action

1. Retrieve all 17 advisory records under the revised reviewed bound, group proven aliases and
   assess actual experiment exposure; do not claim native/system coverage from the batch.
2. Resolve Cargo-only membership/licenses and embedded C/UI coverage, and obtain an appropriate
   source for Go dependency license information. Existing main-package licenses are insufficient.
3. Close Python native source/security associations and the host baseline needed for a bounded
   runtime experiment, then independently review the qualification decision.

These are tasks inside the existing toolchain gate. The two delivery gates remain toolchain
qualification and actual T2/T3 experiments; neither is complete. Do not start runtime while this
assessment is not-qualified. No Blueprint, Contract, Application, T2/T3 disposition or BP05 state
is changed by writing an inventory.

## Upgrade and exit

All candidates remain replaceable feasibility dependencies. Any upgrade requires an explicit new
version/source lock and relevant checks before execution. Remove only the task-owned environment
and generated data on exit; no global interpreter/package manager settings are changed. Framework
private objects and publisher SBOM claims never become Veronica contract facts. No software has
been installed, no target code imported, and no service/listener/workflow has been started here.


## Additional official-source research

Read-only browser research on 2026-10-03, separate from metered helper requests:

- [SDK bridge Cargo.toml](https://raw.githubusercontent.com/temporalio/sdk-python/ab52fdde33ee8ed193402625bfdba25d240a762d/temporalio/bridge/Cargo.toml)
  selects tls-ring by default and makes aws-lc-rs optional for FIPS. This explains a candidate
  reason for some Cargo/SBOM differences; it does not delete the 26 conservative inventory entries.
- [Python 3.12.15 release](https://www.python.org/downloads/release/python-31215/), published
  2026-09-30, reports additional SSL, archive, credential-manager and parser fixes after the locked
  3.12.14. Assess their relevance before any bounded experiment; no version was changed here.
- [Open Source Insights API](https://docs.deps.dev/api/v3alpha/) offers batched exact-version
  license metadata. Use it as attributed scanner/publisher-metadata evidence, retain ambiguous
  results, and independently assess applicable obligations. It is not a legal guarantee.
