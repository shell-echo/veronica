# TF00 T2/T3 prebuilt assets recovery v5

## Status and decision

`blocked / reviewed-terminal-no-retry`。计划和技术修正复审、
wheel 派发及 wheel 结果、assets 派发独立审查均=`0/0/0`。
仓库所有者已授权连续完成本路线剩余三项；wheel 恢复成功，但唯一 assets
调用在三个 metadata 和三个工件 GET 成功后因 decode worker 非零退出终止。
失败结果独立审查=`0/0/0`，已接受为受限失败记录并完成终态收口；
不得再次调用、恢复 receipt 或重取资产。
新 v5 `RESULT.md` 保留原字节；新 wheel quarantine、scratch 已清理。
旧 v3 decoder 结果和 v4 事故原件保持不变。底层异常文本被截断，
根因未证实；不能声称 decoder 未导入或静态检查已经完成。
工具链仍 `not-qualified`，T2/T3=`unknown`、BP05 blocked；原 2 关口/2 个
未完成交付项不增加，也不能因本路线执行到终态而视为已通过。

## Scope and ownership

计划及技术审查已通过。本轮唯一 writer 只修改本计划、`plans/README.md`、
`STATUS.md`，并按派发顺序产生下列结果与任务临时目录。
`feasibility/tf00/t2_t3_prebuilt_supplement_v5/` 中已审
`LOCKS.json`、`inspect_supplement.py`、`tests/test_inspection.py` 保持原字节。
本路线已产生 `WHEEL_RECOVERY_RESULT.md` 和 `RESULT.md`，两个结果
保持原字节。当前写入范围收窄为三个 ProjectControl 状态和精确纳入现有
`RESULT.md`；不创建新 scratch/quarantine，也不改技术文件或重试。技术候选、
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
  其工件 URL、release metadata URL 与 host/tool Digest 取 v4 锁；
  redirect 主机实际定义于 v4 代码 `REDIRECT_HOSTS` 和
  `RedirectPolicy`，必须在 v5 锁中显式冻结，不误称为 v4 锁字段。
  不换来源、版本、镜像或身份。原两项 decoder
  `1,352,073` bytes 加一次 wheel 恢复 `640,560` bytes、三项 assets
  `98,334,430` bytes，预算上界内的锁定总量为 `100,327,063` bytes；
  这是工件 transfer 总量，不包含 metadata/advisory body；新旧
  **工件** GET 计数必须分开记录，不得继续宣称总数 5/5。

## Network and accounting boundary

wheel 恢复前重新联网核对官方 metadata，恰好允许以下三个不同的
metadata URL **各最多一次 GET**：
`https://pypi.org/pypi/zstandard/0.25.0/json`、
`https://api.github.com/repos/indygreg/python-zstandard/releases/tags/0.25.0`、
`https://api.github.com/repos/indygreg/python-zstandard/git/ref/tags/0.25.0`。
只有 metadata 对名称、URL、大小、Digest、yanked 与 tag commit
的锁定检查全部通过，才允许 v4 锁 `artifacts[0].url` 的 wheel
**最多一次工件 GET**；不再请求 sdist。assets 阶段另允许 v4 锁内
三个 metadata URL 各最多一次 GET：
`https://api.github.com/repos/astral-sh/python-build-standalone/releases/tags/20260901`、
`https://api.github.com/repos/temporalio/cli/releases/tags/v1.9.1`、
`https://pypi.org/pypi/protobuf/7.36.2/json`；全部通过后，
`artifacts[2:5].url` 各最多一次工件 GET。四个精确工件 URL 为：

- wheel：`https://files.pythonhosted.org/packages/ca/aa/ceb8d79cbad6dabd4cb1178ca853f6a4374d791c5e0241a0988173e2a341/zstandard-0.25.0-cp39-cp39-macosx_11_0_arm64.whl`；
- Python full：`https://github.com/astral-sh/python-build-standalone/releases/download/20260901/cpython-3.12.14%2B20260901-aarch64-apple-darwin-pgo%2Blto-full.tar.zst`；
- CLI：`https://github.com/temporalio/cli/releases/download/v1.9.1/temporal_cli_1.9.1_darwin_arm64.tar.gz`；
- protobuf：`https://files.pythonhosted.org/packages/32/72/98342feb672507c8f3a69e34b4fa8961f608edba5c1a48a6f47156d92cb5/protobuf-7.36.2-cp310-abi3-macosx_10_9_universal2.whl`。

