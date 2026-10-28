# TF00 F3B2 transfer no-record caller launcher closed-projection capability assessment successor r54

## 状态

`ready`。P0 independent exact-plan review=`0 blocker / 0 major / 0 minor`。当前唯一 active tuple 是
`{r54, ready, environment_authorization_pending, nine-path-assessment-ProjectControl}`，authority token 是
`r54-environment-pending-v1`。当前 P1 只等待 repository owner 授权 exact TargetReadEnvelope；尚无该授权，不允许
target probe 或读取。也不授权 external
source/network、dependency retrieval/install、source/harness、Python/compiler/tests、prototype、runtime、acquisition、
retry、F3B3、BP05、stage、Commit 或 push。

Accepted r48 是唯一 accepted current launcher ProjectControl predecessor。r49-r53 均为 immutable rejected plan
candidates，不是 current readers、semantic inputs 或 capability evidence。r54 只消费历次 review findings 作为
correction requirements，并逐字保留五份 rejected plans 作为 Repository review evidence。

## Rejected candidates 与 correction closure

- frozen r49 SHA-256：`b48a77e787ceb832edd3207a1b6292a5865bf10e362b10f66b98d71b92f16324`；review=
  `0 blocker / 4 major / 0 minor`。
- frozen r50 SHA-256：`b7a14cc0b7bed741f512aa1c22b4e5f8ab5300635ee7e8853cdc4a64ca746cbf`；review=
  `1 blocker / 4 major / 0 minor`。
- frozen r51 SHA-256：`79d601c513a6c36d28d2363437bd55161cbfb68f2dc14b6c818785a4be506eae`；review=
  `0 blocker / 4 major / 0 minor`。
- frozen r52 SHA-256：`9b1502153328df3d04fb071638ea14154414452c8dfeac83280f802d5de7d286`；review=
  `2 blocker / 3 major / 0 minor`。
- frozen r53 SHA-256：`8b228da162515f7d7576c71aef653699e49c2873246a6b0d688ab6b2d53bb737`；review=
  `0 blocker / 2 major / 0 minor`。
- protected accepted r48 SHA-256：`0bc362345070a4361547ec9fdd5ba5b2f736c80f180f6d12d7bab5a45988c15a`。

这些 identities 只用于 preservation check，不形成 Veronica 领域事实、dependency 或 capability evidence。

| Finding | rejected candidate 缺口 | r54 correction |
|---|---|---|
| F01 | r49 external readers 同时声明两个“当前唯一” | r48 只称 accepted predecessor；r49-r53 只称 immutable rejected；四个 writable readers 只声明 r54 active tuple |
| F02 | r49 bundle 漏 interpreter audit 与 same-UID blockers | 六项同候选 atomic bundle；六项全 pass 前不得 eligible |
| F03 | r49 phases 无 exact tuple/token/content-first gates | P0-P8 九 tuple、九 token、entry/exit 与 four-reader equality |
| F04 | r49 discovery 不可复现且可错误解锁 custom | custom 完全排除；有限候选不外推市场穷尽 |
| F05 | r50 source deadline 在 P3/P4 间自引用 | 无 global absolute deadline；固定 node 与逐 node operation/cleanup cutoffs |
| F06 | r50 phase 数量冲突 | 本计划只使用 P0-P8 九 phases/tokens |
| F07 | r50 target reads 无调用/output bounds 与 ledger | 有序 TargetReadSpec、调用/bytes/cutoffs 与逐 invocation receipt |
| F08 | r50 source discovery 顺序不确定 | P3 冻结有限 DAG、URI/template、predecessor/rules，严格串行一次 |
| F09 | r50 accepted 先于 owner closeout authorization | P6 等待 owner；P7 review 通过后才进 P8 |
| F10 | r51 P5 看不到 evidence bytes | r54 自身保留完整 bounded target/source bytes、spans 与 receipts |
| F11 | r51 source timeout 不可审计 | start/cutoffs/terminal/cleanup/quiescence 全进入 receipt |
| F12 | r51 K1 可读后组合 | P3 冻结 exact K1 mechanism payload/binding；nodes/cells/route 强绑定 |
| F13 | r51 decision reduction 不闭合 | K4 route-only；closed enums、records 与 total first-match functions |
| F14 | r52 freeze Digest 把自身字段纳入 hash | payload bytes 不含 Digest；独立 Binding 只 hash decoded payload bytes |
| F15 | r52 failure cleanup 无 deadline | 每次调用启动时同时派生 operation cutoff 与 cleanup cutoff；所有 outcome 在 cleanup cutoff 前出 receipt，逾期 blocked |
| F16 | r52 target environment Digest 无构造 | exact ordered typed JSON payload、field records、独立 hash projection 与 Binding |
| F17 | r52 claim 可事后选 span/class 且 all-neutral 可 pass | P3 冻结 field-specific rules、node coverage 与 reduction；每 node 必分类，pass 需至少一个 support 且零 contradiction/error |
| F18 | r52 claim/maturity/cardinality domains 不闭合 | exact FieldId sets、EvidenceClass/ClaimVerdict/MaturityState domains、48 specs/records 与唯一性/equality constraints |
| F19 | r53 target stdout/stderr 没有 EOF/completeness 终态 | 每 stream 冻结 terminal domain 与 EOF timestamp；只有 operation cutoff 前完整 EOF 的 exit-0 receipt 可产出 field record |
| F20 | r53 candidate metadata 不是 claims 的唯一 projection | 八个 typed maturity result、严格 `MaturityProjection` equality、唯一 transitive cardinality 与 fail/unknown residual projection |

F01-F20 必须原子闭合。任一缺失都拒绝 r54；不得复用旧 review 或原位修改 rejected bytes。

## 已证明事实与权威边界

- accepted r48 已关闭 public-result schema、pipe-03 transport/cleanup separation、owner-scoped projection 与
  caller-final merge，但没有 accepted active launcher/source/harness/bootstrap/manifest 或十个 future Digests。
