# TF00 F4 source-research execution prerequisite resolution

## 状态

`blocked`。当前唯一断言是：

`CurrentF4SourceResearchExecutionPrerequisite={f4-source-research-execution-prerequisite, blocked, delivery_plan_required, four-path-static-ProjectControl}; token=f4-source-research-execution-prerequisite-delivery-plan-required-v1`

这是 blocked F4 maturity/materiality resolution 之后的 execution prerequisite terminal handoff。它只判断普通、风险相称的
bounded local tooling 可作为 future research candidate，不预设必须建设 controller。blocked predecessor 已在 P0 后 immutable；
P1 exact candidate 已完成两份 independent review，terminal 四路径只做 static/exact-reread self-check 后停止。当前不授权
source/network、technical candidate、Python/tests/process、dependency、CUA/browser、F1、T5 disposition、stage、Commit 或 push。

`P1CandidateReviewState=passed; P1CandidateReviewCounts={slot1=0/0/0,slot2=0/0/0}; P1CandidateTerminalRoute=P2R`

本计划首轮两份 independent exact reviews 分别为 `0 blocker / 6 major / 0 minor` 与
`2 blocker / 4 major / 0 minor`，补充 audit=`2 blocker / 4 major / 0 minor`。它们确认 standard workflow 方向没有把
unknown 当 success，但发现 stale predecessor tuple、不可交付 success branch、selection/build 循环、不可判定 bound、
at-most-once reservation、sink cap、record identity、Commit 自引用及成熟候选比较越界。第二版两份 independent exact
re-reviews 分别为 `0 blocker / 2 major / 0 minor` 与 `1 blocker / 1 major / 0 minor`，有效去重=`1 blocker / 2 major /
0 minor`：P1 review publication 自引用，BoundaryRecord schema/encoding/evidence refs 不闭合，以及 attempt reservation
phase/node/index identity 不闭合。首轮与第二版均未进入 P1。第三版两份 independent exact re-reviews分别为
`0 blocker / 2 major / 0 minor`与`1 blocker / 1 major / 0 minor`，有效去重=`1 blocker / 2 major / 0 minor`：
candidate snapshot未绑定完整evidence bytes且schema不可唯一重建，attempt reservation/outcome/disposition schema与reducer
不闭合，第一条reread未被durable primary closure门控。第三版未进入P1；当时第四版corrected P0 candidate已冻结并进入
independent exact re-review。第四版两份independent exact re-reviews分别为
`1 blocker / 3 major / 0 minor`与`1 blocker / 0 major / 0 minor`，有效去重=`1 blocker / 3 major / 0 minor`：
unscoped terminal ledger invariant令第一条attempt不可达，无durable exit仍可归为failed，PrimarySourceClosure未绑定cleanup
evidence，且closure只门控reread reservation而可被reread disposition绕过。第四版未进入P1；第五版已逐项闭合four-checkpoint
lifecycle、no-exit reducer、two-stage root intent/binding、两phase cleanup/closure与all-reread admission。其首次frozen
re-review在final verdict前因cleanup manifest preimage与partial/unknown phase-progress findings主动中止，不形成可消费review
结果；后续pre-freeze audit又发现primary disposition缺durable basis。对应manifest、phase-advanceable predicate与
phase-specific disposition basis现已闭合。corrected P0 candidate 的两份 fresh independent exact re-reviews 已各自
=`0/0/0`，P0 已闭合；P1 按固定 evidence registry 与 reducer 发布唯一 boundary record candidate，两份 independent exact
candidate reviews 也各自=`0/0/0`。唯一 result=`standard-workflow-candidate`，因此本计划只进入 P2R blocked handoff；该
terminal transition 未经独立 review，不是 accepted input 或 source authority。

前序 [F4 Provider maturity and materiality resolution](TF00_F4_PROVIDER_MATURITY_MATERIALITY_RESOLUTION.md) 第十八版
三份原始 P0 reviews=`2/2/0`,`2/2/0`,`2/5/0`，有效去重=`3/7/0`。它在 P0 fail closed，P1/source access
从未启动；原 owner source-read authorization 从未生效，也不能转移到本计划或 future resolution。

## 问题与判断边界

第十八版把只读资料研究提升成必须具备持久 PID、跨中断 wait/reap、generic kernel deadline 与 self-receipting writer
的 execution protocol，但仓库没有对应可调用实现。这个事实证明第十八版不能执行，不证明 F4 source research 本身
必须建设一个 process supervisor。

本计划只回答：在明确放弃 cross-interruption success、generic supervisor 与 writer self-receipt 后，标准 bounded
workflow 是否足以支持一个新的 research-only resolution。若不足，本计划只路由到 distinct mature-solution comparison；
不比较、选择或实现 controller。无论结果为何，都不恢复 blocked predecessor、不访问 source、不形成 Provider/T5 结论。

## 适用输入

- 根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、
  `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`、本计划与 blocked predecessor。
- execution baseline 只在当前 writer/reviewer 的可见任务上下文临时锁定，不写入长期计划或 future input。
- predecessor 第十八版 reviewed Digest=
  `sha256:6779c6c5d36981a8c2785d779762aa17f1d4335202ad668f328d34f23e3a3992`，只标识 immutable rejected
  design evidence，不授权消费其中 protocol。
- 当前 host observation 只是描述性输入：macOS `26.6.2`、build `25G83`、Darwin `25.6.0`、`arm64`。
  future resolution 必须重核实际 shell/curl/tool identity；本计划不把 observation 提升为 runtime lock。
- F3B2 R54-R64 与 launchers 是不同 subject 的 rejected/blocked history，不是本计划架构、implementation 或 capability
  evidence；不得复用其代码或把其 finding 当作已自动闭合。

输入、Scope、Non-goal、record schema、reader set 或 reducer 实质变化时，立即停止，更新本计划后重新 review。

## Boundary source identity

为使 attempt、sink 与 root bounds 有封闭identity/cardinality，本计划自行发行仅用于future research boundary sizing和
reservation identity的`BoundarySourceNodeUniverse`。相同candidate/node字符串即使曾出现在blocked predecessor，也由
本计划重新声明，不继承predecessor的URL、TAG derivation、traversal、capture、receipt、controller、writer、review、
owner source-read authorization或maturity语义。

`BoundarySourceNodeUniverseCanonicalBytes`恰为下列单行UTF-8 JSON与紧随其后的一个LF；Digest不含code fence：

```json
{"universe_revision":"f4-boundary-source-node-universe-v1","candidates":["llama-cpp","ollama","localai","vllm","mlx-lm","llamafile"],"node_roles":[{"node_role":"release-metadata","source_kind":"api","url_binding_kind":"fixed"},{"node_role":"release-tag-ref","source_kind":"api","url_binding_kind":"derived-from-primary-release"},{"node_role":"readme","source_kind":"raw","url_binding_kind":"derived-from-primary-release"},{"node_role":"license","source_kind":"raw","url_binding_kind":"derived-from-primary-release"}],"ordered_node_ids":["source/llama-cpp/release-metadata","source/llama-cpp/release-tag-ref","source/llama-cpp/readme","source/llama-cpp/license","source/ollama/release-metadata","source/ollama/release-tag-ref","source/ollama/readme","source/ollama/license","source/localai/release-metadata","source/localai/release-tag-ref","source/localai/readme","source/localai/license","source/vllm/release-metadata","source/vllm/release-tag-ref","source/vllm/readme","source/vllm/license","source/mlx-lm/release-metadata","source/mlx-lm/release-tag-ref","source/mlx-lm/readme","source/mlx-lm/license","source/llamafile/release-metadata","source/llamafile/release-tag-ref","source/llamafile/readme","source/llamafile/license"],"ordered_expansion":"candidate-major-then-node-role","node_count":24,"api_node_count":12,"raw_node_count":12}
```

`BoundarySourceNodeUniverseSHA256=sha256:012b1a2d029eba4d9e900a33dd17e98d8a4b39b141d7c5599995a35cb153fe49`。该
universe只授权identity、cardinality、source kind和
URL-binding shape；不授权或定义actual URL/source access、TAG parsing、Provider qualification或technical/runtime
admission。future resolution若不能逐字锁定该revision、Digest和24个ordered node IDs，本execution prerequisite失效并
停止；不得仍消费24/24/48或capacity结论。

