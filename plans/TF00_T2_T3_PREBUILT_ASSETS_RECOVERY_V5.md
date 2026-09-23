# TF00 T2/T3 prebuilt assets recovery v5

## Status and decision

`in_progress / plan-review-pending`。仓库所有者已授权在已关闭的
[v4 assets 路线](TF00_T2_T3_PREBUILT_ASSETS_EVIDENCE_EXECUTION_V4.md)
之外建立独立恢复计划；本计划尚未通过独立审查，**不授权**技术写入、
wheel 重新获取、assets 调用或任何 runtime。v4 receipt 保持撤销，
v4 `RESULT.md` 保持事故原件。恢复属于原第 1 个工具链资格关口的
未完成交付，不新增原定 2 个关口/2 个交付项。工具链仍
`not-qualified`，T2/T3=`unknown`，BP05 blocked。

## Scope and ownership

本轮唯一 writer 只修改本计划、`plans/README.md` 和 `STATUS.md`，
提交精确 plan candidate 供未参与编写者审查。审查通过后，后续同一
所有权边界才可在新目录
`feasibility/tf00/t2_t3_prebuilt_supplement_v5/` 编写技术候选：
`LOCKS.json`、`inspect_supplement.py`、`tests/test_inspection.py`。
后续执行阶段仅可在该目录增加 `WHEEL_RECOVERY_RESULT.md` 和
`RESULT.md`，以及任务拥有的临时 scratch/quarantine。技术候选、
wheel 恢复、assets 派发与结果必须依顺序分别验证和审查；本轮
计划审查不能替代任何后续授权或结果审查。没有第二个并行 writer。

v3 decoder 的代码、锁、`DECODER_RESULT.md`，v4 的代码、锁、测试、
事故 `RESULT.md` 和已关闭计划均不修改。保留无关
`.f4-research-capture-parent/`。v5 不复用 v4 `RESULT.md` 路径，不
重建已消失的 v3 quarantine，也不把新 wheel 伪称为旧 quarantine。

## Applicable authority and exact inputs

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划、
  [v4 RSS correction](TF00_T2_T3_PREBUILT_RSS_MONITOR_CORRECTION.md)、
  [v4 assets closeout](TF00_T2_T3_PREBUILT_ASSETS_EVIDENCE_EXECUTION_V4.md)、
  [decoder execution](TF00_T2_T3_PREBUILT_DECODER_EVIDENCE_EXECUTION.md)、
  [source screen](TF00_T2_T3_PREBUILT_TOOLCHAIN_SOURCE_SCREEN.md)、
  [recovery result](../feasibility/tf00/t2_t3_prebuilt_recovery_v1/RESULT.md)
  与 [runtime static lock](../feasibility/tf00/t2_t3_runtime_v2/LOCKS.json)。
  Blueprint r24 仍为 selected accepted input；本计划不改变
  Blueprint、Contract、Application、TF00 v2 或 BP05 权威。
- v4 技术输入：`LOCKS.json` SHA-256=
  `3021e387ef7020f72dafd5ce735b47db9632107497ef38b0fbda01685838a866`，
  `inspect_supplement.py` SHA-256=
  `bbc53970b9c28e0e506d47f1187e2c15c76d616480d87ff554185f974d3316e9`，
  `tests/test_inspection.py` SHA-256=
  `6bb80edbafeb6d87e4ee6b632b8fc19aa8b1fb1fcea1eccd50b2f0427765e65b`。
  三者只作已审 preexecution-only 参考，不继承 v4 执行许可。
- 已审 v3 `DECODER_RESULT.md` SHA-256=
  `845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d`，
  仅是历史 2 次 GET 与 limited inspection-only 静态证据；其中
  quarantine 路径已失效。v4 事故 `RESULT.md` SHA-256=
  `fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480`，
  `820` bytes；其 `terminal-failed` 不构成 assets 证据。
- 新获取只可针对既有锁中的 `decoder_wheel`：
  `zstandard-0.25.0-cp39-cp39-macosx_11_0_arm64.whl`，`640,560` bytes，
  SHA-256=`4b14abacf83dfb5c25eb4e4a79520de9e7e205f72c9ee7702f91233ae57d33a2`。
  其官方 URL、release metadata、redirect allowlist 与 host/tool
  Digest 取 v4 锁，不换来源、版本、镜像或身份。原两项 decoder
  `1,352,073` bytes 加一次 wheel 恢复 `640,560` bytes、三项 assets
  `98,334,430` bytes，预算上界内的锁定总量为 `100,327,063` bytes；
  新旧 GET 计数必须分开记录，不得继续宣称总数 5/5。

## Bounded recovery sequence

1. **计划审查。**先核对 branch/HEAD、三棵树、上述文件 Digest、
   v4 receipt 缺失、事故原件未漂移、旧 quarantine/v5 结果与 scratch
   缺失，完成本计划的文档检查和独立 exact-Commit review。若有
   blocker/major，不进行技术写入或网络获取。
