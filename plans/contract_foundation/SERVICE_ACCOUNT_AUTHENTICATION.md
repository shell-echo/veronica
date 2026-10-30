# 单一临时 service-account 认证机制：边界与结果

[CT198计划](../CT198_SERVICE_ACCOUNT_AUTHENTICATION.md)管理此 Repository 工具实验。
原唯一调用失败且额度耗尽，资源已收敛；恢复仅按
[独立恢复计划](../CT198_SERVICE_ACCOUNT_RECOVERY.md)及新的精确执行前双审。

## 独立预期与供给边界

原包Keycloak26.8.1、Temurin21.0.13+9和第三方许可报告沿用精确字节锁，完整保留
原LICENSE/NOTICE/legal。既有供应链核验与PGP/传递漏洞扫描限制继续存在，新增
准入只为自有开发机内存数据库/短时loopback的随机测试材料；不接真实秘密或
共享服务，HTTP未提供TLS/主机多用户隔离，不作为正式provider准入。

通过原生启动导入一个随机realm、一个confidential service-account client和
显式预选测试subject，关闭交互/隐式/密码grant及非必要client scopes。原生
audience mapper精确加入同一client；不打开跳过audience检查的兼容选项。
这都是外部provider试验数据，不是Lineage/OperationActorRef或治理权限。

