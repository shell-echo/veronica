# CT141 Contract 声明与精确输入选择（C1）

## 状态、授权与所有权

`accepted / declaration-selected`。主会话独占写入并负责取舍、源归属、架构判断、
整合与验收。两名未参与写入者只读取证、独立审查精确候选及最终提交，不再委派。
沿用所有者继续推进、分阶段提交及当前分支推送授权。执行 baseline 在任务上下文临时
锁定；原检查现场保留。写入前已核对 branch/HEAD、三棵树及无相关遗留执行进程。

## 适用输入与选择问题

根 AGENTS、STATUS、plans 索引、CT140 收口板／候选盘点、CT56 assembly、各候选当前
README／实际 loader／pins／catalog 适用。唯一新架构输入是完整 accepted
veronica-blueprint-kernel-v1-revision-0029，15规范成员／60有效ADR；精确信任元组
见本片 BLUEPRINT_INPUT_SCOPE。旧候选 r26/r27/r28 的实际锁与结果保持原范围。

C1须固定首个 Contract 的声明边界、owner、consumer、Tier、全部源归属和110资产
处置。r29 member09 已明确零公开扩展 target；不以首个演示自行裁剪 Kernel。
候选目录按旧局部组合累积，直接全收会重复入口、固化私有模型、掩盖跨版本缺口。
采用现有候选作为有条件改编素材、归并重复组合、保留验证参考；无需依赖、服务、
自制平台框架或新的通用机制。C4才实施唯一当前实现与迁移，C5才确定发行字节。

## Scope

1. 建立 CONTRACT_DECLARATION：完整强制范围、唯一领域写入／消费边界、按消费者分开
   的Tier与兼容承诺、零public-target依据、失败／当前性和版本归并约束。包含面向
   任一精确登记ClientApplication的参数化应用协议及逐consumer绑定／支持窗口，
   不能只用内部子合同充作最终Application-facing输入。
2. 建立 CANDIDATE_DISPOSITION：110目录各恰好一个选用改编、归并、验证参考或排除
   决定，给出目标、理由、实际旧输入入口及后继处置；不把素材直接列为发行成员。
3. 建立 BLUEPRINT_INPUT_SCOPE：完整15成员及60ADR逐项路由，固定精确accepted输入；
   留出C2原子分解，保留C3规范边、C4实现迁移和C5内容闭包的未完成状态。
4. 更新唯一收口板、当前导航与状态，下一优先转为C2；U1声明选择与后续实现／内容
   闭包分别记录。形成独立双审及验证记录，提交推送并实核远端。

## Non-goals

不修改 Blueprint／Contract／Application／tools 源码、现有不可变接受包和锁；不发行
ContractRevision／Manifest、稳定API版本、Gate或批准；不执行组件Conformance，不构造
全量内容Manifest，不启动Application或Q0优化，不新增公共target，不维护旧私有格式
兼容分支，不宣布原子义务已穷尽、既有代码r29等价或平台成熟度提升。

## 写入白名单

- STATUS.md、plans/README.md、本计划。
- plans/contract_foundation/CONTRACT_CLOSEOUT.md。
- plans/contract_foundation/CANDIDATE_SCOPE_MAP.md。
- plans/contract_foundation/CT56_COMPOSITION_GAPS.md。
- plans/contract_foundation/CONTRACT_DECLARATION.md。
- plans/contract_foundation/CANDIDATE_DISPOSITION.md。
- plans/contract_foundation/BLUEPRINT_INPUT_SCOPE.md。
- plans/contract_foundation/CT141_REVIEW.md。

暂存／检查仅在 plans/contract_foundation/.checks/ct141-20261025/。审查者零写入。

## 验证与接受

实际路径／symlink、UTF-8/LF、全部本地链接、git diff/show --check；110目录唯一处置、
目标引用、15成员／60ADR逐项完整及有效来源核对；检查既有显式字节锁及静态输入路径，
区分直接包校验、委托包校验与引用旧字节，不把静态扫描当运行证明。admitted Python
校验当前与独立无Git完整r29接受包、工具元数据；无新依赖或组件行为修改，不重跑原
约53分钟组件套件。独立双审精确candidate，必要finding关闭；最终状态更新保持三份
实质声明字节，再审精确最终提交。非强推送后核对HEAD／tracking／FETCH_HEAD／真实
远端及ahead/behind，检查工作区并关闭自有传输。

## 停止、Rollback、偏差与剩余风险

输入／baseline漂移、越界写入、缺源／候选、Tier无consumer承诺依据、重复writer、
依赖环、无依据豁免强制义务、重标旧通过为r29、必要finding未关闭时停止受影响写入；
先修订计划，意义缺口返回Blueprint owner。回滚用新显式提交，不重写共享历史。
C2全域原子追溯、C3规范输入、C4迁移、C5内容闭包、C6完整Conformance、C7实际Gate
及真实Application仍开放。调查时发现仅内部声明不足以满足KernelBaseline的Application-facing依赖；已在
写入最终声明前收紧Scope，纳入应用规范映射与兼容承诺。不改变accepted架构；交付
结果与审查见CT141_REVIEW。


本片已完成10路径文档／来源／唯一110处置与15成员／60ADR检查，3,824条既有字面锁
匹配，当前／独立无Gitr29精确接受消费及工具元数据检查均退出0。两轮集中修正关闭
writer归属问题；修正精确候选独立权威与语义双审均接受，各P1/P2/P3=0/0/0，零写入／
网络／组件套件／子委派，全部自有命令结束。主会话核对全部组合与原始证据。最终
状态收口保持三份声明选择原字节，最终精确复核与实际Git交付分别核对；仅接受C1
设计，C2–C7仍未通过。Memory细粒度authority须在C2据源定位，不足即阻塞该行返BP01。