future source execution role使用独立closed enum
`SourcePhaseRole=primary-source-assessment|independent-source-reread`。它与本计划的Repository ProjectControl P0、P1、
P1E、P1U、P2R完全不同；这些ProjectControl phase值不得出现在reservation。当前计划不创建任何reservation。

本计划为消费本record的future F4 research固定唯一VCS-neutral
`source_execution_id=f4-provider-maturity-materiality-source-execution-v1`；所有后继resolution、task与recovery消费同一
attempt ledger，不得改名、增发identity或清空ledger来重置attempt budget。若future work不采用该identity与既有actual
ledger，就不能消费本execution prerequisite或执行source。future canonical resolution使用下列required-only closed records；每个
object的keys按显示顺序required-only，missing/extra/duplicate key或错误类型、enum、identity binding均令整个ledger
invalid并blocked，不得忽略坏record后继续。

`AttemptReservation` keys恰按顺序为`reservation_revision,source_execution_id,source_universe_revision,
source_universe_sha256,source_phase_role,node_id,attempt_index,reservation_id,resolved_url,resolved_url_sha256,
url_binding_kind,url_binding_ref,replay_of_attempt_index,state`。`attempt_index`与`replay_of_attempt_index`是canonical JSON
integer：只允许无`+`、无前导零、无fraction/exponent的base-10 lexical form；前者范围`1..48`，后者在primary固定为`0`、
在reread固定为对应primary attempt index。其余字段均为raw ASCII JSON string且不允许escape；revision、execution、
universe revision/Digest与phase/node逐字等于上文closed values，state恰为`reserved-may-have-started`。

`reservation_id=ar/<source_execution_id>/<attempt_index的canonical十进制>`。`resolved_url`最多2048 ASCII bytes，以
`https://`开头且不含userinfo、fragment、CR/LF；不做case、percent-encoding、path或trailing-slash normalization。
`resolved_url_sha256`匹配`sha256:[0-9a-f]{64}`，Digest domain恰为`resolved_url` string的raw ASCII bytes，不含JSON quotes或
LF。`url_binding_kind=fixed|derived-from-primary-release|replay-exact-primary`，`url_binding_ref`最多256 ASCII bytes且规则唯一：

- primary `release-metadata`：kind=`fixed`，ref=`source-input/<node_id>`，绑定future resolution预审的同node exact URL；
- primary `release-tag-ref|readme|license`：kind=`derived-from-primary-release`，ref=
  `tag-derivation/<candidate-id>/<same-candidate release-metadata primary attempt_index>`，且该primary release outcome必须success；
- reread任一eligible node：kind=`replay-exact-primary`，ref=`primary-reservation/<replay_of_attempt_index>`，并与该primary
  reservation的execution/universe/node/resolved URL/Digest逐字相等。

reservation唯一键同时为`(source_execution_id,source_phase_role,node_id)`、`(source_execution_id,attempt_index)`和
`reservation_id`。reservation append-only，不原位改成success/failure。

`AttemptOutcome` keys恰按顺序为`outcome_revision,source_execution_id,reservation_id,source_phase_role,node_id,
attempt_index,durable_exit_code,capture_state,validation_state,terminal_state`。除`attempt_index`与`durable_exit_code`外均为
raw ASCII strings；
`outcome_revision=f4-attempt-outcome-v1`，identity/phase/node/index必须逐字引用唯一reservation。`durable_exit_code`是
canonical integer `-1|0..255`，`-1`唯一表示无durable integer exit；`capture_state=complete|partial|unknown`，
`validation_state=valid|invalid|unknown`。terminal reducer按优先级唯一为：exit=`-1`时无条件
`terminal_state=unknown`；否则exit=`0`且capture=`complete`且validation=`valid`时`success`；否则已有durable exit
`0..255`且exit非零、capture=`partial`或validation=`invalid`任一成立时`failed`；其余为`unknown`。
terminal_state必须等于重算值。outcome唯一键为`(source_execution_id,reservation_id)`；missing、duplicate、orphan、identity
mismatch或conflicting outcome均令phase blocked，不能形成success set。

对primary `release-metadata` node，future resolution必须在phase entry前冻结自身TAG/derived-URL derivation rule与content-evidence
records；validation=`valid`只表示该rule当场确定产生一个durable valid TAG及该candidate三个exact derived URLs，`invalid`只表示当场
确定不能产生，任何缺失/冲突/不确定固定`unknown`。本execution record只固化该closed validation result和derived-node admission，
不保存或替代future resolution的body/TAG/SourceNote/quote evidence，也不据此形成source事实结论。

`phase-advanceable outcome`的唯一predicate是：schema-valid、durable exit为`0..255`、capture=`complete`、validation=
`valid|invalid`且terminal state为`success|failed`。capture=`partial`即使按上述node reducer形成`failed`，也只是可持久化的
phase-fatal失败事实；它与capture/
validation/terminal任一`unknown`都不得推进prefix或进入terminal ledger，outcome exact reread后立即令整个phase blocked。

`NodeDisposition` keys恰按顺序为`disposition_revision,source_execution_id,source_universe_revision,
source_universe_sha256,source_phase_role,node_id,state,reason,basis_ref,basis_sha256`，全部为raw ASCII strings；revision=
`f4-node-disposition-v1`、state=`not-attempted`，basis ref最多256 ASCII bytes，basis SHA逐字匹配`sha256:[0-9a-f]{64}`。
primary只允许derived node在same-candidate `release-metadata` primary outcome为phase-advanceable `failed`时使用reason=
`primary-release-not-successful`；basis ref恰为`outcome/<release-metadata reservation_id>`，basis SHA的Digest domain是该唯一outcome
canonical bytes。`release-metadata`不得在normal closure以disposition代替attempt。reread只允许非primary-success node使用reason=
`primary-not-successful`；basis ref恰为`primary-source-closure`，basis SHA绑定admission使用的PrimarySourceClosure canonical bytes。
任一basis missing/mismatch或primary release outcome为success/unknown都禁止disposition。disposition唯一键为
`(source_execution_id,source_phase_role,node_id)`。

上述三套node record均以显示key order、compact JSON、UTF-8无BOM/escape/额外whitespace及末尾一个LF作为canonical bytes，不含自身
Digest。全时invariants为：三个reservation唯一键无重复；同一`(source_execution_id,source_phase_role,node_id)`不得同时有
reservation与disposition；outcome只能唯一引用reservation；disposition不得伴随outcome；node/universe/execution/phase
identity必须有效。duplicate、两者并存、orphan/conflict、extra node或identity/universe drift在任何上下文都立即blocked。
primary success set只由schema-valid且terminal_state=`success`的primary outcomes按universe顺序唯一推导。

每个source phase entry先持久化唯一required-only `SourcePhaseRootIntent`。keys按顺序恰为
`root_intent_revision,source_execution_id,source_universe_revision,source_universe_sha256,source_phase_role,root_id,root_path,
intent_state`。revision=`f4-source-phase-root-intent-v1`，intent state固定`creation-intended`；root ID恰为
`capture-root/<source_execution_id>/<source_phase_role>`；root path是最多1024 bytes、不含CR/LF的raw ASCII absolute path，且
leaf当时不存在、parent是future resolution预审且不由本phase创建的当前user-owned mode0700 real directory，所有parent
components均非symlink。其余scalar均为上文closed/raw ASCII strings。intent按显示key order、compact JSON、UTF-8无BOM/
escape/额外whitespace及末尾一个LF形成canonical bytes，同execution/universe/phase只能有一条，一经持久化不得删除、替换
或原位修改。

intent经standard writer durable return、exact reread和schema/path/parent/leaf-absence重验后，才允许创建root并建立唯一
required-only `SourcePhaseRootBinding`。keys按顺序恰为
`root_binding_revision,source_execution_id,source_universe_revision,source_universe_sha256,source_phase_role,root_id,root_path,
root_intent_sha256,root_device,root_inode,root_state`。revision=`f4-source-phase-root-binding-v1`；identity/path必须逐字等于同phase
唯一intent，`root_intent_sha256`匹配`sha256:[0-9a-f]{64}`且Digest domain是intent canonical bytes；root path必须逐字等于
创建后的realpath。device/inode是canonical JSON integer `1..9223372036854775807`，state固定`created-empty-mode0700`；其余
scalar均为上文closed/raw ASCII strings。

