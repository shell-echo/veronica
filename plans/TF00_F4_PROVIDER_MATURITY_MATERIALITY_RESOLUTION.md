# TF00 F4 Provider maturity and materiality resolution

## 状态

`blocked`。当前唯一断言是：

`CurrentF4MaturityMaterialityResolution={f4-maturity-materiality-resolution, blocked, source_controller_prerequisite_unavailable, four-path-static-ProjectControl}; token=f4-maturity-materiality-source-controller-prerequisite-unavailable-v1`

本计划已在 P0 fail closed，不再是 active Repository successor。第十八版 reviewed bytes保持 immutable rejected
design evidence；不允许在本计划内原位修正、resume或进入P1。timeless successor identity为
`TF00-F4-SOURCE-RESEARCH-EXECUTION-PREREQUISITE`，入口见
[F4 source-research execution prerequisite resolution](TF00_F4_SOURCE_RESEARCH_EXECUTION_PREREQUISITE.md)；其current
phase只从successor自身与三个current readers读取，不复制到本immutable predecessor。本计划从未访问source/network、
从未运行Python/test/provider/service/listener、从未调用CUA/browser，也未创建F4 technical files、
stage、Commit或push。

首轮两份 exact P0 reviews 分别为 `1 blocker / 4 major / 0 minor` 与
`2 blocker / 4 major / 0 minor`：发现 external-read authorization、source client/mechanism、phase tuple、
response-to-claim binding、total reduction、materiality、redirect/attempt budget、source silence和predecessor
reader wording缺口。首轮candidate未进入P1；其第一次correction随后形成下述第二轮candidate，两者都不再是
current bytes。

`OwnerSourceReadAuthorization={state=granted, effective_after=current-exact-P0-two-independent-reviews-each-0/0/0, scope=exact-P1-primary-and-P2-independent-rereads, max-total-attempts=48, external-writes=false}`。
该授权来自 owner 对本 resolution 的直接执行指令，是独立于 P0 review 的必要条件；它只覆盖计划冻结的
read-only official HTTPS requests，不覆盖新增/替换 URL、artifact/model/package download、credential、安装、
provider runtime、external write、Commit 或 push。P0 review和该authorization必须同时成立，任何一个单独
存在都不能进入 P1。

第二轮两份exact P0 reviews分别为`1 blocker / 3 major / 0 minor`与`0 blocker / 1 major / 0 minor`，补充
protocol audit=`0 blocker / 4 major / 0 minor`：发现receipt不可重建、moving source未绑定release、role/pair全集
未冻结、active/adapter判据不确定、P2失败tuple缺失及P4/P5 accepted不可达。第二轮candidate同样未进入P1；
当前为再次修正后的P0 bytes，仍须重新取得两份independent exact reviews且各自=`0/0/0`。

第三轮两份exact reviews分别为`1 blocker / 5 major / 0 minor`与`1 blocker / 1 major / 0 minor`，补充protocol
audit=`0 blocker / 4 major / 0 minor`：发现当前baseline的untracked predecessor使四路径Commit不自包含、cell reducer
不total、TAG/recency/JSON parsing不闭合、P1F缺失、P1/P2 capture验证越界、reader receipt ownership冲突以及P5
commit-before-validation。第三轮candidate未进入P1；当前为第四版corrected P0 bytes，仍须重新取得两份
independent exact reviews且各自=`0/0/0`。

第四轮两份exact reviews均=`0 blocker / 1 major / 0 minor`，补充protocol audit=`0 blocker / 4 major /
0 minor`；去重后为`0 blocker / 5 major / 0 minor`：发现API projection与capture file allowlist冲突、stream
duplicate gate受JSON final LF影响、pre-spawn attempt没有durable record、evidence到predicate state的归一化未冻结，
以及P4创建/P5发布失败terminal不闭合。第四轮candidate未进入P1；当前为第五版corrected P0 bytes，仍须重新
取得两份independent exact reviews且各自=`0/0/0`。

第五轮两份exact reviews分别为`0 blocker / 2 major / 0 minor`与`1 blocker / 4 major / 0 minor`，补充protocol
audit=`0 blocker / 5 major / 0 minor`：发现TAG string被错误套用boolean约束、P5F未覆盖全部precheck/CAS无回执、
timestamp lexical domain大于jq接受域、durable skeleton落盘后仍有未持久化allocation commit point，以及per-suffix
evidence admissibility/result-polarity/invalid-evidence/same-candidate归约仍不闭合。第五轮candidate未进入P1；当前为
第六版corrected P0 bytes，仍须重新取得两份independent exact reviews且各自=`0/0/0`。

第六轮两份exact reviews分别为`0 blocker / 0 major / 0 minor`与`1 blocker / 2 major / 0 minor`，补充protocol
audit=`1 blocker / 2 major / 0 minor`；去重后为`1 blocker / 4 major / 0 minor`：单predicate QuoteBinding与每node
16条上限使qualified pair不可达，recency缺calendar round-trip，P1/P2 10分钟边界无PhaseReceipt，P4失败无no-exit/
null receipt，且P5在保存OLD_HEAD前stage。第六轮candidate未进入P1；当前为第七版corrected P0 bytes，仍须重新
取得两份independent exact reviews且各自=`0/0/0`。

第七轮两份exact reviews分别为`0 blocker / 1 major / 0 minor`与`0 blocker / 2 major / 0 minor`，补充protocol
audit=`0 blocker / 3 major / 0 minor`；去重后为`0 blocker / 4 major / 0 minor`：PhaseReceipt与P2 terminal
枚举及cleanup/timeout归约不闭合，P4未在首次content mutation前保存baseline，P5 CAS无durable exit但HEAD已
变化的分支缺失，且P4C/P5F unstaging cleanup没有失败terminal/postcondition。第七轮candidate未进入P1；当前为
第八版corrected P0 bytes，仍须重新取得两份independent exact reviews且各自=`0/0/0`。

第八轮两份exact reviews均为`0 blocker / 1 major / 0 minor`，补充protocol audit=`0 blocker / 3 major /
0 minor`；去重后为`0 blocker / 5 major / 0 minor`：phase terminal缺少protocol catch-all且terminal写入早于三reader
Digest发布，P5F partial transition缺恢复前语义gate，delivery recovery的HEAD/index交叉状态与postcondition不total，
且Git mutation无durable exit时原进程可能迟到完成。第八轮candidate未进入P1；当前为第九版corrected P0 bytes，
仍须重新取得两份independent exact reviews且各自=`0/0/0`。

第九轮两份exact reviews分别为`0 blocker / 0 major / 0 minor`与`0 blocker / 2 major / 0 minor`，补充protocol
audit=`0 blocker / 2 major / 0 minor`；去重后为`0 blocker / 2 major / 0 minor`：invalid PhaseReceipt缺少优先于
外观success字段的effective failure route，且DeliveryFailure/StateUnknown两种receipt在secondary no-exit/read failure
时重叠、sentinel与既有durable evidence保留不唯一。第九轮candidate未进入P1；当前为第十版corrected P0 bytes，
仍须重新取得两份independent exact reviews且各自=`0/0/0`。

第十轮两份exact reviews均为`0 blocker / 1 major / 0 minor`，补充protocol audit=`0 blocker / 1 major /
0 minor`；去重后为`0 blocker / 3 major / 0 minor`：unstage failure未唯一赋值`unstage_exit`，`residue`通用等式
遗漏HEAD/ref稳定性，且terminal normalization在post-write confirmation前预先持久化success。第十轮candidate未进入
P1；当前为第十一版corrected P0 bytes，仍须重新取得两份independent exact reviews且各自=`0/0/0`。

第十一轮两份exact reviews分别为`0 blocker / 2 major / 0 minor`与`0 blocker / 1 major / 0 minor`，补充
protocol audit=`1 blocker / 4 major / 0 minor`；去重后为`1 blocker / 4 major / 0 minor`：P5 CAS no-exit可把
未确认accepted tuple发布到HEAD，terminal normalization failure evidence仍不可持久化，unstage初值与residue basis
不闭合，且PhaseReceipt terminal write存在deadline TOCTOU。第十一轮candidate未进入P1；当前为第十二版corrected P0
bytes，仍须重新取得两份independent exact reviews且各自=`0/0/0`。

第十二轮两份exact reviews均为`0 blocker / 1 major / 0 minor`，补充protocol audit=
`0 blocker / 3 major / 0 minor`；去重后为`0 blocker / 5 major / 0 minor`：terminal receipt publication失败路由
自相矛盾，four-reader transition可留下未确认的外观ready，qualified result措辞泄漏后继授权，jq duplicate gate遗漏
container-valued重复key，且QuoteRange缺少可逆字节编码与长度。第十二轮candidate未进入P1；当前为第十三版
corrected P0 bytes，仍须重新取得两份independent exact reviews且各自=`0/0/0`。

第十三轮两份exact reviews分别为`0 blocker / 0 major / 0 minor`与`0 blocker / 1 major / 0 minor`，补充
protocol audit=`0 blocker / 4 major / 0 minor`；去重后为`0 blocker / 5 major / 0 minor`：P3R transition
confirmation不可由future delivery持久消费，两类no-exit recovery未先证明旧writer quiescent，30分钟限制只依赖可回退
UTC，host-supported错误跨role复用，且full-body UTF-8未进入SourceNote/success equation。第十三轮candidate未进入P1；
其findings已在第十四版candidate修正。第十四轮两份exact reviews分别为`2 blocker / 1 major / 0 minor`与
`1 blocker / 0 major / 0 minor`，补充protocol audit=`1 blocker / 2 major / 0 minor`；去重后为
`2 blocker / 2 major / 0 minor`：role-specific predicate universe实际为738但schema仍写732，canonical write的
post-monotonic即时写回形成无限递归，monotonic/UTF-8实现及环境未完整锁定，且release recency的writer时间没有
realtime source receipt。第十四轮candidate未进入P1；当前为第十五版corrected P0 bytes，仍须重新取得两份
independent exact reviews且各自=`0/0/0`。第十五轮两份exact reviews分别为`0 blocker / 2 major / 0 minor`与
`2 blocker / 0 major / 0 minor`，补充protocol audit=`1 blocker / 4 major / 0 minor`；去重后为
`3 blocker / 4 major / 0 minor`：phase start/anchor authority循环，write-clock的initial/attempt inequalities冲突，
terminal realtime receipt未完整持久化，curl跨deadline后无可达finalization，UTF-8 canary无冻结落点/receipt，
successful-node双定义，且authority-bearing local toolchain未封闭。第十五轮candidate未进入P1；当前为第十六版
corrected P0 bytes，仍须重新取得两份independent exact reviews且各自=`0/0/0`。第十六轮两份exact reviews分别为
`2 blocker / 1 major / 0 minor`与`2 blocker / 3 major / 0 minor`，补充protocol audit=
`1 blocker / 4 major / 0 minor`；其中audit声称invalid UTF-8 canary exit应为255的blocker已由同host、同exact command
P0 probe证伪，实际durable exit=`1`且38-byte stderr/Digest匹配，故有效去重为`4 blocker / 8 major / 0 minor`：timeout
write-clock与realtime finalization仍不可达，entry validity循环且缺持久transition evidence，phase terminal
realtime receipt、anchor等式、entry recovery、terminal writer wording、canary receipt、QuoteRange extraction、
successful-node timing及scoped cleanup仍未闭合。第十六轮candidate未进入P1；当前为第十七版corrected P0 bytes，
仍须重新取得两份independent exact reviews且各自=`0/0/0`。第十七轮两份exact reviews均为
`2 blocker / 5 major / 0 minor`，补充protocol audit=`2 blocker / 3 major / 0 minor`；有效去重为
`2 blocker / 5 major / 0 minor`：action receipt缺有限leaf、source child缺network release前durable PID、generic
deadline cutpoint没有total finalizer、TypedDerivation缺pre-execution commitment、identity probes缺exact contract、
external capture没有完整hard byte cap，且parser/Quote shell SCRIPT bytes不唯一。第十七轮candidate未进入P1；
其findings已在第十八版candidate修正。第十八版三份原始P0 reviews分别为
`2 blocker / 2 major / 0 minor`、`2 blocker / 2 major / 0 minor`与
`2 blocker / 5 major / 0 minor`，有效去重=`3 blocker / 7 major / 0 minor`：没有可调用且已锁定的
capture/spawn/writer实现；monotonic sample不可从raw receipt重证；30-minute deadline缺少能监管挂起action的
timer/TERM/KILL/reap；timeout kind/state/object矩阵、TypedDerivation实际命令绑定、realtime jq归约、数值化cap、
最大payload/root容量、spawn-before-PID recovery和gate EOF/timeout映射均未闭合。前三项中的真实执行能力不能在本计划
doc-only四路径Scope和technical/Python Non-goals内诚实补出，因此本计划固定blocked、P1从未启动；恢复条件是distinct
execution prerequisite chain形成accepted input后，再由新的indexed resolution successor重锁全部输入并从P0重审。

## 前置事实与问题

- [F4 Provider replaceability readiness](TF00_F4_PROVIDER_REPLACEABILITY_READINESS.md) 的 blocked tuple 保持
  frozen。其 P0/P1 exact reviews 与 P2 record-only closeout 已闭合；closeout 时没有 active writer，现由本
  resolution 接续。readiness 已证明当前 MCP SDK、aiohttp/AnyIO framework 与 Python 3.9 stdlib custom pair
  都不能直接提供 mature provider pair admission。
- accepted r24 T5 要求两个 materially different provider implementations 满足同一 minimal normalized
  boundary；private object leakage 或仅 endpoint/model-name switch 为 veto。F1 固定 family 为
  `http-sse-provider` 和 `subprocess-stdio-provider`，T5 pass 要求两者都 pass。
- F1 runner 不编码 maturity，允许同 family 多 candidate且只要求至少三次 run；family label 不能代替 actual
  implementation identity、maturity、cardinality 或 materiality。后继 F4 verifier 必须在调用 F1 原样 reduction
  前额外强制恰好两个 candidates、每 family 恰一个、每 candidate 恰三次，以及 eligibility/materiality/
  observation/cleanup closure。
- 当前仓库没有 actual F4 provider product lock。`CANDIDATES.md` 只记录 future standard-library pair definition；
  没有 exact product/version/artifact/model Digest、license/security admission、host compatibility 或 source-backed
  materiality matrix。
- 本 resolution 只回答一个较窄问题：在预先冻结的有限实际产品 universe 中，是否存在值得进入独立
  dependency/runtime lock preflight 的 `research-qualified pair`。它不回答最终 mature eligibility、technical
  admission、可执行性或 T5 disposition。

## 适用输入

- 根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、
  `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`、F4 readiness 与本计划。
