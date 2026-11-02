# CT208 完整 r33 的 C1 输入核定与义务差异

## 状态、前置与授权

`in_progress / r33-c1-input-audit`。owner明确要求先核PR当前head自动
审查，再核r33相对r31义务差异、建立独立切片，完成C1改选/验证/独立双审/
提交推送，PR人工合并。写入前已核分支、HEAD、三棵树及当前状态；临时execution
baseline仅在任务上下文。原可见自动审查只覆盖旧head，已通过draft→Ready
重新触发当前head代码/安全审查。两项现已结束：代码明确无finding，安全计数
未提供，可见评论/评审未报告问题；空值不解释为零或完整安全证明。前置满足，
开始有限C1改选。STATUS底部旧“当前架构/信任输入”表仍为r31，需在本片同步
到已接受r33及预先固定tuple，保持旧接受记录不变。

## 输入、范围与方案

唯一新架构输入是[完整accepted r33](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/README.md)：
15个canonical成员、完整60项有效ADR、67行独立接受记录；包外预期直接取
[已固定接受说明](contract_foundation/R33_BLUEPRINT_ACCEPTANCE.md)，不是从记录自选。
特别核member01/04/11、完整BP03-001-R5与BP00-003-R2/007-R2/008-R4。
原[完整r31](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/README.md)
仅作旧C1/义务比较和未变范围证据复用，不是新包base/fallback；未接受r32/R4
不进入新输入。根AGENTS适用，Blueprint/Contract/code全部只读。

实质核定：r31有效60项到r33有效60项，唯一明确R3→R5替换，其余59身份/
Digest/payload/相对次序不变。编号成员仅01/04/11有语义或现行引用增量，其他
仅revision引用变化或字节相同；README/helper/接受记录差异单列为身份/验证/
生命周期变化，不能当作来源服务实现。

C1三页改选完整r33及精确外部预期，保持A01–A08、B00–B20、六Tier、四类
Kernel准入、零public target、支持政策，以及110素材55/46/7/2和每项唯一主目标。
新差异页列15成员、完整ADR替换和所有语义hunk，分派既有原owner/consumer/
依赖、18个新架构场景及未证状态。B01/B03/B13等只落实各自原事实职责，
transport/deployment保持私有供给/存储角色；不增加聚合writer、actor分支、Root
类型或通用genesis权限，不把既有独立根存在当已证明。旧A/B、Grant、Handling/
原披露和实际动作重验义务全部保留。

复用冻结standalone/接受helper、标准库摘要/差异及既有C1文档表格；全局替换
源路径/旧行号、改锁重标旧结果或另建registry/签名机制均不能完成本片语义
核定，故不采用。不新增依赖/服务/工具选型，外部项目只是参考，不作权威输入。

## Non-goals 与所有权

不写Blueprint/record/helper、spec/contract、tools或任何CSV，不迁移真实机器消费，
不关闭C2/U2/C3–C7、真实身份/原根/治理/current/合法读取、Approval-use原子性、
Gate或Application。C1选入不是Contract发行/Conformance或运行权限。

主会话唯一writer，直接负责核心比较、C1改选、整合与验收；两位未参与本片
设计/写入的reviewer先按原需求和完整accepted输入列正常/边界/失败预期，再
只读审精确Commit，不递归。沿用已确认的可用角色/观测限制，不修改模型/
权限/AGENTS。只使用本仓库当前checkout，继续现有topic/PR，不触发合并。

## 逐文件白名单

只写以下14条tracked路径。先冻结四条实质C1/差异资产并双审，收尾仅更新其余
非规范状态/路由；实质变化必须重新验证和审查。scratch仅
`plans/contract_foundation/.checks/ct208-20261102/`。

