# CT252 MacGPG版本化渠道、独立身份与维护前置

## Scope、输入、状态与所有权

`accepted / macgpg-distribution-static-preflight`。主writer独占九文档，
两位未参与设计/实施者独立审精确candidate。依据
[成熟OpenPGP前置](../tools/sigstore_probe/OPENPGP_ENTRY_SUPPLY.md)、
[原Google根边界](../tools/sigstore_probe/GO_ASC_TRUST.md)及
[r34/C1](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。
有限目标：沿MacGPG原Readme所指官方站核版本化发行与维护声明，
区分Suite/Beta/Hotfix/Oldies和MacGPG组件；先核候选外发行公钥、
Apple团队身份声明和当前维护依据，再判断是否有条件进入精确制品/
运行隔离。官方当前页为2026.1/3633n候选声明，不自动换成别的
版本或把旧MacGPG2.2.45源码当本版实际组件。

身份辅助只选GPGTools/GPGKeychainAccess固定原commit
5628953be1eec08bb7a53644f6bdb7f0d99657fc的Xcode团队声明及必要
commit/tree/blob；不使用第三方安装脚本/榜单作根。Google发行根、
GPGTools发行根与Apple团队分别治理。原维护表若显示EOL，不能由
旧LTS字样或新Suite包装反推已修复/有ELTS；精确适用维护未知仍关闭。

## Non-goals、所有权与白名单

不安装、执行、import、构建或运行任何新候选/Go/GPG/gpgv/sqv/SDK，
含version/dry-run；不解析OpenPGP、导入key/验.asc、生成私钥或签名。
本片只读官方文本、必要原源码/身份声明和旁签名/公钥外层材料；
**不获取DMG/installer/完整源包，不挂载/展开payload或启动辅助程序**。
实际发行身份/current/完整许可安全与运行隔离未闭就保留精确制品
待办，不用未准入的GPG验其自身，亦不自编OpenPGP/DMG解析器。
不改AGENTS/环境/缓存/Keychain/凭据、七保护资产/五false、原Go材料/
模块/测试、Blueprint/Contract/机器/CSV/C1。

九白名单：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/CT252_REVIEW.md、
plans/contract_foundation/SOURCE_INPUTS.md、
plans/contract_foundation/CONTRACT_CLOSEOUT.md、
tools/sigstore_probe/README.md、tools/sigstore_probe/OPENPGP_ENTRY_SUPPLY.md、
tools/sigstore_probe/MACGPG_DISTRIBUTION_PREFLIGHT.md。
恢复/必要证据仅.checks/ct252-20261105；Git/会话/发布流水不写入
tracked项目含义。外部资料只核工具，不成为Veronica架构或权威。

## 取证与验证

优先官方网页/原GitHub连接器。网页工具保存的是带来源的必要观察/
节选，不冒称原HTTP HTML；各页只保必要段落，不复制无关日志。
原Git源以固定commit/tree/blob和大小/SHA保存普通0400数据，单件
1MiB、最多16件/总8MiB。旁签名/公钥仅文本读取，最多各64KiB；
外层不等内部钥/签名/current认证。当前直接curl官方主站TLS失败
收据复用本次结果，不重试/改TLS/代理或凭据；不跟随未知下载位置。

验证至少Git diff/show --check、九路径格式/真实链接、固定原对象
关系、官方版本化URL/摘要/日期/频道一致及覆盖限制、候选外团队与
公钥预期/适用委任、官方EOL与厂商维护边界、运行隔离停止点和
精确独立双审。只用既有系统Python标准库/Git静态读，不加载新代码。
旧供给/测试/七保护资产无改动或外部变化信号时直接复用，按实际
差异证明范围不涉及它们，不为证明没变化重读全套或反复算摘要。

## 停止条件、Rollback、偏差与风险

任何版本/来源不符、资源超限、未知发行身份/current、ELTS/实际
组件/完整许可安全/隔离均停止受影响获取或运行；范围实变先更新
计划，不自行升级版本或增加DMG读取。Rollback用新显式提交/独立
切片，不重写共享历史或用户工作。有限静态accepted
不认证本版Suite/MacGPG/Go，不开放安装执行或提高平台成熟度。
命令/审查结束后清理本任务明确无用中转，必要来源、失败收据与
恢复记录保留；共享/用户缓存不动。

## 已记录偏差与纠正边界

独立审查中发生一次超范围DMG链接读取尝试，web工具因不支持
application/x-apple-diskimage而拒绝；未取得或保存制品字节，未
挂载/展开或执行。底层HTTP方法及传输量未暴露，不再声明全片
DMG GET=0。相关网络操作已结束，已停止后续读取；不追认其为
供给准入或继续取包的授权。该偏差不改变当前安装执行关闭，
修正的访问/定位表述须独立双审后再发布。

## 当前验证状态

九文档路径/格式/链接与Git检查通过；五原件113135 bytes/0400、
两原树/两源blob/一签名commit内容哈希及四处团队声明一致，十二项
有来源网页观察与原HTTP/认证/current的区别已核。旧源/七保护资产/
五false与此前24、50+50/四拒绝按未受影响的有效证据复用，没有
重跑旧suite或旧原件哈希。修正后的实质独立双审均P1/P2/P3=0/0/0。
访问偏差及不追认边界已记录并增量复核；有限交付已提交。必要原件/
观察/失败收据/恢复保留，无已识别的无用中转或任务缓存。安装执行
及精确制品后继保持关闭，不提高平台成熟度。