phase entry顺序固定为选择当时不存在的task-local leaf -> 持久化并exact reread intent -> 以no-replace语义创建当前user拥有的
mode0700 real empty root -> 从actual `lstat`取得device/inode -> standard writer持久化binding -> exact reread并重验schema、
intent Digest、path、realpath、owner、mode、empty与device/inode。primary intent和binding必须先于该phase任何node record或
source action；reread在intent写入、root创建与binding写入前还必须先通过下述PrimarySourceClosure admission。binding按显示
key order、compact JSON、UTF-8无BOM/escape/额外whitespace及末尾一个LF形成canonical bytes，同execution/universe/phase只能
有一条，一经持久化不得删除、替换或原位修改。intent/create/binding write或reread unknown立即blocked；新task不得用既有
intent/binding恢复source，它们只为distinct recovery定位exact planned path与actual residue。intent未durable exact reread前禁止
mkdir；因此任一pre-intent失败都没有本phase创建的root residue。

每个sink及其所有parent components都必须位于该binding的exact root path内且不是symlink；每次source invocation前重验root
仍为同一device/inode、当前user、mode0700 real directory。任一mismatch立即blocked，不创建sink或调用source。下列四个
validity checkpoint都要求该phase唯一root binding schema-valid，且除terminal cleanup后的absence检查外actual root仍匹配binding。
所有node、root intent/binding、cleanup与closure records一经standard writer durable return并exact reread，就不得删除、替换或
原位修改；任一后续byte mutation都令整个source execution blocked。所有canonical records必须持久化在bound capture root及其
parent tree之外，capture root只允许future resolution在phase entry前冻结的exact relative-path sink allowlist；该allowlist必须
逐项落在B04/B07的kind、per-file与aggregate caps内。allowlist缺失、漂移或包含record path都禁止进入phase；本计划只冻结
shape/cardinality/cap要求，不预定义future source/projection文件布局。

ledger/task validity只在下列四个互斥checkpoint判断；source invocation正在同步执行时只是
`LivePreInvocationValidity`到`PostInvocationPendingOutcomeValidity`之间唯一允许的transition，不是可分配新record的
checkpoint。不能把closure规则用于初始或live窗口：

1. `AllocationPrefixValidity`：只在同一未中断source-phase task内且`k=0..23`时成立。令k为当前phase按24-node universe顺序已处理的prefix
   长度；前k个nodes各恰有一条valid disposition，或一条reservation加唯一phase-advanceable outcome；
   其余`24-k`个suffix nodes恰无该phase的reservation、outcome或disposition。没有outstanding reservation。primary允许
   k=0的empty initial prefix；reread还要求下述PrimarySourceClosure admission已先通过。
2. `LivePreInvocationValidity`：只允许从刚验证为valid的allocation prefix，在同一未中断writer task中为第`k+1`个node
   持久化一条attempt index=`T_before+1`的valid reservation并exact reread后成立。此时恰有这一条最新reservation可暂缺
   outcome；既有prefix全部terminal，当前node无disposition，后续suffix仍全部untouched，且绑定该reservation的source
   invocation尚未开始。该checkpoint只授权紧随的一次source invocation并随调用开始永久消费；调用前任何task boundary、
   interruption、timeout、额外record/action或第二个outstanding reservation使它永久失效。
3. `PostInvocationPendingOutcomeValidity`：只在上述唯一source invocation已返回同一未中断writer task、该reservation仍是唯一
   outstanding record且没有发生第二次source invocation时成立。它只授权B04所列bounded sink finalization、hash/parser/
   validator、quote extraction/UTF-8 encoding及其bounded stderr步骤，以及将其结果归约为唯一`AttemptOutcome`后的一次
   standard-writer持久化与exact reread；不得分配新index、
   写disposition、执行其他source或修改既有record。若调用已明确返回同一task且process与sinks状态可确定、但没有durable
   integer exit，该checkpoint只允许一次`durable_exit_code=-1`的failure-preservation outcome写入与exact reread，随后立即
   blocked，不能恢复checkpoint或推进prefix。若task/tool/host interruption使调用返回、process状态或sink finalization本身
   不确定，则该checkpoint不成立且不再授权任何record/action，立即blocked。唯一outcome exact reread且phase-advanceable后，
   才进入下一`AllocationPrefixValidity`或`TerminalLedgerValidity`；outcome非advanceable则blocked。
4. `TerminalLedgerValidity`：仅当k=24，24 nodes各恰有valid disposition或reservation+唯一phase-advanceable outcome，
   且没有outstanding/missing/conflicting record时成立。只有这个上下文要求全量terminal ledger；两者均缺或reservation缺outcome
   在closure、recovery或下一次allocation时blocked，但未触达suffix在valid prefix中不是错误。

令P、R、T分别为两个SourcePhaseRole与全局reservation counts。每次新reservation前从actual ledger重算并要求
`AllocationPrefixValidity=true`、`0<=P<=24`、`0<=R<=24`、`T=P+R<=48`、sorted attempt indices恰等于`1..T`且全时
invariants成立。下一reservation的attempt index只能是`T+1`；一经持久化便永久消耗，不能删除、复用或跳号。gap、
duplicate、orphan/conflict、universe drift或`T=48`停止新attempt；若下一个node合法形成disposition则不分配index，exact
reread后只把prefix推进一项。

primary正常闭合时，24 nodes各恰有一条reservation及phase-advanceable outcome，或一条不分配index的valid
NodeDisposition。independent reread eligibility恰为上文唯一推导的primary success set；R不得大于primary success count，
正常闭合时每个eligible node恰有一条reread reservation/outcome，每个non-eligible node恰有一条reread disposition。
失败、unknown或未启动的primary node禁止reread；reread不是failed/unknown attempt的retry。

达到`TerminalLedgerValidity`后、删除root前，必须持久化并exact reread唯一required-only
`SourcePhaseCleanupManifest`。keys按顺序恰为
`manifest_revision,source_execution_id,source_universe_revision,source_universe_sha256,source_phase_role,root_id,root_path,
root_device,root_inode,root_binding_sha256,ordered_entries,entry_count,regular_bytes`。revision=
`f4-source-phase-cleanup-manifest-v1`；root identity及`root_binding_sha256`必须逐字绑定同phase唯一RootBinding。
`ordered_entries`每项keys按顺序恰为`relative_path,byte_count,sha256`；relative path是1..512 raw ASCII bytes，不含TAB/CR/LF/
backslash，不以`/`开头且按`/`拆分后没有empty、`.`或`..`component；entries按relative path raw ASCII bytes严格递增且唯一。
`byte_count`是canonical JSON integer `0..262144`，`sha256`逐字匹配`sha256:[0-9a-f]{64}`。

manifest的`entry_count`与`regular_bytes`是canonical JSON integers，范围分别为`0..1760`与`0..67108864`，并逐项等于
ordered entries数量与byte_count之和。object required-only且使用显示key/item/array顺序、compact JSON、UTF-8无BOM/escape/
额外whitespace及末尾一个LF，不含自身Digest；同execution/universe/phase只能有一条，一经durable exact reread即immutable。
写入前和exact reread后都必须从actual root按closed allowlist重扫，逐path/type/size/content Digest与manifest相等；unexpected、
symlink/non-regular、root identity drift、cap/allowlist/Digest/count mismatch或scan/write/reread unknown都立即blocked，不开始cleanup。

随后normal source-phase closure必须持久化唯一required-only `SourcePhaseCleanupRecord`，keys按顺序恰为
`cleanup_revision,source_execution_id,source_universe_revision,source_universe_sha256,source_phase_role,root_id,root_path,
root_device,root_inode,root_binding_sha256,
pre_cleanup_entry_count,pre_cleanup_regular_bytes,pre_cleanup_manifest_sha256,cleanup_exit_code,post_cleanup_root_state,
cleanup_state`。revision=`f4-source-phase-cleanup-v1`；root ID/path/device/inode必须逐字等于同phase唯一root binding，
`root_binding_sha256`匹配`sha256:[0-9a-f]{64}`且Digest domain是该binding的canonical bytes；两个pre-cleanup counts必须逐字等于
同phase manifest，`pre_cleanup_manifest_sha256`匹配同一grammar且Digest domain是该manifest的canonical bytes。

