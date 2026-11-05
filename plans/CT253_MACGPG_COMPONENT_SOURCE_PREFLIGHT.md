# CT253 Suite3633n的MacGPG组件、对应源与维护核定

## Scope、输入、状态与所有权

`accepted / macgpg-component-source-static-preflight`。主writer独占
九文档，两位未参与设计/实施者独立审精确candidate。依据
[发行/维护前置](../tools/sigstore_probe/MACGPG_DISTRIBUTION_PREFLIGHT.md)、
[成熟入口](../tools/sigstore_probe/OPENPGP_ENTRY_SUPPLY.md)及
[r34/C1](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。

目标仍是Suite2026.1/3633n的实际MacGPG/必要native版本、对应源与
维护覆盖；不把分支头或声明当制品内证据。当前发现MacGPG2的
gnupg-2.5.x原分支固定6ffa4e40233a7a15eb0b4c91c2a1337f7ac1764c，
声明GnuPG2.5.19及新依赖；有限选读该树libs.json/create_gpg.sh/
.gitlab-ci.yml、必要patch清单/原补丁与CI直接声明。原dev旧源复用。

另选GPGTools_Installer固定dev28e22e90ccf47ddd74165275be8ff36fd42905ee
的版本/组件包装输入，必要时核stable-release-test642aca20b67ae464b523431c87d7776edffedb79
原版本声明；公开分支/tag查询只作查找范围，不证明穷尽或不存在。
对新声明的GnuPG2.5.19/libgcrypt1.12.2锁原上游tag→commit/tree和
必要原README/NEWS/条款，核发布源定位/补丁和适用维护；其它native
仅精确声明库存，不把tar摘要、分支名或新Suite日期当实际供给/维护。

## Non-goals与白名单

不获取/点击DMG、installer、完整源包/二进制或CI artifact，不挂载、
展开payload、安装、执行、import、构建或运行新候选/Go/GPG/SDK，
含version/dry-run。不解析OpenPGP/验.sig/自签或改信任根；不发送
厂商邮件/请求、购买ELTS或自编DMG/crypto解析器，不自动换版本。
公有元数据/源若不足以绑定3633n，就记录确切缺口而不反推实际版本。
不改AGENTS/环境/缓存/Keychain/凭据、七保护资产/五false、原Go/
模块/测试、Blueprint/Contract/机器/CSV/C1。原维护/发行网页按有效
证据复用；新查仅对应版本的原厂release/security说明，不重复旧调查。

九白名单：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/CT253_REVIEW.md、
plans/contract_foundation/SOURCE_INPUTS.md、
plans/contract_foundation/CONTRACT_CLOSEOUT.md、
tools/sigstore_probe/README.md、tools/sigstore_probe/MACGPG_DISTRIBUTION_PREFLIGHT.md、
tools/sigstore_probe/MACGPG_COMPONENT_SOURCE_PREFLIGHT.md。
必要恢复/原件仅.checks/ct253-20261105；Git/会话/发布流水不写tracked
项目含义。外部源只核工具，不定义Veronica架构或权威。

## 取证、验证与停止条件

优先原GitHub连接器固定commit/tree/blob，必要原厂网页仅文本；
每源件1MiB、最多40件/总16MiB，普通0400数据、来源/大小/SHA与
Git内容关系。相同blob可直接复用已有原件，不重新获取。CI引用
的公开原文本最多补两件；私有/未知服务、登录、可执行artifact或
下载位置不跟随。网页保存有来源观察，不冒称HTTP wire或current。
只用现有系统Python标准库/Git静态读，不加载或执行新代码。

至少Git diff/show --check、九路径/格式/真实链接、新原对象/声明
一致、旧/新分支及Suite绑定区别、补丁/CI外部输入、原上游源定位/
许可和维护范围、精确独立双审。旧raw/保护资产/五false及旧24、
50+50/四拒绝无相关变化信号时直接复用，只按实际差异核影响，不
重复全量读/哈希/测试。维护活跃分支不等旧patch版本当前，原源
内容哈希不等tar包或二进制来源认证，不实现自定义依赖图解析器。

范围/版本实变先停并改计划；版本/来源不符、超限、未闭对应源/
实际组件/适用维护/独立认证/完整许可安全/隔离均停止后继获取和
安装执行。审查者只读既有证据，不进行web/下载链接操作。

## Rollback、偏差与风险

Rollback用新显式提交/独立切片，不重写共享历史或用户工作。
无已知偏差；前片访问偏差及停止边界按原范围保留，不追认授权。
有限静态accepted不认证3633n/MacGPG/Go，不开放安装执行或提高
平台成熟度。命令/审查结束后清理明确无用的自有中转，保留必要
原件、失败收据与恢复，用户/共享缓存不动。

## 当前验证状态

九文档/新增或变更13本地链接、40原件461039 bytes/0400、十二树/
十六源blob/五原提交/两tag内容关系、十三行库存与补丁/维护边界
定向核对通过，实质独立双审均P1/P2/P3=0/0/0。网页公告只按有
来源观察核，不冒称独立实时重读/原HTTP认证。旧raw、七保护资产/
五false及旧24、50+50/四拒绝按未受影响证据复用，没有重跑旧全量。
有限交付已提交，无已知范围偏差；没有新增制品链接读取或候选/
密码执行。必要原件/来源观察/验证及恢复保留，无已识别的无用
中转或任务缓存；实际Suite组件/对应源/适用维护与运行仍未闭合。
