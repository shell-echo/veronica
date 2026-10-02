# TF00 T2/T3 component, license and supply-chain assessment

## Status and scope

`in_progress / advisory-license-followup-dispatched`. The owner authorized completion of remaining work.
This is the remaining assessment within the existing toolchain qualification gate, not a new
architecture stage. It consumes completed static evidence and resolves the recorded license,
source, component-version and advisory questions. Only one exact SDK wheel reacquisition is proposed below to recover missing SBOM/lock text; no executable is loaded.

## Applicable inputs

Root AGENTS, STATUS, plans index, PAX_PARSER_CORRECTION plan and v9 RESULT:
`f88157b856e2bfab013f16fff9e945790480f3d2b7be88331a3b5c7650578945` (769,537 bytes).
Its transport/PAX/projection/native observations require independent review before consumption.
Also the existing recovery_v1 RESULT (`707db05871f3d96bb60f3efb2a367ada484ffe1199a876ce6d990db31a4f50c7`)
and supplement_v3 DECODER_RESULT (`845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d`)
for the originally locked dependency set and inspection-only decoder decision. These inputs
remain immutable; Blueprint r24, TF00 v2 and runtime_v2 LOCKS are unchanged.

## Approach and ownership

One writer owns this plan, STATUS, plans/README and the new directory
`feasibility/tf00/t2_t3_qualification_assessment_v1/`: INVENTORY.json, SOURCES.json,
ADVISORIES.json, FOLLOWUP.json, ASSESSMENT.md, SDK_SBOM.json, SDK_CARGO.lock and optional query_advisories.py/tests/test_queries.py.
Temporary files are limited to `.t2t3-qualification-v1-*` beneath feasibility/tf00 and removed after inspection.
The inventory covers all originally locked distributions, using exact Go build information,
PYTHON.json, direct Python metadata, bundled pip dependencies, Rust SDK Cargo.lock and CycloneDX SBOM.
Go modules map to OSV Go, registry Cargo packages to crates.io, Python distributions to PyPI.
Deduplicate only identical ecosystem/name/version triples; retain source kind, purl, replacements,
Cargo checksum and dependency scope separately. Include all SBOM/Cargo entries conservatively;
missing/ambiguous ecosystem/version or source association cannot silently disappear or become safe.
No module name, version or license is guessed. Publisher tag/source metadata may identify
build dependency versions, but it must be distinguished from byte-level reproducibility proof.
Compare source identities, bundled license texts, use/distribution obligations, native dependency
closure, upgrade/exit options, exact versions and known security notices for bounded local tests.
Missing evidence remains explicitly unresolved; empty advisory responses do not prove safety.

Use the public OSV batch endpoint for the exact Go module inventory and direct Python packages,
rather than repeated single-package requests. Include the compiler standard library; preserve
pseudo-versions and local replacements as distinct source-association questions. Consult current
official OSV API documentation before implementing the batch client; no unreviewed SDK install.

## Bounded research and validation

After the v9 raw result and this assessment scope are independently reviewed, read only public
official publisher/security/license sources. At most 12 exact source/metadata GETs, 1MiB each,
15s each, 8MiB total, no redirects/proxy/credentials/artifact bytes; log URL/time/bytes/SHA and
source findings. Browser research is separately identified, without inventing transfer counts.
Build and review the complete inventory first; record its exact query count before dispatch.
One OSV querybatch POST, at most 1,000 exact package/version queries, <=256KiB request / 8MiB
response / 30s; at most 13 follow-up OSV vulnerability GETs, <=1MiB each / 15s. These 14 new
advisory requests fit the prior lifetime cap of 16 (2 already consumed), with remaining total
advisory response budget 16MiB minus 4 bytes. Persist attempts before requests; no retry or
pagination outside this allowance. Stop and retain an unresolved assessment if these bounds
cannot close the inventory. No lifetime artifact byte cap is extended. Sources have their own ledger.
The fixed SDK recovery below uses 13,572,589 bytes of the remaining 26,854,130-byte headroom
under the existing 491,100,884 cap (current transfer 464,246,754), giving 477,819,343 if complete.

Validate input SHA, inventory identity/counts, request/response association and byte budgets,
URLs, UTF-8/LF, exact changed paths and git diff --check. Test any newly written request code
with synthetic transport and failure/partial-response cases before actual requests. Do not write
implementation-mirroring tests for prose. An uninvolved reviewer checks the exact final assessment
and any network helper before execution. A positive conclusion is only qualified-for-bounded-runtime-
planning; it is not installation permission or T2/T3 success. Runtime requires its own indexed plan.

## Non-goals

No old artifact modification, package install/import, artifact GET beyond the one fixed SDK recovery, build, downloaded
program execution, listener, credential, push/PR/deployment, Blueprint/Contract/Application write,
production readiness or T2/T3 disposition change. Do not turn source documentation into domain authority.