`cleanup_exit_code`是canonical integer`-1|0..255`；post state=`absent|present|unknown`。cleanup reducer按优先级唯一为：exit=`-1`
或post=`unknown`时state=`unknown`；exit=`0`且post=`absent`时`absent-verified`；其他有durable exit或post=`present`时`failed`。
cleanup record的其余identity/Digest/state字段均为raw ASCII string并匹配上文closed values；object使用显示key order、compact
JSON、UTF-8无BOM/escape/额外whitespace与末尾一个LF，不含自身Digest。同execution/universe/phase只能有一条cleanup record。
normal closure只接受在`TerminalLedgerValidity`和cleanup manifest都exact reread后才持久化、schema-valid、binding/root identity、
manifest Digest/counts重算一致且state=`absent-verified`的record；manifest publication后禁止该phase任何新node record、sink或
source action，cleanup开始后只允许唯一cleanup record write/exact reread。unknown/failed/missing/duplicate、root identity/path
drift或Digest mismatch都blocked，不自动重做cleanup或启动新source。该record不声称generic process quiescence；它只在全部
本phase invocations已有durable exit的normal path证明该closed capture root当前absent。

第一条任何reread-phase record或action前必须持久化并exact reread唯一required-only `PrimarySourceClosure`。其keys按顺序恰为
`closure_revision,source_execution_id,source_universe_revision,source_universe_sha256,source_phase_role,
ordered_node_terminals,primary_reservation_count,primary_success_count,primary_ledger_sha256,
primary_cleanup_record_sha256,closure_state`；
`ordered_node_terminals`恰24项并按universe node顺序，每项keys恰为`node_id,terminal_kind,record_ref`。
`closure_revision=f4-primary-source-closure-v1`，phase固定`primary-source-assessment`，terminal kind=
`outcome|disposition`，closure state固定`complete`；outcome ref恰为`outcome/<reservation_id>`，disposition ref恰为
`disposition/<source_phase_role>/<node_id>`，并以closure的execution/phase逐字解析唯一NodeDisposition。
两个count是canonical JSON integer `0..24`；所有其他scalar是closed/raw ASCII string，全部SHA-256 fields均匹配
`sha256:[0-9a-f]{64}`。object required-only且使用显示key/array顺序、compact JSON、UTF-8无BOM/escape/额外whitespace与
末尾一个LF；同execution/universe只能有一条closure，一经durable exact reread即immutable。

`primary_ledger_sha256`的Digest domain是按24-node universe顺序连接的canonical record bytes：attempted node依次连接其
reservation行与唯一outcome行，not-attempted node连接其唯一disposition行；每行自带唯一LF，不加其他delimiter。
closure validity要求24个terminal refs逐字解析且互斥、所有outcome均phase-advanceable、每个primary disposition的release-outcome
basis可重算、ledger Digest/三唯一键/
indices/P count重算一致、success count与ordered primary success set一致；`primary_cleanup_record_sha256`必须绑定同一
execution/universe/primary role的唯一canonical cleanup record exact bytes，并经其持久manifest preimage重算为
`absent-verified`。任一missing、duplicate、
orphan、conflict、unknown、Digest/count mismatch或cleanup non-verified都禁止`closure_state=complete`。

reread admission predicate恰为：唯一closure=`complete`，closure canonical bytes exact reread通过，actual primary ledger与
primary cleanup record、manifest及其root binding/intent链重算仍与closure一致，且没有closure后新增或变更的primary record。该predicate
门控第一条及每一条reread root intent/create/binding、reservation、outcome、NodeDisposition、sink/post-processing、cleanup
manifest/record、`RereadSourceClosure` publication与source invocation；不能只在
第一条reservation检查。每条eligible reread必须一对一绑定同execution/universe/node、对应primary terminal success、primary
reservation index及exact resolved URL/Digest。closure write/reread outcome unknown或admission任一false/unknown都令source
phase blocked，不写任何reread record、不分配index；closure后禁止再写primary root/node/cleanup record。

reread normal terminal publication恰为唯一required-only `RereadSourceClosure`。keys按顺序恰为
`closure_revision,source_execution_id,source_universe_revision,source_universe_sha256,source_phase_role,
primary_source_closure_sha256,ordered_node_terminals,reread_reservation_count,reread_success_count,reread_ledger_sha256,
reread_cleanup_record_sha256,closure_state`。`ordered_node_terminals`恰24项并按universe node顺序，每项keys恰为
`node_id,terminal_kind,record_ref`；terminal kind/ref规则与PrimarySourceClosure相同。

revision=`f4-reread-source-closure-v1`，phase固定`independent-source-reread`，closure state固定`complete`；两个count均为canonical
JSON integer `0..24`，其余scalar是closed/raw ASCII strings，全部SHA-256 fields匹配`sha256:[0-9a-f]{64}`。
`primary_source_closure_sha256`的Digest domain是admission使用的immutable PrimarySourceClosure canonical bytes；
`reread_ledger_sha256`按24-node universe顺序、使用与primary ledger相同的reservation+outcome或disposition concatenation domain；
`reread_cleanup_record_sha256`绑定同execution/universe/reread role的唯一canonical cleanup record exact bytes。

RereadSourceClosure只有在admission仍为true、reread `TerminalLedgerValidity` exact reread、cleanup manifest、cleanup及其root binding/intent链重算为
`absent-verified`后才可写入并exact reread。closure validity还要求24个terminal refs逐字解析且互斥、所有outcome均
phase-advanceable、每个primary-success node恰有exact-replay reservation/outcome、每个non-success node恰有
binding同一PrimarySourceClosure Digest的`primary-not-successful` disposition、reread reservation count恰等于
PrimarySourceClosure的primary success count、reread
success count与actual successful outcomes一致，且合并primary+reread的sorted attempt indices恰为`1..P+R`。任一missing、
duplicate、orphan、conflict、admission false/unknown、Digest/count/index mismatch或cleanup non-verified都禁止complete。
object required-only且使用显示key/array顺序、compact JSON、UTF-8无BOM/escape/额外whitespace及末尾一个LF；同execution/universe
只能有一条，一经durable exact reread即immutable。该record本身就是reread phase terminal publication；其后禁止任何source-phase
record/action，不存在另一个未定义terminal record。

即使primary success count=`0`，也必须先通过同一PrimarySourceClosure admission，再按universe顺序为24个reread nodes各写
`primary-not-successful` disposition，达到reread `TerminalLedgerValidity`并完成自身SourcePhaseCleanupRecord后才可发布
RereadSourceClosure；该零success路径不创建reservation或执行source。

调用顺序固定为验证allocation prefix -> 构造唯一next reservation -> standard writer durable return -> exact reread并验证
live-pre-invocation schema/count/identity/URL binding -> 在仍连续的live窗口内最多一次source invocation -> 验证
post-invocation-pending-outcome checkpoint并完成唯一bounded hash/parser/validator/quote post-processing -> 持久化并exact reread
唯一outcome -> 重新进入下一
allocation prefix或terminal closure。任何新task/recovery读到reservation缺outcome都固定
`may-have-started/outcome-unknown`并blocked，不得使用旧live窗口调用source或分配next attempt。reservation write outcome
unknown时不得调用source；recovery若读到valid reservation则永久消耗，若未读到也终止原source phase。无exit、tool/task
interruption、host timeout、outcome write unknown或cleanup unknown令整个source phase blocked，不继续node、不进入reread、
不resume/retry/复用index。distinct recovery只处理actual canonical bytes、process/root residue，不执行source或补写success。

## Finite boundary record

