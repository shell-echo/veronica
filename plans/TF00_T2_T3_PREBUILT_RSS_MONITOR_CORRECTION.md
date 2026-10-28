# TF00 T2/T3 prebuilt RSS monitor correction

## Status and decision

`accepted / v4-technical-candidate-reviewed-preexecution-only`。初次独立 exact plan review=
`0 blocker / 2 major / 0 minor`：原生调用缺独立超时/回收控制，且 ABI
provenance 不足。下述同范围修正独立 exact re-review=
`0 blocker / 0 major / 0 minor`。v4 三文件技术候选初审=`0/1/0`，
请求后身份错误可能在 worker 同时退出时被吞掉；唯一同范围修正复审=
`0/0/0`，现接受为 preexecution-only 输入，不授权 artifact GET、
decoder import、assets 或 runtime。
后继 v4 assets 派发在 receipt 验证期间误触发内部
`asset_evidence()`，路线已受阻，receipt 已撤销；技术候选的
preexecution-only review 结论不提升为执行通过。
Owner 已授权继续处理
[assets evidence execution](TF00_T2_T3_PREBUILT_ASSETS_EVIDENCE_EXECUTION.md)
调用前的 `rss-monitor-gap`。该路线已 blocked 且不重试；本计划是独立
correction，不恢复旧 dispatch。只处理第 1 个工具链资格关口内监测器的
可用性。原定 2 个未完成关口/2 个交付项不增加；T2/T3=`unknown`、
工具链=`not-qualified`、BP05 blocked。

## Current technical candidate

`feasibility/tf00/t2_t3_prebuilt_supplement_v4/` 精确只有 `LOCKS.json`、
`inspect_supplement.py`、`tests/test_inspection.py` 三个 tracked 文件。
锁 SHA-256=`3021e387ef7020f72dafd5ce735b47db9632107497ef38b0fbda01685838a866`，
代码 SHA-256=`bbc53970b9c28e0e506d47f1187e2c15c76d616480d87ff554185f974d3316e9`，
测试 SHA-256=`6bb80edbafeb6d87e4ee6b632b8fc19aa8b1fb1fcea1eccd50b2f0427765e65b`。
当前树 42 项离线测试、无 Git task-local 投影 42 项、原样 offline
canary（0 GET）和格式/diff 检查在技术审查时通过；v3 lock/code/result
仍未漂移，但后继事故已清理 wheel quarantine 并产生作为事故记录保留的 v4
`RESULT.md`，详见
[v4 assets execution](TF00_T2_T3_PREBUILT_ASSETS_EVIDENCE_EXECUTION_V4.md)。
只有请求前确认的
worker 终止可在已有样本时结束采样；请求后的错误 sequence/身份仍
终止并回收 worker/helper。初审 Major 已经独立复审关闭。

TechnicalCandidateReview=passed; TechnicalCandidateSHA256=bbc53970b9c28e0e506d47f1187e2c15c76d616480d87ff554185f974d3316e9; TechnicalLocksSHA256=3021e387ef7020f72dafd5ce735b47db9632107497ef38b0fbda01685838a866

DecoderEvidenceReview=passed; DecoderEvidenceResultSHA256=845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d

前两行分别绑定 v4 technical review 和已独立接受的 v3 decoder 静态结果。
新 [v4 assets execution](TF00_T2_T3_PREBUILT_ASSETS_EVIDENCE_EXECUTION_V4.md)
的 dispatch receipt candidate 因预审验证意外触发 `asset_evidence()`
而已撤销；当前不存在 `AssetsExecutionReview=passed` 精确行。该路线
停止，旧 v3 执行路线仍关闭且不能重试。

## Applicable authority and inputs

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划、
  [v3 resource-boundary correction](TF00_T2_T3_PREBUILT_RESOURCE_BOUNDARY_CORRECTION.md)、
  已审 [decoder evidence](TF00_T2_T3_PREBUILT_DECODER_EVIDENCE_EXECUTION.md)
  与受阻 [assets execution](TF00_T2_T3_PREBUILT_ASSETS_EVIDENCE_EXECUTION.md)。
  Accepted Blueprint r24 仍为 current selected input；本次 Repository
  修正不改变 Blueprint/Contract/Application、TF00 v2 或 BP05 权威。
- 不可原位修改的 v3 技术输入：`LOCKS.json`
  `sha256:62af17b3c111a0ee681d5eea6f82544803fd9957ae299ee5fba3577eeb63b8b6`，
  `inspect_supplement.py`
  `sha256:995d2994f2e0ebe95acf5dbf391820df959fabb2c9ec32997b89d0d907acaf8c`，
  [decoder result](../feasibility/tf00/t2_t3_prebuilt_supplement_v3/DECODER_RESULT.md)
  `sha256:845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d`。
  decoder review=`0/0/0`，用途限于静态检查。旧 v3 受阻路线的 assets
  `RESULT.md` 不存在，三项新 GET=`0`；当时 v3 wheel quarantine 保留为
  已验证身份的 task-local 输入，现已被后继 v4 验证事故清理，不可
  再认领或静默重建。