- accepted Blueprint revision=`veronica-blueprint-kernel-v1-revision-0024`，Blueprint Digest=
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`，AcceptanceRecord
  identity=`acc91327-c65a-45dd-a99b-c8e9f7ce74d0`，record Digest=
  `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`。
- F1 六文件 current expected SHA-256：
  - `README.md`：`09751a9e8aa985750ab886d5c619e2f205dce5de11a95d5689cecceb88d4d303`
  - `CANDIDATES.md`：`fb6a0dc3730a94be899fdcc69533a46ee166a66b45be9c652d58c9cf334358f4`
  - `environment_probe.py`：`cbb751410e6fac02fc2e68381499e3fcb04ac5be5e528cf919f03b971ac793ca`
  - `runner.py`：`94835c5ddc79220cf2b0075ae285224297e84e812ce5022efcf4519df25f9323`
  - `verify_baseline.py`：`bf2dfb56dca8d342d32b3ab6071e27c7966183760a409989f6800faf81d8bab4`
  - `tests/test_baseline.py`：`7988df3392071395b394e97406b0ac2bd7d1f572ed10b9fc48a1d8a9157984b6`
- F4 readiness expected SHA-256=
  `1466a0de8f20c04d42a8d1743db4f48ae5c3c146ea12c06a5030dbcaac341299`。这些 inputs 全部只读；
  任一 hash 漂移立即停止。
- P0 read-only host observation冻结为
  `ResearchHost={os=macOS, product_version=26.6.2, build_version=25G83, darwin=25.6.0, arch=arm64}`；P1/P2开始前
  分别用`/usr/bin/sw_vers -productVersion`、`/usr/bin/sw_vers -buildVersion`、`/usr/bin/uname -r`与
  `/usr/bin/uname -m`核对，漂移即停止。该observation只限定source
  research的host-support问题，不是Application runtime/dependency lock或成熟度证据。
- R63/R64 仅作为隔离边界：它们保持 blocked/rejected，可能遗留 tab=`unknown`，无 cleanup authorization；
  partial reads 与 browser state 不是本 resolution input。

## Scope

- 索引本 resolution，修正主 TF00 中把已闭合 F4 readiness review 仍写成待完成的 stale wording，并将四
  readers 绑定到同一 current tuple/token。
- 冻结六个 actual-provider product directions、exact official source nodes、读取预算、研究资格规则、pairwise
  materiality matrix 和 total reduction。
- P0两份independent reviews各自=`0/0/0`且上述 owner source authorization 有效后，使用锁定的 `/usr/bin/curl` 对冻结 official
  nodes 做一次 bounded read-only assessment；将必要 source fact、exact quote/byte offset、URL、由对应valid
  `RealtimeUTCReceipt.utc`给出的access date、
  full-body Digest与limitation完整记录进本canonical plan。另三reader只记录current tuple/token、total result、
  role/pair counts、canonical plan Digest、review/cleanup摘要与固定non-admission flags，不复制或新增source fact。
  P2 reviewer独立重读相同成功nodes并验证binding。
- 形成 `research-qualified-pair | no-research-qualified-pair-in-frozen-universe | unknown` 之一；无论结果为何，
  `technical_admission=false`、`dependency_admission=false`、`runtime_authorization=false`。
- 对assessment exact four-path candidate做独立review；在当前baseline停在P3B delivery-completeness boundary，
  只有外部completeness前置闭合后才可到P3R handoff boundary。P4/P5 delivery、Commit与accepted closeout必须由
  后继distinct indexed plan另行定义和授权，不属于本计划。

## Non-goals

- 不改变 F1 family IDs、pass rule、runner 或 mature eligibility；不把 custom/reference 特批成 mature，也不为
  T5 建立隐式例外。若发现 F1 实质语义缺口，只能记录 `f1_clarification_required=true` 并另行索引 baseline
  correction，不在本计划修改 F1。
- 不选择或采用 Provider、model、framework、SDK、package、source、image 或 runtime；不下载 artifact/model，
  不安装/导入 package，不读取本地 cache 或 credential，不修改全局/用户环境。
- 不创建 `feasibility/tf00/f4/`、schema、adapter、provider、runner、test、observation、result 或 report。
- 不执行 Python、provider binary/service/child、listener、model inference 或 benchmark；除 P1/P2 锁定的source
  client、JSON parser、monotonic clock与本地bounded capture/hash/text-inspection/cleanup utilities外，不启动subprocess。全程不使用CUA/
  in-app browser，不触碰R63/R64 tab，不要求重启Codex。
- 不形成 CandidateDisposition/HypothesisDisposition、T5 pass/fail/unknown、TF00 accepted、BP05 input、
  dependency lock、Gate/Evidence、selection、compatibility 或 maturity conclusion。
- 不定义或执行P4/P5 file-writer、stage、Git object/ref mutation、Commit、accepted publication或其failure recovery；
  后继delivery plan不得把本P0/P2 review或owner source-read authorization冒充为delivery authorization。

## Frozen candidate universe

Universe 恰为以下六个 product directions，不允许 P1 临时增加、删除、替换或按有利结果改变 revision：

| Candidate ID | Official repository | `http-sse-provider` cell | `subprocess-stdio-provider` cell |
|---|---|---|---|
| `llama-cpp` | `ggml-org/llama.cpp` | `must-assess` | `must-assess` |
| `ollama` | `ollama/ollama` | `must-assess` | `must-assess` |
| `localai` | `mudler/LocalAI` | `must-assess` | `must-assess` |
| `vllm` | `vllm-project/vllm` | `must-assess` | `must-assess` |
| `mlx-lm` | `ml-explore/mlx-lm` | `must-assess` | `must-assess` |
| `llamafile` | `Mozilla-Ocho/llamafile` | `must-assess` | `must-assess` |

表格冻结恰好12个role cells；每个cell必须且只能归为`qualified | deterministically_excluded | unknown`，不得省略、
增加或在P1临时改写role。Pair universe恰为6个HTTP cells乘6个stdio cells的36个有序组合，包括同candidate
组合；顺序固定为candidate表顺序的HTTP cell作outer loop、同表顺序的stdio cell作inner loop。每个组合必须且
只能归为`qualified | deterministically_excluded | unknown`。同candidate组合按materiality rule确定排除，但仍
必须显式列出。

这不是市场全量，也不支持“全球不存在 eligible pair”的结论。`no-research-qualified-pair-in-frozen-universe`
只适用于上述 frozen universe，且要求所有可能 cross-family combinations 均有确定 exclusion；unknown的处理
严格服从下文有优先级的 total reduction，不能覆盖一对已经完整闭合的 qualified pair。

## Frozen official-source nodes and budget

每个 candidate 恰允许以下四类 nodes；URL 不存在或返回任意 redirect 时记录 `unknown`，不得跟随 redirect、
不得搜索替代来源。`TAG`不是自由URL：它只能取同一candidate successful release-metadata body中的exact
`tag_name`，且必须匹配ASCII正则`[A-Za-z0-9][A-Za-z0-9._-]{0,127}`并且不含`..`；否则三个TAG nodes均不启动
并记`unknown`。替换只发生
在单一路径segment且不做其他插值。这样README/LICENSE与被评估release绑定到同一tag；moving default branch或
unversioned docs不得支撑qualification。

| Candidate | Release metadata | Exact release tag ref | Exact-release README | Exact-release license |
|---|---|---|---|---|
| `llama-cpp` | `https://api.github.com/repos/ggml-org/llama.cpp/releases/latest` | `https://api.github.com/repos/ggml-org/llama.cpp/git/ref/tags/TAG` | `https://raw.githubusercontent.com/ggml-org/llama.cpp/TAG/README.md` | `https://raw.githubusercontent.com/ggml-org/llama.cpp/TAG/LICENSE` |
| `ollama` | `https://api.github.com/repos/ollama/ollama/releases/latest` | `https://api.github.com/repos/ollama/ollama/git/ref/tags/TAG` | `https://raw.githubusercontent.com/ollama/ollama/TAG/README.md` | `https://raw.githubusercontent.com/ollama/ollama/TAG/LICENSE` |
| `localai` | `https://api.github.com/repos/mudler/LocalAI/releases/latest` | `https://api.github.com/repos/mudler/LocalAI/git/ref/tags/TAG` | `https://raw.githubusercontent.com/mudler/LocalAI/TAG/README.md` | `https://raw.githubusercontent.com/mudler/LocalAI/TAG/LICENSE` |
| `vllm` | `https://api.github.com/repos/vllm-project/vllm/releases/latest` | `https://api.github.com/repos/vllm-project/vllm/git/ref/tags/TAG` | `https://raw.githubusercontent.com/vllm-project/vllm/TAG/README.md` | `https://raw.githubusercontent.com/vllm-project/vllm/TAG/LICENSE` |
| `mlx-lm` | `https://api.github.com/repos/ml-explore/mlx-lm/releases/latest` | `https://api.github.com/repos/ml-explore/mlx-lm/git/ref/tags/TAG` | `https://raw.githubusercontent.com/ml-explore/mlx-lm/TAG/README.md` | `https://raw.githubusercontent.com/ml-explore/mlx-lm/TAG/LICENSE` |
| `llamafile` | `https://api.github.com/repos/Mozilla-Ocho/llamafile/releases/latest` | `https://api.github.com/repos/Mozilla-Ocho/llamafile/git/ref/tags/TAG` | `https://raw.githubusercontent.com/Mozilla-Ocho/llamafile/TAG/README.md` | `https://raw.githubusercontent.com/Mozilla-Ocho/llamafile/TAG/LICENSE` |

P1 node traversal固定为表格从上到下、每行从左到右。P2按P1 successful nodes的相同顺序重读exact resolved URL；
不得根据P2时的`releases/latest`重新选择TAG。任何README以外的linked docs、default-branch文件、release asset、
package registry、search result或第三方页面均不在source universe；README信息不足时只能`unknown`。

唯一 source client 锁定为 `/usr/bin/curl`，SHA-256=
`b636262803922ee1dd0fbf614818473ffa53c811e44fd3278c2270d3af4759d3`，首行 version=
`curl 8.7.1 (x86_64-apple-darwin25.0) libcurl/8.7.1 (SecureTransport) LibreSSL/3.3.6 zlib/1.2.12 nghttp2/1.68.1`。
唯一JSON parser锁定为`/usr/bin/jq`，SHA-256=
`b16bc93b2f3c69ce3134f20b796bb72aa3410b10166566ac2ca1bee5e4153ed5`，version=`jq-1.7.1-apple`。
所有语义命令的唯一closed-environment launcher锁定为`/usr/bin/env`，SHA-256=
`75690864f0e7397db05bcc0f4439915559ce24c2d834d530e4e619c14b938556`，version marker=
`PROGRAM:env PROJECT:shell_cmds-329`。`MonotonicTimeSource`的exact argv由
`/usr/bin/env -i LC_ALL=C LANG=C /usr/bin/perl -T -e 'BEGIN { @INC=("/System/Library/Perl/5.34/darwin-thread-multi-2level","/System/Library/Perl/5.34") } use Time::HiRes qw(clock_gettime CLOCK_MONOTONIC); printf "%.9f\n", clock_gettime(CLOCK_MONOTONIC);'`
定义；`/usr/bin/perl` SHA-256=`53bce3db7e095b596fa42626b55edc63e3388d7afecf45a0b1ecc5211721c812`，
version首个non-empty line=`This is perl 5, version 34, subversion 1 (v5.34.1) built for darwin-thread-multi-2level`。
唯一允许加载的ordered `%INC` closure恰为以下`logical-name=actual-path@SHA-256`，不得从其他root加载：
`Exporter.pm=/System/Library/Perl/5.34/Exporter.pm@073f49928a471678e14ce5c314aef306a93a58870dba423ff2f630d1de782cad`；
`Exporter/Heavy.pm=/System/Library/Perl/5.34/Exporter/Heavy.pm@e53ad090aaa655b01ad1cff2af2daf6c92020ed349f9d48d55109cd1d142f6a0`；
`Time/HiRes.pm=/System/Library/Perl/5.34/darwin-thread-multi-2level/Time/HiRes.pm@9bc6ece12a90e5c01d784a4efd672c49b8a7551ce6871b620efbd38cd4960f34`；
`XSLoader.pm=/System/Library/Perl/5.34/XSLoader.pm@c6efc1f25e87fb1c2343d471b868af1a755df601985065dbd22e22273d6b2192`；
`strict.pm=/System/Library/Perl/5.34/strict.pm@f1296224730dceb5dd308ee1e72c452c8b13ced7f3bf742ccd16e1e1c416bcb5`；
`warnings.pm=/System/Library/Perl/5.34/warnings.pm@7aa17d79aa23ee3635aa145902944e6dad909c0f5d6ca47d27bce7be864e42d2`。
唯一XS bundle为
`/System/Library/Perl/5.34/darwin-thread-multi-2level/auto/Time/HiRes/HiRes.bundle@7fae0c04860d346c766adb08f197c227a81ea53e22661d051fc9a6a8f6a4870b`；
libperl恰为
`/System/Library/Perl/5.34/darwin-thread-multi-2level/CORE/libperl.dylib@002f8dd465114db53d247493eb7100d0868c3685114e80a119e177ffea13fc7a`。
P1/P2 preflight用同一closed env、`@INC`与`use Time::HiRes`，但把最终expression替换为
`print map {"$_=$INC{$_}\n"} sort keys %INC; print "--XS--\n", join("\n", @DynaLoader::dl_shared_objects), "\n";`
来形成唯一implementation probe；输出必须逐字等于上述六个ordered mapping、literal `--XS--`与唯一bundle path。
clock stdout必须恰一行、匹配
`[0-9]+\.[0-9]{9}`且可按nonnegative decimal seconds比较，stderr必须为空，durable exit=`0`且process quiescence=
`terminal`。

`RealtimeUtcSource`锁定为direct exec
`/usr/bin/env -i LC_ALL=C TZ=UTC0 /bin/date -u '+%s|%Y-%m-%dT%H:%M:%SZ'`；`/bin/date` SHA-256=
`0c7f77e19bc79013bc5bc4e67beea3b9d546d6d09a36799c2eed2693967af8c6`，version marker=
`PROGRAM:date PROJECT:shell_cmds-329`，codesign identifier=`com.apple.date`，CandidateCDHashFull SHA-256=
`2ae4dcc35642a6dcedaf98812e349f1cac7cd4e1866fa830067f60c225e0765f`。stdout/stderr各hard cap为64 bytes；success要求
durable exit=`0`、process quiescence=`terminal`、stderr为空、stdout恰一行且匹配
`(0|[1-9][0-9]{9})\|[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z`，并由locked jq重算
epoch/UTC双向canonical round-trip相等。`Utf8Validator`锁定为direct exec
`/usr/bin/env -i LC_ALL=C /usr/bin/iconv -f UTF-8 -t UTF-8 BODY`。full-body validation的stdout/stderr必须分别重定向到
同attempt的`ROOT/NN.utf8`与`ROOT/NN.utf8.stderr` regular files；QuoteRange validation则必须分别重定向到同slice的
`ROOT/NN.quote.KK.utf8`与`ROOT/NN.quote.KK.utf8.stderr`。禁止把stdout指向`/dev/null`，因为当前macOS实现对较大合法输入
可在该sink返回非零。`/usr/bin/iconv` SHA-256=
`391ee3f7c2d3b297556506b5e21ef3414d63beb47084782a4cb45e663f11b8ea`，codesign identifier=`com.apple.iconv`，
CandidateCDHashFull SHA-256=`48b734556f9792f352bb87045172f4e82c13f2bc1b58adc7f466c1e61f5a490b`。
attempt/QuoteRange validation的expanded controller script固定为
`umask 077; set -f; ulimit -S -f 256 || exit 69; exec /usr/bin/env -i LC_ALL=C /usr/bin/iconv -f UTF-8 -t UTF-8 BODY > OUTPUT 2> STDERR`；
`BODY/OUTPUT/STDERR`只能替换为上文同一NN或NN/KK的三条exact phase-root paths，expanded bytes/Digest必须在对应
SourceNote或QuoteExtractionReceipt中先持久化。

`SourceResearchToolchainBoundary`只覆盖会产生authority-bearing receipt/value或外部副作用的本地工具。controller
shell固定为`/bin/bash@16303dedab719ddb63efd9dd68092a0da37b397bfd4fcb856d5f1c86c5ee414b`，version首行=
`GNU bash, version 3.2.57(1)-release (arm64-apple-darwin25)`；唯一启动形式为
`/usr/bin/env -i LC_ALL=C LANG=C /bin/bash --noprofile --norc -c SCRIPT`，每个SCRIPT必须以
`SCRIPT_PREFIX=umask 077; set -f; ulimit -S -f 256 || exit 69; `开始；该locked Bash把`-f 256`解释为每个
regular output file最多`256*1024=262144` bytes。对下文parser、Quote extractor和有command的TypedDerivation，展示的
命令是无leading/trailing whitespace、无final LF的`ExactCommandBody`；唯一完整SCRIPT是
`ASCII(SCRIPT_PREFIX) || ASCII("exec ") || ExactCommandBody`，中间不插入、删除或改写任何byte。canary与gated curl的
完整SCRIPT由各自段落单独逐字定义。只调用absolute paths，不使用PATH lookup、startup files、alias、function、eval或
未声明env。每个expanded完整SCRIPT exact bytes/SHA-256必须在对应phase receipt、attempt、QuoteRange或
TypedDerivation skeleton中先持久化，且只能从本计划fixed bodies替换已验证的`ROOT`、`NN`、URL、offset、length、
TAG与STARTED placeholders；其他script text立即停止。无shell redirection/control operator的direct exec固定
`expanded_script_sha256=null`。

`ReceiptCapturePrimitive`是本计划用于generic `PhaseActionReceipt`与direct-output `CommandReceipt`的唯一process-output
capture leaf，revision固定为`receipt-capture-leaf-v1`；已有专用Realtime/Canary/SourceNote/Quote receipts仍按其各自
封闭schema构成named leaves，不能反向调用generic action。该primitive不是phase action，不产生`PhaseActionReceipt`；其内部raw-byte capture、RFC 4648 canonical
Base64与`SHA-256(raw bytes)`归约，以及每个action前后的`MonotonicTimeSource`调用，均不递归产生action receipt。输入恰为
`{action_id,tool_identity,argv,env,expanded_script_sha256|null,stdout_cap,stderr_cap}`；输出恰为
`RawProcessCapture={leaf_revision,pid,durable_exit,quiescence,stdout_base64,stdout_bytes,stdout_sha256,
stderr_base64,stderr_bytes,stderr_sha256,stdout_overflow,stderr_overflow}`。Base64必须可canonical解码；bytes与Digest必须
分别从decoded raw bytes独立重算。controller只调度并搬运record，不是字段authority；任何不能从持久raw Base64、
locked command identity和durable OS wait observation重算的字段无效。capture最多读取`cap+1` bytes；看到第`cap+1`
byte即令对应overflow=`true`、关闭capture read end、停止success path并只wait exact PID，禁止截断后支撑任何claim。
locked OpenSSL用于file Digest时仍是普通parent action；该hash action自身stdout/stderr的Digest直接由本leaf对其raw bytes
归约，不启动第二个hash action。leaf、clock与纯Base64/SHA-256归约共同构成有限根；receipt dependency graph必须是
有限DAG，任何leaf接收`PhaseActionReceipt`或为验证自身输出再启动同型action都令`phase_protocol_failure=true`。

`GatedSinglePidSpawn`是同一controller的第二个有限leaf，revision=`gated-single-pid-spawn-v1`，不是新binary或
provider runtime。它在当前attempt skeleton已durable后创建controller-only anonymous release pipe及mode `0600`
regular `lease_path=ROOT/NN.gate.lease`，把pipe read end固定为child fd 3、lease fd固定为child fd 4，只spawn一个上述
exact locked Bash；controller在spawn返回后关闭自己的lease fd，只保留release write end与唯一process handle。leaf返回
`{leaf_revision,controller_instance_id,pid,process_handle,release_write_handle,lease_path,spawn_result}`；不得spawn helper/
supervisor PID，不得PATH lookup、全局process list或command-name match。child在网络release前始终持有fd 4，因此可由
task-root-scoped `lsof -nP +D ROOT`发现；fd 3/4必须在`exec curl`前关闭。`BoundedPipeCapture`是该leaf的output分支，
按`ReceiptCapturePrimitive`的`cap+1`规则限制不落盘的stdout/stderr。任何controller/leaf内部动作都不得产生递归
`PhaseActionReceipt`，其外部可消费结果只能是上述持久raw capture、lease bytes、PID、durable wait与quiescence receipts。

