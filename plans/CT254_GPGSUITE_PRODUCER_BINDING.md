# CT254 Suite3633n的manifest与producer绑定

## Scope、输入、状态与所有权

`blocked / original-producer-evidence-required`。主writer独占九文档；两位
未参与设计/实施者独立审精确candidate。依据
[组件/对应源前置](../tools/sigstore_probe/MACGPG_COMPONENT_SOURCE_PREFLIGHT.md)、
[发行身份/维护前置](../tools/sigstore_probe/MACGPG_DISTRIBUTION_PREFLIGHT.md)及
[r34/C1](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。

目标是本版Suite2026.1/3633n的原manifest/producer输入到实际MacGPG、
native、对应源与维护覆盖的绑定；缺原输入时不能仅接受静态分支
线索来宣布目标完成。复用原13行/补丁/核心上游与已查旧Installer，
不重查3633/2026.1默认分支空结果或旧CI。

新查仅所见公开部署/更新入口：Libmacgpg固定
8e1ef2f1e551bdce22ef87636ffaf11c3081dda7的GPGUpdateController.m，
GPGPreferences固定2960a7a76ae7a169e07fc7677271f455b1fce870的
Info.plist/GPGReportController.m及必要原commit/tree/LICENSE。
沿原Info.plist已声明的三个appcast XML核是否提供本版输入；它们
可能只是Preferences更新通道，不把更新目录当producer或Suite清单。
公开代码/仓库查询是有界观察，404/无结果不证明私有资料不存在。

## Non-goals、白名单与所有权

不访问/点击DMG、installer、源tar/CI artifact，不挂载/展开payload、
安装/import/构建或执行任何候选/Go/GPG/SDK，含version/dry-run。
不运行Updater或读取本机已安装GPG组件，不提交机器信息/遥测，
不改代理/TLS/凭据、登录私有服务、请求厂商/发邮件或购买支持。
不自造manifest/attestation/producer记录、密码或DMG解析器，不换
版本求通过，不把Repo双审变成平台Gate。审查者只读本地既有证据，
不得任何web/网络/下载动作。

九白名单：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/CT254_REVIEW.md、
plans/contract_foundation/SOURCE_INPUTS.md、
plans/contract_foundation/CONTRACT_CLOSEOUT.md、
tools/sigstore_probe/README.md、tools/sigstore_probe/MACGPG_COMPONENT_SOURCE_PREFLIGHT.md、
tools/sigstore_probe/GPGSUITE_PRODUCER_BINDING.md。
唯一必要恢复/原件位置.checks/ct254-20261105。Git/会话/发布流水只
留该处；不改AGENTS/环境/缓存/Keychain/七保护资产/五false、原Go/
模块/测试、Blueprint/Contract/机器/CSV/C1。外部源不定义Veronica权威。

## 取证、验证与停止条件

固定原GitHub文本/JSON，单件1MiB、最多20件/总4MiB，普通0400数据，
保存大小/SHA和内容关系；相同blob复用原件。网页仅必要来源观察，
不冒称原HTTP或独立current。appcast只读原明确URL，不跟随其中
链接/跳转、不附带机器/用户参数或认证。新host必要GET只用系统
curl首项-q/默认TLS、PATH/LC_ALL环境，连接10秒/总20秒、1MiB上限，
父等待25秒后收束确认结束；只写本任务独占目录。主站旧TLS失败
直接复用，不重试。私有/登录/错误类型/未知源/超限立即停，不绕过。

至少Git diff/show --check、九路径/新增格式及链接、新源原生Git
内容关系、更新/诊断字段与原manifest/producer区别、实际输入是否
覆盖本版subject/成员/源码/补丁/构建和维护、精确独立双审。只用
既有系统Python标准库/Git静态读，不加载新代码。旧raw/保护/五false
及24、50+50/四拒绝在无相关变化信号时直接复用，不重复全量检查。

若仍缺本版原manifest/producer、真实组件/对应源/适用维护或独立
发行认证，标记本片目标blocked并记录具体恢复输入，停止后继获取、
安装执行和自动追加同义调查；可验证/双审/提交发布受阻记录，不
把记录发布称绑定目标通过。Scope/输入实变先停并更新计划。

## Rollback、偏差与风险

Rollback用新显式提交/独立切片，不重写共享历史或用户工作。
无已知偏差；原前片访问偏差只保原范围，不追认新授权。五false和
安装执行关闭，缺口不提高Contract/平台成熟度。命令/审查结束后
清理明确无用自有中转，必要原件/失败收据/恢复保留，共享缓存不动。

## 当前受阻与恢复条件

有界原源/更新入口查验后，仍未取得本版manifest/producer输入。
旧plist为AUTOFILL、更新方法启动本机应用、诊断收集已安装字段，
不能替3633n实际组件/对应源/补丁维护绑定；命名nightly XML请求
返回404，其它读取错误/查询无结果不证明资料不存在。目标受阻，
仅受阻记录可继续验证/双审/提交发布，不将发布记为目标通过。
恢复需[当前缺失材料](../tools/sigstore_probe/GPGSUITE_PRODUCER_BINDING.md)
所列本版原输入或另行明确的新取证范围；无新输入不自动重复调查。

## 受阻记录验证与审查

受阻记录九文档/14新增或变更链接、十一原件/新源关系等定向验证通过，
独立实质双审均P1/P2/P3=0/0/0；旧检查按未受影响范围复用。
目标仍blocked，不把记录验证/双审/发布记为绑定通过。
