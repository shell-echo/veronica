# TF00 T2/T3 prebuilt resource-boundary correction

## Status and decision

`accepted / technical-candidate-reviewed-preexecution-only`。独立 exact plan
review 与 `v3` 三文件技术候选的独立 exact review 均为
`0 blocker / 0 major / 0 minor`。候选只接受为 preexecution-only input，
执行 review receipt 现作为独立
[decoder evidence execution](TF00_T2_T3_PREBUILT_DECODER_EVIDENCE_EXECUTION.md)
计划的 dispatch 写入；该计划独立 exact review=`0/0/0` 已通过，
唯一 decoder stage 已执行并完成独立结果审查。仓库所有者已授权继续处理
[已关闭的资源边界路线](TF00_T2_T3_PREBUILT_RESOURCE_BOUNDARY_SUCCESSOR.md)
独立技术复审剩余的两个 Major。本计划是 T2/T3 第 1 个工具链资格关口内的
独立 successor，修复候选必须写入新的 `v3` namespace；不得修改已拒绝的
`v2` 三文件或旧 `v1` 草稿。计划接受与离线候选创建均不授权
artifact GET、decoder 导入、安装、runtime、结果发布或工具链资格结论。
T2/T3=`unknown`，工具链=`not-qualified`，BP05 仍 blocked。原定 2 个
关口不变；4 个交付步骤中的技术候选与 decoder 证据已完成，剩余 2 个。

## Applicable authority and inputs

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划、
  [已关闭的资源边界路线](TF00_T2_T3_PREBUILT_RESOURCE_BOUNDARY_SUCCESSOR.md)
  及其独立复审结论。该路线的 `v2` 技术候选初审为 `1/4/0`，唯一同范围
  修正复审为 `0/2/0`；路线已关闭，未发生本路线 artifact GET/import/runtime。
