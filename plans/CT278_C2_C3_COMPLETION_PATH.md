# CT278 C2/C3持续目标与当前缺口恢复路径

## Scope、输入、状态与所有权

accepted / c2-c3-current-gap-reconciliation。用户要求持续目标完成C2/C3，
沿用当前会话提交、发布及PR处理授权。主会话唯一writer；从未漂移的main
开始，execution baseline仅锁当前任务上下文，精确candidate交独立双审。

输入为[完整C1范围](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)、
[r34独立接受预期](contract_foundation/R34_BLUEPRINT_ACCEPTANCE.md)、
[既有退出条件](contract_foundation/CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)、
[原追溯](contract_foundation/ATOMIC_TRACE.md)及[来源责任](contract_foundation/SOURCE_INPUTS.md)。
完整accepted r34的15规范成员/60有效ADR是当前含义来源；旧32CSV、十份
member00–09定位和CT161/183/209/215有限增量只复用各自已证明范围。
旧r29/r30/r31/r33包不作当前authority或fallback。

本片交付一份自包含[当前收口路径](contract_foundation/C2_C3_COMPLETION_PATH.md)：
当前三组owner缺口的完整r34依据、受阻/可继续责任、剩余全域追溯范围与
后继顺序及真实完成标准。区分来源定位、原子分解、机器规范、实际服务与
Gate；不把完成目标写成目标已经完成。

## 白名单与Non-goals

仅8路径：STATUS.md、plans/README.md、本计划，以及
plans/contract_foundation/{C2_C3_COMPLETION_PATH.md,ATOMIC_TRACE.md,
SOURCE_INPUTS.md,CONTRACT_CLOSEOUT.md,CT278_REVIEW.md}。
私有过程证据保留于.checks/pr-stack-20261107/同一当前目标入口；本片
检查收据放.checks/ct278-20261107/，不另建并行恢复账本。

不改Blueprint/接受记录/包外预期、32CSV、既有JSON定位、Contract机器实现、
Schema、loader、锁、测试、guards或AGENTS；不选择Memory/Provider/approval-use
新writer/key，不发行新Blueprint或假装其已accepted，不将旧13行重标当前全域。
不新增package/工具/服务、不下载或重复旧制品hash、不安装执行候选/SDK/VM、
密码、真实来源服务或Gate。CT267停点、kernel反证及全部原false准入保留。

## 方法比较与验证

继续逐member只做定位不能解决owner缺口；直接迁移旧表/改issuer标签会
混淆来源与语义。采用当前规范对照及既有有效证据，先形成可派发恢复路径，
再在独立索引的Blueprint/Contract切片内修改各自内容。无新通用框架需要。

核对三组结论与完整r34正文/有效ADR，分开唯一writer、原source、consumer、
current/key与本地原子边界；精确列可复用/未核范围，不以相同字节升语义。
文档验证为路径白名单、UTF8/LF、git diff/show --check、本地链接/anchor及
需求到结论的定向核查。无运行行为变化，不新写测试或重跑旧全量矩阵。
两位未参与本片设计写入的reviewer从原目标与规范推导正常/边界/失败条件，
再只读审精确candidate；不得用自查代替或借模型请求值证明后端元数据。

## 停止、Rollback、偏差与剩余风险

输入/范围漂移、发现反例、必须引入新规范含义、必要finding未闭时停止
受影响写入，先更新计划。新owner分配只能进入独立Blueprint revision路径，
不能由本片文档或Contract修补accepted输入；保持其它明确接口可继续。
Rollback使用新显式提交，不改共享历史；不清理用户或共享缓存。

完成表示本片缺口核定/恢复路径已验证双审并提交发布，不表示C2/C3退出。
全域当前分解及所有强制规范边仍须实际完成；真实安装执行前置未闭保持
关闭。命令/reviewer结束后仅清明确无用途可再生临时物，保必要证据。
偏差与剩余未知据实际结果登记，不通过追加切片改变原退出条件。

## 结果与审查

完整当前源确认三组原owner缺口仍在；剩余五成员、README六替换、58同文/
两替换ADR及各增量保留依赖的范围已核定，未知全域语义穷尽和consumer
迁移不改通过。C3规范关系与App服务责任分开，无Scope偏差。

8路径/34新增本地链接、UTF8/LF及diff/show检查通过；无行为/机器输入改动，
复用有效证据，不新写测试或重跑旧矩阵/密码/SDK/VM。独立双审各P1/P2/P3
=0/0/0，无必要finding，见[审查](contract_foundation/CT278_REVIEW.md)。
该唯一新增登记链接在收尾另核，总35链接；实质当前路径与三导航页保持
已审字节，最终仅登记四页增量复核。全部命令/reviewer结束后保必要证据。

有限accepted只指当前缺口核定/恢复路径交付，C2/C3持续目标仍active、两包
仍in_progress。后继先准备独立Blueprint决定提案，再按接受/显式选择与
当前全域追溯、C3强制规范边分别验收；不把本片审查提升为实际source或Gate。
