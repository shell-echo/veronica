# 单映射内部当前来源独立审查

[计划](../CT199_SERVICE_ACCOUNT_MAPPING.md)与
[权威核查](SERVICE_ACCOUNT_MAPPING.md)限定审查范围。
主会话负责设计实现；只读取证代理不参与最终双审。两名未参与设计实现reviewer
先从完整r31原职责/原子规则列正常、边界和失败先验，再核精确candidate、断言
与实际SQLite/干净源树结果；不递归，不把自测当独立验收。

独立审查先提出三项P2：构造器预先改写synchronous掩盖unsafe输入、成功返回前
未回读完整提交成员、文本/digest的尾LF及C1控制字符边界。新增3测试先实际复现
14子例失败；同一轮修复后当前和独立28文件源树各23项通过。构造前OFF/NORMAL
拒绝且不修改连接；IGNORE/AFTER事件改写会回滚；Unicode Cc与严格全文结尾
拒绝且保留NFC非ASCII正例。内存fixture无持久性P3也已明确。

两路精确修复复核各P1/P2/P3和blocker/major/minor均0/0/0，必要finding已关闭。
未以旧20项通过替代新反例；运行源码/helper/原r31及旧raw字节核对通过，不需
重跑未受影响旧候选/原生服务。所接受的是owner内部合成映射的真实SQLite机制，
不是原身份/Lineage关系发行、存储分配、来源认证/current或治理授权。
实际身份、来源认证/current、治理供给、完整publication/审计和C3整体仍开放。