- accepted r24 `verify_candidate()` 的 unchanged API 接受 root path，并进行 13 次内部 path-based reads：第一次
  README、11 个 canonical members 和第二次 DECISIONS。当前没有 pre-armed descriptor receipt 或 authenticated-byte
  adapter。
- r48 在 `pre48_prefix_complete` 后、unit 48 与 verifier call 前固定
  `r24-verification-capability=unavailable-current-accepted-inputs`；ordinary success 当前不可达。
- accepted r30 将 audit hook 限定为 exact interpreter 已证明 events 的 defense in depth。reachable unaudited
  descriptor/signal/wait/namespace/success operation 使 capability unavailable；process separation 不是 hostile
  same-UID confinement。
- r48 记录 kernel-loaded interpreter bytes、CPython audit coverage 与 same-UID ambient capability 均未闭合；
  descriptor execution、image binding 与 cross-process monotonic cutoff 仍只是 declarative requirements。
- F3B2、TF00 report 与 BP05 继续 blocked；历史 no-record cause 是 `unknown`，retry 已耗尽，F3B3 无 writer。本
  assessment 不形成 Blueprint、Contract、Application、Gate/Evidence、dependency admission、technology selection、
  feasibility disposition或 maturity。

## 六项原子 capability bundle

r54 只判断一个 candidate direction 能否在同一 target environment、exact version、authority route 与 integration
boundary 内同时证明以下六项。ProjectControl labels 不形成公共 Schema 或平台 taxonomy。

| CapabilityFieldId | 必须证明的最小性质 | 必须 fail/unknown 的替代 |
|---|---|---|
| `prearmed-acquisition-registration` | 每个 acquisition 在 syscall 成功返回后、任何 signal/exception/cleanup 介入前进入唯一 generation/owner/cutoff/cleanup ledger；partial state 可 fail closed | Python callback、finally 补登记、事后枚举、异常文本 |
| `r24-internal-read-governance` | unchanged r24 verifier 的 13 次 reads 绑定同一 authenticated identity/exact bytes，覆盖 README、11 members、第二次 DECISIONS 与 reread consistency | 只验证 root、预先 Digest、增加 site name、运行后 path recheck |
| `kernel-loaded-image-binding` | kernel 实际加载 image 与 caller 认证 exact bytes/identity 相同，不依赖验证后的 pathname | pathname exec、open 后 path exec、descriptor exec 后再 hash、self-report |
| `cross-process-monotonic-cutoff` | caller、supervisor、child 使用同一 absolute cutoff domain，任何 phase 不延长 budget | wall clock、相对 timeout 拼接、日志 timestamp、新 budget |
| `complete-trusted-effect-containment` | exact interpreter 所有 reachable descriptor/signal/wait/namespace/success operations 均 audit/deny/mediate；缺口在 supplied code release 前 fail closed | restricted builtins、部分 audit list、代表性测试 |
| `same-uid-ambient-capability-closure` | untrusted child 不能借 same-UID authority 改变 trusted namespace/process/descriptor/signal/wait/receipt/publication/success；有 revoke/cleanup proof | process separation、约定、Python object restriction、child cooperation |

六项永远按同一 K1-K3 candidate evaluation，禁止跨 candidate 拼接。

## Frozen candidate inventory 与 mature-first boundary

| ID | Frozen direction | 固定 selection | Assessment role |
|---|---|---|---|
| `K0-retain-blocked` | r48 fail-closed guard | mandatory safe baseline | baseline only |
| `K1-apple-darwin-native-composition` | P3 冻结的 exact Apple/Darwin native composition | accepted r30 mature OS/privilege/native direction | 六项 record |
| `K2-quicksand` | Microsoft Quicksand latest stable release at cutoff | `docs/REFERENCES.md` Sandbox Engine 表第一个明确 local locator | 六项 record；dependency 独立治理 |
| `K3-boxlite` | BoxLite latest stable release at cutoff | 同表过滤 local/embeddable 后第二个 locator | 六项 record；dependency 独立治理 |
| `K4-r24-exact-byte-authority-route` | K1-K3 integration 是否改变 r24 identity/acceptance/authority | r48 adapter route | 三 subject route-only map，无 capability cells |

cutoff 是 `2026-09-06T00:00:00Z`；latest stable 是 official upstream non-prerelease 且 published timestamp 不晚于
cutoff 的最高 release。frozen program 无法唯一解析时是 unknown，不用 moving branch 替代。K2/K3 只代表 bounded
comparison，不证明 mature/applicable 或市场穷尽。custom、第二平台、第四 dependency candidate 或改排序均属新 Scope。

## Exact retained control payload model

所有 P2/P3 control payload 以
`R54RetainedControlBlock=(control_id,control_kind,decoded_byte_length,decoded_sha256,
encoding=base64-rfc4648-padded-no-whitespace,base64_byte_length,bytes_base64)` 写在 r54 末尾。本 tuple 的
`decoded_sha256` 只覆盖 decoded `bytes_base64`，不覆盖 tuple、Binding 或 Digest 字段，因此没有 self-reference。
control payload 必须是 UTF-8 JSON、无 BOM、单行、final LF，字段 order/type 由对应 schema 固定；未知/额外/重复 key
拒绝。每 block decoded bytes <=65536，全部 control bytes <=1048576，base64 characters <=1398120。

每个 payload 有独立
`R54ControlBinding=(binding_id,control_id,control_kind,decoded_byte_length,decoded_sha256)`；binding 不进入所绑定 payload。
P5 从 block 解码、重算 length/hash、按 schema parse，并核对 binding。缺 block/binding、hash mismatch 或 parse ambiguity
立即拒绝。所有 control/evidence blocks 均在 r54 单一路径，不依赖 cache/temp/Git。

## P1/P2 deterministic target freeze

### Target read program 与双 cutoff

