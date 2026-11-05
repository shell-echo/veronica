# CT255 成熟 OpenPGP 验证器路线复选

## Scope、状态、输入与所有权

`accepted / openpgp-route-reselection`。主会话独占九文档；两位未参与
设计/实施者先从需求推导正常、边界和失败预期，再只读审精确候选。
目标是为固定 Go 旁签名选择可逐步闭合供给、维护和独立信任前置的成熟
OpenPGP 路线；本片完成比较及单一后继的有限静态核定，不承诺本片完成
全部发行认证或运行准入。

输入：[已有成熟入口](../tools/sigstore_probe/OPENPGP_ENTRY_SUPPLY.md)、
[PGPy 拒绝及 Go 前置](../tools/sigstore_probe/GO_AUTH_MODULE_GRAPH_PREFLIGHT.md)、
[既有 Google 根声明](../tools/sigstore_probe/GO_ASC_TRUST.md)、
[reader 用途](contract_foundation/TOOLCHAIN_ADMISSION.md)和
[r34/C1 边界](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。
MacGPG 本版原 producer 缺口、PGPy0.6.0拒绝及 sqv1.5.0停点按有效证据
复用，不重查其网页/分支/包。旧 Go archive、.asc、公钥与源码关系只复用，
不解析或验签。外部源仅作工具候选，不定义 Veronica 领域权威。

新比较限 OpenPGP.js6.3.2 与 PGPainless2.0.4 两个原发布版本：
核版本化原 tag/commit/tree、README/许可/发布与依赖声明、公开 detached
验证和证书治理接口、适用维护/安全原记录及独立供给信任入口。
最多深入一条路线；选择依据是入口满足任务、版本化供给有可核边、
维护可定位、独立信任不从待验件反选，且无需先运行未认证 Go。
若均不可行，如实受阻，不靠自制密码/解析器或放宽条件取得成功。

## 白名单与 Non-goals

九文档：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/CT255_REVIEW.md、
plans/contract_foundation/SOURCE_INPUTS.md、
plans/contract_foundation/CONTRACT_CLOSEOUT.md、
tools/sigstore_probe/README.md、tools/sigstore_probe/OPENPGP_ENTRY_SUPPLY.md、
tools/sigstore_probe/OPENPGP_ROUTE_RESELECTION.md。
原件/恢复/验证/发布记录仅 .checks/ct255-20261105，普通0400数据。

不下载候选 tgz/JAR/installer、完整源包或 CI artifact，不安装/import/
执行 Node/npm/npx/Java/Gradle/Rust/Go/GPG/SDK 或候选（含 version/dry-run），
不调用已有 App/浏览器 runtime 探测或载入模块。不建 keyring/信任库，
不运行 build/postinstall/workflow、不联系厂商、不登录私有服务/采集
机器资料，不改系统/凭据/TLS/代理/缓存、AGENTS、七保护资产/五false、
旧程序/测试/锁、Blueprint/Contract/机器/C1/CSV。
不将 SRI、tag、GitHub verified、registry 签名声明或存在 provenance
当已认证发布者、build/current；不将文档/单个 API 成功当完整运行证明。

## 有界获取与验证

官方网页用于来源观察；只依赖原维护者/registry官方材料，不把工具错误
当原站状态。GitHub 仅只读固定版本的元数据/选读文本，保存原 UTF8
与大小/SHA/native Git关系，不执行内容。新原件最多48、各2MiB/共12MiB。
可沿明确原声明读取 registry.npmjs.org 的固定版本 JSON、签名 key JSON
和该版 attestation JSON；Maven 仅 repo.maven.apache.org 的该版 POM/
摘要/旁签文本。域名/路径漂移、登录/跳转或超限即停，不跟包/下载地址。
必要系统 curl 使用首项-q、默认TLS、显式PATH/LC_ALL、stdin关闭、
不跟重定向，连接10秒/总20秒/2MiB；父等待25秒后收束并确认结束。
一次传输失败可同政策窄重试；不原样重试已知旧失败。

验证至少包含 Git diff --check、九路径/新增格式和链接、原版本→
commit/tree/blob关系、包metadata与固定原源/发布动作的可证联系、
detached/主指纹/子钥绑定/过期撤销/时间/算法与current边界、维护和
升级退出、源码/构建/完整依赖/运行隔离各自缺口及精确独立双审。
只用既有系统 Python 标准库/Git静态读；不运行新工具或作者测试脚本。
旧 raw/七保护资产/五false/24及50+50/四拒绝按无受影响差异直接复用，
不重哈希或重跑旧全量。reviewer只读本地材料，不联网/下载/写入或再委派。

## 停止条件、Rollback、偏差与剩余风险

输入/Scope/验证实变先停并更新计划。固定版本或源不符、关键原件缺失、
超限、信任循环、维护不可证、必要finding未闭或需执行才能确定时，停止
受影响正向结论；可交付明确比较/拒绝和原证据，不能宣称整条准入闭合。
本片有限静态 accepted 不解锁获取未列制品、安装/执行或提高平台成熟度。
源码/API/包/运行时/OS/发行身份/当前性必须分别验收。

Rollback 使用新显式提交，不重写共享历史或用户工作。当前无已知偏差；
全部命令/审查结束后只清理明确自有且无用的中转，原件/失败收据/
恢复证据保留，不清理用户或共享缓存。

## 当前静态结果

固定版本与npm/Maven原metadata支持比较，选择OpenPGP.js6.3.2 Node ESM
作唯一后继。41原件/头、23tree/21blob/两commit/两tag内容关系已核，
不等密码认证。普通依赖为空仍有嵌入依赖；registry keyid与公钥字节摘要
分别记录，签名时点治理不替代当前状态。实际包/独立信任与运行未闭，
安装执行/五false保持。

## 有限交付与审查结论

九文档/15新增本地链接及41原件/新源关系定向核对通过，独立实质
双审均P1/P2/P3=0/0/0；旧证据按未受影响范围复用，无候选或密码
执行。有限accepted仅指路线比较/静态核定，供给、认证、维护适用及
运行未闭，安装执行/五false保持关闭。