所有实际command必须证明execution-time cap；generic/typed/gated或regular-file writer物化
`OutputCapReceipt={mechanism=rlimit_fsize|bounded_pipe_capture,sinks,setup_result,
wait_kind=exit|signal|unknown,wait_value,quiescence,result}`；`sinks`是该action所有stdout/stderr/file sink ID到
`{limit_bytes,observed_bytes,cap_exceeded}`的非空exact map，不能把多个sink合并后漏检。named Realtime leaf则由其既有固定hard cap、actual bytes及
overflow-impossible success equation作同义专用projection，不重复字段名。regular-file writer只允许在完整SCRIPT中先成功设置上述
`ulimit -S -f 256`，所以每个sink在执行时hard cap为262144 bytes；不落盘的输出使用本计划为该命令声明的更小
`stdout_cap/stderr_cap`。`result=valid`仅在cap预先生效、没有第`cap+1` byte或file-limit signal、durable wait与
terminal quiescence存在、全部sink不超限且命令自身语义成立时产生。cap setup failure、overflow、signal或unknown wait
都fail closed；partial bytes只可进入bounded failure/cleanup receipt，不可支撑parser、predicate、quote或success。

其余local utilities锁定为：`/usr/bin/mktemp@3d96bc692701750562e5bc995d6b6f6855fd9294caa3fe5bcca680eeb150554e`、
`/usr/bin/stat@7a0f851abf47184dc85a859e17f276608f41b77259729a91829a0bce20d3b54f`、
`/usr/bin/openssl@f81b4fcec5048ea1eceb40fc08f4e06f1668181f0b5bacfa8be27d0da181dcb7`（version=`LibreSSL 3.3.6`）、
`/usr/bin/cmp@5d8cc18082edf0e4baac34ad3ced05ca843bd02f25662765693d46b5ceafa30d`、
`/usr/bin/find@9cd3b4bbb80ac290fd188172e5fcbc48a6fe10ff3374313e4f01efea0101be1b`、
`/bin/rm@4faf0408bb0c5dcb8ea47c08ff03cb44aedfe2712220111586b71cb93cd1d43f`、
`/bin/ps@3bbba882e30d91fc4ff6e6844ca7c59fef4351b9a3fea35dca55708d6d487d1c`、
`/usr/sbin/lsof@b1b9151bbc56f4749890dbe4e533af9a4f8700240ad431a6c9ddf70fe137c165`、
`/usr/bin/sw_vers@2e5c391fb977b04bb22c360cb35145ca3a10b865db1223d2b25223134f750d77`、
`/usr/bin/uname@e12b51fe01f02007b15dfd9ee72d273d553656fa75d2e2800e13ec7714c5d615`与
`/usr/bin/codesign@844d30a12929b59c9f2215e2a308c3e1db572831a478f35906e452a54025603e`。

P1/P2 identity preflight只允许下表exact direct-exec probes；每项`expanded_script_sha256=null`并由
`ReceiptCapturePrimitive`执行。除codesign display/verify的声明外，成功都要求durable exit=`0`、quiescence=
`terminal`、overflow均false、stderr empty以及唯一reducer成立。表内`...`逐字表示共同argv前缀
`["/usr/bin/env","-i","LC_ALL=C","LANG=C"]`，执行时必须展开为这四个elements，不是literal ellipsis：

| Probe ID | Exact argv suffix after common prefix | stdout/stderr cap | 唯一reducer |
|---|---|---:|---|
| `host-product` | `["/usr/bin/sw_vers","-productVersion"]` | `64/64` | stdout=`26.6.2<LF>` |
| `host-build` | `["/usr/bin/sw_vers","-buildVersion"]` | `64/64` | stdout=`25G83<LF>` |
| `host-darwin` | `["/usr/bin/uname","-r"]` | `64/64` | stdout=`25.6.0<LF>` |
| `host-arch` | `["/usr/bin/uname","-m"]` | `64/64` | stdout=`arm64<LF>` |
| `curl-version` | `["/usr/bin/curl","--version"]` | `1024/256` | stdout恰4个LF终止非空行且首行等于locked curl首行 |
| `jq-version` | `["/usr/bin/jq","--version"]` | `64/64` | stdout=`jq-1.7.1-apple<LF>` |
| `bash-version` | `["/bin/bash","--noprofile","--norc","--version"]` | `512/256` | stdout恰2行且首行等于locked Bash首行 |
| `perl-version` | `["/usr/bin/perl","-v"]` | `4096/256` | first non-empty line唯一且等于locked Perl line |
| `openssl-version` | `["/usr/bin/openssl","version"]` | `128/128` | stdout=`LibreSSL 3.3.6<LF>` |
| `file-sha256` | `["/usr/bin/openssl","dgst","-sha256","-r",PATH]` | `512/512` | stdout恰一行`<expected-lowercase-hex><SPACE>*<PATH><LF>` |
| `perl-inc-xs` | 本计划既有exact implementation-probe argv | `4096/512` | stdout恰为6个ordered mappings、`--XS--`、1个bundle，共8行 |

`PATH`只可取本计划逐字锁定的executable/module/bundle/libperl path，expected Digest只可取同一条locked value。
`/bin/date`与`/usr/bin/iconv`还各执行两个exact probes：display argv为
`["/usr/bin/env","-i","LC_ALL=C","LANG=C","/usr/bin/codesign","-d","--verbose=4",PATH]`，verify argv为
`["/usr/bin/env","-i","LC_ALL=C","LANG=C","/usr/bin/codesign","--verify","--strict","--verbose=4",PATH]`；
两者cap均为`stdout=64, stderr=4096`。display成功要求stdout empty，stderr中的`Identifier=`与
`CandidateCDHashFull sha256=`各恰一次且值等于对应locked identity；其他行保留raw bytes但不进入语义。verify成功要求
stdout empty且stderr逐字为`PATH: valid on disk<LF>PATH: satisfies its Designated Requirement<LF>`。`env/date`
PROGRAM marker及其他version text只保留为P0描述性host observation；P1/P2 validity不要求任何未在本表冻结的marker
提取。P2对每个probe重跑exact argv并要求reducer与locked values成立；除codesign display的非语义行外，不把跨phase
raw output equality误作host identity条件。

允许的local templates仅为已声明`mktemp`/curl/jq/perl/date/iconv命令，以及
`stat -f '%HT\t%z' PATH`、`openssl dgst -sha256 -r PATH`、`openssl base64 -A -in PATH`、`cmp -s A B`、
`find ROOT -xdev -print`、`rm -R ROOT`、`ps -p PID -o pid=,command=`、`lsof -nP +D ROOT`和上表exact probes；
每次exit/stdout/stderr的bytes/Digest与process quiescence按消费它的receipt记录。QuoteRange byte extraction只允许已锁
Perl使用以下无module-load `ExactCommandBody`，其完整SCRIPT按上述唯一prefix/`exec ` composition形成：
`/usr/bin/env -i LC_ALL=C LANG=C /usr/bin/perl -T -e '$ARGV[0] =~ /\A(0|[1-9][0-9]*)\z/ or exit 2; my $o=0+$1; $ARGV[1] =~ /\A([1-9][0-9]{0,3})\z/ or exit 3; my $l=0+$1; $l<=1024 or exit 4; binmode STDIN, ":raw" or exit 5; binmode STDOUT, ":raw" or exit 6; my $p=sysseek(STDIN,$o,0); defined($p) && $p==$o or exit 7; my $b=""; my $n=sysread(STDIN,$b,$l); defined($n) && $n==$l or exit 8; print STDOUT $b or exit 9;' OFFSET LENGTH < BODY > ROOT/NN.quote.KK 2> ROOT/NN.quote.KK.stderr`。
`BODY`必须是同attempt exact `NN.body`，`OFFSET`/`LENGTH`逐字等于QuoteRange字段且满足其域，`KK`为该node按
quote_id顺序分配且不复用的`1..16` decimal。extractor durable exit=`0`、quiescence=`terminal`、slice regular且恰
LENGTH bytes、stderr empty后，才允许对slice path运行上述locked stat/hash/Base64 templates；其raw outputs/exits及slice
file receipts必须全部持久化。普通Markdown阅读或非权威诊断不属于该closure，其output不得进入assessment derivation。
对已验证为当前attempt child且在host PID域内的PID，scoped ps只有`exit=1`且stdout/stderr均empty才证明absence；
`exit=0`且返回该PID的exact row证明process仍存在，其他结果为unknown并触发cleanup failure。ROOT存在且已完成closed
entry/type self-check时，lsof只有`exit=1`且stdout/stderr均empty才证明无open handle；`exit=0`且有ROOT-bound row表示
residue，其他结果同样为unknown/cleanup failure。不得把command-name substring、全局process list或删除后的`+D ROOT`
作为absence证据。
单file stat/hash/cmp output各hard cap 512 bytes，Base64 output cap 1368 bytes，root enumeration cap 32768 bytes，
process/open-handle output各cap 262144 bytes；超限、timeout、nonterminal process或未声明output一律fail closed，不截断后
支撑receipt。`ROOT`必须是mktemp返回的唯一existing task-owned directory且匹配exact phase prefix，`NN`必须是已分配的
连续decimal attempt index；其他placeholder value停止。
除已有专用Realtime/Canary/SourceNote/Quote/TypedDerivation receipts外，每个preflight、root create、stat/hash/cmp/find/
rm、scoped ps/lsof、host/codesign probe与cleanup action都必须在`phase_action_receipts`按执行顺序物化唯一
`PhaseActionReceipt={action_id,capture_leaf_revision,tool_identity,expanded_script_sha256,argv,env,pid,exit,
quiescence,stdout_base64,stdout_text,stdout_bytes,stdout_sha256,stdout_overflow,stderr_base64,stderr_text,stderr_bytes,
stderr_sha256,stderr_overflow,output_cap_receipt,pre_monotonic,post_monotonic,result}`。不使用shell的
direct exec固定`expanded_script_sha256=null`；text字段只在输出是valid UTF-8且未超cap时保存exact text，否则为null且
该输出不得支撑success。Base64/bytes/Digest必须从同一个`RawProcessCapture`逐字复制并独立重算；overflow必须均false，
`output_cap_receipt.result=valid`。root create必须先持久化预声明action skeleton，随后receipt的result逐字记录validated ROOT；
root enumeration、recorded-PID与open-handle检查必须保留用于closed allowlist/residue reducer的exact bounded text。
任一实际authority-bearing local action缺receipt、receipt重复、argv/env/script/tool identity不匹配或无法按clock chain
定位，或者receipt/self-check dependency不是有限DAG时，`phase_protocol_failure=true`。
不递归锁定Apple sealed-system/dyld-cache dylib；exact host build、Apple codesign validity及上述executable identity是
本source-research的最小ABI boundary，不构成dependency/runtime supply-chain proof。

ResearchHost同时锁定product version=`26.6.2`、build version=`25G83`、Darwin=`25.6.0`与arch=`arm64`；这里的
host build是`libSystem`/dyld shared-cache边界，任一漂移停止。P1/P2开始前均重核上述executables、modules、bundle、
libperl、上表exact hashes/codesign/host probes、ordered `%INC`及monotonic/realtime各一次success；未在表内的
PROGRAM/version marker不属于gate。PhaseReceipt W1闭合后创建该phase唯一
capture root，再在root内运行唯一`Utf8CanaryGenerator`与validator，固定八个非attempt entries：
`canary.valid.input`、`canary.valid.generator.stderr`、`canary.valid.output`、`canary.valid.stderr`、
`canary.invalid.input`、`canary.invalid.generator.stderr`、`canary.invalid.output`、`canary.invalid.stderr`。
valid generator exact command是
`/usr/bin/env -i LC_ALL=C LANG=C /usr/bin/perl -T -e 'print "A" x 262144'`，input恰262144 bytes、SHA-256=
`97a2fc5541dcc9c06b99b2a84c34961fa0c3af20dba3968df2f96a56c6bc00c9`；invalid generator exact command是
`/usr/bin/env -i LC_ALL=C LANG=C /usr/bin/perl -T -e 'print pack("C", 0xff)'`，input恰1 byte、SHA-256=
`a8100ae6aa1940d0b663bb31cd466142ebbdbd5187131b92d93818987832eb89`。两generator都要求durable exit=`0`、terminal
quiescence和empty stderr SHA-256=`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`。

每phase在首个source skeleton前持久化唯一`P1Utf8CanaryReceipt`或`P2Utf8CanaryReceipt`；每case记录
`phase,case,generator_identity,generator_script_digest,generator_exit,generator_quiescence,generator_stderr_path,
generator_stderr_regular,generator_stderr_bytes,generator_stderr_sha256,input_path,input_regular,input_bytes,input_sha256,
validator_identity,validator_script_digest,validator_exit,validator_quiescence,output_path,output_regular,output_bytes,output_sha256,
stderr_path,stderr_regular,stderr_bytes,stderr_sha256,generator_output_cap_receipt,validator_output_cap_receipt,result`。
两个cap receipts都必须证明SCRIPT执行前`ulimit`成功、各sink不超过262144 bytes且无file-limit signal。valid case要求
validator exit=`0`、output与input等长同Digest、
stderr empty；invalid case要求validator exit=`1`、output 0 bytes/empty Digest，stderr恰38 bytes/SHA-256=
`2fcdf26dfee8667aa0626e0d2bef850de08621ad9345d39c9bbe8ca5234b1ddd`。八files、两generator与两validator的
regular/type/bytes/Digest/exit/quiescence全部匹配时receipt才valid；否则`host_or_tool_drift=true`、禁止source。canary
files保留到final root allowlist/self-check并随同一root cleanup；不得在root外创建canary或把stdout指向`/dev/null`。
root create closure后、运行首个generator前，必须先以canonical write创建该命名receipt的完整skeleton：phase/case、
八个exact paths、两种tool identities及四个expanded script Digests已填充，所有exit/quiescence/file/result fields为null。
该write durable exit=`0`、quiescence=`terminal`、exact reread与live closure成功后才可顺序运行四个scripts；每个script的
actual receipt由紧随write持久化。四个scripts与final eight-file self-check全部闭合后才把receipt result改为valid并允许
首个source skeleton；任何中断/no-exit严格进入distinct recovery，不补写success。
四个expanded controller scripts分别固定为：
`umask 077; set -f; ulimit -S -f 256 || exit 69; exec /usr/bin/env -i LC_ALL=C LANG=C /usr/bin/perl -T -e 'print "A" x 262144' > ROOT/canary.valid.input 2> ROOT/canary.valid.generator.stderr`、
`umask 077; set -f; ulimit -S -f 256 || exit 69; exec /usr/bin/env -i LC_ALL=C /usr/bin/iconv -f UTF-8 -t UTF-8 ROOT/canary.valid.input > ROOT/canary.valid.output 2> ROOT/canary.valid.stderr`、
`umask 077; set -f; ulimit -S -f 256 || exit 69; exec /usr/bin/env -i LC_ALL=C LANG=C /usr/bin/perl -T -e 'print pack("C", 0xff)' > ROOT/canary.invalid.input 2> ROOT/canary.invalid.generator.stderr`与
`umask 077; set -f; ulimit -S -f 256 || exit 69; exec /usr/bin/env -i LC_ALL=C /usr/bin/iconv -f UTF-8 -t UTF-8 ROOT/canary.invalid.input > ROOT/canary.invalid.output 2> ROOT/canary.invalid.stderr`；只允许替换已验证的ROOT，每个script exact expanded
bytes/Digest逐字进入对应receipt字段。
任一tool/canary drift或failure即停止，不替换工具。每次请求的固定前缀恰为
`/usr/bin/env -i LC_ALL=C /usr/bin/curl -q --proto '=https' --noproxy '*' --connect-timeout 5 --max-time 20 --max-filesize 262144 --max-redirs 0`
；完整 invocation template 恰为
`/usr/bin/env -i LC_ALL=C /usr/bin/curl -q --proto '=https' --noproxy '*' --connect-timeout 5 --max-time 20 --max-filesize 262144 --max-redirs 0 --request GET --silent --show-error --dump-header ROOT/NN.headers --output ROOT/NN.body --write-out '%{http_code}\t%{content_type}\t%{size_download}\t%{url_effective}\t%{redirect_url}\t%{exitcode}\n' --url FROZEN_URL`
，stdout/stderr分别由调用shell重定向到`ROOT/NN.meta`与`ROOT/NN.stderr`。`ROOT`只能是当前阶段唯一capture
root，`NN`是预分配attempt index，`FROZEN_URL`必须逐字等于上表固定URL或按上述唯一规则resolved的TAG URL。
实际source child的expanded SCRIPT恰为
`umask 077; set -f; ulimit -S -f 256 || exit 69; printf 'ready\t%s\n' "$$" >&4 || exit 70; IFS= read -r -t 30 gate <&3; rc=$?; if [ "$rc" -ne 0 ]; then printf 'terminal\t%s\tgate-read-%s\n' "$$" "$rc" >&4; exit 71; fi; if [ "$gate" != 'veronica-f4-release-v1' ]; then printf 'terminal\t%s\twrong-token\n' "$$" >&4; exit 72; fi; printf 'released\t%s\n' "$$" >&4 || exit 73; exec 3<&- 4>&-; exec INVOCATION > ROOT/NN.meta 2> ROOT/NN.stderr`，其中`INVOCATION`只可逐字替换为上一行完整curl invocation。
`GatedSinglePidSpawn`启动这个唯一child；release literal恰为`veronica-f4-release-v1<LF>`，SHA-256=
`bf26699448c97707de5282619d7e1daa71d870412de7b91d71547cf206cbb0a2`，不是credential。child先在lease写
`ready<TAB>PID<LF>`并阻塞，不能在收到exact token前到达curl。controller读取leaf返回的lease raw bytes，要求ready行唯一、
PID等于spawn返回的positive decimal PID，并用scoped ps/lsof确认恰由该PID持有exact lease；随后必须先把
`gate.state=held`、PID、process identity和ready receipt持久化并闭合，再另写`gate.state=release_authorized`及其write
sequence。后一write的durable exit/quiescence、reread/live closure全部成功且fresh pre-monotonic未越界后，controller
才向private pipe写exact token并关闭write end；把token write的actual bytes/Digest、pre/post monotonic与result存为
`release_receipt`。leaf/writer结果unknown时按可能已release处理，不得再写token。child接受token时在lease追加唯一
`released<TAB>PID<LF>`，然后关闭fd 3/4并经`exec`进入env/curl；同一PID跨bash-to-env-to-curl保持不变。controller只等待
该exact PID；wait取得的durable integer exit/quiescence分别记录为`client_exit`/`client_quiescence`，并要求exit与meta
embedded exitcode相等。`client_process_identity={bash_path,bash_sha256,script_sha256,curl_path,curl_sha256}`必须逐字绑定
locked values与skeleton预持久化的完整SCRIPT Digest；不得以全局process listing或command-name match替代PID ownership。

