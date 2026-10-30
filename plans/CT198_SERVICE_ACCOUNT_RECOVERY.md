# CT198 单一 service-account 错误映射与受控恢复

## 状态、输入与有限范围

`accepted / service-account-recovery-subset`。这是独立的一次恢复，不重用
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

## 实际结果与接受范围

新执行前双审各0/0/0后仅运行一次，driver退出0/41.389秒；应用27162在38.088秒
内完成就绪/七请求/正常TERM143，无KILL，组空、端口可绑、导入文件已删。
七场景依次为预选realm三URL相符、坏凭据401/unauthorized_client且token键缺席、
正确Bearer/8秒、坏查询凭据401/invalid_client、active精确预选subject/issuer/
client/username/self audience、无效token及自然过期token仅active=false。
预选测试subject保留由同次结果对照输入验证，不把静态未读完链条补写成已证。

80监听样本中35非空，均唯一127.0.0.1:53832/FD248；33个operation样本覆盖
10.68秒，结合已锁代码中的receipt后8+2秒单调等待，不作独立时钟证明。
505原文件/14目录、providers原README、无本项目诊断类及完整新JDK459文件/
550条目通过；原三包/9旧JDK、原首败raw、accepted输入/锁/CSV/binding保持。
内存秘密扫描运行断言通过，事后审查不重算未保留的秘密。

21项当前及无Git/旧缓存源树测试通过；22个未改原顶层定义及共享控制器47项、
旧12/13项按已测未变范围复用，未为文档补记而再次运行。实际独立双审各
P1/P2/P3和blocker/major/minor均0/0/0；最初响应转义/调用束完整性问题和实际
错误预期/文案已在精确审查中关闭。历史PGID复用仅只读核身份，不改产品边界。
原失败不改标，两个调用额度均已耗尽；后继须独立计划，不能再次运行这些根。
