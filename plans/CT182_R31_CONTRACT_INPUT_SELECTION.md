# CT182 完整 r31 的 C1 输入选择与义务差异

## 状态、授权与所有权

`accepted / r31-contract-input-selected`。所有者在 CT181 正式接受交付及“下一项
核定完整 r31 的 C1 输入与义务差异”建议后同意继续。沿用提交、推送和独立双审
授权；最新个人协作规则要求人工最终合并，本片不触发合并或自动合并。
主会话唯一 writer；两名未参与写入的 reviewer 只读、不再委派，沿用已确认角色
配置和实际运行型号 metadata 不可见的观测限制，不修改模型、权限或 AGENTS。

已核当前分支、HEAD、三棵树、STATUS、计划索引及输入；execution baseline 只锁在
可见任务上下文。CT181 PR 尚未合并，采用其已审接受基线建立独立分支和依赖 PR，
保留父分支，不改另一 checkout；Git 集成状态不决定架构接受 authority。

## 适用输入、剩余缺口与范围

直接权威输入是 STATUS 显式选择的完整 accepted r31：15 canonical members、完整
有序60 effective ADR、独立接受记录及预先固定的包外信任。重点为 member01/04/
06/11、BP03-001-R3、BP03R2-001-R2 和 BP00-003-R2/008-R4。完整 r30 只用于已知
旧 C1 比较与旧机器消费核验，不是 r31 的 base 或 fallback。CT181 审查/测试只在
未改17文件范围复用；项目文档不能反向提供 Blueprint 或接受 authority。

当前 C1 三页仍选 r30；原20份 r29 CSV、独立3份 r30 Grant 追溯、Environment r29
及 Grant r30 等机器锁均未迁移。实际 Grant 读取入口仍只验证 caller 提供的字节/
reported 知识，没有真实来源服务、独立治理供给或合法当前读取证明。r31 解决了
有限 OAD 来源的架构决策，不能靠新表、改锁或旧通过将这些缺口变为已完成。

本片显式重开 C1，选择同包完整15成员/60ADR和精确外部预期，原位接入两项替换、
保持其余58项载荷/身份/Digest/相对顺序。A01–A08、B00–B20、六 Tier、四类 Kernel
准入、零 public target、未来正式应用面支持政策及110素材55/46/7/2取舍保持。
仅在已有 B01/B03/B13 及消费路由明确独立信任/read policy、原 owner、A 的封闭
控制源验证和 B 的自身完整 Handling/own-current；不发明新事实 owner、消息字段、
mutable head、Approval-use 原子 key、PKI/算法或运行服务。

新增自包含 r31 输入差异页：逐项比较15成员、完整两项 ADR 替换及所有语义 hunk，
明确源节、原 owner、consumer、独立依赖、19项新来源读取验收要求与旧12项 Grant
case仍未执行。C2须另做逐叶 source→predicate→consumer→case 闭包，不能将本页
管理行或58项未改当全源覆盖。保留 r29/r30 原锚点，明确 r30差异未完成部分继续
适用；后继先独立做 r31 有限原子来源/义务追溯，再按输入实现证明载体/真实接入。

Non-goals：不写任何 Blueprint/record/helper、spec/contract、tools 或 CSV；不补兼容
wrapper、不发行新 Contract/Schema/服务、不关闭真实信任/Handling/current/消费排序、
Approval-use/Memory/Provider、C2/U2/C3–C7、平台 Gate 或 Application 义务。
复用冻结 standalone helper、标准库比较/摘要与既有文档表格，优于全局改旧路径/
重标旧通过或另建控制协议；当前无需新依赖、签名系统或 ProjectControl Gate。

## 路径白名单与验证

13条 writer 路径：STATUS.md、README.md、plans/README.md、本计划；
plans/contract_foundation/ 下 CT182_REVIEW.md、R31_INPUT_DELTA.md、
CONTRACT_DECLARATION.md、BLUEPRINT_INPUT_SCOPE.md、CANDIDATE_DISPOSITION.md、
ATOMIC_TRACE.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md、OAD_SOURCE_AUTHORITY_GAPS.md。
不改 R30_INPUT_DELTA、GRANT_DELTA_TRACE、旧计划/审查或其它资产。scratch 只在本目录
忽略的 `.checks/ct182-20261029/`，保留旧证据。STATUS 只更新当前入口/C1及后继状态，
原CT181“当时C1仍r30”须限定时点；r31架构选择和五项接受绑定不变。

