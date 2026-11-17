# CT319 r36 原生 Scenario、branch 与 coverage 内容闭包

## 状态、目标与权威输入

`accepted / r36-native-scenario-content`。主会话唯一 writer，execution baseline
在会话锁定为干净的 CT318 已发布交付。此片依赖 CT318/CT317，非 main 已消费声明。
目标是有限 Kernel 原生内容闭包、独立完整选择及 native profile/window 提取，
随后继续完整 r36 C2/C3 原退出条件，不以本片代全域完成。

权威为完整 [accepted r36](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/README.md)
15成员/60ADR，尤其 member10 25–99、S1–20、有效 BP05-001-R2；独立接受输入
来自 [包外预期](contract_foundation/R36_BLUEPRINT_ACCEPTANCE.md)及
[C1](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。原 CT281/282 只作为可复用实现，
其 r34 证据不迁为 r36 pass。[原退出条件](contract_foundation/CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)保持。

## Scope、方案比较与 Non-goals

复用已准入 CPython/jsonschema/RFC8785 和旧领域闭包算法；相比 Node/Ajv 引入第二
工具生态或自写通用 JSON/JCS/schema 框架，此路新增依赖与维护成本最低。
旧组件继续固定 r34；新增独立 r36 私有 profile，重绑完整接受元数据、全部有效 ADR、
branch/row/root schema 与独立预期，真正验证所有声明成员及双向 coverage。
profile 显式声明 required/optional window、UTC 秒坐标；有窗口要求严格先后顺序，
optional 可不声明。端点含义仍 unknown，无真实可信时钟。CT318 关系只接经原生提取
的内容，独立 expected closure 与 key/Ref/whole bytes，不把 opaque bytes 当原生证明。

工具按当前 lock/bootstrap 静态核验后，仅复制外部已验证私有视图的精确 runtime、
九个归档、installed site 与 lock 到本片私有目录。外部项目只读字节来源，无架构权威。
不安装/下载，不复制旧默认漂移树，不运行 installer/hooks。按既有
[工具准入](contract_foundation/TOOLCHAIN_ADMISSION.md)限域运行离线合成 validator。

不发行 Scenario/Contract，不改原32CSV、旧 codec、Blueprint、C1或 inventory；不提供
source认证、合法读取、original current、实际 consumer/可信时间、注册持久事务、
Applicability/执行/Witness/Gate/安装准入，不标 S1–20/49架构case完成。

## 所有权及白名单

唯一 writer 为主会话。tracked 白名单：本计划、plans/README.md、STATUS.md；
plans/contract_foundation/{R36_NATIVE_SCENARIO.md,CT319_REVIEW.md,C2_C3_COMPLETION_PATH.md}；
spec/contract/source_inputs/witness_scenario_r36/ 全部新私有源码、两 schema、binding、
README、launcher 与 tests。私有工具/收据仅 .checks/ct319-20261117/。
不修改其它路径或外部源。无并发 writer。

## 验证与独立审查

CURRENT bootstrap 固定摘要先核，host stdlib preflight 后物化，复制后重新全树核验；
依赖执行用 -I -S -B、干净 env，pre/post lock/archive/runtime/wheel-RECORD/site 完整核验。
从规范独立构造正常/错误/边界：完整 r36及60ADR、旧r34/旧R1拒绝、缺/多/乱序/冲突
branch/row、全对象反向覆盖、全bytes/Ref/key/claim、两lineage及四MCP/Skill scope、
profile/window required/optional/缺失/错误日期/同端点/内外/use绑定、重放和false flags。
受影响旧算法在新独立 suite 验，不重跑无关旧 suite；current 与必要文件 no-Git 同输入
运行，检查路径/链接/UTF8LF/AST、git diff --check。测试仅 repository 合成内容验证。

实质 candidate 提交后双独立只读审精确 Commit：语义与边界，各从原规范推正常/边界/
失败再看实现；default/gpt-6-astra/high/fork_turns=none，不执行作者代码、不写/联网/
改 refs/再委派。无独立后端型号元数据时如实说明。必要 finding 全闭才接受/发布。
最终 Markdown 只登记返回结论，复用有效实质测试和审查。

## 停止、Rollback、偏差与风险

输入/范围/验证实质变化先停并更新计划；工具漂移、并发写入、必要 finding、
权威缺口、真实运行或信任误提升时停止受影响动作，保留可审 diff 与恢复条件。
Rollback 用新显式 Commit，不重写历史。用户授权提交/push/PR，最终人工合并。
原工具准入有日期/二进制来源局限；复制/前后核验不是物理隔离或竞态安全证明。
全域 C2/C3、CT309传递、真实来源/current/独立信任/合法读、物理事务、OS/kernel/
资源硬界及运行前置仍未闭，真实安装执行关闭。保留必要工具/收据，清理自有无用途生成物。

## 最终检查与审查

当前和34文件no-Git导出各59项新r36合成测试通过，17路径/10本地链接目标、
UTF8LF/AST/JSON/白名单/Git检查通过；pre/post完整工具树及accepted输入通过。
首次host loader暴露dataclass模块登记缺失，已在正式59项前修正并验证，不留隐藏失败。

首轮语义审查发现一个minor/P3：五replacement拒绝枚举漏BP02R3、误选BP03R2。
生产精确有序ADR检查无变化；已修正该单行测试，并只补当前/34文件noGit对应方法
各1项，工具/accepted输入pre/post通过。未变59+59范围直接复用，不累计成60+60。
两路精确修正增量复核后blocker/major/minor及P1/P2/P3均0/0/0，原P3关闭。
两人直接读作者收据，仅独立静态审查，未运行或独立重现测试；实际后端型号元数据
不可见，不以显式请求值证明。最终六Markdown只登记返回结论，作者定向核查，
不改已测代码/断言，不重复无变化suite或审查。尚无用户交付后返修。