gate状态封闭域为`predeclared | held | release_authorized | released | closed_without_release | gate_timeout |
release_failed | outcome_unknown`。只有PID/identity已durable、authorization write闭合、token write receipt valid且lease
恰含同PID的ready/released两行时才为`released`并允许curl capture参与inspection。spawn到PID持久化间中断时，尚无
release authority；controller release end关闭后child只会EOF/30-second timeout并自终止。distinct recovery必须先读取
task-owned lease：若fd仍open，root-scoped lsof提供该PID并须再以exact PID证明terminal；若lease/ready尚不可证明，保持
blocked，不能用absence猜测未spawn。`release_authorized`后的token write outcome unknown已有durable PID，按可能release
处理，先证明该PID terminal，再只读既有bounded capture并进入phase failure。EOF/timeout/wrong token、ready/PID mismatch、
EPIPE或durable exits 69..73都不得形成source evidence；PID复用或quiescence unknown保持blocked并进入distinct recovery。
child的pre-exec `ulimit`在运行前把`NN.body`、`NN.headers`、`NN.meta`、`NN.stderr`与`NN.gate.lease`每个regular
file hard cap为262144 bytes；curl的`--max-filesize 262144`继续作为body的独立语义限制。`client_output_cap_receipt`
必须逐file记录setup、actual bytes、wait kind/value、overflow/file-limit signal与result；任何cap failure、任一file超限、
client signal/nonzero或meta不完整都使node unsuccessful，只允许保存bounded partial bytes供failure/cleanup，且不得启动
parser或validator。
不使用`--location`、`--insecure`、cookie、authentication或并发。API node content type只接受
`application/json`或`application/vnd.github+json`及可选charset；raw node只接受`text/plain`及可选charset，
且body必须是UTF-8。其他类型不得支撑claim。

API body必须先用以下`ExactCommandBody`（实际SCRIPT按上述唯一prefix/`exec ` composition形成）
`/usr/bin/env -i LC_ALL=C /usr/bin/jq --stream -ne '[inputs] | DUPLICATE_FILTER' BODY > ROOT/NN.duplicate.json 2> ROOT/NN.duplicate.stderr`
检查required
paths的property occurrence各恰好一次；`-n`与单一`[inputs]`聚合不可省略，避免合法JSON是否含final LF改变stream
closure event分组。direct scalar/empty-container event构成一个完整occurrence；non-empty container从首个descendant
event开始，到该property的immediate-child close event结束；与property path相同的parent-close event不构成新occurrence。
duplicate gate成功后，再用以下`ExactCommandBody`
`/usr/bin/env -i LC_ALL=C /usr/bin/jq -cse 'if length == 1 then (.[0] | TYPED_PROJECTION_FILTER) else error("json-root-count") end' BODY > ROOT/NN.projection.json 2> ROOT/NN.projection.stderr`
输出恰一行canonical projection；`length == 1`拒绝额外JSON root。任一步nonzero、duplicate/missing path、type
不符或额外尾随JSON均使对应predicate `unknown`，禁止regex/string extraction。Duplicate gate的occurrence计数函数
同时覆盖scalar、empty container与non-empty container，固定为
`def n($q): reduce .[] as $e ({n:0, active:false}; ($e[0]) as $p | if (($p | length) >= ($q | length) and $p[0:($q | length)] == $q and ((($e | length) == 1 and $p == $q) | not)) then (if (.active | not) then .n += 1 | .active = true else . end) | if ((($e | length) == 2 and $p == $q) or (($e | length) == 1 and ($p | length) == (($q | length) + 1))) then .active = false else . end else .active = false end) | .n;`。四个filter exact text为：

- `ReleaseDuplicateFilter`：`def n($q): reduce .[] as $e ({n:0, active:false}; ($e[0]) as $p | if (($p | length) >= ($q | length) and $p[0:($q | length)] == $q and ((($e | length) == 1 and $p == $q) | not)) then (if (.active | not) then .n += 1 | .active = true else . end) | if ((($e | length) == 2 and $p == $q) or (($e | length) == 1 and ($p | length) == (($q | length) + 1))) then .active = false else . end else .active = false end) | .n; n(["id"]) == 1 and n(["tag_name"]) == 1 and n(["draft"]) == 1 and n(["prerelease"]) == 1 and n(["published_at"]) == 1`
- `ReleaseProjectionFilter`：`. as $r | if (($r | type) == "object" and ($r.id | type) == "number" and $r.id > 0 and ($r.id | floor) == $r.id and ($r.tag_name | type) == "string" and ($r.published_at | type) == "string" and ($r.draft | type) == "boolean" and ($r.prerelease | type) == "boolean") then {id:$r.id,tag_name:$r.tag_name,draft:$r.draft,prerelease:$r.prerelease,published_at:$r.published_at} else error("release-schema") end`
- `TagRefDuplicateFilter`：`def n($q): reduce .[] as $e ({n:0, active:false}; ($e[0]) as $p | if (($p | length) >= ($q | length) and $p[0:($q | length)] == $q and ((($e | length) == 1 and $p == $q) | not)) then (if (.active | not) then .n += 1 | .active = true else . end) | if ((($e | length) == 2 and $p == $q) or (($e | length) == 1 and ($p | length) == (($q | length) + 1))) then .active = false else . end else .active = false end) | .n; n(["ref"]) == 1 and n(["object"]) == 1 and n(["object","type"]) == 1 and n(["object","sha"]) == 1`
- `TagRefProjectionFilter`：`. as $r | if (($r | type) == "object" and ($r.ref | type) == "string" and ($r.object | type) == "object" and ($r.object.type | type) == "string" and ($r.object.sha | type) == "string") then {ref:$r.ref,object:{type:$r.object.type,sha:$r.object.sha}} else error("tag-ref-schema") end`

命令中的filter placeholder必须逐字替换为对应exact text；完整SCRIPT的Digest必须已在attempt skeleton持久化。两个
parser SCRIPT的regular outputs/stderr都由预执行`ulimit`逐file hard cap为262144 bytes并各物化valid
`OutputCapReceipt`；cap setup failure、file-limit signal、overflow或partial output一律不能支撑parser success。每个jq退出后必须先保存exit status、quiescence及两个
output files的type/bytes/Digest。只有duplicate gate exit=`0`、`NN.duplicate.json`恰为`true<LF>`且duplicate stderr
empty才可启动typed projection。typed projection的shell redirection可能在parser nonzero时留下empty/partial
`ROOT/NN.projection.json`与nonempty stderr；两个files仍保留到receipt self-check，记录实际bytes/Digest，但
`projection_json=null`且不能
支撑任何predicate。只有projection exit=`0`、文件恰一行、可由同一typed filter重读且无额外bytes时，才记录
`projection_json`为该行去除final LF后的exact JSON。URL派生和qualification只能消费该有效projection，不得直接消费
writer手抄值。HTTP `capture_complete`与JSON projection成功是两个独立字段；projection失败不改变body receipt，
但该API node不能支撑claim或TAG派生。P2对API node重复相同parser流程，并要求duplicate/projection exits、有效
projection JSON与实际projection file Digest均和P1相等；parser output不能代替raw-body QuoteRange/BindingUse。

TAG派生必须由以下`ExactCommandBody`组成完整prefix-bearing SCRIPT并经`ReceiptCapturePrimitive`以`512/512` cap执行：`/usr/bin/env -i LC_ALL=C /usr/bin/jq -er '.tag_name as $t | select(($t | test("^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")) and (($t | contains("..")) | not)) | $t' ROOT/NN.projection.json`
产生唯一一行string；exit=`0`且恰一行才映射`release-tag-valid=positive`，exit=`4`且零输出映射`negative`，其他
exit/output cardinality映射`unknown`，不得派生TAG。`release-not-draft`与`release-not-prerelease`分别由
`/usr/bin/env -i LC_ALL=C /usr/bin/jq -e '.draft == false' ROOT/NN.projection.json`和
`/usr/bin/env -i LC_ALL=C /usr/bin/jq -e '.prerelease == false' ROOT/NN.projection.json`判断。release recency predicate必须由
`/usr/bin/env -i LC_ALL=C /usr/bin/jq -e --arg started STARTED '. as $r | (($r.published_at | test("^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$")) and (try (($r.published_at | fromdateiso8601) as $p | ($started | fromdateiso8601) as $s | (($p | todateiso8601) == $r.published_at and ($s | todateiso8601) == $started and $p >= ($s - 31536000) and $p <= $s)) catch false))' ROOT/NN.projection.json`
判断。P1的`STARTED`必须逐字来自同attempt有效`RealtimeUTCReceipt.utc`，P2用自己的reread attempt receipt重新计算
recency并要求state不漂移；所有SourceNote/P2 receipt timestamps必须逐字来自适用的`RealtimeUtcSource` success，匹配
UTC second-precision lexical form`YYYY-MM-DDTHH:MM:SSZ`，不允许自由字符串或等价offset form。tag-ref identity predicate必须由
`/usr/bin/env -i LC_ALL=C /usr/bin/jq -e --arg tag TAG '. as $r | ($r.ref == ("refs/tags/" + $tag) and ($r.object.type == "commit" or $r.object.type == "tag") and ($r.object.sha | test("^[0-9a-f]{40}$")))' ROOT/NN.projection.json`
判断。draft、prerelease、recency与tag-ref四条boolean commands只接受恰一个boolean output：true/exit=`0`映射
对应predicate `positive`，false/exit=`1`映射`negative`，其他exit/output映射`unknown`。TAG只使用前述single-string
规则；所有命令的完整SCRIPT、raw capture与`OutputCapReceipt`进入对应TypedDerivation receipt，只消费structured
projection，不得改用shell regex。

P1 最多 24 total attempts、每 resolved node 最多一次；P2 最多 24 total attempts且只对P1 successful nodes各
独立重读一次。`attempt_index`是P1/P2共享、从1开始严格连续递增且永不复用的整数。固定traversal到达可resolved
URL后，writer/reviewer先把含`attempt_index`、`node_id`、`attempt_started_at=null`、
`attempt_state=realtime_armed_no_exit`、`primary_url`、`attempt_started_realtime_receipt=null`、`client_pid=null`、
`gate={gate_id,controller_instance_id,lease_path=ROOT/NN.gate.lease,release_fd=3,lease_fd=4,
gate_timeout_seconds=30,release_token_sha256=bf26699448c97707de5282619d7e1daa71d870412de7b91d71547cf206cbb0a2,
file_cap_bytes=262144,state=predeclared,pid=null,ready_receipt=null,authorization_write_seq=null,release_receipt=null,
terminal_receipt=null}`、预填且绑定当前ROOT/NN/URL的完整gated `client_process_identity`、
`body_utf8_validator_identity`、`body_utf8_script_digest`及API
node适用的`parser_id`（raw node为null）、其余结果字段为`null`且`capture_complete=false`的完整SourceNote/
P2ReReadReceipt skeleton持久写入本canonical plan。完整skeleton成功
出现于canonical bytes本身就是唯一allocation commit point：该index立即正式分配且永久计数；随后的重新读取、字段与
新plan Digest核对只是一道realtime gate，不改变allocation。核对失败触发对应P1F/P2F、仍消费该index且禁止任何spawn；
skeleton写入失败且canonical bytes中没有完整skeleton才不分配index。随后按顺序取得monotonic `m0`、执行
`RealtimeUtcSource`、取得其durable exit/quiescence后立即取得monotonic `m1`，并持久化
`RealtimeUTCReceipt={attempt_index,node_id,source_identity,m0,realtime_exit,realtime_quiescence,stdout_bytes,
stdout_sha256,stderr_bytes,stderr_sha256,epoch_seconds,utc,lexical_valid,epoch_roundtrip_valid,m1}`。持久化该receipt的
write `W_i`要求`W_i.prior_write_closure.post_monotonic<=m0<=m1<=W_i.pre_monotonic_i<=
action_deadline_monotonic`；不得使用`W_i.last_monotonic`作为m0下界。与前一个有效receipt还必须令
`dE=current.epoch_seconds-
previous.epoch_seconds`满足`dE+1 >= current.m0-previous.m1`且`dE-1 <= current.m1-previous.m0`，否则固定为
`host_or_tool_drift`。首个UTC anchor只证明当前locked host kernel realtime observation；其外部准确性是本切片的显式
assumption，不冒充外部time attestation。

只有RealtimeUTCReceipt有效时，才可在同一次content-first canonical write把`attempt_started_at=utc`、
`attempt_state=source_armed_no_exit`持久化；该writer durable exit=`0`、quiescence=`terminal`且exact reread通过后立即
调用一次`GatedSinglePidSpawn`。child ready/PID核验成功后，下一canonical write先持久化`gate.state=held`、
`client_pid`、ready/lease/process receipts；其live closure闭合后再以独立write持久化`gate.state=release_authorized`与
`authorization_write_seq`。只有后一write闭合且fresh release pre-sample仍不超过deadline，才写一次token；token write
后的fresh sample固定为`source_release_monotonic`，要求
`m1<=source_release_monotonic<=action_deadline_monotonic`且`source_release_monotonic-m1<=5.000000000`。首次
post-client durable update必须记录完整release receipt、lease released line和`attempt_state=source_released_no_exit`；
两次authorization write之间或之后不得运行其他normal action。已分配后即使中断发生在realtime、gated spawn、PID
commit或release边界也不得复用/retry；`realtime_armed_no_exit`表示realtime launch可能跨越，
`source_armed_no_exit`表示尚未证明release，`source_released_no_exit`表示token可能已让curl运行但尚无durable client exit。
任一armed state恢复都按`armed_no_exit_on_resume`停止并服从gate/PID recovery。client启动失败、DNS/TLS/HTTP error、timeout、
rate limit、truncation和3xx同样计数。未resolved TAG node直接持久记录`attempt_index=null`、
`attempt_state=not_attempted`和`not_attempted_reason`，不计attempt。P1+P2合计不得超过48 attempts；每阶段用下述
monotonic elapsed control保守限制为不超过30 minutes；locked realtime output只用于审计与source recency，不控制时限。
任一`RealtimeUtcSource`或curl无durable exit/quiescence unknown时，旧phase不得读取或补写其output；distinct recovery
必须先从process identity/OS observation证明相应旧process terminal quiescent，再只读actual capture并进入phase failure，
不得把recovery变成新的realtime/source attempt。

每phase最多持久化一个
`TimeoutCutpointReceipt={phase,cutpoint_id,action_id,action_kind,object_ref,attempt_ref,action_started,
pre_monotonic,first_over_deadline_monotonic,action_exit,action_quiescence,process_identity,existing_output_receipts,
state_before,state_after,forced_fact=deadline_exceeded}`。`action_kind`封闭域恰为`preflight | root_create |
canary_generator | canary_validator | attempt_realtime | source_gate_spawn | source_gate_ready |
source_gate_authorization | source_gate_release | curl | duplicate_parser | projection_parser |
body_utf8_validator | quote_extract | quote_stat | quote_digest | quote_base64 | quote_utf8_validator |
typed_derivation | assessment_reduction | cleanup | canonical_write`。preflight/root/canary/cleanup/canonical write的
`attempt_ref=null`；其他kind取实际attempt，尚未绑定时也为null。`object_ref`必须是对应canary case、SourceNote、
QuoteRange、TypedDerivation、reduction或cleanup action ID。

