# r34 Witness设计、Applicability及phase的当前语义处置

## 当前结果与范围

[CT284](../CT284_WITNESS_DESIGN_DISPOSITION.md)从[当前C1完整accepted r34](BLUEPRINT_INPUT_SCOPE.md)
处理53个旧入口：O-05-0001至0046、0854至0860。当前语义/已有覆盖与缺项
逐项分派，不改原r29的[bp05 860行](traceability/bp05_obligations.csv)或原32表。
53不是当前全域义务总数；39个工作子项不是39个新领域atom、测试或Gate。
完整C2/C3仍in_progress；“处置完”表示当前要求与剩余责任已有据分开，
不表示39个缺项实现/真实性或平台验证通过。

- [当前逐行处置表](traceability/r34_witness_design_disposition.csv)：53个父行，
  保原ID/来源、当前原文位置与含义、owner/待核source role、生成/消费phase、
  现有具体机器覆盖和缺项ID；所有C3仍open、领域case仍not_executed。
- [缺项及独立预期表](traceability/r34_witness_design_gaps.csv)：39个子项，
  每项有反向父ID、主要当前原文、实际附加依赖、责任/验收、正常/单项错误/
  unknown/重放/phase错置预期。预期来自当前规范，不由现有代码返回值定义。

移除Git仍能由这两表及本地完整r34继续工作；旧ID仅帮助已有追溯衔接。
表中所有member路径均相对于上述r34目录，行号是本次当前包的实际位置。
`current_source_units`是父来源上下文并集，`governing_current_sources`才是
该子项的主要原文定位；不能把上下文并集所有句子都强制到每个字段。
附加读取依赖只在实际获取/处理受保护内容的子项适用。

## 逐族当前语义裁决

| 旧入口 | 当前裁决与已有覆盖 | 真实剩余 |
|---|---|---|
| 0001 | immutable Scenario/coverage design归BP05 Scenario；原domain事实仍独占。CT281/282只固定issuer声明 | WD-G01的独立issuer/namespace/source认证，不以header发初始trust；被测原事实不能转owner |
| 0002–0022 | 21字段组是设计值，逐行记录CT282 root/row/branch确有的结构；完整60ADR、跨帧Ref/Definition、主体声明、setup order等证据可复用 | 原Contract/native Definition、purpose/class/fixture/cut、setup/ordering/lineage、domain positive/negative/fault、evaluator、资源隔离/cleanup/rollback/stop各自有明确子项；非空Ref不关闭native定义 |
| 0023–0024 | planned/existing及Scenario/fixture/branch的设计分离已编码；execution是第三类实际身份 | 不能把planned当实例/Lineage证明，CT282没有execution record，故不能称三类实际身份唯一性已实现 |
| 0025–0031 | 实际execution须新身份与exact Scenario/subject/implementation/environment/inputs，repeat保失败历史 | WD-G22/23核native record/实际producer角色/当前源；Scenario issuer不默认发execution，缺source角色先C3核定，不凭代码缺失直接宣Blueprint缺口 |
| 0032–0040 | Applicability是exact total义务/owner序列，三分类；N/A需accepted正排除predicate/reason | WD-G09/24/25不把十五coverage key当原子universe；原子owner须来自原domain。Kernel无空target/不可用豁免，非空target扩展须新的accepted输入 |
| 0041–0045 | conflict/unknown/stale/missing阻covered正向结果；明确空target与unknown不同 | WD-G26逐原source/current/消费时点处理，旧receipt不刷新资格；required不授执行或passed |
| 0046 | named rows不是永久Scenario/type enum，共享branch仍保每row观察/verdict | CT282有逐row设计选择；WD-G27另需真实同execution观察/absence/cleanup/个别verdict |
| 0854 | Scenario、EvaluationProfile、GateDefinition分别分派，不发通用firstCAS/head | WD-G28仅Scenario自身mutable含义待CT283实际owner选择；WD-G29/30对其它type继续按自身原文核native/source，不能套新Scenario方案 |
| 0855 | 设计→实际执行/观察→repeat/消费方向 | 复用设计关系，实际outcome/完整repeat/row verdict仍由原producer另证 |
| 0856 | Evidence闭包/执行在Result前；Result自己明示absence/current/idempotency、新评估identity及消费重验 | WD-G31/32不能借future Result Digest造Evidence前置，也不能把历史passed bytes当当前有效 |
| 0857 | test、qualification、formal、deployment各自前置/Environment | WD-G33按真实branch编码；test不能要求未来formal/freezeloop，也不能同bytes更名formal/部署 |
| 0858 | Baseline lifecycle-neutral先固定；八前序/KF Gate评估后另发freeze/activation/publication共提交 | WD-G34/35分别处理内容/issuer与冻结事务，不把Gate评估当freeze决定，不替Baseline补writer |
| 0859 | Profile/阈值执行前冻结；measurement/Decision后验；必需消费只在readiness | WD-G29/36保实际source/原定义和阶段，不能以质量Evaluation挡Kernel freeze或隐去failed run |
| 0860 | Approval自己有absence/current/expiry/bounded scope，新traffic还须商业/BP03/各operation输入 | WD-G37独立核现时readiness/原事实；expiry无需等负面successor才阻新use，合法drain不等cleanup成功 |