- Accepted [toolchain source screen](TF00_T2_T3_PREBUILT_TOOLCHAIN_SOURCE_SCREEN.md)、
  reviewed [recovery RESULT](../feasibility/tf00/t2_t3_prebuilt_recovery_v1/RESULT.md)
  `sha256:707db05871f3d96bb60f3efb2a367ada484ffe1199a876ce6d990db31a4f50c7`，
  [runtime v2 static lock](../feasibility/tf00/t2_t3_runtime_v2/LOCKS.json)
  `sha256:dbc54ed785fe44b94fadfa4741e4c885036d9e32cda24b16bf6fe611a32765dd`。
  Accepted Blueprint r24 为 `veronica-blueprint-kernel-v1-revision-0024`，
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`。
  这些输入不因本计划升格为 artifact 字节、工具链资格或 T2/T3 结果。
- 拒绝的 `v2` 候选仅作精确诊断输入：`LOCKS.json`
  `sha256:1c812ebb60e626f173e9e9f5bea0e4902803ac4cd3f66888d476e75e0422e4cd`、
  `inspect_supplement.py`
  `sha256:de5b6cdcef0ea7d4a512ebd700b583d0cca9cbf61ee4eb95c43e6ca98a1c23aa`、
  `tests/test_inspection.py`
  `sha256:1d2c95b93fccc145e8a531212d7f855b68d1d1b774484fd3408c8eff42ab1f0f`。
  不继承其 technical acceptance、review receipt 或执行授权。

## Problem and bounded option

`asset_evidence()` 在验证隔离区文件后先运行输入检查、preflight 与第一次
`RESULT` 写入，之后才进入清理 `try/finally`。任一前置操作失败都可能
遗留隔离区；`cleanup-decoder` 还会在清理前执行与清理无关的全局静态工具
Digest 检查。另一路顺序执行中，CLI 扫描的 `scratch/native-00000`
未移除，protobuf wheel 提取再次独占创建同名文件，必然冲突。

比较两种有界修复：仅在原位增加异常分支无法覆盖所有未来前置失败，
且违反已关闭路线的不可原位修正规则；新 namespace 可保留失败证据，
并用统一的所有权/清理边界与按工件分隔的提取路径做完整负例验证。
因此只派发后一种。不得借修复扩大 sandbox、网络、资源预算或来源集合。

## Scope and ownership

本次计划 writer 仅可修改本计划、`plans/README.md`、`STATUS.md`。
计划独立 exact review 达 `0 blocker / 0 major` 后，后续单一技术 writer
才可创建 `feasibility/tf00/t2_t3_prebuilt_supplement_v3/`，技术白名单严格为
`LOCKS.json`、`inspect_supplement.py`、`tests/test_inspection.py`，并按需更新
上述三个 ProjectControl reader。`v3/DECODER_RESULT.md` 与 `v3/RESULT.md`
不属于本次技术候选写入授权；它们只可能在后续独立审查和单独执行授权后
按原两阶段证据流程产生。`v2`、`v1`、上游输入与既有
`.f4-research-capture-parent/` 保持不变。同一所有权边界同时只有一个 writer。

## Required technical correction

`v3` 必须重新绑定本计划、`v3` 的 exact lock/code/review receipt、
result 路径、scratch/quarantine 前缀和 sandbox authority reads；不得沿用
`v2` 的通过标记。除下面两处修复外，保留原计划锁定的来源、预算、
deny-default sandbox、环境/FD/credential-service 负例、固定 worker
输出、50 ms RSS 监测与 kill/reap 控制；所有控制仍须独立验证。

1. `v3` 的隔离区所有权一经验证并转交 assets 阶段，所有可能抛错的
   输入检查、preflight、预算读取和首个结果写入都必须处在覆盖清理的
   外层边界内。成功、普通失败、异常和结果写入失败都必须尝试严格的
   owner/scope/type 检查、删除和 absence 证明。清理失败不得报告成功或
   `verified-absent`；结果发布失败不得伪造终态证明，须停止并保留可核查
   的本地残留状态。成功清理后的普通 terminal failure 明确记录
   `quarantine_cleanup=verified-absent`，若无法发布记录则仍保持 fail closed。
2. `cleanup-decoder` 必须先验证其清理所需的 exact lock、计划中的拒绝
   授权、decoder record、隔离区 path/owner/type/size/SHA，再执行清理；
   不得因与清理无关的 `lipo`、`otool`、`go` 或其他静态工具 Digest 漂移
   而拒绝清理。与清理**相关**的锁、记录或文件身份漂移时禁止盲删，
   保留明确的阻塞状态供人工核查；不得回退到宽泛递归删除。
3. CLI 与 protobuf 提取使用确定性且互不重叠的工件路径/目录，保持
   独占创建、owner/scope/type 检查与 512 MiB scratch 总上限。不得覆盖
   worker 固定 `native-slot-*`、前一工件或外部文件；失败后不得误删
   其他工件。若选择保留两份提取物，必须计算并验证两者累计占用。
4. 离线矩阵至少注入 claim 后的 `check_inputs` 漂移、preflight 失败、
   首次/后续结果写入失败、清理失败与清理成功的普通失败；验证实际
   absence、terminal 字段或无法发布时的 fail-closed 状态。另用合成
   CLI tar 与 protobuf wheel 在**同一 scratch** 完成先 CLI 再 protobuf
   的提取/静态检查顺序，验证文件名、两者身份、预算及无覆盖/误删。
   不得以分别测试两个 parser 代替完整顺序路径。

## Non-goals

不改变 r24、Blueprint、Contract、Application、Module、TF00 v2、F1、
供应商/版本/锁定来源、Python/CLI/SDK 选择、既有资格结论、50 ms RSS
采样风险分类或两个关口顺序。不执行 artifact GET、metadata network、
decoder import、安装、下载二进制执行、fixture/T2/T3 run、credential、
平台 Gate/Evidence、push、PR、部署或生产写入。技术候选审查通过也只
能进入后续 decoder evidence 的单独授权判断，不能自动执行。

## Validation and review

计划阶段检查 branch/HEAD、三棵树、输入 Digest、v3 不存在、白名单、
链接、UTF-8/LF/final LF 与 `git diff --check`，并由未参与编写者审查
精确计划 Commit。计划审查通过仅允许后续创建离线 `v3` 技术候选。
技术阶段须运行针对以上故障注入/顺序路径的专项测试、既有离线矩阵、
静态语法/资源/无网络检查、当前与无 Git 副本检查、`git diff --check`；
候选以精确 Commit 接受独立安全/可靠性审查。技术 review 达
`0 blocker / 0 major` 且明确维持 sampled-RSS 剩余风险分类前，不得
artifact GET 或 decoder 导入。计划和技术 review 各最多允许一次
同范围 finding 修正及复审；之后仍有 blocker/major 即关闭本路线，
不得自动开新版本或新增宏观步骤。

## Stop conditions

输入 Digest 漂移、v3 白名单外写入、旧 v2 被改动、清理 owner/absence
不可证明、相关 lock/record 身份不符、普通失败被报告为成功、原生文件
相互覆盖或误删、scratch/worker/网络/sandbox 边界扩大、测试矩阵
不完整、review blocker/major 未关闭：立即停止，保留可审查差异，
不获取工件、不导入 decoder、不发布工具链资格。外部副作用状态不明时
先确认并清理本任务拥有的资源，不以继续执行补证。

## Rollback

未提交计划改动只撤销本计划的三个 ProjectControl 路径；已提交或被
下游消费的改动通过新的显式修订处理，不重写已关闭路线。后续技术
候选失败时保留静态候选供审查；若曾创建 task-local scratch/quarantine，
只按已验证所有权清理并记录是否证明 absence，不碰无关目录。

## Deviation

本计划只修复 v2 复审的两个 Major，复用已审查的受限静态检查方向；
不把 v2 变为 accepted，也不把 50 ms RSS 采样声称为硬内存限制。

## Remaining risk

当前技术候选、decoder dispatch 与 decoder 证据均通过独立 review；
其他三个工件仍没有本路线的补充静态证据。
当前主机的真实 canary
曾因 50 ms 采样间隔超限和 30 ms `ps` 超时而 fail closed，随后当前树与
无 Git 投影的离线测试均通过；这说明执行可用性受主机调度影响，不能
放宽采样边界或据一次通过宣称稳定。采样间隔中的瞬时 RSS 峰值、
native wheel 供应链、license、
组件和安全通告闭包仍需按两阶段流程评估；静态资格不能证明 T2/T3
durability，也不能启动 BP05。下一交付是独立授权的 assets evidence。

## Current technical candidate

已审技术候选只包含 `feasibility/tf00/t2_t3_prebuilt_supplement_v3/` 内的 `LOCKS.json`、
`inspect_supplement.py`、`tests/test_inspection.py` 三个文件；lock SHA-256 为
`62af17b3c111a0ee681d5eea6f82544803fd9957ae299ee5fba3577eeb63b8b6`，
code SHA-256 为
`995d2994f2e0ebe95acf5dbf391820df959fabb2c9ec32997b89d0d907acaf8c`。

TechnicalCandidateReview=passed; TechnicalCandidateSHA256=995d2994f2e0ebe95acf5dbf391820df959fabb2c9ec32997b89d0d907acaf8c; TechnicalLocksSHA256=62af17b3c111a0ee681d5eea6f82544803fd9957ae299ee5fba3577eeb63b8b6

候选把清理边界覆盖到 quarantine claim 后的预算初始化、输入检查、
preflight 与结果写入；清理成功的普通失败记录 `verified-absent`，清理
失败或结果无法发布则 fail closed。`cleanup-decoder` 跳过无关静态工具
检查，仍验证相关记录与隔离区身份。CLI/protobuf native 文件使用独立
确定性名称，继续使用独占创建与累计 scratch 检查。当前树 41 项离线测试、
无 Git task-local 投影（仅在临时副本中重绑绝对 repository root 和 lock
SHA）41 项测试、语法检查和直接 offline CLI 均通过。原字节异址搬迁
按锁定规则以 `repository-root-drift` fail closed；无 Git 测试不声称原字节
可异址运行。独立 technical review=`0 blocker / 0 major / 0 minor`，
确认两个 Major 已关闭、原有边界未扩大，50 ms sampled-RSS 可用性风险
已如实保留。上述 receipt 已由已审查的 decoder execution plan
用于唯一一次调用，不授权 decoder import、assets、runtime 或正向资格。
新增 [DECODER_RESULT.md](../feasibility/tf00/t2_t3_prebuilt_supplement_v3/DECODER_RESULT.md)
原始状态为 `evidence-review-pending`，结果 SHA-256 为
`845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d`；
独立结果 review=`0/0/0`，仅接受 limited inspection-only decoder evidence。
v3 scratch 与 `RESULT.md` 缺失，单一 wheel quarantine 保留供后续受限检查；
assets 执行 receipt 曾随独立
[assets evidence execution](TF00_T2_T3_PREBUILT_ASSETS_EVIDENCE_EXECUTION.md)
计划的 dispatch 通过 exact review=`0/0/0`；但调用前 offline canary
以 `rss-monitor-gap` 停止，assets stage 未启动、额外 GET=`0`。
本路线不重试；为使技术 gate fail closed，已撤销 assets 执行 receipt。
受阻 closeout 独立 review=`0/0/0`；decoder 证据的 limited
inspection-only review 仍为 `0/0/0`。