2. **技术隔离候选。**在 v5 新目录建立独立代码、锁与测试。v5
   必须读取不可变 v3 decoder 结果和**新的** wheel 恢复记录，并
   明确区分旧 2 次 GET、新 wheel 1 次 GET、未来 assets 3 次 GET。
   结果路径、quarantine 身份和 receipt 均绑定 v5，不让 v4 事故
   文件成为可覆盖输出。测试在一次性隔离根目录与模拟输入运行，
   即使模拟有效 receipt 也不得触碰真实仓库的 `RESULT.md`、
   quarantine 或网络；对真实根只运行纯只读 gate/静态检查。
   对“有效 receipt + 调用入口”设无真实路径副作用的回归验证。
   技术候选先做离线测试、路径/副作用审计、`git diff --check`，
   再交独立 exact-Commit review；未通过不发行 wheel 恢复派发。
3. **wheel 恢复。**仅在技术审查通过后，独立核对锁定官方 metadata、
   owner/type/mode、预算、空 v5 结果与空新 quarantine；发行绑定
   v5 code/lock、旧 decoder result 与事故结果 Digest 的单次派发
   记录并独立审查。通过后，官方 URL 的 wheel 最多一次 GET，
   验证 size/SHA-256 后存入**新** task-local `0700` 目录的 `0600`
   单链接常规文件；不导入。`WHEEL_RECOVERY_RESULT.md` 如实记录
   0/1 次尝试、完成数、来源、Digest、预算、路径身份和终态，
   保留失败记录，不隐去新 GET。该结果再独立审查，只可接受为
   v5 assets 的受限输入，不提升工具链资格。
4. **assets 单次派发。**wheel 结果通过审查后，重新核对 v5
   code/lock、旧 decoder 与新 wheel 记录、事故原件、主机环境、
   quarantine 身份、v5 `RESULT.md`/scratch absence。先在隔离根
   验证测试，再用真实根的**纯只读** offline canary；任何
   `rss-monitor-gap` 停止。只发行一次绑定所有精确输入的 v5
   assets receipt，并独立 review；审查通过后才可执行一次正式
   `--stage assets`。三项锁定资产各最多一次 GET，仍受原 `120 MiB`
   总 transfer、`600 s` 阶段、`180 s` 每资产、`512 MiB` scratch、
   `1 GiB` sampled RSS、`50 ms` 采样、`30 ms` helper 响应上限约束。
   只允许锁定 wheel 在 deny-default worker 中导入为 decoder，
   不安装或运行下载的 Python/CLI/protobuf/Temporal。
5. **结果审查。**核对 v5 `RESULT.md`、实际 GET/bytes/Digest、
   cleanup、worker/helper 与 listener absence，以及旧事故原件未
   变化。独立 result review 只能决定静态证据是否可供第 1 关口
   的许可证、来源、原生/嵌入组件、安全通告人工评估；不能自动
   给出工具链合格结论，也不启动第 2 关口 T2/T3 runtime。

## Non-goals

本轮不创建 v5 技术文件、重获 wheel、运行任何旧/新测试套件或
`asset_evidence()`、调用 CLI `--stage assets`、访问网络、导入 wheel、
安装/运行下载物或启动 Temporal/业务 worker/DB/listener。后续也不
改变上游版本、来源、预算或 sandbox，不修改 Blueprint、Contract、
Application、Module、TF00 v2、BP05；不 push、建 PR、部署或生产写入。

## Validation and review

本轮检查精确白名单、上述 Digest、链接、UTF-8/LF/final LF、
`git diff --check`、v4 事故原件和 receipt/quarantine/v5 目录状态，
并请未参与编写者审查精确 candidate Commit。后续每一阶段使用
该阶段独立审查过的精确 candidate，测试必须先证明隔离及零真实
副作用；执行后的历史网络数量不得当作本次新增数量。Repository
review 不是平台 GateResult 或安全/许可证资格。

## Stop conditions

任何锁定输入、主机工具或来源漂移，测试触及真实结果/隔离区，
receipt 无效，事故原件改变，意外输出，wheel/quarantine 身份
不明，网络/预算/sandbox/RSS/cleanup 异常，或独立审查存在
blocker/major：停止受影响阶段，保留可审查终态。不绕过 canary，
不放宽预算，不从本路线自动重试 GET 或调用。

## Rollback

计划或技术错误使用新显式修订纠正，不改写已被下游读取的提交。
v4 事故文件和 v3 decoder 结果永不回滚或覆盖。新 GET 不可撤销，
按实际次数记录；只清理能证明由 v5 任务拥有的 scratch/quarantine。
清理或结果发布不确定时停止，保留失败结果，不以第二次调用消除。

## Deviation

原 v4 单次路线因测试验证副作用而终止；本独立路线增加隔离测试
和锁定 wheel 的一次重新获取，并以新结果路径保全事故原件。
这是第 1 关口内部恢复，不改变原两个关口或两项未完成交付。

## Remaining risk

新 wheel 即便 SHA 匹配，也不等于供应链、许可证或安全判断闭合；
v3 sdist 的 BSD/GPL 文本、Python full 内嵌组件、CLI/protobuf
许可证与通告仍待人工评估。抽样 RSS 不能保证瞬时硬内存上限，
系统调度仍可能产生 `rss-monitor-gap`。任何一次失败都会消耗
单次机会并可能再次清理新 quarantine；本计划不许把这种失败
当作通过或自动重试的理由。