## Stop conditions

Input drift, missing component identity, license/source/native/security concern not resolved at
bounded-experiment scope, exceeded research bounds, transport failure or unclosed review stops the
affected conclusion. Preserve facts and state not-qualified; do not silently widen bounds.

## Rollback

New explicit revision, no history rewrite. New assessment records may be corrected before acceptance;
raw responses and reviewed prior inputs remain preserved. No runtime state is created.

## Deviation

The original single-package advisory allowance could not cover 219 Go modules. Batch queries use
the same remaining advisory request budget. One explicitly bounded SDK fetch recovers missing
SBOM/Cargo metadata; its executable contents are neither extracted nor run. The broader remaining
architecture work is not represented as complete by this assessment.

## Remaining risk

Release metadata is not reproducible-build proof; license and security databases can be incomplete.
Python embedded versions may be absent from inspected metadata. Some Go source replacements may
need publisher association. Any unresolved uncertainty is carried into the explicit qualification
decision, never silently accepted. T2/T3 experiments and BP05 eligibility remain unfinished.

## Initial review and inventory recovery correction

Initial scope review: 0 blocker / 1 major / 0 minor, CLA-PLAN-R1-M1 (missing explicit Rust/SBOM
query universe). The v9 raw static RESULT itself was independently reviewed without findings.
Recover the exact SDK metadata rather than guess crate versions from a different source release.
SDK association: reviewed PyPI provenance binds the wheel to temporalio/sdk-python commit
ab52fdde33ee8ed193402625bfdba25d240a762d and release-publish.yml; this is not reproducibility proof.

Allow exactly one GET of https://pypi.org/pypi/temporalio/1.33.0/json (counted among the 12 source
requests), then only if filename, URL, size, digest and not-yanked match, one artifact GET:
https://files.pythonhosted.org/packages/dd/89/91e8ed945b6e35f948e4cb01335bd8db0aa973f94d5ed86ead3c0f1fa6c2/temporalio-1.33.0-cp310-abi3-macosx_11_0_arm64.whl
Exact size 13,572,589; SHA-256 a46970c35acf77dfe142ee2aa3504462a3ff7aa12abdada57e7e8e2488930cbc.
Artifact deadline 180s, 1MiB chunks, no redirect/proxy/credential/retry; same deny-by-default
public URL policy. Persist attempt/bytes/outcome before processing. Maximum task scratch 32MiB.
Check the entire wheel size/SHA before ZIP inspection. Select exactly one of each fixed member,
reject encrypted/duplicate entries and member size drift, read at most 1MiB per member without
extracting paths, imports or child processes:

- temporalio/bridge/Cargo.lock: 91,996 bytes,
  SHA-256 77bb651c9f5c6f45479072051d43409487963382801e784e7771f3f1c3a4a78e.
- temporalio-1.33.0.dist-info/sboms/temporal-sdk-bridge.cyclonedx.json: 437,818 bytes,
  SHA-256 3c232cac101a4dcfbd5246aa41c99f7d779b4e404701fb4bda6ca0a98704330b.

These member identities come from the reviewed recovery manifest, not newly guessed paths.
Retain only these verified metadata bytes plus ledger; remove the compressed wheel on every
outcome. Verify SBOM schema/components/purls/source/license scope against Cargo package identities;
include conflicting/unknown identities in unresolved findings. No positive assessment is allowed
if the complete inventory exceeds 1,000 queries/256KiB or cannot map an included component.
Review the corrected plan before helper writing, helper/tests before SDK fetch, inventory before
advisory POST, and final assessment before any qualification conclusion. Existing raw inputs remain immutable.

## Corrected scope review

