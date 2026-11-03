# CT225 Cosign 实际候选字节与签名绑定

## 状态、现场与适用输入

`accepted / quarantined-binary-binding-subset`。main、三棵树、实际远端与
Darwin arm64已核；未漂移execution baseline仅在任务上下文临时锁定，独立
topic，主会话唯一writer。用户授权本片提交/推送与PR交付；最终合并另行
授权，不把此前对单个PR的授权扩给本片。不改AGENTS、凭据、模型或外部设置。

[当前执行阻断](contract_foundation/COSIGN_VERIFIER_ADMISSION.md)已锁Cosign
v3.1.4/三元数据/独立公开key。CT224阶段尚未取得实际候选，声明摘要验签
不证明实物；本片现已隔离取得并核实际文件，执行前置仍未闭。
[完整r34输入](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)及原未知不授权边界
保持；公开软件验证不是Veronica身份/治理/current或平台Gate。

## Scope、实际可达范围与方案比较

剩余为实际制品、许可闭包、五通告窄用途适用性与完整发布信任；一次关闭
全部会跨越262条目、实际调用链与根引导，本片只补实际制品字节绑定。
现有Darwin系统OpenSSL/file/strings可在不运行候选的条件下读取对象；固定
官方v3.1.4发布的四项URL/大小/SHA与现表仍一致，有足够本地隔离空间。

本计划显式准许**只为审查而隔离采集**一个已锁二进制，并非CT224的执行
附录或准入安装。补实物证据不要求先执行待验工具，亦不解除任何执行前置。
仅从固定官方release取得cosign-darwin-arm64，流式限定大小/时间并核SHA；
保持无执行位，仅以数据读入系统工具。复用已锁的177-byte原公开key及KMS
bundle，核引用字节后用成熟OpenSSL对实际文件验签；同大小单字节篡改副本
必须hash不符且签名拒绝。不能从待验bundle反选根、算法或身份。

成熟方案比较：本片选择系统OpenSSL对固定SHA-256/KMS签名做有限正负例；
Cosign自验证必须先解决其执行前置，GPG不消费此签名格式；Go标准buildinfo
读取需额外Go工具准入，不在此引入。file/strings仅静态观察架构及可见构建
字串，不当完整buildinfo解码、组件组成/来源认证或调用可达性。自制crypto、
Mach-O/Go解析器与TUF客户端均不采用，无新增package/SDK/安装或公共API。

## 所有权、路径与Non-goals

仅以下10路径；同一文件无其它writer：

- `STATUS.md`
- `plans/README.md`
- `plans/CT225_COSIGN_BINARY_BINDING.md`
- `plans/contract_foundation/COSIGN_BINARY_BINDING.md`
- `plans/contract_foundation/CT225_REVIEW.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `plans/contract_foundation/COSIGN_VERIFIER_ADMISSION.md`
- `tools/bao_probe/README.md`
- `tools/bao_probe/artifacts.lock.json`

隔离对象/公开引用/临时输出仅在`.checks/ct225-20261103/`，目录0700、候选0400；
不进入Git/安装路径或用户缓存。只清理本片创建的篡改副本/失败部分下载，
保留实际候选与核验结果供审查。不修改既有证据或旧v3.1.3安装。

表只允许verifier_assessment的实际采集/hash/实际文件签名正负例及报告导航
更新，不能改八资产锁、公开根、两套预期signer、原OpenBao处置或准入字段。
`quarantined_metadata=false`仍适用于二进制；它不是元数据，不能据该字段判
未采集。不执行Cosign（含help/version）、Go/Syft/OpenBao/server/native诊断；
不取OpenBao归档、token/委任或真实source，不改Blueprint/Contract/三Schema/
32CSV/C1/CT215/旧代码，不退出C2/U2/C3–C7/Application或签发领域授权。

## 验证与独立双审

预期来自固定官方资产大小/SHA、原KMS签名/独立key与成熟OpenSSL语义，
不从运行输出倒推。检查采集限制/无执行位、实际大小/hash、正例验签、同
大小篡改hash不符/验签拒绝与自有临时资源收敛；静态file架构及可见字串
如实记录，不据名字/缺少名字排除漏洞或闭合许可。没有执行候选的成功分支。

核10路径/UTF8-LF/非软链/本地链接/Git diff/show --check及旧tracked保护；
采集表仅允许上述字段变化。旧50+50/4仅按33未变受测输入/原无Git导出复用，
不重跑无关suite，不给静态表写镜像测试。两名未参与本片设计实现者先按原
边界列正常/失败场景，再审精确candidate；必要finding闭合后管理收尾并核
最终组合。沿用已确认的actual model metadata不可见限制，不称跨模型盲审；
最多两轮集中返修，不限制正常诊断。

新head自动审查另按实际核；配额/服务失败或空值不记通过，既有独立审查
只支撑本片Repository静态交付。推送后核实际远端topic、本地及工作区一致；
建PR供审阅，不合并、不改保护/付费设置或绕过强制检查。

## 停止条件、Rollback、偏差与剩余风险

输入/Scope/验证实变先停并更新计划。URL/大小/SHA/引用key或bundle漂移、
实际签名失败/负例被接受、候选被执行、权限/用户目录漂移、未关闭副作用、
无法证明临时清理或必要finding未闭均停受影响工作，保留可审查现场。

Rollback用新显式提交/切片，不重写共享历史。当前无偏差；本片若通过只
证明所取得文件与既选key/签名关系，不证明该key的TUF链/当前信任/撤销，
亦不证明TLog/SCT/keyless、实际版权/NOTICE闭包或安全适用性。恢复执行仍须
分别关闭这些前置并建立独立执行计划；采集/审查通过不得改为工具已准入。

## 当前验证与交付范围

实际99,023,586-byte文件/hash、原177-byte key/固定KMS引用及实际文件签名
正/同大小篡改负例通过，候选0400、目录0700，无本片临时副本残留。三原
元数据按锁复核，file/strings观察保持有限；没有执行候选或原生诊断。

10路径/1,070本地链接/2,550原tracked保护/32CSV及Git检查通过；33当前输入
与原无Git导出逐字节未变，旧50+50/4按覆盖复用而非新跑。一轮修复阶段措辞
P3后，精确实质双审各0/0/0，未偏离Scope。四实质文件保持已审内容，最后
六管理/导航页不扩大结论；最终组合审查、新head自动检查与远端同步按实际
Git/PR现场另记，不提前记外部通过。此accepted仅本有限字节绑定交付，工具
仍selected-not-admitted，完整发布信任/许可/安全及领域来源/current仍未证。
