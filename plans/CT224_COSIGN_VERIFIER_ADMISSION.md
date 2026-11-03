# CT224 单一发布验证器的准入核定

## 状态、现场与适用输入

`blocked / verifier-execution-preconditions`。已核main/HEAD、三棵树、实际远端/
权限和Darwin arm64；干净execution baseline仅在任务上下文锁定，新独立topic。
主会话唯一writer；用户授权提交/推送及PR处理。本轮最新会话AGENTS要求
最终合并由人工亲自执行，故本片只建PR并核topic同步；不改AGENTS、模型、
凭据、外部设置或领域授权。

领域约束仍为[完整accepted r34的C1输入](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)
及[独立接受预期](contract_foundation/R34_BLUEPRINT_ACCEPTANCE.md)，重点member04
commissioning/原current、member11:244–260及BP03-001-R6：软件发布信任不能供
原组织委任/current，未知不授权。原[工具阻断](contract_foundation/OPENBAO_TOOLING_ADMISSION.md)
与[CT223许可来源处置](contract_foundation/OPENBAO_LICENSE_DISPOSITION.md)只给原有限
资料/缺口，不代本工具准入。外部官方规范和源码不是Veronica领域authority。

## Scope、有限选择与前置

仅核单一blob发布验证器，比较已安装但未准入的Cosign v3.1.3与官方稳定
v3.1.4 Darwin arm64；按该版本发布声明固定制品URL/大小/SHA、KMS/keyless
bundle、SBOM、主/依赖许可、构建版本/修复及安全主源，选一个具体后继版本。
优先核v3.1.4而非直接执行现有shim；已有实体不等于已准入。GPG/其它成熟
验证机制只比较适用性；当前无需自制crypto/TUF或重复存储/认证实现。

先只读取得固定公开元数据到自有隔离目录，按实际大小/SHA核字节，不导入
或执行其中代码。静态读取SBOM、LicenseRef、UNKNOWN版本与原声明，版本
扫描只作线索；原通告时间/版本/调用适用性未判不能报可利用性或安全通过。
核实际命令的窄用途（现代本地bundle、显式本地root、精确identity/issuer、
SHA-256、离线blob验证），不得用无关场景推所有CLI功能安全或全局准入。

发布根必须先从独立官方材料选择/固定，不能从待验bundle反选根或证书SAN。
复用原系统OpenSSL的有限KMS检查，不自制密码。根HTTPS快照/hash不等TUF
阈值/轮换/新鲜度/撤销证明；KMS部分验签也不等TLog/SCT/keyless完整链。
任何依赖/许可、安全或足够的执行前发布信任不能核定则工具执行保持blocked。

本片目标为明确准入结论或锁定具体待准入版本及精确阻断/恢复条件。第一
阶段仅9路径静态核定；如所有前置确已完整，先在本计划索引独立执行附录及
所需路径、离线失败场景/资源清理/停止条件，获执行前精确双审后才能下载/
执行所选工具。未满足不写空probe，不把仅选择版本写为工具已准入。

## 路径、所有权与Non-goals

第一阶段仅9路径：

