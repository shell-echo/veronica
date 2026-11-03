# CT222 OpenBao 本地替换模块的声明来源核定

## 状态、现场与适用输入

`accepted / local-replacement-declaration-subset`。已核当前topic/HEAD、三棵树、
权限与当前状态；干净execution baseline只在任务上下文锁定。主会话唯一writer，
在现有工具审计topic补充本独立切片，更新同一PR；原PR自动代码/安全审查均
完成，代码无finding，安全计数未提供，不能判零。新head须重新核自动审查。
提交推送已有授权；依当前协作约定，PR仍由人工亲自合并，不修改AGENTS。

领域约束仍为[完整accepted r34的C1输入](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)
及[独立接受预期](contract_foundation/R34_BLUEPRINT_ACCEPTANCE.md)，重点member04
commissioning、member11:244–260、完整BP03-001-R6：工具签名/内容不能补真实
原委任/current，未知不授权。旧[工具审计](contract_foundation/OPENBAO_TOOLING_ADMISSION.md)
保留原范围，外部Go/源码/SBOM仅供本工具核查，不是领域架构或成熟度输入。

## Scope与方案比较

只核固定OpenBao v2.7.2 Darwin arm64 SBOM的4个UNKNOWN条目，与该tag原
`go.mod`、4个replacement目标`go.mod`及stub源码/根LICENSE比较，记录声明的
module→require→local replacement→源位置/摘要→许可证线索→后继判定。
固定tag解析到的原源码快照后再核字节；不得把本地替换映射成require版本。
声明来源有可核结果不等于实际归档来源已认证，也不修改原SBOM为已知版本。

成熟Go Modules规范直接定义replace语义，本片复用它和发布者原SPDX数据；
重跑Syft或Go buildinfo可在后继已准入工具/归档下另核，但目前准入停止条件
仍在，不能为补元数据执行它们。自制Go解析器/构建信息解析器/扫描器不采用：
四个固定声明可直接审阅，不新增通用机制或文档镜像测试。Go子模块独立构建
的replace不决定根构建图，必须以原根go.mod为准；后继仍需核实际构建环境。

交付[自包含来源报告](contract_foundation/OPENBAO_LOCAL_REPLACEMENT_SOURCES.md)及当前导航/审查记录，分类“声明已映射、实际制品
归属未证”；区分SPDX许可证推断与原文件声明，保未知版本的漏洞适用性。
许可证总闭包、安全可达性和完整发布链未完成时，工具与native继续blocked。

## 所有权、路径与Non-goals

仅8路径：

- `STATUS.md`
- `plans/README.md`
- `plans/CT222_OPENBAO_LOCAL_REPLACEMENT_SOURCES.md`
- `plans/contract_foundation/OPENBAO_LOCAL_REPLACEMENT_SOURCES.md`
- `plans/contract_foundation/CT222_REVIEW.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `tools/bao_probe/README.md`

公开只读输入/临时核查输出仅在`.checks/ct222-20261103/`，不执行其中代码，
不新增运行依赖或改mise/HOME/凭据。保护其余旧tracked/32CSV/三Schema/C1/
Blueprint/Contract/CT215/原工具源码与采集表，不改旧统计或追认旧UNKNOWN查询。
不下载/提取OpenBao归档，不执行Cosign/OpenBao/Go/Syft，不启动server或provider；
不生成委任/token/claim/seed或授权，不退出C2/U2/C3–C7/Gate/Application。

## 验证与独立双审

核8实际路径、UTF8-LF/非软链/本地链接及git diff/show --check；保护原输入与
源代码不变。逐项核原SBOM4条的完整身份/version/sourceInfo及关系、根require/
replace和4个目标module，固定原源文件大小/SHA及tag/源码快照字节一致；原
stub文件LICENSE标记与SPDX结论分开。检查缺源、target错绑、错误require回填、
子模块replace反向覆盖根、MIT推断等反例，作为本次文档内容审查，不称运行测试。
旧suite未受影响，仅在33输入/原导出逐字节未变时复用原50+50/4，本片不重跑。

两位未参与本片设计写入者先据原规范列正常/边界/失败，再审精确提交；已审
实质报告保持字节，管理导航收尾后再审最终组合。记录真实核查范围/模型
metadata不可见限制，不称跨模型。必要finding未闭不得推进受影响写入；本片
报告accepted仅表示声明核定交付，不等于工具source/许可证/安全已准入。

## 停止、Rollback、偏差与剩余风险

源身份/字节或根图不一致、缺输入、Scope/验证实变，先停并更新本计划；
实际制品归属未知时只给声明层结论，不借require/文件名补版本或认证。
最多两轮集中返修，不限制正常只读诊断；不从本片自动续开native。
Rollback用新显式提交/切片，不重写共享历史，不清用户工作或旧审计材料。
当前无偏差；4个源声明能否核定与真实artifact归属、许可总闭包、安全候选、
发布根链和真实组织原资料/current分别未闭，后继仍按各自前置推进。

## 当前交付验证与实质审查

8路径/1,047本地链接/UTF8-LF/非软链/Git与2,543原tracked逐项保护通过，32CSV/
三Schema/代码/原工具表/C1/CT215/上游保持。4条SBOM与原根/目标module逐项
对应，7源文件大小/SHA、5个go.mod的tag/固定源码字节一致；原33输入/导出
未变，按覆盖复用旧50+50/4，本次suite/工具/native执行0。精确实质独立双审
各P1/P2/P3=0/0/0，实质无返修；最终管理措辞集中修正1轮，详见CT222_REVIEW.md。实质报告
保持，只补管理导航后再审最终组合；实际提交推送与新head自动审查另核。
accepted仅指本片声明核定交付；原工具准入及native仍blocked，不补真实授权。