任一normal action的pre-sample首次大于deadline时不得启动，receipt固定`action_started=false, action_exit=null,
action_quiescence=not_started`。action在界内启动且取得durable terminal outcome后，首个post-sample越界时保存actual
exit/quiescence与已产生allowlisted bounded outputs；这些bytes只用于failure/cleanup receipt，不能进入success、predicate
或reduction。action无durable exit或quiescence unknown时不得写cutpoint、不得读其output，直接进入distinct recovery。
`state_after`按kind唯一归约：preflight/root/canary为`timeout_finalized`，已创建root只进入cleanup；attempt realtime保留
已持久armed state且禁止source；gate spawn/ready/authorization在release前越界时禁止token、等待exact PID自终止并令
gate=`gate_timeout|closed_without_release`，gate release durable failure令`release_failed`，durable success但post-sample越界
则保留PID/release receipt并令`source_released_no_exit`后等待client；curl为`completed_uninspected`并令completion
realtime=null、capture flags=false；parser/
body validator也令SourceNote=`completed_uninspected`且未闭合字段只能actual-or-null；Quote action令已分配KK=
`timeout_invalid`且禁止BindingUse；typed derivation令`execution_state=timeout_finalized,result=null,polarity=null`；
assessment reduction令`reduction_status=not_completed,total_result=null`；cleanup保留actual outcome并继续封闭cleanup；
canonical write只保留最后durable bytes，write outcome unknown则distinct recovery。若curl在
`source_release_monotonic<=deadline`后返回但首个sample越界，必须保存client durable exit/quiescence及existing bounded
files并使用上述curl projection，永远不能成为successful node。

首个cutpoint后唯一允许顺序为：持久化durable cutpoint/action outcome；关闭全部已分配对象为failure/best-effort；停止
新source；核对indices；在ROOT存在时执行allowlist/recorded PID/lsof检查；删除ROOT；核验ROOT absence与recorded PID
absence；取得terminal monotonic；写W_T；执行一次terminal-publication realtime bracket；写W_(T+1)及其他三个failure
readers。该suffix的action/clock samples可大于deadline，但禁止新attempt、phase-action realtime、source、retry、parser、
validator、QuoteRange/BindingUse、TypedDerivation、assessment reduction或使用timeout output支撑success。PhaseReceipt必须
引用唯一cutpoint；`terminal_monotonic>=first_over_deadline_monotonic>action_deadline_monotonic`，所以
`deadline_exceeded=true, within_deadline=false`且正常`phase_actions_closed`不得被伪造为true。W_T后唯一realtime例外仍是
恰一次、不可重试且只审计publication completion的`TerminalPublicationRealtimeReceipt`。cleanup无residue时first-match
reason=`phase_timeout`；有residue时优先`cleanup_failure`并保留`deadline_exceeded=true`；cutpoint schema、kind projection或
suffix membership无效才另令`phase_protocol_failure=true`。

P1与P2共享唯一`PhaseTerminalReason` enum：`in_progress | complete | complete_0_0_0 | input_drift |
host_or_tool_drift | source_attempt_stopped | review_finding | reread_failure | phase_timeout | task_interrupted |
armed_no_exit_on_resume | completed_uninspected_on_resume | budget_violation | cleanup_failure |
phase_protocol_failure`；不得为P2另建、缩减或重命名terminal域。阶段tuple transition与new-phase initialization是
两个不同writes，禁止合并。先只执行四reader content-first transition；它可持久化前一phase的
`PhaseTransitionRecord`，但不得创建新phase receipt。四writer全部durable exit=`0`、quiescence=`terminal`且四reader
exact reread/self-check成功后，立即取得`transition_completed_monotonic`，才在task context形成live
`FourReaderTransitionReceipt`。只有持有该receipt的同一
uninterrupted controller才可取得新phase anchor；anchor acquisition是receipt后唯一允许的initialization action。

随后以新phase canonical-only `W_1`持久化恰一个命名slot`P1PhaseReceipt`或`P2PhaseReceipt`，另三reader不写，其值为
`PhaseReceipt={phase=P1|P2, phase_entry_transition_evidence, phase_realtime_anchor, phase_started_at,
phase_started_monotonic, deadline_at, action_deadline_monotonic, phase_action_receipts, timeout_cutpoint_receipt,
last_monotonic, terminal_realtime_receipt, terminal_at, terminal_monotonic, terminal_facts, terminal_reason,
within_deadline}`。两个slot在本canonical plan各最多一次且
不得改名；slot名而非receipt内可能invalid的字段提供唯一引用。`phase_entry_transition_evidence`必须逐字段复制同一
controller当前持有的live `FourReaderTransitionReceipt`，包括其transition completion monotonic与pre-W1四reader
hashes；持久副本只供后继重证，不替代live authority。创建slot前只允许按上述顺序取得
`MonotonicTimeSource m0 -> RealtimeUtcSource -> MonotonicTimeSource m1`来形成
`PhaseRealtimeAnchor={source_identity,m0,realtime_exit,realtime_quiescence,stdout_bytes,stdout_sha256,stderr_bytes,
stderr_sha256,epoch_seconds,utc,lexical_valid,epoch_roundtrip_valid,m1}`。`PhaseRealtimeAnchorValidity=valid`当且仅当source
identity逐字匹配locked `RealtimeUtcSource`，`phase_entry_transition_evidence.transition_completed_monotonic<=m0<=m1`，
realtime有durable exit=`0`与quiescence=`terminal`，stdout/stderr bounds、bytes/Digests、empty stderr、single-line
lexical form与epoch/UTC round-trip全部有效；不得引用attempt receipt的prior-write-closure等式。任一call failure即不开始
phase并停止。`phase_started_at=anchor.utc`；`deadline_at`由locked jq
把`anchor.epoch_seconds+1800`转换并canonical round-trip为同一UTC lexical form，只作审计提示。
`phase_started_monotonic=anchor.m0`，要求`m0<=m1`；`action_deadline_monotonic`按decimal exact加法恰等于
`phase_started_monotonic + 1800.000000000`。anchor后立即取得`pre_monotonic_1`，要求
`anchor.m0<=anchor.m1<=pre_monotonic_1<=action_deadline_monotonic`；`W_1.last_monotonic=pre_monotonic_1`，
`phase_action_receipts=[]`、`timeout_cutpoint_receipt=null`、`terminal_realtime_receipt=null`、`terminal_at=null`、
`terminal_monotonic=null`、`terminal_facts=null`、
`terminal_reason=in_progress`、`within_deadline=null`。`PhaseInitializationValidity=live_valid`当且仅当
`phase_entry_transition_evidence`与当前live receipt逐字段相等、target tuple/token正确、anchor validity有效、W1 schema/
clock/equalities有效，且同一controller观察到`W_1` durable exit=`0`、writer/lock quiescence=`terminal`、exact reread和
live closure全部成功；它是entry authorization，不是尚未terminal的`PhaseReceiptValidity`。只有该live validity成立后才
允许preflight、capture-root creation、source request或inspection。transition后、anchor/W1间或W1 confirmation前中断时禁止原计划resume；distinct recovery必须先证明旧
four-reader/canonical writers、locks与clock process terminal quiescent，再重读actual state。target tuple、working-tree
外观receipt或缺失W1都不授权phase action。

每个phase维护从1开始连续的`CanonicalWriteSequence`。写入`W_i`前取得`pre_monotonic_i`；待写bytes必须含
`CanonicalWriteClock={write_seq=i, prior_last_monotonic, prior_write_closure, pre_monotonic_i}`。
`W_1.prior_last_monotonic=null`且`W_1.prior_write_closure=null`；对`i>1`，`prior_last_monotonic`必须等于
`W_(i-1)` bytes的`last_monotonic`，并逐字持久化上一写入的
`PriorWriteClosure={write_seq=i-1, writer_exit, writer_quiescence, post_monotonic}`。`W_i`返回durable integer且
writer/lock quiescence=`terminal`后，controller立即取得`post_monotonic_i`，只在task context形成
`LiveWriteClosure_i`；任何canonical write都不得包含或声称持有自己的post sample，也不得仅为持久化该sample递归创建
clock-only write。所有路径都要求fresh samples非递减，下一次semantic canonical write必须持久化上一live closure。
在`deadline_exceeded`尚未成立的normal/success prefix，只有同一uninterrupted controller持有valid closure且所有fresh
samples不超过deadline，才可执行下一项预声明normal action；对`i>1`固定要求
`prior_last_monotonic<=prior_write_closure.post_monotonic<=按声明顺序发生的本次action samples<=pre_monotonic_i<=
action_deadline_monotonic`。首个sample超过deadline后，立即进入不可逆timeout suffix；该suffix仍要求相同顺序与
closure chain，但允许其action/pre/post samples大于deadline，且动作集合必须逐项属于上述`TimeoutCutpointReceipt`封闭suffix、W_T
publication、恰一次terminal-publication completion bracket、W_(T+1)及其他reader的failure transition，不得回到normal
action。每次write bytes中的`last_monotonic`恰等于其中全部persisted closure/action/pre-write samples的最大值。任何
receipt不得拿包含当前`pre_monotonic_i`的`last_monotonic`反向约束更早的action sample；它也不冒充当前writer的live post sample。

每次preflight、root、realtime/source spawn、inspection与cleanup前后仍调用`MonotonicTimeSource`；其pre/post samples与
动作exit/quiescence由紧随的semantic canonical write一并持久化。若当前write的live closure或任一action sample在其
预定successor write前因中断而未持久化，不得恢复旧phase或补写外观success；固定进入`task_interrupted` recovery。
任何回退、invalid output或command failure立即停止success path。current monotonic超过
`action_deadline_monotonic`时不可逆固定`deadline_exceeded=true`并禁止新的attempt/recency/phase-action realtime、
source spawn、retry、redirect、JSON projection、UTF-8 validation、QuoteRange/BindingUse derivation或assessment
reduction；只允许上述封闭timeout suffix。terminal receipt `W_T` durable terminal后恰一次、不可重试的
`TerminalPublicationRealtimeReceipt` bracket是唯一realtime例外，只审计publication且不属于phase action interval。
该一步滞后closure是对canonical write post sample唯一例外，
因而每个semantic write只打开一个由下一semantic write关闭的有限publication link，不形成即时写回递归。

root/process/open-handle cleanup attempt与最终检查也属于该phase。最终cleanup inspection后总是立即取得
`m_cleanup`。若`m_cleanup>action_deadline_monotonic`，不得启动phase-action realtime，冻结
`terminal_realtime_receipt=null`、`terminal_at=null`、`terminal_monotonic=m_cleanup`与`deadline_exceeded=true`。若
`m_cleanup<=action_deadline_monotonic`，立即取得terminal bracket的m0；m0若已越界则同样不启动realtime并以m0冻结
上述timeout fields；m0仍在界内时才运行一次`RealtimeUtcSource`并取得m1，持久化完整
`TerminalRealtimeReceipt={source_identity,m0,realtime_exit,realtime_quiescence,stdout_bytes,stdout_sha256,
stderr_bytes,stderr_sha256,epoch_seconds,utc,lexical_valid,epoch_roundtrip_valid,m1}`。receipt valid且m1仍在界内时
`terminal_at=receipt.utc, terminal_monotonic=receipt.m1`；有durable terminal receipt但invalid时保留全部actual fields、
不可解析项为null，令`terminal_at=null, terminal_monotonic=receipt.m1, host_or_tool_drift=true`；receipt valid但m1越界时
保留receipt但令`terminal_at=null, terminal_monotonic=receipt.m1, deadline_exceeded=true`。realtime无durable exit或
quiescence unknown时不得写W_T，进入distinct recovery。由此冻结terminal fields并结束phase action interval。
此后只允许把已冻结的terminal receipt持久化，不再执行或补记任何phase action；该只写publication的完成时刻不反向
改变terminal fields或30-minute action interval。最终cleanup/action closure先由terminal `PhaseReceipt` publication
`W_T`持久化；`W_T`返回durable integer且writer/lock quiescence=`terminal`后，立即按
`MonotonicTimeSource m0 -> RealtimeUtcSource -> MonotonicTimeSource m1`取得publication completion receipt，再由紧随的
content-first transition `W_(T+1)`通过`PhaseTransitionRecord`持久化`W_T` closure并归约
effective reason。`W_(T+1)`及其他三个reader writer只由task-context `FourReaderTransitionReceipt`确认，不要求在自身
bytes记录自己的post completion；这份task-context receipt不能被未来任务消费。terminal receipt writer取得durable
integer exit且quiescence=`terminal`后才可
重读canonical bytes并形成该transition；
durable nonzero或receipt invalid由下述reducer进入`phase_protocol_failure`。无durable exit或quiescence未证明时，本计划
不得写后继transition或声称已进入P1F/P2F，只保留最后可证明的P1/P2 current tuple并停止；owner只能另行索引并授权
distinct recovery plan，不能把外观success receipt当作有效输入。该recovery的首个可执行gate必须先从原任务身份、
process/lock ownership及适用OS observation证明旧canonical writer与lock均已terminal quiescent；在此之前不得读取、
重锁或改写canonical/four-reader targets，也不得source read。若旧writer/lock无法唯一识别或quiescence仍unknown，
recovery保持blocked；只有该证明闭合后才可读取并重锁actual state。terminal receipt
持久化全部boolean
`TerminalFacts={cleanup_residue, deadline_exceeded, budget_violation, armed_no_exit_on_resume,
completed_uninspected_on_resume, task_interrupted, input_drift, host_or_tool_drift, source_attempt_stopped,
reread_failure, review_finding, phase_actions_closed, phase_protocol_failure}`。每个fact必须由该phase已持久化的
attempt/preflight/review/cleanup记录重算；`cleanup_residue`恰等于最终root/process/open-handle/residue非零；非null
`terminal_at`必须由上述valid `TerminalRealtimeReceipt`逐字给出，timeout branch必须为null，
`within_deadline`恰等于
`terminal_monotonic <= action_deadline_monotonic`；`deadline_exceeded`恰等于
`terminal_monotonic > action_deadline_monotonic`，不得由UTC比较产生。任何host sleep、controller suspension/resume
或task interruption一旦可观察都固定`task_interrupted=true`，不得继续旧phase。P1的`phase_actions_closed=true`当且仅当24个node均有final SourceNote或冻结的
not-attempted record、`P1Utf8CanaryReceipt=valid`、全部allocated indices/QuoteRanges/BindingUses/738 PredicateRecords/12 role cells/36 pair cells/
total reduction已持久化并通过self-check、全部gate/PID/output-cap/TypedDerivation skeleton-command chains与有限leaf DAG
有效、所有`W_1..W_(T-1)` closures及action samples已持久化、没有pending
inspection/action且最终cleanup inspection已结束；terminal `W_T`只由紧随的transition关闭。P2则当且仅当
`P2Utf8CanaryReceipt=valid`、每个P1 successful node均有final P2ReReadReceipt、自有gate/cap/TypedDerivation链有效、
全部indices/rechecks/verdict/counts已持久化并通过self-check、没有pending reread/inspection/write且最终cleanup inspection
已结束。`protocol_schema_invalid`恰表示receipt schema、finite-leaf DAG、gate、cap、cutpoint kind projection、suffix membership、
skeleton/command或write-clock chain任一无效；`phase_protocol_failure=true`当且仅当`protocol_schema_invalid=true`，或其余
11个failure facts全部false而`phase_actions_closed=false`。多个failure facts可同时为true，但下述first-match只产生一个
terminal reason。

