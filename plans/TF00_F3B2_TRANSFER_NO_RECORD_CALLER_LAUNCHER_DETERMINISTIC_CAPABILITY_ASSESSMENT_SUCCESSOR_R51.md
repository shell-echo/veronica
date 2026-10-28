# TF00 F3B2 transfer no-record caller launcher deterministic capability assessment successor r51

## 状态

`in_progress`。当前唯一 active tuple 是
`{r51, in_progress, plan_review, six-path-plan-ProjectControl}`，authority token 是
`r51-plan-review-v1`。repository owner 已授权 distinct r51 ProjectControl correction 与 independent exact-plan
review。当前 phase 只允许六路径 working candidate 的静态检查和独立 plan review；不授权 target probe、external
source/network、dependency retrieval/install、source/harness、Python/compiler/tests、prototype、runtime、acquisition、
retry、F3B3、BP05、stage、Commit 或 push。

Accepted r48 是唯一 accepted current launcher ProjectControl predecessor。r49 与 r50 均为 immutable rejected
plan candidates，不是 current reader 或 semantic input。r51 只消费两次 review findings 作为 correction
requirements，并逐字保留两份 rejected plans 作为 Repository review evidence。

## Rejected candidates 与 correction closure

- frozen r49 SHA-256：`b48a77e787ceb832edd3207a1b6292a5865bf10e362b10f66b98d71b92f16324`；review=
  `0 blocker / 4 major / 0 minor`。
- frozen r50 SHA-256：`b7a14cc0b7bed741f512aa1c22b4e5f8ab5300635ee7e8853cdc4a64ca746cbf`；review=
  `1 blocker / 4 major / 0 minor`。
- protected accepted r48 SHA-256：`0bc362345070a4361547ec9fdd5ba5b2f736c80f180f6d12d7bab5a45988c15a`。

这些 identities 只用于本候选的 preservation check，不形成 Veronica 领域事实、dependency 或 capability evidence。

| Finding | rejected candidate 缺口 | r51 correction |
|---|---|---|
| F01 | r49 external readers 同时声明两个“当前唯一” | r48 只称 accepted predecessor；r49/r50 只称 immutable rejected；四个 writable readers 只声明 r51 active tuple |
| F02 | r49 四项 bundle 漏 interpreter audit 与 same-UID blockers | 保留 r50 的六项同候选 atomic bundle；六项全 pass 前不得 technical eligible |
| F03 | r49 后继 phases 无 exact tuple/token/content-first gates | 冻结 P0-P8 九个 tuple、九个 token、逐阶段 entry/exit 与 four-reader content-first equality |
| F04 | r49 discovery 不可复现且可错误解锁 custom | custom 完全排除；有限候选不外推为市场穷尽 |
| F05 | r50 source deadline 必须在 P3 冻结，却相对未来 P4 首次 request 定义 | 删除 absolute deadline；source program 严格串行，每个 node 在 P3 冻结 exact timeout，并受固定 request/byte 上限约束 |
| F06 | r50 phase 总数文字与 P0-P6 表不一致 | 本计划只使用并逐项列出 P0-P8 九个 phases 与九个 tokens |
| F07 | r50 TargetReadEnvelope 缺少调用/output 上限与独立 receipt ledger | 增加有限有序 `R51TargetReadSpec`、每命令/累计上限和逐 invocation `R51TargetReadReceipt` ledger |
| F08 | r50 query/link traversal 无确定请求顺序 | source discovery 改为 P3 冻结的有限 DAG program；node ordinal、URI/template、前驱提取规则均固定，严格顺序执行一次，禁止自由 query/link traversal |
| F09 | r50 在 owner closeout authorization 前先进入 accepted tuple | P6 明确等待 owner；只有授权、P7 candidate Commit 与 exact review 全部完成后才能进入 P8 accepted closeout |

F01-F09 必须原子闭合。任一缺失都拒绝 r51；不得复用 r49/r50 review 或原位修改其 frozen bytes。