## 实际读取与r34控制源的依赖

WD-G38独立承接实际普通读取：member06第69–144行的原classification/
privacy/lifecycle/export/content谓词→exact Handling→BP03 final OAD，连同
source自身披露条件及实际representation/action/purpose/目的/环境/current
重验。member04第142–177、414–478、480–505行的OAD A/B及current-cut规则
只处理其exact OAD/control对象；Scenario不是其native OAD payload。读到
“授权读Scenario的OAD”不等已经披露Scenario，该OAD的Handling不能代替
Scenario的Handling。未准入source响应也不能给自己补初始trust/许可。

这不是把R6整段机械挂到21个字段上：纯设计声明Ref不要求未来执行许可
已存在；实际获取/处理protected内容才触发相应读取义务。实际Witness另
受member10第107–109行的MinimumTestAdmission/current BP03/resource/data
限制，设计/Applicability均不能代发。具体密码/服务尚未准入和未部署并非
自动Blueprint缺口；可信role/native payload/cut/失败关系仍是明确C3责任。

## 旧候选与当前覆盖的具体取舍

[CT46旧候选](../../spec/contract/candidates/witness_applicability_v1/README.md)
锁r27。其`obligations()`把表格owner摘要包装成source-owner-declaration，
不会由此产生每个原子义务的真实唯一owner；正向evaluate/consume依赖该
模型自己的Scenario journal/current receipt和合成guards。保留mandatory/
missing mapping/zero-target等反例素材，不能将这套revoke/head模型改revision
就标成r34。WD-G39在C4明确逐type唯一实现/迁移，旧模块/pins/110候选处置
均保持原边界，避免本片顺手修旧模型造成另一迁移。

[CT281 branch](WITNESS_BRANCH_BINDING.md)已有outcome与effect各自原owner/
boundary/subject绑定、null absence gap；[CT282 whole内容](WITNESS_SCENARIO_CONTENT.md)
已有typed root/31正常fixture branch/15row、精确成员与逐row声明闭包和跨帧
反重绑定。原20/21项有效测试按未变字节复用。本表只按对应字段/关系写
其覆盖，不称native domain谓词充分、total Applicability或执行/verdict。

## 类型、缺项与接受边界

`C3_definition`是具体native定义/完整绑定/失败消费规范；`C3_source`是可信
role、原payload/cut/当前性/合法读取的可验证关系，实际producer/密钥服务/
持久化/物理运行由App实现但规范不能只写归App。合列表示两部分均未关。
`C3_definition_source_check`用于EvaluationProfile/GateDefinition仍须按当前
各自原文核清的具体关系：未核定不等已证明缺Blueprint；若确需新含义再
返原owner。`Blueprint_pending`只有WD-G28；[CT283](SCENARIO_SOURCE_SEMANTICS_PROPOSAL.md)
仍是未接受选择。`C4_migration`保留当前实现/consumer/成员迁移，不能把
本片C2分派当C4选择或C5–C7完成。

