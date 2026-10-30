# 离线测试检出独立性审查

见[计划](../PR11_OFFLINE_TEST_REPAIR.md)。干净源树、无忽略缓存/旧scratch时，原
Narayana测试因父目录不存在失败，startup类初始化因原ZIP缺失失败，均已复现。
修订仅隔离测试根、使用第一方守卫字节和延迟原ZIP读取；不执行原shell/JVM。
相关模拟/干净源树验证及独立双审待完成，必要finding未闭不得合并对应变更。