- `STATUS.md`
- `README.md`
- `plans/README.md`
- `plans/CT208_R33_CONTRACT_INPUT_SELECTION.md`
- `plans/contract_foundation/CT208_REVIEW.md`
- `plans/contract_foundation/R33_INPUT_DELTA.md`
- `plans/contract_foundation/CONTRACT_DECLARATION.md`
- `plans/contract_foundation/BLUEPRINT_INPUT_SCOPE.md`
- `plans/contract_foundation/CANDIDATE_DISPOSITION.md`
- `plans/contract_foundation/ATOMIC_TRACE.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `plans/contract_foundation/OAD_SOURCE_AUTHORITY_GAPS.md`
- `plans/contract_foundation/ROOT_SOURCE_PREREQUISITES.md`

旧R31_INPUT_DELTA、原26份CSV（r29二十/r30三/r31三）、OAD_SOURCE_READ_TRACE及
旧接受/发行说明保持原锚点，不统一offset或伪装为r33追溯。

## 验证与验收

核14路径、UTF-8/LF/无symlink/本地链接和git diff/show --check。完整核C1的15
有序成员和60有序有效ADR与原包逐项相等，五项外部输入等同预先固定接受
预期；110素材身份/类别/主目标与基线相同，A8/B21/原支持及成熟度规则保持。
独立重算/比对r31→r33完整成员与ADR载荷，差异页覆盖全部实质hunk及18场景；
source/owner/consumer与阶段可反查，表行不是唯一义务数或已执行用例。

按C1选值实际运行r33当前/仅新17文件无Git和旧包导出的accepted消费；错tuple/
成员缺重排/旧R3或R4混入/ADR摘要错/素材漏改类改目标等文档选择攻击须拒绝。
这些是输入选择一致性检查，不执行领域场景。保持r31/r32/r33全包、独立接受
预期、26CSV和所有Contract/tools文件及原受测字节。CT207各1正43拒绝、原76+4/
52+52只按未变范围复用，不重跑无关业务/native，不提升旧r31追溯为r33全覆盖。

必要finding关闭后记录偏差/剩余风险并提交推送，核本地HEAD/upstream/实际远端
同名分支/PR head一致、0/0和clean，关闭自有命令/传输，人工亲自合并。

## 停止、Rollback 与剩余计划

PR当前head审查未结束/有适用必要finding、accepted输入/独立trust漂移、新
语义无源/原owner冲突、遗漏hunk/场景、误迁机器或重标旧通过、必要review未闭
或越界即停止受影响动作。输入/Scope/验证实变先更新计划。初次交付后最多
两轮集中返修，不靠换reviewer清零。Rollback以新明确提交/独立切片和合法旧
输入选择处理，不重写共享历史、不覆盖用户工作。

后继先就r33新producer/首次trust义务建立有限原子source→owner→predicate→
consumer→case追溯，保留r31有限OAD原子追溯及旧r29/r30未决范围；不据59条
未变或18表行宣布完整C2退出。真实原输入/合法认证/current供给可核后，再选
单来源有限实现；零根genesis仍在本profile外，不能用项目授权补领域权限。

## 实质候选验证

首轮独立双审各有同一项P2：现行C1路由仍含裸BP03-001-R3及当前所选r31，
并遗留“两项替换”旧表述。进入第一轮集中返修：仅定向改现行声明/强制专项、
素材理由及收口板当前依赖/后继为r33/R5，保留旧机器锁、CT183和原r31来源锚点。
补验证现行完整/裸ADR引用必须属于r33有效集，并以实际路由文本回退R3/R4作
拒绝检查；另外实际补跑旧r31当前/无Git导出accepted消费，关闭验证句的覆盖疑问。
仍限原14路径，不改架构、原义务、输入包或机器文件，修后再审精确提交。

第一轮复审一审0/0/0，另一审仍保同组P2：旧追溯页有两句当前C1选择为r31。
第二轮集中返修只改这两句当前导航为r33，原26CSV/CT183及原r29源锚点不改；
四份实质C1/差异页不再写入。复验当前导航、完整差异/链接/保护范围，再精确双审。

完整15/60有序选择、独立接受预期、110素材身份/类别/主目标及55/46/7/2、A8/
B21和原支持政策检查通过，28个文档选择反例拒绝；另2个实际输入破坏反例
（改ADR声明摘要、缺接受记录）按C1选值消费时拒绝。当前包/仅17文件无Git
导出按C1五项选值actual accepted均通过。完整比较确认编号01/04/11增量，
一处R3→R5替换/59项身份摘要载荷顺序保持，18个F6原场景逐行分派且全部
not_executed；这些管理行不作唯一义务总数或领域测试执行。

14路径/1,466本地链接/编码及Git检查通过；106保护输入、1,159项tracked
Blueprint/Contract/tools文件、26CSV和12受测字节保持。导航生成一次因原段落
标题不匹配中断，按原文边界更正后完成；未写冻结包/锁/CSV或弱化断言。
第一轮定向返修后，新增8项正文裸/完整ADR回退R3/R4均拒绝；旧r31当前及
仅17文件无Git导出按旧C1独立预期accepted消费各通过，只作旧输入比较，不成为
新C1 fallback。实质候选复审待完成；原接受/结构/业务证据只按未变范围复用。
