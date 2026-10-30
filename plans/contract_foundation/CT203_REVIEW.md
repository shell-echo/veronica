# 独立预期根读取审查

[计划](../CT203_EXPECTED_MAPPING_ROOT.md)及[边界](EXPECTED_MAPPING_ROOT.md)限定
本片。主会话唯一writer，两名未参与调查/设计/实现的reviewer先据原用户目标、
完整r31和原业务职责列正常/边界/失败预期，再核精确candidate、断言和证据；
只读取证者未参与最后双审。不把局部引用比较作为根认证或Gate。

两路审查各P1/P2/P3及blocker/major/minor均0/0/0，无必要finding。先验正常为
caller另选本进程根和完整Binding后照常读取当前cut；同context受限A不能被
正面B冒充其根预期；同物理库不同wrapper/重开新会话须另行明确选根，缺根/
错误类型/错误根在SQL前拒绝。原历史cut、跨context、readonly/WAL和回滚继续
按既有业务规则执行。这些约束来自r31身份/owner与独立来源职责，不由输出
反推真实信任，也不把原owner缺失的可信根配置伪造为已经存在。

实现必需keyword expected_storage，冻结Binding后比较精确MappingStorage类型
及source持有的根引用，再核原context并进入同事务actualCut/verify_cut。无默认
fallback、wrapper、新SQL或schema；原有读取调用点均显式供给预声明owner变量，唯一未给
keyword处为刻意负例。5新有状态测试覆盖A/B双向交叉、trace空及_snapshot
tripwire、缺根/错误类型/subclass、同库不同wrapper和磁盘重开；原41名称与
关键正常/失败断言保留，未弱化为仅捕获签名异常。

修前新要求42项中1失败，修后当前及无Git/缓存28文件独立源树各46项通过，
无跳过。12项受测字节、39保护输入、源树对应运行文件和9路径/编码/本地链接/
diff-check通过。两reviewer只读取证，未重跑共享测试或native。最终文档的一项
P3调用点计数口径混入新增反例，已改为原有调用点全量迁移的准确表述；集中
返修1轮（仅文档），无未关闭必要finding。
最终结果文档不改受测代码，按未变范围复用原测试，不声称全量或真实服务
端到端通过。

只有本进程显式根引用匹配得到证明。根的原始供给/独立认证、物理根身份/
跨进程/持久等价、source与expected一起选错、任意私有Python或SQL整根篡改、
真实Lineage身份/current信任、完整发布审计、治理与C3整体仍开放。原snapshot/
verify_cut仍是局部或历史一致性工具，不构成实际来源认证。LocalMatch无actor
或权限，不由此次入口收紧变成Gate、正式Contract或物理fence。
