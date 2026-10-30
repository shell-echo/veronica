# CT198 单一 service-account 错误映射与受控恢复

## 状态、输入与有限范围

`in_progress / service-account-recovery-subset`。这是独立的一次恢复，不重用
[原计划](CT198_SERVICE_ACCOUNT_AUTHENTICATION.md)已耗尽的原生额度，不改写原失败。
输入为原计划/其列明的accepted r31和制品锁、
[实际边界](contract_foundation/SERVICE_ACCOUNT_AUTHENTICATION.md)、
RFC6749/7662及下列固定26.8.1原源码。真实身份/治理/current缺口不变。

[ClientIdAndSecretAuthenticator.reportFailedAuth](https://github.com/keycloak/keycloak/blob/26.8.1/services/src/main/java/org/keycloak/authentication/authenticators/client/ClientIdAndSecretAuthenticator.java)
对不匹配secret创建401/unauthorized_client challenge；
[AuthorizeClientUtil](https://github.com/keycloak/keycloak/blob/26.8.1/services/src/main/java/org/keycloak/protocol/oidc/utils/AuthorizeClientUtil.java)
保留原challenge；
[TokenIntrospectionEndpoint.convertClientAuthenticationException](https://github.com/keycloak/keycloak/blob/26.8.1/services/src/main/java/org/keycloak/protocol/oidc/endpoints/TokenIntrospectionEndpoint.java)
只在其端点把该401/unauthorized_client转401/invalid_client。因此两处须分别精确
验证，不泛化为任一4xx/任一错误码。预期来自原实现，不由首次输出反向定义。

只修token端错误映射及误导性文案；独立核access_token缺席后再核status/error，
selected增加presence布尔值而不保存token，保证失败记录也可分辨该断言。
不改issuer/actor/subject/audience/期限/监听/HTTP/过期/清理语义，不扩大依赖或
添加管理账号/管理API；原输入、安全限制、成熟方案取舍及Non-goals全部沿用。

## 所有权与白名单

主会话唯一writer；原两名未参与设计/实现reviewer继续独立先验/精确代码与raw复核，
不执行原生、不递归。原计划10路径加本计划，共11路径白名单；只读原失败现场。
新运行仅在原CT198 scratch下的native-recovery，独立RECOVERY_INVOCATION记录；
新RECIPE/runner/prepost及其BUNDLE逐字面量锁定，不覆盖原配方、调用或raw。
临时execution baseline只在会话中记录。

## 验证与执行限额

git diff --check、白名单/编码/链接、accepted输入不变；新token错误映射/absence/
诊断断言当前与无Git/旧缓存源树测试。共享控制器与原12/13证据按未变范围复用，
不重跑无关native。受测字节、admitted Python及新调用束精确双审后才执行。

一次新kc.sh、无编译/额外JVM；其余启动120秒/操作30秒/HTTP2秒64KiB、7请求、
TERM5秒、无重试/代理/重定向/额外监听等限制不变。先原三包/原JDK/保护输入/
原失败raw核验，再启动新根；后核旧输入及新完整JDK/脚本/JAR/providers、
正常退出/组空/端口可绑/导入删除。秘密扫描是内存持有敏感值时的运行断言，
事后review复核代码/结果/哈希，不能重算未保留秘密的逐字比较。
实际结果再独立双审，全部七场景通过才接受恢复子集。

## 停止、Rollback、偏差和剩余风险

未闭finding、输入/配方漂移、未知资源归属/清理、非预期状态/额外监听、超限、
需额外依赖或真实授权即停。仅原生前的前置检查未通过不消耗新调用；一旦
写入新调用记录不得再次运行。恢复失败即保留现场，停止本切片，不再追加额度。
Rollback用显式新提交/后继计划，不重写历史、不杀无关进程/清理未知现场。
首次失败仍失败，完整认证机制只按恢复实际证明；无TLS/真实canonical映射/
治理授权/current/撤销轮换/合法A/B或C3整体结论。集中返修保持累计，不清零。
