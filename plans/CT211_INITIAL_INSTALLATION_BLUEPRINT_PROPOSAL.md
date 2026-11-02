# CT211 首次安装身份与治理根引导提案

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