## 已证明事实与权威边界

- accepted r48 已关闭 public-result schema、pipe-03 transport/cleanup separation、owner-scoped projection 与
  caller-final merge，但没有 accepted active launcher/source/harness/bootstrap/manifest 或十个 future Digests。
- accepted r24 `verify_candidate()` 的 unchanged API 接受 root path，并进行 13 次内部 path-based reads：第一次
  README、11 个 canonical members 和第二次 DECISIONS。当前 accepted inputs 没有 pre-armed descriptor receipt 或
  already-authenticated byte adapter。
- r48 在 `pre48_prefix_complete` 后、unit 48 与 verifier call 前固定
  `r24-verification-capability=unavailable-current-accepted-inputs`。所有 current reachable branches 均不得进入
  phase 3，`final_result` 为 null，不能产生 public output。
- accepted r30 将 audit hook 限定为 exact interpreter 已证明 events 的 defense in depth。reachable unaudited
  operation 若能影响 trusted namespace、descriptor、signal、wait 或 success observation，capability unavailable；
  reviewed-code process separation 不是 hostile same-UID confinement。
- r48 记录 actual kernel-loaded interpreter bytes、CPython descriptor/signal/wait audit coverage 与 same-UID ambient
  capability 均未闭合；descriptor execution、image binding 与 cross-process monotonic cutoff 仍只是 declarative
  requirements。ordinary success 当前不可达。
- F3B2、TF00 report 与 BP05 继续 blocked，历史 no-record cause 继续 `unknown`。既有 retry authorization 已耗尽，
  F3B3 没有 writer。本 assessment 不形成 Blueprint、Contract、Application、Gate/Evidence、dependency admission、
  feasibility disposition、technology selection 或 maturity。

## 六项原子 capability bundle

r51 只判断一个 candidate direction 能否在同一 target environment、exact version、authority route 与 integration
boundary 内同时证明以下六项。ProjectControl labels 不形成公共 Schema 或平台 taxonomy。

| Capability | 必须证明的最小性质 | 必须 fail/unknown 的替代 |
|---|---|---|
| `prearmed-acquisition-registration` | 每个适用 acquisition 在 syscall 成功返回后、任何 signal/exception/cleanup 可介入前，已进入唯一 generation/owner/cutoff/cleanup ledger；partial state 仍可 fail closed | Python callback、finally 补登记、事后枚举、异常文本 |
| `r24-internal-read-governance` | unchanged r24 verifier 的 13 次读取绑定同一 authenticated package identity/exact bytes，覆盖第一次 README、11 members、第二次 DECISIONS 和 reread consistency | 只验证 root、预先 Digest、增加 site name、运行后 path recheck |
| `kernel-loaded-image-binding` | kernel 实际加载的 executable image 与 caller 已认证 exact bytes/identity 相同，proof 不依赖验证后的 pathname state | pathname exec、open 后 path exec、descriptor exec 后再 hash、child self-report |
| `cross-process-monotonic-cutoff` | caller、supervisor 与适用 child 使用同一 absolute cutoff domain，顺序可验证且任何 phase 不延长 budget | wall clock、相对 timeout 拼接、日志 timestamp、每步新 budget |
| `complete-trusted-effect-containment` | exact interpreter 上所有 reachable descriptor/signal/wait/namespace/success-affecting operations 都有完整 audit/deny/mediation；未覆盖 operation 在 supplied code release 前 fail closed | restricted builtins、部分 audit-event list、代表性测试、只隔离 verifier descriptors |
| `same-uid-ambient-capability-closure` | untrusted child 不能借 same-UID ambient authority 访问或改变 trusted namespace、process、descriptor、signal、wait、receipt、publication 或 success observation；boundary 有明确 revoke/cleanup proof | 仅 process separation、约定不访问、Python object restriction、child cooperation |

