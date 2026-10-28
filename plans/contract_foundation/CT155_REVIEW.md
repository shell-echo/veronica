# CT155 Contract 读取上下文复核

[独立计划](../CT155_CONTRACT_READ_CONTEXT.md)限十六路径，主会话唯一writer，独立
reviewer只读。baseline/branch/三棵树已核；tracked/index干净，仅原checks保留。
二十三C1/原子/全域表、CT139起历史tail、Blueprint/旧candidate/tools锁保持。

## 原文与实际可达边界

r29 member00要求actor与scope/权限分开；member04的最终OperationAuthorizationDecision
由BP03单独发行，member06的DataHandlingDecision有独立owner，授权只能消费并收紧
handling，操作边界须复核两者。member11又保持ENV与原source权威及当前消费分离。
当前仍无真实Contract issuer、受保护reader、认证及完整合法读取输入。

已核原请求未分actor/recipient/representation，且已提供拒读报告仍在内容解析之后
处理，错误字节优先解析已有复现。选更小的缺失前置：显式同Tenant tenant_principal
actor、destination与请求表示，完整绑定原source request，负面/未知/仅引用先返回。
不设计不完整的最终授权决定，不合并handling、不用自报Boolean或context当权限。

## 接受与未证边界

上下文只在本片同Tenant principal候选profile可编码，身份投影/合法性仍未证。
来源响应因context改变而变更请求Digest，不能复用旧actor/接收方/表示报告；缺context
无默认actor。reference-only不解析原内容，canonical-content仅继续校验调用方明确给
的未认证candidate bytes，无外部读取/执行/材料释放。全部匹配仍unverified/unresolved
与七proof，真实身份/独立handling/最终授权/current合法读取和实际required/传递闭包
不关闭；C2/U2/C3整体/C4–C7与原Blueprint归属阻塞、Application锁保持。

当前105/105与独立无Git105/105通过，原91场景只补显式fixture，断言未弱化，原58
方法字节不变；新增14方法覆盖context错绑及原内容解析sentinel。完整精确r29/
有序ADR/独立接受记录、admitted runtime/八包字节前后核验通过，三十导出文件逐字
一致。十六路径/真实路径/链接/UTF-8/LF、二十三保留文件、历史tail与git diff --check
通过；主会话核原文/所有改动/调用链/断言。已复现的解析前置缺口已修正，无Scope/
输入/依赖漂移或隐藏失败；精确实质独立authority/semantic各0/0/0接受本有限切片，
均全程只读且自有命令结束，无开放finding。十接口与当前/无Git受测字节冻结一致，
之后仅六Markdown状态收口，再核精确最终提交与非强推送/实际四ref一致性。不称
实际认证、授权、reader、Conformance/Witness/Gate或物理测试。
