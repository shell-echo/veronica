# CT229 验证器路线比较与单一 keyless 候选的静态前置

## 状态、Scope 与适用输入

`accepted / verifier-alternatives-static-intake-subset`。主会话已核起点 main、实际
远端与干净三棵树；execution baseline仅锁在执行上下文，独立topic写入。
起点为[CT228源条件与实际二进制边界](contract_foundation/COSIGN_BLOB_SECURITY_APPLICABILITY.md)、
[Cosign准入](contract_foundation/COSIGN_VERIFIER_ADMISSION.md)、
[实际候选](contract_foundation/COSIGN_BINARY_BINDING.md)及
[r34完整C1输入](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)。软件审计不供领域身份/治理/current。

比较govulncheck v1.9.0、Syft v1.56.0、OSV模块匹配、既有系统静态工具、sigstore-go v1.4.0、
sigstore-python v4.5.1与自定义解析/验证方案。分别判断实际Go制品元数据/
符号、运行可达性及现代blob验证能力，不把分析器当验证器或将功能少视为安全。

govulncheck版本以官方Go模块发行渠道及精确原源为准，不将GitHub的
releases/latest响应视为完整版本清单；核v1.9.0的binary模式/格式与局限，
对现有Go1.27.3制品的实际解析仍须单独证据。此次核正比较输入后再继续，
所选keyless对象及禁止执行边界不变。

所选有限切片是sigstore-python v4.5.1的单一keyless输入与供给静态核定：
固定原源码、实际PyPI wheel大小/hash/元数据与wheel内Python源到原blob的关系；
沿原入口核已有Cosign证书bundle、精确identity/issuer、显式信任输入、日志/
时间策略、网络/缓存与失败边界，并检查KMS公钥bundle的角色差异。
不将静态字段观察记为真实解析成功或密码验证通过。

## Non-goals、所有权与白名单

主会话唯一writer；未参与设计实施的两reviewer只读精确candidate，无子代理。
沿用实际模型元数据不可见的已确认限制，不声称跨模型盲审。
仅修改以下8个tracked路径：

- `STATUS.md`
- `plans/README.md`
- `plans/CT229_VERIFIER_ALTERNATIVES.md`
- `plans/contract_foundation/SIGSTORE_VERIFIER_COMPARISON.md`
- `plans/contract_foundation/CT229_REVIEW.md`
- `plans/contract_foundation/COSIGN_VERIFIER_ADMISSION.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`

调查/下载只在本片`.checks/ct229-20261103/`，原wheel视为数据，不解包到运行
路径、不安装/import/执行其代码。允许标准库读JSON/ZIP/hash和只读主源；不
运行pip/Go/govulncheck/Cosign/新客户端/help/version、PoC、OpenBao/server/KV。
不自制通用buildinfo/调用图/签名/TUF/X509/日志验证器，不写空执行入口。
不改既有资产/锁/根/预期signer、准入false、Blueprint/Contract机器/C1/32CSV
或旧证据。新候选只选后继核查对象，不替换已选Cosign或开放任何执行权限。

## 验证与独立审查

各路线依据原文档/固定原源比较，写明支持、未知与准入代价；追踪所选原
parser/Verifier/identity/trust入口，不只依README。实际wheel先核长度/SHA、
ZIP成员/解压上界，仅读metadata和文本；核Python源的原Git blob，声明与实物
分开。两份原bundle核固定hash、结构/摘要；不据证书自选identity或信任根。
记录可接受keyless、KMS差异、缺日志/根、离线不等断网及坏输入等关键场景
的源依据；本片没有运行时验收，不写镜像实现测试。

至少核白名单、UTF8/LF/非软链、本地链接、protected未变及git diff/show --check。
原50+50/4只在当前/无Git导出各33输入及依赖配置未变时复用，不重跑无关suite。
两个独立reviewer先据原需求/原文档列正常/边界/失败预期，再审精确提交；
必要finding关闭后验最终组合。最多两轮集中返修，不弱化安全/执行要求。

## 停止、Rollback、偏差与剩余风险

版本/源/实际字节不能绑定、兼容性或安全语义未知时停止相应正向结论，保留
可审查证据及恢复条件；输入/范围/方法实变先更新计划。静态核定可作为有限
交付，但来源/当前性/安全/执行未知不得转成授权。完整依赖许可/安全、发布
认证、实际运行与隔离未验均单独阻断后继执行，不以轮换候选绕开准入。

Rollback用新显式提交，不重写共享历史、不清用户或旧数据。本片沿用提交/
push与PR处理授权，核实际远端head/干净0/0；自动审查空值/服务失败不记通过。
若后续处理PR，按有效人工合并边界执行，不改保护、额度或启用自动合并。
一轮集中修复核正版本输入和SDK时间语义，未扩大范围或权限；两项P2已关闭。

## 当前验证与审查结论

有限静态核定已提交，精确实质双审各0/0/0。实际wheel/42个RECORD成员、
37包成员/30Python与原源、两bundle/根静态形态已核；8路径/1091本地链接/
2572保护/32CSV通过。原两树各50及4负例按各33输入未变复用，未重跑suite。
API正常/边界/失败只核原源，候选安装/import/执行0；依赖/认证/运行仍未证。
最后管理组合按已审字节复用源分析，精确新head/自动审查与推送同步由Git/PR
现场另核；不可用或空值不记安全通过。accepted仅有限Repository交付，不是工具准入。