整体 decision 只能是 `technical-successor-eligible` 或 `remain-blocked`。前者要求六项对同一 K1-K3 candidate
全部 `pass`、authority route closed 且适用 dependency admission complete；任一 `fail`、`unknown`、跨 candidate
拼接、版本/环境不一致或 authority gap 都机械导出 `remain-blocked`。

## Frozen candidate inventory 与 mature-first boundary

r51 不做开放式市场穷尽，也不提出 custom implementation。候选集合由 accepted r30 的 mature-first directions 与
Repository 既有 locator 按固定规则组成；不能按搜索排名、模型偏好或正面材料临时替换。

| ID | Frozen direction | 选择依据 | 可能输出 |
|---|---|---|---|
| `K0-retain-blocked` | 保留 r48 fail-closed guard | mandatory safe baseline | `remain-blocked` |
| `K1-apple-darwin-native-composition` | target Apple/Darwin 官方 sandbox/privilege/process/image/filesystem/clock primitives 的一个 exact composition | accepted r30 要求评估 mature OS sandbox、privilege-separated service 或 native syscall adapter；current target 是 Darwin family | 六项全 pass 才可能 technical eligible，否则 fail/unknown |
| `K2-quicksand` | Microsoft Quicksand 在 cutoff 的 latest stable release | `docs/REFERENCES.md` Sandbox Engine 表中按文件顺序第一个明确描述为 local 的 candidate locator | 六项全 pass 且 dependency admission complete 才可能 eligible |
| `K3-boxlite` | BoxLite 在 cutoff 的 latest stable release | 同表中过滤 `local` 或 `embeddable` 后按文件顺序第二个 candidate locator | 六项全 pass 且 dependency admission complete 才可能 eligible |
| `K4-r24-exact-byte-authority-route` | new exact-byte verifier/adapter 是否改变 accepted r24 helper identity、acceptance semantics 或 authority | r48 列出的 adapter route；只判 precise owner route，不设计实现 | `blueprint-successor-required` 或 `unknown`，不能 technical eligible |

`latest stable release at cutoff` 精确表示 official upstream 标记为 non-prerelease 且 published timestamp 不晚于
`2026-09-06T00:00:00Z` 的最高 upstream release。无法从 frozen program 唯一解析 release identity，或
source/license/security material 不完整时，该 candidate 是 `unknown`；不得用 moving default branch 替代。

K2/K3 selection 只冻结 bounded comparison，不声称 mature、applicable 或代表市场全部方案。assessment 先判 maturity
与 applicability，再判 capability。K1-K3 均不通过时保持 blocked；不能解锁 custom。custom、第二平台、第四个
dependency candidate 或替代排序均属新 Scope，需要 owner decision、独立计划并继续满足 mature-first rule。

若多个 K1-K3 全 pass，唯一推荐按以下 lexicographic order 选择：无 Blueprint revision；无新增 third-party
dependency；六项 proof completeness；有 supported stable release/security channel；更少 transitive dependencies；
更小 privileged surface；candidate ID lexical order。缺少任一排序字段时保持 `unknown`。

## Deterministic target environment freeze

恰好一个 `TargetEnvironment=(os_product,os_version,os_build,architecture,sdk_identity,cpython_implementation,
cpython_version,filesystem_assumptions,process_model)`。所有字段只能来自 P1 中 owner 授权并冻结的有限 program；P2
不能临时添加命令、argv、字段或第二个 environment。

`R51TargetReadEnvelope=(target_read_program,max_command_invocations=16,max_stdout_bytes_per_invocation=65536,
max_stderr_bytes_per_invocation=65536,max_total_output_bytes=524288,max_timeout_ms_per_invocation=10000,
write_policy=no-write,network_policy=deny)`。`target_read_program` 是 1..16 个连续 ordinal 的
`R51TargetReadSpec=(ordinal,spec_id,absolute_command_path,exact_argv,expected_output_fields,timeout_ms,
stdout_byte_limit,stderr_byte_limit)`；每个 timeout 是 exact positive integer 且不超过 10000，每个 stream limit 不超过
65536。所有 command path、argv、fields 与 limits 必须在 owner authorization 时逐项冻结。P2 不直接读取文件；若
需要 exact installed-artifact fact，只能由已列 command 的 bounded output 返回。