`terminal_reason`只能由下列从上到下first-match reducer产生，后项不得覆盖前项：`cleanup_residue ->
cleanup_failure`；`deadline_exceeded -> phase_timeout`；`budget_violation -> budget_violation`；
`armed_no_exit_on_resume -> armed_no_exit_on_resume`；`completed_uninspected_on_resume ->
completed_uninspected_on_resume`；`task_interrupted -> task_interrupted`；`input_drift -> input_drift`；
`host_or_tool_drift -> host_or_tool_drift`；`reread_failure -> reread_failure`；`review_finding -> review_finding`；
`source_attempt_stopped -> source_attempt_stopped`；`phase_protocol_failure -> phase_protocol_failure`；P1的
`phase_actions_closed=true`且所有前项均false时为`complete`；P2的`phase_actions_closed=true`、review=`0/0/0`且
所有前项均false时为`complete_0_0_0`。`PhaseReceiptValidity=valid`只在W_T durable terminal后计算，当且仅当对应
命名slot恰存在一次，且receipt schema、persisted `phase_entry_transition_evidence`及其completion-before-anchor
inequality、anchor validity、W1、完整`phase_action_receipts`/write-closure chain与finite leaf DAG、gate/PID/cap/
TypedDerivation chains、最多一个cutpoint及其kind/state projection、normal-prefix/timeout-suffix action membership、terminal
realtime receipt/null分支、timestamp/equation、适用`P1Utf8CanaryReceipt|P2Utf8CanaryReceipt`、TerminalFacts全部
derivation、first-match reason及phase-specific success reason均逐字有效；slot缺失、重复、仍为initial `in_progress`或任一
其他情况都恰为`invalid`。W1后的entry只消费上述`PhaseInitializationValidity=live_valid`，不预先声称terminal
PhaseReceipt valid。
后继transition另行持久化
`PhaseTransitionRecord={phase, phase_receipt_ref=P1PhaseReceipt|P2PhaseReceipt, phase_receipt_validity,
recorded_terminal_reason, terminal_publication_realtime_receipt, terminal_publication_postwrite_monotonic,
terminal_publication_completed_at, terminal_publication_completed_monotonic,
terminal_publication_exit, terminal_publication_quiescence,
effective_terminal_reason}`。`phase_receipt_ref`必须取`phase`要求的literal slot名；slot不存在
或不能唯一解引用时仍保留该literal ref并判invalid。`recorded_terminal_reason`唯一域为`PhaseTerminalReason | null`：
被引用receipt恰存在一次且其`terminal_reason`是域内string时逐字复制，否则固定为`null`。
`terminal_publication_realtime_receipt=TerminalPublicationRealtimeReceipt={source_identity,m0,realtime_exit,
realtime_quiescence,stdout_bytes,stdout_sha256,stderr_bytes,stderr_sha256,epoch_seconds,utc,lexical_valid,
epoch_roundtrip_valid,m1}`；durable terminal failure保留全部actual fields，无法解析的fields为`null`，不得只保留UTC。
`terminal_publication_postwrite_monotonic=receipt.m0`、`terminal_publication_completed_at=receipt.utc`、
`terminal_publication_completed_monotonic=receipt.m1`。`W_(T+1).prior_write_closure`必须逐字等于
`{write_seq=T,writer_exit=terminal_publication_exit,writer_quiescence=terminal_publication_quiescence,
post_monotonic=receipt.m0}`，并要求
`PhaseReceipt.terminal_monotonic<=receipt.m0<=receipt.m1<=W_(T+1).pre_monotonic_i`；source identity、exit/quiescence、
stderr empty、bytes/Digests、lexical与epoch round-trip都按locked `RealtimeUtcSource`规则从tracked receipt重算。
`terminal_publication_exit`取terminal receipt writer的durable integer或无exit时
为`null`；`terminal_publication_quiescence=terminal|unknown`。W_T或realtime call无durable exit/quiescence unknown时
禁止写transition，进入distinct recovery；不得伪造null transition。两者有durable terminal receipts时，effective
reason按下列顺序唯一归约：PhaseReceipt valid、W_T exit=`0`/quiescence=`terminal`、完整realtime receipt valid且上述
closure/equalities成立，但`receipt.m1 > action_deadline_monotonic`时为`phase_timeout`；同样前置成立且
`receipt.m1 <= action_deadline_monotonic`时才恰等于recorded reason；其余任何durable-terminal情况无论外观字段为何都
固定`phase_protocol_failure`。这样terminal receipt publication
不会反向改写`terminal_at`或phase action interval，但跨deadline的writer不能保留外观success。该record只在phase
terminal后的后继content-first transition写入，不改写原PhaseReceipt；因此invalid或late-publication的
`complete|complete_0_0_0`都优先、唯一地进入P1F/P2F，不能进入success。
因cleanup failure优先，late cleanup failure必须记
`terminal_reason=cleanup_failure, deadline_exceeded=true, within_deadline=false`，同时保留两个事实。P1只有`complete`
且`PhaseTransitionRecord.effective_terminal_reason=complete`时可继续，P2只有effective reason=
`complete_0_0_0`时可继续；共享enum中的其他terminal值、任何invalid receipt或已有durable exit且quiescent的
publication非成功都进入对应P1F/P2F。无durable exit或quiescence unknown严格服从上文stop/recovery分支，不声称
已经进入failure tuple。
所有3xx均禁止跟随并记`unknown`；HTTP status非200、unexpected content type、body超过262144 bytes或不能证明
complete capture也均记该node `unknown`。这些client/HTTP/content-type/body-limit条件只参与下文
`capture_complete`归约，不单独形成success；`successful node`只由下文唯一规范等式定义，所有P2 traversal、
predicate admissibility与reduction只能引用该等式，不得在其他位置复制或缩减条件。禁止Git clone、package registry install和
archive/model/artifact download。

P1与P2各只允许创建一个task-local capture root，分别使用
`/usr/bin/mktemp -d /tmp/veronica-f4-p1.XXXXXX`和`/usr/bin/mktemp -d /tmp/veronica-f4-p2.XXXXXX`。root closed
allowlist恰为上述八个fixed canary entries，加上每个allocated attempt的以下entries；任何其他entry触发P1F/P2F。
每个attempt在对应root恰只允许
`NN.gate.lease`、`NN.body`、`NN.headers`、`NN.meta`、`NN.stderr`五个source lifecycle/capture files，以及UTF-8 validation产生的
`NN.utf8`、`NN.utf8.stderr`；API attempt还允许上述typed parser创建`NN.duplicate.json`、`NN.duplicate.stderr`、
`NN.projection.json`与`NN.projection.stderr`，raw attempt禁止这四个files，
每个实际物化的QuoteRange还恰允许对应`NN.quote.KK`、`NN.quote.KK.stderr`、`NN.quote.KK.utf8`与
`NN.quote.KK.utf8.stderr`四个entries；`KK`与该node的`quote_id`末段一一对应且按1..16连续分配，未被QuoteRange
引用、重复或额外的slice entry一律触发P1F/P2F。
curl的六字段write-out必须完整写入
`NN.meta`，其中`exitcode`是durable client-exit receipt；shell仍可观察时必须立即保存shell exit status并与该字段
相等，否则停止。完整六字段meta存在后，先把canonical skeleton持久更新为`completed_uninspected`并记录client
exit；随后用与start相同的monotonic-bracketed `RealtimeUtcSource`形成并持久化
`attempt_completed_realtime_receipt`与`attempt_completed_at`，再运行本地hash/size/parser inspection；不得在inspection
前覆盖同一`NN`文件。该realtime失败固定为`host_or_tool_drift`且不能支撑successful node。release已证明但meta不完整则
保持`source_released_no_exit`；release本身未证明则保持`source_armed_no_exit`。明确观察到exec/start failure时可记
`client_start_failed`，但无持久证据时不得猜测。

每个P1 SourceNote必须记录：`node_id`、`attempt_index`、`attempt_started_at`、`attempt_completed_at`、
`attempt_started_realtime_receipt`、`attempt_completed_realtime_receipt`、`gate`、`source_release_monotonic`、
`attempt_state=realtime_armed_no_exit|source_armed_no_exit|source_released_no_exit|completed|completed_uninspected|client_start_failed|not_attempted`、
`primary_url`、`client_pid`、`client_process_identity`、`client_output_cap_receipt`、`client_exit`, `client_quiescence`、`http_status`、
`content_type`、`size_download`、`url_effective`、`redirect_url`、`body_bytes`、`body_sha256`、`header_sha256`、
`meta_sha256`、`stderr_sha256`、`body_utf8_validator_identity`、`body_utf8_script_digest`、`body_utf8_exit`、
`body_utf8_quiescence`、`body_utf8_output_path`、`body_utf8_output_regular`、`body_utf8_output_bytes`、
`body_utf8_output_sha256`、`body_utf8_stderr_path`、`body_utf8_stderr_regular`、`body_utf8_stderr_bytes`、
`body_utf8_stderr_sha256`、`body_utf8_output_cap_receipt`、`body_utf8_valid`、`parser_id`、
`projection_json`、`capture_self_check`、`capture_complete`、
`duplicate_gate_exit`、`duplicate_gate_quiescence`、`duplicate_gate_output_bytes`、
`duplicate_gate_output_sha256`、`duplicate_gate_stderr_bytes`、`duplicate_gate_stderr_sha256`、
`duplicate_gate_output_cap_receipt`、`projection_exit`、
`projection_quiescence`、`projection_bytes`、`projection_sha256`、`projection_stderr_bytes`、
`projection_stderr_sha256`、`projection_output_cap_receipt`、`limitation`和`not_attempted_reason`。每个非null时间都必须
逐字等于对应valid `RealtimeUTCReceipt.utc`并使用UTC second-precision `YYYY-MM-DDTHH:MM:SSZ`；
不适用字段显式为`null`。`parser_id={duplicate_filter_id,duplicate_script_digest,projection_filter_id,
projection_script_digest}`必须绑定上述exact expanded commands与当前ROOT/NN。`body_bytes`取实际regular body file长度，
`body_sha256`是实际captured bytes Digest；
partial body也必须记录长度/Digest但不得支撑claim。只有完整meta及其embedded exit存在但尚未完成size/hash/parser
inspection时才记`completed_uninspected`；三个armed states与`completed_uninspected`均已消耗attempt且触发P1F。
`body_utf8_valid=true|false|null`必须由上述exact `Utf8Validator`严格解码完整actual body bytes产生。只有durable
exit=`0`、quiescence=`terminal`、`NN.utf8.stderr` regular/empty且`NN.utf8` regular并且bytes、length与SHA-256均逐字
等于`NN.body`时为`true`；durable
nonzero或任一不等时为`false`，body缺失或无durable exit为`null`，禁止replacement decoding。P1/P2对API与raw nodes
都执行并重算该检查；shell exit必须立即持久化进对应SourceNote/P2ReReadReceipt的`body_utf8_exit`，同时记录两file
receipts、validator executable identity并重核其hash/codesign。partial validator output也保留至self-check，但不能支撑
valid。
每个body validator及duplicate/projection parser还必须保存对应valid `OutputCapReceipt`；任一cap failure令相关结果
invalid。`capture_complete=true`只能由以下等式产生：attempt state=`completed`、适用phase UTF-8 canary receipt valid、start与
completion `RealtimeUTCReceipt`都valid、`attempt_started_at=start.utc`、`attempt_completed_at=completion.utc`、
gate state=`released`且ready/PID/authorization/release/lease receipts全部valid、
`start.m1<=source_release_monotonic<=completion.m0<=completion.m1<=action_deadline_monotonic`且上述5-second release
bound成立、`client_pid`是release前已durable的positive decimal PID、`client_process_identity`绑定上述locked
controller-shell/exec-curl script、`client_exit=0`、`client_quiescence=terminal`、meta恰好解析出六个字段且embedded
`exitcode=client_exit`、`url_effective=primary_url`、
`redirect_url`为空、`http_status=200`、
content type允许、client/parser/validator的全部适用output cap receipts valid、`body_utf8_valid=true`、
`body_bytes=size_download<=262144`、body/header/meta/stderr及两个UTF-8 files均存在且各自不超过262144 bytes并记录
Digest，且validator output与body等长同Digest；不能由writer直接指定。P1 writer必须在删除root前逐attempt用actual
files重算这些字段、核对exact per-attempt file allowlist和
API projection的存在/exit/bytes/Digest规则，并记录`capture_self_check=true|false`；任一false触发P1F。所有inspection
完成并持久写入canonical plan后才可把attempt改为`completed`。`successful node`恰等于
`capture_complete=true && capture_self_check=true`，不得使用其他定义。

每个被semantic predicate引用的source事实必须先记录为
`QuoteRange={quote_id, node_id, quote_start_byte, quote_byte_length, quote_extraction_receipt, quote_base64,
quote_sha256}`。`quote_extraction_receipt=QuoteExtractionReceipt={extractor_identity,script_digest,extractor_exit,
extractor_quiescence,slice_path,slice_regular,slice_bytes,slice_sha256,stderr_path,stderr_regular,stderr_bytes,
stderr_sha256,stat_command_exit,stat_command_quiescence,stat_command_stdout,stat_command_stdout_bytes,
stat_command_stdout_sha256,stat_command_stderr_bytes,stat_command_stderr_sha256,digest_command_exit,
digest_command_quiescence,digest_command_stdout,digest_command_stdout_bytes,digest_command_stdout_sha256,
digest_command_stderr_bytes,digest_command_stderr_sha256,base64_command_exit,base64_command_quiescence,
base64_command_stdout,base64_command_stdout_bytes,base64_command_stdout_sha256,base64_command_stderr_bytes,
base64_command_stderr_sha256,
utf8_validator_identity,utf8_script_digest,utf8_exit,utf8_quiescence,utf8_output_path,utf8_output_regular,utf8_output_bytes,
utf8_output_sha256,utf8_stderr_path,utf8_stderr_regular,utf8_stderr_bytes,utf8_stderr_sha256,
extractor_output_cap_receipt,stat_output_cap_receipt,digest_output_cap_receipt,base64_output_cap_receipt,
utf8_output_cap_receipt}`；所有path、exit、
bytes/Digests与stdout必须由上述exact template、locked stat/OpenSSL commands及`Utf8Validator`重算，所有stderr都必须
empty。digest stdout必须恰为`<lowercase-64-hex><SPACE>*<exact-slice-path><LF>`的locked `openssl -r` single-line form，
Base64 stdout必须满足下述canonical form；每个cap receipt都必须valid，regular outputs受262144-byte file cap且
stat/hash/Base64 pipe outputs分别受512/512/1368-byte leaf cap，不得由writer截取或重排command output。
运行每个extractor前必须先以canonical write持久化对应QuoteRange skeleton：ID、node、offset/length、exact slice/
stderr/UTF-8 paths、tool identities与expanded script Digests已填充，所有action outcome、quote bytes/Digest/Base64为null。
该write及live closure闭合后才可执行extractor；任一skeleton/write/action no-exit或中断不得复用KK或补写success。
`quote_id=qr/<node_id>/<1..16>`且在P1全局唯一；offset为完整body的zero-based byte offset，`quote_byte_length`为
`1..1024`的十进制整数。`quote_base64`必须是locked encoder从exact slice产生的RFC 4648 standard alphabet、按输入
长度使用规范`=` padding（长度为3的倍数时无padding）、无空白/换行的canonical Base64；P2必须从独立slice得到逐字
相同输出，`quote_sha256`
按decoded bytes计算，并必须逐字等于receipt的slice SHA-256；`quote_base64`必须逐字等于receipt的Base64 stdout。
decoded bytes必须是successful node完整body从`quote_start_byte`开始的连续exact bytes；只有quote-level validator
exit=`0`、UTF-8 output与slice等长同Digest且stderr empty时，该slice才可作为有效UTF-8 source text，不得凭source
silence构造。每个node最多16个distinct QuoteRanges；
重叠或相同range不能复制以规避上限。PredicateRecord再通过
`BindingUse={quote_id, polarity=positive|negative}`引用range；同一quote_id可被任意多个不同predicate records复用，
但同一record内每个quote_id最多一次、每个record最多32个uses。`positive`表示range明确满足该predicate的规范含义，
`negative`表示明确反驳；含糊或无陈述不得创建use。range上限只约束原文片段，不约束predicate引用数；超出range或
per-record use上限时对应未保留predicate=`unknown`，不得扩大上限。

每个P2 successful-node重读必须产生同字段的`P2ReReadReceipt`，另含`p1_attempt_index`、`p1_body_sha256`、
`body_digest_equal`、P2自己的`typed_derivation_skeleton_refs`/`typed_derivation_command_receipts`及逐条
`QuoteRecheck={quote_id, node_id, quote_start_byte, quote_byte_length, quote_extraction_receipt, quote_base64,
quote_sha256, bytes_equal}`。
P2 reviewer必须核验
P1/P2 attempt indices连续不重复、P1 retained receipt的字段/schema/等式内部一致，并以P2当前capture files独立
使用同一frozen `Utf8Validator`严格重算full-body `body_utf8_valid`且要求P1/P2均为`true`，以P2自己的valid
RealtimeUTCReceipt重新计算release recency且要求P1/P2 state不漂移，再重算P2 receipt、完整body Digest、每个QuoteRange
offset/length/canonical Base64/decoded bytes/Digest与全部
BindingUses。P1 root已按阶段边界删除，P2不得声称
重新检查P1 header/meta/stderr files；这些P1 Digests只保留writer self-check provenance，P2的独立性来自同URL完整
body/quote重读与其自身files。任一reread failure、body drift、缺失quote或binding不一致都是P2非零finding；
不得在review中静默改写P1 record。进入P3B/P3R时，本canonical plan逐字记录P2 reviewer verdict与上述
receipts/Digests，另三reader只记录verdict/counts/plan Digest；临时root删除后仍可从tracked four-path set重算，
不得新增source fact。发现任一遗留`realtime_armed_no_exit`、`source_armed_no_exit`、`source_released_no_exit`或
`completed_uninspected`时禁止
新attempt/spawn/resume/retry；
只允许从已有capture files形成best-effort receipt、持久记录全部已分配indices/next index/停止原因，进入P1F/P2F，
再cleanup。P1/P2正常或失败cleanup的固定顺序均为：停止新请求 -> canonical plan持久化全部已分配attempt的
terminal/best-effort record -> 核验index连续不复用 -> 核验root entries恰为八个canary files加allocated-attempt allowlist并
把canary/attempt final Digests持久化 -> 在root仍存在时以recorded PIDs和`lsof -nP +D ROOT`核验所有已启动
curl/date/iconv/process terminal、每个gate lease已无open fd且root无open handle -> 删除唯一root -> 核验root不存在并只对recorded PIDs做scoped absence
检查 ->
写canonical PhaseReceipt terminal。PhaseReceipt terminal写入是该phase最后一个record write；另三reader摘要/Digest
只随随后预声明的P1F、P2、P2F或P3B/P3R content-first transition写入，不属于已终止phase，也不得反向改写其
terminal facts。每次后继transition必须在task context冻结
`FourReaderTransitionReceipt={source_phase, target_tuple, target_token, canonical_exit, main_tf00_exit,
plans_index_exit, status_exit, writer_quiescence, reread_exit, self_check_exit, transition_completed_monotonic,
exact_four_hashes}`；四个writer按上述字段顺序
串行执行，全部取得durable exit=`0`且quiescence=`terminal`后，才可重读四文件、核对exact tuple/token/hash/links并运行
该transition的self-check；self-check exit=`0`后立即取得的valid monotonic sample逐字成为
`transition_completed_monotonic`。`source_phase`只能为`P0|P1|P2|P3B`，target tuple/token必须恰为下文从该source可达的
预声明组合，`exact_four_hashes`是四个path到SHA-256的完整map。只有全部exit=`0`才形成live receipt，并且只有同一
uninterrupted controller可据此执行紧随的P1/P2 anchor acquisition与canonical-only W1；W1必须持久化该receipt的完整
`phase_entry_transition_evidence`副本并满足`transition_completed_monotonic<=anchor.m0`，只有
`PhaseInitializationValidity=live_valid`后才授权其他phase action。tracked target tuple、persisted evidence、live
transition receipt或W1中任一个单独存在都不授权下一phase。任一writer/reread/
self-check nonzero、无durable exit、中断或
quiescence unknown都不形成receipt，保持source/runtime禁止并停止，由distinct indexed ProjectControl recovery
successor处理。该successor的首个可执行gate必须先唯一识别所有旧four-reader writers/locks并证明它们terminal
quiescent；证明完成前不得读取、重锁或写四reader，任一unknown保持blocked。随后才可重锁actual partial reader state；
恢复任务不得伪造或复用旧task-context receipt。四reader target state只允许
`in_progress|blocked`，因此完全写入但未确认的bytes仍fail closed；cleanup再次中断只允许cleanup-only continuation，
不允许source read。特别地，transition完成但W1缺失、W1存在但live closure缺失、或transition/W1任一
no-exit/quiescence unknown都只能由distinct recovery记录`phase_protocol_failure`并重锁actual state，原计划不得续跑。