P1 只形成一个`StandardWorkflowBoundaryRecord`。顶层object keys按顺序恰为
`record_revision,checks,result,limitations`；每个check object keys按顺序恰为
`check_id,state,evidence_refs,reason`；每个evidence object keys按顺序恰为`ref_id,assessment`。所有object均required-only，
missing/extra/duplicate key、错误类型或错误顺序都是schema error。`checks`是按下文B01-B08固定顺序的8项array；
`evidence_refs`是按下表固定成员与顺序的object array；`limitations`是固定string array。除array/object外，全部scalar只能是
下列ASCII JSON string枚举，禁止number、boolean、null、自由文本、反斜杠escape和等价`\u`编码：

- `record_revision=f4-standard-workflow-boundary-v1`；
- `state=positive|negative|unknown`；
- `assessment=supports|contradicts|missing-or-conflicting`；
- `reason=all-required-evidence-supports|at-least-one-required-evidence-contradicts|required-evidence-missing-or-conflicting`；
- `result=standard-workflow-candidate|enhanced-execution-comparison-required|execution-prerequisite-unknown`；
- `limitations`恰按顺序等于`projectcontrol-record-only`、`no-host-capability-or-runtime-proof`、
  `no-source-network-or-technical-execution-authority`、`technical-dependency-runtime-admission-false`、
  `no-cross-interruption-success`、`distinct-delivery-required-before-consumption`。

所有允许字符串本身即为closed enum；额外逐string hard cap为128 UTF-8 bytes，完整payload含末尾LF最多16384 bytes。
这里的`positive`只表示全部固定ProjectControl evidence refs直接支持且没有适用输入要求不兼容的更强保证；它不是host
capability或runtime proof。`negative`表示至少一个固定ref直接矛盾；目标缺失、重复、语义不直接、需要外推或互相冲突
固定`unknown`。机器检查只能验证grammar和reducer；每个ref的语义assessment仍必须由两名independent reviewers核对。

1. `B01-read-only-external-effects`：external actions 只有 anonymous、credential/proxy/cookie-free、redirect-denied 的
   read-only HTTPS GET；无 external write、package/artifact/model download 或 failed/unknown attempt retry。
2. `B02-count-and-time-bounds`：`primary-source-assessment`最多24个 attempts、`independent-source-reread`最多24个、
   合计最多48个；每 node 每 source phase role 最多一次。
   每次 curl 固定 `--connect-timeout 5 --max-time 20 --max-filesize 262144 --max-redirs 0`。attempt count 与 seconds
   是两个独立 bounds；standard route 不声明 generic phase wall-time supervisor。
3. `B03-durable-at-most-once-reservation`：每次 source 调用前先在 future canonical resolution 持久化唯一
   `AttemptReservation`；standard writer 返回且 exact reread并通过上述universe、phase role、三唯一键、连续index与URL
   binding验证后才可调用。reservation 一经出现就永久消耗该 node/source phase role attempt；中断、无 exit 或 write
   outcome unknown 都不得删除、复用或重发。新任务只能在reservation确定不存在且既有顺序证明source不可能先行时称
   `never-started`；其他不确定情况固定`may-have-started`并停止。任何independent reread record/action还必须通过上述
   durable PrimarySourceClosure admission predicate。
4. `B04-execution-time-sink-caps`：source shell 固定以
   `umask 077; set -f; ulimit -S -f 256 || exit 69; exec CURL_INVOCATION > META 2> STDERR`
   启动 curl；body、header、meta、stderr 四个 regular sinks 各有262144-byte kernel file limit，body 另受 curl
   max-filesize。future resolution 必须逐命令给 parser/validator/quote/hash 声明不大于262144 bytes的 RLIMIT 或
   bounded-pipe cap；每个 quote slice及其UTF-8 output各最多1024 bytes，两个对应stderr sinks各最多4096 bytes。
   cap setup failure、signal、overflow 或 partial bytes不能支撑 success。
5. `B05-no-cross-interruption-success`：source success 只消费同一同步调用返回的 durable integer exit、完整 bounded
   files 和随后完成的 hash/parser 检查。host tool timeout 只表示 observation failure，不证明 process termination；
   task interruption、无 exit、partial output 或 canonical write unknown 都令整个 phase blocked，原 phase永不 resume。
6. `B06-standard-writer-boundary`：canonical ProjectControl 修改只使用 standard writer、expected current bytes、exact
   reread、`git diff --check`与相关文档检查；不要求 writer 生成自指 receipt。unknown outcome 由 distinct recovery
   重读 actual bytes，不补写外观 success。future canonical plan 最大 bytes 固定为8388608，超限停止。
7. `B07-root-capacity-and-cleanup`：每 source phase role 一个由上述durable binding锁定的task-owned mode0700 temp root；
   所有sink逐项绑定该root且禁止symlink。每phase最多1760个 regular entries=
   `8 canary + 12 API nodes*11 files + 12 raw nodes*7 files + 384 quotes*4 files`。总regular-file bytes最多67108864，
   覆盖`(8+216)*262144 + 384*(1024+4096+1024+4096)=62652416`的closed sink上界。正常路径按closed allowlist
   检查、清理并核验absence。中断/no-exit/cleanup unknown
   不运行新的 source，不猜测 process quiescence或自动清理，必须由 distinct recovery 先处理 actual residue。
8. `B08-research-only-conclusion`：assessment 只形成 research-level 三值结果，固定 technical/dependency/runtime
   admission 均为 false；不进入 production、credential、不可逆操作、hostile child、daemon、multi-controller 或安全
   隔离边界。

`ref_id` registry固定如下。locator只由path、heading与heading内命名field/item组成，不使用会漂移的行号、Git identity或
未发行P1 record；locator在目标current bytes中不是恰一次、内容不直接涉及该check或彼此冲突时，assessment只能
`missing-or-conflicting`：

| ref_id | exact locator |
|---|---|
| `AGENTS:CHANGE_CONTROL` | `AGENTS.md` / `## 变更控制` |
| `AGENTS:EXTERNAL_DEPENDENCIES` | `AGENTS.md` / `## 外部依赖与协议` |
| `AGENTS:GIT_EXTERNAL_OPS` | `AGENTS.md` / `## Git 与外部操作` |
| `AGENTS:MATURITY` | `AGENTS.md` / `## 成熟度` |
| `PLAN:PREDECESSOR_NON_AUTHORITY` | 本计划 / `## 适用输入` / predecessor reviewed Digest bullet |
| `PLAN:SOURCE_IDENTITY` | 本计划 / `## Boundary source identity` / 完整section |
| `PLAN:B01` | 本计划 / `## Finite boundary record` / 唯一`B01-read-only-external-effects` numbered item |
| `PLAN:B02` | 本计划 / `## Finite boundary record` / 唯一`B02-count-and-time-bounds` numbered item |
| `PLAN:B03` | 本计划 / `## Finite boundary record` / 唯一`B03-durable-at-most-once-reservation` numbered item |
| `PLAN:B04` | 本计划 / `## Finite boundary record` / 唯一`B04-execution-time-sink-caps` numbered item |
| `PLAN:B05` | 本计划 / `## Finite boundary record` / 唯一`B05-no-cross-interruption-success` numbered item |
| `PLAN:B06` | 本计划 / `## Finite boundary record` / 唯一`B06-standard-writer-boundary` numbered item |
| `PLAN:B07` | 本计划 / `## Finite boundary record` / 唯一`B07-root-capacity-and-cleanup` numbered item |
| `PLAN:B08` | 本计划 / `## Finite boundary record` / 唯一`B08-research-only-conclusion` numbered item |
| `PLAN:NON_GOALS` | 本计划 / `## Non-goals` / 完整section |
| `PLAN:DELIVERY_PRECONDITION` | 本计划 / `## Reader 与所有权` / 唯一`DeliveryPrecondition` field |
| `PLAN:STOP_CONDITIONS` | 本计划 / `## 停止条件` / 完整section |
| `TF00:F4_EXEC_CURRENT` | 主TF00 / 唯一`### F4 source-research execution prerequisite resolution (2026-09-08)` section |
| `INDEX:F4_EXEC_CURRENT` | `plans/README.md` / 唯一`TF00-F4-SOURCE-RESEARCH-EXECUTION-PREREQUISITE` row |
| `STATUS:F4_EXEC_CURRENT` | `STATUS.md` / 唯一`TF00-F4-SOURCE-RESEARCH-EXECUTION-PREREQUISITE` row |

