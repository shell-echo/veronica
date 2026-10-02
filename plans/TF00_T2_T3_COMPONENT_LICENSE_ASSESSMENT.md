# TF00 T2/T3 component, license and supply-chain assessment

## Status and scope

`accepted / qualified-for-bounded-runtime-planning-only`. The owner authorized autonomous completion of
remaining work. This assessment is inside the existing toolchain qualification gate; the other
gate is actual T2/T3 experiments. Neither execution gate is complete. Source/license assessment is accepted for planning only; execution qualification remains incomplete.

Inventory, fixed source research and all returned advisory detail records now exist. The corrected final assessment passed independent review 0/0/0. The next action is the
[indexed bounded runtime implementation](TF00_T2_T3_BOUNDED_RUNTIME_IMPLEMENTATION.md). No runtime is authorized by this plan.

## Applicable inputs

Root AGENTS, STATUS and plans index; [PAX/parser static plan](TF00_T2_T3_PAX_PARSER_CORRECTION.md).
The following immutable results supply exact artifact, provenance, manifest and native facts:

- supplement_v9/RESULT.md: SHA-256 f88157b856e2bfab013f16fff9e945790480f3d2b7be88331a3b5c7650578945.
- recovery_v1/RESULT.md: 707db05871f3d96bb60f3efb2a367ada484ffe1199a876ce6d990db31a4f50c7.
- supplement_v3/DECODER_RESULT.md: 845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d.

All paths above are under feasibility/tf00/t2_t3_prebuilt_. The v9 static result was independently
reviewed 0/0/0. Blueprint r24, TF00 v2 and runtime_v2 LOCKS remain unchanged. External package
versions, source identities and scanner findings never become Veronica domain authority.

## Ownership and non-goals

One writer owns this plan, STATUS, plans/README and these files under
`feasibility/tf00/t2_t3_qualification_assessment_v1/`:
INVENTORY.json, SOURCES.json, ADVISORIES.json, FOLLOWUP.json, LICENSE_PAGES.json, ASSESSMENT.md,
SDK_SBOM.json, SDK_CARGO.lock, query_advisories.py and tests/test_queries.py.
Temporary directories are only `.t2t3-qualification-v1-*` below feasibility/tf00. Atomic ledger
.tmp files are adjacent to owned ledgers and removed on handled completion. Preserve main checkout,
`.f4-research-capture-parent/` and all unrelated work.

No package install/import, artifact GET beyond the consumed SDK recovery, build, downloaded code
execution, credential, listener, service, workflow, push/PR/deployment, Blueprint/Contract/Application
write, T2/T3 disposition or production-readiness claim. New unaccepted helper/assessment revisions
may be corrected in this namespace; raw received results and earlier reviewed inputs remain exact.

## Inventory and source method

INVENTORY contains 647 component records: 219 Go modules, Go stdlib, 369 Cargo packages,
6 direct/bundled Python distributions, 18 pip vendored packages, 13 Python native and 21 system
entries. The SBOM root's nested target is retained under its parent. All Cargo/SBOM entries are
included conservatively: no assumption that the 26 Cargo-only packages are all build-only.
Keep source kind, purl, checksums, replacements, scopes, license declarations and unknown mappings.
Registry queries use exact Go/crates.io/PyPI versions, including Go pseudo-versions; non-registry
packages use the exact SDK/core/CLI source commits. Six SDK-core local components share one commit
query while retaining every component association. Do not substitute a similarly named registry
release. The 613 mapped components yield 608 unique queries; 34 native/system entries remain unmapped.

Publisher declarations identify candidate source/build versions, not byte-level reproducibility.
Compare bundled texts, component source, native closure, security notices, upgrade/exit and bounded
experiment exposure. Empty advisory responses never prove safety. Missing identity/license/source
or security coverage stays explicit. A positive final decision can only be
qualified-for-bounded-runtime-planning, never installation authority or T2/T3 success.

## Completed research and raw inputs

The corrected scope, SDK helper, source helper, inventory/advisory helper and full-detail follow-up
dispatch each passed independent exact review 0/0/0 before execution. Relevant tests passed at each
revision. Current validations supersede earlier narrower test counts.

