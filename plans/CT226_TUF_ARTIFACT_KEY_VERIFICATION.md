# CT226 单一 artifact key 的 TUF 来源链核验

## 状态、现场与适用输入

`accepted / tuf-artifact-key-dated-observation-subset`。main、三棵树、实际
远端/权限和Darwin arm64已核，execution baseline只在任务上下文锁定；独立
topic，主会话唯一tracked writer。用户本轮明确授权提交、推送及PR直接合并/
同步/已合并分支清理，覆盖原人工合并限制；不改AGENTS、凭据、模型或外部设置。

[当前执行阻断](contract_foundation/COSIGN_VERIFIER_ADMISSION.md)与[实际文件绑定](contract_foundation/COSIGN_BINARY_BINDING.md)
为本片起点；原177-byte key仅固定HTTPS来源，未证明TUF/current。保留[完整r34
C1输入](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)及原来源未知不得授权边界。
本片是Repository软件供给诊断，不是Veronica身份/治理根、Contract/Gate或原
组织来源认证；不反向修补Blueprint。

## Scope、原始预期与有限选择

仅验证Sigstore目标`artifact.pub`，不扩为Cosign全部准入。先比较成熟候选：
Go TUF v2.4.2需另核Go SDK与构建链；Python TUF 7.0.1可复用既有锁定CPython
3.13.16制品/标准安装器，新增六包闭包较小。选Python官方参考实现及公开API，
不自制TUF、签名、canonical JSON、轮换或元数据缓存算法。