正常、负面、unknown、replay、phase预期均是后继验证要求，39项各五类
字段不是195次已执行测试，也不是全领域case总数。53父行与39子项双向
一致只证明分派完整；父行`c3_status=open`不会因C2处置而翻转。具体owner
名字仍不证明实际issuer认证；source role待核处不偷偷新建authority。

## 当前来源索引与验证

下列22个原source unit在当前r34的实际范围复用CT280定位，人工语义裁决
另在两表/上文给出；相同字节本身不证明新上下文语义或C3通过。

| 原source unit | 当前r34规范成员 | 当前行 |
|---|---|---|
| M10-U0003 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 5–10 |
| M10-U0004 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 12–21 |
| M10-U0006 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 25–34 |
| M10-U0007 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 36–39 |
| M10-U0027 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 90–96 |
| M10-U0028 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 98–105 |
| M10-U0032 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 121–129 |
| M10-U0034 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 138–145 |
| M11-U0074 | [11_ARCHITECTURE_ACCEPTANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/11_ARCHITECTURE_ACCEPTANCE.md) | 162–168 |
| M11-U0075 | [11_ARCHITECTURE_ACCEPTANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/11_ARCHITECTURE_ACCEPTANCE.md) | 170–178 |
| M11-U0077 | [11_ARCHITECTURE_ACCEPTANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/11_ARCHITECTURE_ACCEPTANCE.md) | 182–191 |
| M11-U0079 | [11_ARCHITECTURE_ACCEPTANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/11_ARCHITECTURE_ACCEPTANCE.md) | 203–209 |
| M11-U0080 | [11_ARCHITECTURE_ACCEPTANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/11_ARCHITECTURE_ACCEPTANCE.md) | 211–217 |
| M11-U0082 | [11_ARCHITECTURE_ACCEPTANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/11_ARCHITECTURE_ACCEPTANCE.md) | 282–292 |
| M11-U0102 | [11_ARCHITECTURE_ACCEPTANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/11_ARCHITECTURE_ACCEPTANCE.md) | 341–345 |
| M12-U0004 | [12_EXTENSION_AND_KERNEL_FREEZE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/12_EXTENSION_AND_KERNEL_FREEZE.md) | 11–18 |
| M12-U0019 | [12_EXTENSION_AND_KERNEL_FREEZE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/12_EXTENSION_AND_KERNEL_FREEZE.md) | 46–55 |
| M12-U0020 | [12_EXTENSION_AND_KERNEL_FREEZE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/12_EXTENSION_AND_KERNEL_FREEZE.md) | 57–63 |
| M12-U0026 | [12_EXTENSION_AND_KERNEL_FREEZE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/12_EXTENSION_AND_KERNEL_FREEZE.md) | 93–96 |
| M12-U0028 | [12_EXTENSION_AND_KERNEL_FREEZE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/12_EXTENSION_AND_KERNEL_FREEZE.md) | 106–111 |
| M12-U0029 | [12_EXTENSION_AND_KERNEL_FREEZE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/12_EXTENSION_AND_KERNEL_FREEZE.md) | 113–125 |
| MD-U1354 | [DECISIONS.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/DECISIONS.md) | 3374–3374 |

当前0045还消费member10第81–86行明确空target与Kernel/real-implementation
边界；读取子项的附加控制源见WD-G38，实际Witness运行前置见上文。没有
将这些新增阅读边当成原53行覆盖了全域的证据。

定向检查通过：53父/39子唯一且双向一致、五类预期非空且not_executed、
全部C3 open；22旧源按独立当前位置核准确，并复用原literal内容。CSV
标准解析/往返、十一白名单/41新增本地链接、UTF8LF和diff检查通过。
[实质独立双审](CT284_REVIEW.md)各0/0/0、无必要finding，独立核160条双向
关系及源/phase/分类边界。新增review链接后共42条；登记增量/发布与
实际远端另核，不预称同步。未改行为，无新领域测试或旧全量重跑，
真实供给、信任/隔离与安装执行前置保持关闭。