离线 canary 和测试的 metadata/工件/advisory 网络请求数均为 `0`。

v5 `LOCKS.json` 必须显式列出上述 metadata URL、会请求的 wheel
与三项 assets 工件 URL、各 URL 的阶段与最大请求数。metadata
仅允许原主机、`0` redirect，每响应 `8 MiB`、累计（含 v3 已用
`251,319` bytes）`32 MiB`、每请求 `15 s`；工件只允许 HTTPS，
wheel redirect 主机仅 `files.pythonhosted.org`，GitHub assets 仅
`release-assets.githubusercontent.com`，protobuf 仅
`files.pythonhosted.org`，各最多 `3` hops。工件连接超时 `15 s`、
每项 `180 s`、各阶段 `600 s`，继承原 `120 MiB` 累计 transfer。
禁用 proxy，不传 credential、Authorization 或 Cookie，也不读取
环境凭据。assets 静态通告仅允许向
`https://api.osv.dev/v1/query` 发送受控 POST，`0` redirect；
v3 已用 `1` 次，因此新请求最多 `15` 次，累计上限 `16` 次、
`16 MiB`，每响应 `2 MiB`、`15 s`。wheel 恢复不发 advisory。

v5 必须把 metadata GET、工件 GET、advisory POST 的**尝试数、
成功数和实际读取 bytes** 分阶段写入新结果；请求前持久记录尝试，
失败或短读取也记录实际 bytes，不能只记成功响应。失败工件的
partial 文件仅按新任务身份清理并证明 absence；成功 wheel 只有
通过 size/SHA-256 与 owner/type/mode 检查后才能进入新 quarantine。
任何 URL、redirect、响应、计数、预算或结果持久化异常均停止，
不得补发请求。

## Bounded recovery sequence

1. **计划审查。**先核对 branch/HEAD、三棵树、上述文件 Digest、
   v4 receipt 缺失、事故原件未漂移、旧 quarantine/v5 结果与 scratch
   缺失，完成本计划的文档检查和独立 exact-Commit review。若有
   blocker/major，不进行技术写入或网络获取。
2. **技术隔离候选。**在 v5 新目录建立独立代码、锁与测试。v5
   必须读取不可变 v3 decoder 结果和**新的** wheel 恢复记录，并
   明确区分旧 2 次工件 GET、新 wheel 1 次工件 GET、未来 assets
   3 次工件 GET，以及本路线新增的 metadata GET/advisory POST。
   结果路径、quarantine 身份和 receipt 均绑定 v5，不让 v4 事故
   文件成为可覆盖输出。测试在一次性隔离根目录与模拟输入运行，
   即使模拟有效 receipt 也不得触碰真实仓库的 `RESULT.md`、
   quarantine 或网络；对真实根只运行纯只读 gate/静态检查。
   对“有效 receipt + 调用入口”设无真实路径副作用的回归验证。
   技术候选先做离线测试、路径/副作用审计、`git diff --check`，
   再交独立 exact-Commit review；未通过不发行 wheel 恢复派发。
3. **wheel 恢复。**仅在技术审查通过后，独立核对上述网络边界、
   owner/type/mode、预算、空 v5 结果与空新 quarantine；发行绑定
   v5 code/lock、旧 decoder result 与事故结果 Digest 的单次派发
   记录并独立审查。通过后，按上述三个 metadata GET 和官方 URL 的
   最多一次 wheel 工件 GET，
   验证 size/SHA-256 后存入**新** task-local `0700` 目录的 `0600`
   单链接常规文件；不导入。`WHEEL_RECOVERY_RESULT.md` 如实记录
   metadata 与工件各自尝试/完成数、实际 bytes、来源、Digest、
   预算、partial 清理、路径身份和终态，
   保留失败记录，不隐去新 GET。该结果再独立审查，只可接受为
   v5 assets 的受限输入，不提升工具链资格。
4. **assets 单次派发。**wheel 结果通过审查后，重新核对 v5
   code/lock、旧 decoder 与新 wheel 记录、事故原件、主机环境、
   quarantine 身份、v5 `RESULT.md`/scratch absence。先在隔离根
   验证测试；真实根的 gate/主机静态检查保持只读。实际 sandbox/RSS
   canary 仅在任务拥有的临时 scratch 验证并清理，不触碰真实
   RESULT/quarantine；任何 `rss-monitor-gap` 停止。只发行一次绑定所有精确输入的 v5
   assets receipt，并独立 review；审查通过后才可执行一次正式
   `--stage assets`。三个 metadata GET、三项锁定资产各最多一次
   工件 GET，以及有界 advisory POST 均按上述网络边界记账；仍受原 `120 MiB`
   总 transfer、`600 s` 阶段、`180 s` 每资产、`512 MiB` scratch、
   `1 GiB` sampled RSS、`50 ms` 采样、`30 ms` helper 响应上限约束。
   只允许锁定 wheel 在 deny-default worker 中导入为 decoder，
   不安装或运行下载的 Python/CLI/protobuf/Temporal。
