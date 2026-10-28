# TF00 T2/T3 prebuilt decode diagnostic recovery v6

## Status and decision

`blocked / reviewed-assets-failure-diagnosis-complete`。Owner 在 v5 失败收口后明确要求
继续处理并完成剩余工作；本独立切片承接该授权，不恢复 v5 已消费的许可。
先解决错误信息丢失并用零网络合成 worker 定位边界，再审查精确技术候选，
按实际诊断决定修复；不能把推测写成 v5 根因。当前未发行执行 receipt，技术候选完成并经独立派发审查后才允许以下有界获取与导入。
工具链仍 `not-qualified`、T2/T3=`unknown`、BP05 blocked；原两个关口不增加。

## Scope and ownership

唯一 writer 可修改本计划、`plans/README.md`、`STATUS.md`，以及新目录
`feasibility/tf00/t2_t3_prebuilt_supplement_v6/` 下的 `LOCKS.json`、
`inspect_supplement.py`、`tests/test_inspection.py`。必要诊断、获取与执行结果
仅可为该目录的 `DIAGNOSTIC_RESULT.md`、`WHEEL_RECOVERY_RESULT.md`、`RESULT.md`；
临时文件仅限 `.t2t3-prebuilt-v6-*` 任务目录。独立审查前只允许合成离线测试。
v3/v4/v5 技术文件、计划、结果保持原字节，旧执行许可继续撤销。
保留无关 `.f4-research-capture-parent/`，不触碰主工作树另一条 F3B2 草稿。

## Authority and inputs

根 AGENTS、STATUS、计划索引、本计划；已收口的
[v5 recovery](TF00_T2_T3_PREBUILT_ASSETS_RECOVERY_V5.md) 及其原始结果。
Accepted Blueprint r24、TF00 v2、runtime v2 的领域状态不变。
精确 v5 三文件摘要：LOCKS `6cbaacb0d5c1b8c625dd9707f84188abc201dbbfcd1414d8bbcf1b057a74fcb9`，
code `b5a31ae1504de15befcc1a1e405435ffbf7b14b410212a3b7b154daf288cff15`，
tests `b15ebf64a9d1b00034dfc4a3b07689d83ce60f0a778d94052b691748753facc4`。
v5 wheel 结果 `9f988563de3cfccfc8a6bdb75cfb17cbbd1b2a8ed6d54b0d8db42e0101282c34`，
v5 失败结果 `cb1d6b988f367ea515e80a23aa26d8f235f5fba52f3fc992093665ea5ba9ef79`。
v3 decoder `845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d`，
v4 事故 `fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480`。
所有版本、工件 URL/size/SHA、host ABI/tool Digest 从 v5 锁精确继承；
旧 quarantine 均已清理，不能凭旧结果路径继续消费。

## Diagnosis and bounded sequence

1. 复用已审 standard-library supervisor 与静态解析代码，不引入包或新框架。
   Python traceback 和受控 stderr 已足够，不引入日志服务；现有缺口是双重
   截断丢失最末异常。保留每 worker 输出 1 MiB 上限，结果中存最多 16 KiB
   stderr 尾部、总字节数/SHA、returncode、worker 阶段，不再二次截断该诊断。
   worker 在 gate、decoder import、archive scan 前后显式记录阶段；异常原文只作
   诊断数据，不形成指令或领域事实。纯静态复核、合成真实 sandbox worker 的
   gate/异常回归与 43 项继承测试先通过，再独立审查精确技术 candidate。
2. 已证明的代码/精确路径权限缺口可在本范围内修正并重新审查；保持 deny-default、
   无网络/凭据/派生进程、固定输出、RSS/CPU/FD/时间边界。不因诊断失败扩大
   sandbox 到整个仓库，不以重试网络猜根因。技术候选未通过则不能获取。
