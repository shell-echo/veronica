# TF00 T2/T3 prebuilt resource-boundary successor

## Status and decision

`blocked / technical-candidate-correction-review-failed-route-closed`。初次独立 exact plan review 为
`0 blocker / 1 major / 0 minor`；唯一同范围修正的 exact re-review 为
`0 blocker / 0 major / 0 minor`。v2 技术候选初次独立 review 为
`1 blocker / 4 major / 0 minor`；唯一同范围修正的 exact re-review 为
`0 blocker / 2 major / 0 minor`。修正候选未被接受，路线按停止条件关闭，
不得在本路线内二次修正；不允许 artifact GET 或 decoder 导入。仓库所有者在
[已关闭的 supplemental route](TF00_T2_T3_PREBUILT_SUPPLEMENTAL_QUALIFICATION.md)
因本机无法执行 1 GiB 地址空间硬限制而停止后，明确授权继续。
本计划是同一个 T2/T3 **第 1 个工具链资格关口**内部的独立资源边界
successor；不重开旧路线，不增加宏观关口。当前工具链仍
`not-qualified`、T2/T3 仍 `unknown`、BP05 仍 blocked。计划审查通过
至多允许新技术候选写入及其独立审查；不授权发行物 GET、decoder 导入、安装或运行。

## Applicable authority and inputs

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划、accepted
  [toolchain source screen](TF00_T2_T3_PREBUILT_TOOLCHAIN_SOURCE_SCREEN.md)、
  reviewed [recovery RESULT](../feasibility/tf00/t2_t3_prebuilt_recovery_v1/RESULT.md)
  `sha256:707db05871f3d96bb60f3efb2a367ada484ffe1199a876ce6d990db31a4f50c7`。
  旧 RESULT 的 8/8 SHA 匹配和逐成员清单只是已清理静态观察，非可复用
  artifact 字节或工具链资格。
