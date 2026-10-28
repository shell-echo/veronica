# TF00 T2/T3 prebuilt supplemental qualification

## Status and decision boundary

`blocked / host-address-space-limit-unenforceable`。初次独立 plan review 为
`0 blocker / 2 major / 0 minor`；唯一同范围修正的 exact re-review 为
`0 blocker / 0 major / 0 minor`。技术候选写入后，离线预检发现本机
macOS/Python 对 `RLIMIT_AS=1 GiB` 返回
`ValueError: current limit exceeds maximum limit`；`ulimit -v` 与
`ulimit -m` 也返回 `Invalid argument`。不施加该内存限制的诊断中，
同一严格 sandbox profile 的标准库、scratch 读写及网络、越界读写、
子进程拒绝 canary 均通过，但这**不满足**计划要求的完整预检。
技术草稿仅保留为未审查、不可派发的诊断材料；没有发行物 GET、decoder
导入、安装或 runtime。命中下方资源停止条件，当前路线关闭且不自动修正。
仓库所有者在已审查的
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

2026-09-23 只读重查发行方资料后，补证对象固定为以下五项。正式获取前须
再次从 GitHub/PyPI release API 核对 exact name、size、SHA-256、URL、
适用的 yanked 状态；任何不符立即停止，不替换版本或镜像。