检查精确路径、UTF8/LF/无symlink、本地链接/锚点及 Git diff/show --check。C1的
15有序成员/60有序有效ADR与原包逐项一致，外部预期与 STATUS/CT181 预先固定输入
一致；110素材身份/类别/主目标与基线相同，A8/B21及未来支持政策不裁剪。直接
比较明确两包，编号成员只在01/04/06/11有语义差异，其他仅身份或相同字节；58
ADR载荷不变、两项精确原位替换，README/helper/record差异不当作运行实现。
新差异页覆盖所有语义 hunk 和 member11 的19项要求，不把摘要当已执行 case。

当前及只含 r31 17文件的无Git/旧包导出，使用 C1 明选的外部预期实际 accepted
消费；文档选择的缺/重/乱序/旧ADR混入、错预期、素材漏/改类/改目标反例须被检查
拒绝，这些是选择一致性验证，不是来源服务测试。旧 r30 当前/独立导出和 admitted
工具前后核；104项旧保护输入（原107减本次3页）、r31 17文件、56受测机器文件、
23 CSV及全部 Blueprint/Contract/tools 不变。CT181各42接受反例与 CT180各89候选
断言只按未变包范围复用；原377+377/246不重跑，不宣称新623全量或真实服务通过。

独立双审精确实质 Commit 的权威/架构与语义/差异/依赖，必要 finding 关闭后冻结
四份实质页（C1三页与新差异），只九份状态/导航/规划页收口，再精确复核最终
组合。提交推送独立分支，PR以仍待人工合并的CT181分支为base；核实际远端、
HEAD/tracking/FETCH_HEAD一致、0/0/干净并关闭自有命令/传输。若父PR由人工合并，
先核实际树/内容和保护输入，再调整可审查base；不通过其它方式代合并。

## 停止、Rollback、偏差与剩余风险

新含义无 accepted 来源、源/owner/依赖冲突、遗漏语义 hunk、递归 A/B 前置、
把B披露当业务授权、误重标旧CSV/机器证据、包/工具/信任漂移、必要finding未闭或
越界即停受影响动作；Scope/输入/验证实变先改计划。初次交付后默认最多两轮
集中返修，不靠换 reviewer 清零。Rollback 以新明确提交/独立切片和合法旧输入
选择进行，不重写共享历史或回滚用户工作。

本片只选择 C1 设计输入并分派义务。真实独立治理、身份/源认证、完整分类与原
谓词、合法读取、own-cut完整性、各源current及实际披露/效果排序仍开放；旧C2
全域及r30重定位/原owner退出未完成，C3–C7和Application不得据此提升成熟度。

## 实质候选的验证

完整15/60有序选择、独立外部预期、110身份/类别/主目标及55/46/7/2、A8/B21与
未来支持政策检查通过；19项文档选择反例拒绝。它们不是member11的19项真实
来源case，后者及两ADR全部fixture仍未执行真实服务。按C1选值实际运行r31当前/
只新17文件无Gitaccepted均通过；r31/r30当前/独立导出及admitted工具前后通过。
两包完整比较证实4编号成员语义增量、2原位替换/58项不变；差异页全选15成员，
分别分派语义与未证依赖。104旧输入、r31 17文件、56机器、23 CSV及所有Blueprint/
Contract/tools保持。13路径/本地链接/编码/Git另核，旧业务证据只按未变范围复用。

验证脚本首次在host旧Python上调用不支持的zip(strict)，改用准入3.13原脚本；
后修本地Markdown表头计数，19项原要求不变，诊断保留。未改项目/包/运行模型来
适配脚本，未降低拒绝断言。

两路独立精确实质审查各P1/P2/P3与blocker/major/minor均0/0/0，无必要finding。
主会话复核完整当前源、实际调用/未证边界、全部13路径及测试断言，四份C1/差异
实质页保持冻结；只九状态/导航/规划页收口，最终精确复核与实际Git同步分别核对。
本片只接受C1设计选择和差异分派，后继有限原子来源/C3真实接入另片；PR保留父
依赖，最终人工合并，不触发合并或改另一checkout。