P2 严格按 ordinal 串行调用每个 spec 恰好一次，不并发、不 retry、不调用 shell expansion。每个 invocation 恰有一条
`R51TargetReadReceipt=(ordinal,spec_id,started_monotonic_ns,ended_monotonic_ns,exit_or_signal_or_timeout,
stdout_bytes,stderr_bytes,stdout_digest,stderr_digest,parsed_output_fields,discard_reason)`。非零退出、signal、timeout、
超单次/累计 output limit、receipt 缺失或 ordinal gap 都令受影响字段 `unknown`；timeout 后若进程未终止并 reap，则
立即停止且不得进入 P3。Target receipts 是独立 ledger，不得以 source receipts、terminal transcript 或摘要替代。

禁止 Python、compiler、package manager、network client 或未列 command。P2 完成且 TargetEnvironment 与完整 target
ledger 冻结后，才能 content-first 进入 P3。

## Frozen finite source-read program

### Closed corpus

| Corpus ID | Primary-source owner | 允许内容 |
|---|---|---|
| `S1-apple-platform` | Apple official developer/source/security/licensing properties | exact target OS/SDK 的 process、descriptor、filesystem、sandbox、code identity 与 clock semantics |
| `S2-posix` | The Open Group/POSIX official specification | exact standardized exec/spawn/fd/signal/wait/clock semantics；Darwin extension 未覆盖则 unknown |
| `S3-cpython` | Python Software Foundation official docs/source/release/security/license | exact CPython version 的 audit events、os/subprocess behavior 与 interpreter boundaries |
| `S4-quicksand` | official Microsoft upstream repository/releases/security/license | K2 exact release identity、capability、platform support、dependencies 与 lifecycle |
| `S5-boxlite` | official BoxLite upstream repository/releases/security/license | K3 exact release identity、capability、platform support、dependencies 与 lifecycle |
| `S6-veronica` | current Repository accepted r24/r30/r48 与 `docs/REFERENCES.md` | authority constraints 与 locator selection；不是 external capability proof |

P3 必须在首次 source read 之前冻结并由 owner 明确授权：
`R51SourceAccessEnvelope=(target_environment,cutoff=2026-09-06T00:00:00Z,source_read_program,
host_allowlist,max_requests=192,max_bytes_per_node=2097152,max_total_source_bytes=67108864,
max_timeout_ms_per_node=15000,redirect_policy=deny,authentication=deny,write_policy=no-write)`。
`source_read_program` 是 1..192 个连续 ordinal 的有限 DAG，且每个 node 都是必处理 node：
`R51SourceReadSpec=(ordinal,node_id,corpus_id,candidate_ids,method,uri_or_uri_template,template_bindings,
predecessor_ordinals,deterministic_extraction_rule,expected_content_type,timeout_ms,node_byte_limit)`。

每个 node 必须满足：

- `method` 只能是 `HEAD`、`GET` 或 `LOCAL_READ`；remote host 必须在 official-owner allowlist；每个 timeout 是 exact
  positive integer 且不超过 15000，每个 node byte limit 不超过 2097152。
- root node 使用 exact URI；derived node 的 URI template、全部 predecessor ordinals、single-value extraction rule 和
  template binding 在 P3 完整冻结。extraction 必须得到唯一 normalized value，否则 node 结果是
  `skipped-predecessor-unavailable`，不得人工选择 match。
- ordinal 必须是其所有 predecessor ordinal 之后的唯一整数。每个 node 只按 ordinal 严格串行处理一次；无 optional
  node、无并发、retry、自由 query、站内/站外搜索、link traversal、推荐结果、模型生成 URL 或未列 URI。
