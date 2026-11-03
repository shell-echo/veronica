# CT223 OpenBao 当前候选的版本许可阻断处置

## 状态、现场与适用输入

`accepted / exact-version-license-disposition`。已核干净main/HEAD、三棵树、
实际远端和权限；execution baseline仅在任务上下文锁定。主会话唯一writer，
新独立topic执行。用户最新持续授权包含提交、推送及PR审查/修复/合并/同步/
已合并分支清理，覆盖较早的人工合并限制；不修改AGENTS或平台授权事实。

领域边界仍为[完整accepted r34的C1输入](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)
及[独立接受预期](contract_foundation/R34_BLUEPRINT_ACCEPTANCE.md)，member04
commissioning/原current、member11:244–260、BP03-001-R6不变：未知来源或当前性
不得授权，工具的发布许可/签名不补原组织委任。已有[工具阻断审计](contract_foundation/OPENBAO_TOOLING_ADMISSION.md)
与[四个本地替换声明](contract_foundation/OPENBAO_LOCAL_REPLACEMENT_SOURCES.md)只作
原工具边界输入；官方源码/发布元数据不是领域authority或成熟度。

## Scope、决定与有限比较

先核OpenBao v2.7.2 Darwin arm64 SBOM声明的`reedsolomon@v1.0.0`：原tag/
模块发布包的许可位置、原作者声明与可适用该精确版本的公开材料。只读检索
原仓库tag/tree/历史许可来源与已有公开issue/发布说明，不联系维护者或发送
外部消息。不得把当前master LICENSE、registry标签或扫描推断直接回填原版本。

交付[处置报告](contract_foundation/OPENBAO_LICENSE_DISPOSITION.md)，给出以下
明确结论之一：原版本依据足够则只关闭这一许可前置、继续其余准入核查；
依据不足则暂停该精确官方制品的后继准入，保留恢复条件并改选下一核查路线。
“暂停”不是认定侵权/禁止所有OpenBao版本，也不使原历史资料失效。

有限比较最多三类适用路线：继续当前官方制品；另一个成熟KV候选的固定
发布版本/原许可与相应接入成本；基于已有成熟框架的受控源码构建候选，
以明确许可的精确依赖替代未知依赖。后两者只作路线比较/后继候选，不编译、
部署或宣称准入，不自造KV/认证/crypto，不为绕过许可默认换版本或补grant。
需要比较的精确版本/来源在报告固定；通用机制满足时不写重复实现。

本片裁决仅是Repository工具候选处置。更新原静态采集表的候选处置注记，
保留原版本/URL/大小/SHA/未执行和未准入字段，不改历史SBOM或原查询结果；
允许把原unclosed中的单一许可来源描述细化为实际制品绑定/通知义务，并加
当前处置注记，其它字段保持。新发现的后续许可材料须以精确内容关系核定，
不声称原tag自带LICENSE或作法律追溯生效判断。
实际制品来源、全LicenseRef、其它组件许可、安全可达性、完整发布信任链
及真实原source/current仍分别未闭；不能据本片启动native或关闭领域成熟度。

## 所有权、路径与Non-goals

仅9路径：

- `STATUS.md`
- `plans/README.md`
- `plans/CT223_OPENBAO_LICENSE_DISPOSITION.md`
- `plans/contract_foundation/OPENBAO_LICENSE_DISPOSITION.md`
- `plans/contract_foundation/CT223_REVIEW.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `tools/bao_probe/README.md`
- `tools/bao_probe/artifacts.lock.json`

公开只读材料和临时核查仅在`.checks/ct223-20261103/`，不执行其中代码、不
新增运行依赖或修改外部仓库/账号/凭据/配置/HOME。不下载或提取OpenBao或
其它候选可执行归档，不执行Cosign/OpenBao/Go/Syft/server，不生成token/委任。
不改Blueprint/Contract/三Schema/32CSV/C1/CT215/旧代码，不退出C2/U2/C3–C7/
Gate/Application。许可证不明时只给工程准入未证结论，不制造法律授权。

## 验证、独立双审与停止条件

核9路径、UTF8-LF/非软链/本地链接/Git diff/show --check与旧tracked保护；
原采集表除处置注记与上述一条许可缺口细化外逐字段保持。原tag/精确source/许可材料和有限候选
比较可从报告独立理解，不依赖私有scratch或Git objects。引用/未读/未知分别
标注，公开检索未找到不等于证明不存在。静态文档/数据表无新消费者，不写
镜像测试。旧suite只按33输入/原导出未变复用原50+50/4，本片不重跑。

两名未参与本片设计实现者先据原规则/精确版本材料列正常/边界/失败，再审
精确提交：重点许可依据的版本/主体/适用范围、事实与未知、路线比较/暂停
范围、声明许可不等于实际binary闭包、未知不授权。实质保持后只管理收尾，
复核最终组合；必要finding未闭不推进。最多两轮集中返修，所有自有命令收敛。
模型调用metadata不可见限制沿用已确认设置，不声称跨模型。新head自动审查
可获得时必须对应当前精确提交，安全空计数不当零。若远端审查因服务配额
不可执行，保留失败/未执行事实，不把它报通过；先记录本验证偏差，再由
两位独立审查者核最终组合及替代充分性，以标准Git检查、相关验证和精确
独立双审作为Repository审查依据。不能跳过GitHub强制检查或平台Gate；标准
合并被拒则保留PR停止，不改设置或绕过。合并树须与已审树一致并核实际远端。

Scope/输入/验证实变先停并改计划；需要新付费/共享设施、凭据、维护者消息、
运行未准入工具或新增实际授权时停止受影响后继，不扩权。原许可无法核定时
按本计划明确暂停并完成路线裁决，不把缺口无限延长为隐含准入。

## Rollback、偏差与剩余风险

Rollback用新显式提交/切片，不改共享历史或清用户工作。本片验证偏差：远端自动代码审查因Codex配额不可执行，安全审查未运行；
实际替代充分性须独立复核，不伪报远端通过。本片
结论仅覆盖单个精确依赖的许可前置和工具路线，不能证明其它组件、二进制
来源、服务认证或原current，后继仍须独立完成其余准入和真实供给。

## 当前交付验证与实质审查

9路径/1,054本地链接/UTF8-LF/非软链/Git与2,545原tracked保护通过。21公开源
文件实际大小/SHA、10对同内容、只新增LICENSE和作者/发布方材料范围已核；
表仅两项允许变化，原assets/未准入/未执行保持，原SBOM/32CSV/三Schema/代码/
C1/CT215/上游不变。33输入/原导出未变，按覆盖复用旧50+50/4，本次suite/
native执行0。精确实质独立双审各P1/P2/P3=0/0/0，无集中返修，见CT223_REVIEW.md。
三份实质/工具说明保持，只补六管理页再审最终组合；新head自动审查及实际
提交推送/合并/同步另核。accepted只指本片有限来源处置，不授工具或领域准入。
