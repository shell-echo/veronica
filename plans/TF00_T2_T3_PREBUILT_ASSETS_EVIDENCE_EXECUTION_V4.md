# TF00 T2/T3 prebuilt v4 assets evidence execution

## Status and decision

`blocked / receipt-validation-side-effect-route-closed`。本计划的独立
exact plan review=`0 blocker / 0 major / 0 minor`；receipt candidate
发行后的离线测试意外进入 `asset_evidence()`，命中目标结果已存在与
quarantine 缺失的停止条件。dispatch receipt 已立即撤销，receipt
review **未进行**，本路线不再发行收据或调用 assets。本切片承接已审
[v4 RSS monitor correction](TF00_T2_T3_PREBUILT_RSS_MONITOR_CORRECTION.md)，
只为第 1 个工具链资格关口内原定的 Python full、Temporal CLI 和
protobuf 三项资产建立**一次**静态证据执行派发。旧
[v3 assets execution](TF00_T2_T3_PREBUILT_ASSETS_EVIDENCE_EXECUTION.md)
因调用前 `rss-monitor-gap` 受阻并关闭，不重试或恢复旧 receipt。
本轮原定不调用 `--stage assets`；意外发生的是测试进程内的一次
`asset_evidence()` 函数调用，尚未运行正式 CLI `--stage assets`，
也未发新 GET、导入 decoder 或启动 runtime。计划审查通过不能
单独构成工具链资格。
原定仍有 2 个未完成关口/2 个交付项，不增加宏观步骤。当前工具链=
`not-qualified`，T2/T3=`unknown`，BP05 blocked。

## Incident and current stop

发行候选 receipt 后，未隔离的既有测试
`test_decoder_entrypoint_closed_and_assets_gate_precedes_network` 再次
运行。该测试原以缺失 receipt 预期在网络前停止，但新 receipt 使
`asset_evidence()` 通过 gate 和已持有 wheel 的身份检查，并完成
本机 sandbox/canary。测试将 `verify_publisher` 替换为抛出
`AssertionError:network reached` 的 mock，因此未发任何新 metadata
或 artifact GET，也未导入 decoder；但函数的 `finally` 清理了
`feasibility/tf00/.t2t3-prebuilt-v3-quarantine-p3w1exxo/` 中原本已审的
wheel，并写出 v4 `RESULT.md`；收口仅把其原字节作为事故记录纳入
tracked 项目，不修改内容。

该 `RESULT.md` 为 `0600`、`820` bytes，SHA-256=
`fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480`；
内容为 `state=terminal-failed`、`qualification=not-qualified`、
`reason=AssertionError:network reached`、`quarantine_cleanup=verified-absent`、
`artifact_get_attempts=2`、`artifact_gets=2`（仅历史 decoder 两项）。
它是**验证事故记录**，不是三资产静态证据或已授权执行结果；保留原
字节供审查，不将其接受为工具链资格。v4 scratch 缺失，未观察到
相关 worker/helper 残留或 7233/8233 listener；已撤销收据后，直接
gate 返回 `assets-execution-review-required`。本轮不删除失败结果、
不盲目重建 quarantine、不发新的 decoder GET。

当前恢复条件是独立计划先解决已审 wheel 的可信恢复/重新获取边界、
危险测试的隔离与一次调用身份，以及事故结果的保留策略，再重新
审查技术输入和派发条件。这是原定交付项的受阻修复，不增加既定
2 个关口/2 个交付项；本计划不自动创建 successor，也不重试旧
v3/v4 调用。

## Applicable authority and exact inputs

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划、
  [v4 correction](TF00_T2_T3_PREBUILT_RSS_MONITOR_CORRECTION.md)、
  [decoder evidence](TF00_T2_T3_PREBUILT_DECODER_EVIDENCE_EXECUTION.md)、
  受阻 [v3 execution](TF00_T2_T3_PREBUILT_ASSETS_EVIDENCE_EXECUTION.md)、
  已审 [source screen](TF00_T2_T3_PREBUILT_TOOLCHAIN_SOURCE_SCREEN.md)、
  [recovery result](../feasibility/tf00/t2_t3_prebuilt_recovery_v1/RESULT.md)
  和 [runtime static lock](../feasibility/tf00/t2_t3_runtime_v2/LOCKS.json)。
  Accepted Blueprint r24 仍为 current selected input；本切片不改变
  Blueprint、Contract、Application、TF00 v2 或 BP05 权威。
