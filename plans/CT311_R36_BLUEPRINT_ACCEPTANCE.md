# CT311 r36 独立正式接受

## 状态、授权与权威输入

`accepted / r36-blueprint-accepted-baseline`。owner明确批准整合r36四项方向并进入独立
候选发行、接受与C1改选流程；本片在该委托内分配一次接受record身份，按
既有协议处理正式接受，不用提案双审或Git代替接受authority。

输入为[CT310精确候选](contract_foundation/R36_BLUEPRINT_ISSUANCE.md)及其
已闭合独立双审各0/0/0、[完整r36](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/README.md)
的15成员/60有序effective ADR，BP00-003-R2、007-R2、008-R4§9及根/Blueprint
规则。原r34只作保护/旧值拒绝，不作新包base或信任lookup。主会话唯一writer，
写入前已核三棵树，临时execution baseline只在会话固定。

## Scope、D0–D4与所有权

沿用veronica-blueprint-acceptance-v1与veronica-blueprint-acceptance-c14n-v1。
现有协议足够表达本次委托，不新增签名/服务/协议、parser或依赖。

1. D0/D1：在[包外接受预期](contract_foundation/R36_BLUEPRINT_ACCEPTANCE.md)
   固定authority、一次新record identity、精确r36/Blueprint Digest及record
   Digest；预期由本次委托下的主会话事先固定，消费者不从待信任record自选。
2. D2前：只在私有完整17文件投影准备67行原稿，先测原稿/独立无Git消费与
   拒绝矩阵；实际发行目录保持16文件、无record。冻结原稿/预期的精确提交，
   两位未参与实现者先据协议推正常/边界/失败场景，独立双审各0/0/0后继续。
3. D2：按owner明确接受委托另行发行完全同字节noncanonical ACCEPTANCE_RECORD；
   原16文件不能改变，不从helper输出补权、不追认未审原稿。
4. D3：核实际17文件及独立无Git/旧包导出的严格accepted消费、拒绝、完整
   package/ADR/record独立framing，核发行记录等于已审原稿与固定预期。
   冻结精确发行candidate，独立双审实际绑定与增量，不重跑未变无关suite。
5. D4：必要finding闭合后登记正式接受状态、剩余风险与下一C1独立改选；
   最后文档登记仅定向核差异。提交推送、核实际远端、创建attach PR，人工合并。

十个tracked路径：STATUS.md、plans/README.md、本计划、plans/contract_foundation下
R36_BLUEPRINT_ACCEPTANCE.md、CT311_REVIEW.md、R36_BLUEPRINT_ISSUANCE.md、
C2_C3_COMPLETION_PATH.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md，以及
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/ACCEPTANCE_RECORD。
私有证据仅plans/contract_foundation/.checks/ct311-20261113/。其它路径只读。

## 验证与独立双审

复用CT310已有效候选/原包装自检，接受检查复用既有CT213成熟内容harness，
只适配固定r36预期和五replacement旧R1拒绝。允许系统Python执行已审内容
helper、标准库摘要/选择检查及临时合成record变异，不运行真实领域case、
SDK/VM/密码验证或外部新代码。分别标原稿投影与实际发行测试，不能移称。
覆盖正常accepted；缺/错/畸形trusted tuple；candidate混用；record缺失/软链/
非regular/编码、固定字段/摘要损坏；完整ADR缺/多/重/重排、五旧R1和旧包
混入，结构变异重算摘要仍须拒绝。核原16与所有保护输入、实际路径/链接、
UTF8LF、git diff/show。SHA256只是内容绑定，不是数字签名或真实源认证。

独立两审显式default/gpt-6-astra/high、fork_turns=none；可复用未参与作者工作的
适任CT310 reviewer。只读取证分析，不执行作者代码、不写文件、不联网/改refs/
建子代理；请求配置与不可见后端元数据分开。不能用作者自查代替独立审查。

## Non-goals、停止、Rollback、偏差与剩余

不改r36原16或旧r34、不改C1三个实质/机器锁/旧CSV/代码/AGENTS，不重标旧
通过。正式接受只使r36成为可显式选择的架构输入；C1保持完整r34至独立改选。
49架构case均not_executed，完整C2/C3、原source/current/独立信任与合法读、
物理原子性、OS/kernel/资源硬界、运行/Gate前置未闭，安装执行关闭。

候选/预期漂移、记录不等已审原稿、必要finding未闭、未授权新含义或越界
即停受影响步骤，先更新计划。不原位修复已发行身份或接受记录；有反证则
保留现场，以新合法切片和显式提交恢复，不重写共享历史。当前无范围偏差。

## 实际原稿审查与发行检查

原稿/包外预期两路独立审查P1/P2/P3及blocker/major/minor各0/0/0，无必要
finding；随后单独发行完全同字节67行record。实际17文件与独立仅r36的
无Git/旧包导出，各1接受正例/48拒绝通过；完整package/60ADR/record独立
framing一致，原16文件保持。原稿验证与实际发行验证分别执行；发行后精确独立双审各0/0/0，无必要finding；D4已登记，不以自查替代。C1仍完整r34，49case未执行。

## D4当前状态与下一步

r36正式接受、C1仍完整r34；候选内容、固定tuple及实际record保持已审字节。
最后仅登记本计划/接受/审查与当前导航，复用全部未变内容/接受证据，
定向核新链接、十路径和Git检查，不重跑旧suite。PR人工合并后，从实际
main独立索引C1改选切片：比较完整15成员/60ADR及全部规范hunk，把五R2
新义务逐owner→predicate/phase→consumer→未来case路由，显式改选三份C1
实质并验证完整同序选择/独立预期/拒绝。保留全部原r34父义务和旧证据作用域，
不改标旧CSV/机器结果。随后才按新输入迁移相关C2/C3与恢复CT309；四项
架构决定关闭不等真实source/current、物理事务或完整C2/C3完成。
