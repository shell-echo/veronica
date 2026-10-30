# 固定单映射连接的独立审查

[计划](../CT201_FIXED_MAPPING_CONNECTION.md)与[边界](FIXED_MAPPING_CONNECTION.md)
限定范围。主会话唯一writer；两位未参与调查/设计/实现的reviewer先根据原用户
目标、完整r31职责和既有组件边界列正常、边界、失败先验，再核精确candidate、
实际SQLite断言及当前/独立源树证据，不以作者自查替代独立验收。

两路审查各P1/P2/P3及blocker/major/minor均0/0/0，无必要finding。原r31要求
精确Lineage owner、原子/current、独立真实供给和历史限制不可由替代源恢复；
这些要求不能推出物理存储allocation协议。正常同实例读写使用构造时已选库，
同一真实磁盘多连接仍可竞争/观察；边界公开赋值/删除拒绝、展示getter不能挑
内部库、readonly不能升级，失败为原连接关闭无fallback。实现及断言与此相符。

修前29项中1项失败，原log证明A restricted经公开同context重绑定成为B的
local-binding-match。修后当前及无Git/缓存28文件源树各33项通过；新增五项
有状态SQLite检查，原28项完整Binding/磁盘重开/两连接/WAL/回滚等断言保留。
39保护输入、受测代码字节及源树对应文件保持，9路径/编码/本地链接/diff-check
通过。两reviewer只读取证，未重跑共享测试或原生服务。

最终文档复核两路均发现同一项P3/minor：已接受计划仍把旧公开连接可写行为
写为“当前”。已改为“修复前”，集中返修1轮且只改文档；运行字节及证据未变。

验收只覆盖单实例公开连接接口；getter暴露的原连接仍允许owner SQL。私有
Python篡改/SQL整库改写、same-context新实例、跨重启重连/持久分配、真实身份/
独立来源认证/current、完整发布审计、治理及C3整体仍开放。文档未把实例封装
提升为源认证、物理fence、正式Contract或Gate。结果文档增量不改受测代码，
按未变范围复用两套测试，不虚报最终版本重新全量或真实服务端到端通过。