P1 owner authorization 必须冻结 exact
`R54TargetReadEnvelope=(controller_identity,target_read_program,max_invocations=16,max_stdout_per_call=65536,
max_stderr_per_call=65536,max_total_output=524288,max_operation_ms=10000,max_cleanup_ms=5000,
write_policy=r54-readers-only,network_policy=deny)`。controller identity/version/Digest 必须证明可非阻塞观察、到 cutoff
停止等待并发出 receipt；不能满足则停在 P1。

`target_read_program` 是 1..16 个连续 ordinal 的
`R54TargetReadSpec=(ordinal,spec_id,absolute_command_path,exact_argv,expected_field_ids,
field_extraction_normalization_rules,operation_timeout_ms,cleanup_timeout_ms,stdout_limit,stderr_limit)`。durations 是 exact
positive integers，分别 <=10000/5000；streams <=65536。commands/argv/fields/rules/limits 在 P1 冻结。P2 不直接读
文件；installed-artifact facts 只能由已列 command bounded output 返回。严格按 ordinal 串行、每 spec 一次，无 shell
expansion、concurrency 或 retry。全部 `expected_field_ids` 必须恰好 partition
`os_product,os_version,os_build,architecture,sdk_identity,cpython_implementation,cpython_version,
filesystem_assumptions,process_model` 九项：每项全 program 恰出现一次，无 missing/duplicate/extra。

每次 invocation 开始时从同一 monotonic clock 一次性计算
`operation_cutoff_ns=start_ns+operation_timeout_ms*1000000` 与
`cleanup_cutoff_ns=operation_cutoff_ns+cleanup_timeout_ms*1000000`，之后不 rebase/extend。controller 在 operation
cutoff 前只做 launch/read/nonblocking wait；若没有 terminal outcome，立即标 `timeout`。随后只做 bounded
abort/close/nonblocking exact-PID reap，并在 cleanup cutoff 前无条件停止这些 calls、生成 receipt。禁止在 cutoff 后
阻塞 wait/close/kill；未收敛状态记录 `cleanup-timeout` 并停止 P2，不进入 P3。

每个 spec 恰有
`R54TargetReadReceipt=(ordinal,spec_id,start_ns,operation_cutoff_ns,operation_terminal_ns,cleanup_cutoff_ns,
receipt_ns,operation_status,cleanup_status,cleanup_action_receipts,process_state,stdout_terminal,stdout_eof_ns,
stderr_terminal,stderr_eof_ns,stdout_bytes,stderr_bytes,stdout_evidence_id,stderr_evidence_id,
target_field_record_ids,reason)`。domains：

- `operation_status = exit-0 | exit-nonzero | signal | timeout | launch-error`；所有值的 `operation_terminal_ns` 不晚于
  operation cutoff，timeout 使用 exact operation cutoff。
- `cleanup_status = settled | cleanup-timeout`；`receipt_ns <= cleanup_cutoff_ns`；process state 是 `not-started | reaped |
  unresolved`。settled 只配 not-started/reaped；cleanup-timeout 只配 unresolved。
- 每个 stream 的 terminal domain 恰为 `complete-eof | empty-eof | incomplete-cutoff | not-created`；`*_eof_ns`
  恰为 monotonic nonnegative integer 或 `none`。`complete-eof` 要求 stream 已创建、EOF 在 operation cutoff 前被 read
  endpoint 实际观察、`eof_ns <= operation_terminal_ns` 且 bytes 非空；`empty-eof` 要求相同 EOF 条件且 bytes 为空。
  `incomplete-cutoff` 表示 stream 已创建但 operation cutoff 或 frozen byte/output limit 到达时仍未观察 EOF；之后 cleanup
  中观察到 EOF 可记录实际 `eof_ns > operation_cutoff_ns`，但 terminal 不得升级。cleanup 主动关闭本地 read endpoint
  不是 EOF，`eof_ns=none`。`not-created` 只允许 launch 前该 stream endpoint 未创建，bytes 为空且 `eof_ns=none`。
- `exit-0` 当且仅当 exact PID 的 exit status 是 0、PID 已 reaped，stdout/stderr 均为 `complete-eof | empty-eof`，且两个
  EOF timestamps 都不晚于 operation cutoff；operation terminal 是 exact-PID exit 与两个 EOF events 的最大 timestamp。
  exact PID 已 exit 0 但任一 stream 在 operation cutoff 前未 EOF 时，operation_status 必须是 `timeout`，对应 stream
  保持 `incomplete-cutoff`。descendant 持 pipe、output 截断、cleanup 才关闭 endpoint 或 EOF 晚到都不能形成 exit-0。
- `cleanup_action_receipts` 是适用的 close/TERM/KILL/nonblocking-wait actions 的有序 tuple；每项是
  `(action_ordinal,action,start_ns,end_ns,result)`，times 不晚于 cleanup cutoff。未调用的 action 有 frozen
  `not-applicable` reason；不能用计划调用或 latch 代替实际 result。
- exit-nonzero/signal/timeout/launch-error、任一 stream 非 complete/empty EOF 或 cleanup-timeout 使相关 target fields
  unknown。任何 receipt late、gap、illegal tuple、output cap violation 或 unresolved process 停止 P2。

每个 nonempty stdout/stderr 都有完整 `R54RetainedEvidenceBlock`；empty stream 引用 exact empty digest。对 qualifying
exit-0/settled/reaped 且双 stream 在 operation cutoff 前 EOF 的 receipt，每个 expected field 恰有一条
`R54TargetFieldRecord=(record_id,field_id,receipt_ordinal,stream,evidence_id,start_byte,end_byte,span_sha256,
exact_utf8_text,normalization_rule,normalized_value)`，其中 stream 恰为 `stdout | stderr`，且只可引用同时满足
exit-0/settled/reaped、两个 stream 在 operation cutoff 前 complete/empty EOF 的 receipt。rule 必须等于 P1 spec；
span/Digest/value 在 P5 可重算。非 qualifying receipt 对其 expected fields 恰生成零条 record，对应 field 变为 unknown，
P2 不能构造 TargetEnvironment；没有完整 EOF 的 captured prefix 永远不能产出 TargetFieldRecord。