每个check的`evidence_refs`恰为下列ordered allowlist，writer不得增加、删除、替换或重排：

| check_id | exact ordered ref_id values |
|---|---|
| `B01-read-only-external-effects` | `PLAN:B01`, `PLAN:NON_GOALS`, `AGENTS:EXTERNAL_DEPENDENCIES`, `AGENTS:GIT_EXTERNAL_OPS` |
| `B02-count-and-time-bounds` | `PLAN:SOURCE_IDENTITY`, `PLAN:B02`, `PLAN:PREDECESSOR_NON_AUTHORITY` |
| `B03-durable-at-most-once-reservation` | `PLAN:SOURCE_IDENTITY`, `PLAN:B03`, `PLAN:STOP_CONDITIONS` |
| `B04-execution-time-sink-caps` | `PLAN:SOURCE_IDENTITY`, `PLAN:B04`, `PLAN:STOP_CONDITIONS` |
| `B05-no-cross-interruption-success` | `PLAN:SOURCE_IDENTITY`, `PLAN:B05`, `PLAN:STOP_CONDITIONS` |
| `B06-standard-writer-boundary` | `PLAN:B06`, `PLAN:DELIVERY_PRECONDITION`, `AGENTS:CHANGE_CONTROL` |
| `B07-root-capacity-and-cleanup` | `PLAN:SOURCE_IDENTITY`, `PLAN:B07`, `PLAN:STOP_CONDITIONS` |
| `B08-research-only-conclusion` | `PLAN:B08`, `PLAN:NON_GOALS`, `AGENTS:MATURITY`, `TF00:F4_EXEC_CURRENT`, `INDEX:F4_EXEC_CURRENT`, `STATUS:F4_EXEC_CURRENT` |

每个check的唯一reducer按顺序为：任一assessment=`contradicts`则state=`negative`且reason=
`at-least-one-required-evidence-contradicts`；否则任一assessment=`missing-or-conflicting`则state=`unknown`且reason=
`required-evidence-missing-or-conflicting`；否则全部固定refs=`supports`则state=`positive`且reason=
`all-required-evidence-supports`。record唯一total reducer按顺序为：任一check=`negative`，result=
`enhanced-execution-comparison-required`；否则任一check=`unknown`，result=`execution-prerequisite-unknown`；否则八项全部
=`positive`，result=`standard-workflow-candidate`。schema或canonical encoding invalid不是有效unknown record，保持P1、
修正并重新freeze/review，不进入terminal route。

P1以唯一`## P1 boundary record` heading下的JSON fenced block替换placeholder。payload是单行compact JSON：keys和arrays
严格使用上述顺序，colon/comma外无whitespace，UTF-8无BOM，所有enum逐字raw ASCII且末尾恰一个LF。opening fence是三个
backticks后紧接`json`和LF，closing fence是三个backticks和LF。record Digest只覆盖从`{`到`}`及紧随的唯一LF，不含
heading或fence。payload不得含自身、plan、snapshot、Git Commit或HEAD Digest；raw bytes不满足任一规则即schema error。

P1 record 以本计划中 heading `## P1 boundary record` 下的单一 canonical JSON code block 发布；P0 固定
`P1BoundaryRecordState=not-issued`，不得预填 result。record 本身不含自身、plan、snapshot 或 Git Commit hash。P1 candidate
四个 current readers 先共同记录 `P1CandidateReviewState=pending`、`P1CandidateReviewCounts=null`、
`P1CandidateTerminalRoute=null`；三个摘要 readers 另只记录 `record_revision`、result 与
`SHA-256(exact canonical JSON bytes)`，不得预填 review verdict。

candidate exact reread 后只在 writer/reviewer 任务上下文形成required-only `P1CandidateSnapshot` JSON。顶层keys按顺序恰为
`snapshot_revision,source_tuple,source_token,boundary_record_sha256,candidate_paths,context_paths`；两个path arrays的item keys
按顺序恰为`path,sha256`。`candidate_paths`恰按本计划、主TF00、`plans/README.md`、`STATUS.md`的顺序保存四项；
`context_paths`恰按根`AGENTS.md`、blocked predecessor的顺序保存两项。六个path字符串均为从repository root开始的exact
ASCII relative path；Digest string恰匹配`sha256:[0-9a-f]{64}`。

`snapshot_revision=p1-boundary-candidate-v2`；`source_tuple`与`source_token`逐字等于本计划P1定义；
`boundary_record_sha256`匹配同一candidate record exact bytes。所有object required-only，missing/extra/duplicate key、错误
类型/顺序/path/count/hash lexical form都是snapshot schema error。snapshot使用上述key/item/array顺序形成ASCII单行compact
JSON与末尾一个LF，无BOM、escape或额外whitespace；snapshot Digest覆盖该JSON行及末尾LF且不写回candidate或snapshot。

两名independent reviewers必须各自重算同一个snapshot Digest、四个candidate hashes与两个context hashes，并分别返回
`{slot=1|2,blocker_count,major_count,minor_count,findings}`；slot只表示两个独立结果位置，不保存人员、task或Git identity。
任一六路径漂移、snapshot/record Digest不一致、review未完成或finding非零都禁止terminal transition；修正后的四candidate
paths是新candidate，必须连同当时两个context paths重新freeze与全量review，旧review不覆盖新bytes。

只有两份 reviews 各自=`0/0/0`后，才允许一次 terminal record-only transition 在本计划发布required-only
`P1CandidateReviewSummary`。其keys按顺序恰为`summary_revision,reviewed_snapshot_sha256,reviewed_candidate_paths,
reviewed_context_paths,boundary_record_sha256,review_counts,selected_terminal_route,review_scope,
terminal_bytes_independently_reviewed,delivery_precondition`。两个reviewed path arrays必须逐项等于snapshot内对应arrays；
review counts恰按slot 1、2保存两项，item keys按顺序恰为`slot,blocker_count,major_count,minor_count`且四值分别为
`1|2,0,0,0`。

summary revision固定`p1-boundary-candidate-review-summary-v1`；两个Digest fields均匹配`sha256:[0-9a-f]{64}`；route恰为
`P1E|P1U|P2R`并与record result reducer一致；review scope固定`candidate-four-path-and-context-two-path`；
`terminal_bytes_independently_reviewed`是JSON boolean `false`，delivery precondition固定string `blocked`。summary按显示key/
array order形成compact JSON、UTF-8无BOM/escape/额外whitespace与末尾一个LF；missing/extra/duplicate key、错误type/order/value
或snapshot/path/Digest/count/route mismatch都禁止terminal transition。summary不含自身、terminal plan或Git Digest，也不保存
不存在的finding。三个摘要 readers 同步前一 candidate snapshot Digest、record Digest、两份 raw counts、route、
terminal canonical-plan Digest 与 `terminal_bytes_independently_reviewed=false`。terminal plan 不记录自身 Digest，任何 reader
不记录自身 Digest。terminal 四路径只做提交者 static/exact-reread self-check，结果留在任务上下文而不回写；future consumer
必须同时锁定 delivered plan bytes 与 record Digest，不能把 reader 摘要、candidate review或terminal self-check当成交付。

`standard-workflow-candidate`刻意放弃第十八版无法兑现的更强主张，换取与只读 research 风险相称且可实际执行的标准
边界。它不降低 URL/body/quote evidence binding；future resolution 仍须纠正第十八轮七个文档 Major 并从 P0 重审。

`enhanced-execution-comparison-required`只允许 future distinct plan 冻结有限 mature candidate shortlist，并比较来源、
license、安全、升级/退出、API、运维与能力。当前未安装/未锁定不等于候选不满足；只有 future comparison 证明成熟候选
存在实质缺口，才可提出 thin adapter/custom。当前计划不选择 implementation、不创建 technical path、不运行 prototype。

## P1 boundary record

