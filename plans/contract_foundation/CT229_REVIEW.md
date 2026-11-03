# 验证器路线比较的验证与审查

当前已完成有限静态调查，尚待精确候选独立双审；不表示执行准入。
主会话负责成熟路线比较、实际wheel/源对应、两份bundle与根形态、原API/
CLI/时间/信任路径核查。候选代码和新增依赖的安装/import/执行均为0。

实际113192-byte wheel大小/SHA与原PyPI声明匹配，0400隔离；37个包内成员
含30个Python源均匹配固定原树blob，伴随Apache-2.0原LICENSE同字节。
METADATA/固定pyproject/PyPI直接声明范围已核，字面差异保留，未执行resolver。
这是源文本关系，不供独立发布认证/完整依赖许可安全或运行结论。

两bundle各自原大小/SHA、v0.3证书/公钥角色、SHA2_256摘要、日志与非空
RFC3161字段已核；6787-byte原根含TSA字段，字段数量不当可信用途。
KMS缺certificate的源守卫、issuer可选陷阱、CLI offline cache与独立API
路径均列为未来验收；本片没有假称真实parser、密码验证或运行隔离通过。

独立reviewer应先据原需求与原主源列正常/边界/失败场景，再核精确candidate
及测试/静态证据边界，未参与本片设计实施。沿用实际模型元数据不可见限制，
不声称跨模型盲审。必要finding关闭后记录最终验证及审查结果。