### TargetEnvironment payload 与 projection

Target environment payload 的 JSON keys 按以下顺序且恰好出现一次：
`schema,os_product,os_version,os_build,architecture,sdk_identity,cpython_implementation,cpython_version,
filesystem_assumptions,process_model,target_field_record_ids`。`schema` 必须是
`r54-target-environment-v1`；除 `target_field_record_ids` 是按上述 fact key 顺序对应的九个 unique string IDs array 外，其余
字段均为 nonempty UTF-8 JSON string；unknown、null、object、number 或额外 field 拒绝。每个 fact record 必须来自
上述完整 EOF 的 exit-0/settled/reaped receipt。

payload 本身不含 Digest。独立
`R54EnvironmentBinding=(environment_control_id,target_environment_digest)` 中 Digest 是 decoded exact payload bytes 的
SHA-256。P5 解码、parse、逐 field 回连 TargetFieldRecord 并重算 Digest。相同 fields 不能 rebind arbitrary Digest。
P2 完成且所有 receipts settled、environment block/binding 与 target evidence frozen 后才能进入 P3。

## P3 pre-read candidate freezes

K1 payload keys 按固定顺序且恰好一次：
`schema,candidate_id,target_environment_digest,mechanism_id,ordered_primitive_set,privilege_topology,
integration_boundary,required_entitlements,trust_boundaries,allowed_syscall_surface,excluded_fallbacks`。schema 是
`r54-k1-mechanism-freeze-v1`；candidate ID 固定 K1；scalar 为 nonempty strings，集合为有 ordinal 的 nonempty JSON
arrays，禁止 wildcard/latest/open extension。payload 不含 Digest；独立 ControlBinding 的 hash 是
`k1_pre_read_freeze_digest`。K1 nodes、48-rule subset、six cells 与 K4 subject 必须绑定该 Digest。

其中 `mechanism_id`/`integration_boundary` 是 nonempty strings；`ordered_primitive_set`、`privilege_topology`、
`required_entitlements`、`trust_boundaries`、`allowed_syscall_surface`、`excluded_fallbacks` 都是 nonempty、ordered、
unique JSON string arrays，并以 array ordinal 定义顺序。任何其他 type 拒绝。

K2/K3 各有 payload：
`schema,candidate_id,official_owner,exact_seed_uri,release_selection_rule,cutoff,integration_boundary,
excluded_fallbacks`。schema=`r54-dependency-locator-freeze-v1`；candidate/owner/URI/cutoff/nonempty arrays 精确，payload
不含 Digest；独立 bindings 分别产生 `k2_pre_read_freeze_digest`、`k3_pre_read_freeze_digest`。P4 只能按 rule 导出一个
exact release，不能换 project/seed/cutoff/boundary。三者统称 `pre_read_freeze_digest`。

其中 schema 之外的 `candidate_id`、`official_owner`、`exact_seed_uri`、`release_selection_rule`、`cutoff`、
`integration_boundary` 都是 nonempty strings，`excluded_fallbacks` 是 nonempty、ordered、unique JSON string array；
任何其他 type 拒绝。

## P3 closed claim-rule model

### Closed field sets and domains

- `CapabilityFieldId` 恰为上表六项。
- `MaturityFieldId` 恰为 `stable-release | maintainer-source | security-channel | license | target-platform |
  upgrade-exit | transitive-dependencies | supply-chain` 八项。
- `AuthorityFieldId` 恰为 `r24-authority-route` 一项。
- `ScalarFieldId` 恰为 `privileged-surface-count` 一项。
- `ClaimFieldClass = capability | maturity | authority-route | scalar`。
- `EvidenceClass = supporting | contradicting | neutral | error`。
- `ClaimVerdict = pass | fail | unknown`。
- `MaturityFieldState = pass | fail | unknown`，逐 maturity field 直接等于其唯一 ClaimVerdict。
- `CapabilityAggregate = capability-pass | capability-fail | capability-unknown`。
- `MaturityState = complete | incomplete`：八 maturity claims 全为 pass 才 complete，否则 incomplete。
- `DependencyAdmission = not-applicable | complete | review-required | rejected | unknown`。
- `AuthorityRoute = tf00-technical | blueprint-successor-required | unknown`。
- `CandidateOutcome = eligible | blueprint-route | dependency-route | remain-blocked`。
- `OverallDecision = technical-successor-eligible | remain-blocked`。
- `NextRoute = tf00-technical-successor | blueprint-successor | external-dependency-successor | none`。

### Exact typed maturity results

每个 maturity spec 在 P3 冻结下列唯一 result schema；所有 string 都是 nonempty UTF-8、没有前后空白。URI 是 absolute
HTTPS URI；SHA-256 是 64 个 lowercase hex；timestamp 是 canonical RFC3339 UTC `Z` 且不晚于 assessment cutoff。

- `stable-release` ->
  `StableReleaseResult=(release_identity,published_at_utc,prerelease)`；`prerelease` 必须是 JSON boolean `false`，release
  必须是 frozen selection rule 的唯一结果。
- `maintainer-source` ->
  `MaintainerSourceResult=(maintainer_identity,official_source_uri,source_revision_identity)`；三者由 official owner/source
  bytes 唯一导出。
- `security-channel` -> `SecurityChannelResult=(channel_uri,security_posture)`；`security_posture` 恰为 `documented`，URI
  必须是 official reporting/advisory channel。
- `license` -> `LicenseResult=(license_expression,license_source_uri,license_text_sha256)`；expression 使用 source 明示的
  canonical license expression，不能由 assessor 猜测。
- `target-platform` ->
  `TargetPlatformResult=(os_product,os_version,os_build,architecture,sdk_identity,support_status)`；前五项必须分别
  value-identical 于 TargetEnvironment 同名字段，`support_status` 恰为 `supported`。
