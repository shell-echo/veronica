# 临时 service-account 认证机制独立审查

[计划](../CT198_SERVICE_ACCOUNT_AUTHENTICATION.md)和
[观察边界](SERVICE_ACCOUNT_AUTHENTICATION.md)限定本次审查。
主会话负责实现；官方源取证与两路独立reviewer职责分离。reviewer先依据原需求、
协议和同tag原实现列正常/边界/失败场景，再只读审精确代码、测试和实际结果。

原调用精确执行前双审通过，期间响应转义泄漏P2和临时执行束完整性P2已关闭；
历史PGID复用按完整成员/精确可执行路径只读核定，未发信号；新束再双审通过。
原实际调用因token端错误码预期失败，结果/清理已独立双审：正例/查询/过期未做，
错误文案是P2诊断误述；selected不含token不能事后证明原body完全无token。
原额度耗尽。新错误映射/文案/presence记录与独立恢复计划须另行精确双审后执行。
日志秘密检查仅可事后复核代码/结果，不能用未保留的秘密重复计算。
当前没有平台Gate、安全认证或C3完成结论。

恢复计划按原ClientIdAndSecretAuthenticator/AuthorizeClientUtil/IntrospectionEndpoint
源链单独纠正两端映射，先断言token缺席、selected添presence布尔，21项当前/
干净源树覆盖正常与错误码/状态/秘密混入。两路对精确代码/新调用束/原raw保护
复核各0/0/0后执行唯一一次；实际七场景和有界资源结果再次独立双审各0/0/0。
恢复监听是FD248，首次失败为FD249；不混用二者数字或把旧失败改标。
两份结果只各自证明已执行范围；恢复后也不承认真实平台身份、权限或current。
实际及后验细节见[观察记录](SERVICE_ACCOUNT_AUTHENTICATION.md)。