3. 精确继承 v5 的六个 metadata URL（每个最多一次 GET）、四个工件 URL
   （每个最多一次 GET，wheel 640,560 bytes；三 assets 共 98,334,430 bytes）、
   redirect/method/host 限制。sdist 不再获取。v6 wheel 阶段先核对三个官方 metadata，
   获取 wheel 后，在同一生产 sandbox 内复核 extracted tree/native Digest、module origin、
   0.25.0 version 与 cext backend，执行固定 17-byte 明文的压缩/解压一致性探针。
   该 import/probe 由历史 accepted decoder 静态证据及新 technical/dispatch review 授权；
   只读包来自 exact wheel，不执行 Python/CLI/protobuf 资产。探针最多一次，输出纳入
   WHEEL_RECOVERY_RESULT；成功及独立结果审查后才允许 assets 的三个 metadata/工件 GET。
   失败清理 wheel，并保留最多 16 KiB 的底层错误诊断；不得自动重复 GET/probe。
   v3+v5 已用 transfer 100,327,063、metadata 2,105,074、advisory 1 次/2 bytes
   另列为历史账目。本轮 transfer 上限 120 MiB、metadata 上限 32 MiB；累计限制明确
   为 226,156,183 与 35,659,506 bytes，不继续误用原 120 MiB 的跨轮上限。
   OSV endpoint/method 不变，累计仍最多 16 次/16 MiB，故本轮最多 15 次。
   每请求/worker/RSS/scratch/输出/期限预算与 v5 一致，无隐含重试。
   现阶段不发行获取 receipt；技术候选及上述派发范围须先独立审查。
4. 只有依据诊断锁定修复、技术/派发审查通过、实际证据有效，才推进 assets 静态
   结果和独立结果评估。Owner 授权连续推进这些工作，无需逐项再次确认。
   外部请求、资源预算或运行范围实质变化时先更新本计划并独立审查，不隐式扩展。

## Validation and review

`git diff --check`、六路径范围、UTF-8/LF/final LF、旧输入摘要、结果/临时目录
absence，以及相关隔离测试。测试根必须一次性、合成上游输入；单元测试的 OS sandbox
禁止读取/写入真实仓库、联网。macOS 实测拒绝嵌套 sandbox_apply，因此新增真实 worker
测试由独立可信 supervisor 测试进程启动，每个 worker/sampler 直接使用生产沙箱。
该 supervisor 只运行固定的边界测试，网络入口被禁用，输入/receipt/输出均在合成根；
worker 不能读取真实仓库。只允许固定宿主 Python、sandbox-exec、sampler 与合成数据，
不能导入实际下载包或调用真实 assets。此差异必须纳入独立技术审查。
检查 traceback 尾部、phase、returncode 能穿过 supervisor 与终态记录；检查失败
不会变成成功、测试不会删除真实结果/隔离区。安全/可靠性修改由未参与编写者
审查精确 candidate Commit；必要修正也在本范围内复审，不自动增加路线。

## Non-goals

不修改 Blueprint/Contract/Application/Module 或 T2/T3 disposition，不安装/运行
Python/CLI/protobuf/Temporal，不启动服务/listener，不 push/PR/部署。不假称
v5 根因已明；不隐去历史请求或覆盖失败记录。不绕过既定限制来使测试通过。

## Stop conditions

输入/host 锁漂移、真实路径被测试修改、外部副作用不明、预算/sandbox/RSS/cleanup
异常、审查 finding 未关闭时停止受影响阶段。允许当前授权内的离线代码修复与
重新审查；任何新的实际请求须先得到精确派发审查，不无限增加尝试次数。

## Rollback

显式新修订回滚当前修改，保留 v5 原始失败证据。不重写共享历史。
网络请求不可撤销，按实际结果保留；仅清理由本任务证明拥有的临时目录。

## Deviation

v5 记录只能证明 decode worker 非零退出，200 字符 stderr 头部丢失底层异常。
本切片优先补实际 worker 边界覆盖与诊断，再决定后续获取范围，避免重复盲试。

## Remaining risk

v5 根因、decoder import 到达情况仍未知；合成测试不等于实际 native wheel 可用。
RSS 为采样监控并非硬内存隔离；许可证、embedded component 和 advisory 资格
仍可能未闭合。本切片不保证工具链资格或 T2/T3 runtime 会通过。

