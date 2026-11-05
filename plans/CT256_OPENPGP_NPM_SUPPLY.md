# CT256 固定 OpenPGP npm 包供给与成熟 registry 入口

## Scope、状态、输入与所有权

`accepted / openpgp-npm-quarantined-supply`。主会话独占九文档；两位
未参与设计/实施者按原需求导出正常、边界和失败预期后，只读审精确候选。
依据[路线复选](../tools/sigstore_probe/OPENPGP_ROUTE_RESELECTION.md)、
[reader用途](contract_foundation/TOOLCHAIN_ADMISSION.md)和
[r34/C1](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。外部候选不定义领域权威。

只取得原已固定的openpgp6.3.2单一npm tgz，核压缩字节/SRI、完整成员及
Node ESM入口/伴随资源、可见嵌入代码/许可和源关联边界。复用已有版本、
原tag/源码、5275-byte metadata及独立key声明，不刷新版本或重查MacGPG。
原metadata声明43成员、unpackedSize17421480，但不是实际清单/压缩大小。
唯一URL https://registry.npmjs.org/openpgp/-/openpgp-6.3.2.tgz；
SRI `sha512-wcZTzHz41LV8Y48zH/JlD1JT8YdNmpWOuMAjQ/podvvCwsjBEU37K3znJh4UQcj3hksE5z9TzvhbUbwzsGvlLQ==`，
SHA1 `b279c6b8380e605c3cd53766062ea14d1f254787`。

比较成熟npm CLI audit入口、其固定pacote registry入口与自制验签的取舍。
新源码限npm CLI12.2.2原tag/commit/tree及必要vendor/调用源，实际pacote
版本按原源码核定；另取OpenPGP.js固定5f33328a3b601fb9c9dce310d1ecc137db0dbc75
的package-lock/blob6b8f078821ad7f25da1cea9475ba0a8402c92a36作嵌入声明对照。
只静态核参数、签名/根来源、失败/缺签/时间语义和网络/安装副作用，
不安装/运行成熟候选或执行ECDSA/PGP。有限供给不是完整许可/安全、独立
发行身份、producer或Node运行准入；Go证书与.asc不读取或验签。

## 白名单与 Non-goals

九文档：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/CT256_REVIEW.md、
plans/contract_foundation/SOURCE_INPUTS.md、
plans/contract_foundation/CONTRACT_CLOSEOUT.md、tools/sigstore_probe/README.md、
tools/sigstore_probe/OPENPGP_ROUTE_RESELECTION.md、tools/sigstore_probe/OPENPGP_NPM_SUPPLY.md。
原件/收据/恢复/私有一次性数据检查限.checks/ct256-20261105，保存0400数据。
主会话独占写入；reviewer不联网/下载/写入、不执行作者脚本/候选/密码或再委派。

不取其它npm包、Node/JDK/Go/runtime/installer或CLI完整发行包，不运行
Node/npm/npx/JS/Java/Go/SDK、build/postinstall/原测试/版本探针，不建node_modules、
keyring或新runtime。不自制TAR/JS/OpenPGP/密码解析器或通用registry验证器。
不改AGENTS、系统/代理/TLS/凭据/信任/权限/共享缓存、七保护资产/五false、
旧程序/测试/锁、Blueprint/Contract/C1/机器/CSV；不联系厂商/登录私有服务。
不把source map、lockfile、SRI、registry keyid/签名存在或GitHub verified
当实际构建/维护者/current认证，不把任一成功/缺签通过冒充完整接受。

## 获取、数据处理与验证

唯一tgz用系统curl首项-q/默认TLS、明确PATH/LC_ALL、stdin关闭、不跟
跳转，连接10秒/总30秒、压缩上限16MiB；父等待35秒后TERM/KILL并确认结束。
同政策一次窄传输重试；源/路径/重定向/认证/摘要/大小不符即停。
固定Git文本/metadata最多40份、各2MiB/共12MiB，按内容关系保存；旧相同
blob复用，不取全部node_modules或嵌入包。官方网页只记来源观察，不冒称wire。

比较系统tar/npm安装与既有标准库方式：选既有准入CPython3.13.16标准库
gzip/tarfile有界流读，不用extract/解引用，不执行包。复用已有效的runtime
来源/漂移证据，只有相关变化信号才补查；解释器只作数据工具，非新候选
准入。用tools/contract/.venv/bin/python3，-I/-S/-B及本任务新建空
-X pycache_prefix避开旧未信任cache；不import第三方crypto或已有探针。

压缩摘要/SRI先对原预期，再读TAR。包括header/padding在内的解压流上限
64MiB，最多128成员；普通文件各8MiB、总32MiB，仅package/规范唯一
相对路径的普通文件/目录，拒绝绝对/反斜杠/..、重复、链接/特殊类型、
危险PAX覆盖或超限。只流读/计数/哈希，完整清单记录名称、类型、mode、
大小/SHA；不按归档路径写文件。限定最多8份必要package/许可/Node入口/
map/资源为平面0400证据，各8MiB/共24MiB，不建立可运行包目录。
source map用标准JSON读，sources/content至多2048项、单项1MiB/总32MiB；
不eval JS/WASM或将声明列表当完整可达/独立构建证明。对照固定lock版本/
许可声明及已有选读源blob时，只补新关联，不重哈希旧全量。

验证含标准Git diff --check、九路径/新增链接/UTF8-LF、下载原件与SRI、
TAR完整计数/边界及必要拒绝反例、原源码关系/metadata、实际成员与入口/
资源/嵌入声明和许可缺口、成熟registry入口的正常/边界/失败政策、精确双审。
新一次性检查只用标准库，预期来自原metadata/计划/规范路径政策；不跑
候选测试。旧24/50+50/四拒绝及raw/七保护/五false按未受影响范围复用。

## 停止条件、Rollback、偏差与风险

输入/Scope/限额/验证实变先停更新计划。SRI/来源漂移、危险成员/资源
超限、独立信任/运行前置失败或必要finding未闭时，停止受影响后继。
可交付实际隔离供给/静态接口与明确缺口，不提高Contract/Gate成熟度。
registry签名验证、完整许可安全和Node独立供给/当前维护/OS隔离未闭时，
安装执行/五false保持关闭，不先安装来满足验签命令的前置。

Rollback用新显式提交，不重写共享历史/用户工作。原源commit API为unsigned且未给raw payload，只报告ref/API定位及tree/blob原生关系；不补猜身份/认证。
确认命令/审查停写后，清理本片自有无用partial/空cache/合成反例产物，
保留唯一实际包、必要源/原件/库存/失败收据和恢复证据；不动旧/共享缓存。

## 当前结果与未闭义务

单tgz实际4500591 bytes，SRI与原预期相同，43普通成员/17421480 bytes；
完整流17456640 bytes。五平面数据和map124项/五原源片段已核；八包仅
固定lock版本/许可声明，未认证嵌入版本或完整许可/构建。
24固定源682843 bytes，15tree/16blob原生关系已核；成熟入口限定
pacote22.0.1公开manifest，npm12.2.2调用/TUF5 keys与失败/副作用已核。
3正常/17拒绝数据守卫通过；候选/SDK/TUF/密码没有执行。
九文档/16新增本地链接、实际单包/SRI/43成员及24固定源关系定向验证通过；
3正常/17拒绝数据守卫通过。实质独立双审均P1/P2/P3=0/0/0，
无未关闭必要finding；旧检查按未影响范围复用，不重复旧全量。
有限accepted仅覆盖隔离供给/静态入口，不等完整许可、安全、独立
认证/current或运行准入，安装执行与五false保持关闭。

后继优先独立TUF registry钥root/target/current与成熟客户端精确准入；
另须完整许可安全/producer和Node受维护独立供给/隔离，未知继续关闭。
详见[当前核定](../tools/sigstore_probe/OPENPGP_NPM_SUPPLY.md)。