- 本机观察：macOS `26.6.2` / build `25G83`，arm64，SDK `27.0`。
  SDK `sys/resource.h` `sha256:1067178025c5fd88c9a1b8206a07c2695ef94dd471fe2783f06c512995382961`
  声明 `RUSAGE_INFO_V0=0` 与 `rusage_info_v0`；SDK `usr/include/libproc.h`
  `sha256:246d87709fc6b9157ce5cf3c475656ac48e0e1ae8bbdc46cf45acd34294448cd`
  声明 `int proc_pid_rusage(int pid, int flavor, rusage_info_t *buffer)`，
  成功返回 `0`、失败返回 `-1` 与 errno。arm64 v0 结构大小 `96` bytes、
  `ri_resident_size` offset `64`、`ri_proc_start_abstime` offset `80`。
  runtime 逻辑库为 dyld shared cache 中的 `/usr/lib/libproc.dylib`，必须
  存在 `proc_pid_rusage` symbol；它不是可直接 hash 的磁盘文件，故需
  锁定 OS build、SDK 双 header、architecture 与 ABI shape，漂移即停止。
  只读本机试验中 100 次自身调用的最大耗时约
  `0.01 ms`，并在受控子进程上观察到稳定的 start identity；这只是
  可行性观察，不证明 50 ms 调度 SLA 或未来 OS 兼容性。

## Problem and option decision

v3 `sample_worker()` 每次启动 `/bin/ps`，还需解析 PID/PPID/PGID/RSS；
supervisor 把从上次样本到本次完成超过 50 ms 判为 `rss-monitor-gap`，
并 kill/reap worker。旧 assets 路线在调用前 offline canary 命中该
停止条件，未进入任何 GET。单纯扩大 50 ms、跳过采样或在同一路线
再试均违反已审边界。

比较方案：保留 `/bin/ps` 并调整调度不消除外部进程启动开销；更换硬
内存机制需要新的平台证明，本机 `RLIMIT_AS` 已知不可用。不能把
`proc_pid_rusage` 直接放在 supervisor 主控制线程：若该 C 调用阻塞，
调用后的时钟检查、worker kill/reap 和阶段 deadline 全部失效。
新候选采用**一个预启动的受限 sampler helper** 调用系统接口；父
supervisor 保持未阻塞，并在有界响应超时后回收 helper 与 worker。
高频路径不再逐次启动 `/bin/ps`，但保持原 50 ms 间隔、1 GiB 阈值、
超限 kill/reap 与缺样 fail closed。`Popen` 直接子进程身份、PGID、
`ri_proc_start_abstime` 和读取结果应共同验证；系统调用失败、身份
不符、返回值异常或时间间隔超限都停止。该方案仍是抽样，不声称
硬上限，也不保证每次主机调度都会通过。

## Scope and ownership

计划 writer 仅可修改本计划、`plans/README.md`、`STATUS.md`。独立 exact
计划 review 达 `0 blocker / 0 major` 后，单一技术 writer 才可创建
`feasibility/tf00/t2_t3_prebuilt_supplement_v4/`，技术白名单为
`LOCKS.json`、`inspect_supplement.py`、`tests/test_inspection.py`，并更新
上述三个 ProjectControl reader。v3 的 code/lock/tests/decoder result 与
历史结果不可修改；无关 `.f4-research-capture-parent/` 不动。
v4 只为后继 assets 静态证据候选：允许读取经重新验证的 v3 decoder
result/quarantine，v4 scratch/result 使用独立身份；不得重新执行 decoder
获取。`v4/RESULT.md` 仅可由**更后的独立执行计划和审查**授权，不属于
本技术候选。plan review 不授权网络、decoder import、assets 调用或
runtime。

## Required technical correction

1. v4 仅更换 RSS 高速读取及必需的 namespace/authority binding。原
   sandbox、固定环境/FD/credential-service 负例、CPU/fd/output、
   50 ms 采样、1 GiB RSS 阈值、进程组 kill/reap、metadata/GET/解包
   与结果发布边界不得放宽。候选必须锁定 OS build `25G83`、macOS
   `26.6.2`、arm64、SDK `27.0`、两个 header Digest、逻辑 runtime
   library/symbol、v0 flavor、调用签名、结构大小与关键 offset。helper
   在首次原生调用前验证这些值；任一不符或 symbol 缺失均 fail closed，
   不得以本机计时替代 ABI/provenance 验证。