- `upgrade-exit` ->
  `UpgradeExitResult=(upgrade_path_identity,exit_path_identity,compatibility_policy_identity)`。
- `transitive-dependencies` -> `TransitiveDependenciesResult=(ordered_dependencies)`；`ordered_dependencies` 是零个或多个
  `DependencyIdentity=(dependency_identity,version_constraint,source_identity)` 的 JSON array，按三个 string 的 ASCII tuple
  严格升序且 tuple unique。空 array 是已证明无 transitive dependency 的完整结果，不等于 unknown。
- `supply-chain` -> `SupplyChainResult=(artifact_identity,provenance_identity,integrity_identity)`；三者分别标识 exact
  distributable、official provenance 与验证该 artifact 的 integrity mechanism。

这些八种 object 的 keys 按 tuple 次序恰好出现一次，无 extra/duplicate/null。每个 ClaimEvaluationSpec 的
`field_result_schema` 必须 value-identical 于其 field/class 对应的本节 closed branch；capability 是 null-only、
authority-route 是两个 route enum、scalar 是下述 canonical unsigned decimal domain，禁止 candidate-specific extension。
maturity claim 只有 verdict=`pass` 时才有
对应 non-null typed result；fail/unknown 的 result 必须是 JSON null。一个字段不能借另一个字段的 result 或自由文本补值。

### Exact 48 specs and records

P3 必须冻结恰好 48 个 `R54ClaimEvaluationSpec`：K1-K3 x 六 capability=`18`；K1-K3 x 八 maturity=`24`；
K1-K3 x authority-route=`3`；K1-K3 x privileged-surface-count=`3`。每个 key `(candidate_id,field_class,field_id)`
唯一。spec payload keys 恰为
`schema,spec_id,candidate_id,pre_read_freeze_digest,field_class,field_id,ordered_node_ordinals,
extraction_rules,normalization_rule,classification_rule,field_result_schema,pass_rule,fail_rule,unknown_rule`；payload
不含 Digest，独立 ControlBinding 绑定 exact bytes。ordered node tuple 非空、unique，rules 非空且在 reads 前冻结。

`R54CoverageMatrix` 是 48 spec IDs、其 ordered node tuples 和全部 source node IDs 的 exact bidirectional projection：
每 spec 恰一行，每 node 至少映射一 spec，spec/node 两侧相等，无 missing/unmapped/extra。matrix payload 不含 Digest，
独立 binding 冻结 exact bytes。P4 不得修改 span extraction、normalization、classification、result schema 或 reduction。

每 spec 在 P4 恰生成一条且只能一条
`R54ClaimRecord=(spec_id,spec_binding_digest,candidate_id,field_class,field_id,ordered_node_ordinals,
node_evaluations,claim_verdict,field_result,evidence_spans,rationale)`。每个 ordered node 恰有一个同序
`NodeEvaluation=(node_ordinal,EvidenceClass,field_result_or_none,evidence_span_ids,rule_trace)`；EvidenceClass 与 result 必须
由 frozen rules 对完整 retained bytes 导出，P5 可重放。不能增加/省略/重复 node 或 claim。

`field_result` 是 closed tagged union：capability claim 永远为 null；maturity claim 只能是上述 field 对应 object 或 null；
authority-route 只能是 `tf00-technical | blueprint-successor-required | null`；scalar 只能是 canonical unsigned 64-bit
decimal string（`0` 或无 leading zero 的 `1..18446744073709551615`）或 null。每个 `NodeEvaluation` 同样受其 spec field
对应的 branch 限制；neutral/contradicting/error node 的 result 必须为 null。

每套 extraction/classification rules 都是对该 node 完整 decoded status/headers/body 的 total rule，不是对 assessor
先选 excerpt 的 rule；它必须返回全部匹配 spans、零匹配处置、EvidenceClass 与 typed result。`evidence_span_ids` 恰为全部
rule matches，禁止省略不利 match、只扫描 section、先选 span 再分类或把未匹配 body 默认为 supporting。每个 supporting
node 的 result 必须按 frozen `field_result_schema` 从全部 matches 唯一归一化；capability supporting node 例外且保持 null。

HTTP 3xx/4xx/5xx、connect/read/byte/cleanup error、timeout、incomplete body、missing raw headers/body、unexpected media/
encoding、skipped predecessor 一律 `error`。2xx complete textual response 或 complete local read 按 frozen rule 得到
supporting/contradicting/neutral/error。HEAD 2xx 只能在 spec rule 明确允许 header-only 时支持。每个 evidence span 是
`(evidence_id,start_byte,end_byte,span_sha256,exact_utf8_text_or_scalar)`，必须位于 complete decoded bytes。

每个 spec 的 `ClaimVerdict` 是同一 total first-match：

1. 任一 node `error`：`unknown`，record result=null。
2. 否则任一 node `contradicting`：`fail`，record result=null。
3. 否则没有 supporting node（包括 all-neutral）：`unknown`，record result=null。
4. 否则 capability claim：`pass`，record result=null。
5. 否则所有 supporting nodes 的 non-null result value-identical 且通过本 field frozen schema：`pass`，record result 等于
   该唯一 typed value。
6. 其余（包括 missing result、schema error 或 supporting result disagreement）：`unknown`，record result=null。

capability ClaimVerdict 直接成为 cell；maturity ClaimVerdict 直接成为 field state；authority-route claim 只有 pass 且
field result 非 null 时可输出对应 route，否则 route=`unknown`；scalar claim 只有 pass 且 field result 非 null 时输出其
unsigned 64-bit count，否则 count=unknown。P5 必须重算 48 records；opaque digest/摘要/self-report
不能支持 pass。

## P3/P4 finite source program and retained bytes

closed corpus 恰为：S1 Apple official platform；S2 The Open Group/POSIX official spec；S3 PSF official CPython；S4
Microsoft official Quicksand；S5 BoxLite official upstream；S6 current Repository accepted r24/r30/r48 与
`docs/REFERENCES.md`。S6 是 authority/locator source，不是 external capability proof。

