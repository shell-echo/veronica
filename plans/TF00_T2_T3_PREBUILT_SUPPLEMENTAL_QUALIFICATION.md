# TF00 T2/T3 prebuilt supplemental qualification

## Status and decision boundary

`in_progress / plan-review-pending`。仓库所有者在已审查的
[prebuilt recovery](TF00_T2_T3_PREBUILT_ARTIFACT_RECOVERY.md) 以
`not-qualified` 关闭并说明下一步后，明确要求继续。本计划只在 T2/T3 的
**第 1 个工具链资格关口**内补足该结果指出的许可证、来源、原生依赖和安全
评估证据，不新增宏观关口，也不重开或修改旧路线。只有本计划、技术候选和
终态结果各自满足必要审查，才可形成新的资格判断。任何正向判断至多允许
**另行规划**第 2 个受限 runtime 关口；本计划不授予安装或运行权限。

## Applicable authority and inputs

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划、accepted
  [source screen](TF00_T2_T3_PREBUILT_TOOLCHAIN_SOURCE_SCREEN.md) 与 reviewed
  [recovery RESULT](../feasibility/tf00/t2_t3_prebuilt_recovery_v1/RESULT.md)
  `sha256:707db05871f3d96bb60f3efb2a367ada484ffe1199a876ce6d990db31a4f50c7`。
  RESULT 中的 8/8 size/SHA 匹配及逐成员清单只属于那一次已清理的静态观察；
  没有可复用 artifact 字节。旧路线的 `not-qualified` 结论保持有效。