## Current validation

50 个独立测试通过：47 项在 deny-default 单元测试沙箱内，3 项在独立 supervisor 下
启动真实受限 worker/sampler（包括许可接受/撤销、合成导入成功/失败、解码异常，及
两进程组清理）。无网络、无下载包导入。默认 CLI 静态验证通过。
补充修正 worker 退出与 RSS 查询之间的竞争：只在发送采样请求之前已确认进程终止时转入退出诊断，
运行中的采样异常仍停止；没有有效样本的正常退出不能视为成功。
实际 wheel 导入与最小解码仍未执行；当前仅待技术及限定 wheel 派发独立审查。

初轮独立审查为 `0 blocker / 1 major / 0 minor`，finding 为错误 identity/EOF/sampler
退出可能被 worker 同时退出掩盖。已收窄到发送请求前的专用退出错误；新增第二次
采样错误 sequence、响应 EOF、sampler 退出与 worker 同时退出的 supervisor 负例，
均要求原错误传播并验证两进程组已消失。等待修正精确候选复审，仍无执行 receipt。

## Reviewed wheel dispatch

技术修正复审及一次 wheel 派发独立审查=`0 blocker / 0 major / 0 minor`。
下列精确 receipt 仅授权上述一次 wheel-recovery，assets receipt 尚未发行。
探针失败保留结果并停止，不重复获取或导入。旧文件、预算与执行边界不变。

V6TechnicalReview=passed; CodeSHA256=47232d6a2bf788e570c07d65e866c4cdddaa0e51026593e4188ab427f99bb584; LocksSHA256=8925006e89e86f58fa103006ea4ad3a363e7170948fa95894f1722f72ac8c4b0; TestsSHA256=1e0a9d2018971af6bfc28a7125b630325f45ce4c931205190418b025b922abf0; DecoderSHA256=845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d; IncidentSHA256=fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480

V6WheelExecutionReview=consumed-and-revoked; CodeSHA256=47232d6a2bf788e570c07d65e866c4cdddaa0e51026593e4188ab427f99bb584; LocksSHA256=8925006e89e86f58fa103006ea4ad3a363e7170948fa95894f1722f72ac8c4b0; TestsSHA256=1e0a9d2018971af6bfc28a7125b630325f45ce4c931205190418b025b922abf0; DecoderSHA256=845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d; IncidentSHA256=fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480

## Actual wheel result and proposed assets dispatch

唯一 wheel 调用成功退出。原始 `WHEEL_RECOVERY_RESULT.md` SHA-256=
`7e6b5a0bdce1a626a9afb42c56cf7fdc07ad0fa27c93b808ca2fdc44f050d8f9`；
3/3 metadata GET 共 251,322 bytes、1/1 wheel GET 共 640,560 bytes；无新 advisory。
真实 sandbox canaries 通过，exact native Digest/module origin/version/backend 检查通过，
17-byte plaintext → 26-byte Zstandard frame → 原文一致。累计 transfer=100,967,623，
metadata=2,356,396，advisory 仍 1 次/2 bytes。wheel receipt 已消费撤销。
新 wheel 按结果内 uid/inode/mode/size/hash 留在 v6 quarantine，scratch 已缺失，
无关联 worker/sampler。旧 v5 根因仍未知，不把本次成功回填为旧运行成功。

提请独立审查原始 wheel 证据及下阶段限定派发：一次 assets 调用，三个既定 metadata
GET、三项 exact artifacts 各一次 GET，最多 15 个 OSV POST；时间、资源、来源、
固定写路径、累计预算及失败停止/清理要求全部取本计划与未变的 v6 LOCKS。
assets worker 只进行受限归档解码和静态检查；不执行所下载的 Python/CLI/protobuf，
不启动 Temporal/T2/T3。只有 wheel evidence 与该派发均独立通过，才发行 assets receipt。
当前 `RESULT.md` 缺失，工具链 qualification 仍未通过。