5. **结果审查。**核对 v5 `RESULT.md`、各类实际请求/bytes/Digest、
   cleanup、worker/helper 与 listener absence，以及旧事故原件未
   变化。独立 result review 只能决定静态证据是否可供第 1 关口
   的许可证、来源、原生/嵌入组件、安全通告人工评估；不能自动
   给出工具链合格结论，也不启动第 2 关口 T2/T3 runtime。

## Non-goals

本轮不运行旧候选或旧测试、不重新获取 sdist、不修改已审 v5 技术文件，
不改变上游版本、来源、预算或 sandbox。只按已审代码进行 wheel 恢复，
并在独立 wheel 结果审查和 assets 派发审查均通过后做一次 assets 静态检查。
不得安装或运行下载的 Python/CLI/protobuf，不启动 Temporal/业务 worker/DB/listener。
不修改 Blueprint、Contract、Application、Module、TF00 v2、BP05；
不 push、建 PR、部署或生产写入。

## Current technical candidate

v5 只有 `LOCKS.json`、`inspect_supplement.py`、`tests/test_inspection.py`
三个技术文件。锁 SHA-256=
`6cbaacb0d5c1b8c625dd9707f84188abc201dbbfcd1414d8bbcf1b057a74fcb9`，
代码 SHA-256=
`b5a31ae1504de15befcc1a1e405435ffbf7b14b410212a3b7b154daf288cff15`，
测试 SHA-256=
`b15ebf64a9d1b00034dfc4a3b07689d83ce60f0a778d94052b691748753facc4`。
复用 v4 静态 archive/native/RSS 检查逻辑；新编排显式区分历史 decoder、
wheel 恢复和 assets 请求。所有请求先持久化尝试，失败/短读取仍累计
实际 bytes；结果文件与 quarantine 绑定本次创建的文件身份。
新 wheel 曾经独立结果审查通过并被唯一 assets 调用消费；失败 finally 已
清理 quarantine，其旧路径现在不可用，不能再次消费或重建。

测试的唯一入口是从仓库根运行
`python3 -B feasibility/tf00/t2_t3_prebuilt_supplement_v5/tests/test_inspection.py`。
父进程只复制三个候选文件到任务临时根；子进程在 deny-default OS
sandbox 内使用每测试独立的合成输入，禁止读取/写入真实仓库和联网。
直接 unittest discovery 被拒绝，不会在真实根导入并运行测试。
43 项测试通过，包含有效模拟 receipt + CLI/函数入口、历史/新增计数、
partial 清理、结果持久化失败和替换、一次性执行及 sandbox 拒绝检查。
这些是合成离线测试，不是实际 wheel/assets 获取或 native/RSS canary
通过记录；技术候选阶段没有运行实际 worker/helper 或导入 decoder。

当前只读 `--stage offline` 再次通过；主机/ABI、所有锁定输入、v5 技术三文件、
v3 decoder 结果和 v4 事故原件未漂移。wheel 恢复后新结果保留，隔离区在 assets 失败后已清理；assets RESULT 为下述失败原件，
scratch/test 临时目录均缺失。
技术初审唯一 Major 已用 TestsSHA256 共同绑定和两阶段 gate 漂移负例关闭；
writer 与独立 reviewer 各 43 项隔离测试通过，技术修正复审=`0/0/0`。
技术交付已完成，当前派发准备不增加原 2 关口/2 交付项。

V5TechnicalReview=passed; CodeSHA256=b5a31ae1504de15befcc1a1e405435ffbf7b14b410212a3b7b154daf288cff15; LocksSHA256=6cbaacb0d5c1b8c625dd9707f84188abc201dbbfcd1414d8bbcf1b057a74fcb9; TestsSHA256=b15ebf64a9d1b00034dfc4a3b07689d83ce60f0a778d94052b691748753facc4; DecoderSHA256=845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d; IncidentSHA256=fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480

## Current wheel dispatch