P3 owner 必须冻结
`R54SourceAccessEnvelope=(reader_controller_identity,target_environment_digest,three_pre_read_freeze_digests,
source_program,coverage_matrix_digest,max_nodes=96,max_requests=96,max_bytes_per_node=262144,
max_total_source_bytes=8388608,max_operation_ms=15000,max_cleanup_ms=5000,host_allowlist,
redirect=deny,authentication=deny,write_policy=r54-readers-only)`。controller 必须支持 raw status/headers/body capture、
nonblocking cutoff/abort/quiescence；不能满足则停 P3。

source program 是连续 ordinal 1..96 的有限 DAG：
`R54SourceReadSpec=(ordinal,node_id,corpus_id,candidate_ids,pre_read_freeze_digests,claim_spec_ids,method,
exact_uri_or_template,bindings,predecessor_ordinals,uri_extraction_rule,expected_media,
operation_timeout_ms,cleanup_timeout_ms,node_byte_limit)`。root 用 exact URI；derived node 的 template、predecessors、
single-value rule 全冻结。每 node 必处理一次，严格 ordinal 串行；无 optional/concurrent/retry/free query/search/link
traversal/generated URL。method 只 HEAD/GET/LOCAL_READ。remote host 需 official allowlist；redirect 不 follow；固定
`Accept-Encoding: identity`；禁止 credential/cookie/write method/git clone/package manager/binary/archive/executable。

每 node start 时一次派生 operation/cleanup cutoffs，规则与 target 相同；operation timeout/error 后只做 bounded abort、
transport close、worker nonblocking reap，cleanup cutoff 前必须生成 receipt并停止 calls。每 node 恰有
`R54SourceReadReceipt=(ordinal,node_id,corpus_id,candidate_ids,pre_read_freeze_digests,claim_spec_ids,
requested_identity,resolved_identity,predecessor_ordinals,extracted_bindings,start_ns,operation_cutoff_ns,
operation_terminal_ns,cleanup_cutoff_ns,receipt_ns,
operation_status,cleanup_status,cleanup_action_receipts,transport_state,worker_state,http_or_local_status,header_bytes,body_bytes,body_complete,
header_digest,body_digest,header_evidence_id,body_evidence_id,reason)`。operation domain 是
`completed | timeout | connect-error | read-error | byte-limit | skipped-predecessor`；cleanup 是
`settled | cleanup-timeout`；transport 是 `not-opened | closed | unresolved`；worker 是
`not-applicable | reaped | unresolved`。所有 operation terminal <= operation cutoff、receipt <= cleanup cutoff；settled
要求 transport not-opened/closed 且 worker not-applicable/reaped。cleanup action receipts 使用与 target 相同的有序
`(action_ordinal,action,start_ns,end_ns,result)` schema，覆盖适用 abort/connection-close/worker-wait，全部不晚于 cleanup
cutoff。cleanup-timeout/unresolved 立即停止 P4，不进 P5。

request count 是 HEAD/GET receipts 且 <=96；remote exact raw status-line/headers/body 或 local bytes 受 combined node cap，
总 decoded bytes <=8388608。每个非空 target stream、remote raw headers、remote body 与 local payload 分别有一个
`R54RetainedEvidenceBlock=(evidence_id,producer_kind,producer_ordinal,media_type,decoded_byte_length,decoded_sha256,
encoding=base64-rfc4648-padded-no-whitespace,base64_byte_length,bytes_base64)`；empty 引用 exact empty digest。每 receipt
bytes/Digest 必须等于 decoded block。target <=524288、source <=8388608、combined decoded <=8912896、base64 chars
<=11883864。所有 negative/error bodies 同样保留；超 cap/incomplete/nontext 可留 captured prefix但不能支持 pass。

P4 完成所有 96 以内的 frozen nodes、所有 receipts settled、全部 bytes retained、48 claims 与后文 records 后，关闭并
证明 network/transport/process quiescent，才能进入 P5。这里没有 global absolute deadline；每个有限 node 有在开始时
可构造且覆盖 failure/cleanup 的双 cutoff。

## Dependency, candidate and total decision records

P3 冻结每个 K1-K3 恰一
`R54DependencyAdmissionRecord=(candidate_id,DependencyAdmission,accepted_record_identity_or_none,
repository_reader_hashes,rationale)`。K1 只能 not-applicable。K2/K3 只有 P3 前已存在并验证的 exact accepted dependency
record 才能 complete；当前没有时只能 review-required，external evidence 不能提升。每 record 在 P5 重验 current
Repository inputs；duplicate/drift 是 unknown。

K1-K3 各恰有
`R54CandidateAssessment=(candidate_id,mechanism_identity,pre_read_freeze_digest,target_environment_digest,
six_capability_claim_ids,capability_aggregate,eight_maturity_claim_ids,maturity_projection,maturity_state,
dependency_admission_record_id,authority_route_claim_id,privileged_surface_claim_id,residual_unknowns)`。其中：

- `pre_read_freeze_digest` 与 `target_environment_digest` 必须 value-identical 于该 candidate 的 frozen binding 与唯一
  EnvironmentBinding；six/eight claim IDs 分别按本计划 capability/maturity FieldId 顺序，且恰好引用该 candidate 的
  unique ClaimRecords；其余三个 record IDs 也必须引用该 candidate 的唯一 record，禁止重排或跨 candidate splice。
- `mechanism_identity` 是 string 或 null：K1 必须逐值等于 decoded K1 freeze 的 `mechanism_id`；K2/K3 在
  stable-release claim pass 时必须逐值等于其 `StableReleaseResult.release_identity`，否则必须为 null。不得另行填写。
- `R54MaturityProjection=(stable_release,maintainer_source,security_channel,license,target_platform,upgrade_exit,
  transitive_dependencies,supply_chain)`；八个成员依固定 FieldId 顺序逐值等于相应 unique ClaimRecord 的
  `field_result`，包括 fail/unknown 时的 null。projection 不允许额外 metadata、fallback 或摘要。