- 唯一技术输入为 `feasibility/tf00/t2_t3_prebuilt_supplement_v4/` 的
  `LOCKS.json` `sha256:3021e387ef7020f72dafd5ce735b47db9632107497ef38b0fbda01685838a866`、
  `inspect_supplement.py` `sha256:bbc53970b9c28e0e506d47f1187e2c15c76d616480d87ff554185f974d3316e9`、
  `tests/test_inspection.py` `sha256:6bb80edbafeb6d87e4ee6b632b8fc19aa8b1fb1fcea1eccd50b2f0427765e65b`。
  技术 review=`0/0/0`，仅接受为 preexecution-only。v3
  [decoder result](../feasibility/tf00/t2_t3_prebuilt_supplement_v3/DECODER_RESULT.md)
  `sha256:845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d`
  已独立 review=`0/0/0`，仅作 limited inspection-only 输入。v3
  `LOCKS.json` `sha256:62af17b3c111a0ee681d5eea6f82544803fd9957ae299ee5fba3577eeb63b8b6`
  与 `inspect_supplement.py`
  `sha256:995d2994f2e0ebe95acf5dbf391820df959fabb2c9ec32997b89d0d907acaf8c`
  保持 immutable；v3 wheel quarantine 曾是 task-local 输入，现已被
  上述验证事故清理。此前验证过的 owner/type/mode/size/SHA 不授权
  静默重建或再次认领。
- v4 锁内的三项资产合计 `98,334,430` bytes：Python `3.12.14`
  full `.tar.zst`、Temporal CLI `1.9.1` `.tar.gz`、protobuf `7.36.2`
  wheel。名称、官方 URL、release metadata、size、SHA-256 与 redirect
  allowlist 只取上述精确 lock。原 decoder 两项累计 `1,352,073`
  bytes，五项锁定合计 `99,686,503` bytes。保持总 transfer `120 MiB`、
  phase `600 s`、每资产 `180 s`、scratch `512 MiB`、sampled RSS
  `1 GiB`/完成间隔 `50 ms`、sampler 响应 `30 ms` 的已有上限。

## Scope and ownership

原定唯一 ProjectControl writer 可创建/修改本计划、`plans/README.md`、
`STATUS.md`。现已命中停止条件，当前 writer 的范围收窄为这三处
状态记录、v4 correction plan 的 receipt 撤销，以及精确纳入现有
`v4/RESULT.md` 原字节作为事故记录；不修改技术文件或失败结果内容。
初次独立 exact plan review 达 `0 blocker / 0 major` 后，
同一 writer 才可在
`plans/TF00_T2_T3_PREBUILT_RSS_MONITOR_CORRECTION.md` 写入**仅一条**
`AssetsExecutionReview=passed` 精确 receipt，并同步本计划与两个 reader
的 dispatch 状态；该 receipt candidate 再做一次独立 exact review。
receipt 必须绑定 v4 code、v4 lock 与已审 v3 decoder result 的上述三
Digest。该原定流程因上述事故取消；不再写入 receipt、不调用 assets。

原定派发收据审查通过后的下一执行动作才是原样运行已审
`inspect_supplement.py --stage assets` **一次**；执行的唯一 tracked
技术输出可为 `v4/RESULT.md`，以及任务拥有的 v4 scratch 和经验证的
v3 wheel quarantine 的清理副作用。该调用不属于本轮计划/派发收口，
且现已取消。
v4 code/lock/tests、v3 code/lock/result、旧路线结果与其他资产不可
修改；保留无关 `.f4-research-capture-parent/`。

## Bounded execution contract

以下是事发前已审的执行约束，现因停止条件触发而**不得派发**；保留
文字用于说明原边界与事故偏差，不构成当前调用授权。

1. 收据发行前，独立 reviewer 先确认计划、精确输入和
   `TechnicalCandidateReview`/`DecoderEvidenceReview` 两条现有 receipt；
   确认 `AssetsExecutionReview` 尚缺、v4 `RESULT.md`/scratch 缺失、v3
   quarantine 单一 wheel 身份有效，再审查本计划的单次调用、白名单
   和停止条件。只有 review=`0/0/0`，才发行三 Digest 精确执行 receipt
   并另审其 candidate。原 v3 已撤销 receipt 不得复用。
2. 未来唯一执行调用前重新核对 branch/HEAD、三棵树、代码/锁/结果与
   host ABI/header/tool Digest、`RESULT.md` 缺失、quarantine 身份及
   v4 scratch absence。先运行原样 `--stage offline` canary，任何
   `rss-monitor-gap` 或其他失败都停止，不能调用 assets、放宽 50 ms
   或重试。`assets` 自身再次验证 receipt、隔离区，随后在统一 cleanup
   边界内执行 canary；1 GiB 是抽样阈值而非硬内存上限。
3. 仅可通过锁内官方 release metadata 核对三项资产，各最多一次
   HTTPS GET；严格校验 size/SHA-256、URL、redirect、时间与累计
   预算。不得换镜像、版本、请求路径或 package manager。只有锁定
   wheel 可以在 deny-default sandbox worker 中作为 `.zst` decoder 导入；
   不运行下载的 Python、CLI、protobuf 或 Temporal 服务。helper 保持
   无 credential/network/任意写入，30 ms 响应与 50 ms 采样间隔
   任一失败都双进程组 kill/reap，未证明 absence 即 fail closed。