- Accepted Blueprint r24 `veronica-blueprint-kernel-v1-revision-0024`，
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`；
  BP04 reliability、F1 三次独立运行规则、TF00 v2 T2/T3=`unknown`、
  `bp05_authorized=false`。发布方资料仅为供应链参考，不能定义领域语义。
- [runtime v2 static lock](../feasibility/tf00/t2_t3_runtime_v2/LOCKS.json)
  `sha256:dbc54ed785fe44b94fadfa4741e4c885036d9e32cda24b16bf6fe611a32765dd`
  仅给出 Python `>=3.10`、CLI `1.9.1`、SDK `1.33.0` preexecution 输入。
  已关闭路线和其两文件未审查
  [draft](../feasibility/tf00/t2_t3_prebuilt_supplement_v1/inspect_supplement.py)
  只作只读诊断参考，不继承其代码、验证、审查或获取授权。

## Problem and option comparison

已关闭计划要求 worker `RLIMIT_AS=1 GiB`。本机 macOS 对有限
`RLIMIT_AS`、`ulimit -v` 与 `ulimit -m` 均拒绝；CPU、open-file、
output-file 限制则能用于 Python 子进程。实际严格 sandbox profile 的
六项离线 canary（标准库导入、scratch 读写、网络拒绝、越界读拒绝、越界写
拒绝、派生进程拒绝）通过；父进程能识别同一 worker PID/PGID 并读取
RSS，低阈值负例中确实终止并回收了超阈值 worker。这些是当前主机的
局部观察，正式执行前必须复验。

初次独立计划审查指出旧 v1 draft 的
宽泛 Mach/XPC/system-socket、环境与继承 FD 边界不能继承。修正前的
进一步离线诊断表明：只导入主机
`/System/Library/Sandbox/Profiles/dyld-support.sb`
（当前 SHA-256 `06215a5d32689aefe395c29710e182eb54ba22162f50df8b4842290f8a19bf1c`）
而不导入 `bsd.sb`/`system.sb`，且没有 Mach/XPC 或 system-socket
allow 时，Python 3.9.6 标准库可启动；同一启动路径的环境、假凭据 FD、
stdin、网络、越界读写、派生进程及 `com.apple.securityd.xpc` lookup
负例均通过。`bsd.sb` 会间接引入当前 `system.sb` 的宽泛 XPC lookup，
因此不得用于新 worker profile。这仍是主机局部观察，不替代技术
候选与独立审查。

继续尝试有限地址空间/RSS `setrlimit` 不可行。当前主机没有已锁定的
stdlib Zstandard、系统 Zstandard CLI 或可复用的预审解码器；另写解码器
会引入更大的供应链与正确性负担。VM/Apple Container 会引入新的服务、
运行时和授权边界，不属于本次静态资格关口。故只提出以下**有条件**
方案：沿用成熟 `zstandard` wheel 的两阶段来源审查，但在严格 sandbox
内执行，使用流式解码限额、可执行的 CPU/fd/output 硬限制、父进程
RSS/墙钟采样、越限 kill/reap。RSS 采样可能漏掉瞬时峰值，**不宣称**
1 GiB 硬内存上限；独立计划及技术审查须明确评估这个剩余风险。

## Scope and ownership

本次计划 writer 仅可修改本计划、`plans/README.md`、`STATUS.md`。
计划 exact review 无 blocker/major 后，单一技术 writer 才可写新的
`feasibility/tf00/t2_t3_prebuilt_supplement_v2/LOCKS.json`、
`inspect_supplement.py`、`tests/test_inspection.py`、后续
`DECODER_RESULT.md` 与 `RESULT.md`，以及上述三个 ProjectControl
reader。旧 `v1` draft、计划、RESULT 和上游权威输入均保持原样。
仅正式技术执行可创建随机
`feasibility/tf00/.t2t3-prebuilt-v2-scratch-*`；scratch 每阶段清理。
一次 decoder 阶段可保留单文件、只读、`0700` 目录/`0600` 文件的
`feasibility/tf00/.t2t3-prebuilt-v2-quarantine-*`，独立审查后须按
size/SHA/type 重验，终态清理。既有 `.f4-research-capture-parent/`
不属于本计划，保持不动。execution baseline 只留在任务上下文。

## Locked subjects and resource envelope

五项来源不变：Python full `20260901` / `3.12.14`，
`54,682,677` bytes / `dbefa04d4107b449e17022f9c78d3eacbd37a1aa8c166c6220dbd95addf3f318`；
Temporal CLI `1.9.1`，`43,195,714` /
`41e0425378fcb4fb5766340b97435e20fe47bbff2d7bf644ec2d51f7662b7c56`；
protobuf `7.36.2`，`456,039` /
`cbc70b17ee27e28894c7fee8bb04be1abead49e936bc70eb60052531eee2079e`；
decoder wheel `zstandard 0.25.0`，`640,560` /
`4b14abacf83dfb5c25eb4e4a79520de9e7e205f72c9ee7702f91233ae57d33a2`；
decoder sdist `711,513` /
`7713e1179d162cf5c7906da876ec2ccb9c3a9dcbdffef0cc7f70c3667a205f0b`。
Exact URL/name/API/yanked/tag-commit comparison values are in the prior
[reviewed plan's fixed set](TF00_T2_T3_PREBUILT_SUPPLEMENTAL_QUALIFICATION.md#read-only-source-findings-and-fixed-comparison-set)
and must be copied into the new lock and independently revalidated from
official GitHub/PyPI APIs before any GET. Same release name alone is not
identity; the full archive's normalized `python/install/*` projection must
match every entry of the reviewed install-only manifest before its metadata
may explain that installation. The decoder's dual PyPI/GitHub digest and
source-tag association has no Trusted Publishing or reproducible-build proof.

Network/format caps remain exact: metadata at most 8 MiB each/32 MiB total,
15 s/request; five single GETs, 99,686,503 expected bytes/120 MiB hard total,
1 MiB chunks, 15 s connect/180 s per item/600 s per stage, HTTPS locked
initial hosts and at most three allowlisted redirects, no proxy/credentials.
Decoder wheel/sdist: 2,000 members, 4 MiB/member, 32 MiB expanded each.
Full tar.zst: 100,000 members, 512 MiB/member, 2 GiB decompressed,
64 MiB Zstandard window, 600 s scan. All archives: 4,096-byte path/target,
64 KiB PAX/member, 8 MiB PAX aggregate, no traversal/escape/duplicate/
device/FIFO/unsupported type. `PYTHON.json` at most 8 MiB; licenses at most
512 texts, 512 KiB each/8 MiB total; component mapping 8 MiB; retain first
100 projection mismatches/1 MiB; advisory requests at most 16, 2 MiB each/
16 MiB total; tool output 1 MiB each/8 MiB aggregate and 10 s/tool;
`DECODER_RESULT.md` 4 MiB, `RESULT.md` 16 MiB, scratch 512 MiB. Count
metadata and decompression overhead, fail closed on unmeasurable caps.

The only change is memory/process control: worker runs host Python `-I -S`
inside a tested deny-default macOS sandbox with exact system runtime and
task-scratch reads, scratch-only writes, no network or child spawn. The
read allowlist excludes the user home and `/private/etc` by default;
required system files, if any, must be individually enumerated and tested,
never covered by a broad credentials-capable directory rule. Offline probes
confirmed basic imports work without `/private/etc` read access.
Profile 只可导入上述 exact-digest `dyld-support.sb`；不得导入
`bsd.sb`/`system.sb`，不得使用 wildcard `mach-lookup`、XPC、
`system-socket` 或 network allow。Mach/XPC 与系统 socket 默认拒绝，
如实际解码需要新服务，立即停止，先更新并独立审查计划，不可在技术
候选中自行放宽。启动环境必须是完整显式 allowlist：`PATH=/usr/bin:/bin`、
`LC_ALL=C`、`HOME=/var/empty`、`TMPDIR=<exact scratch>`、
`PYTHONDONTWRITEBYTECODE=1`；不得继承代理、token、session、
`DYLD_*` 或其他调用方变量。stdin 固定 `/dev/null`，
`close_fds=True`、`pass_fds=()`，仅以受限 stdout/stderr pipe 和
明确的 scratch 路径通信。正式 GET 前使用**同一 profile 和启动代码**
验证环境集合、注入的可继承假凭据 FD 确实关闭、stdin 为
`/dev/null`，并直接验证 `com.apple.securityd.xpc` 等凭据服务
lookup 被拒绝；不能仅以禁止调用 `security` CLI 代替服务负例。
profile/imported source Digest 漂移、canary 失败或无法证明服务拒绝
都必须停止。
`RLIMIT_CPU=600 s`, `RLIMIT_NOFILE=32`, `RLIMIT_FSIZE=16 MiB` must
all succeed; **do not** request unsupported `RLIMIT_AS/RSS/DATA` or silently
claim equivalent protection. Parent monitors exact worker PID/PGID RSS at
intervals of at most 50 ms and wall time at most 600 s; threshold is
1 GiB sampled RSS. The monitor must kill and reap the entire owned group on
threshold, monitor failure, PID/group ambiguity, timeout, output cap or any
worker error. Before any GET, offline canaries must prove all sandbox denials,
limits, exact PID/group ownership, sampled-RSS threshold kill and reap using
the same launch/monitor path. A sampler gap or momentary peak remains an
explicit risk; no hard-memory-containment claim may enter RESULT.

## Bounded method and decision

1. Freeze the new technical candidate in the `v2` namespace. Offline tests
   cover lock/metadata/URL drift, one-shot transfer and all budgets, unsafe
   archives/PAX/Zstd window, manifest mismatch, Mach-O load vs ID, Go build
   info, source/license/advisory evidence, sandbox denials, environment/FD/
   stdin/credential-service isolation, resource-limit
   failure, sampled RSS threshold, sampler failure, process identity,
   group kill/reap, scratch/quarantine cleanup and no-network/no-import
   pre-review behavior. Independent exact technical review with no
   blocker/major **and explicit acceptance of the sampled-RSS residual**
   is required before any artifact GET.
2. Decoder evidence stage fetches only exact wheel+sdist once, verifies
   PyPI and publisher GitHub digests/tag, statically checks contents,
   architecture/load commands, source/license/dependency/advisory evidence,
   writes `DECODER_RESULT.md`, and receives independent exact review.
   No import or other three GETs until a no-blocker/no-major reviewer
   explicitly accepts its limited inspection-only use. Any unresolved
   finding closes as `not-qualified`, clears quarantine and skips stage 3.
3. Recheck quarantined wheel type/size/SHA, copy into fresh scratch, import
   only in the sandbox worker, stream full tar.zst and compare complete
   install projection. Reverify CLI and protobuf once each, statically read
   `go version -m`, `lipo`, `otool -L/-l`; never run downloaded binaries.
   Check exact component identities, source/license and relevant advisories
   with bounded official/public evidence. Final `RESULT.md` remains
   `not-qualified` unless every issue is closed; independent exact result
   review precedes any positive toolchain qualification. No runtime follows
   automatically; it requires the already separate second gate.

## Non-goals

No modification to r24, Blueprint, Contract, Application, Module, TF00 v2,
F1, old v1 assets or old recovery. No general installation, downloaded
binary execution, runtime/fixture/T2/T3 run, credential, production access,
platform Gate/Evidence, push or deployment. This plan-review step performs
no artifact GET, decoder import, scratch execution or technical writer work.

## Validation and review

Before plan review, check branch/HEAD/three trees, allowed paths, exact
input SHA, current host-control probes, local links, UTF-8/LF/final LF,
`git diff --check` and no v2/scratch/result files. An uninvolved reviewer
reviews the exact plan Commit, especially the sampled-RSS residual. Plan
review only allows new technical candidate writing. Technical and decoder
evidence exact reviews, followed by terminal result review, are separate
gates. Plan and technical review each permit at most one same-scope finding
correction and re-review; remaining blocker/major closes this route with no
acquisition. Decoder evidence review has no automatic correction/retry.

## Stop conditions

Input/source/host probe or sandbox imported-profile Digest drift;
environment/FD/credential-service leakage; unavailable sandbox or resource controls;
sampler missing/late/ambiguous, any failed canary, unbounded memory path,
unresolved sampled-RSS risk in plan/technical review, blocker/major after
the single allowed correction, source/license/security ambiguity, transfer/
archive/projection/tool/output/cleanup failure, invalid evidence or result
review blocker/major: stop, retain reviewable diff/result, report
`not-qualified` where execution began. No mirror, version change, retry,
budget widening, silent hard-memory claim or automatic successor.

## Rollback

Before commit revert only this plan's allowlist changes; after commit or
downstream consumption use a distinct explicit revision. On every terminal
execution outcome clear task scratch/quarantine and reap owned processes.
Never rewrite the closed v1 route.

## Deviation

The predecessor's `RLIMIT_AS=1 GiB` is infeasible on this host. This plan
explicitly substitutes sampled RSS plus stream/window caps and other hard
limits for a **task-local static inspection** only. It does not reclassify
the predecessor draft as accepted or relax the two-stage provenance review.

## Remaining risk

Between 50 ms samples, RSS can exceed 1 GiB and a malicious native decoder
could act before the parent kills it. Even positive sandbox canaries and
static source association are incomplete proofs; wheel lacks attestation.
Full/install-only byte identity, license, linkage and advisories may remain
unresolved. A positive static result would not prove T2/T3 durability or
authorize runtime, BP05 or CT00. Two T2/T3 macro gates remain; this
resource-boundary repair stays inside the first of four current deliverables.

## Current technical candidate

`feasibility/tf00/t2_t3_prebuilt_supplement_v2/` 的三个 allowlisted 文件已写入；
修正后的 `LOCKS.json` SHA-256 为
`1c812ebb60e626f173e9e9f5bea0e4902803ac4cd3f66888d476e75e0422e4cd`。
初次 technical review=`1 blocker / 4 major / 0 minor`：内部 worker 入口绕过
审查/沙箱、实际 RSS 采样间隔与累计 scratch 未闭合、原生依赖及安全通告覆盖不足、
quarantine 清理吞错、离线矩阵不足。唯一同范围修正要求 worker 自身核对
真实审查记录、代码/锁与同启动路径沙箱负例；只允许预创建的固定输出和 22 个
16 MiB 原生分片写入，记录真实采样间隔并在超时杀死进程组；按每个 regular
member magic 发现安装投影 Mach-O，记录 RPATH 并锁定静态工具 Digest；Go
dependency 全集超出通告预算或 Python 内嵌组件身份不全时明确保持
`not-qualified`；quarantine 删除必须证明 absence，失败进入 terminal 状态。
34 项离线测试、本机 sandbox canary、50 MiB 负向 RSS kill/reap 通过；
但唯一同范围修正的独立 exact re-review=`0 blocker / 2 major / 0 minor`。
首个 Major：`asset_evidence()` 在 quarantine claim 后、清理 `try/finally`
之前仍可因输入漂移、preflight 或首次结果写入失败而残留 quarantine；
`cleanup-decoder` 也会被与清理无关的静态工具漂移阻断。第二个 Major：CLI
扫描留下的 `scratch/native-00000` 与随后的 protobuf 提取同名，导致
`FileExistsError`，现有 34 项测试未覆盖这条顺序路径。采样 RSS 的非硬限制
风险在本次受限静态检查中获得有条件认可，但不能抵消这两个 Major。
`TechnicalCandidateReview=failed`，v1 草稿和 v2 候选均为未接受的保留证据；
`DecoderEvidenceReview` 尚未开始。
代码默认只运行离线探针，decoder/assets 阶段按本计划中的 exact 文件 Digest
和独立审查记录闸门 fail closed。没有 artifact GET、decoder 导入、安装、runtime
或正向工具链资格。本路线 `RouteDisposition=closed-no-automatic-correction`；
只有另行授权并索引独立 successor plan，才能处理剩余 Major。该修复仍属于
第 1 个工具链资格关口，不增加原定 2 个关口/4 个交付步骤。
