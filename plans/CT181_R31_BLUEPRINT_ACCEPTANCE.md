# CT181 r31 Blueprint 正式接受

## 状态、授权与输入

`accepted / r31-blueprint-accepted-baseline`。所有者在 CT180 交付后，同意继续“核对 r31
正式接受条件、建立独立接受切片”。本片按该委托完成原稿与包外预期固定、独立
双审、单独发行接受记录、实际验证与 Git 交付；不把上一片的 review/合并视为接受。
主会话唯一 writer，两名未参与修改的 reviewer 只读、不再委派。沿用已确认角色
配置及实际型号 metadata 不可见限制，不修改模型/权限/AGENTS。

写入前已核 main、HEAD、三棵树与当前状态/计划，execution baseline 临时锁于
任务上下文。直接权威输入为完整 r31 十五 canonical members、六十有效 ADR，
特别是 member00/01/04/06/11、BP00-003-R2、BP00-008-R4 与 README 接受边界。
[CT180](CT180_OAD_SOURCE_BLUEPRINT_CANDIDATE.md)及其审查只证明候选与发行前置已闭，
不能提供接受 authority。现有 C1/Contract 的 r30 及更早输入只用于识别保留范围。

## Scope、顺序与非目标

保持 r31 十六文件（十五规范加唯一 helper）逐字节不变，不重新发行 r31/两个 ADR
或改绑已审24条候选路径。BP00-008-R4 第8项发行前置已经由 CT179/CT180 的独立
审查和 owner 另行确认满足；本片只履行第9项及 README 明许的独立 lifecycle 动作。

先从明确选择的候选形成67行接受原稿，按现有 acceptance-v1/c14n-v1 绑定精确
revision/Blueprint Digest 和完整有序60项 ADR。主会话在 owner 委托内一次性固定
新 record identity；不借用旧记录、旧 tuple 或 BP03 来源信任。接受 authority 是
本次 Repository owner 委托角色 `veronica-repository-owner`。在实际记录发行前，
先将独立包外预期固定在 STATUS 的待发行区并提交精确原稿/tuple 双审。STATUS
只是委托预期的载体；review、文件、Git 和自述 Digest 本身不产生信任。

双审零必要 finding 后，主会话依本次委托单独发行与已审原稿完全相同的非规范
`ACCEPTANCE_RECORD`；该动作与此前身份发行、候选检查及包外预期固定分开记录。
消费者显式提供外部预期 authority/id/record Digest，不从待信任记录读取或自选
预期。记录不进入 Blueprint Digest；不声称密码学签名、独立签发者认证或真实
OAD 来源/current 证明。实际发行后的记录不可改绑，失败则保留并停止。

正式接受后，STATUS/README 选择 r31 供后继架构工作显式消费，r30 及更早接受仍
有效。C1 三页、二十 CSV、全部 Contract/tool 字节及锁保持原输入；独立 C1 输入
核定、义务差异和后继实现另片完成，不自动升级或重标旧通过。真实 source/read/
Handling/current/消费排序、C2/U2/C3 及 Application/Gate 义务保持开放。

比较既有严格接受记录与新增签名/registry 机制：当前有限 Repository 委托接受
可复用已选标准库及冻结 helper，无新协议/依赖需求，不引入后者。Non-goals：
不改规范/ADR/helper，不增密钥/服务/Schema/数据库，不迁移 C1 或机器接口，不关闭
真实源证明、审批 use/物理 fence、Conformance/平台 Gate/Application/生产成熟度。

## 路径、验证与审查

九条 tracked writer 路径仅为 STATUS.md、README.md、plans/README.md、本计划、
plans/contract_foundation/CT181_REVIEW.md、plans/contract_foundation/SOURCE_INPUTS.md、
plans/contract_foundation/CONTRACT_CLOSEOUT.md、plans/contract_foundation/OAD_SOURCE_AUTHORITY_GAPS.md，
以及 spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/ACCEPTANCE_RECORD。
临时原稿/fixtures/证据只在忽略的 `.checks/ct181-20261028/`（位于 contract_foundation）。
不写 docs 索引、旧计划、旧记录、r31 原十六文件或其它领域资产。