2. 一个受限、预启动的 sampler helper 使用同一锁定 Python/code、
   固定环境/FD、deny-default sandbox、无 credential/network/任意写入，
   并设自身 CPU/fd/output 上限。父进程对 ready handshake 设独立
   monotonic timeout，helper 未 ready 不启动 worker。worker 启动后，
   父进程通过有界固定帧、递增 sequence 与 PID 发送采样请求；父
   supervisor 以实际 `Popen` handle 证明 worker 是自己的直接子进程，
   helper 只接受该次 handshake 绑定的 PID/PGID/start identity，
   不查询任意 PID，并用原生接口回答。每次响应由**未阻塞
   的父控制路径**在至多 30 ms 内等待，同时保持上次样本到本次完成
   不超过 50 ms。helper 卡在 C 调用、迟返回、退出、输出畸形/过大、
   sequence 不匹配或 deadline 超限时，父进程须 kill/reap worker 与
   helper 两个进程组并证明 absence；任一回收不确定即 fail closed。
   worker 启动失败、正常结束与父进程异常也必须收敛 helper；不得
   遗留 daemon/thread 或允许旧响应满足下一次采样。高频路径不再
   `Popen`/`ps`；helper 不能运行下载工件或写 task 外文件。
3. 采样必须绑定实际 `Popen` 子进程、PGID 和稳定 start identity，检查
   返回为正且不超阈值的 `ri_resident_size`。不得把 `ri_phys_footprint`
   偷换为 RSS，或把无样本/失败当作 0。进程退出、PID 重用、字段
   解析、时钟间隔、负例 kill/reap 均须有可观察的 fail-closed 行为。
4. v4 的 reviewed gate 必须绑定新 code/lock 的精确 Digest、accepted v3
   decoder result Digest 和新的独立执行 receipt；不能继承 v3 已撤销
   的 assets receipt。v3 quarantine 的 owner/type/mode/size/SHA 必须在
   认领前再次核对。被成功认领后的所有失败路径要清理已验证属于本
   任务的 quarantine，证明 scratch/进程 absence；不误删 foreign 目录。
5. 离线测试覆盖 header/symbol/flavor/size/offset/call-return 漂移、native
   API 返回失败/异常数据、永久阻塞与迟返回、ready/sample timeout、
   超时后两个 PID/PGID absence、PID/PGID/start identity 不符、慢采样、
   阈值超限与 kill/reap、缺失 receipt、输入漂移及 v3
   隔离区 foreign 负例；保留 v3 其余静态/顺序/清理矩阵的适用覆盖。
   本机只读 canary 可用于候选验证，但不能下载、导入 decoder 或
   创建 assets `RESULT.md`。

## Non-goals

不修改已接受 v3、不重跑受阻 assets 切片、不获取三个工件或 decoder、
不执行下载二进制或导入 wheel、不启动 Temporal Server/业务 worker/workflow/DB/
listener/runtime、T2/T3 fixture，不使用凭据/代理/包管理器。不改变
供应商、版本、来源、预算、Python/CLI/SDK 选择、Blueprint、Contract、
Application、Module、TF00 v2、BP05；不执行 push、PR、部署或生产写入。

## Validation and review

计划阶段核对 branch/HEAD、三棵树、精确输入 Digest、v4 namespace
不存在、v3 quarantine 和 `RESULT.md` 状态、白名单、链接、UTF-8/LF/
final LF、`git diff --check`，由未参与修改者审查精确计划 Commit。
技术候选只可在 corrected plan re-review 关闭两项 Major 后创建。
技术阶段运行新负例、继承离线矩阵、当前与无 Git 投影、静态语法及
相关本机 canary；精确技术 candidate Commit 由独立安全/可靠性 reviewer
审查。review 前不发布执行 receipt；有 blocker/major 不进入后继
assets dispatch。计划/技术各最多一次同范围修正复审；若仍未通过，
保留可审查候选并关闭本路线，不自动生成 v5。

## Stop conditions

v3 输入/隔离区、OS/SDK/ABI 或相关主机工具漂移；无法保持原采样/清理/
sandbox 边界；API 身份或 RSS 语义不明；必要负例失败；独立 review
存在 blocker/major：停止受影响写入，不运行 assets、无自动重试。
reviewed technical candidate 也只形成 preexecution input，不能自行
恢复已关闭调用或工具链资格。

## Rollback

未提交的本计划差错只在本次白名单内修正；已提交或被下游消费的更改
以新显式修订处理，不重写 v3 或旧 closeout。v4 离线候选失败时保留
静态 diff 供审查；仅清理能证明本任务拥有的临时资源。

## Deviation

从 v3 的高频 `/bin/ps` 子进程采样，收窄为单个预启动、独立可回收
的受限 helper 内系统接口采样。此举降低每次采样的进程启动开销，
但增加一个须验证生命周期的辅助进程，不会改善任何被禁止的
能力或扩大读取/网络/内存预算，也不形成硬内存限制。

## Remaining risk

即使改为有界 helper，调度暂停仍可能产生 `rss-monitor-gap`，并使
新候选再次 fail closed；helper 也增加一个须严格清理的资源。
30 ms 响应 deadline 不能放宽 50 ms 采样边界；
抽样之间的瞬时 RSS 峰值仍不可观察。系统 API 的驻留字节与 `/bin/ps`
读数不是同一时刻的值，本机对照只支持近似一致，不证明所有 OS
Revision 等价。decoder wheel 的供应链、BSD/GPL 文本、Python full
嵌入组件和安全通告均未闭合。当前未完成的仍是原 2 个关口/2 个交付项。