- 所有 node 都必须产生 receipt。前驱失败仍产生 skipped receipt；不能提前删除后继 node。HTTP redirect 不 follow，
  3xx 作为该 node 的 terminal result；cache hit 也作为一次 request。禁止 credentials、cookies、POST/PUT/PATCH/
  DELETE、git clone、package manager、binary/archive retrieval 或 executable content。

每个 node 恰有一条
`R51SourceReadReceipt=(ordinal,node_id,corpus_id,candidate_ids,requested_identity,resolved_identity,
predecessor_ordinals,extracted_bindings,http_or_local_result,bytes,content_digest,retained_or_discarded,reason)`。
negative、discarded、duplicate、error、3xx 与 skipped 均保留。request count 等于实际 HEAD/GET receipts 数量，且不得
超过 192；每个 remote response 或 local read 都受 per-node cap，二者 bytes 合计受 total source cap，并在读取时
fail closed。这里没有 absolute deadline；termination 完全由有限 node
count、每 node timeout 与 byte caps 定义。任一 cap 用尽或 program 无法闭合时，相应 cell=`unknown`，整体 blocked；
不得第二轮读取、换 URI/关键词、扩大 program 或用博客、issue comment、搜索摘要、模型记忆补足。

## Evidence, maturity and decision records

每个 K1-K4 恰有一条
`R51CandidateAssessment=(candidate_id,mechanism_identity,target_environment,release_or_platform_identity,
six_capability_cells,source_receipt_ordinals,version,source_origin,license_or_existing_platform_disposition,
security_posture,supply_chain,transitive_dependencies,upgrade_exit,authority_route,validation_route,
operational_cost,residual_unknowns,decision)`。这些是 ProjectControl comparison records，不是 Contract/platform facts。

- 每个 capability cell 只能 `pass`、`fail` 或 `unknown`，并引用 source receipt ordinals。`pass` 需要同一 exact
  version/environment 的 primary-source semantics 与完整 negative reasoning；API presence、marketing claim、单次
  example 或 absence of documented failure 不够。
- maturity 至少要求 supported stable release、maintainer/source identity、security reporting channel、license、
  target platform support、upgrade/exit 与 transitive dependencies 可解析；缺一项则 candidate `unknown`。
- `authority_route` 只能是 `tf00-technical-successor-eligible`、`blueprint-successor-required`、
  `external-dependency-review-required` 或 `remain-blocked`。K2/K3 在独立 dependency admission 前只能是
  `external-dependency-review-required`，整体保持 blocked。
- `fail` 只在 primary source 明确排除 requirement 或 requirements 形成可复核矛盾时使用。source 不可达、版本不清、
  receipt gap 或 bound 用尽一律 `unknown`。
- K4 只判断 precise Blueprint owner route；不得复制 r24 verifier、设计 new canonical helper 或让 TF00 反向定义 r24。

## Scope

1. 以 distinct r51 原子关闭 r49 F01-F04 与 r50 F05-F09，保持 r48/r49/r50 bytes 不变。
2. 冻结六项 bundle、K0-K4、mature-first/no-custom boundary、bounded target/source programs、两套 receipts、maturity/
   dependency fields、authority routes 与 mechanical decision rule。
3. plan review=`0/0/0` 后进入 environment authorization pending；只有 owner 授权 exact TargetReadEnvelope 且四个
   writable readers content-first 同步到 P2，才能冻结 target environment。随后进入 source authorization pending；
   只有 owner 授权 exact SourceAccessEnvelope 且四 readers 同步到 P4，才能进行 source reads。
4. assessment 只在 r51 与三个 external readers 写 records/status，不创建技术资产。结果经独立 assessment review 后
   进入 closeout authorization pending；owner 授权和 exact candidate review 均先于 accepted closeout transition。

## Non-goals

- 当前 P0 不探测 target、不读取 external source、不访问网络、不下载/install dependency、不运行 Python/compiler/
  tests/prototype/process/runtime/acquisition，不创建 scratch、observation、report 或 runtime evidence。