- `STATUS.md`
- `plans/README.md`
- `plans/CT224_COSIGN_VERIFIER_ADMISSION.md`
- `plans/contract_foundation/COSIGN_VERIFIER_ADMISSION.md`
- `plans/contract_foundation/CT224_REVIEW.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `tools/bao_probe/README.md`
- `tools/bao_probe/artifacts.lock.json`

公开材料/临时输出只在`.checks/ct224-20261103/`。若改选版本，允许替换表中
4个Cosign制品元数据/cosign_version及其实际取得标记，明确原v3.1.3实体不是
新版本的字节证据；移除或显式降为旧比较对象的旧observed字段，更新当前
验证器缺口/选择注记。首审发现原artifact.pub的大小/hash锁到了本地追加LF
的派生文件，并非固定官方原字节；先扩明同表内该单一key的来源更正范围：
独立取原文件、核大小/hash，区分旧派生字节并重做摘要签名正负例。其余公开
根、原OpenBao制品与CT223处置保持，执行准入字段不先改true。表仅工具
候选核查，不是Application lock或平台Gate。

不改Blueprint/Contract/三Schema/32CSV/C1/CT215/旧代码/原工具安装或用户缓存。
不下载/解包/运行OpenBao，不启动server、生成token/委任或验证真实source，
不据本片退出C2/U2/C3–C7/Gate/Application；不触碰旧实验秘密、共享/付费设施。

## 验证、独立双审与停止条件

核9实际路径/UTF8-LF/非软链/本地链接/Git diff/show --check、旧tracked保护。
逐项核原发布声明与实际元数据字节，精确记录许可/安全/信任事实、推断和
未知；表只允许上述Cosign字段/注记变化。静态文档表无运行消费者，不写
镜像测试；如进入执行阶段，必先定义错误字节/签名/identity/格式/路径/
超时/用户目录隔离等真实失败预期，使用成熟工具原语，不从实际输出倒推成功。
旧50+50/4只按33受测输入/原导出未变复用，本片不重跑无关suite/native。

两位未参与本片设计实现者先据原规则与官方语义列正常/边界/失败，再审
精确candidate；执行前信任/安全必要finding未闭不得使用工具。实质保持后
管理收尾并审最终组合，最多两轮集中返修。实际model metadata不可见限制
沿用已确认设置，不称跨模型。GitHub自动审查可用时按新head核，空值不当零；
若配额不可用如实保留失败/未覆盖，独立评估标准Git/相关验证/精确双审是否
足以支撑本片Repository交付，不代平台或工具准入。PR留待人工合并，不改
设置或启用自动合并；推送核精确远端topic与本地一致，保留未合并分支。

输入/范围/验证实变先停并更新计划。签名/原根/字节/许可或安全不能证明、
未知被放权、写到用户HOME/安装、未关闭副作用或资源清理不明，停止受影响
后继。不得因版本“更新”或扫描空结果默许准入；不得降低已定校验来赶进度。

## Rollback、偏差与剩余风险

Rollback用新显式提交/切片，不重写共享历史或清用户工作。首审P2触发单一
公钥原字节锁更正；不抹去旧证据，也不称原记录无误。除此无范围偏差；
选择与准入分开，最终只报告实际覆盖。工具准入之后仍需另核OpenBao实际
制品/源码/notice/安全、离线/资源边界及真实原输入，原生诊断和领域授权未证。

## 已核事实与执行停止

本次选Cosign v3.1.4作后继候选；3份元数据实际大小/SHA通过，SBOM为262
package/25LicenseRef。25项原始来源已分类，但实际制品/source/通知适用性与
完整许可闭包仍未证。261有效组件版本查询返回4组件/5通告线索，未完成实际
窄用途调用适用性；Go主源有日期占位，不能据匹配判可利用性或安全通过。

系统OpenSSL在独立预选公开key下验证了发布声明摘要的KMS签名，改错摘要
负例拒绝；没有取得实际二进制，不能称实际binary hash或完整发布链已验证。
TUF/透明日志/SCT/keyless仍未核。按原停止条件不进入执行附录，不写空probe，
不下载/运行候选CLI。本片有限交付收敛为版本选择及执行阻断核定；原工具
准入尚未完成，阻断报告审查通过不能改成execution_admitted=true。

## 当前验证与交付边界

9路径/1,060本地链接/UTF8-LF/非软链/Git与2,548原tracked保护通过，原32CSV/
三Schema/代码/C1/CT215/上游未变。33旧输入与原无Git导出内容未变，仅按
覆盖复用原50+50/4，不新跑无关suite。第一轮集中修复关闭原公钥字节来源
P2后，两名独立reviewer对同一精确实质候选各0/0/0；均独立以官方177-byte
key重做声明摘要签名正/错摘要负例。未变分类/安全查询证据按范围复用，
不是重新完成全部源研究或实际执行。三实质文件保持已审内容，最终管理
组合另审；新head自动审查/远端topic同步按实际另核，不提前记通过或合并。