预期依据[Sigstore安装流程](https://docs.sigstore.dev/cosign/system_config/installation/)、
[TUF 1.0.37客户端流程](https://theupdateframework.github.io/specification/latest/)
及[Python TUF 7.0.1文档](https://theupdateframework.readthedocs.io/en/stable/)；
实际依赖源码/metadata按精确制品另锁，不用latest作执行输入。独立选择官方
安装页指定的root 10作为bootstrap，从固定官方root-signing源码取得原字节，
核直接HTTPS与Git blob字节一致后固定摘要。这是显式官方HTTPS引导信任选择，
**不是**证明首次签名仪式到root 10的密码学来源链；不从待验bundle反选根。

root 10已过期，只作起始信任材料。成熟实现必须验证逐版根更新的旧/新
阈值并最终到未过期根，随后核timestamp/snapshot/targets的签名、版本关系、
有效期及单一目标的长度/hash。实际诊断采用当前UTC，不回拨时钟或跳过expiry；
目标原字节还须等于原独立177-byte/SHA预期。仅核到来源链不等publisher key
的全域撤销/授权或Cosign完整发布认证。

## 依赖准入与执行边界

先固定tuf 7.0.1、securesystemslib 1.6.0（仅crypto extra）、urllib3 2.8.0、
cryptography 50.0.2、cffi 2.1.1、pycparser 3.12的Darwin arm64/GIL兼容wheel，
核原metadata、依赖/许可证/原NOTICE、实际大小/SHA/完整RECORD、来源、安全
线索和升级/退出。复用已锁CPython归档及installer 1.0.1，核原字节后仅在
新工具私有目录恢复实例；不触碰原Contract工具环境，不用解析器/构建钩子。

复用`tools/contract/setup.py`的标准下载、archive/wheel检查及installer入口，
新setup只作有限适配；不复制通用下载/认证/存储机制。静态核查可读新wheel
而不得导入其代码。**依赖前置与执行脚本的精确执行前双审未通过，不运行
新库、安装后的诊断或测试。**若前置不能闭合，停在可审查资料，不冒称执行。

补核wheel内声明闭包：cryptography的39个Rust组件（32公开crate、7本地
workspace）及OpenSSL 4.0.3保守全部纳入许可来源/安全审查，不凭build标签
剔除；保留CC0/Unicode/LLVM与cffi文件例外。声明superset不等精确实际编入
或完整分发权利。PyPI/wheel的Python约束若只顺序/空格不同，须证明同一
合取集合并分别保原文，不能降低约束或改原bootstrap检查。

前置通过后，只在自有新目录使用公开TUF服务、固定seed/目标与成熟Updater；
无凭据/原组织材料，环境清空、隔离Python、明确缓存/超时/长度界限。
使用既有credential-free 127.0.0.1:7890代理时只显式传该固定地址；否则
显式直连，不继承任意proxy/CA/credential环境，也不关闭TLS验证。macOS在
清空环境后自动加入的`__CF_USER_TEXT_ENCODING`仅允许当前UID及格式受限的
三段十六进制编码值，保持拒绝未知变量；此运行前事实先纳入计划再修适配。实现
薄包装及正常/错bootstrap/缺旧根阈值/过期最终根或timestamp/同大小篡改目标/
独立目标预期不符等失败验证。合成签名仓库仅测试夹具，不作为真实来源；
本地测试与真实公开服务分别记录，不由模拟推真实通过。

## 路径、所有权与Non-goals

白名单18路径（静态审查后增加伴随许可原文，执行前先更新本计划）：

- `STATUS.md`
- `plans/README.md`
- `plans/CT226_TUF_ARTIFACT_KEY_VERIFICATION.md`
- `plans/contract_foundation/TUF_ARTIFACT_KEY_VERIFICATION.md`
- `plans/contract_foundation/CT226_REVIEW.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `plans/contract_foundation/COSIGN_VERIFIER_ADMISSION.md`
- `tools/bao_probe/README.md`
- `tools/bao_probe/artifacts.lock.json`
- `tools/tuf_probe/.gitignore`
- `tools/tuf_probe/README.md`
- `tools/tuf_probe/requirements.lock`
- `tools/tuf_probe/setup.py`
- `tools/tuf_probe/probe.py`
- `tools/tuf_probe/tests/test_probe.py`
- `tools/tuf_probe/sigstore-seed-root.json`
- `tools/tuf_probe/THIRD_PARTY_LICENSES.md`

伴随许可原文由同一取证者独占写入，仅该新文件；主会话不并行修改它，
其余tracked仍由主会话独占。保守声明闭包的原文本/通知须自包含保存并在
恢复时随工具保留；不能只依赖被忽略的调查缓存或由根许可抹去原例外。
调查/过程记录只在`.checks/ct226-20261103/`，取得的wheel/runtime及新venv只在
新工具被忽略的artifacts/.venv目录；原环境/证据不改。许可证调查可委派只读，
不参与最终独立验收；两个reviewer不写tracked，可各用自有临时子目录验证并
清理。SDK/native代码执行只在前置通过后发生，不执行Cosign/help/version、
OpenBao/Go/Syft/server/原生诊断，不取token/委任或真实source。

原八资产/两公开根字节与预期signer不改；采集表只按实际结果把模糊单一
TUF布尔收敛为有bootstrap/时间/目标范围的记录，明确trusted_root.json尚未
验证及其它许可/安全/TLog/SCT/keyless/执行前置。不得把单目标通过称全根/
完整发布或工具准入。不改旧代码/Contract/三Schema/32CSV/C1/CT215/Blueprint。

## 验证、双审与交付

执行前核包闭包/字节/源许可/安全/无启动钩子与受控恢复；两名未参与设计
实施者先据原规范/要求列正常、边界、失败预期，再审精确执行候选，必要
finding未闭不得使用SDK。通过后执行有界真实读取与定向反例，核失败原因
确属目标守卫，不以下载/参数错误冒充签名或expiry拒绝；不自测出成功规则。

核18路径、UTF8-LF（原seed无末LF按锁原样保留）/非软链、本地链接、Git diff/show --check及旧tracked保护。
旧50+50/4仅按33输入/原无Git导出未变复用，SDK新验证另记；不重跑无关suite。
实现后精确双审，未变字节证据按覆盖复用，管理收尾再核最终组合；最多两轮
集中返修。沿用已确认的actual model metadata不可见限制，不称跨模型盲审。

按新head核自动审查；配额/服务失败或空值不记通过，独立审查仅支持本片
Repository交付，不代平台/工具全面准入。推送核实际远端topic一致，按本轮
明确授权使用标准PR合并；有强制检查阻断则停，不改保护或买额度绕过。
合并树须与已审树相同，最终核main/实际远端一致并清理精确已合并分支。

## 当前验证与审查结论

专用环境恢复/六包及伴随许可复制、14项定向测试和一次真实TUF读取通过；
2026-11-03更新root10→16，metadata16/824/166/14与原177-byte目标已核。
18路径/1,081本地链接/2,553保护与32原CSV保持；旧50+50/4只按两树各33
输入未变复用。执行前/后精确独立双审均各0/0/0；资源子树P2经一轮集中
修复关闭，另外两项运行调试（根过期测试时序/自动CF键）各经精确差异双审
后才使用。本片accepted仅此Repository时间点交付，工具/平台整体未准入。
最终组合、新head自动检查、推送及实际同步按Git/PR现场另核，不提前记通过。

## 停止条件、Rollback、偏差与剩余风险

输入/Scope/验证实变先停并更新计划。依赖来源/许可/安全未闭、seed或包字节
漂移、根/元数据/目标失败却被放行、实际资料已过期、环境/缓存越界、候选
被执行、资源/外部副作用不明或必要finding未闭均停受影响后继并保留现场。
不降算法/阈值、忽略expiry、回拨真实服务时钟或回退旧key来制造通过。

Rollback用新显式提交/切片，不重写共享历史或清用户工作。已记录CF运行前提与测试时序修正，未扩大目标或权威；
即使单目标成功，bootstrap仪式来源证明、trusted_root.json、透明日志/SCT/
keyless、实际许可/安全适用性与Veronica原组织/current仍分别保持未证。