| 用途 | 固定发行物 | Bytes / SHA-256 |
|---|---|---|
| Python 完整构建元数据与许可证 | [`20260901` `cpython-3.12.14+20260901-aarch64-apple-darwin-pgo+lto-full.tar.zst`](https://github.com/astral-sh/python-build-standalone/releases/download/20260901/cpython-3.12.14%2B20260901-aarch64-apple-darwin-pgo%2Blto-full.tar.zst) | `54,682,677` / `dbefa04d4107b449e17022f9c78d3eacbd37a1aa8c166c6220dbd95addf3f318` |
| CLI exact binary build information | [`temporal_cli_1.9.1_darwin_arm64.tar.gz`](https://github.com/temporalio/cli/releases/download/v1.9.1/temporal_cli_1.9.1_darwin_arm64.tar.gz) | `43,195,714` / `41e0425378fcb4fb5766340b97435e20fe47bbff2d7bf644ec2d51f7662b7c56` |
| protobuf Mach-O load-command classification | [`protobuf-7.36.2-cp310-abi3-macosx_10_9_universal2.whl`](https://files.pythonhosted.org/packages/32/72/98342feb672507c8f3a69e34b4fa8961f608edba5c1a48a6f47156d92cb5/protobuf-7.36.2-cp310-abi3-macosx_10_9_universal2.whl) | `456,039` / `cbc70b17ee27e28894c7fee8bb04be1abead49e936bc70eb60052531eee2079e` |
| inspection-only Zstandard decoder | [`zstandard-0.25.0-cp39-cp39-macosx_11_0_arm64.whl`](https://files.pythonhosted.org/packages/ca/aa/ceb8d79cbad6dabd4cb1178ca853f6a4374d791c5e0241a0988173e2a341/zstandard-0.25.0-cp39-cp39-macosx_11_0_arm64.whl) | `640,560` / `4b14abacf83dfb5c25eb4e4a79520de9e7e205f72c9ee7702f91233ae57d33a2` |
| decoder source comparison | [`zstandard-0.25.0.tar.gz`](https://files.pythonhosted.org/packages/fd/aa/3e0508d5a5dd96529cdc5a97011299056e14c6505b678fd58938792794b1/zstandard-0.25.0.tar.gz) | `711,513` / `7713e1179d162cf5c7906da876ec2ccb9c3a9dcbdffef0cc7f70c3667a205f0b` |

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
The publisher's [GitHub `0.25.0` release](https://github.com/indygreg/python-zstandard/releases/tag/0.25.0)
lists the **same wheel and sdist Digests** as PyPI; its tag points to commit
`7a77a7510b8ce068e4a103d29aea1b5ec829d8b6`. The GitHub release is
mutable and neither matching digest proves a reproducible build. This is an
explicitly limited source association, not provenance attestation. Host Python
3.9 has no `zstandard` module; no decoder was installed or executed during
this source screen.

## Scope and ownership

Plan candidate writer allowlist: this plan, `plans/README.md`, `STATUS.md`.
After plan review passes, the same writer may add only
`feasibility/tf00/t2_t3_prebuilt_supplement_v1/LOCKS.json`,
`feasibility/tf00/t2_t3_prebuilt_supplement_v1/inspect_supplement.py`,
`feasibility/tf00/t2_t3_prebuilt_supplement_v1/tests/test_inspection.py` and
`feasibility/tf00/t2_t3_prebuilt_supplement_v1/DECODER_RESULT.md` and
`feasibility/tf00/t2_t3_prebuilt_supplement_v1/RESULT.md` plus the three
ProjectControl readers. No other writer uses this boundary concurrently.
Only execution may create random `feasibility/tf00/.t2t3-prebuilt-supplement-*`
scratch, removed at the end of each stage, and one
`feasibility/tf00/.t2t3-prebuilt-decoder-quarantine-*` directory to retain
exactly the verified decoder wheel across the independent decoder-evidence
review. The quarantine is mode `0700`, its sole regular wheel file `0600`,
at most 640,560 bytes, never committed or imported during stage 2, and is
removed on every terminal outcome. Before stage 3 the parent rechecks the
wheel's regular-file type, size and SHA-256 against the lock and reviewed
evidence; any drift stops execution. Existing `.f4-research-capture-parent/` and
all old plans/results/candidates remain untouched. Execution baseline is held
only in task context, never embedded in tracked content.

## Resource and sandbox envelope

The technical candidate must make every bound below executable and fail closed;
the numbers are maximums, not targets. Metadata responses are at most 8 MiB
each and 32 MiB aggregate, with a 15-second request deadline. Exactly five
locked artifact GETs are possible, once each in the two stages below. Expected
compressed total is 99,686,503 bytes; the hard transfer cap is 120 MiB, with
1 MiB chunks, a 15-second connect deadline, 180 seconds per artifact and
600 seconds per stage. Only HTTPS initial hosts in the locks, at most three
redirects to `release-assets.githubusercontent.com` or
`files.pythonhosted.org`, and no proxy or credentials are permitted. A failed
GET cannot be repeated within this route.
Advisory queries are limited to 16 requests in total.

Use host standard-library readers for the decoder wheel and source tarball
before any native import. Limit each to 2,000 members, 4 MiB per member and
32 MiB expanded aggregate; path and link-target encodings are at most 4,096
bytes each, PAX metadata at most 64 KiB per member and 8 MiB aggregate.
Reject absolute, parent-traversal or duplicate paths, escaping links,
devices/FIFOs and unsupported archive types. For the full Python tar.zst,
limit to 100,000 members, 512 MiB per regular member, 2 GiB decompressed
aggregate, 64 MiB Zstandard window, 4,096-byte path/target, 64 KiB PAX per
member, 8 MiB PAX aggregate and 600 seconds of scanning. `PYTHON.json` is
at most 8 MiB. At most 512 license/notice texts may be retained, at most
512 KiB each and 8 MiB together; component mapping is at most 8 MiB.
Retain only the first 100 projection mismatches and at most 1 MiB of mismatch
text. Advisory responses are at most 2 MiB each and 16 MiB total. Each static
tool's combined stdout/stderr is at most 1 MiB, and all such output at most
8 MiB. `DECODER_RESULT.md` is at most 4 MiB, final `RESULT.md` at most
16 MiB, and task scratch at most 512 MiB. All counting includes metadata,
not just selected regular-file content; overflow, timeout or unverifiable
count is a stop condition.

Before the first GET, the technical candidate must pass offline canaries for
its actual macOS sandbox profile: allow the exact system runtime and task
scratch reads, allow writes only to task scratch, deny all networking, deny
child process creation, and deny reads of home credentials and files outside
the explicit read allowlist. The decoder worker uses host Python `-I -S` with
a minimal environment, no inherited proxy or credential variables, and only
verified decoder bytes from scratch. Set worker address-space limit to 1 GiB,
CPU limit to 600 seconds, open-file limit to 32 and output-file limit to
16 MiB; the parent also monitors RSS/wall time and kills/reaps the process
group on any violation. Canaries must demonstrate an allowed stdlib import
and denial of network, out-of-allowlist read/write and process spawn using
the **same** profile and launch path as the actual worker. If the profile,
canaries or limits cannot be enforced on this host, stop before acquisition.
No decoder import occurs in the parent process.

## Bounded method and decision

1. Author exact locks, inspector, deterministic offline fixtures and negative
   tests first. Revalidate all five publisher records against official APIs;
   test response, transfer, archive, output, time and scratch budgets plus
   sandbox denial canaries. An uninvolved reviewer must approve the exact
   technical candidate Commit with no blocker/major **before any artifact
   GET**. A plan-review pass alone does not authorize acquisition.
2. Decoder evidence stage: fetch only the locked decoder wheel and source
   tarball once each. Verify exact size/SHA-256 before standard-library static
   inspection; compare their PyPI and publisher GitHub release Digests and
   the locked source-tag commit, wheel METADATA/RECORD, architecture, native
   dependencies, license and public advisories. Do not execute source,
   install or import the wheel. Copy only the verified wheel into bounded
   quarantine and remove stage scratch. Write `DECODER_RESULT.md` with source URLs,
   bounded findings and the explicit no-attestation limit; independently
   review its exact Commit. Only a no-blocker/no-major reviewer conclusion
   explicitly accepting the dual-channel digest plus source-tag association
   **for an inspection-only sandboxed worker** permits stage 3. It cannot
   claim wheel-to-source reproducibility or general package trust. Any
   unresolved identity, license, native or advisory question closes this
   route `not-qualified` before decoder import or the other three GETs;
   publish the bounded terminal `RESULT.md` and remove quarantine. Review
   alone is not permission to retain or execute a rejected decoder.
3. Remaining-asset stage: after the decoder evidence review, reverify the
   quarantined wheel, copy it into fresh scratch, and use the verified sandbox
   worker to import it there and stream the locked full
   tar.zst read-only; never `extractall` or materialize archive links. Match
   the complete normalized `python/install/*` projection against the old
   manifest by path, kind, link target, regular-file bytes and SHA-256. A
   mismatch prevents use of full-archive metadata for the inspected
   `install_only` installation. Reverify the CLI and protobuf assets, parse
   safe archive members, and extract only exact regular binaries into `0600`
   scratch. Host `go version -m`, `lipo` and `otool -L/-l` run under the
   tested static-tool envelope with 10-second individual limits; never run
   downloaded binaries. Distinguish Mach-O `LC_ID_DYLIB`, `LC_LOAD_DYLIB`
   and `LC_RPATH` rather than treating an install ID as a missing dependency.
4. Use exact component/version identities from verified metadata/build info
   to check publisher security notices and relevant public advisory records
   as of execution date. Preserve source URL, query time, affected range and
   unresolved finding. Empty advisory results do not prove safety. Assess
   license/notice obligations and source association for the actual binary
   set. If identity, linkage, license or security cannot be closed at this
   bounded-experiment standard, conclude `not-qualified`.
5. Offline tests must cover metadata drift, unsafe redirects, partial/oversize
   transfers, digest mismatch, decoder evidence rejection, sandbox denial,
   zstd window/decompression and tar/PAX bombs, malformed `PYTHON.json`, each
   install-projection mismatch class, CLI build-info mismatch, Mach-O ID/load
   distinction, tool timeout/output caps and scratch cleanup. The staged
   invocation runs at most once. Independently check scratch absence, no
   related process and no listener on 7233/7243/9090. Record terminal
   `qualified-for-bounded-runtime-planning` or `not-qualified` in `RESULT.md`
   and independently review that exact result before any positive conclusion.

## Non-goals

No change to r24/Blueprint, Contract, Application, Module, TF00 v2 report,
F1 or old candidate files. No eight-file recovery retry, general package
installation, downloaded CLI/Server/Python execution, worker/fixture/runtime,
credential, production access, platform Gate/Evidence, push or deployment.
The plan-review phase performs no artifact GET, decoder import or scratch write.
The decoder evidence stage does not fetch the full Python, CLI or protobuf
asset and does not import native code.

## Validation and review

Before plan review, verify current branch/HEAD/working/staged/untracked,
the locked authority and recovery RESULT SHA, five release records against
publisher APIs, file allowlist, links, UTF-8/LF/final LF and `git diff --check`.
Because this is a supply-chain and reliability decision, an uninvolved reviewer
checks the exact plan Commit. Plan review alone authorizes only technical
candidate writing; offline tests and exact technical review precede staged
acquisition, and exact decoder-evidence review precedes any native import.
Exact terminal-result review precedes any positive conclusion.
Plan review and technical-candidate review each permit at most one same-scope
finding correction and exact re-review. If blocker/major remains after that
re-review, the route closes without artifact acquisition. Decoder-evidence
review has no automatic correction or retry; a blocker/major or unresolved
finding closes the route before stage 3. Neither review
automatically adds a successor or a new macro gate.

## Stop conditions

Input or publisher lock drift; inability to source/validate the decoder;
missing sandbox denial proof; budget or cleanup controls not enforceable;
blocker/major after the single allowed plan or technical correction;
decoder-evidence review blocker/major or unresolved no-attestation decision;
any download, archive, projection, native or source/security finding not
resolved within this fixed scope; result review blocker/major: stop, preserve
reviewable evidence and mark `not-qualified` where execution began. No mirror,
version substitution, second GET, widened budget or automatic correction route.

当前已命中的停止条件是 1 GiB 地址空间硬限制无法在本机执行。只有仓库所有者
另行授权、并经独立审查接受可执行的替代资源边界，才可恢复技术候选工作；
当前 draft 与初次 plan review 均不授权绕过该限制。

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
wheel lacks PyPI Trusted Publishing and dual-channel Digests do not prove
reproducibility; build metadata and advisory feeds may
leave source/security uncertainty. Even a reviewed static qualification would
not prove runtime durability, fault recovery or T2/T3. The first toolchain
gate remains open, the second bounded runtime gate remains unstarted; the
number of T2/T3 macro gates stays two. T5/T6/T7 and BP05/CT00 remain blocked.