```json
{"record_revision":"f4-standard-workflow-boundary-v1","checks":[{"check_id":"B01-read-only-external-effects","state":"positive","evidence_refs":[{"ref_id":"PLAN:B01","assessment":"supports"},{"ref_id":"PLAN:NON_GOALS","assessment":"supports"},{"ref_id":"AGENTS:EXTERNAL_DEPENDENCIES","assessment":"supports"},{"ref_id":"AGENTS:GIT_EXTERNAL_OPS","assessment":"supports"}],"reason":"all-required-evidence-supports"},{"check_id":"B02-count-and-time-bounds","state":"positive","evidence_refs":[{"ref_id":"PLAN:SOURCE_IDENTITY","assessment":"supports"},{"ref_id":"PLAN:B02","assessment":"supports"},{"ref_id":"PLAN:PREDECESSOR_NON_AUTHORITY","assessment":"supports"}],"reason":"all-required-evidence-supports"},{"check_id":"B03-durable-at-most-once-reservation","state":"positive","evidence_refs":[{"ref_id":"PLAN:SOURCE_IDENTITY","assessment":"supports"},{"ref_id":"PLAN:B03","assessment":"supports"},{"ref_id":"PLAN:STOP_CONDITIONS","assessment":"supports"}],"reason":"all-required-evidence-supports"},{"check_id":"B04-execution-time-sink-caps","state":"positive","evidence_refs":[{"ref_id":"PLAN:SOURCE_IDENTITY","assessment":"supports"},{"ref_id":"PLAN:B04","assessment":"supports"},{"ref_id":"PLAN:STOP_CONDITIONS","assessment":"supports"}],"reason":"all-required-evidence-supports"},{"check_id":"B05-no-cross-interruption-success","state":"positive","evidence_refs":[{"ref_id":"PLAN:SOURCE_IDENTITY","assessment":"supports"},{"ref_id":"PLAN:B05","assessment":"supports"},{"ref_id":"PLAN:STOP_CONDITIONS","assessment":"supports"}],"reason":"all-required-evidence-supports"},{"check_id":"B06-standard-writer-boundary","state":"positive","evidence_refs":[{"ref_id":"PLAN:B06","assessment":"supports"},{"ref_id":"PLAN:DELIVERY_PRECONDITION","assessment":"supports"},{"ref_id":"AGENTS:CHANGE_CONTROL","assessment":"supports"}],"reason":"all-required-evidence-supports"},{"check_id":"B07-root-capacity-and-cleanup","state":"positive","evidence_refs":[{"ref_id":"PLAN:SOURCE_IDENTITY","assessment":"supports"},{"ref_id":"PLAN:B07","assessment":"supports"},{"ref_id":"PLAN:STOP_CONDITIONS","assessment":"supports"}],"reason":"all-required-evidence-supports"},{"check_id":"B08-research-only-conclusion","state":"positive","evidence_refs":[{"ref_id":"PLAN:B08","assessment":"supports"},{"ref_id":"PLAN:NON_GOALS","assessment":"supports"},{"ref_id":"AGENTS:MATURITY","assessment":"supports"},{"ref_id":"TF00:F4_EXEC_CURRENT","assessment":"supports"},{"ref_id":"INDEX:F4_EXEC_CURRENT","assessment":"supports"},{"ref_id":"STATUS:F4_EXEC_CURRENT","assessment":"supports"}],"reason":"all-required-evidence-supports"}],"result":"standard-workflow-candidate","limitations":["projectcontrol-record-only","no-host-capability-or-runtime-proof","no-source-network-or-technical-execution-authority","technical-dependency-runtime-admission-false","no-cross-interruption-success","distinct-delivery-required-before-consumption"]}
```

## P1 candidate review summary

```json
{"summary_revision":"p1-boundary-candidate-review-summary-v1","reviewed_snapshot_sha256":"sha256:dd93f205e2c16d288f72fac677ac3e03a4675fa7cc9c9f542f99f2293f8b980b","reviewed_candidate_paths":[{"path":"plans/TF00_F4_SOURCE_RESEARCH_EXECUTION_PREREQUISITE.md","sha256":"sha256:cd295fcd3a5bc4f0e2d74b260512f18b4eaf8bf05db68bdf873b112d034800af"},{"path":"plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md","sha256":"sha256:d18fa15ceea768fd9fa12a1f52c2a5367f697d96a197cc9e5d269d9f260cf9e4"},{"path":"plans/README.md","sha256":"sha256:5bf4aaa7322f812a18a5160ce346e0965db2a83f9380745dd07b6d0f0e92bdbc"},{"path":"STATUS.md","sha256":"sha256:90ffa93faf7530528f1667d0e9bdab622c4895804127a5ac7d81706fbb956744"}],"reviewed_context_paths":[{"path":"AGENTS.md","sha256":"sha256:2ea9f7d9c251973ef727547a93a3bac1538e654f2df2f511c0c54a2564ed16a4"},{"path":"plans/TF00_F4_PROVIDER_MATURITY_MATERIALITY_RESOLUTION.md","sha256":"sha256:c5d166304f3afb8db6a554c940b3a3ec415f4a3ce27a650149e09cc66f91c8eb"}],"boundary_record_sha256":"sha256:718e80d2661bcba465f75fd4b610baf8eab53d31e704bae16f967c15dabff2f1","review_counts":[{"slot":1,"blocker_count":0,"major_count":0,"minor_count":0},{"slot":2,"blocker_count":0,"major_count":0,"minor_count":0}],"selected_terminal_route":"P2R","review_scope":"candidate-four-path-and-context-two-path","terminal_bytes_independently_reviewed":false,"delivery_precondition":"blocked"}
```

## Scope

- 将第十八版 predecessor 按非零 review 终止为 P0 blocked，并在四个原 readers 记录 `3/7/0` 与零 source attempts。
- 索引本 execution prerequisite，冻结 B01-B08、current-plan-owned 24-node boundary universe、source phase/attempt identity、
  required-only record grammar、fixed evidence registry/allowlists、total reducer、candidate-review/terminal publication、reader
  model、阶段与 delivery boundary。
- 本计划 exact P0 candidate 由两名未参与 writer 者分别 review；任一 finding 非零都 fail closed，corrected bytes重审。
- 仅在 corrected P0 两份 reviews 各自=`0/0/0`后，才允许 P1 用当前 ProjectControl text 形成一次 boundary record；
  不执行 host probe、Python/tests/process、source/network 或 technical candidate。
- P1 candidate exact record 与四个 current reader bytes 由两名未参与 writer 者分别 review=`0/0/0`后，只以引用前一
  candidate hashes/counts的record-only transition进入下述 terminal blocked handoff；terminal bytes明确未被独立review，
  本计划不声称 accepted 或可由 future resolution直接消费。

## Non-goals

- 不修复、resume或执行 blocked predecessor；不继承其 owner source-read authorization。
- 不访问六产品 source，不运行 curl source request，不生成 SourceNote/QuoteRange/PredicateRecord/assessment result。
- 不比较、选择、创建或测试 controller、host API adapter、third-party library、Python adapter或native binary。
- 不选择 Provider/model/SDK/framework，不形成 maturity/materiality、technical/dependency/runtime admission 或 T5 结论。
- 不修改 F1/F2/F3、`feasibility/**`、`spec/**`、`modules/**`或其他用户 tracked/untracked work。
- 不 push/PR/deploy/外部发布/生产写入；本计划不 stage 或 Commit，local Commit只可由 future distinct delivery plan
  在 owner另行明确授权后执行。

## Reader 与所有权

P0 唯一 writable paths 恰为：

