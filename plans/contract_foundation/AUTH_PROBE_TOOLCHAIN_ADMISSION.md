# 认证候选工具链：精确来源与有限诊断准入

本说明由 [CT188](../CT188_AUTH_PROBE_TOOLCHAIN.md) 管理；只处理 Repository 工具制品，
不是 Application dependency lock、Veronica source trust、平台 Gate 或服务部署准入。
**候选已锁定，工具准入 blocked：两个实际发行包未取得，未执行版本诊断。**
不能据此执行新制品或启动服务。唯一架构仍是完整 accepted r31，
Keycloak/JDK 来源、版本和代码不反向定义领域事实。

## 锁定选择与取舍

[精确 catalog](../../tools/auth_probe/artifacts.lock.json) 固定 Keycloak 26.8.1 官方 ZIP、
Temurin 21.0.13+9 HotSpot mac/aarch64 JDK TAR.GZ 和相同 release 第三方许可报告。
不使用 latest 作为下载输入；不是全量内容 Manifest 或平台 Evidence schema。

| 制品 | 字节数 | SHA-256 |
|---|---:|---|
| keycloak-26.8.1.zip | 174193327 | 4cd312c889af358a819a74a6c6f068f9ea159a6959e49924607cec95cfd4c1a4 |
| OpenJDK21U-jdk_aarch64_mac_hotspot_21.0.13_9.tar.gz | 199754598 | bf036b35b071bfb2f54f2c0af8ee8d88afa95ee6eb3dce02c0f94cfc2524d04a |
| third-party-notice-keycloak.html | 7523238 | 14c17647c43f27315d148812a0be6b97b3cc9585463588ebbe67f7282cfe661d |

