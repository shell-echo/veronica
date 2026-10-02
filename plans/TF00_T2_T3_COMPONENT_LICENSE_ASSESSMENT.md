# TF00 T2/T3 component, license and supply-chain assessment

## Status and scope

`planned / static-result-review-pending`. The owner authorized completion of remaining work.
This is the remaining assessment within the existing toolchain qualification gate, not a new
architecture stage. It consumes completed static evidence and resolves the recorded license,
source, component-version and advisory questions. No executable artifact reacquisition.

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
ADVISORIES.json, ASSESSMENT.md and optional query_advisories.py/tests/test_queries.py.
The inventory comes from exact build information, PYTHON.json and existing inspected metadata.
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
One OSV querybatch POST, at most 250 exact package/version queries, <=128KiB request / 8MiB
response / 30s; at most 13 follow-up OSV vulnerability GETs, <=1MiB each / 15s. These 14 new
advisory requests fit the prior lifetime cap of 16 (2 already consumed), with remaining total
advisory response budget 16MiB minus 4 bytes. Persist attempts before requests; no retry or
pagination outside this allowance. Stop and retain an unresolved assessment if these bounds
cannot close the inventory. No artifact transfer budget is extended. Sources have their own ledger.

Validate input SHA, inventory identity/counts, request/response association and byte budgets,
URLs, UTF-8/LF, exact changed paths and git diff --check. Test any newly written request code
with synthetic transport and failure/partial-response cases before actual requests. Do not write
implementation-mirroring tests for prose. An uninvolved reviewer checks the exact final assessment
and any network helper before execution. A positive conclusion is only qualified-for-bounded-runtime-
planning; it is not installation permission or T2/T3 success. Runtime requires its own indexed plan.

## Non-goals

No old artifact modification, package install/import, executable artifact GET, build, downloaded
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
the same remaining request budget and avoid another executable download. The broader remaining
architecture work is not represented as complete by this assessment.

## Remaining risk

Release metadata is not reproducible-build proof; license and security databases can be incomplete.
Python embedded versions may be absent from inspected metadata. Some Go source replacements may
need publisher association. Any unresolved uncertainty is carried into the explicit qualification
decision, never silently accepted. T2/T3 experiments and BP05 eligibility remain unfinished.
