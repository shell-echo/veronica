# CT228 Cosign 本地 blob 验证的有限安全适用性核定

## 状态、范围与适用输入

`accepted / cosign-blob-source-conditions-subset`。已核main/实际远端、干净三棵树，
execution baseline仅在任务上下文锁定；独立topic，主会话唯一tracked writer。
沿用本次提交/推送/处理PR授权，不改AGENTS、模型、凭据、保护或付费设置。

起点为[Cosign执行阻断](contract_foundation/COSIGN_VERIFIER_ADMISSION.md)、
[实际候选字节](contract_foundation/COSIGN_BINARY_BINDING.md)及[两目标来源的各自时间点](contract_foundation/TRUSTED_ROOT_TUF_VERIFICATION.md)。
领域约束保留[完整r34 C1输入](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)：软件
供给核查不提供原组织身份/治理/current，未知不授权，不反向定义Contract。

本片只核Cosign v3.1.4 Darwin arm64原SBOM已匹配的四组件/五通告：ACR
credential helper、chi、x/crypto openpgp及x/net HTML两项。目的为把模块
版本匹配推进到具体原谓词、拟用入口/初始化/调用条件、剩余实际制品证明
与恢复条件，不冒称全量漏洞扫描、全部CLI安全或执行准入。原快照版本与
当前主源分开；published/modified占位不冒称有效发布时间或漏洞不存在。

## 输入与有限方法

拟用边界为现代本地bundle、显式本地trusted-root、独立identity/issuer、
本地blob、SHA-256与离线验证，不使用registry/KMS/PGP/HTML服务端。此处只是
待实现命令的约束候选；须从原CLI注册、默认值、父hook、包init与实际调用
复核，不能凭意图判不可达，也不能把攻击者输入自动改成这些安全条件。

读取固定Cosign发布源码、原SBOM精确模块版本/修复/通告及必要直接依赖；
公开材料只作软件审计来源，不成为Veronica领域authority。只读分析源文本、
原声明与现有隔离候选（可用既有系统静态工具），不导入/编译/执行外部代码。
比较成熟govulncheck二进制/源码分析、OSV模块扫描与人工原来源核查：OSV
匹配不判调用；govulncheck需另行工具供给准入且二进制模式仍非完整运行
可达性证明。本片选有界原来源审计，不自制通用Go buildinfo/调用图/漏洞
扫描器，不以工具尚未准入为由复制成熟机制。

必须区分：原模块受影响、声明源码中拟用分支、实际candidate包含/调用、
环境/输入约束是否已实施。命中源函数可确认版本风险；源码路径未调用或
系统strings未检出不足以证明实际制品不可达。无法跨过该边界时保留未知，
具体指出尚需原build/source绑定、成熟静态证据或受控执行前置，不放宽守卫。

## 所有权、白名单与Non-goals

仅10个tracked路径，由主会话独占写入：

- `STATUS.md`
- `plans/README.md`
- `plans/CT228_COSIGN_SECURITY_APPLICABILITY.md`
- `plans/contract_foundation/COSIGN_BLOB_SECURITY_APPLICABILITY.md`
- `plans/contract_foundation/CT228_REVIEW.md`
- `plans/contract_foundation/COSIGN_VERIFIER_ADMISSION.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `tools/bao_probe/README.md`
- `tools/bao_probe/artifacts.lock.json`

调查只在`.checks/ct228-20261103/`。可委派单一只读取证者核原通告/函数/
触发前提，独占自己的research子目录，不参与独立验收；两reviewer仅只读
tracked并各用本片自有review目录，无子代理，主会话负责核心入口/整合判断。

不改八资产/公开根/预期signer/当前执行0，不改版本或下载新可执行文件。
表只能新增有明确范围的安全核定/剩余风险注记，security_approved和各执行
准入保持false。不运行Cosign（含help/version）、Go/govulncheck/Syft/OpenBao/
server/KV诊断，不安装SDK或加载外部包，不使用实际credential/HOME缓存。
不作漏洞攻击演示，不向第三方发送凭据，不启动listener。许可总闭包、
完整发布/TLog/SCT/keyless、trusted-root内含key用途/撤销及真实source/current
不在本片关闭；不改Blueprint/Contract机器/三Schema/32CSV/C1/CT215或旧证据。

## 验证、审查与交付

逐条核五通告原主源、精确模块/函数/谓词与拟用分支，记录支持、反证、未知；
命令字段/默认/现代与legacy分支必须能追到固定源码，核父hook/init而非只看
叶函数。真实candidate静态读取只报告实际能证明的字节/格式/可见符号，
不把来源/版本声明冒充实际完整调用图。文档表无运行消费者，不写镜像实现
的测试；用原来源交叉核对、事实/推断边界与必要正常/越界场景做验证。

核10路径/UTF8-LF/非软链、本地链接、Git diff/show --check和其它tracked保护。
原50+50/4按当前与原无Git导出各33输入及依赖/配置未变复用，不重跑无关
suite/TUF/native。两名未参与设计实施者先据原要求/通告列关键正常/边界/
失败场景，再审精确candidate；必要finding闭合后收口，最多两轮集中返修。
已确认的actual model metadata不可见限制沿用，不称跨模型盲审。

最终管理组合再核未变字节。提交/推送后核新head自动审查，空值/配额或服务
失败不记0/通过，不改保护/额度或绕强制检查；PR按当前授权处理，若合并须
核合并树与已审树一致、main/实际远端同步并清理精确已合并topic，保留archive。

## 当前验证与独立审查结论

五原谓词、15固定Cosign源文件/原blob、关键OpenPGP拆分关系及实际候选
hash/mode与系统nm/otool只读已核；实际binary排除0，无候选执行。10路径/
1,092链接/2,567保护/32CSV通过，旧50+50/4按两树各33输入未变复用。精确
双审各0/0/0，一轮集中修复关闭共享页CT227旧状态P3。accepted仅已提交的
有限Repository源条件核定，不是security_approved/工具准入或领域授权。
最终管理组合、新head自动检查与实际推送/同步按Git/PR现场另核，不提前
记服务通过；实质源分析/原证据按未变字节复用，不重跑无关suite/候选。

## 停止、Rollback、偏差与剩余风险

输入/Scope/方法实变先停并更新计划；原版本/字节/源不可绑定、通告语义不明
或日期占位、未证可达性、必要finding未闭或任一授权被扩大，停止受影响的
安全/执行结论，保留证据与恢复条件。源材料不足可以完成有限缺口核定，
不能将未知改为不受影响或安全通过；不靠skip/忽略通告/升级版本制造闭合。

Rollback用新显式提交/切片，不重写共享历史或清用户/旧工作。取证索引路径与临时写入失败已纠正并保留验证记录，无Scope/权威偏差；
即使某源码分支可缩小暴露面，实际binary/初始化/环境未证及其它许可、发布
信任/工具前置仍独立阻断，软件审计不供Veronica原身份/治理或领域授权。