验证 exact paths、链接/锚点、UTF8/LF/无symlink、diff/show --check；独立重算67行
record Digest、Blueprint Digest 与完整 ADR 序列，核包外预期与原稿固定。当前和
仅含 r31 十七文件、无 Git/旧包导出均实际 require-accepted 通过；候选模式见到
记录须拒绝。缺失/不完整/错误外部 tuple、错 authority/id/record Digest、缺记录、
错 revision/包 Digest/decision、ADR 缺/重/额外/错 Digest/重排/旧新混用、record
篡改/旧记录套新包、symlink/编码/LF 等反例必须拒绝；结构攻击重算 record Digest
并供相应临时预期，避免仅命中外层 checksum。fixtures 不改实际包/固定预期。

保留旧107输入并另核 r31 原16文件、56机器受测文件及所有 Contract/tools 无 diff；
旧 r30 当前/独立导出接受和 admitted 工具前后保持。CT180 的各89断言只在未变
16文件候选投影范围复用，不把当时缺记录拒绝当成新17文件接受状态的验证；不
重跑未受影响377+377/246组件或623业务全量，不把规范矩阵当真实服务测试。

先审精确未发行原稿/包外预期及授权边界；两路均 P1/P2/P3 与 blocker/major/minor
0/0/0 后才发行实际记录。完整接受包及实际验证冻结后，只八份状态/导航页收口，
再审精确最终组合。按既有明确 Git 授权提交推送并建立可审查 PR，核本分支与实际
远端一致/0/0/干净，并关闭自有命令/传输。最新个人协作规则要求最终合并由人工
亲自执行；本片不触发合并或改动另一 checkout。Git 操作不替代 Blueprint 接受，
也不绕过保护/审查；main 待人工合并的事实与分支已交付状态分别报告。

## 停止、Rollback 与剩余风险

输入/Scope/验证实变先停并更新计划；必要 finding、未授权/不匹配 trust、原稿或
规范漂移、接受条件不足、越界或隐式 C1 迁移即停受影响动作。未发行原稿默认至多
两轮集中返修，普通调试不隐藏失败；已发行 record/候选的不可变规则优先，不能用
返修额度改绑实际记录或规范。Rollback 是另行授权显式选择并验证旧不可变包，
以新提交记录，不删除旧接受或重写共享历史。

本片仅接受架构内容；独立来源服务、信任治理实际供给、完整原谓词及行动边界的
运行证明仍未交付。正式接受与后继 C1 核定、Contract 编码、真实服务分别报告，
不因这一接受动作自动宣称整项目完成。

## 交付与剩余义务

原稿/独立包外预期先固定，两路D0审查各P1/P2/P3与blocker/major/minor均0/0/0，
主会话随后依委托单独发行完全相同的67行记录。当前及仅新包17文件无Git实际
accepted消费各1正例通过，并各在对应临时fixtures验证42项拒绝；包/60ADR/record
独立重算一致。旧r30当前/独立导出和admitted工具前后通过，原16文件/107保护
输入/56机器字节保持，全部Contract/tools无diff。九路径/链接/编码及Git检查另核。
本地harness两处字段名/诊断措辞错误已按原源字段/实际拒绝文本修正，保留诊断；
未修补实际record、冻结规范、helper或弱化拒绝要求；不把规范矩阵等同真实服务。

发行后两路精确审查均P1/P2/P3与blocker/major/minor为0/0/0，无必要finding。
17文件接受包保持冻结，只八状态/导航页收口；最终精确复核与实际分支同步分别
核对。本片Repository接受交付不自动合入main，PR待人工最终合并。C1仍r30，
完整r31输入核定是后继有限切片；真实服务、C2/U2/C3和Application保持开放。