`WheelDispatchReview=passed; WheelDispatchReviewCounts=0/0/0; WheelExecutionReceipt=consumed-and-revoked`。精确单次
receipt candidate 已经未参与编写者独立审查通过；唯一授权已消费，已按已审代码
调用 `--stage wheel-recovery` 一次；不得再次调用。调用不得改源码、锁、测试、
历史 decoder 结果或事故原件；只允许新 `WHEEL_RECOVERY_RESULT.md` 与新 v5 quarantine。
最多三个锁定 metadata GET、一个锁定 wheel GET；不取 sdist、不发 advisory、不导入。
全程禁用 proxy/凭据；名称/URL/size/SHA/yanked/tag 和已有预算全部保持不变。
成功 wheel 需为当前 uid、0700 新目录中的 0600 单链接常规文件，大小 640,560 bytes，
SHA-256 为已锁值。失败保留终态并停止，无自动重试；无论成功与否都审查结果。
本次 authorisation 不替代 wheel 结果审查，也不预先发行 assets receipt。

V5WheelExecutionReview=revoked; CodeSHA256=b5a31ae1504de15befcc1a1e405435ffbf7b14b410212a3b7b154daf288cff15; LocksSHA256=6cbaacb0d5c1b8c625dd9707f84188abc201dbbfcd1414d8bbcf1b057a74fcb9; TestsSHA256=b15ebf64a9d1b00034dfc4a3b07689d83ce60f0a778d94052b691748753facc4; DecoderSHA256=845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d; IncidentSHA256=fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480

## Current wheel result

`WheelRecoveryState=completed; WheelResultReview=passed; WheelResultReviewCounts=0/0/0`。
[WHEEL_RECOVERY_RESULT.md](../feasibility/tf00/t2_t3_prebuilt_supplement_v5/WHEEL_RECOVERY_RESULT.md)
原始 SHA-256=`9f988563de3cfccfc8a6bdb75cfb17cbbd1b2a8ed6d54b0d8db42e0101282c34`，
`state=wheel-recovery-review-pending`、`qualification=not-qualified`。
本次 metadata 尝试/成功=`3/3`、实际 `251,322` bytes；工件尝试/成功=`1/1`、
实际 `640,560` bytes；advisory=`0/0`、`0` bytes。wheel SHA 与锁值一致，
wheel 恢复阶段未再取 sdist、未导入或运行下载物。历史 decoder 工件 `2` 次、`1,352,073`
bytes 单独保留，累计 transfer=`1,992,633`、metadata=`502,641` bytes，
累计 advisory 仍为历史 `1` 次/`2` bytes，均未超原预算。

新 quarantine 为 task-local `.t2t3-prebuilt-v5-quarantine-o9yzc74z/`，
仅含该 wheel；获取完成及结果审查时 uid=`501`，目录 `0700`，文件 `0600`、单链接、
常规文件，size/SHA 和结果内 device/inode identity 均经 wheel 调用后和 assets 派发前只读重验。该隔离区已被 assets
失败后的 finally 清理，原结果内的路径/identity 现在仅为已消费输入记录。
旧 v3 quarantine 未重建，v4 事故保持原字节。新 wheel 结果独立审查=`0/0/0`，仅为当时的 assets 受限输入，不构成工具链
资格。唯一 assets 调用已消费该输入并清理 quarantine；不得再次使用其路径。

V5WheelEvidenceReview=passed; WheelSHA256=9f988563de3cfccfc8a6bdb75cfb17cbbd1b2a8ed6d54b0d8db42e0101282c34

## Assets dispatch and terminal result

`AssetsPreflight=passed; AssetsDispatchReview=passed; AssetsDispatchReviewCounts=0/0/0;
AssetsExecutionState=terminal-failed; AssetsExecutionReceipt=consumed-and-revoked;
AssetsResultReview=passed; AssetsResultReviewCounts=0/0/0;
AssetsResultAcceptance=limited-failure-record`。
派发前 43 项隔离测试与一次真实 sandbox/RSS canary 通过；调用内部的 canary
也通过并记录于结果。只授权一次 `--stage assets`，现已消费；下行 receipt 已撤销。

V5AssetsExecutionReview=revoked; CodeSHA256=b5a31ae1504de15befcc1a1e405435ffbf7b14b410212a3b7b154daf288cff15; LocksSHA256=6cbaacb0d5c1b8c625dd9707f84188abc201dbbfcd1414d8bbcf1b057a74fcb9; TestsSHA256=b15ebf64a9d1b00034dfc4a3b07689d83ce60f0a778d94052b691748753facc4; DecoderSHA256=845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d; IncidentSHA256=fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480; WheelSHA256=9f988563de3cfccfc8a6bdb75cfb17cbbd1b2a8ed6d54b0d8db42e0101282c34

