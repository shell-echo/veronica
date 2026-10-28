# T2/T3 toolchain qualification assessment

Current decision: **qualified-for-bounded-runtime-planning only**, independently reviewed 0/0/0.
Execution qualification remains incomplete; no installation/import/runtime clearance is implied.
No execution clearance is proposed: the next implementation must prove every control below.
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
proof that those packages are build-only. Target membership is not proven, so all 26 are retained. Their exact registry-version license
metadata is now present in LICENSE_PAGES; target exclusion is not used as a licensing shortcut.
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
verbatim. They are supplemented by exact-version deps.dev results for all 362 registry entries, including
the 26 Cargo-only entries, and the source research below. No blanket permissive-license, complete
embedded-source SBOM or redistribution conclusion is made.

Python static dependency license paths and captured text are available. SQLite's captured text
states public-domain dedication; the aggregate PYTHON.json Zlib label also includes linked zlib
and must not be assigned to SQLite itself. The source lists OpenSSL 3.5.8, while PYTHON.json retains
both OpenSSL license variants; build-source selection still needs association to the actual bytes.
Itcl/Thread license sources are now identified below; exact build association remains limited
to publisher declarations and observed installed versions. Native advisories need the explicit
exposure restrictions below; they were not covered by the registry batch.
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

## Next action and decision boundary

The inventory, all returned advisory records, and complete license response set passed independent
final assessment review 0/0/0. The five scanner issues have source-based resolutions below.
The only successor is an indexed implementation plan that proves the specified local
exposure, host/resource, acquisition, notice-preservation and cleanup controls before execution.
All target packages are still absent; the existing runtime_v2 runner is a blocking placeholder.

These are tasks inside the original two delivery gates: toolchain qualification and actual T2/T3
experiments. Neither actual execution qualification nor T2/T3 results are complete. No Blueprint,
Contract, Application, hypothesis disposition or BP05 state changes here. If the independent reviewer
finds a remaining concern material even to bounded planning, retain not-qualified and fix the
specific gap rather than treating this proposed decision as accepted.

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


## Full-record triage and required controls

The following assessment passed independent review 0/0/0 for bounded planning only. Fix versions come from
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
remain in inventory and license checks. The seed page had 100 versions; completed pagination now covers every requested version. Raw
original records are immutable, including their historical unresolved classifications.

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

## Resolution of all five license scanner issues

This is a technical source/notice review for unmodified local experiments. It is not a legal opinion
or a grant of redistribution rights beyond the respective texts. Keep original notices with every
future local copy and retain this source attribution. Do not rewrite the raw scanner result.

