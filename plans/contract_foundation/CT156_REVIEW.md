# CT156 独立 handling 消费复核

[独立计划](../CT156_DATA_HANDLING_CONSUMPTION.md)限十九路径，主会话唯一writer，
独立reviewer只读。baseline/branch/三棵树已核，仅原checks保留；C1三文件/二十CSV、
STATUS CT139历史tail、Blueprint/旧candidate/tools锁保持。

## 原文与可达范围

r29 member06区分Classification、Handling、Privacy、Lifecycle、Export各原owner，
member07区分各Safety owner，最终操作授权另属BP03。handling绑定完整读取上下文、
policy/idempotency/predecessor及分类序列/输出和适用predicate，顺序由原policy决定。
当前真实issuer/reader、policy/registry/classifier issuer/current key及来源证明仍无；
本片只实现完整字段与相互绑定、缺失及负面/未知消费，不宣称真实当前合法读取。

独立basis不从决定自选；同一source下期望policy/classification顺序/输出/coverage
与决定及consumer期望快照一致，不修复/排序。快照不是原predicate fact字段，也不是
独立proof；source_binding另保原报告。只对依赖分类的privacy/lifecycle/export核原
完整序列，content_safety可只保适用refs。双方可同错，真实policy/order/registry/覆盖
仍未证。未选policy引用或explicit gap不升级fact authority，不由Handling代签policy。
只消费既有handling候选，首发不在范围；predecessor原Ref或gap，不借分类absence。
Typed决定原字节重算Ref及payload Digest，current read独立绑定basis/决定/原请求，
不把opaque token当认证。缺必需来源响应/handling、denied/unresolved/gap/已报失效/
未知在_source_contents前返回；引用表示也不豁免handling。完整本地匹配仍未认证/
unresolved与原七proof，无真实source fetch、材料释放、最终授权或Gate结果。

## 验证与接受边界

原105场景按显式synthetic新增输入适配，保原断言及原58方法字节。原缺失响应前
解析缺口已复现；新增反例覆盖原owner/请求/current/basis及classification/predicate
顺序/输出/coverage、gap、拒绝、未知和解析sentinel。最终修正组合当前142/142、无Git142/142
通过，新增37方法；原58方法字节不变，33文件导出与当前受测内容逐字一致。
完整精确r29/有序ADR/接受记录、admitted runtime/八包字节前后核验、十九真实路径/
链接/UTF-8/LF、二十三保留/历史tail及Git空白检查通过。精确实质/最终双审待完成。
首轮夹具在故意漏源Query上提前构造请求的错误已改，不弱化原集合断言；失败未计
通过。129后补current-read单包也必须核声明cut的前置，首轮130覆盖该组合，前版
结果不当新版本证据。主会话核原文/完整改动/调用链/断言，无Scope/输入/依赖漂移。
不称真实handling/registry/policy/认证/最终授权或Conformance/Witness/Gate/物理测试。
C2/U2/C3整体/C4–C7与Memory6/Provider3/approval-use及Application锁保持开放。

首轮authority/semantic各0/1/0，不接受：任意FactRef可冒作policy/registry而引入下游
决定，四类谓词原字段也被过度要求。集中修正明确拒已知下游决定作策略/registry，
不选新issuer；分开consumer snapshot与原source binding，内容安全和未证独立分支
可保原适用refs，不自动补造原序列或免除。补五项方法并移除已前置覆盖的末端重复
检查；旧130仅前版证据，最终修正组合两端135/135通过，精确修正提交复审待完成。

修正版复审authority为0/2/0、semantic为0/1/0，暂不接受：三策略槽仍可接受已知
异角色源事实/政策，applicable_refs仍无原上游类型/方向守卫。两者均属引用角色
边界，按计划第二轮集中收紧并补单引用反例与合法Safety上游正例；135只属前版
证据，当前必要审查未关闭，不提升接受或后继准入。
第二轮已分别核四类Safety明确上游集合，拒自依赖及已知下游，三策略槽也拒本片
已知异角色源事实与隐私/保留政策；不选真实policy/registry issuer。新增五方法，
两端最终140/140通过。两处测试私有入口访问错误已改用公开Query验证，失败未计
通过；确定性夹具复用仅减少测试setup，不加source cache或弱化断言。

## 当前复审结论：未接受

最后修正版authority为0/0/0、semantic为0/1/0，均只读且自有命令结束。原类型/方向
finding关闭，但ArtifactScan明确必需的ContentSafetyDecision和ContentInterpretationSafetyDecision
上游存在性未校验。主会话独立复现空列表、仅前者、仅后者三种候选均可到达native
parser；140项通过未覆盖这个反例，不作为整体接受。两轮集中返修已用，本片blocked，
保留本地提交，等待所有者决定是否额外修复；未推送、未做最终交付/remote同源确认。

所有者已授权额外一轮，仅补ArtifactScan两必需上游存在性守卫和对应反例/正例；
重新验证、精确双审通过后才接受并提交推送。其他已证/未证边界保持。
额外修正当前与无Git各142/142通过：新增两方法核空/单缺/仅分类序列不解析、
必需两项齐全只继续未认证校验及显式gap仍未决。自依赖拒绝优先级按原断言保留，
调试失败未计通过；33文件快照一致，精确修正提交复审待完成。
