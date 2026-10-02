# T2/T3 toolchain qualification assessment

Current decision: **not-qualified / final license/security/source assessment in progress**.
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

The reviewed 17-detail follow-up completed with 83,953 bytes and no missing record. Explicit
alias lists collapse the 17 IDs to 10 groups; [FOLLOWUP.json](FOLLOWUP.json) preserves every full
record and original ID. Advisory lifetime usage is now 20 requests / 87,287 bytes; no more OSV
requests are authorized. Empty results elsewhere do not prove safety or cover native/system code.
The seed batch returned 100 records. Six reviewed continuation pages have now completed the
604-version set without a remaining token. LICENSE_PAGES.json preserves all raw pages; five
scanner association/license issues remain for assessment. Source totals are 14 requests /
767,046 bytes; all metered requests have been consumed.

## Open items and next action

1. Assess the five remaining license scanner issues, then review all 10 advisory groups and actual
   experiment exposure; do not claim native/system coverage from the package batch.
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


## Full-record triage draft

All findings below are still subject to independent final assessment. Fix versions come from
preserved advisory affected ranges; proposed constraints have not been implemented or tested in
any runtime. A constraint below is therefore not yet a mitigation proof.

| Advisory group | Recorded fix / limitation | Bounded experiment relevance |
| --- | --- | --- |
| GO-2026-5932 | OpenPGP subpackages unmaintained; no fixed x/crypto version listed | A module hit does not prove those subpackages are linked/reached; exclude OpenPGP operations and verify the runtime boundary |
| GHSA-8wmf-6v46-5gfg / GO-2026-6505 | OpenTelemetry 1.45.0 | Requires internal info diagnostics plus configured exporters; prohibit remote exporters, credential-bearing URLs and diagnostic configuration leakage |
| GHSA-5rjg-fvgr-3xxf / PYSEC-2025-49 | setuptools 78.1.1 | Vulnerable PackageIndex is absent from the exact pip vendored subset, which contains pkg_resources rather than setuptools/package_index.py |
| GHSA-h35f-9h28-mq5c / PYSEC-2026-3447 | setuptools 83.0.0 | Vulnerable sdist/FileList implementation is absent from that subset; no source-distribution build is proposed |
| GHSA-6v7p-g79w-8964 / PYSEC-2026-3625 | msgpack 1.2.1 | Reusing an Unpacker after error is the trigger; recorded pip copy has only Python fallback files, but no blanket non-applicability claim is made |
| GHSA-8988-9cw3-xx77 / PYSEC-2026-4175 | urllib3 2.8.0 | HTTPS proxy TLS configuration; keep pip/network proxy operations outside experiment execution |
| GHSA-gh4c-6fx4-qh6g / PYSEC-2026-4176 | urllib3 2.8.0 | Deflate/chunked-response CPU loop; do not fetch remote content with bundled pip/urllib3 |
| GHSA-vxq7-64xx-v4gw / PYSEC-2026-4177 | urllib3 2.8.0 | Unbounded chunk-size line; same no-remote-fetch boundary is necessary |
| RUSTSEC-2026-0285 | rustls 0.23.45 | TLS 1.3 record-level protocol violation; a plaintext loopback experiment would avoid TLS use, but that runtime configuration must be enforced |
| RUSTSEC-2026-0293 | ringbuf 0.5.2 | skip/clear can double-drop if element Drop panics; establish actual SDK use/reachability or use a fixed publisher build before runtime |

The setuptools subset statements were checked against the full reviewed install manifest:
there are no /setuptools/ paths; pkg_resources has three member records. The msgpack copy lists
__init__.py, exceptions.py, ext.py and fallback.py plus license text, with no native extension.
This distinguishes actual bundled contents from an ecosystem-wide package/version match.

The follow-up's exact SDK Cargo.toml agrees with the wheel and declares tls-ring default plus
optional aws-lc-rs/FIPS. This supports feature-based investigation of Cargo-only packages; all 26
remain in inventory and license checks. The first deps.dev page has 100 unique requested versions,
one empty license field (old cactus/go-statsd-client/statsd), and 504 versions still absent because
of pagination. There is no inference of 504 license violations from missing pages. Total source
usage after this follow-up is eight requests / 264,736 bytes; raw original records are immutable.

## Completed pagination facts

[LICENSE_PAGES.json](LICENSE_PAGES.json) adds 502,310 bytes across six POSTs. There are 604 unique
requested response identities across seed and pages, with no pagination token left. Exact raw
SHA-256: fe6e53247751b7437a44893cd6a7bb7b5ea7366293dcfd60fad3ce006f4ad12b.

- cactus/go-statsd-client/statsd and nexus-proto-annotations have empty scanner license fields.
- resolvelib 1.2.1 has licenseDetails text ISC License but a non-standard SPDX classification.
- idna 3.18 and packaging 26.2 return 3.18.0 and 26.2.0 respectively; both responses retain the
  exact requested release in upstreamIdentifiers and publisher artifact links.

These five records are explicit assessment questions, not five proven license violations.
The multiple-license arrays on Go records do not express OR; retain each applicable notice.
