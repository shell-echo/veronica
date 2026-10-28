# TF00 T2/T3 prebuilt assets evidence execution

## Status and decision

`blocked / preflight-rss-monitor-gap-no-assets-invocation`。本计划与 assets 执行
receipt 的独立 exact review=`0 blocker / 0 major / 0 minor`；仓库所有者已
授权继续下一个交付项。
受阻 closeout 的独立 exact review 也为 `0 blocker / 0 major / 0 minor`，
仅接受本次停止与清理状态，不接受 assets 静态证据或工具链资格。
本切片是 T2/T3 第 1 个工具链资格关口内的三个剩余工件静态证据尝试，
承接已独立审查通过的
[decoder evidence](TF00_T2_T3_PREBUILT_DECODER_EVIDENCE_EXECUTION.md)。
调用前原样 `--stage offline` canary 返回 `HALT:rss-monitor-gap`，命中
停止条件；`--stage assets` **未调用**，本路线不重试、不再发起本项 GET。
原定两个交付步骤均未完成；本切片不增加两个关口或自动打开 runtime。
工具链=`not-qualified`、T2/T3=`unknown`、BP05 blocked。

预检后 `RESULT.md` 与 v3 scratch 均不存在，未发现相关 runner 进程；
已审 decoder 的单一 wheel quarantine 仍保持 owner/type/mode/size/Digest
不变。assets 的额外 artifact GET=`0`，未在 sandbox 中导入 decoder。
执行 receipt 已从 v3 correction plan 撤销，以使技术 gate 也 fail closed；
decoder 结果的 limited inspection-only 审查结论仍有效。

## Applicable authority and inputs

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划、accepted
  [v3 correction plan](TF00_T2_T3_PREBUILT_RESOURCE_BOUNDARY_CORRECTION.md)、
  accepted [decoder execution](TF00_T2_T3_PREBUILT_DECODER_EVIDENCE_EXECUTION.md)、
  accepted [source screen](TF00_T2_T3_PREBUILT_TOOLCHAIN_SOURCE_SCREEN.md)、
  reviewed [recovery result](../feasibility/tf00/t2_t3_prebuilt_recovery_v1/RESULT.md)
  和 [runtime static lock](../feasibility/tf00/t2_t3_runtime_v2/LOCKS.json)。
  Accepted Blueprint r24 仍是 current selected input；本次 Repository 证据
  不改变 Blueprint/Contract/Application、TF00 v2 或 BP05 权威。
- 精确执行输入为 `v3/LOCKS.json`
  `sha256:62af17b3c111a0ee681d5eea6f82544803fd9957ae299ee5fba3577eeb63b8b6`、
  `v3/inspect_supplement.py`
  `sha256:995d2994f2e0ebe95acf5dbf391820df959fabb2c9ec32997b89d0d907acaf8c`，
  以及 [DECODER_RESULT.md](../feasibility/tf00/t2_t3_prebuilt_supplement_v3/DECODER_RESULT.md)
  `sha256:845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d`。
  技术候选与 decoder 结果的独立 review 均=`0/0/0`；后者只接受为
  limited inspection-only。decoder quarantine 中的锁定 wheel 必须再次验证
  owner、type、mode、大小和 Digest；不能仅凭结果文字信任其字节。

## Scope and ownership

单一 ProjectControl writer 仅可写本计划、`plans/README.md`、`STATUS.md`，
以及 v3 correction plan 中 assets gate 所需的精确 decoder review receipt
和当前执行状态。计划独立审查通过后，才可原样调用已审的
`feasibility/tf00/t2_t3_prebuilt_supplement_v3/inspect_supplement.py --stage assets`
**一次**。该调用唯一允许的 tracked 技术输出为同目录 `RESULT.md`；
task-local scratch 及已验证属于本任务的 decoder quarantine 必须在调用
结束时清理并证明 absence。保留无关 `.f4-research-capture-parent/`，
不修改 lock/code/tests、decoder record、旧候选或上游输入。一次调用后的
结果 review 由未参与写入者执行；存在 blocker/major 时不自动修正、重试。

## Bounded execution and evidence

1. 独立 reviewer 先审查本计划、精确三输入 Digest、review receipt、
   仅一次调用与白名单的 ProjectControl candidate。审查通过后再核对
   branch/HEAD、三棵树、上游/主机工具 Digest、`RESULT.md` 缺失、
   decoder record 与隔离区身份、v3 scratch 缺失。任一漂移即停止。
2. 调用先校验 review receipt 与 quarantine，之后在统一 cleanup 边界内
   运行 deny-default sandbox canary；环境、FD、stdin、凭据服务、网络、
   越界读写、派生进程、CPU/fd/output 与 50 ms RSS 采样须按 v3 原锁
   fail closed。sampled RSS 不等于硬内存上限；本机不能使用 `RLIMIT_AS`
   作为 1 GiB hard limit。canary 失败不得放宽或重试。