- Accepted Blueprint r24 `veronica-blueprint-kernel-v1-revision-0024`，Digest
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`；
  BP04 reliability、F1 三次独立运行规则、TF00 v2 T2/T3=`unknown` 和
  `bp05_authorized=false`。这些是上游边界；发布方资料不是 Veronica 领域权威。
- [runtime v2 static lock](../feasibility/tf00/t2_t3_runtime_v2/LOCKS.json)
  `sha256:dbc54ed785fe44b94fadfa4741e4c885036d9e32cda24b16bf6fe611a32765dd`
  仅提供 Python `>=3.10`、CLI `1.9.1`、SDK `1.33.0` 的 preexecution input；
  旧 [acquisition v3 lock](../feasibility/tf00/t2_t3_toolchain_acquisition_v3/LOCKS.json)
  仅提供 CLI/protobuf exact artifact 比较值，不继承其失败的执行设计或授权。

## Read-only source findings and fixed comparison set

2026-09-23 只读重查发行方资料后，补证对象固定为以下四项。正式获取前须
再次从 GitHub/PyPI release API 核对 exact name、size、SHA-256、URL、
适用的 yanked 状态；任何不符立即停止，不替换版本或镜像。

| 用途 | 固定发行物 | Bytes / SHA-256 |
|---|---|---|
| Python 完整构建元数据与许可证 | [`20260901` `cpython-3.12.14+20260901-aarch64-apple-darwin-pgo+lto-full.tar.zst`](https://github.com/astral-sh/python-build-standalone/releases/download/20260901/cpython-3.12.14%2B20260901-aarch64-apple-darwin-pgo%2Blto-full.tar.zst) | `54,682,677` / `dbefa04d4107b449e17022f9c78d3eacbd37a1aa8c166c6220dbd95addf3f318` |
| CLI exact binary build information | [`temporal_cli_1.9.1_darwin_arm64.tar.gz`](https://github.com/temporalio/cli/releases/download/v1.9.1/temporal_cli_1.9.1_darwin_arm64.tar.gz) | `43,195,714` / `41e0425378fcb4fb5766340b97435e20fe47bbff2d7bf644ec2d51f7662b7c56` |
| protobuf Mach-O load-command classification | [`protobuf-7.36.2-cp310-abi3-macosx_10_9_universal2.whl`](https://files.pythonhosted.org/packages/32/72/98342feb672507c8f3a69e34b4fa8961f608edba5c1a48a6f47156d92cb5/protobuf-7.36.2-cp310-abi3-macosx_10_9_universal2.whl) | `456,039` / `cbc70b17ee27e28894c7fee8bb04be1abead49e936bc70eb60052531eee2079e` |
| inspection-only Zstandard decoder | [`zstandard-0.25.0-cp39-cp39-macosx_11_0_arm64.whl`](https://files.pythonhosted.org/packages/ca/aa/ceb8d79cbad6dabd4cb1178ca853f6a4374d791c5e0241a0988173e2a341/zstandard-0.25.0-cp39-cp39-macosx_11_0_arm64.whl) | `640,560` / `4b14abacf83dfb5c25eb4e4a79520de9e7e205f72c9ee7702f91233ae57d33a2` |

[Python distribution format](https://github.com/astral-sh/python-build-standalone/blob/20260901/docs/distributions.rst)
states that `install_only` is derived from a full archive by retaining
`python/install/*`, renaming it to `python/*`, and omitting `PYTHON.json` and
other build files. The [running guide](https://github.com/astral-sh/python-build-standalone/blob/20260901/docs/running.rst)
states that `install_only` selects the fastest available build configuration;
the publisher's release API exposes both the chosen `install_only` and the
`pgo+lto-full` asset above. **This is only a candidate relationship**: the new
full archive's normalized install projection must match every regular-file
Digest, path and link/type entry in the reviewed recovery manifest before its
`PYTHON.json` or license files may explain the inspected Python installation.
No match is inferred from names or release tag alone.

The [CLI v1.9.1 source `go.mod`](https://github.com/temporalio/cli/blob/v1.9.1/go.mod)
requires `go.temporal.io/server v1.32.0` and UI Server `v2.54.1`, in line with
the [release notes](https://github.com/temporalio/cli/releases/tag/v1.9.1).
This does not yet bind the previously inspected CLI binary to that module graph;
the exact archive must be reverified and its Go build information read statically.
The reviewed recovery already bound the exact SDK wheel SHA to PyPI Trusted
Publishing; that item is not downloaded again here. The chosen `zstandard`
decoder is a task-local inspection dependency, not a Veronica runtime candidate:
[PyPI metadata](https://pypi.org/project/zstandard/0.25.0/) gives BSD-3-Clause,
the exact arm64 CPython 3.9 wheel and no Trusted Publishing attestation for it.
That provenance limit and advisories must be assessed before the decoder is
imported. Host Python 3.9 has no `zstandard` module; no decoder was installed
or executed during this source screen.

## Scope and ownership

Plan candidate writer allowlist: this plan, `plans/README.md`, `STATUS.md`.
After plan review passes, the same writer may add only
`feasibility/tf00/t2_t3_prebuilt_supplement_v1/LOCKS.json`,
`feasibility/tf00/t2_t3_prebuilt_supplement_v1/inspect_supplement.py`,
`feasibility/tf00/t2_t3_prebuilt_supplement_v1/tests/test_inspection.py` and
`feasibility/tf00/t2_t3_prebuilt_supplement_v1/RESULT.md` plus the three
ProjectControl readers. No other writer uses this boundary concurrently.
Only execution may create random `feasibility/tf00/.t2t3-prebuilt-supplement-*`
scratch, removed on every exit. Existing `.f4-research-capture-parent/` and
all old plans/results/candidates remain untouched. Execution baseline is held
only in task context, never embedded in tracked content.

## Bounded method and decision

1. Author exact technical locks and offline negative tests first. The inspector
   must revalidate the four publisher records, enforce HTTPS and exact initial
   hosts, allow only `release-assets.githubusercontent.com` and
   `files.pythonhosted.org` redirects, at most three hops, no credentials,
   one GET per asset, 15-second connect and 180-second transfer limits,
   1 MiB chunks, 120 MiB total transfer and 600 seconds total. Only after
   size/SHA-256 verification may the decoder wheel be unpacked into scratch;
   reject traversal, links and unexpected native files, verify its METADATA,
   license, architecture and dependencies, then import it only from scratch.
   Review the decoder's source/license/provenance/advisories before this import.
2. Stream the full tar.zst with that bounded decoder into `tarfile` read-only;
   never `extractall` or materialize archive links. Reject absolute/`..`/duplicate
   paths, link targets escaping the archive, devices/FIFO and malformed members.
   Cap 100,000 members, 512 MiB per regular member, 2 GiB total decompressed
   stream and 10 minutes scanning. Match the complete normalized
   `python/install/*` projection against the old manifest, including path,
   kind, link target, regular-file bytes and SHA-256. If any member differs,
   the full archive cannot supply identity/notice evidence for that
   `install_only` result. Preserve only bounded `PYTHON.json`, license texts,
   component mapping, per-member comparison and necessary native load commands.
3. Statically parse the reverified CLI archive and protobuf wheel using
   safe member readers, no installation. Extract only exact regular binaries
   into `0600` scratch for host `go version -m`, `lipo` and `otool -L/-l` with
   10-second tool limits and bounded output. `go version -m` reads build info;
   it must not run the CLI. Classify Mach-O `LC_ID_DYLIB`, `LC_LOAD_DYLIB` and
   `LC_RPATH` separately; do not call an install ID a missing dependency.
   Scratch compressed bytes plus selected extracts must remain under 512 MiB.
4. Use exact component/version identities from the verified metadata/build
   info to check publisher security notices and relevant public advisory
   records as of execution date. Preserve source URLs, query time, affected
   ranges, and any unresolved finding. An empty advisory response is not a
   safety proof. Assess license/notice obligations and source provenance for
   the actual binary set. If any identity, linkage, license or security
   question cannot be closed at the chosen bounded-experiment standard,
   conclude `not-qualified`; no runtime authorization follows.
5. Offline tests must cover metadata drift, unsafe redirects, partial/oversize
   transfers, digest mismatch, zstd/tar bombs, malformed `PYTHON.json`, every
   install-projection mismatch class, CLI build-info mismatch, Mach-O ID/load
   distinction, tool timeout, decoder import boundary and scratch cleanup.
   An independent reviewer must approve the exact technical candidate Commit
   with no blocker/major **before** any four-asset GET. Execute at most once,
   then independently check scratch absence, no related process and no listener
   on 7233/7243/9090. Record terminal `qualified-for-bounded-runtime-planning`
   or `not-qualified` in `RESULT.md` and have that exact result reviewed.

## Non-goals

No change to r24/Blueprint, Contract, Application, Module, TF00 v2 report,
F1 or old candidate files. No eight-file recovery retry, general package
installation, downloaded CLI/Server/Python execution, worker/fixture/runtime,
credential, production access, platform Gate/Evidence, push or deployment.
The plan-review phase performs no artifact GET, decoder import or scratch write.

## Validation and review

Before plan review, verify current branch/HEAD/working/staged/untracked,
the locked authority and recovery RESULT SHA, four release records against
publisher APIs, file allowlist, links, UTF-8/LF/final LF and `git diff --check`.
Because this is a supply-chain and reliability decision, an uninvolved reviewer
checks the exact plan Commit. Plan review alone authorizes only technical
candidate writing; offline tests and exact technical review precede the single
bounded acquisition, and exact result review precedes any positive conclusion.
Plan review and technical-candidate review each permit at most one same-scope
finding correction and exact re-review. If blocker/major remains after that
re-review, the route closes without artifact acquisition; neither review
automatically adds a successor or a new macro gate.

## Stop conditions

Input or publisher lock drift; inability to source/validate the decoder;
budget or cleanup controls not enforceable; blocker/major after the single
allowed plan or technical correction;
any download, archive, projection, native or source/security finding not
resolved within this fixed scope; result review blocker/major: stop, preserve
reviewable evidence and mark `not-qualified` where execution began. No mirror,
version substitution, second GET, widened budget or automatic correction route.

## Rollback

Before commit, revert only this plan's allowlist changes; after commit or
downstream consumption, use a new explicit revision. Delete task-local scratch
on every execution outcome. Do not rewrite the closed recovery route.

## Deviation

The prior route remains `not-qualified`; this user-authorized successor asks
new, narrower evidence questions rather than replaying its eight-file scan.
Full archive and decoder are supplemental inspection inputs only. The existing
T2/T3 hypothesis dispositions and BP05 state do not change.

## Remaining risk

The full and install-only archives may not prove byte identity; the decoder
wheel lacks PyPI Trusted Publishing; build metadata and advisory feeds may
leave source/security uncertainty. Even a reviewed static qualification would
not prove runtime durability, fault recovery or T2/T3. The first toolchain
gate remains open, the second bounded runtime gate remains unstarted; the
number of T2/T3 macro gates stays two. T5/T6/T7 and BP05/CT00 remain blocked.