1. The unique SDK recovery read one PyPI metadata response (119,261 bytes) and the exact
   temporalio 1.33.0 macOS arm64 wheel (13,572,589 bytes; SHA-256
   a46970c35acf77dfe142ee2aa3504462a3ff7aa12abdada57e7e8e2488930cbc). Whole-file verification
   preceded selecting Cargo.lock (91,996 bytes; 77bb651c9f5c6f45479072051d43409487963382801e784e7771f3f1c3a4a78e)
   and SBOM (437,818 bytes; 3c232cac101a4dcfbd5246aa41c99f7d779b4e404701fb4bda6ca0a98704330b).
   No arbitrary paths were extracted or code executed. Scratch was removed. Raw SBOM has no final
   LF and is preserved without normalization. SDK facts passed independent review 0/0/0.
2. Four fixed publisher source GETs used 33,731 bytes. SOURCES.json retains exact URLs, times,
   text, size and SHA. pip vendor.txt's 317 bytes/SHA match the installed manifest exactly.
   The SDK gitlink associates sdk-core with 85b71d7ecd4f2bf677fa1cee17f3fbc1ab10f1b9.
   Source facts and inventory passed independent review 0/0/0.
3. The unique OSV batch returned 608 ordered results in 3,330 bytes: 9 matching component queries,
   17 unique advisory IDs, no pagination. The original 13-detail bound caused a correct stop
   before any detail GET. ADVISORIES.json remains immutable at SHA-256
   ba3672a678fd51bc15f8fc06007a761e78fd0a3bc4704f88b52d216b4b7e5100. Batch facts passed review 0/0/0.
4. An explicit reviewed revision increased advisory request cap from 16 to 20, preserving the
   16 MiB response cap. The one follow-up fetched all 17 records (83,953 bytes), two fixed SDK
   source texts (13,647 bytes), and a 604-version deps.dev license batch (98,097 bytes).
   Cargo.toml matched the wheel member's exact 3,363 bytes/SHA. Full advisory aliases form
   10 groups, subject to final exposure review. FOLLOWUP.json is immutable at SHA-256
   bdd737ebd34cf033be7b03ce7498bc52d0b8815310cee371c1cd3fe180a642e2.
   The license response has 100 versions, one empty license and a 27-character nextPageToken.
   The helper obeyed no-pagination and recorded the 504 missing records; no page request ran.

INVENTORY SHA-256 is cde7af66d444ba6cd049945f58435c439f22be353012f1363d01aa14a4984694.
Its 608-query OSV payload is 50,319 bytes, SHA-256
7c0aa3b1b131449205d85400ce6558226f1f0fda1ac535c3569ba97133cf643f.
The license payload is 48,644 bytes, SHA-256
78f585e955b167685caf055076e62bda9225f5febe08aef499f7013e3b2e15a7: 218 GO + 362 CARGO + 24 PYPI.
It excludes Go stdlib and the three commit queries. No new artifact acquisition was needed.

## Consumed finite license pagination dispatch

The reviewed invocation used exactly six additional POSTs to
https://api.deps.dev/v3alpha/versionbatch with the same 604 requests and each preceding response's
pageToken. Source request cap was explicitly raised from 12 to 14; the 8 MiB response cap stayed
unchanged. Each request was limited to 256 KiB, each response to 1 MiB and 15s. No redirect, proxy,
credential, retry, new package query or artifact was permitted. The exclusive LICENSE_PAGES.json
ledger records tokens/request digests before I/O and all raw responses; identity association is
by exact returned request, not order. All 604 identities arrived with no remaining token.
The execution is consumed and no longer dispatchable; the existing ledger prevents reentry.

OSV allowance is exhausted at 20 requests / 87,287 bytes. Source allowance is exhausted at
14 requests / 767,046 bytes. Artifact lifetime remains 477,819,343 under 491,100,884; no new
artifact is authorized. No further metered request or automatic resume is available.

Official API: https://docs.deps.dev/api/v3alpha/ (GetVersionBatch). Cargo/PyPI metadata and Go
licensecheck classifications are attributed to Open Source Insights / deps.dev (CC-BY 4.0).
They are scanner observations, not a legal guarantee or platform fact. Browser research is
separate public-source reading with no invented byte accounting. No source was executed.

## Validation and acceptance