3. 仅核对锁内 GitHub/PyPI 官方 release metadata，并对三个锁定工件各
   发起最多一次 HTTPS GET：Python 3.12.14 full archive、Temporal CLI
   1.9.1 archive、protobuf 7.36.2 wheel。逐项校验名称、URL、大小、
   SHA-256、发布元数据与允许的 redirect；不换版本、URL、镜像或预算。
   合计锁定字节数为 98,334,430，连同已取得的 decoder 两项为
   99,686,503；总 transfer 上限仍为 120 MiB，阶段上限 600 秒，
   单项上限 180 秒，其他 metadata、redirect、chunk、scratch 上限
   使用 v3 lock 原值。实际尝试/完成次数必须入结果。
4. 在 task-local sandbox 内仅为解读 Python full `.zst` 而加载已隔离
   `zstandard` wheel；这是受限 decoder import，不是通用安装。
   不执行下载的 Python、CLI 或 protobuf。静态扫描 full archive 与
   既有 install-only 投影、CLI 与 protobuf 投影，检查许可证文本、
   Mach-O slices/load/id/RPATH、CLI Go build info/内嵌组件、protobuf
   RECORD/METADATA、PyPI OSV 查询、预算允许时的 Go OSV 查询与 Python
   组件清单；无法完成的版本/通告闭包必须明确记录为 `not-closed`。提取路径、
   成员/展开、worker 输出、进程和 scratch 均按已审代码/锁约束。
5. `RESULT.md` 终态须记录所有 transfer、Digest、预算、decoder result
   绑定、清理结果及 unresolved。调用后核对实际路径、scratch/quarantine
   absence、没有目标 listener/残留进程、result 格式与 `not-qualified`
   结论；提交精确结果 candidate 供独立 review。只有审查明确关闭来源、
   许可证、native/嵌入组件、安全通告和资源边界的适用缺口，才能另行
   判断工具链资格；静态证据或 `0/0/0` Repository review 本身不授权
   runtime。若缺口仍在，记录 `not-qualified`，不自动增加步骤。

## Non-goals

不安装或运行下载的 Python/CLI/protobuf，不启动 Temporal Server、worker、
workflow、DB、listener、runtime network、fixture 或 T2/T3 run；不获取
锁外 SDK/依赖，不使用凭据、代理、包管理器或备用来源。不修改 Blueprint、
Contract、Application、Module、TF00 v2、BP05、技术代码/锁或 accepted
decoder result。不执行 push、PR、部署或生产写入。

## Validation and review

计划/dispatch 阶段检查 exact Digest、索引、白名单、review gate、链接、
UTF-8/LF/final LF、`git diff --check`，由未参与编写者审查精确 candidate
Commit。执行前运行原样 offline CLI；正式调用自身的 canary/来源检查
不可被先前测试替代。结果阶段核对 3 项 GET 的实际尝试/完成次数和
size/SHA-256、预算、静态输出、文件身份、scratch/quarantine absence、
`git diff --check`，再独立审查 exact result candidate。若未通过，
保留失败结果与已证明的清理状态，不启动 runtime 或自动重试。

## Stop conditions

计划/dispatch review 未通过、输入/工具/隔离区漂移、sandbox/canary/RSS
采样不可用、来源/网络/归档/native/许可证/通告证据不闭合、预算超限、
结果发布或清理不可证明、独立结果 review 存在 blocker/major：停止
受影响后继。调用只有一次；失败不得再 GET、扩大资源边界或改镜像。
隔离区所有权不确定时不得盲删。

## Rollback

已提交的 ProjectControl 差错以新显式修订处理，不改写已审技术候选。
已发出的 GET 无法撤销，记录实际尝试次数。失败时只清理经验证属于
本任务的 scratch/quarantine；清理失败保留可审查状态并停止后继。

## Deviation

本阶段允许在受限 sandbox 中导入已审 decoder wheel，仅用于静态解读
锁定的 Python full archive；不把该导入称为安装、工具链资格或 runtime。
50 ms RSS 采样仍是观察性控制，不宣称硬内存隔离。本次未进入导入阶段；
主机调度使调用前 canary 的采样间隔超限，按计划停止。

## Remaining risk

decoder sdist 同时含 BSD/GPL 文本，许可证适用性仍须按实际组成判断。
Python full archive 的嵌入组件版本和通告可能无法由静态扫描闭合；
PyPI/GitHub/OSV 的一次响应不能证明可复现构建或持续无漏洞。
因未生成 `RESULT.md`，三个工件的补充静态证据仍缺失，工具链仍是
`not-qualified`，第 2 个 T2/T3 runtime 关口不能启动。当前仍有 2 个
未完成关口/2 个原定交付步骤，但本路线已 blocked，无自动后继或重试。