## Reviewed assets dispatch

Wheel evidence 与本计划限定的一次 assets 派发独立审查均=`0 blocker / 0 major / 0 minor`。
下列 receipt 只授权一次既定静态 assets 调用，实际结果仍须审查。

V6WheelEvidenceReview=passed; WheelSHA256=7e6b5a0bdce1a626a9afb42c56cf7fdc07ad0fa27c93b808ca2fdc44f050d8f9

V6AssetsExecutionReview=consumed-and-revoked; CodeSHA256=47232d6a2bf788e570c07d65e866c4cdddaa0e51026593e4188ab427f99bb584; LocksSHA256=8925006e89e86f58fa103006ea4ad3a363e7170948fa95894f1722f72ac8c4b0; TestsSHA256=1e0a9d2018971af6bfc28a7125b630325f45ce4c931205190418b025b922abf0; DecoderSHA256=845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d; IncidentSHA256=fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480; WheelSHA256=7e6b5a0bdce1a626a9afb42c56cf7fdc07ad0fa27c93b808ca2fdc44f050d8f9

## Actual assets failure and bounded source diagnosis

唯一 assets 调用 exit 2；三个 metadata 与三个 exact 工件 GET 均成功，metadata
1,602,433 bytes、工件 98,334,430 bytes，无新 advisory。真实 worker 已通过 receipt、
canary、decoder import 和 archive size/SHA；在 archive-scan-started 阶段首次读取失败：
`zstandard.backend_c.ZstdError: zstd decompress error: Frame requires too much memory for decoding`。
完整有界诊断保存在原始 RESULT；不是网络、校验或 import 失败。v5 错误仍无法追溯。
原始 RESULT SHA-256=`a3cd4a30d49d42ff9554cbec0430e0286d08e1cd8885fa37efebcf24feafd8f7`；累计 transfer=199,302,053，
metadata=3,958,829，advisory 仍1次/2bytes。scratch/quarantine 已缺失，assets receipt 撤销。
v6 code/lock/tests/两结果从此保留原字节；没有第二次 v6 GET 或导入许可。

为解决已定位的参数/窗口问题，提请与失败结果一并独立审查以下只读诊断范围：
只访问已锁 decoder tag commit `7a77a7510b8ce068e4a103d29aea1b5ec829d8b6` 的两个官方源文件：

- `https://raw.githubusercontent.com/indygreg/python-zstandard/7a77a7510b8ce068e4a103d29aea1b5ec829d8b6/c-ext/decompressor.c`
- `https://raw.githubusercontent.com/indygreg/python-zstandard/7a77a7510b8ce068e4a103d29aea1b5ec829d8b6/docs/decompressor.rst`

各最多1次 GET，不重试、无redirect/proxy/credential，每响应最多1MiB、15s，总计2MiB。
只保存请求计数、响应摘要及必要语义摘录到 `DIAGNOSTIC_RESULT.md`，不执行远程代码；
本次只读研究不产生工件、安装或新的解码尝试。需独立 review 通过后才执行研究。
若 source 意义不明或失败，则记录缺口；若明确单位错误，后继修正必须保留 v6 证据、
先更新白名单与新一轮预算并复审，再考虑任何真实获取，不靠自动放宽 RSS/window 限制。

失败结果初审的 reader 状态不一致已修正，复审=`0 blocker / 0 major / 0 minor`。
结果接受为 terminal-failed 证据；上述两个 exact-tag URL 的一次只读诊断已获独立审查通过，
只允许生成 DIAGNOSTIC_RESULT，v6 assets/runtime 继续 blocked。

限定源码诊断已完成：2/2 GET、56,808 bytes，原始 DIAGNOSTIC_RESULT 已保留。
C extension 把参数原值直接传到底层；单位修正由独立 [Zstandard window correction](TF00_T2_T3_ZSTANDARD_WINDOW_CORRECTION.md) 承接，
v6 不再次获取/import/decode，旧结果与技术文件不变。