Before pagination, exact independent review covered the full follow-up facts, scope revision and
helper. Forty synthetic tests pass, covering receipt drift, request claims/order, bounds, no resume,
malformed/partial/oversize responses, wrong IDs/counts, deadline/signals, exact unordered license
association, cross-page duplicates, repeated/malformed cursor, page exhaustion and full 604 coverage.
Default offline verification, input/payload SHA, actual paths, UTF-8/LF (raw SBOM exempt), cleanup
and git diff --check pass. Independent exact review of follow-up facts, scope and helper is
0 blocker / 0 major / 0 minor. The unique bounded --license-pages invocation has been consumed and is no longer dispatchable;
Qualification and runtime remain unauthorized by this review.

After pagination: review license coverage/obligations, all 10 advisory groups and native/source/host
limitations. Only an independent review of the exact final assessment can close qualification.
Runtime still needs its own indexed plan and enforceable exposure/resource/cleanup controls.

## Stop conditions

Input drift, unresolved identity/license/source/security concern at bounded-experiment scope,
exceeded budgets, unsafe URL/token, transport failure, unclosed review, raw evidence corruption or
cleanup residual stops the affected phase/conclusion. Keep not-qualified and retain facts. Never
retry or silently expand scope. SIGKILL/host death cannot run Python cleanup; inspect any residual
before further work. A prior terminal receipt is not an invitation to rerun its mode.

## Rollback

Use a new explicit revision, never rewrite shared history or prior raw results. Remove only proven
task-owned temporary files. No target runtime state exists to roll back.

## Deviation

The initial plan omitted explicit SDK Rust/SBOM scope; corrected scope was reviewed before SDK
recovery. Batch OSV replaced impractical individual package queries. Actual 17 IDs required an
explicit all-record detail revision. Actual 100-record license pagination now requires the finite
six-page revision above. These are evidence-driven changes within qualification, not extra macro
architecture stages, and do not waive unknowns or invent successful experiments.

## Remaining risk

Publisher provenance and scanner databases are incomplete and not reproducible-build proof.
Known advisories, Cargo-only/embedded native/UI coverage, component license attribution and exact
host baseline must be assessed before bounded runtime. Python 3.12.15 security fixes postdate the
locked 3.12.14 and require exposure/upgrade consideration. Full project architecture, T2/T3
experiments and BP05 eligibility remain unfinished; inventory completion does not change that.

## Completed license pagination

The unique six-page invocation completed: 502,310 response bytes, 604/604 unique requested versions,
no remaining token, state received-with-gaps. LICENSE_PAGES.json SHA-256 is
fe6e53247751b7437a44893cd6a7bb7b5ea7366293dcfd60fad3ce006f4ad12b. All raw body SHA/lengths match.
Source lifetime totals are 14 requests / 767,046 bytes; the request allowance is consumed.
There is no automatic resume or further acquisition. Five raw scanner issues are retained. ASSESSMENT now resolves each with exact source/notice or
version-normalization evidence, including the license-only upstream successor for identical nexus
code. Complete raw records remain unchanged. Toolchain remains not-qualified pending final review.

## Final assessment candidate

Public source research and bundled texts resolve all five license scanner issues, cover the 26
Cargo-only registry licenses, distinguish embedded native terms and establish source-level
ringbuf configuration paths. ASSESSMENT records publisher/provenance limitations, exact local
macOS 26.6.2/25G83 baseline and six mandatory execution acceptance requirements. Proposed positive
disposition is only qualified-for-bounded-runtime-planning: no target install/import or invocation
is authorized. UI bundle inventory, native advisory completeness and host patch exposure are
explicit limitations; any material concern not containable by the implementation remains blocking.
Final independent review must assess this scope distinction, not approve an unimplemented mitigation.
Raw license pagination review was 0/0/1; its sole minor (obsolete dispatchable wording) is corrected
in this candidate, with consumed/no-longer-dispatchable status. No new helper request occurred.

Final assessment review returned 0 blocker / 2 major / 1 minor. The correction uses the locked
SDK's nested TelemetryConfig API and prevents default Runtime creation/bypass; it narrows the
native-loading restriction to reject arbitrary paths while permitting the exact checked closure.
The license summary now distinguishes 599 scanner-metadata interpretations from five source/text
exceptions. The Nexus tag is confirmed as the sole parent of the license-only addition. Corrected
assessment review returned 0/0/0. The assessment is accepted for bounded runtime planning only;
raw results remain unchanged and no execution clearance is conferred.