## Research qualification

单个 family candidate 只有同时满足以下全部条件才是 `research-qualified`；这仍不是 final mature admission：

1. source 明确对应 actual released provider product，拥有 capability execution semantics；protocol、SDK、HTTP/
   process framework、thin adapter 或 repository custom wrapper 本身不成立。
2. exact release metadata必须含非空release ID、上述合法`tag_name`、`draft=false`、`prerelease=false`，且
   `published_at`位于该release node记录的`attempt_started_at - 365 * 24 hours`至`attempt_started_at`闭区间；
   source timestamp也必须逐字匹配`YYYY-MM-DDTHH:MM:SSZ`，并在`fromdateiso8601 -> todateiso8601` round-trip后
   与原字符串逐字相等，再按UTC instant比较。offset、fractional-second或calendar-invalid form均明确映射
   `release-recent=negative`。该相对365天release-recency window是本research对`active upstream`的完整
   确定性定义，不是最终maturity判据。exact tag-ref必须含与TAG逐字一致的
   `ref=refs/tags/TAG`、`object.type=commit|tag`和40位小写hex `object.sha`；exact-tag README/LICENSE必须successful。
   official source、license和supported host/runtime也必须有exact-tag source-backed fact；缺少security policy/
   SBOM/signature/checksum只能记录供应链gap，不能由知名度补齐。
3. `http-sse-provider` 必须明确支持 HTTP response 中的 SSE event stream；NDJSON、WebSocket、普通 chunked
   bytes 或 Streamable HTTP without verified SSE 不得静默映射。
4. `subprocess-stdio-provider` 必须是每 operation 可由 caller 启动和拥有的 actual process，request/stream/
   terminal 可经 stdin/stdout/stderr 或 documented CLI boundary 观察；只是连接后台 daemon 的 CLI 不成立。
5. official source 必须正向证明可在已声明host上进行无credential、无public-network runtime且使用synthetic input
   的bounded local execution；仅仅未明确排除offline/local或依赖常识推断不成立，source silence=`unknown`。
   model/runtime/artifact 尚未锁定可保留为 next-preflight gap，但明确不支持当前 macOS arm64 且没有已声明的
   alternative bounded host 时确定排除。
6. streaming、explicit cancellation、bounded failure/terminal与usage observation均必须由exact-release official
   source正向描述native/documented mechanism；本阶段不允许以future thin adapter补齐任何一项。断开连接、EOF、
   HTTP 200、process exit 0、missing usage或adapter自行推算不能冒充相应semantic fact。

Pair `research-qualified` 还必须满足以下全部条件：

- 两个candidate是不同actual products，execution engine的owner与codebase均不同；不得复用、嵌入或委托给同一
  backend/core，也不得只是同一product server/CLI、同一binary dual mode或同SDK wrapper。
- `http-sse-provider`是provider-owned persistent HTTP service；`subprocess-stdio-provider`是每operation由caller
  spawn、own、cancel、reap的stdio child。两者的process topology与lifecycle ownership必须正向闭合。
- wire/framing、cancel、failure-terminal、cleanup四维中至少三维有source-backed具体机制差异；只写“不同”或
  protocol label不同不成立。
- engine ownership、wire protocol/framing、process topology、state ownership、cancel path、failure terminal、
  cleanup lifecycle与shared components八维均无`unknown`。shared-components inventory必须闭合，并证明不存在共同
  execution、framing、cancel、state或lifecycle owner；仅共享操作系统或通用序列化格式不自动构成veto。

任一条件未闭合均为`material-difference-unproven`，不能组成qualified pair。

### Evidence-to-predicate normalization

P1不得从quotes直接手写cell state。Predicate universe由以下suffix sets与subject IDs的笛卡尔积唯一生成：

- `CandidateCommonSuffixes`恰11项：`actual-provider-product`（含actual released product与capability execution
  semantics）、`release-id-valid`、`release-tag-valid`、`release-not-draft`、`release-not-prerelease`、
  `release-recent`、`tag-ref-bound`、`exact-tag-readme-present`、`exact-tag-license-present`、
  `official-source-bound`、`license-identified`。
- `RoleCommonSuffixes`恰7项：`host-supported`、`bounded-local-without-credential-or-public-network`（同时要求无credential且runtime
  不需要public network）、`synthetic-input-supported`、`native-streaming`、`native-explicit-cancellation`、
  `native-bounded-failure-terminal`、`native-usage-observation`。这些必须按role分别取证，不能在同candidate的HTTP与
  stdio role间复用结论。
- `HttpSuffixes`恰2项：`http-sse-event-stream`、`persistent-provider-owned-http-service`；前者由role reducer消费，
  后者由pair reducer消费。
- `StdioSuffixes`恰6项：`per-operation-caller-spawn`、`caller-owned-process`、
  `stdio-request-stream-terminal`、`caller-cancel`、`caller-reap`、`not-daemon-client`。
- `PairClosureSuffixes`恰8项：`engine-ownership-closed`、`wire-framing-closed`、`process-topology-closed`、
  `state-ownership-closed`、`cancel-path-closed`、`failure-terminal-closed`、`cleanup-lifecycle-closed`、
  `shared-components-inventory-closed`。
- `PairDifferenceSuffixes`恰4项：`wire-framing-different`、`cancel-path-different`、
  `failure-terminal-different`、`cleanup-lifecycle-different`。这些predicate的`negative`专指source-backed“机制相同”，
  不是缺少“机制不同”证据。
- `PairVetoSuffixes`恰3项：`shared-execution-core`、`invalid-http-vs-stdio-topology`、
  `shared-critical-owner`；这里`positive`表示veto被明确证明，`negative`表示veto被明确反驳，source silence仍unknown。

Source node ID恰为`source/<candidate-id>/<release|tag-ref|readme|license>`。Subject ID域恰为
`candidate/<candidate-id>`、`role/<candidate-id>/<http|stdio>`与
`pair/<http-candidate-id>/<stdio-candidate-id>`；predicate ID恰为`<subject-id>/<suffix>`。每个适用ID必须且只能
物化一个`PredicateRecord={predicate_id, subject_id, binding_uses, derivation_refs, limitation_codes, state}`。
`binding_uses`按`quote_id`排序去重，derivation refs排序去重；
`limitation_codes`也排序去重且只允许`source-silent | node-unsuccessful | parser-failed | quote-limit |
ambiguous-wording | source-conflict | structural-same-candidate | invalid-binding-ref | subject-mismatch |
polarity-mismatch | derivation-missing | derivation-extra | derivation-invalid | bilateral-evidence-missing |
raw-field-binding-missing`。完整P1恰有24个SourceNotes、6个candidate subjects、12个role cells、36个ordered pair
cells和738个PredicateRecords：`6*11 + 12*7 + 6*2 + 6*6 + 36*(8+4+3) = 738`；缺失、重复或额外record是schema error。

每个BindingUse引用的QuoteRange node必须服从下述admissibility matrix；“same candidate”逐字指node ID中的
candidate恰等于subject ID中的对应candidate。任何未列出的node、derivation、polarity或use cardinality均不允许：

| Predicate suffix class | Allowed successful nodes | Mandatory typed derivation | Binding requirement | Allowed state |
|---|---|---|---|---|
| `actual-provider-product` | same-candidate `readme` | none | 至少一个same-subject semantic use | `positive|negative|conflict|unknown` |
| `release-id-valid` | same-candidate `release` | `release-id-v1`恰一条 | 覆盖raw `id` | `positive|unknown` |
| `release-tag-valid` | same-candidate `release` | `release-tag-v1`恰一条 | 覆盖raw `tag_name`且polarity与derivation一致 | `positive|negative|unknown` |
| `release-not-draft` | same-candidate `release` | `release-not-draft-v1`恰一条 | 覆盖raw `draft`且polarity一致 | `positive|negative|unknown` |
| `release-not-prerelease` | same-candidate `release` | `release-not-prerelease-v1`恰一条 | 覆盖raw `prerelease`且polarity一致 | `positive|negative|unknown` |
| `release-recent` | same-candidate `release` | `release-recent-v1`恰一条 | 覆盖raw `published_at`且polarity一致 | `positive|negative|unknown` |
| `tag-ref-bound` | same-candidate `tag-ref` | `tag-ref-bound-v1`恰一条 | uses联合覆盖raw `ref/object.type/object.sha`且polarity一致 | `positive|negative|unknown` |
| `exact-tag-readme-present` | same-candidate `readme` | `node-success-v1`恰一条 | 零个use | `positive|unknown` |
| `exact-tag-license-present` | same-candidate `license` | `node-success-v1`恰一条 | 零个use | `positive|unknown` |
| `official-source-bound` | same-candidate `release|readme` | none | 至少一个same-subject semantic use | `positive|negative|conflict|unknown` |
| `license-identified` | same-candidate `license` | none | 至少一个same-subject semantic use | `positive|negative|conflict|unknown` |
| all RoleCommon, Http and Stdio suffixes | same-candidate `readme` | none | 至少一个绑定到exact role subject的use；`host-supported`也必须明确证明该exact role在bounded host可执行，HTTP/stdio结论不得互相复用 | `positive|negative|conflict|unknown` |
| all PairClosure suffixes | pair两candidate各自的`readme` | none | positive或negative均须两侧各至少一个use；positive表示该维两侧owner/mechanism/inventory已完整识别，negative表示source明确证明至少一侧该维不闭合 | `positive|negative|conflict|unknown` |
| all PairDifference suffixes | pair两candidate各自的`readme` | none | positive或negative均须两侧各至少一个use；positive表示两侧具体机制不同，negative表示具体机制相同 | `positive|negative|conflict|unknown` |
| all PairVeto suffixes | pair两candidate各自的`readme` | none | positive或negative均须两侧各至少一个use；positive分别表示shared core、错误拓扑或shared critical owner成立，negative表示对应veto被双侧证据明确反驳 | `positive|negative|conflict|unknown` |

每条有command的derivation在P1/P2都必须先以独立canonical write持久化唯一
`TypedDerivationSkeleton={derivation_id,predicate_id,operation,attempt_ref,input_refs,input_digests,expanded_argv,
expanded_script_sha256,tool_identity,execution_state=armed_no_exit,command_receipt=null,result=null,polarity=null}`。
适用operation恰为`release-tag-v1 | release-not-draft-v1 | release-not-prerelease-v1 | release-recent-v1 |
tag-ref-bound-v1`；input refs必须已durable并逐字绑定同attempt projection、TAG与适用STARTED receipt。skeleton ID一经
出现即分配，不得删除、复用或retry；其writer durable exit=`0`、quiescence=`terminal`、exact reread和live closure
全部成功后才可执行一次由完整prefix-bearing SCRIPT定义的command。durable command terminal后，紧随write保存leaf raw
capture、cap receipt、tool/argv/input binding与clock samples；全部在deadline内才令`execution_state=complete`并按下表
产生result/polarity。首个post sample越界按`TimeoutCutpointReceipt`保存actual command但固定
`execution_state=timeout_finalized,result=null,polarity=null`。command或outcome write无durable exit、quiescence unknown或
中断时，原phase不得读取output、补写或retry，skeleton保持armed并进入distinct recovery。P2必须创建自己的skeleton和
receipt，不得复用P1 command结果。`release-id-v1`与两个`node-success-v1`不运行command且不创建skeleton。

`TypedDerivation={derivation_id, predicate_id, polarity=positive|negative|null, input_refs, operation, execution_state,
command_receipt,result}`的ID恰为
`td/<predicate-id>`，只允许上表八类structured predicates各一条。operation/result/polarity mapping唯一为：

| Derivation | Exact operation | Result domain and mapping |
|---|---|---|
| `release-id-v1` | valid ReleaseProjection中的integer `id > 0` | `valid -> positive`; projection invalid/absent -> `unknown` |
| `release-tag-v1` | 本计划exact TAG command | one string + exit 0 -> `positive`; zero output + exit 4 -> `negative`; otherwise `unknown` |
| `release-not-draft-v1` | 本计划exact draft command | one true + exit 0 -> `positive`; one false + exit 1 -> `negative`; otherwise `unknown` |
| `release-not-prerelease-v1` | 本计划exact prerelease command | one true + exit 0 -> `positive`; one false + exit 1 -> `negative`; otherwise `unknown` |
| `release-recent-v1` | 本计划exact recency command与该attempt `STARTED` | one true + exit 0 -> `positive`; one false + exit 1 -> `negative`; otherwise `unknown` |
| `tag-ref-bound-v1` | 本计划exact tag-ref command与same-candidate TAG | one true + exit 0 -> `positive`; one false + exit 1 -> `negative`; otherwise `unknown` |
| `node-success-v1` for README | same-candidate README SourceNote success equation | true -> `positive`; false -> `unknown` |
| `node-success-v1` for LICENSE | same-candidate LICENSE SourceNote success equation | true -> `positive`; false -> `unknown` |

只有实际执行上述jq command的derivation才有非null
`CommandReceipt={capture_leaf_revision,script_digest,exit,quiescence,stdout_base64,stdout_text,stdout_bytes,
stdout_sha256,stdout_overflow,stderr_base64,stderr_text,stderr_bytes,stderr_sha256,stderr_overflow,
output_cap_receipt}`；它必须绑定exact operation、same-attempt projection/TAG/STARTED inputs，且stdout/stderr各不超过512
bytes。`release-id-v1`与两个`node-success-v1`不启动新command并固定`command_receipt=null`。有command的derivation缺失
pre-execution skeleton/closure，或receipt/cap/exit/quiescence/output与result mapping不一致，或stderr nonempty时，
derivation invalid，不得支撑state。

Typed derivation不得消费writer解释或未绑定自然语言。除两个`node-success-v1`外，derivation消费的每个raw source
field都必须由上表要求的same predicate/polarity BindingUses及其QuoteRanges覆盖；parser output不能代替raw-body quote。Structured
record的state逐字等于有效derivation mapping，semantic record必须有零derivation refs。任一ref不存在、引用
unsuccessful/disallowed/cross-subject node、predicate或polarity不匹配、mandatory derivation缺失/额外、raw fields未覆盖，
或derivation operation/input/result不可重算时，该record强制`state=unknown`并加入对应closed limitation code。

对admissible semantic records，令`P`为去重后的positive BindingUses，`N`为negative BindingUses；candidate/role
record至少一个同subject use即可计入对应集合，pair record只有该polarity同时含HTTP candidate与stdio candidate
两侧各至少一个use才可计入，否则state=`unknown`并加入`bilateral-evidence-missing`。state只能由以下total
equation产生，禁止writer直接指定：`P!=empty && N!=empty -> conflict`；`P!=empty && N=empty -> positive`；
`P=empty && N!=empty -> negative`；`P=empty && N=empty -> unknown`。positive必须是source明确满足规范predicate，
negative必须是source明确反驳；同义推断、社区常识、source silence与future adapter只能是unknown。P2逐record核验
subject/node admissibility、全部QuoteRange bytes/BindingUses、derivation cardinality/polarity与可重算性；不得在reread时重新解释或
新增predicate evidence。

### Cell-level three-value reducers

每个HTTP role的required set恰为该candidate的11个CandidateCommon、该role的7个RoleCommon与
`http-sse-event-stream`共19项；每个stdio role的required set恰为11个CandidateCommon、7个RoleCommon与6个
StdioSuffixes共24项。按以下顺序唯一归约：

1. 任一required record=`conflict`，cell=`unknown`。
2. 否则任一required record=`negative`，cell=`deterministically_excluded`；negative在此只可能来自明确反证，
   不能由缺证产生。
3. 否则全部required records=`positive`，cell=`qualified`。
4. 其余一律`unknown`；source silence、缺node/quote、含糊措辞、推断或future adapter都不能构成exclusion。

每个pair cell必须物化其15个pair PredicateRecords，并另消费两侧role state、HTTP的
`persistent-provider-owned-http-service`、stdio的六个topology records及两侧subject ID。按以下顺序唯一归约：

1. 若任一role cell=`deterministically_excluded`、pair ID中的`http-candidate-id == stdio-candidate-id`、任一
   PairVeto record=`positive`、HTTP
   persistent-service或stdio topology required record=`negative`，或四个PairDifference records中至少两个=
   `negative`，pair=`deterministically_excluded`，即使其他record仍unknown。处于`conflict`的record不算veto。
2. 否则，任一role cell=`unknown`，HTTP/stdio topology、4个difference或3个veto records中任一=
   `unknown|conflict`，或8个closure中任一=`negative|unknown|conflict`，pair=`unknown`。
   `material-difference-unproven`在没有第一步hard veto时只映射为`unknown`。
