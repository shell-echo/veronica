# 本机 provider 生命周期验证与独立验收

`in_progress / provider-loopback-lifecycle`。验收范围及供应链/本机信任局限见
[计划](../CT189_PROVIDER_LIFECYCLE.md)与[有限运行边界](PROVIDER_LIFECYCLE.md)。

两位未参与设计/实现的复核者已先据原有限目标、原 catalog 和官方 provider
说明列正常、边界与失败场景；PGP 未验不能被当作已验签，版本诊断不能代服务
准入。固定 discovery/监听/进程/端口/输入保持分别核对，不从实现或新输出反推
唯一预期。端口被竞争者占用时不得访问或停止竞争者，释放用 bind 检查。

控制器测试涵盖正常 HTTP 就绪/停机、错误 issuer/歧义 JSON/重定向/过大响应、
失败启动/超时/父退子留/忽略 TERM、额外监听、共同监听及端口占用；日志硬限
通过；共 22 项实际测试通过。它们是 OS 与模拟端点测试，不是实际 Keycloak、认证或业务用例。

9 路径/798 本地链接、UTF8/LF 与 Git 检查通过；三包摘要重验一致，125 保护输入/
17 r31 包/56 原机器文件、26 CSV/binding 保持，r31/r30 当前与仅包无 Git accepted
及原工具前后核验通过。

执行控制另覆盖同一 deadline 传入观察与 HTTP、临界过期不发 GET、CLI 拒绝
其它切片/逃逸 symlink，以及自行退出不能代替实际 TERM 停机。

当前实际服务和独立执行前审查未完成；未运行登录、发证、introspection 或真实
治理操作。真实来源/身份/授权/current 与 C3 整体保持开放；旧原代码/测试/依赖
未改，旧 51 项及更早结果仅按未变范围复用，不称本轮重跑全量。