| Scanner issue | Verified evidence and disposition |
| --- | --- |
| cactus statsd empty license | Exact pseudo-version source resolves to cb0885a1018c53bc05535cfbbd1fb858430b9f8c; its [LICENSE.md](https://raw.githubusercontent.com/cactus/go-statsd-client/cb0885a1018c53bc05535cfbbd1fb858430b9f8c/LICENSE.md) grants MIT terms. Preserve Eli Janssen's notice. Closed for this assessment. |
| nexus annotations v0.1.0 empty license | The tag lacks a license. Upstream subsequently [added MIT](https://github.com/nexus-rpc/nexus-proto-annotations/commit/835bd8d49cb45c8efa22614164b90335f7e56918); the [comparison from v0.1.0](https://github.com/nexus-rpc/nexus-proto-annotations/compare/v0.1.0...835bd8d49cb45c8efa22614164b90335f7e56918) has exactly one changed file, LICENSE, 21 additions and zero deletions. The [v0.1.0 tip](https://github.com/nexus-rpc/nexus-proto-annotations/commits/v0.1.0/) is e558d6edaf84e280dddfc87b5b8ce1662f66ac8b, the license addition's sole parent; this establishes that the comparison covers the released tree, with unchanged source code. Apply and retain this [published grant](https://raw.githubusercontent.com/nexus-rpc/nexus-proto-annotations/835bd8d49cb45c8efa22614164b90335f7e56918/LICENSE) for the identical code; do not claim the old tag contained it. |
| resolvelib non-standard SPDX | Exact bundled 751-byte text in recovery scan/0/licenses is ISC, SHA f388fd38cad13112c1dc0f669bbe80e7f84541edbafb72f3030d2ca7642c3c9d. It matches the [ISC permission/notice structure](https://spdx.org/licenses/ISC.html). The scanner's original text also says ISC License. Closed with bundled-text evidence. |
| idna 3.18 to 3.18.0 | The response itself retains exact upstream release 3.18 in both identifiers and publisher links. [Python version comparison](https://packaging.python.org/en/latest/specifications/version-specifiers/#version-matching) pads release segments with zeroes. Bundled BSD-3-Clause text SHA 1a9a4f0e3d479a27240ddd59a9137a66ab4a0f9dfdc8ca6188cc0bfd85187f04 independently confirms the notice. This is normalization, not an artifact substitution. |
| packaging 26.2 to 26.2.0 | Same documented zero-padding plus exact upstream identifiers. Bundled LICENSE SHA cad1ef5bd340d73e074ba614d26f7deaca5c7940c3d8c34852e65c4909686c48 expressly permits either Apache or BSD; both full notices are captured. Closed without changing the locked version. |

All 604 registry responses now have a recorded licensing interpretation: 599 use attributed
exact-version scanner metadata; the five exceptions additionally use source or bundled-text evidence.
This does not transform scanner data into legal authority. In particular, multiple Go license arrays are not OR expressions.
Keep all notices rather than selecting just the least restrictive-looking string.

The three MPL-2.0 entries are go-sql-driver/mysql, certifi and option-ext. The [MPL FAQ](https://www.mozilla.org/en-US/MPL/2.0/FAQ/)
distinguishes private use from distribution obligations; this assessment permits only internal
experiments with unmodified publisher artifacts and preserves license/source references. Any external
distribution needs its own review. Explicit OR expressions permit a stated choice (MIT for r-efi's
Apache/LGPL/MIT alternatives); AND expressions retain all terms, including ring and AWS-LC native
notices. No FIPS capability is claimed and no AWS-LC entry is discarded.

## Native and embedded-source assessment

Source research below was public, read-only browser research on 2026-10-03. It is separate from
metered helper requests. No source was installed or executed; external revisions are dependency
source identities, not Veronica repository provenance.

- Go stdlib uses the [Go BSD license](https://go.dev/LICENSE); actual compiler identity is 1.26.8,
  already included in the advisory queries. Actual CLI build info says CGO_ENABLED=0.
  [modernc sqlite v1.51.0](https://gitlab.com/cznic/sqlite/-/raw/v1.51.0/doc.go) declares a CGo-free
  SQLite 3.53.1 port for darwin/arm64; its [go.mod](https://gitlab.com/cznic/sqlite/-/raw/v1.51.0/go.mod)
  requires libc v1.72.3, exactly matching the binary. This resolves the source-version question;
  it does not prove every SQLite issue is indexed by OSV. Only fresh task-owned databases and
  fixed parameterized fixture operations are eligible; no external DB, SQL, extension or backup load.
- SDK zstd-sys 2.0.16+zstd.1.5.7 identifies upstream 1.5.7. Its [BSD notice](https://raw.githubusercontent.com/facebook/zstd/v1.5.7/LICENSE)
  supplements the Rust wrapper's MIT/Apache terms. libbz2-rs-sys 0.2.5 is separately inventoried
  with bzip2-1.0.6 license metadata, rather than assuming the bzip2 wrapper's license covers it.
  ring's AND expression and AWS-LC's full conjunctive expressions remain intact. Source declarations
  and published artifacts are trusted within this limited assessment; no reproducible-build claim.
- The Python inventory retains the publisher-declared CPython/bzip2/libffi/mpdecimal/OpenSSL/xz/SQLite/
  uuid/expat/Tcl/Tk versions and exact bundled notices. SQLite public-domain text is distinguished
  from linked system zlib; OpenSSL 3.5.8 uses the Apache-2.0 source/notice association.
  [Itcl 4.3.8](https://raw.githubusercontent.com/tcltk/itcl/itcl-4-3-8/license.terms) and
  [Thread 3.0.6](https://raw.githubusercontent.com/tcltk/thread/thread-3-0-6/license.terms) provide
  component-specific grants and notice obligations. Itcl's rewritten and original portions have
  distinct language; do not flatten the whole component to public domain. Their source tags match
  observed filenames, not a reproduced binary build. Tcl/Tk/Itcl/Thread are excluded from execution.
- UI server v2.54.1 is a [mirror of the upstream UI server directory](https://raw.githubusercontent.com/temporalio/ui-server/v2.54.1/README.md)
  with an [MIT main license](https://raw.githubusercontent.com/temporalio/ui-server/v2.54.1/LICENSE).
  The embedded browser bundle's full npm identity/license/security inventory is not established.
  This remains an explicit limitation: no UI enablement, serving, browser load, extraction for
  reuse, or redistribution is eligible. A future UI use must first inventory its exact bundle.
- The 21 host framework/dylib records are OS-provided, not downloaded libraries. Local observation
  is macOS 26.6.2 build 25G83 on arm64. No individual dylib version was inferred and no Linux
  version was substituted. Host OS license and patch maintenance remain separate from package
  metadata. This observation applies only to this machine, not a future handoff computer.

## Ringbuf reachability evidence

Cargo has only one direct dependent of ringbuf: temporalio-common. Its fixed
[Cargo.toml](https://raw.githubusercontent.com/temporalio/sdk-rust/85b71d7ecd4f2bf677fa1cee17f3fbc1ab10f1b9/crates/common/Cargo.toml)
ties the optional dependency to core-telemetry-bridge.
[log_export.rs](https://raw.githubusercontent.com/temporalio/sdk-rust/85b71d7ecd4f2bf677fa1cee17f3fbc1ab10f1b9/crates/common/src/telemetry/log_export.rs)
uses HeapRb for CoreLogBufferedConsumer and drains with pop_iter. In contrast, the Python SDK's
[fixed bridge runtime](https://raw.githubusercontent.com/temporalio/sdk-python/ab52fdde33ee8ed193402625bfdba25d240a762d/temporalio/bridge/src/runtime.rs)
selects CoreLogStreamConsumer/mpsc for forwarded logs, Console for direct logs, or None. It never
selects CoreLogBufferedConsumer in that configuration path. MetricsCallBuffer in the
[fixed core metrics source](https://raw.githubusercontent.com/temporalio/sdk-rust/85b71d7ecd4f2bf677fa1cee17f3fbc1ab10f1b9/crates/sdk-core/src/telemetry/metrics.rs)
uses crossbeam_channel, not ringbuf.

This is source-level reachability evidence for the observed SDK configuration paths, not a global
binary call-graph proof or a claim that ringbuf 0.5.1 is fixed. The locked SDK's
[Runtime API](https://raw.githubusercontent.com/temporalio/sdk-python/ab52fdde33ee8ed193402625bfdba25d240a762d/temporalio/runtime.py)
requires `Runtime(telemetry=TelemetryConfig(logging=None, metrics=None),
disable_environment_info=True)`. Call `Runtime.prevent_default()` before any default-runtime access;
never call `Runtime.set_default()`, which would bypass that prevention. Every Client must receive
the explicit Runtime and every Worker must use such a Client. No custom CoreLog consumer,
MetricBuffer or later telemetry mutation is eligible. Before target import/run, implementation
review must verify the argument nesting, ordering and every binding. Execution acceptance must
also include a negative check that default-runtime creation is rejected.
If it cannot establish the boundary, replace the SDK with a separately qualified fixed build.

## Mandatory execution acceptance requirements

These requirements are not implemented by this assessment and cannot be satisfied by its review.
The final positive proposal is only readiness to author/review their implementation.

1. Separate acquisition from execution: whole-artifact hashes, safe extraction, exact selected
   file manifests, retained notices, no pip resolution/build/import during acquisition, no global
   cache or interpreter mutation. The existing helper allowances are consumed and cannot fund a
   new download; any acquisition needs explicit fresh bounded planning and review.
2. Only synthetic, bounded fixtures and a fresh task-owned DB; no personal/project documents,
   secrets, ambient config, proxies, plugin search path, dynamic provider, TLS, remote exporter,
   external address, UI or HTTP gateway. Use explicit loopback gRPC; non-loopback networking and
   user-directory access must be denied at the process boundary and tested. Local port binding
   alone is not isolation from other local processes. No external callbacks or Nexus services.
3. Disable SDK telemetry as above. Keep pip and its vendored msgpack/urllib3 outside execution.
   Do not invoke source builds, OpenPGP, arbitrary archive/XML parsing or Tcl/Tk. Prohibit arbitrary
   or user-controlled dlopen/ctypes/plugin loading and import/dynamic-loader search-path drift.
   Permit only the precisely locked and statically inspected native closure, including the SDK
   temporal_sdk_bridge.abi3.so, required Python/protobuf modules and their checked OS dependencies.
   Verify paths, digests and dependencies before use; negative checks must reject altered modules,
   unlisted native paths and injected loader/search settings. Use fixed JSON/protobuf fixture
   shapes; enforce payload/count/time/resource limits.
   Every fixture's actual required imports and APIs must be checked; merely listing prohibitions
   is not proof. These are local experimental restrictions, not Veronica domain semantics.
4. Python [3.12.15 security fixes](https://www.python.org/downloads/release/python-31215/) postdate
   locked 3.12.14. They include SSL, archives, credential handling and expat. Either verify the
   no-TLS/no-remote-auth/no-external-archive-or-XML boundary against actual runner code or select
   and qualify a newer publisher artifact; do not silently relabel the locked interpreter.
5. [Apple's 26.7 security notice](https://support.apple.com/en-us/149042) includes sandbox escape
   and privilege issues beyond the observed host 26.6.2. Do not describe its sandbox as a proven
   security boundary against malicious native code. Before execution, review actual exposed
   mechanisms against the host baseline or use a patched eligible host. No OS upgrade or host
   setting change is part of this repository plan. A different computer needs a new host check.
6. Preserve the existing aggregate runtime/resource/listener budget, process ownership, bounded
   logs, timeout/termination and cleanup proof in the next plan. Failed preflight, unexpected
   imports/listeners, missing controls, input drift or unclosed review prevents target execution.
   A negative test must demonstrate rejection, not just inspect configuration strings.

All published records were consulted on 2026-10-03. Known findings remain in evidence even when
a source-level exclusion is proposed. Empty advisory matches and constrained experiments never
prove general security, deployment readiness or compatibility.
