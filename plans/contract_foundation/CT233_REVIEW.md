# RFC3161 源码边界的验证与审查

主会话负责原输入/制品与源对应、原入口和未证边界；双reviewer未参与设计
实施，精确独立验收尚未完成。不以自查或源码静态结果代替SDK行为验收。

预期来自原owner通告/修复、固定原Cargo/Rust与实际wheel/SDK入口。正常
核对验证侧parse/hashlib/PKCS7与请求侧builder/sha2的可见源调用；异常算法/
解析/链错误按原代码识别，不运行。原panic→catch→继续用buffer条件保持，
原生实际编入、回调可达及SDK/初始化不可由未命中文本推出。

两实际wheel size/SHA/0400及45包源成员（RFC8/Sigstore37）、14个RFC原源
文件已核；实际SBOM43 registry版本/checksum与两VCS/local身份对原Cargo，
来源关系不提升为原生认证。原Cargo文件无末尾换行时保原字节，不归一化
为相同；本地缓存修正不改原文件或放松blob校验。

保持29-wheel表/notice、原图/五false/旧查询时间，上游/C1/机器/32CSV保持。
没有运行候选、原tests/PoC或新工具；旧suite仅按33输入未变复用，当前文档
检查通过8白名单路径/1109本地链接、原表/notice逐字保持与Git标准检查。
旧两树各50测试及原4输入反例只按各33未变输入复用，未重跑；精确独立
审查待实际完成后记。无新运行测试或产品测试镜像。
