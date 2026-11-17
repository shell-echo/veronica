# CT312 完整 r36 的 C1 改选与义务路由

## 状态、目标与权威输入

`accepted / r36-c1-input-selection`。持续目标仍为完整 C2/C3；owner 已批准
r36 四方向并进入独立发行、接受及 C1 改选流程，CT310/311 已交付正式接受。
本片从实际 main 开始，writer 在会话临时锁定 execution baseline，三棵树干净。
前一目标轮完成了 PR 合并及本地/实际远端一致核对，属于实际进展。

权威输入是完整 [accepted r36](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/README.md)
及 [包外独立接受预期](contract_foundation/R36_BLUEPRINT_ACCEPTANCE.md)；根规则、
BP00-003-R2/007-R2/008-R4§9 及完整有效 60 ADR 适用。完整 r34 只作旧 C1
比较及原证据范围依据；提案、Git、外部项目和返回 record 不能建立新权威。

## Scope、阶段与所有权

主会话唯一 writer，负责完整比较与 C1 三实质改选。完整比较 15 canonical、
全部 60 effective ADR 及规范 hunk，区分五个 R1→R2、其余 55 payload/identity/
Digest/order 保持及 README/helper/record 生命周期变化。新差异页逐源列
owner→predicate/phase→consumer→未来 case，不将比较分组当原子义务总数。

1. 先索引本计划；独立比较完整旧/新包，读取五 R2 与全部新增编号成员原文。
2. 在新差异页路由全部增量及原父义务/证据适用性，再显式改选 C1 三页，
   保 A01–A08/B00–B20、六 Tier/四 Kernel/零 public target、支持政策与
   110 素材 55/46/7/2 和唯一主目标。新 owner/key 只取 accepted 原文。
3. 定向检查三页实际选值、15/60 同序、固定独立 tuple、素材/支持政策与
   全 hunk 路由；实际选值 accepted 消费、独立无 Git 导出及必要拒绝。
4. 精确 candidate Commit 交两名未参与本片设计/实现者独立语义和边界审查，
   先据原需求/原文推正常、边界、失败场景，再审实现/断言。显式 default、
   gpt-6-astra/high、fork_turns=none，只读、不运行作者代码、不递归。
5. finding 闭合后登记当前状态与后继；提交、推送、PR/attach、核实际远端。
   当前最新人工合并例外明确覆盖 #115；本片 PR 留人工合并，除非再获覆盖。

## 写入白名单

只写 STATUS.md、README.md、plans/README.md、本计划，以及
plans/contract_foundation/ 下 CONTRACT_DECLARATION.md、BLUEPRINT_INPUT_SCOPE.md、
CANDIDATE_DISPOSITION.md、R36_INPUT_DELTA.md、CT312_REVIEW.md、SOURCE_INPUTS.md、
C2_C3_COMPLETION_PATH.md、CONTRACT_CLOSEOUT.md、ATOMIC_TRACE.md。
私有必要证据限 `.checks/ct312-20261117/`。其它路径只读，保护所有 Blueprint、
Contract 代码/机器锁、原 CSV 和原接受记录/预期，不修改 AGENTS。

## 验证与 Non-goals

复用 CT310/311 包内容/接受矩阵与未变旧组件证据，不重跑无关 suite。
系统 Python 仅执行已审内容 helper、标准库比较/摘要与临时合成变异。
精确解析/选择检查覆盖正常完整选择、缺/重/乱序成员 ADR、五旧 R1、混包、
旧 tuple、缺接受记录及错误成员/ADR声明；素材/表面/支持政策保护和规范
hunk 覆盖另核。当前与仅 r36/必要 C1 文件的独立无 Git 导出均核实际消费。
核 `git diff --check`、真实路径/regular/UTF8LF、相关本地链接及白名单。

不变更架构、不发行 Contract、不迁旧代码/CSV 或重标旧 pass，不完成 C2
原子穷尽/C3 全部规范边/C4–C7，不执行 49 架构场景或真实领域工作。
独立信任、真实 source/current/合法读、物理事务、OS/kernel/资源硬界及运行/
平台 Gate 前置未闭，安装与执行关闭。摘要只是内容绑定，不是来源认证。

## 停止条件、Rollback、偏差与剩余风险

输入/独立 tuple 漂移、漏规范 hunk、owner/phase 不清、必要 finding 未闭、
越白名单或误把旧结果升格时停止受影响写入；实质改变先更新计划。
已提交或下游已消费内容用新的显式提交回滚，不重写历史/不可变身份，
不清理用户文件。临时产物按明确本任务清单、进程停写后清理，保必要证据。
当前无偏差。C1 改选后先迁五 R2 相关 C2/C3 并恢复 CT309，原全部父义务/
保留依赖仍须当前逐源核查，不能据架构缺口关闭自动宣告全域完成。

## 当前验证与审查结论

三实质和新差异已形成；当前与仅r36/必要C1内容的独立无Git导出各1个实际
accepted正例、21文档变异拒绝、2实际source损坏拒绝通过。全部新增编号
规范非空行已覆盖37组路由；五R2保旧R1全文、55保持，完整15/60、110素材/
55/46/7/2、A8/B21及原支持政策通过。49领域架构要求仍not_executed。
见[验证/审查记录](contract_foundation/CT312_REVIEW.md)；精确修正独立双审各P1/P2/P3及blocker/major/minor均0/0/0，必要finding已闭。
本片只接受C1设计选择/路由；后继先迁五R2受影响C2/C3，再更新CT309输入并恢复其297原父处置。
