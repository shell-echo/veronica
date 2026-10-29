# 认证候选工具链：精确来源与有限诊断准入

本说明由 [CT188](../CT188_AUTH_PROBE_TOOLCHAIN.md) 管理；只处理 Repository 工具制品，
不是 Application dependency lock、Veronica source trust、平台 Gate 或服务部署准入。
**实际包静态核验、执行前独立双审及本机两条版本诊断已通过。**
实际结果的独立验收状态见[审查记录](CT188_REVIEW.md)。
当前不能据此启动服务。唯一架构仍是完整 accepted r31，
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

本轮按 [计划](../CT188_AUTH_PROBE_TOOLCHAIN.md) 的恢复范围，用系统 curl IPv4
逐跳校官方 host/TLS，取得原 exact 两发行包；实际三项大小及 SHA 均与 catalog
一致。上轮 URLError 具体原因仍未知；传输成功不证明旧网络故障根因。

| 实际静态核验 | 结果与边界 |
|---|---|
| Keycloak ZIP | 520 成员、192,352,845 展开字节；全部 CRC 通过、无链接/越界/重复路径，根 Apache-2.0 许可保留 |
| Keycloak 486 JAR | 445 按 POM/文件名对 publisher 报告、38 原 product 对根许可、3 发行生成包；224 有嵌入 LICENSE/NOTICE 文件，完整保留 |
| 第三方报告 | 806 组件、14 类许可条目；best-effort 自动生成，不是独立完整嵌入内容/SBOM 认证 |
| JDK TAR.GZ | 550 成员、350,458,240 展开字节、无链接/越界/重复；242 legal 文件保留，实际 GPLv2/Classpath Exception/第三方说明已核 |
| JDK release | Temurin 21.0.13+9-LTS、Darwin aarch64、source 前缀 2ab10ca20c19 与锁定来源一致 |
| 解压权限与字节 | 91 目录 SGID 元数据由标准 data_filter 丢弃；964 文件逐一与归档相同，无 set-id 或组/其它人可写 |
| 执行前审查 | 两路按原要求先列正常/边界/失败场景，再对照配方/断言，P1/P2/P3 与 blocker/major/minor 均 0/0/0 |

第三方含 BouncyCastle、EPL、GPL、LGPL、BSD、MIT、ISC、UPL 等，完整 HTML 与嵌入
notices 保留。上述对应基于 publisher 声明/包名/原内容，只为本片不改二进制、
不再分发、无秘密/服务的有限工具诊断核对；没有把报告或根许可当所有嵌入
内容的独立认证，没有进行全量传递漏洞扫描。PGP 未验及 advisory 冲突保持。

执行配方只准各一次固定 java -version、/bin/sh kc.sh --version，30s/64KiB
输出硬界限、heap 512MiB/metaspace 256MiB、独立进程组、私有 Java home/tmp/
错误文件、最小环境、禁 attach/perfdata/dump。wrapper 原样保留的子进程 wait/
内置 exec 受同一预算；不手动重试/build/start。预先 snapshot 和运行后逐项比
发行字节/模式/新增项、检查组为空。有限 TCP listener 采样不是 OS 网络隔离。

两路独立执行前复核通过后，实际各执行一次，结果如下；预期来自原锁与发行包
version.txt/JDK release，不根据新输出反推期待。

| 命令 | 实际输出的版本 | 退出/耗时 |
|---|---|---|
| 自有 java -version | OpenJDK 21.0.13；Temurin-21.0.13+9，build 21.0.13+9-LTS | 0 / 0.770s |
| 自有 /bin/sh kc.sh --version | Keycloak 26.8.1；JVM 21.0.13+9-LTS、aarch64 | 0 / 0.338s |

两次退出后各核发行文件集合/字节/模式均相同、所属进程组为空，私有 run 无文件。
每条命令仅一份有限 TCP listener 样本、均未见监听；Keycloak 样本只捕获当时
shell，不能证明覆盖后来 Java 的全部生命周期、没有短暂 socket 或 OS 网络隔离。
原工具后验及 r31/r30 当前/分别仅包无 Git accepted、122/17/56 保护集继续通过。

实际结果的独立验收状态由审查记录管理；未启动服务、配置 realm/client/用户/秘密或接 IdP/DB，
未改变系统 Java/PATH/keyring/原 Contract 工具。版本诊断不产生 source trust、
Lineage/BP03 权限、current policy 或 A/B 披露结论，也不准服务器后继自动继承。

## 更新、退出与后继

季度 JDK 安全版、Keycloak patch/安全公告或环境/CPU/OS 变化先重评 exact lock 和
兼容/许可/安全输入，不跟随 latest 自动更新。未知来源/摘要漂移即停，不以缓存
重签或降级恢复。未来有实际数据时升级遵守官方 migration/备份/回滚要求；本片
无 realm/DB，不能用重新解压代替数据迁移/副作用收敛。

退出只在确认本任务进程结束后处理确切自有 cache/probe；不卸载系统 Java 或
删除其它任务资料。下一服务切片仍须独立计划、版本/配置/身份/授权/当前来源、
监听/生命周期与秘密清理验证；版本探测不产生原 Lineage/BP03 领域事实。