Corrected exact scope review: 0 blocker / 0 major / 0 minor; CLA-PLAN-R1-M1 closed.
Helper/data writing is allowed; actual requests require the helper review first.
The official [OSV batch API](https://google.github.io/osv.dev/post-v1-querybatch/)
returns results in request order and only vulnerability ID/modified fields; any pagination token
must remain unresolved under this plan's no-pagination allowance. Full records use separate GETs.
An existing host Python 3.13.15 provides standard-library tomllib for offline Cargo parsing
without installing another parser (host binary SHA-256
2fb4683f9ab944ee39c46ff4184c985cd00b3431610440cf60b9fb8e2d1c8528).
This host analysis utility is separate from the target Python 3.12 toolchain and does not qualify it.

## SDK metadata helper candidate

The first helper exposes only the reviewed one-shot SDK metadata recovery. It has no advisory
dispatch yet. Eleven synthetic tests passed (publisher/digest/size drift, partial transfer, duplicate
member, request persistence, deadline/interruption and SIGTERM cleanup/handler restoration).
Default offline input verification, scope/format and git diff --check passed. No actual requests,
metadata outputs, ledger or scratch exist yet. An abrupt host death/SIGKILL cannot run Python
cleanup; any such residual must be identified and removed before continuing, never auto-retried.
The exact helper candidate and one SDK recovery dispatch passed independent review: 0 blocker /
0 major / 0 minor. The 11 synthetic tests and offline checks were independently reproduced.
After confirming no candidate drift, the one fixed metadata GET and conditional wheel GET may run.
Inventory review is still required before OSV; qualification remains not-qualified.

## SDK recovery result and source completion

The reviewed one-shot recovery completed: metadata 119,261 bytes; wheel 13,572,589 bytes;
whole wheel and both selected member digests match. SOURCES.json records requests, bytes,
outcomes and cleanup; scratch is absent. Lifetime artifact bytes are now 477,819,343.
No executable was extracted or run. Cargo contains 369 packages (362 registry, 7 local).
SBOM has 342 top-level components plus the root bridge: all identities occur in Cargo, with
26 Cargo-only identities retained for assessment rather than silently omitted.

Before inventory review, extend the same helper with one-shot --sources, restricted to these
four official text/JSON URLs, within the existing source budget (SDK metadata already used 1):

- https://raw.githubusercontent.com/astral-sh/python-build-standalone/20260901/pythonbuild/downloads.py
- https://raw.githubusercontent.com/pypa/pip/26.2.1/src/pip/_vendor/vendor.txt
- https://raw.githubusercontent.com/temporalio/cli/v1.9.1/go.mod
- https://api.github.com/repos/temporalio/sdk-python/contents/temporalio/bridge/sdk-core?ref=ab52fdde33ee8ed193402625bfdba25d240a762d

Retain exact raw text, URL, timestamp, byte count and SHA in the existing SOURCES.json ledger;
preserve SDK recovery records. Each request is claimed before I/O, at most 1 MiB / 15 seconds,
no redirect/proxy/credentials/retry. The source phase is exclusive and cannot resume automatically.
Read downloaded source only as data; Python assignment literals may be parsed with ast.literal_eval,
never imported or executed. Any source failure stops dependent inventory conclusions. Helper
extension and actual SDK facts require independent review before the four source requests.
Browser previews of the three raw source URLs and OSV API docs are separate unmetered research,
not a substitute for the metered source records. The GitHub API browser preview was unavailable.

Source helper candidate: 15 synthetic tests and offline input verification passed. Authored-file
UTF-8/LF, scope and diff checks passed; no source-phase requests have run. The publisher SBOM
has no final LF; it remains byte-identical to the locked raw input and is exempt from normalization. Exact SDK receipt digest is checked
before starting the exclusive source phase; retained SDK member digests are revalidated.

SDK recovery facts and source helper independently reviewed: 0 blocker / 0 major / 0 minor.
The four exact source GETs are dispatched once; inventory and any OSV dispatch remain unapproved.

## Source result and advisory inventory scope

All four fixed source requests completed, using 33,731 bytes. Including SDK metadata, this plan
has used 5 source/metadata GETs and 152,992 source bytes. No source retry is authorized.
The 317-byte pip vendor.txt matches the reviewed installed member SHA exactly. The SDK release
source identifies sdk-core at 85b71d7ecd4f2bf677fa1cee17f3fbc1ab10f1b9. Source-declared Python
build versions are not mislabeled as byte-level provenance or reproducible-build evidence.

The inventory retains every Cargo and SBOM component, every Go build-info module (including
checksums and the local replacement), Go stdlib, six direct/bundled Python distributions and
18 pip vendored identities, plus Python native/system dependencies. Unknown license or native
security mappings remain explicit. Public package queries cover only identities the evidence
actually supports. Non-registry SDK/core and CLI replacement identities use exact source-commit
queries supported by the OSV API; identical source commits share a query while preserving every
component association. Do not query local crate versions as if they were crates.io releases.

The complete inventory and new advisory helper are reviewed together before the single batch
POST. This review can authorize querying the mapped identities while the other explicit gaps
remain not-qualified; it cannot authorize a positive full-coverage/security conclusion. Detailed
vulnerability GETs are limited to the sorted unique IDs in that batch, never arbitrary URLs.
If there are more than 13 IDs, stop after the batch and preserve all IDs as unresolved, rather
than select a favorable subset. Pagination, partial/malformed responses, mismatched result count,
wrong detail ID or transfer failure preserve raw received bytes and stop the affected phase.
All requests are persisted before I/O, raw response bytes are retained with size/SHA, and an
existing advisory ledger makes a second invocation fail before any socket.


## Inventory and advisory candidate validation

INVENTORY.json records 647 components and 608 mapped queries (50,319 request bytes). The
34 native/system records without verified advisory mapping and other license/source gaps remain
explicit; this is not a positive qualification. The SBOM root nested target is retained under its
parent component. All Cargo, Go and direct/vendored Python identities have source associations.
The inventory, source phase facts and bounded advisory helper await one independent exact review.
Twenty-nine synthetic tests passed, covering input drift, one-shot claims, pagination, detail cap,
unsafe IDs, wrong result count/detail identity, malformed/partial/oversize responses, lifetime
budget, deadline and signal handling. Offline inputs, JSON/format/path and diff checks passed.
No ADVISORIES.json, actual OSV batch or runtime state exists. Atomic ledger .tmp files are
adjacent to their owned ledgers and removed on handled completion; abrupt-host-failure residuals
remain a stop condition, never permission to resume/retry automatically.

Inventory/source facts and exact advisory helper reviewed independently: 0 blocker / 0 major /
0 minor. The one 608-query OSV batch and its conditional at-most-13 details are dispatched.
All 34 unmapped records and Q1-Q4 remain unresolved; actual results require independent review.


## Actual batch stop and explicit follow-up scope revision

The unique batch completed: 608 ordered results, 3,330 response bytes, 17 unique advisory IDs
across 9 component records, with no pagination. Because 17 exceeded the planned 13-detail bound,
the helper stopped terminal-incomplete before any detail GET. Preserve ADVISORIES.json unchanged
(SHA-256 ba3672a678fd51bc15f8fc06007a761e78fd0a3bc4704f88b52d216b4b7e5100).
The old batch authorization is consumed; no batch retry, inventory rewrite or favorable ID subset.

Owner-authorized completion now needs all 17 actual records. This explicit revision proposes
17 exact detail GETs from the preserved batch, rather than the previous 13; lifetime advisory
request cap changes from 16 to 20 (2 historical + 1 completed batch + 17 details). The 16 MiB
lifetime response cap is unchanged, with 3,334 bytes consumed. Details remain <=1 MiB/15s each,
no redirects/proxy/credentials/retry/pagination. A distinct --followup phase and FOLLOWUP.json
record the one-shot attempts and raw bytes; the original terminal batch remains immutable.
All 17 IDs must be resolved or explicitly unresolved; aliases are grouped only after full records
prove the association. No qualification or runtime follows just because an ID is an alias.

To close source/license gaps efficiently, the same reviewed follow-up may make two official
source GETs (1 MiB/15s each) and one public deps.dev versionbatch metadata POST (<=256 KiB request,
<=7 MiB response/30s), after the detail requests succeed. These are counted as 3 of the remaining
7 source request slots; total source response cap remains 8 MiB, with 152,992 bytes consumed.
This deliberately extends the original source GET-only method set, not artifact acquisition.
The POST contains only the 604 named registry package versions in the locked inventory, excluding
Go stdlib and commit queries. Exact package identity must match each returned request; missing,
non-standard or ambiguous license information remains unresolved, never implicitly accepted.
Response pagination is not followed. The provider's Go licensecheck output is scanner evidence,
while Cargo/PyPI fields are publisher metadata as reported by the provider. Neither substitutes
for a license guarantee or Veronica domain authority. Attribute generated data to Open Source
Insights / deps.dev (CC-BY 4.0); preserve raw responses and assessment limitations.

Fixed source URLs:

- https://raw.githubusercontent.com/temporalio/sdk-python/ab52fdde33ee8ed193402625bfdba25d240a762d/temporalio/bridge/Cargo.toml
- https://raw.githubusercontent.com/temporalio/sdk-python/ab52fdde33ee8ed193402625bfdba25d240a762d/pyproject.toml
- POST https://api.deps.dev/v3alpha/versionbatch

The official API specification is https://docs.deps.dev/api/v3alpha/ (GetVersionBatch).
Source texts are data only; retain SDK Cargo.toml member comparison where the old manifest has
an exact identity. License query results are associated by returned request identity, not response
order. Returned canonical version drift is unresolved. Any transport/protocol failure stops this
follow-up without retries. Helper/input binding, budgets, tests and exact review must close before
these new requests; current tree remains not-qualified with no target runtime.


Follow-up technical validation: 35 synthetic tests passed. New cases cover raw batch drift,
17-detail/source/license phase ordering, no resume, partial failure, source Cargo member drift,
unordered exact license response association, missing/duplicate/canonicalized/non-standard
license data, pagination and source byte cap. The previous 29 cases remain passing. Default
offline inputs, inventory payload reconstruction, format/scope/diff checks passed. No FOLLOWUP.json
or actual new detail/source/license request exists; the exact combined candidate awaits review.

Batch facts, explicit follow-up scope/budget revision and exact helper independently reviewed
0 blocker / 0 major / 0 minor. One --followup invocation is dispatched under the limits above.
This consumes no artifact allowance and grants no runtime or qualification conclusion.