- `plans/TF00_F4_SOURCE_RESEARCH_EXECUTION_PREREQUISITE.md`
- `plans/TF00_F4_PROVIDER_MATURITY_MATERIALITY_RESOLUTION.md`
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`
- `plans/README.md`
- `STATUS.md`

blocked predecessor 在 P0 只改成 timeless successor identity，不复制会漂移的 successor phase tuple；P0 corrected review
闭合后它立即 immutable。P1 及所有 terminal transition 的 current reader set 恰为本计划、主 TF00、`plans/README.md`
与 `STATUS.md` 四路径；四者每阶段同步同一 tuple/token，predecessor 不属于 current reader set。其他路径全部只读。

当前还有
`DeliveryPrecondition={state=blocked,reason=current-inputs-and-recursive-link-targets-not-all-in-HEAD,effect=terminal-handoff-only}`。
本计划、blocked predecessor、F4 readiness及current readers引用的部分targets当前不全在HEAD；本计划不能形成自包含
accepted input，也不得把working-tree review当成交付。

## 阶段

1. P0 current tuple/token 使用本计划“状态”值；五个 writable paths 静态检查，两份 corrected exact reviews各自`0/0/0`。
2. P0F tuple与token保持P0值。任一 review 非零时记录原始 counts/findings，修正仍在P0且全部重审，不进入P1。
3. P1 tuple=`{f4-source-research-execution-prerequisite, in_progress, standard_workflow_boundary_assessment, four-path-static-ProjectControl}`；
   token=`f4-source-research-execution-prerequisite-boundary-assessment-v1`。只发布一次 exact record，四reader先固定
   `review=pending/counts=null/route=null`，再在任务上下文freeze snapshot并review；不执行source/probe。
4. P1E tuple=`{f4-source-research-execution-prerequisite, blocked, enhanced_execution_comparison_required, four-path-static-ProjectControl}`；
   token=`f4-source-research-execution-prerequisite-enhanced-comparison-required-v1`。result为对应值且candidate reviews均`0/0/0`
   时以terminal record-only transition进入；只允许先由distinct delivery plan交付本record，交付后才可索引distinct
   mature-solution comparison。
5. P1U tuple=`{f4-source-research-execution-prerequisite, blocked, execution_prerequisite_unknown, four-path-static-ProjectControl}`；
   token=`f4-source-research-execution-prerequisite-unknown-v1`。仅record result=`execution-prerequisite-unknown`且candidate
   reviews均`0/0/0`时以terminal record-only transition进入；schema或review failure保持P1并修正重审，不写外观terminal。
   不授权后继技术动作。
6. P2R tuple=`{f4-source-research-execution-prerequisite, blocked, delivery_plan_required, four-path-static-ProjectControl}`；
   token=`f4-source-research-execution-prerequisite-delivery-plan-required-v1`。仅record=`standard-workflow-candidate`且两份candidate
   reviews各自`0/0/0`时以terminal record-only transition进入；它是reviewed candidate handoff，terminal bytes只做
   static self-check，不是accepted input或source authority。

所有分支到 P1E/P1U/P2R 后停止。future delivery plan必须重新锁定actual HEAD/trees、递归包含current inputs和local
link targets、取得owner明确local Commit授权、定义exact stage set、candidate Commit review、closeout publication和failure
recovery。精确Commit只存在writer/reviewer任务上下文；长期内容用plan/record/file Digests，不回填Git provenance。

## 验证

- branch/HEAD、working/staged/untracked、index-empty、P0 exact five-path allowlist和用户既有修改保留。
- `git diff --check`、regular/no-symlink、UTF-8/LF/final-LF、local Markdown links、secret scan。
- current tuple/token在本计划、主TF00、`plans/README.md`、`STATUS.md`各恰一次；blocked predecessor只保存timeless
  successor identity。blocked predecessor tuple在原四reader各恰一次。
- 第十八版原始review counts、有效`3/7/0`和零source attempts准确；本计划首轮raw counts准确。
- 本计划第二版raw re-review counts=`0/2/0`,`1/1/0`，第三版raw counts=`0/2/0`,`1/1/0`，两轮各自有效
  `1/2/0`均准确；第四版raw counts=`1/3/0`,`1/0/0`与有效`1/3/0`准确；第五版首次frozen review在final verdict前
  中止且不计review结果，corrected P0 candidate 的两份 fresh exact reviews 各自=`0/0/0`，随后才进入 P1。
- BoundarySourceNodeUniverse canonical bytes/Digest、6 candidates、4 roles、24 unique node IDs、12 API/12 raw counts可重算；
  source phase roles不与ProjectControl phase混用；reservation/outcome/disposition keys/types/enums/URL binding/互斥与terminal
  reducer、phase-specific disposition basis/Digest、reservation三唯一键、连续indices和24/24/48 reducer闭合。
- SourcePhaseRootIntent先于mkdir，RootBinding逐字绑定intent Digest/path/device/inode，所有sink绑定同一root；两个phase的
  CleanupManifest保留ordered path/size/content-Digest preimage，CleanupRecord逐字绑定manifest/root identity/binding Digest、
  counts与post-cleanup absence，任一中断窗口都有durable locator或证明尚未创建root。
- `AllocationPrefixValidity(k=0..23)`、`LivePreInvocationValidity`、`PostInvocationPendingOutcomeValidity`与
  `TerminalLedgerValidity(k=24)`四个checkpoint互斥且normal durable-return路径可达；唯一invocation、bounded post-processing、
  唯一outcome write、phase-advanceable predicate、partial/`-1` failure-preservation及unknown/block分支无未授权record/action。
- PrimarySourceClosure与RereadSourceClosure分别绑定24-node phase-qualified terminal map、ledger Digest、counts、全局连续indices、
  对应cleanup manifest/root链及彼此Digest；PrimarySourceClosure admission门控第一条和每一条reread root/node/sink/post-processing/
  cleanup manifest/record/closure/source action，包含primary success count为零的24-disposition路径。
- P1 snapshot required-only schema绑定四candidate/two context paths。
- B01-B08 numbered boundary definitions恰各一次，registry与allowlist各有对应唯一entry；required-only record
  keys/types/order/enums/caps、8组fixed evidence allowlists、per-check和record reducers、canonical JSON/fence/Digest byte
  domain，以及attempt/time/sink/root/plan数值bounds可重算。
- P0 corrected exact reviews两份各自`0/0/0`；P1 candidate snapshot按closed schema绑定四个candidate与两个context exact
  hashes，且两份reviews各自`0/0/0`。
- P1 candidate不预填review counts/route；terminal只引用前一candidate hashes与真实counts，明确
  `terminal_bytes_independently_reviewed=false`，terminal self-check结果不回写。
- DeliveryPrecondition未闭合时不stage/Commit、不声明accepted、不派发future resolution或source access。

## 停止条件

- P0/P1 review非零、review未绑定同一六路径candidate snapshot、input/Scope/Non-goal/record/reducer/reader/paths实质变化
  或四current readers不一致。
- standard route缺reservation、逐sinkexecution cap、bounded files、durable exit、no-resume、closed root或research-only边界。
- 把tool timeout当termination/reap proof，把partial/unknown/cleanup residue当success，或对reserved node重发。
- 当前计划尝试比较/选择/实现controller，运行source/network/Python/tests/process，或创建`feasibility/tf00/f4*`。
- 未完成finite mature shortlist/source comparison就提出custom，或把未安装/未锁定误作成熟候选能力失败。
- DeliveryPrecondition未闭合却stage/Commit/声明accepted，未经owner授权执行Git mutation，或push/PR/deploy/生产写入。
- index非空、第二writer、scope外文件变化、secret/symlink/unexpected file、输入漂移或用户工作被覆盖。
- terminal transition前任一candidate path漂移；terminal publication partial/unknown、自检失败或旧writer终止不可证明时
  立即停止。distinct recovery只重读actual bytes并恢复一致blocked state，不补写review或success。

## Rollback

P0/P1均为未提交ProjectControl文档修改；只回退本计划与适用current readers的本轮diff，不删除/覆盖其他untracked工作。
本计划不运行process、不创建temp root或technical path、无external side effect。已被future delivery消费的内容只能由新
显式Commit回滚，不改写共享history。

## 偏差与剩余风险

- standard route不提供process supervisor。即使B01-B08全部positive，任何task/tool interruption仍会终止整个phase并可能
  需要distinct residue recovery；这是明确接受的research可用性成本，不是terminal quiescence证明。
- 262144-byte per-file cap和67108864-byte root cap是future resolution上限，不证明其source/projection schema已正确；
  future resolution仍须按实际file cardinality重算并在更小可行值时收紧，超过即不能消费本record。
- 本计划只判断简化边界，不完成成熟controller候选比较；若结果要求增强执行能力，额外source/license/security/upgrade/
  supply-chain比较成本仍未知。
- F4 readiness、F1、R63/R64 tab unknown、F3B2、DeliveryPrecondition与BP05等待条件均未被提升。