- `residual_unknowns` 恰为本 candidate 所有 verdict=`fail | unknown` 的
  `(field_class,field_id)` array，固定顺序是六 capability、八 maturity、authority-route、scalar 的上述声明顺序；
  pass 不得出现，fail/unknown 不得遗漏，禁止自由文本。

aggregate：六 pass=>capability-pass；任一 fail=>capability-fail；其余 capability-unknown。maturity state 按上述八项
唯一规则。相同 48 ClaimRecords 与 frozen controls 必须产生 value-identical CandidateAssessment；任何 metadata
不相等、缺失或额外字段均拒绝。K4 恰一
`R54K4AuthorityAssessment=(K1_route_claim_id,K2_route_claim_id,K3_route_claim_id)`，无 capability cells。K0 只保留 baseline。

对每个 K1-K3 按 first-match 计算 CandidateOutcome：

1. `capability_aggregate=capability-pass`、`maturity_state=complete`、`AuthorityRoute=tf00-technical`，且
   `DependencyAdmission=not-applicable|complete` => `eligible`。
2. `AuthorityRoute=blueprint-successor-required` 且 aggregate 不是 `capability-fail` => `blueprint-route`。
3. `capability_aggregate=capability-pass`、`maturity_state=complete`、`AuthorityRoute=tf00-technical`，且
   `DependencyAdmission=review-required|unknown` => `dependency-route`。
4. 其余全部 => `remain-blocked`。

精确 ascending preference key 是
`(blueprint_cost,third_party_cost,unknown_cell_count,stable_security_cost,transitive_count,
privileged_surface_count,candidate_id_ascii)`：blueprint cost=0 iff `AuthorityRoute=tf00-technical` else 1；third-party cost K1=0/K2-K3=1；
unknown count 从六 cells；stable_security cost=0 iff stable-release/security-channel claims are `pass` else 1；transitive count
在 transitive-dependencies claim pass 时恰等于其 `ordered_dependencies` array cardinality，否则是 unknown；privileged
count 恰等于 scalar claim 的 canonical decimal result 解码值，否则是 unknown；candidate ID 按 ASCII
bytes。`selectable-<outcome>` 集合精确定义为 CandidateOutcome 等于该 outcome 且两个 count 都非 unknown 的 candidates；
count unknown 的 candidate 保留其 CandidateOutcome，但不进入任何 selectable set。

Overall first-match：`selectable-eligible` 非空选 key 最小，`OverallDecision=technical-successor-eligible`、
`NextRoute=tf00-technical-successor`；否则 `selectable-blueprint-route` 非空选最小，
`OverallDecision=remain-blocked`、`NextRoute=blueprint-successor`；否则 `selectable-dependency-route` 非空选最小，
`OverallDecision=remain-blocked`、`NextRoute=external-dependency-successor`；否则 selected=K0、
`OverallDecision=remain-blocked`、`NextRoute=none`。输出唯一
`R54OverallAssessment=(three_candidate_outcomes,selected_candidate,overall_decision,next_route,preference_keys,
reduction_trace)`。next route 只指后继 ProjectControl owner，不授权任何 work。

## Scope, non-goals and authority

Scope：distinct r54 原子关闭 F01-F20；冻结 bundle、K0-K4、target/source programs、双 cutoffs、stream EOF terminals、
payload/bindings、48 claim specs/records、八项 typed maturity projection 与 dependency/K4/candidate/overall total
reductions；assessment 只写 r54 与三个 external readers。

Non-goals：当前 P0 不 probe/read/network，不运行 Python/compiler/tests/process/runtime/acquisition，不创建 scratch、
observation/report/source/harness；不修改 `feasibility/**`、`spec/**`、`modules/**`、accepted r24/r26/r30/r48、frozen
r49-r53、其他 untracked；不设计 custom、adopt dependency、形成 public API/Contract/Gate/Evidence/Application/TF00
report/maturity；不授权 Commit/push/retry/F3B3/BP05。remain-blocked 是完整结果。

Authority：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、本计划、TF00 main plan；accepted r48、r30/r26、current
accepted r24 tuple/Digest `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`；
`docs/REFERENCES.md` 只提供 K2/K3 locators。全部只读。rejected r49-r53 仅 correction provenance；r31-r47 与其他
untracked 都不是 input，无 link/presence requirement。

## Ownership and exact phases

完整 candidate set 恰为九路径：

- writable: `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CLOSED_PROJECTION_CAPABILITY_ASSESSMENT_SUCCESSOR_R54.md`
- writable: `plans/README.md`
- writable: `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`
- writable: `STATUS.md`
- byte-identical preservation:
  `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_PRESOURCE_CAPABILITY_ASSESSMENT_SUCCESSOR_R49.md`
- byte-identical preservation:
  `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_COMPLETE_CAPABILITY_ASSESSMENT_SUCCESSOR_R50.md`
- byte-identical preservation:
  `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_DETERMINISTIC_CAPABILITY_ASSESSMENT_SUCCESSOR_R51.md`
- byte-identical preservation:
  `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_AUDITABLE_CAPABILITY_ASSESSMENT_SUCCESSOR_R52.md`
- byte-identical preservation:
  `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_TOTAL_CAPABILITY_ASSESSMENT_SUCCESSOR_R53.md`

其他 paths 全部只读。四个 current readers 恰为 r54 与三个 external readers。