原[导入机制](https://www.keycloak.org/server/importExport#importing-a-realm-during-startup)
在完整启动前处理data/import；无管理员登录/管理API。原
[introspection audience变化](https://www.keycloak.org/docs/26.8.1/upgrading/#token-introspection-now-validates-audience-claim)
要求查询client位于aud。按[RFC6749 §4.4](https://www.rfc-editor.org/rfc/rfc6749#section-4.4)
与[RFC7662 §2](https://www.rfc-editor.org/rfc/rfc7662#section-2)核凭据和受保护状态
查询；本片明确采用client_secret_post，仅在私有loopback试验中传递随机凭据。
同tag原源码补核导入、service-account、audience与失效的实际条件，代码/测试
不能反向定义协议预期。原[current供给缺口](GOVERNANCE_BOOTSTRAP_INPUTS.md)保持。

固定26.8.1的[RealmManager](https://github.com/keycloak/keycloak/blob/26.8.1/services/src/main/java/org/keycloak/services/managers/RealmManager.java)
先导入用户再补未关联的service account；
[UserRepresentation](https://github.com/keycloak/keycloak/blob/26.8.1/core/src/main/java/org/keycloak/representations/idm/UserRepresentation.java)
中的serviceAccountClientId指clientId。具体datastore对预选用户ID/关联保留未由
本次静态链完整证明；这是按导入配置提出、原生调用必须逐项对照的测试目标，
不预先宣称sub已保留，也不从返回sub反向改写预期。
[AccessTokenIntrospectionProvider](https://github.com/keycloak/keycloak/blob/26.8.1/services/src/main/java/org/keycloak/protocol/oidc/AccessTokenIntrospectionProvider.java)
用原签名/issuer及IS_ACTIVE校验，并在无preferred_username时补原session用户名；
这些是provider行为，不能替代平台canonical mapping/治理授权。

## 有限请求与清理

先复用严格单IPv4 loopback监听及master公开discovery。随后最多30秒内执行：

| 次序 | 请求 | 独立预期 |
|---|---|---|
| 1 | 测试realm公开discovery | issuer/token/introspection URL逐项与预选端口/realm相同 |
| 2 | 错误client secret换token | 原预期invalid_client导致首败；恢复按原源码HTTP401/unauthorized_client，无access_token |
| 3 | 正确client credentials | HTTP200/Bearer/1–8秒，无refresh/id token |
| 4 | 错误查询凭据introspection | HTTP401/invalid_client，不披露active |
| 5 | 正确查询刚取得token | active=true，预选issuer/client/subject/username/精确aud，整数exp |
| 6 | 无效token查询 | HTTP200且只有active=false |
| 7 | 等待完整expires_in+2秒后查询原token | HTTP200且只有active=false |

共七次新HTTP加既有一次master公开GET，无重试/代理/重定向。每请求前后、等待
期间重新观察自有组/唯一监听与全机可见端口；失败仍由同一finally清理自有组。
curl请求体只走stdin，argv/env不携secret/token。响应只在内存；保留有界selected
字段和状态码，拒绝秘密出现在这些记录；不保留token、原body或error_description。
导入文件0600/目录0700；确认组停止后删除，核日志无随机secret/token。未知
清理不宣称删除/完整性通过，保留私有现场停止；不重试或终止端口竞争者。

只允许一次原kc.sh，正常TERM/143或等价认可退出，无KILL，组空/端口可重绑；
原三包/六JAR/脚本、providers、无诊断类、完整JDK与上游保护输入前后保持。
原生执行前后独立双审。无TLS、撤销/轮换、离线JWT验签、真实领域认证、治理
供给/current、合法A/B或C3整体结论。

## 当前验证

原调用在精确执行前双审后执行一次：driver退出1；实例13569就绪后仅完成测试
realm discovery200和错误凭据token请求401/unauthorized_client。原invalid_client
断言失败，正例/introspection/自然过期未执行；bad credential accepted是错误
文案，不能据此说凭据被接受。原响应不落盘且断言短路，selected不含token也
不足以事后重证原body中token缺席；恢复将增加presence布尔记录并先核缺席。

65样本仅末7次非空，均同一自有127.0.0.1:50882/FD249；TERM143、无KILL、组空/
端口可绑/导入已删。新完整JDK459文件/550条目、providers/无诊断类/原包及
保护输入后验通过。日志无秘密是持有内存敏感值时的运行断言；事后独立review
只可核检查代码/结果与哈希，不能重算未保留的secret/token。失败结论独立双审
完成，诊断文案与错误预期P2由恢复计划修复；本次不提升任何认证/C3结论。

[ClientIdAndSecretAuthenticator](https://github.com/keycloak/keycloak/blob/26.8.1/services/src/main/java/org/keycloak/authentication/authenticators/client/ClientIdAndSecretAuthenticator.java)
在secret不匹配时给出401/unauthorized_client；
[AuthorizeClientUtil](https://github.com/keycloak/keycloak/blob/26.8.1/services/src/main/java/org/keycloak/protocol/oidc/utils/AuthorizeClientUtil.java)
保留该challenge，而
[TokenIntrospectionEndpoint](https://github.com/keycloak/keycloak/blob/26.8.1/services/src/main/java/org/keycloak/protocol/oidc/endpoints/TokenIntrospectionEndpoint.java)
将其转401/invalid_client。恢复分别精确验证，拒绝其它状态/错误组合，不扩大为
任意失败都通过。预选subject须对照预先写入的导入配置，不从返回值生成预期。

## 独立恢复的实际结果

新执行前双审通过后仅执行一次，driver退出0/41.389秒；同一原生实例27162在
38.088秒内完成七场景及正常TERM143，无KILL，组空、端口可绑。七条有界selected
记录依次是200/401/200/401/200/200/200：坏token凭据unauthorized_client且
access_token_present=false；正确Bearer8秒且presence=true；坏introspection
凭据invalid_client；active的issuer/client/sub/username/aud与启动前独立预选
输入逐项相同（aud为同client）；invalid/expired两次均只有active=false。
预选测试subject确实被本次导入保留，不据此推论所有datastore或canonical身份。

80样本中35非空，均自有同一127.0.0.1:53832/FD248；33个operation样本覆盖约
10.68秒。已锁代码在取得token后按完整expires_in+2秒单调等待再查询；未保留
逐请求精确时间，不能事后单独重算发放时刻，也不提供独立墙钟/当前性证据。
原[JsonWebToken](https://github.com/keycloak/keycloak/blob/26.8.1/core/src/main/java/org/keycloak/representations/JsonWebToken.java)
的isExpired使用exp界，默认skew仅影响nbf，不为exp放宽10秒。

原三包/9旧JDK/原失败7份raw/保护125/17/56/4及26CSV/binding前后保持，完整
新JDK459文件/550条目的原内容与data_filter后模式通过；505文件/14目录原包
预检、原六JAR/脚本/providers及无诊断类后检通过。导入文件已删；日志无内存
持有秘密的运行断言通过，事后review只核代码/记录/哈希，不能逐字重算秘密。

新21项当前/干净源树测试通过；共享控制器47与既有12/13证据按未变范围复用。
实际双审各0/0/0。只接受这次临时service-account认证/受保护查询机制试验；
原首败保持，两额度耗尽。不新增Veronica主体或恢复真实治理/current、合法A/B
及C3整体。下一步应先核独立身份映射与治理供给，不能从provider active生成权限。