Keycloak 原 [26.8.1 release](https://github.com/keycloak/keycloak/releases/tag/26.8.1) 与
[发布 API](https://api.github.com/repos/keycloak/keycloak/releases/tags/26.8.1) 给定精确
资产及 publisher digest，源代码为 26.8.1 tag 对应 revision，完整来源 URL 在 catalog。
JDK 的 [官方 release API](https://api.github.com/repos/adoptium/temurin21-binaries/releases/tags/jdk-21.0.13%2B9)
与 Adoptium API 的 mac/aarch64 HotSpot 21 LTS 资产一致；源码 tag 为
`jdk-21.0.13+9_adopt`，对应来源 URL 同在 catalog。以上是外部代码 provenance，
不是 Veronica 的 Git 输入/架构权威，也不宣称 source-reproducible build。

[Keycloak 支持列表](https://www.keycloak.org/server/supported-configurations)列 OpenJDK
21/25，官方容器仍用 21；本片选择 21 减少大版本变化。[Adoptium 十月公告](https://adoptium.net/news/2026/10/temurin-october-2026-emudhra)
点名 21.0.13+9 与 25.0.5+8 包含 eMudhra CA 修复，旧缓存 support 页的 August 构建
不作新输入。25.0.5+8 仅比较，不获取。Darwin arm64 只选本机诊断，Keycloak
生产平台支持不能从 JDK 版本列表或版本命令成功推导。

复用上游发行、标准库归档/摘要及既有 admitted CPython 工具；不自写认证/密码
服务器或把厂商对象变成公共 Contract。不用 Docker/共享数据库、系统 Java、
包管理器或额外 SDK；client/server/SDK 版本不混标，RFC 6749/7662 仅为后继协议
参考，本片无网络认证协议或 provider 运行证明。

## 许可与完整性边界

Keycloak 主 [Apache-2.0 许可](https://raw.githubusercontent.com/keycloak/keycloak/26.8.1/LICENSE.txt)
不代表所有依赖的许可；发行同页锁定第三方报告，需核实际 ZIP 内 license/notice
与 jar 清单，完整保留，不以自写摘要替代原通知。JDK [官方 FAQ](https://adoptium.net/docs/faq)
为 GPLv2 with Classpath Exception，源码 ADDITIONAL_LICENSE_INFO 与归档 legal/
包含各第三方说明；需核实际字节和保留关系。本片不改/再分发二进制、不剥离通知。

publisher HTTPS、release API digest、JDK checksum 与本地重算分别记录；同一发布方
的两个 URL 不是两个独立信任根。官方 detached signatures 已列在 catalog，当前
无已准入 GPG verifier，未验签；不临时安装/自写 verifier，也不称独立认证/attestation。
该限制仅允许在实际字节/notice 核对与独立执行前复核后考虑无服务诊断，不准据此
开放网络服务、放入真实秘密或验证真实治理主体。后继服务准入须重新处理发布
认证、依赖安全与运行边界，不自动继承本片诊断许可。

## 安全核查与未关闭范围

于 2026-10-29 核 [Keycloak 26.8.1 修复说明](https://www.keycloak.org/2026/10/keycloak-2681-released)、
[公开维护者 advisories](https://github.com/keycloak/keycloak/security/advisories) 和 JDK 十月
安全公告。选择精确维护版本，未做全量/独立传递依赖漏洞扫描，不作“无漏洞”或
生产安全承诺。26.8.1 release 涵盖 mTLS/token-exchange 与原认证/权限相关修复；
这些功能本片均不调用，版本输出也不证明它们正确。

[GHSA-xpwp-2pcm-8xq3](https://github.com/keycloak/keycloak/security/advisories/GHSA-xpwp-2pcm-8xq3)
列 26.7.0 至 26.7.4 前的 stateless MySQL/MariaDB replay 问题；本片无 server/DB。
另观察到 GHSA-f8m4-v488-rmrm 的 API range `<26.37.1` 与 patched `26.7.1` 矛盾，
不擅自改成“已排除”；SAML 不在诊断范围，后继服务/相关功能准入须澄清原数据。
已知 scoped 修复说明不能代全部 bundled component 的独立安全证明。

## 隔离诊断边界与当前结果

仅 [计划](../CT188_AUTH_PROBE_TOOLCHAIN.md) 的 self-owned acquisition/probe 目录可写。
静态核验、许可/归档检查和执行前独立复核完成前不执行新制品；若完成，仅各一次
java -version、kc.sh --version，固定精确 runtime 路径，最小子进程环境、512MiB heap、
自有 Java user.home/tmp、30s timeout 与 64KiB 输出界限，退出/进程及发行字节前后
另核。无系统安装/全局 PATH/keyring 改动，不绕过 Gatekeeper/quarantine。

不启动 server/start-dev、监听端点、创建 realm/client/用户/密钥、导入配置/秘密，
不连接外部 IdP/数据库或使用任何真实身份。不是 OS 网络沙箱；本片只约束和观察
确切工具诊断，不把它升格为生产隔离/认证证明。完整 cache/notices 保留在本片
忽略目录供核验与后继复用，不提交二进制或复用带不明状态的展开目录。

| 当前核验项 | 实际结果 |
|---|---|
| 三项发布元数据及 JDK publisher checksum | 与 exact catalog 字节数/摘要/URL 一致 |
| Keycloak 公开维护者 advisories | 取到 83 条、无分页；保留上述 range 冲突，不称无漏洞 |
| 第三方 HTML 报告 | 实际字节数/重算 SHA 与锁一致；静态解析 14 类许可条目 |
| Keycloak ZIP、JDK TAR.GZ | 两包初轮连接失败；恢复 Keycloak 超时后停、JDK 未恢复；均未取得实际制品 |
| 实际归档/完整 license-notice/传递依赖闭包 | 未验证，不能从主许可或报告推导 |
| 独立执行前条件与 java/kc 版本探测 | 未完成/未执行；没有运行兼容或工具准入通过结论 |

报告明确为自动生成的 best-effort 信息；包含 BouncyCastle、EPL、GPL、LGPL、
BSD、MIT、ISC、UPL 等 14 类条目。只保留原 HTML 并用文本解析，未运行 HTML
或获取所链接内容；这不是实际 jar 一一映射或完整依赖许可证认证。

获取进程已结束，五个零字节失败 part 保留；没有本片解压目录或新 Java/kc 进程、
realm/DB/配置或服务监听。Repository 审查仅可接受锁定/核验记录的正确性，
不接受尚未满足的工具执行前提。恢复须重新具备 exact 官方包的有界可核获取、
实际字节/归档/完整 notice 检查及独立执行前条件；当前不滚动重试、不降级锁。
旧治理输入缺口及 C2/U2/C3、正式 Contract/Gate/Application 全部保持开放。

## 更新、退出与后继

季度 JDK 安全版、Keycloak patch/安全公告或环境/CPU/OS 变化先重评 exact lock 和
兼容/许可/安全输入，不跟随 latest 自动更新。未知来源/摘要漂移即停，不以缓存
重签或降级恢复。未来有实际数据时升级遵守官方 migration/备份/回滚要求；本片
无 realm/DB，不能用重新解压代替数据迁移/副作用收敛。

退出只在确认本任务进程结束后处理确切自有 cache/probe；不卸载系统 Java 或
删除其它任务资料。下一服务切片仍须独立计划、版本/配置/身份/授权/当前来源、
监听/生命周期与秘密清理验证；版本探测不产生原 Lineage/BP03 领域事实。
