# CT211 首次安装身份与治理根引导提案

当前候选发行见本文件单独索引的 [CT212 独立发行计划](#r34-candidate-issuance-plan)。
下列原提案交付不因发行被提升为架构接受或真实安装。

## 状态、Scope 与输入

`accepted / initial-installation-proposal`。本片交付一个非权威 Blueprint 候选
提案：仅覆盖一套全新安装中，既有 Lineage 与 BP03 authority 的初始身份／治理
输入如何在外部明确委任下建立、保持不可消费直至交接，并永久关闭首次安装
路径。不实现服务、不产生真实根或凭据，不在本片发行候选规范包。

架构输入是 [C1 完整 accepted r33](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)、
[独立接受预期](contract_foundation/R33_BLUEPRINT_ACCEPTANCE.md)，以及同包完整
15 成员／60 有效 ADR；重点核 member00 身份与 actor、member01 owner／原子边界、
member04 原供给与 A/B、member11 验收和 ADR-BP00-008-R4 §8、BP03-001-R5。
[CT210 核定](contract_foundation/LINEAGE_PRODUCER_INPUT_READINESS.md)是缺口导航，
不提供领域权限。外部官方资料只作机制比较，不成为架构来源或选型／版本准入。

主会话已核当前 topic、HEAD、三棵树与 PR；execution baseline 仅锁在任务上下文。
PR 原 head 自动代码／安全审查已结束，代码无 finding，安全计数未提供；不从
此结果推真实安全或来源通过。实际原输入仍缺，初始化尚未执行。

## Non-goals 与所有权

不修改已发行 Blueprint、接受记录、C1、CT209／CT210 实质、29 CSV、Contract、
tools、Application 或 AGENTS。无部署、秘密读取、密钥生成、服务启动、真实
初始化、真实身份选择或 PR 合并。拟身份／规范载荷／路径全部仅为待审建议，
不能因本片提交或推送被当作已发行；§8 要求的 owner 独立发行留在后继阶段。

主会话唯一 writer，直接负责架构判断、方案比较、提案与验证。两位未参与设计
和写入者从原目标／r33 列正常、边界、失败预期，再只读审精确 candidate Commit，
不递归。复用已确认的配置与可见性限制；不改变模型、权限或代理配置。

## 实际逐文件白名单

仅写以下五路径；ignored scratch 为 `plans/contract_foundation/.checks/ct211-20261102/`：

- `STATUS.md`
- `plans/README.md`
- `plans/CT211_INITIAL_INSTALLATION_BLUEPRINT_PROPOSAL.md`
- `plans/contract_foundation/INITIAL_INSTALLATION_BLUEPRINT_PROPOSAL.md`
- `plans/contract_foundation/CT211_REVIEW.md`

提案另列未来规范包／helper 的完整路径，但它们本片不激活、不写入。所有现有
tracked 资产除本片五路径外逐字保持；两个既有导航除本片新增前缀外逐字保持。

## 方案与有限交付

比较 Keycloak 的临时管理入口、SPIRE 的节点／workload attestation、OpenBao 的
初始化／解封机制及自定义全栈。优先复用成熟认证、保密存储与传输；只提平台
缺少的初始委任、owner 分工、阶段／当前性和不可重开约束，不复制通用安全机制。
正文包含拟身份／协议／成员／完整 writer 路径、可复建英文规范增量、完整拟 ADR
载荷生成规则、独立验收场景和当前未决实际输入。私有完整预览只供内容验证，
无 AcceptanceRecord，不发行或接受新身份。

## 验证、停止与 Rollback

检查实际五路径、编码／无软链、本地链接、`git diff --check` 与 candidate 的
`git show --check`。核 r33 完整接受消费；核私有预览的成员／ADR Digest、唯一
替换、其余有效载荷与排序保持；无 Git／旧包独立导出执行相同内容验证。
具名核 README／member11 的当前 ADR 引用，拒绝结构上自洽但引用仍旧的内容。
运行既有 helper 的相关正负内容自检；这不执行真实初始化、授权或 current 场景。
独立双审须核外部委任非自证、actor 非增支、适用性不豁免、跨 owner 非联合
事务、partial work 不可消费、恢复／重放不重开及阶段分离。必要 finding 清零后
冻结实质，最终状态组合再审，提交推送并核实际远端／upstream／HEAD／PR head。

若发现需扩大 authority、引入新 Kernel 类型／公共协议、修改已接受输入、不能
自包含描述初始权限、或必要审查未闭，即停受影响部分，先更新计划。首次交付后
最多两轮集中返修；超限保留现场。原始根或真实部署输入未提供会阻止实施，
不阻止明确标为非权威的设计提案。回滚用新的显式提交／独立切片，不重写共享
历史、不清理用户工作。PR 始终人工合并。

## 偏差、剩余风险与后继

当前无新增偏差。拟流程不能无中生有证明外部委任者；真实安装仍须独立选择
并保护该原输入。具体机制版本／许可证／供应链／退出、安全和运行验证留给
后继准入。本片不发行、不正式接受、不改 C1、不关闭 C2/U2/C3–C7 或 Gate／
Application。先审完整提案，后继才可由 owner 单独决定是否发行精确候选。

## 当前核验与审查结论

已完成成熟机制比较、五路径／832 本地链接／编码／Git／原导航正文和其余
2,481 tracked 文件保持检查。完整私有预览及独立 16 文件无 Git／旧包导出
通过成员／ADR Digest、唯一 R5→R6、其余 59 载荷／排序保持及 helper 内容
正负自检；两树均拒绝缺接受记录，当前 r33 在当前／单独导出接受消费通过。
两树各两个旧当前引用文本反例被拒绝；这些是提案一致性验证，N1–N3／F1–F14
及真实认证／初始化／治理／恢复未执行。未重跑无关组件或原生服务测试。

两路初审的引用／方向 finding 经一轮集中返修关闭，精确实质复审 P1/P2/P3
及 blocker/major/minor 均为 0/0/0。唯一实质提案保持已审字节，仅收尾其余
四份状态／导航；最终组合复核及实际远端一致分别核对。accepted 仅指有限
Repository 提案交付，拟身份／21 路径未发行或激活，PR 人工合并。

## R34 candidate issuance plan

### 状态、Scope 与适用输入

CT212：`accepted / r34-candidate-issued`。在完整 accepted r33、
ADR-BP00-008-R4 §8 和已获两路零问题复核的
[精确安装提案](contract_foundation/INITIAL_INSTALLATION_BLUEPRINT_PROPOSAL.md)
之下，owner 已对另行发行 r34／ADR-BP03-001-R6、沿用既有协议并激活完整
21 writer 路径的明确请求答复确认。本次是该精确范围的发行决定，不是
委托 writer 选择、重编号或扩展候选；也不是安装域的外部 commissioning 授权。

主会话写入前核当前 topic／HEAD／三棵树、原提案／预览字节及 PR 当前 head。
原自动审查均完成，代码无 finding，安全计数未提供。execution baseline
只锁在执行上下文。写入前核定实际 r34 路径不存在，未覆盖已有文件；实际
原材料／初始化仍未就绪。

本计划拥有独立状态、范围、验证和停止条件，并在计划索引单独列项；复用
已审白名单内的计划文件容纳本节，避免新增未获 §8 激活的 writer 路径。
此物理复用不合并原提案与当前发行的阶段或 authority。

### 交付、Non-goals 与所有权

仅把已审 15 canonical members 和唯一 helper 逐字落成完整 standalone r34。
使用提案选定 metadata／package／ADR／acceptance canonicalization；唯一
R5→R6 原位替换，其余 59 有效 ADR 载荷／Digest／相对顺序保持。预期包 Digest
为 `sha256:8f5fdb3099f2f55b912b142bf433e78eacdd1dad438e22350c1bea040c11308b`，
R6 为 `sha256:3f6b811b9868acd75b97e11e50d8a7197c78012da2157ecaba5eecac0c779f93`。
摘要只绑定候选内容，不提供接受或领域信任。

不创建 AcceptanceRecord／新协议／新 actor／新路径，不改变已发行原包、C1、
CT209／CT210 实质、29 CSV、Contract、tools、Application 或 AGENTS。不操作
服务、凭据、真实身份、部署或初始化；PR 人工合并。成熟机制比较沿用已审
提案，本片没有新选型或依赖引入。新的正式接受及 C1 改选各自另行验收。

主会话唯一 writer，负责发行对应、实际文件和最终验收；两位未参与设计／
写入者按原目标／r33／已审提案核精确 candidate Commit。不递归、不改代理／
模型／权限，沿用已确认可见性限制。同一产物无并发 writer。

### 精确路径与验证

逐文件白名单恰为提案 `Complete future writer paths` 中的全部 21 路径，
本节不增删。16 个包内文件使用该处列出的确切路径；其余五个已审路径仅
维护当前计划／索引／状态／提案发行提示／审查结论。提案原正文逐字保留，
只可新增当前发行提示；不得用提示改原身份／协议／成员／规范增量。
ignored scratch 限 `plans/contract_foundation/.checks/ct212-20261102/`。

检查 21 实际路径、逐字等同已审预览、英文规范载荷、编码／软链／本地链接、
`git diff --check`／`git show --check`，核所有其它 tracked 输入保持。实际包与
独立仅 16 文件、无 Git／旧包导出均按独立预期复算 15 成员／60 ADR Digest，
运行既有 helper 内容正负自检；两树拒绝缺接受记录的 accepted 消费。具名核
README／member11 当前 R6 引用，定向旧引用反例与原 owner／actor／maturity
边界只作内容检查；真实 N/F case 不执行、不改标。原 r33 接受／旧组件证据
按未变输入复用，不因发行重跑无关服务或全量测试。

必要 finding 关闭后提交；最终组合精确独立双审后推送，核 HEAD／upstream／
实际远端／PR head 一致及自有命令／传输结束。Git 仅作交付管理，不是内容输入。

### 停止、Rollback、偏差与剩余风险

已发行 r34 身份、协议、成员、规范字节和路径不可由 writer 修补或重绑定。
任一复制／Digest／身份／路径不符、已审输入漂移或必要 finding 未闭即停止
受影响写入，保留 diff；需要规范更改须另起新提案／审查／owner 发行，不在
已发行身份上集中返修。五份非规范状态／导航可作不改变事实的定向修正，
首次交付后仍最多两轮集中返修，超限保留现场等待决定。

Rollback 通过新的明确提交／切片或独立选择已接受输入，不改共享历史或已
发行原包，不清理用户工作。当前无新增偏差。候选发行与正式接受、C1 设计
选入、Contract 编码、真实外部委任／原材料、跨边界服务和初始化运行分别
独立；本片不关闭 C2/U2/C3–C7、Contract Gate 或 Application 成熟度缺口。

### 当前发行核验

实际 16 文件逐字等同已审预览，包／R6 Digest 等于前述独立预期。实际包及
独立仅 16 文件无 Git／旧包导出均通过 helper 内容正负自检、缺接受记录
拒绝、当前引用正例及每树两个旧引用文本反例。r33 完整有效表精确为本地
inherited；唯一 R5→R6，其余 59 载荷／Digest／相对顺序保持。21 路径／853
本地链接／编码／Git 及其余 2,481 tracked 文件保持检查通过，原提案正文
逐字保留。发行后两路独立精确双审 P1/P2/P3 与 blocker/major/minor 均为
0/0/0，实际包审查与此前提案审查分别完成；无集中返修或新增偏差。
本次未重跑未变 r33／旧组件套件，真实认证／治理／初始化／N/F 未执行。

accepted 仅指有限 Repository 候选发行交付，当前架构接受与 C1 仍为 r33。
16 个已发行文件及原提案正文保持，最终仅收尾四份状态／计划／审查导航，
最终组合再作精确独立复核；提交／实际远端一致与 PR head 另核。正式接受、
C1 改选、真实外部委任供给及运行验收保持独立，PR 人工合并。
