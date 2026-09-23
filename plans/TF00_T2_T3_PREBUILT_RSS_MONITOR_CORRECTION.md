# TF00 T2/T3 prebuilt RSS monitor correction

## Status and decision

`in_progress / plan-review-pending`。Owner 已授权继续处理
[assets evidence execution](TF00_T2_T3_PREBUILT_ASSETS_EVIDENCE_EXECUTION.md)
调用前的 `rss-monitor-gap`。该路线已 blocked 且不重试；本计划是独立
correction，不恢复旧 dispatch。只处理第 1 个工具链资格关口内监测器的
可用性。原定 2 个未完成关口/2 个交付项不增加；T2/T3=`unknown`、
工具链=`not-qualified`、BP05 blocked。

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
  decoder review=`0/0/0`，用途限于静态检查。受阻路线的 assets
  `RESULT.md` 不存在，三项新 GET=`0`；v3 wheel quarantine 保留为
  已验证身份的 task-local 输入，不能因路径存在便视为可信。
- 本机观察：macOS `26.6.2` / build `25G83`，SDK `27.0`。
  SDK `sys/resource.h` `sha256:1067178025c5fd88c9a1b8206a07c2695ef94dd471fe2783f06c512995382961`
  声明 `RUSAGE_INFO_V0`、`ri_resident_size`；`libproc.h` 声明
  `proc_pid_rusage`。只读本机试验中 100 次自身调用的最大耗时约
  `0.01 ms`，并在受控子进程上观察到稳定的 start identity；这只是
  可行性观察，不证明 50 ms 调度 SLA 或未来 OS 兼容性。

## Problem and option decision

v3 `sample_worker()` 每次启动 `/bin/ps`，还需解析 PID/PPID/PGID/RSS；
supervisor 把从上次样本到本次完成超过 50 ms 判为 `rss-monitor-gap`，
并 kill/reap worker。旧 assets 路线在调用前 offline canary 命中该
停止条件，未进入任何 GET。单纯扩大 50 ms、跳过采样或在同一路线
再试均违反已审边界。

比较方案：保留 `/bin/ps` 并调整调度不消除外部进程启动开销；更换硬
内存机制需要新的平台证明，本机 `RLIMIT_AS` 已知不可用。新候选可把
高频采样改为进程内调用系统 `proc_pid_rusage`，保持原 50 ms 间隔、
1 GiB 阈值、超限 kill/reap 与缺样 fail closed。`Popen` 直接子进程
身份、PGID、`ri_proc_start_abstime` 和读取结果应共同验证；系统调用
失败、身份不符、返回值异常或时间间隔超限都停止。该方案仍是抽样，
不声称硬上限，也不保证每次主机调度都会通过。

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
   与结果发布边界不得放宽。候选必须锁定本机 API/ABI 与 OS 输入，
   在 OS/header/ABI 不匹配时 fail closed；不得以一次本机计时替代验证。
2. 采样必须绑定实际 `Popen` 子进程、PGID 和稳定 start identity，检查
   返回为正且不超阈值的 `ri_resident_size`。不得把 `ri_phys_footprint`
   偷换为 RSS，或把无样本/失败当作 0。进程退出、PID 重用、字段
   解析、时钟间隔、负例 kill/reap 均须有可观察的 fail-closed 行为。
3. v4 的 reviewed gate 必须绑定新 code/lock 的精确 Digest、accepted v3
   decoder result Digest 和新的独立执行 receipt；不能继承 v3 已撤销
   的 assets receipt。v3 quarantine 的 owner/type/mode/size/SHA 必须在
   认领前再次核对。被成功认领后的所有失败路径要清理已验证属于本
   任务的 quarantine，证明 scratch/进程 absence；不误删 foreign 目录。
4. 离线测试覆盖 native API 返回失败/异常数据、PID/PGID/start identity
   不符、慢采样、阈值超限与 kill/reap、缺失 receipt、输入漂移及 v3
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

从 v3 的高频 `/bin/ps` 子进程采样，收窄为宿主进程内的系统接口
采样。此举降低每次采样的进程启动开销，但不会改善任何被禁止的
能力或扩大读取/网络/内存预算，也不形成硬内存限制。

## Remaining risk

调度暂停仍可能产生 `rss-monitor-gap`，并使新候选再次 fail closed；
抽样之间的瞬时 RSS 峰值仍不可观察。系统 API 的驻留字节与 `/bin/ps`
读数不是同一时刻的值，本机对照只支持近似一致，不证明所有 OS
Revision 等价。decoder wheel 的供应链、BSD/GPL 文本、Python full
嵌入组件和安全通告均未闭合。当前未完成的仍是原 2 个关口/2 个交付项。
