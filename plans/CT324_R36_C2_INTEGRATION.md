# CT324 r36 三域C2资产同树接入

## 状态、目标和适用输入

`accepted / r36-c2-integration`。主会话唯一writer，从已推送CT323干净HEAD锁定
execution baseline于可见会话。目标是把此前CT314 Provider、CT315 OAD/use、CT316 Scenario
独立交付的有限C2资产接入当前内容树，使当前C3后继可以直接读其原父/工作/来源/剩余，
不依赖Git object database才能恢复唯一当前含义；不执行任何PR合并或重标main消费。

唯一领域权威仍是完整accepted r36及60有效ADR、包外固定接受预期。三份原计划、处置/
审查及11张CSV仅为原accepted Repository C2记录，不成为Blueprint/Contract/Gate authority。
原输入范围见各计划；当前原生/读取/current-use候选CT317–323只提供其已验证有限子覆盖，
不反向更改原C2规范或把private candidate当正式Contract。原领域输入/原父表在当前树未变。

## Scope、方案和Non-goals

原样接入三份计划、三份处置、三份审查和11表共20个此前未在当前分支消费的路径；
共同索引/当前状态增加可读路由和本片接入说明。源位置与精确Commit只在任务上下文/
私有验证使用，tracked说明不复制Git链、Parent、命令流水或依赖branch/PR状态作为含义。
文件进入当前树后移除.git仍保完整原C2范围、证据结论、未执行case和剩余计划。

比较等待所有PR merge、引用Git分支、不变内容消费：前两路分别阻独立可做工作或让当前
含义依赖Git；选择第三路，在当前切片以同字节文件消费，保原有限范围，不执行git merge/
cherry-pick或改远端PR。Git只用于取回本仓库原已验证文件的provenance，不是权威源。
标准Git/CSV/Markdown/路径检查足够，无新工具、服务、依赖、控制Schema或全库Manifest。

Provider保持48原父/110工作/61源与三fact/两配置role的有限范围；OAD保持139原父/
43工作/107源、Core67清单的13迁/54保留；Scenario保持55原父/77工作/104源、74清单的
22子scope及其余270父。原CSV字节、正反边、五预期、case not_executed/C3 open全部保持。
不相加当全域义务总量，不声称C2全闭、machine全迁或任何真实实现、运行/Gate通过。

不修改Blueprint/接受/C1、原32表、既有机器/锁/测试、三份已accepted资产的语义/字段，
不更新CT309输入/297父实体或自行关闭传递影响。后继须先按Memory/Provider/OAD/Scenario
实际scope核BP01影响，再独立更新CT309范围输入；其它原父与强制C3仍继续。原签名/
source/current/合法read/use/物理事务/OS/kernel/资源及运行前置未闭，安装执行关闭。

## 所有权与白名单

主会话唯一writer。29 tracked路径：STATUS.md、plans/README.md、本计划；
contract_foundation/{R36_C2_INTEGRATION.md,CT324_REVIEW.md,ATOMIC_TRACE.md,SOURCE_INPUTS.md,
C2_C3_COMPLETION_PATH.md,CONTRACT_CLOSEOUT.md}；原三计划CT314_R36_PROVIDER_DISPOSITION.md、
CT315_R36_OAD_USE_DISPOSITION.md、CT316_R36_SCENARIO_DISPOSITION.md；
contract_foundation下{R36_PROVIDER_DISPOSITION.md,CT314_REVIEW.md,R36_OAD_USE_DISPOSITION.md,
CT315_REVIEW.md,R36_SCENARIO_DISPOSITION.md,CT316_REVIEW.md}；traceability下
r36_provider_{disposition,work,sources}.csv、r36_oad_use_{disposition,work,sources,core_inventory}.csv、
r36_scenario_{disposition,work,sources,coverage_inventory}.csv。
私有证据.checks/ct324-20261117/，来源只读，不覆盖用户已有路径；其它一律只读。

## 验证、审查及交付

首次copy前锁定三份精确原交付，确认20目标不存在；逐文件同bytes比较才复用原验证和
独立双审证据。完整r36/原父输入沿有效未变证据复用；不重跑原领域suite、旧文档损坏
或当前C3测试。核11表UTF8LF/CSV往返/列宽/唯一、原验证计数及未执行/C3状态、全部
新增Markdown链接与实际29路径、git diff --check。私有无Git导出解析同一11表/20资产，
不把该有限导出称当前Contract完整内容闭包；tracked当前树其它已有输入仍保持自包含。

对精确candidate做两位未参与本片写入的独立只读整合/边界审查，复用三份未变原域语义
证据而不重复全域审计；从原验收及r36推路径/状态/范围/来源要求，再核实际copy及共同
索引，必要finding关闭。显式default/gpt-6-astra/high/fork_turns=none，不写/执行作者代码/
联网/改refs/再委派，实际backendmetadata不可见明示。授权commit/push/PR沿用，人工合并。

## 停止、Rollback、偏差和剩余

copy不同bytes、目标已存在/并发writer、原输入漂移、C3/case提升、丢范围/原缺项、必要
finding或Git被当含义/成熟度权威即停受影响写入；输入/范围/验证实变先更新计划。保可
审diff，Rollback新显式Commit，不重写历史；只清明确无用途本片可再生成物，保必要收据。
完整C2/C3仍in_progress，不用接入资产代替真正强制C3编码或其余父/传递核查。

## 当前验证

20资产逐文件同bytes；11表计数/UTF8LF/列宽/唯一/往返与未执行/open通过；原域输入
无漂移。29路径、1,643本地链接及git diff --check通过；有限20文件无Git导出11表
解析/同bytes通过，不冒完整Contract闭包。原语义验证/双审按未改scope复用；
精确candidate整合/边界独立双审均P1/P2/P3及blocker/major/minor=0/0/0；
无必要finding，20资产语义/字节未改。