- 不创建或修改 `feasibility/**`、`spec/**`、`modules/**`、accepted r24/r26/r30/r48、frozen r49/r50、rejected
  r31-r47、existing untracked paths、locks、URL/Digest/retry policy 或 environment。
- 不设计 custom shim，不添加未冻结 candidate/corpus/program node，不把 K1-K3 failure/unknown 外推为市场穷尽。
- 不选择/adopt dependency，不批准 license/security/supply chain，不形成 public API、Contract、Gate/Evidence、
  Application、TF00 disposition/report、technology selection、compatibility 或 maturity。
- 不授权 local Commit、push、runtime retry、F3B3 或 BP05。`remain-blocked` 是完整且允许的结果。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、本计划与
  `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`。
- accepted r48 public-result schema closure；accepted r30/r26 ProjectControl；current selected accepted r24 Blueprint
  package，Blueprint Digest
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`。全部只读。
- frozen rejected r49/r50 仅作为 correction provenance；不是 semantic/authority input。
- `docs/REFERENCES.md` 只按 frozen Repository order 提供 K2/K3 locators；external projects/materials 始终是非权威
  candidate evidence。
- r31-r47 全部 rejected/excluded/non-input；其他 untracked review provenance 无 current link/presence requirement，
  不得被 r51 消费、修改、删除或暂存。

## Ownership, exact tuples and phase authority

完整 Repository candidate set 恰为六路径：

- writable: `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_DETERMINISTIC_CAPABILITY_ASSESSMENT_SUCCESSOR_R51.md`
- writable: `plans/README.md`
- writable: `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`
- writable: `STATUS.md`
- byte-identical rejected preservation only:
  `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_PRESOURCE_CAPABILITY_ASSESSMENT_SUCCESSOR_R49.md`
- byte-identical rejected preservation only:
  `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_COMPLETE_CAPABILITY_ASSESSMENT_SUCCESSOR_R50.md`

同一 writable boundary 只有一个 writer。其他 tracked/untracked paths 全部只读。四个 current readers 恰为 r51 与
三个 writable external readers；r49/r50 都不是 current readers。合法 phases 与 tokens 恰为以下九个：

| Phase ID | Exact tuple | Authority token | Allowed effect |
|---|---|---|---|
| P0 | `{r51, in_progress, plan_review, six-path-plan-ProjectControl}` | `r51-plan-review-v1` | 四 writable readers、两条 frozen preservation、静态检查与 independent plan review only |
| P1 | `{r51, ready, environment_authorization_pending, six-path-assessment-ProjectControl}` | `r51-environment-pending-v1` | 记录 plan review verdict并等待 owner；无 target probe、network 或 readers 外写入 |
| P2 | `{r51, in_progress, target_environment_freeze, six-path-assessment-ProjectControl}` | `r51-target-environment-read-v1` | exact authorized TargetReadEnvelope 内串行本机只读与四 reader records；network deny |
| P3 | `{r51, ready, source_authorization_pending, six-path-assessment-ProjectControl}` | `r51-source-pending-v1` | TargetEnvironment/target ledger frozen；记录 exact SourceAccessEnvelope 并等待 owner；无 source read |
| P4 | `{r51, in_progress, assessment_execution, six-path-assessment-ProjectControl}` | `r51-source-read-v1` | exact authorized finite source program、source ledger与四 reader records only |
| P5 | `{r51, in_progress, assessment_review, six-path-assessment-ProjectControl}` | `r51-assessment-review-v1` | network closed；frozen six-path working candidate 的 independent read-only review only |
| P6 | `{r51, ready, closeout_authorization_pending, six-path-closeout-ProjectControl}` | `r51-closeout-pending-v1` | 记录 assessment review=`0/0/0` 并等待 owner；禁止 stage/Commit/accepted claim |
| P7 | `{r51, in_progress, candidate_commit_review, six-path-closeout-ProjectControl}` | `r51-candidate-commit-v1` | owner 已精确授权后的 six-path stage/local candidate Commit 与 exact-Commit review only |
| P8 | `{r51, accepted, accepted_closeout, six-path-closeout-ProjectControl}` | `r51-accepted-closeout-v1` | candidate review=`0/0/0` 后的 four-reader closeout Commit 与 exact closeout review only |

每次 transition 必须 content-first：先验证 protected/rejected hashes 与前一 tuple，只修改四个 writable readers；四者
在 unstaged working tree 中都等于目标 tuple 后，机械验证 token、candidate set、phase inputs 与 prohibitions。任何
mixed tuple、missing token、staged transient state 或授权前 effect 立即 fail closed；旧 phase evidence 不复用。

P0 review=`0/0/0` 后只能进 P1。P1 无 exact TargetReadEnvelope owner authorization 时无限 pending；授权后先同步
P2，再执行 target program。P2 闭合后同步 P3；P3 无 exact SourceAccessEnvelope owner authorization 时无限 pending；
授权后先同步 P4，再执行 source program。P4 完整结束 network 后同步 P5。P5 review 非零则整体 reject；review=
`0/0/0` 后只同步 P6。P6 在 owner 未明确授权 exact six-path stage、一个 local candidate Commit、后继 four-reader
closeout stage/Commit 与两次 exact-Commit reviews 时无限 pending。授权后才能同步 P7、stage/Commit candidate 并 review；
candidate review 非零则整体 reject。只有 candidate review=`0/0/0` 才能 content-first 同步 P8、创建 closeout Commit；
P8 acceptance 仅在 exact closeout Commit review=`0/0/0` 后生效。任何 authorization 不隐含 push 或 technical work。

## 验证

### P0 plan candidate

- baseline HEAD/branch、three trees 与 actual paths；allowlisted candidate delta 恰为三个 tracked reader
  modifications、untracked frozen r49/r50 与 untracked r51，index empty。其他预存 untracked paths 保持 excluded、
  byte-identical 且不进入 candidate。三份 protected/frozen SHA-256 与上文一致。
- `git diff --check`，r49/r50/r51 分别 no-index check；regular UTF-8/LF/final LF、无 symlink/secret、四个新 links 可解析。
- 三个 external readers 只将 r48 称为 accepted predecessor、r49/r50 称为 rejected，并与 r51 一起只声明 P0 tuple；
  不存在第二个 active/current-only assertion。
- F01-F09、六 capability rows、K0-K4、S1-S6、P0-P8 与九个 token 各唯一完整；candidate path set 恰为六。

### P2-P5 environment and assessment candidate

- TargetReadEnvelope 在首次 target call 前、TargetEnvironment/target ledger 与 SourceAccessEnvelope 在首次 source
  read 前冻结；target commands 与 source nodes 各按连续 ordinal 串行一次。两套 receipts 无 gap，command/request/
  output/bytes/timeout/redirect/auth/write counters fail closed。
- K1-K4 每项恰一 assessment record；K1-K3 的 maturity、version/source/license/security/platform/dependency/exit
  fields 全部引用 source receipt ordinals；K4 有 precise authority route。K0 不伪装成 success candidate。
- 六项 capability 逐 cell 有 pass/fail/unknown 与 negative reasoning，覆盖 acquisition-return/register window、13-read
  drift、symlink/rename/hardlink/mount/namespace/ABA、loaded-image mismatch、自报 receipt、clock-domain/extension、
  unaudited descriptor/signal/wait/namespace/success effect 与 same-UID ambient access/revoke/cleanup。
- `technical-successor-eligible` 只由同一 K1-K3 的六 pass、closed authority 与 complete dependency admission 导出；
  K2/K3 尚需 dependency review、K4、任何 mixed/unknown/fail 均导出 blocked。custom 永不由 r51 解锁。

### P6-P8 closeout checks

- P6 owner authorization 前 index empty、无 Commit、无 accepted claim。授权必须逐项命名 six-path candidate stage、一个
  candidate Commit、four-reader closeout stage/Commit、两次 exact-Commit review，并明确不含 push。
- P7 staged paths 恰为六，r49/r50 staged blobs 等于 frozen hashes，四 reader exact P7 equality，无 unstaged tracked
  drift；staged diff check、links、encoding、protected hashes、negative claims 与 no-Git self-contained check 全通过。
- candidate Commit 的唯一 Parent 是 P0 baseline 后合法 current lineage，changed paths 恰为六。exact review 非
  `0/0/0` 时整体 rejected，不 amend、不进 P8。
- P8 closeout changed paths 恰为四个 readers，四者 exact P8 equality，r49/r50 与 candidate Commit byte-identical；
  exact closeout review 非 `0/0/0` 时 acceptance 不生效且不得 amend。

## 停止条件

- accepted inputs、r49/r50 frozen bytes、Scope/Non-goals、six-capability bundle、candidate/corpus/program bounds、phase
  tuple/token、writer/candidate set 或 target environment 实质漂移；停止并先建立 distinct indexed successor。
- P0/P1 出现 target probe 或 source/network；P2 超 TargetReadEnvelope 或出现 network；P3 出现 source read；P4 超
  SourceAccessEnvelope；任一 phase 出现 install、archive/binary、git clone、credential、Python/compiler/tests/
  prototype/runtime/acquisition、source/harness、scratch 或 allowlist 外写入。
- 任一 candidate 以 partial audit、process separation、pathname recheck、self-report、wall clock、representative test、
  单环境外推或跨 candidate 拼接满足 bundle；必须 blocked。
- K1-K3 不能在 frozen program/bounds 内全 pass，或 dependency/authority fields 不完整；保持 blocked，不扩大 reads、
  不进入 custom。K4 触及 r24 accepted authority时只返回 Blueprint owner。
- four-reader mixed phase、token/envelope/receipt 缺失、transient state staged、external side effect 未收敛、evidence
  identity 无效、review 任一非零 finding；当前 candidate 整体拒绝，禁止原位修补/amend，需 distinct indexed successor。
- TF00 report 任一 T1-T7 仍 unknown/fail；TF00/BP05 继续 blocked。r51 no-go 不能被误作 accepted report。

## Rollback

P0 未提交 correction rollback 只撤销 r51 与三个 external readers，并保留 frozen r49/r50 review evidence。任何 local
Commit 必须有 P6 的另行明确授权。已提交或被下游消费的错误 ProjectControl 以新的 indexed successor 修正，不
amend、不重写共享历史、不修改 accepted r48/frozen r49/r50/其他 immutable inputs。不恢复已耗尽 retry。

## 偏差与剩余风险

- P0 没有探测 target、读取 external primary sources 或验证 K1-K4；只冻结一个可审查、有限、确定的 assessment
  protocol。除 K0 外所有 capability cells 当前均为 `unknown`。
- K2/K3 只代表 bounded comparison，不证明 mature/applicable 或市场穷尽。固定 DAG 提高复现性，但也会将遗漏或
  upstream layout 变化保守地归为 `unknown`；扩大 program 必须建立新切片。
- same-UID closure 与 loaded-image attestation 可能需要更强 privilege/isolation，带来 entitlement、签名、部署、ABI、
  toolchain、运维与 portability 成本。platform presence 或 sandbox claim 不能自动证明 exact bundle。
- K4 很可能触及 r24 helper/acceptance authority；若 route 是 Blueprint successor，TF00 必须停止，不能把 verifier
  semantic copy 当作 Adapter 私有实现。
- 即使某 K1-K3 后续全 pass，r51 也只允许提出 technical/dependency successor，不解释历史 no-record cause、不恢复
  retry、不形成 TF00 report、BP05 input 或生产成熟度。
- 若所有 K1-K3 fail/unknown，F3B2、TF00 report 与 BP05 继续 blocked。下一决策只能是明确扩大 mature candidate
  scope 或返回 precise Blueprint owner；继续增加 launcher schema 不会改变 capability 可达性，只增加审查成本。