| Phase | Exact tuple | Token | Allowed effect |
|---|---|---|---|
| P0 | `{r54, in_progress, plan_review, nine-path-plan-ProjectControl}` | `r54-plan-review-v1` | 九路径 static candidate与 independent review only |
| P1 | `{r54, ready, environment_authorization_pending, nine-path-assessment-ProjectControl}` | `r54-environment-pending-v1` | 等 owner exact TargetReadEnvelope；无 probe/network |
| P2 | `{r54, in_progress, target_environment_freeze, nine-path-assessment-ProjectControl}` | `r54-target-read-v1` | authorized target program/control/evidence/receipts，network deny |
| P3 | `{r54, ready, source_authorization_pending, nine-path-assessment-ProjectControl}` | `r54-source-pending-v1` | freeze candidates/rules/source envelope并等 owner；无 source read |
| P4 | `{r54, in_progress, assessment_execution, nine-path-assessment-ProjectControl}` | `r54-source-read-v1` | authorized source program/evidence/claims/records only |
| P5 | `{r54, in_progress, assessment_review, nine-path-assessment-ProjectControl}` | `r54-assessment-review-v1` | network quiescent；retained-byte independent review only |
| P6 | `{r54, ready, closeout_authorization_pending, nine-path-closeout-ProjectControl}` | `r54-closeout-pending-v1` | review=0/0/0 后等 owner；禁止 stage/Commit/accepted claim |
| P7 | `{r54, in_progress, candidate_commit_review, nine-path-closeout-ProjectControl}` | `r54-candidate-commit-v1` | owner 精确授权后的 nine-path stage/Commit/exact review |
| P8 | `{r54, accepted, accepted_closeout, nine-path-closeout-ProjectControl}` | `r54-accepted-closeout-v1` | candidate review=0/0/0 后 four-reader closeout Commit/review |

transition 均 content-first：先核 hashes/前 tuple，只修改四 readers；四者 unstaged equality 后验证 token/path/input/
prohibition。mixed tuple、staged transient 或授权前 effect fail closed。P0 review=0/0/0 后只进 P1；P1 owner 授权后先
同步 P2 再 target reads；P2 全 settled 后进 P3；P3 owner 授权 exact candidates/rules/source envelope 后先同步 P4；
P4 全 settled/quiescent 后进 P5；review非零 reject，0/0/0 只进 P6。P6 等 owner 明确授权 nine-path candidate stage/
Commit/review 与后继 four-reader closeout stage/Commit/review；授权后进 P7。P7 review 非零 reject；0/0/0 后进 P8。
P8 acceptance 仅在 exact closeout Commit review=0/0/0 后生效。无授权隐含 push/technical work。

## Validation and stop conditions

P0：baseline HEAD/branch/three trees；allowlisted delta 是三个 tracked reader modifications、untracked frozen r49-r53 与
untracked r54，index empty；protected/frozen hashes一致。`git diff --check` 与 r49-r54 no-index checks；UTF-8/LF/final
LF、regular/no symlink/secret、local links。external readers 仅 r54 P0 active；F01-F20、六 capability、K0-K4、closed
field/result domains、P0-P8/tokens、九 paths 完整唯一。

P2-P5：envelopes/control payload/bindings在 calls 前 frozen；programs continuous/serial/once；operation/cleanup cutoff
arithmetic 与 receipt domains全重算；任何 late receipt、cleanup-timeout/unresolved、ledger/byte/output/request/rule gap
blocked。每个 target stream terminal/EOF timestamp、TargetEnvironment fields/Digest、three pre-read freezes、matrix、
48 specs/claims、raw evidence/spans/classes/verdicts/typed results、MaturityProjection、residual projection、dependency
records、three candidates/K4/overall total reduction全部从 retained bytes 重算。六项 negative
coverage 包含 acquisition-return window、13-read drift、path/inode/namespace/ABA、image mismatch、clock、unaudited
effect 与 same-UID ambient access/revoke/cleanup。K2/K3 无 accepted dependency record不能 eligible；custom永不解锁。

P6-P8：owner授权前 index empty/no Commit/no accepted claim。P7 staged paths 恰九，r49-r53 blobs等 frozen hashes，四
readers P7 equality、无 unstaged tracked drift；staged checks/no-Git通过。candidate Commit唯一 Parent 是 P0 baseline
合法 lineage，changed paths恰九；review非0拒绝不amend。P8只改四 readers，frozen plans不变；closeout review非0则
acceptance不生效且不amend。

停止：任何 authority/input/hash/scope/bundle/candidate/program/rule/domain/cutoff/path/phase drift；越 phase effect；任何
unbounded/blocking cleanup、late/missing receipt、unsettled side effect、payload/hash/span/classification不可重算、重复/
缺失 claim、all-neutral pass、K1/K2/K3 post-read rebind、同 records多结果、cross-candidate splice、partial audit、pathname
recheck、self-report、wall clock、representative test或单环境外推；review 非零。当前 candidate 整体拒绝，需 distinct
indexed successor。TF00任一T1-T7 unknown/fail则TF00/BP05继续 blocked；r54 no-go 不是 report。

Rollback：P0 未提交只撤 r54 与三个 readers，保留 frozen r49-r53。Commit 需 P6 owner授权；错误已提交状态用新
indexed successor，不 amend/rewrite accepted或frozen bytes，不恢复 retry。

## Deviations and remaining risks

P0 没有 target/source evidence，K1-K4 未验证，除 K0 外全部 unknown。固定 DAG/rules 与 256 KiB/node、8 MiB source
cap 会把遗漏/大页面/layout drift 保守归 unknown。control/evidence base64 最坏约 14 MiB，增加 review/storage cost，
但保证 P5/no-Git 自包含。双 cutoff 要求 controller 支持 nonblocking abort/reap/raw capture；若现有工具不支持，计划停在
P1/P3，不能自建绕过。same-UID/image binding 可能引入 entitlement、signing、deployment、ABI、toolchain与运维成本。
K4若需 Blueprint successor，TF00停止。任何 eligible 也只允许提出 successor，不解释历史 cause、不恢复 retry、不形成
TF00 report/BP05/production maturity。

## R54 retained control and evidence blocks

P0 本节为空。P2/P3/P4 只能按上述 schemas、ordinals 与 caps append exact blocks；禁止 external payload path、cache、
temp 或未绑定 bytes。当前没有 target/source evidence、control payload 或 capability pass claim。