3. 否则，两role均`qualified`、HTTP persistent-service与stdio六项均`positive`、8个closure均`positive`、3个veto
   均`negative`，且4个difference全部已确定并至少3个=`positive`时，pair=`qualified`。
4. 任何未被前三项覆盖的状态为schema error并使total result=`unknown`，不得由writer另行解释。

## Total reduction

P1 assessment record 必须包含每个candidate的四个SourceNotes、release/license/host/capability fields，显式列出
12个role cells及各自qualification/limitations，并按上述固定row-major顺序列出全部36个HTTP/SSE x stdio
cross-product pair cells。任何缺行、重复ID或额外cell都使total result=`unknown`。按以下顺序短路，前一分支
一旦满足便是唯一结果：

1. `research-qualified-pair`：至少一对满足上述两个 single-candidate rules 与完整 materiality rules；该结果优先于
   与合格pair无关的candidate/node/combination unknown。所有合格pair保持可见，不以评分选择赢家；该结果当前只形成
   future input candidate。只有本计划先到P3R、再由distinct indexed delivery plan完成正式交付，且owner随后另行明确
   授权，才可索引dependency/runtime lock preflight plan；本结果、本P0/P2 review或P3R blocked tuple均不提供该授权。
2. `no-research-qualified-pair-in-frozen-universe`：不存在合格pair，12个role cells全部已确定为`qualified`或
   `deterministically_excluded`且零`unknown`，并且36个pair cells全部=`deterministically_excluded`。这允许单个
   role合格但所有组合被materiality veto的情形；不得外推到universe外，不形成T5 fail。
3. `unknown`：前两项均不满足时的唯一结果，包括任何仍可能影响pair存在性的required node/field/role/combination
   未闭合、来源冲突、family mapping含糊、host/runtime未决或materiality未证。

附加字段 `f1_clarification_required` 只在 F1 文本存在无法通过保守 F4 admission verifier解决的实质自相冲突时
为 `true`；候选缺失、host不兼容、依赖成本或结果 unknown 都不能反推修改 F1。所有结果固定：
`technical_admission=false`、`dependency_admission=false`、`runtime_authorization=false`。

## 所有权边界与阶段

本 successor 唯一 writable paths 恰为：

- `plans/TF00_F4_PROVIDER_MATURITY_MATERIALITY_RESOLUTION.md`
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`
- `plans/README.md`
- `STATUS.md`

F4 readiness plan、r24/F1、R63/R64、`feasibility/**`、`spec/**`、BP05、Contract/Application/Module 与其他计划
全部只读。已存在 reader changes予以保留并在current bytes追加；index保持为空。

当前baseline另有
`DeliveryPrecondition={state=blocked, reason=untracked-readiness-and-current-reader-link-targets, effect=P3R-unreachable}`：
F4 readiness及三个reader引用的多个current predecessor/history plans不在HEAD，精确stage本计划四路径会产生
非自包含Commit。该缺口不阻止P0-P3 source-level resolution，但本计划不得修改、stage或提交这些外部paths。
只有owner另行索引并授权一个独立predecessor/current-reader completeness计划及local Commit，使本四路径的所有
Repository-local Markdown link targets和必要current inputs都可从新HEAD递归读取，随后重新锁定baseline/input
hashes并让未参与者对本四路径与P3R handoff readiness review=`0/0/0`，DeliveryPrecondition才可转`met`并允许P3R。
该外部Commit不得被本计划的既有source review冒充，也不得把其余用户untracked work整包纳入。

本计划的可执行生命周期恰在P3B或P3R停止。即使未来`DeliveryPrecondition=met`，本计划也不允许stage、创建Git
object、更新ref、形成Commit或把四reader改写为`accepted`。owner必须先索引一个distinct delivery plan，重新锁定其
execution baseline、四reader exact bytes与全部Repository-local inputs，并为file publication、candidate review、
Commit/CAS、unknown-outcome recovery及accepted closeout分别定义新的Scope、stop conditions、receipts和授权。
本计划P0/P2 review、source-read authorization、P3R tuple、task-context `FourReaderTransitionReceipt`以及任何
working-tree text都不能替代该后继计划或授权。未来delivery plan必须先以自身tracked P0 handoff-confirmation record
和独立`0/0/0` review持久闭合以下全部条件：按上述规则证明所有旧four-reader writers/locks terminal quiescent；从其
actual baseline重读四reader；独立重算P2 PhaseReceipt/transition、assessment reduction、DeliveryPrecondition、links与
exact hashes；确认没有未决partial transition。该P0确认前不得delivery mutation；任一unknown/failure保持blocked。
因此外观P3B/P3R bytes永远不是可单独消费的handoff evidence。

下列P0-P3R是第十八版曾提议但未获授权执行的historical design；第十八轮非零review后，唯一实际terminal为
`P0F tuple={f4-maturity-materiality-resolution, blocked, source_controller_prerequisite_unavailable, four-path-static-ProjectControl}`；
token=`f4-maturity-materiality-source-controller-prerequisite-unavailable-v1`。P0F记录原始reviews与有效`3/7/0`、
确认零source attempts并移交distinct execution-prerequisite resolution；它不授权修正或进入下列任何后续阶段。保留下列文字仅为解释rejected
candidate曾试图定义的边界，不是current plan、authority或可消费input：

1. P0：historical tuple=`{f4-maturity-materiality-resolution, in_progress, plan_review, four-path-static-ProjectControl}`；
   token=`f4-maturity-materiality-plan-review-v1`。写入本计划、normalize四reader、静态检查；
   两份independent exact reviews必须各自=`0/0/0`。任一非零finding停止，corrected bytes必须由两者重新review，
   不得进入P1。
2. P1 tuple=`{f4-maturity-materiality-resolution, in_progress, bounded_source_assessment, four-path-source-assessment-ProjectControl}`；
   token=`f4-maturity-materiality-source-assessment-v1`。
   仅P0两份reviews各自=`0/0/0`且owner source authorization有效后，四reader content-first切换，按冻结
   并形成live transition receipt；随后按上述独立anchor/W1顺序取得`PhaseInitializationValidity=live_valid`，两者同时
   有效后才按冻结
   nodes/protocol/budget执行
   一次read-only HTTPS assessment并记录完整SourceNotes/total reduction；不得增加URL或retry。
3. P1F tuple=`{f4-maturity-materiality-resolution, blocked, source_assessment_stopped, four-path-source-assessment-ProjectControl}`；
   token=`f4-maturity-materiality-source-assessment-stopped-v1`。`PhaseInitializationValidity=live_valid`后，在同一
   uninterrupted controller内观察到input/host/client/parser漂移、阶段超时、incomplete attempt inspection、attempt/
   budget违规或cleanup/open-handle不闭合，且所有相关process/writer都有durable terminal outcome与quiescence时，本plan
   记录已分配attempts、best-effort receipts、停止原因和residue state，另三reader记录摘要/plan Digest；四reader进入
   P1F。entry/W1 interruption、任何no-exit或quiescence unknown都不由本计划写P1F，只能进入上述distinct recovery。
   不得在本计划
   retry或恢复source reads；恢复只允许owner另行索引distinct ProjectControl successor，不授权technical/runtime。
   只有`PhaseTransitionRecord.effective_terminal_reason=complete`可进入P2；其他effective reason都进入P1F。
   `in_progress`不得当作terminal或success，`complete_0_0_0`对P1无效。
4. P2 tuple=`{f4-maturity-materiality-resolution, in_progress, assessment_review, four-path-source-assessment-ProjectControl}`；
   token=`f4-maturity-materiality-assessment-review-v1`。
   冻结P1 exact four paths及hashes，四reader transition receipt形成后由未参与writer者按上述独立anchor/W1顺序取得
   `PhaseInitializationValidity=live_valid`；两者同时有效才可按P2 reread协议独立review=`0/0/0`。
5. P2F tuple=`{f4-maturity-materiality-resolution, blocked, assessment_review_failed, four-path-source-assessment-ProjectControl}`；
   token=`f4-maturity-materiality-assessment-review-failed-v1`。P2不另设`P2Terminal`或`P2TerminalReason`域；只有
   `PhaseTransitionRecord.effective_terminal_reason=complete_0_0_0`可进入P3；其他effective reason全部进入P2F，
   `in_progress`不得进入P3，`complete`对P2无效。本canonical plan记录exact finding与P2
   receipts；若review未完成则记录`P2ReviewVerdict=not_completed`、`PhaseTransitionRecord.effective_terminal_reason`
   和`finding_counts=null`，
   不得伪造非零counts。另三reader只记录verdict/terminal/counts/plan Digest；四reader
   content-first进入P2F。只有同一uninterrupted controller已观察到全部相关process/writer的durable terminal outcome与
   quiescence时，才允许完成receipt/cleanup finalization；entry/W1 interruption、任何no-exit或quiescence unknown只能
   进入distinct recovery，不由本计划写P2F。不得在同计划source reread、选择性改写或retry。
   恢复source access只允许owner另行索引distinct ProjectControl successor，显式消费本计划的frozen assessment/review，
   不授权technical/runtime。
6. P3B tuple=`{f4-maturity-materiality-resolution, blocked, delivery_handoff_precondition_unmet, four-path-static-ProjectControl}`；
   token=`f4-maturity-materiality-delivery-handoff-precondition-unmet-v1`。若P2=`0/0/0`而当前DeliveryPrecondition仍blocked，
   本plan逐字记录review verdict/receipts/assessment hashes，另三reader记录verdict/counts/plan Digest；四reader
   content-first进入P3B并运行record-only static self-check。只允许owner另行索引/授权上述completeness计划，不授权
   本计划stage/Commit、dependency、technical或runtime。
7. P3R tuple=`{f4-maturity-materiality-resolution, blocked, delivery_plan_required, four-path-static-ProjectControl}`；
   token=`f4-maturity-materiality-delivery-plan-required-v1`。仅在P2=`0/0/0`、DeliveryPrecondition=`met`、new
   baseline/input hashes重锁且P3R handoff readiness独立review=`0/0/0`后，四reader才可content-first进入P3R并做
   record-only static self-check。P3R是本计划的terminal blocked handoff boundary，不是success、ready或delivery
   authority；完成后停止，只允许owner另行索引、审查并授权distinct delivery plan。不得在本计划等待或消费
   candidate-delivery/local Commit授权，也不得执行任何file/Git publication、candidate review、accepted closeout或
   recovery；future delivery必须重新完成上文tracked P0 handoff confirmation，不能消费P3R外观或task-context receipt。

每次阶段变更后都必须对新exact bytes执行该阶段声明的static、record-only或independent review；前一阶段review
不覆盖后写内容。P3B/P3R只允许逐字记录既有verdict/identity和切换预声明tuple/token，不得改变source fact、matrix
或reduction，故按根规则使用record-only self-check；delivery plan及其review是本计划之外的新切片。

## 验证

- branch/HEAD、working/staged/untracked、index-empty、exact four-path ownership与用户既有修改保留。
- tracked readers `git diff --check`；untracked plan独立trailing-whitespace/no-index检查；regular-file/no-symlink、
  UTF-8/LF/final-LF、本地Markdown links、secret scan。
- current tuple/token在四reader各恰一次；F4 readiness frozen tuple仍恰当表示blocked predecessor而非active writer。
- r24、F1六hash与F4 readiness hash无漂移；`feasibility/tf00/f4/`不存在。
- ResearchHost、`SourceResearchToolchainBoundary`的shell/local utilities/script Digests、closed-environment launcher、
  curl、jq、`MonotonicTimeSource`全部Perl/module/bundle/libperl inputs、
  `RealtimeUtcSource`与`Utf8Validator`的path/hash及上表exact host/version/codesign probe contract精确匹配；finite
  `ReceiptCapturePrimitive` DAG、canonical Base64/raw-byte Digest重算与cap+1 overflow reducer闭合；monotonic/realtime output lexical、
  epoch/UTC round-trip、wall/monotonic jump envelope、八文件UTF-8正反canary receipts/root allowlist/cleanup、non-regression、
  1800-second deadline equation与late-publication reduction闭合；release/tag-ref projection通过scalar、empty-container、
  non-empty-container duplicate-key正反例、typed parse、TAG安全约束与exact tag-ref binding。
- P1/P2逐phase校验PhaseReceipt的start/deadline/terminal/TerminalFacts/within-deadline equation、phase-specific
  `phase_actions_closed`、`phase_protocol_failure` totality、最多一个generic timeout cutpoint及kind/state/suffix projection、
  共享enum与first-match reducer，并证明PhaseReceipt terminal是phase最后一个canonical record write；逐node校验durable
  skeleton、连续且不复用的total attempt indices、resolved URL、gated single PID spawn、lease/ready/authorization/release/
  wait receipts、embedded/shell client exit、禁止redirect、timeout/body limit、所有external/derived sink execution-time hard cap、
  HTTP/content type、file allowlist、size/meta equality、capture/projection Digests、
  UTF-8 output/body byte equality与validator stderr empty、
  complete body Digest、strict full-body UTF-8 result、每node最多16个QuoteRanges及其offset/byte length/canonical Base64/decoded UTF-8/Digest、
  可复用BindingUses与绑定到attempt `RealtimeUTCReceipt`的access date；P2验证body无drift、独立recency无漂移，
  每个有command的TypedDerivation pre-execution skeleton、完整prefix-bearing SCRIPT/inputs/capture/result chain，
  738个PredicateRecords、12个role cells、
  36个pair cells和有优先级total reduction可从tracked text独立重算。
- P0 plan exact candidate由两名未参与写入者分别review=`0 blocker / 0 major / 0 minor`；P2 assessment exact
  candidate至少由一名未参与写入者review=`0 blocker / 0 major / 0 minor`。
- P3R前DeliveryPrecondition必须为`met`，且新HEAD递归包含四reader的全部Repository-local link targets；独立核验
  new baseline/input hashes、exact four paths和handoff readiness=`0/0/0`。本计划无delivery mutation或recovery
  verification；future distinct indexed delivery plan还必须把旧writer quiescence、actual-state重读与完整P0
  handoff confirmation持久记录并独立review=`0/0/0`，再重新定义、审查和授权其他delivery要求。

## 停止条件

- 任一输入hash/Scope/Non-goal/source universe/budget/reduction发生实质变化，12/36 cells不全，或四reader/阶段
  tuple不一致。
- public source需要credential、proxy、cookie、非HTTPS、任意redirect、超过P1/P2或48次total attempts、retry、
  下载artifact/model、TAG不符合冻结规则，或访问固定/唯一resolved TAG URL以外的地址。
- 除已锁定`SourceResearchToolchainBoundary`、closed-environment launcher、curl、jq、`MonotonicTimeSource`、
  `RealtimeUtcSource`、`Utf8Validator`、`ReceiptCapturePrimitive`与`GatedSinglePidSpawn`外，需要任何未列出的
  authority-bearing local utility、leaf、script、argv或env，finite DAG/gate/PID/cap/probe contract任一不成立，或运行
  Python/tests/provider/service/未声明subprocess/listener、读取cache/credential、修改全局环境或调用CUA/browser。
- framework/SDK/custom wrapper/transport mode被提升为mature provider，或family label/同engine双mode冒充materiality。
- assessment被外推为technical/dependency/runtime admission、T5 disposition、selection、Gate/Evidence或maturity。
- DeliveryPrecondition未满足、predecessor completeness计划/Commit未独立闭合、new baseline未重锁或P3R handoff
  readiness review非`0/0/0`时进入P3R。
- 在本计划stage、创建Git object、更新ref、形成Commit、把reader切换为`accepted`，或定义/执行其failure recovery。
- finding非`0/0/0`、index非空、allowlist外写入、secret/invalid encoding/link或用户既有work被覆盖。

## Rollback

本计划尚未进入P3B/P3R terminal时若需回退current working-tree，只移除本successor新增内容及三reader对应追加，
不触碰F4 readiness、R49-R64或其他用户修改。P1/P2
只允许各自一个task-local temporary capture root；无论成功、失败或中断都必须核验八个canary files加attempt
allowlist、删除root并核验curl/date/iconv/process/open-handle/residue归零，不留下cache。不删除working bytes，不执行reset/clean。P3B/P3R record-only transition若出现
partial writer state，立即停止，由distinct ProjectControl successor重锁actual四reader bytes并恢复；本计划不stage、
不创建Git object、不更新ref，因此没有Git publication cleanup或rollback分支。未来delivery plan形成的Commit只能按
其自身已审查规则回滚；本计划不预先定义、授权或执行该过程，不授权push。

## 偏差与剩余风险

- 六产品universe是有意限定的research sample，不是完整市场。即使得到no-pair，也只能保持F4 unknown并允许
  新research universe；不能转成T5 fail或F1 correction。
- official release/readme可能不包含security、SBOM、artifact/model Digest、cancel/usage或host细节；缺失保持
  `unknown`，不得用社区知名度、PyPI classifier、star count或模型记忆补齐。
- actual provider与thin adapter的边界仍需future technical design精确冻结；adapter若拥有主要execution/cancel/
  usage semantics，会使mature eligibility失效。
- 即使出现research-qualified pair，dependency/runtime lock、artifact/model supply chain、bounded acquisition、
  technical design、six runs、cleanup、F1 reduction与report仍是互不替代的后继阶段。
- R63/R64 tab unknown、F3B2 blocked、F3B3/T2/T3禁止与BP05等待条件均不受本resolution影响。
