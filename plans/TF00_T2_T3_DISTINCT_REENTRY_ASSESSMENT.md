# TF00 T2/T3 distinct re-entry assessment

## Status and decision

`accepted / reviewed-route-closed`。这是仓库所有者本次继续工作所授权的一次只读 ProjectControl 判断，
不是已退役 U2 的续跑或 acquisition/runtime dispatch。决定只回答：现有输入能否解除
T2/T3 的 `unknown`，以及是否存在比旧 CPython 源码构建更小的独立后继方向。

当前判断为 **不能直接运行或重算 T2/T3；可将 task-local 预构建 Python 发行物作为
一个全新路线的优先比较对象**。这不是选型、资格通过或执行授权。旧 U2 与 v1-v3
acquisition candidates 保持原有终态；TF00 及 BP05 状态不变。

本切片只有一个宏观步骤：完成本判断、三路径状态同步、验证和必要独立审查后收口；
不因 finding 自动增加步骤。本切片已完成，剩余 **0 个宏观步骤**。后继若要执行，
须新索引独立切片。

## Applicable authority and observed inputs

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md) 与本计划。
- Current selected accepted Blueprint r24，revision
  `veronica-blueprint-kernel-v1-revision-0024`、Blueprint Digest
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`、
  authority `veronica-repository-owner`、AcceptanceRecord
  `acc91327-c65a-45dd-a99b-c8e9f7ce74d0` / Digest
  `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`；
  T2/T3 比较与否决边界来自 r24
  [BP04 reliability](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md)
  和 `ADR-BP00-005-R2`。
- Current reviewed TF00 v2 [REPORT](../feasibility/tf00/REPORT.md)
  `sha256:75e704d14f8cb1f7520e385aec5d843051fd7a34c09e9d53331a2d9f3e6530a4`、
  [REPORT_INPUTS](../feasibility/tf00/REPORT_INPUTS.json)
  `sha256:b78537b79c9fcf3af3948a28ff8da31c11b394aed19393cabd9a946661ab22f6`、
  [TF00_RESULT](../feasibility/tf00/TF00_RESULT.json)
  `sha256:d11e6fa7304cf4a55dba29e22f9bdf79911cb74ff6e359e5a9a22c738655c6f7`。
  T2/T3=`unknown`，无 run record 或 formed candidate disposition，`bp05_authorized=false`。
- [F1 candidate/reducer baseline](../feasibility/tf00/CANDIDATES.md) 要求 T2/T3 的
  `temporal-server` mature family 分别通过，reference 不能替代；每个假设保留独立
  fixture、run identity、observation、reducer 与三次运行。已接受的
  [runtime v2 static lock](../feasibility/tf00/t2_t3_runtime_v2/LOCKS.json)
  `sha256:dbc54ed785fe44b94fadfa4741e4c885036d9e32cda24b16bf6fe611a32765dd`
  只是一份 `preexecution-blocked` 输入，其中 Python 要求 `>=3.10`，CLI `1.9.1`
  与 SDK `1.33.0` 尚未取得执行资格；其 `run_t2_t3.py` 仍是 fail-closed placeholder。
- 已接受的 [U2 terminal disposition](TF00_STAGE2_U2_T2_T3_ROUTE_DISPOSITION.md)
  把原 Stage 2 U2 标为 `retired-no-successor`。其后 v3 acquisition candidate 的
  独立审查为 `5 blocker / 3 major / 0 minor`；该 candidate 不可原位修复、获取
  artifact 或启动 runtime。此历史结果说明旧路线不具执行资格，不证明 T2/T3
  假设失败。
- 2026-09-23 的只读本机观察：默认 `python3` 是 `3.9.6`；mise 管理目录中有
  arm64 Python `3.10.21` 与 `3.12.14`，后者可运行、当前未安装 `temporalio`；
  `temporal` CLI 不在 PATH。该用户级解释器为 ad-hoc 签名，未找到可把其安装
  字节绑定官方发布 artifact 的来源记录。这些只是易漂移的 host observation，
  不能成为 task-local dependency lock、架构事实或运行授权。
- 官方只读参考：[Python 版本状态](https://devguide.python.org/versions/)
  列出 3.10 预计 2026-10 结束支持、3.12 预计 2028-10；
  [PyPI `temporalio` 1.33.0](https://pypi.org/project/temporalio/1.33.0/)
  声明 MIT、Python `>=3.10` 并提供 macOS arm64 `cp310-abi3` wheel；
  [Temporal CLI 文档](https://docs.temporal.io/cli) 与
  [CLI release](https://github.com/temporalio/cli/releases/tag/v1.9.1)
  仅用于后继 artifact/source 复核。
  [python-build-standalone 发行物说明](https://github.com/astral-sh/python-build-standalone/blob/main/docs/running.rst)
  提供 macOS arm64 的 task-local 预构建方向；其 release、artifact、Digest、许可证、
  供应链、安全、动态依赖和升级/退出尚未为本路线锁定。外部资料不定义 Veronica 语义。

## Scope and decision basis

本切片只比较重新进入 T2/T3 所需的 Python/Temporal 工具链方向、旧路线边界
和最小准入缺口，不创建候选或更改 TF00 结果。

| 方向 | 已证实的价值 | 未闭合的条件与当前处置 |
|---|---|---|
| 继续 v3 源码构建或修补旧 acquisition candidate | 旧计划曾锁 CPython `3.14.7`、CLI 与 SDK。 | v3 `5/3/0`，supervision/cleanup、publication、dependency closure、fault harness 等不因 Python 版本可用而消失；旧 candidate immutable，**不沿此路续跑**。 |
| 直接使用用户级 mise Python `3.10.21`/`3.12.14` | 证明当前机器有兼容版本；3.12 的支持窗口较长。 | 安装来源、完整字节集合及可变用户级路径未锁；仅可作只读可用性观察，**不直接作为执行依赖**。 |
| 全新 task-local 预构建 Python + 已锁 exact Temporal CLI/SDK 版本 | 可避免 CPython 源码构建的 make/fork 拓扑；官方 SDK wheel 兼容 Python 3.12 的初步信息可查。 | **优先比较方向，不是已选实现**。须先锁发行物、URL/Digest、license、provenance/security、Mach-O/动态依赖、隔离目录、清理/期限，再审查 CLI/SDK 完整依赖闭包及当前性。不能重用 v3 的执行授权。 |
| Container 化 server/worker | 可能减少 host 安装。 | 引入额外 image、daemon、container/credential/cleanup 与跨边界网络输入；本切片不选择，只有预构建方向不合格时再独立比较。 |

该判断没有证明某个技术方案满足 T2/T3。F1 仍要求真实 `temporal-server`
family 的 T2 和 T3 各三次合格运行；reference-only、静态 fixture、CLI 版本输出或
Python 可用性均不能替代。T2 的 worker/workflow 迁移与可导出 Veronica watermark
不能偷换为 Server/SQLite schema 升级；T3 的断线/取消/late usage 要保留 BP01、
BP03R1、BP04 不同 owner。Temporal history、timer、task queue 和 callback 均只可作
observation，不可成为平台权威事实。

## Fixed re-entry gates and next action

若继续 T2/T3，只允许一个**全新**路线，先后通过两个有停止条件的关口；它们是
工作边界，不表示 T2/T3 一定通过，也不改动已收口 TF00 的零剩余阶段统计。

1. **工具链资格关口**：单独索引一个 exact-scope successor，比较 task-local
   预构建 Python、旧 source-build 与 container 方案，锁定选定 artifact 的版本、
   Digest、来源/许可证/安全、完整依赖和退出方式；明确资源、network、credential、
   cleanup 与可执行边界，并独立审查。缺少任一项就终止为 not-qualified，不写入
   runtime、不新增自动 correction chain。
2. **受限实验与报告关口**：仅在工具链合格并另行锁定 fixture writer、server/worker
   lifecycle、故障矩阵、三次独立 T2/T3 runs、runtime observation、cleanup 和
   reducer/report 时执行。任何未收敛副作用或权威缺口立即停止；报告仍为非权威输入，
   只有新报告经审查后 BP05 才能消费精确受影响单元。

本次下一步是第 1 关口的 artifact/source 资格输入，不是下载、安装或运行。若该
关口不能以合理成本闭合，应明确终止 T2/T3 新路线，再由项目 owner 决定是否
接受长期 blocked 状态或让精确 BP04/BP00 authority 重新审查假设；不得把
`unknown` 直接改为 `pass`、`fail` 或 `not_applicable`。

## Non-goals and ownership boundary

- 仅可写本计划、`plans/README.md`、`STATUS.md`；其余仓库路径和用户级
  Python/Temporal 资产只读。
- 不修改或执行旧 U2、v1-v3 acquisition、runtime v2 placeholder、r24、TF00 report、
  Blueprint、Contract、Application 或 Module。
- 不获取/安装 package、启动服务/worker/监听器/容器、访问 credential、运行
  T2/T3 fixture、发布 result、选择生产技术或授予 BP05 writer/CT00。
- 本评估不把官方项目文档当作 accepted Blueprint、Contract、Gate/Evidence 或成熟度。

## Validation and review

- 运行 r24 accepted-consumption 与 TF00 portable report verifier，核对 report 三
  Digest、T2/T3=`unknown`、F1 mature-family/pass 规则、U2 terminal 和 runtime v2
  placeholder/lock 原文。
- 检查三路径 allowlist、Git diff/Commit、UTF-8/LF/final LF、尾随空格、链接；
  保证旧技术文件和无关未跟踪内容不变。
- 因涉及跨 BP01/BP03R1/BP04 可靠性和依赖来源，未参与写入者需对精确 candidate
  Commit 独立审查；blocker/major 未关闭则本判断不能 `accepted`。

最终三路径交付的独立审查=`0 blocker / 0 major / 0 minor`。r24 accepted-consumption、
TF00 portable report verifier、23 项 report tests、runtime v2 verifier/15 项专项测试、
三路径范围、链接/格式与 Git diff/Commit 检查均通过。此审查不构成工具链资格、
T2/T3 disposition 或 BP05 接受。

## Stop conditions

Accepted r24 或当前 TF00 输入漂移；发现已存在合法 T2/T3 run/disposition；F1
规则与本判断冲突；将用户级 Python、reference 或静态候选提升为 pass；需要旧
candidate 原位修复、三路径外写入、网络/安装/runtime/credential 或审查仍有
blocker/major 时，保留可审查差异并停止本切片，不自动新增步骤。

## Rollback

提交前只撤销三路径本切片差异。提交或被后继消费后用新的显式修订切片纠正；
不重写历史或修改 accepted r24/TF00/旧候选。

## Deviation

本判断不改变 accepted r24、F1 或 TF00 disposition。本次只读检查发现的
Python 3.12.14 只改变可比较的工具链候选，不恢复已消费的执行授权。

## Remaining risk

预构建 Python 的 artifact/provenance、CLI/SDK 当前安全性与依赖闭包尚未锁定；
即使资格关口通过，真实 T2/T3 worker/workflow、故障注入、平台-owned watermark
和清理仍未实现。T6/T5/T7 同时保持 `unknown`，因此只解决 T2/T3 也不能接受 BP05。