4. 静态扫描 Python full/CLI/protobuf 与已有 recovery 投影；收集
   Python 元数据及 native/嵌入组件、CLI Go build info、protobuf
   RECORD/METADATA、许可证文本与适用 advisory。`RESULT.md` 记录
   实际尝试/完成 GET 次数、bytes/Digest、预算、decoder result 绑定、
   清理结果和 unresolved。认领 quarantine 后任何失败都按已审 v4
   代码清理经验证的任务资源；清理不确定或结果发布失败为终止态。
5. 调用结束后核对 v4 scratch、v3 quarantine、worker/helper 进程组与
   listener absence，以及结果格式和 `not-qualified`。结果 candidate
   再交独立 reviewer 审查；静态收集完成、Repository `0/0/0` 或
   单次成功调用都不自动通过工具链资格，更不授权第二关口 T2/T3
   runtime。许可证、来源、原生/嵌入组件、安全通告或资源边界缺口
   未闭合时，保持 `not-qualified` 并记录剩余风险。

## Non-goals

本轮原定不写 `RESULT.md`、不执行 assets/GET/decoder import；意外
函数调用与失败结果已在 Incident 中如实记录。原定未来单次执行
也不安装或运行下载的 Python/CLI/protobuf，不启动 Temporal Server、
业务 worker/workflow/DB/listener、fixture/T2/T3 run 或 runtime network；
不使用凭据、代理、包管理器、备用来源。不修改 Blueprint、Contract、
Application、Module、TF00 v2、BP05、技术候选或 accepted decoder
result。不执行 push、PR、部署或生产写入。

## Validation and review

原定计划 candidate 检查 exact Digest、四个 ProjectControl 路径、链接、
UTF-8/LF/final LF、`git diff --check`、result/scratch absence、
quarantine 身份和 receipt 缺失；未参与编写者审查精确 candidate Commit。
receipt candidate 再核对唯一新增收据的精确三 Digest、reader 状态、
技术文件不变以及 `reviewed_gate("assets")` 从
`assets-execution-review-required` 变为通过，运行 42 项离线测试和
原样 offline canary（0 GET），再独立 exact review。测试仅证明
preexecution/派发边界，不替代正式调用前复核或结果审查。
事故 closeout 仅核对四个 ProjectControl 路径及失败 `RESULT.md` 的
原字节/Digest、receipt 已撤销、wheel/scratch/进程 absence、0 新
GET 及 `git diff --check`，交未参与写入者独立审查。不得再在当前
树运行会调用 `asset_evidence()` 的测试。本路线关闭，不自动创建
下一版本或增加步骤。

## Stop conditions

输入/host ABI/header/static tool/quarantine 漂移，旧或新 receipt 无效，
review 存在 blocker/major，sandbox/canary/RSS 采样不可用，目标
result 已存在或无法证明 scratch/进程 absence：停止派发或调用。
未来调用中来源/网络/归档/native 校验失败、预算超限或结果/清理不
确定时 fail closed；许可证/通告证据不闭合须写入 unresolved 并保持
`not-qualified`。已发 GET 不重试，不放宽上限或增加备用来源。
任何未关闭 finding 停止受影响的资格及 runtime 结论；若隔离区
所有权不确定，不盲删 foreign 路径。

## Rollback

未提交的计划错误仅在本轮白名单内修正；已提交或被下游消费的错误
用新显式修订，不改写 v4、v3 或旧 closeout。若 dispatch review
失败，不发行收据；若已发行收据而后发现漂移，先撤销该精确行并
记录受阻状态。未来 GET 无法撤销，须记录实际次数；只清理已验证
归属本任务的 scratch/quarantine，失败时保留可审查终态并停止。
本次已撤销未复审 receipt；意外清理的 wheel 不可用 Git 回滚，
失败 `RESULT.md` 保留原字节，不以再次调用覆盖或删除。

## Deviation

这是一条独立 v4 派发路线，取代旧 v3 受阻调用；将预启动系统 RSS
sampler helper 与原三资产静态检查组合，保持既定供应商、版本、URL、
预算、sandbox 和一次调用边界。没有重开旧执行收据或把 decoder
静态结果提升为工具链资格。

## Remaining risk

已审 v3 wheel quarantine 被意外清理，当前没有可信的 task-local
wheel 输入；既有测试在 receipt 存在时有删除和结果写入副作用，
必须在独立修复中隔离。系统调度仍可能触发 50 ms `rss-monitor-gap`；
抽样无法证明瞬时 RSS
硬上限。单个 helper 增加生命周期与清理风险，但已审 v4 只在有界
响应、身份与双进程组回收证明下继续。v3 decoder 的 BSD/GPL 文本
与供应链判断、Python full 内嵌组件、CLI/protobuf 许可证和安全
通告仍待静态证据及人工评估。任何审查通过都不等于这些风险闭合；
原定仍有 2 个关口/2 个交付项。