[RESULT.md](../feasibility/tf00/t2_t3_prebuilt_supplement_v5/RESULT.md) 为原始失败结果，
`4,667` bytes，SHA-256=
`cb1d6b988f367ea515e80a23aa26d8f235f5fba52f3fc992093665ea5ba9ef79`。
`state=terminal-failed`、`qualification=not-qualified`、
`quarantine_cleanup=verified-absent`；CLI exit=`2`，原因以
`Halt:worker-exit:Traceback` 开始。三个 metadata 尝试/成功=`3/3`，
实际 `1,602,433` bytes；三个工件尝试/成功=`3/3`，实际 `98,334,430` bytes；
本阶段 advisory 尝试/成功=`0/0`，`0` bytes。已审代码只在 size/SHA 校验通过后
标记每个工件请求 `succeeded`；随后 decoder worker 以非零状态退出，未返回
可接受的 worker 静态扫描结果。最终 `transfers=[]`，不能把部分网络成功冒充
完整静态证据。包含历史与 wheel 恢复的累计 transfer=`100,327,063` bytes，
metadata=`2,105,074` bytes，advisory 仍为历史 `1` 次/`2` bytes，均未超预算。

**已证实：**失败发生在 supervised decode worker 非零退出处；采样/清理未报告
失败。supervisor 仅保留 stderr 前 200 字符，终态 reason 又被截断，现有记录没有
底层异常类型/错误行，不能可靠判定具体根因或 decoder import 是否到达/成功。
parent 尚未进入后续 CLI/protobuf/native/advisory 检查，不安装/执行下载的
Python/CLI/protobuf，也未启动 Temporal/T2/T3 runtime。不得填入推测性的根因。

调用后只读核对：v5 scratch、test 临时根、新 quarantine 均不存在；未观察到
相关 worker/helper 或 TCP 7233/8233 listener；v3/v4、技术三文件和 wheel 结果
摘要未变化。原始失败文件保持不动，两个执行 receipt 已撤销，无重试或新增 GET。

**恢复条件：**先在独立修订中补齐有界 stderr 尾部/异常阶段记录，并用隔离合成
worker 异常证明最末异常信息不会丢失；再根据可获得的完整诊断决定修复方案。
本结果不足以定位解码根因，不授权通过放宽 sandbox/RSS/预算或再次获取来猜测。
任何新 wheel/asset 获取须另行明确锁定并审查，不能恢复本路线的已消费许可。
此次失败结果已完成独立 exact review=`0/0/0`，只接受其失败事实、计数、
清理与未决风险记录；不接受为 assets 静态证据或工具链资格。原始结果和输入
无漂移，已通过四路径、格式/链接、预算复算、absence 和标准 Git 检查。
本路线的单次 wheel/assets 调用与结果审查均已处理，路线终态关闭，
没有剩余可派发动作；这不表示资格目标达成，也不减少原 2 个未完成关口。
不自动创建 successor。

## Validation and review

本轮派发检查三个 ProjectControl 路径白名单，结果阶段另含本计划允许的两个结果路径；检查上述 Digest、链接、UTF-8/LF/final LF、
隔离测试（包括模拟有效 receipt 的入口）、真实路径副作用，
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
明确区分只读静态检查与会使用临时 scratch 的 sandbox/RSS canary；
后者不能描述为完全没有文件写入；技术候选阶段仅测试其继承逻辑，
本次 assets 准备阶段已验证。新增偏差是 decode worker 的底层异常信息
在两次截断中丢失；网络成功不构成结果成功，本路线按既定停止条件终止。

## Remaining risk

decode worker 具体根因和 import 到达情况均未知，当前无完整 assets 静态证据。
新 wheel 即便 SHA 匹配，也不等于供应链、许可证或安全判断闭合；
v3 sdist 的 BSD/GPL 文本、Python full 内嵌组件、CLI/protobuf
许可证与通告仍待人工评估。抽样 RSS 不能保证瞬时硬内存上限，
系统调度仍可能产生 `rss-monitor-gap`。任何一次失败都会消耗
单次机会并可能再次清理新 quarantine；本计划不许把这种失败
当作通过或自动重试的理由。
