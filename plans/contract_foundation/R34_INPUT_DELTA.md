# r33 → r34 的 C1 义务差异与未证边界

[CT214 独立计划](../CT214_R34_CONTRACT_INPUT_SELECTION.md)限定本片。这是完整设计
输入改选／差异分派，不是机器 Contract、原子义务矩阵、真实 source 或 Gate。
新输入为完整 accepted r34；旧 r33 只用于旧 C1／差异比较，不是 base／fallback。
原未接受 r32/R4 不进入新有效集，不以编号或目录顺序选择 authority。

## 两个显式选择与完整范围

旧 C1 为完整 r33，Blueprint Digest
`sha256:f0f9f03661ea54f42f35a0c476d33e8d83813cc780095b363a99ce656be2be75`，
authority=`veronica-repository-owner`，record identity=`e9ea1aa0-8174-401e-aba9-a890a83a5356`，
record Digest=`sha256:a0b7073fb2f3a9840bb65b86d27ebb67dace1fcbae332cf081e14fc4f2b35068`。
旧包／接受记录和原 [r33 差异](R33_INPUT_DELTA.md)保持原内容。

新 C1 五项在[完整源表](BLUEPRINT_INPUT_SCOPE.md)列全，直接等于
[r34 独立接受预期](R34_BLUEPRINT_ACCEPTANCE.md)，不是从待信任 record 自选。
15 规范成员／60 有效 ADR 全部纳入；包外预期与 helper／非规范 record 只建立
独立接受消费，不授初始化／领域 trust。新包消费只需完整同包 17 文件和外部
固定 tuple，无 Git／旧包。29 CSV／原代码／机器锁保各自输入，不改标旧 pass。

## 完整成员与 ADR 比较

仅在比较时规范化精确旧／新 revision 引用，不规范化领域文字或 ADR identity。

| 成员 | 变化与保留范围 |
|---|---|
| [00_ARCHITECTURE_BASELINE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/00_ARCHITECTURE_BASELINE.md) | 新增初始发行／认证区分，既有 actor 分支与非授信边界；E01 |
| [01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md) | 新增原 writer／局部提交／staging／交接边界；E02 |
| [02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md) | 仅 revision 引用变化，原义务保持 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md) | 仅 revision 引用变化，原义务保持 |
| [04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md) | 新增独立有限安装全段；既有根下原供给、A/B、Grant/Handling 保持；E03–E17 |
| [05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md) | 仅 revision 引用变化，原义务保持 |
| [06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md) | 字节相同，原义务保持 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md) | 仅 revision 引用变化，原义务保持 |
| [08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md) | 仅 revision 引用变化，原义务保持 |
| [09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md) | 字节相同，原义务保持 |
| [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 字节相同，原义务保持 |
| [11_ARCHITECTURE_ACCEPTANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/11_ARCHITECTURE_ACCEPTANCE.md) | 新增安装验收义务和当前 R6 引用；E18/E20 |
| [12_EXTENSION_AND_KERNEL_FREEZE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/12_EXTENSION_AND_KERNEL_FREEZE.md) | 字节相同，原义务保持 |
| [DECISIONS.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/DECISIONS.md) | 完整 60 有效；唯一 R5→R6 原位替换、其余 59 identity/Digest/payload/order 保持；E19 |
| [README.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/README.md) | 显式 r34 identity/path/Digest、当前 R6→R5 声明和有限安装范围；15 成员及既有接受协议保持 |

完整 R6 明确替换立即有效 R5；新 payload 包含初始安装 section 及既有原供给
route 的 qualifier。其余 59 个 identity／Digest／完整 payload／相对顺序逐字保持。
完整 old/new 对比的新增编号域为 00/01/04/11；member11 的现行 R6 引用校正
不能把 old R5 当有效集。旧 Grant、原供给 F6、A/B／Handling／own-current／原
披露与实际效果重验及其场景全部保留，59 相同不等于全域 source 退出。

helper 恰沿用已发行三项定向适配（revision、inherited R5、R5→R6 replacement），
无新验证语义；README 的精确 identity/path/Digest、介绍与 replacement 声明
及非规范接受 record/外部 tuple 是身份／生命周期变化，不是 source 实现。
协议、Kernel 分类、A8/B21、零 public target、110 素材与支持政策不被改变。

## 全部新增语义 hunk 的原职责分派

E 编号只作 Repository 比较分组／原文行导航，非 Contract 类型或唯一义务数。
每组引用当前 r34 实际原文；新建原始材料由其原 source 提供，不由本表授予。

| 分组与完整原源范围 | 原 owner／predicate／consumer 与未证边界 |
|---|---|
| E01 [00:160–168](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/00_ARCHITECTURE_BASELINE.md#lineage-scope-and-actor-foundation) | Lineage／B01 与 B00/B03 consumer；初始发行区别于既有身份认证；仅原 governed Veronica service actor 分支，external principal 非新 actor／writer，不推产品或 Tenant 身份。 |
| E02 [01:138–149](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md#initial-installation-ownership-boundary) | Lineage／BP03／Audit 各守原事实；B01/B03/B16/B17 分别消费 staging/current／publication／expected-audit，无复制回执代事务或聚合 owner。 |
| E03 [04:179–187](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#bounded-first-installation-of-identity-and-governance-inputs) | 外部 commissioning authority 供原合法委任；B01/B03 只核一个精确全新安装，不能从绝对零信任、first-user 或管理员自证开权；既有原供给仍要先存根。 |
| E04 [04:188–198](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#independent-commissioning-input-and-exact-scope) | 部署组织独立指定合法原 authority 与材料/current 路径；B01/B03 不从 Git、机器、env/path/key/provider admin 或被求响应选委任来源。 |
| E05 [04:199–209](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#independent-commissioning-input-and-exact-scope) | 原 mandate/custody/材料供给者保原事实；B00/B01/B03/B13 消费精确安装／state allocation／环境／owner／初始主体／scope／actions／recipient／representation／期限撤销／claim/payload，缺维度非通配。 |
| E06 [04:210–217](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#independent-commissioning-input-and-exact-scope) | Lineage 只发既有 governed Veronica service actor；BP03 只准精确有限管理动作，不是 ClientApplication SP，不造 BA/产品/Tenant/Principal/外部 namespace/商业 grant/mapping。 |
| E07 [04:218–228](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#independent-commissioning-input-and-exact-scope) | 原披露／Handling／approval owner 各自准入；B03/B13 仅取明确 bootstrap 输入／表示。初始化不是业务执行，执行 Grant 链依源明确不适用，不因 unknown 排除，不产生 WO/Run/OAD/CredentialGrant。 |
| E08 [04:229–240](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#one-claim-separate-commits-and-handoff) | 外部可信 custody 供 durable exclusive claim／state continuity；B01/B03 在 seed 前核真实 uninitialized，两 owner 命名子步不互相耗尽，竞争首 claim 不可都提交。 |
| E09 [04:241–248](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#one-claim-separate-commits-and-handoff) | Lineage 局部提交初始 identity/source、current、claim 子步及耐久发布／应审计；BP03 仅经 mandate 明确合法窄路径核已提交事实，不依未来 target/OAD，staged 不普通消费。 |
| E10 [04:249–255](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#one-claim-separate-commits-and-handoff) | BP03 独立核 Lineage 当前原事实和委任，局部提交有限 governance/trust/read policy／claim比较／publication／expected-audit，不标 Lineage 或 Audit 已完成。 |
| E11 [04:256–263](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#one-claim-separate-commits-and-handoff) | 两 owner 各实际写入／交接重验原 current，耐久关闭初始化写权限及临时管理账户；原 custody 记录 terminal claim，不写 domain；closure 不因 reopen/restore/delete 倒退。 |
| E12 [04:264–279](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#one-claim-separate-commits-and-handoff) | B01/B03 与交接 consumer 独立核两 current 结果／关闭、terminal claim／发布／审计义务。限定 final-read 不被写关闭封死，交接后 commissioning-only read 失效；普通操作回原规则，认证非 eligibility。 |
| E13 [04:280–288](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#one-claim-separate-commits-and-handoff) | Audit Append Authority/B17 原合法认证／追加／披露，mandate 只给精确初始化 audit metadata 路径，无未来 OAD 循环或新 Audit root；缺合法 append 则不交接，receipt 不结应审计。 |
| E14 [04:289–296](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#one-claim-separate-commits-and-handoff) | 各原 authority 保委任/材料、claim continuity、Lineage identity/source/material 与 BP03 policy/current；B01/B03/读取方按实际边界重验，不以 signed历史/token active/PID/path/cut/cache 替当前，不递归未准入 target。 |
| E15 [04:297–307](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#retry-failure-revocation-and-recovery) | B01/B03 只在独立当前同 mandate/claim 下完成未提交子步或返回历史；变 payload 冲突，partial 不 eligible，revoked/expired 停新 use、保历史与未结义务。 |
| E16 [04:308–322](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#retry-failure-revocation-and-recovery) | 普通轮换由原当前治理，变更 partial 恢复另需合法 current mandate 绑定旧 claim/两实际 owner state。custody 独立保一用／anti-rollback continuity；restore/clone/空库非新安装，不可证明／custody 不可用停止，无离线 positive 或万能丢根恢复。 |
| E17 [04:323–328](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#retry-failure-revocation-and-recovery) | B19/B20 与后继 C3/C4/C6 原准入职责：不选 wire/crypto/KMS/store/服务拓扑，不创 Kernel 类型/公共 Port；真实原输入／依赖准入及运行验收独立，接受/Repository review 不执行安装。 |
| E18 [11:244–261](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/11_ARCHITECTURE_ACCEPTANCE.md#initial-installation-boundary-acceptance-obligations) | B19/B20／各 owner 的后继验收保正常、partial resume、轮换和 single-fault current/authority/scope/claim/closure/Audit/restore/业务非权/Kernel/maturity。fixtures 显式假设不是原委任供给证明。 |
| E19 [完整 R6:1359–1623](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/DECISIONS.md#bounded-initial-installation-profile) | BP03/Lineage/原披露 owner 和各 B consumer 消费完整 R6；新安装 section 与既有原供给 qualifier 分别处理，R5 不再有效；未改 Grant/A/B/own-cut/Handling/原 fixture 义务全部保留。 |
| E20 [11:378](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/11_ARCHITECTURE_ACCEPTANCE.md#oad-source-trust-and-lawful-read-acceptance-obligations) | 现行 OAD 治理引用明确 R6；是本地有效集引用校正，不把旧 R5/R4 作为新有效内容，也不减少原 source-read 验收要求。 |

E01–E18 覆盖编号成员新增非空文本，E19 消费完整有效 R6（含原未改义务和
qualifier），E20 校正现行引用。完整逐叶的 source→owner→predicate→consumer→
case、变更影响及原测试证据适用性仍属后继 C2/C3；不是本页二十行的退出结论。

## 未来场景分派

I 标签是按 accepted member04/11 原谓词分组的工作导航，不是新增 closed enum／
正式 Case ID 或原子义务总数。三个正常与十四个单故障场景均需后继细分与
实际执行；每个期望依据上表实际规范范围，不取非权威提案或本次输出为 oracle。
原 F6／Grant／OAD 等保留场景不被这十七组替代，也不能直接相加为唯一用例数。

| 分组 | 原前提／故障 | 必须保留的边界结果 | 规范组 | 待落实consumer | 状态 |
|---|---|---|---|---|---|
| I01 | 独立当前委任下全新安装，两个 owner 正常提交／关闭及审计结清 | 仅完整交接后初始既有 service actor／精确 policy 可供普通消费，不自动提供 CASP 产品映射 | E01–E14/E18 | B01/B03/B13/B16/B17 | not_executed |
| I02 | 同一有效 mandate/claim 下 Lineage 已提交、BP03 未提交的同 payload resume | 只完成未提交子步，不重发身份或复活关闭步骤，交接前不普通放行 | E08–E15/E18 | B01/B03/交接consumer | not_executed |
| I03 | 交接后的合法原治理 rotation | 当前原授权／精确 predecessor，不重开首次安装 | E16/E18 | B01/B03/原治理consumer | not_executed |
| I04 | Git／机器／provider admin／key 或自签响应替独立外部委任 | 不得初始化；原合法委任未知则不 positive | E03/E04 | B01/B03 | not_executed |
| I05 | 原 delegation／材料／owner current 过期、撤销或 unknown | 适用准备／写入／交接／读取边界均停新 use，不能只核准备时签名 | E05/E11/E14/E15 | 各原 current owner与B01/B03 | not_executed |
| I06 | 安装／环境／state allocation／source-owner／scope 串用或缺维度 | 精确绑定不符拒绝，不由路径／同 context 推同源或 wildcard | E05/E08/E14 | B00/B01/B03/B13 | not_executed |
| I07 | 外部 subject 冒充新 actor 分支、Tenant／Principal／产品／CASP | 不生成这些事实或扩大 lineage；既有 governed service 分支独立核 | E01/E06 | Lineage/B01/B03 | not_executed |
| I08 | 首 claim 并发、同 mandate 跨库或变 payload 重试 | 至多一个精确外部 claim；命名子步独立，冲突不能覆盖／再首发 | E08/E15/E16 | 原 custody与B01/B03 | not_executed |
| I09 | 任一 owner、closure、publication、terminal claim 或 expected Audit 缺失 | 保持 partial／未结义务，不普通消费；receipt 不替已提交事实 | E02/E09–E13 | B01/B03/B16/B17/交接consumer | not_executed |
| I10 | 初始 read 扩为目录／普通 A/B 或免 Handling／approval／原披露 | 不披露保护内容；合法 final-read 仍严格受 mandate 精确范围与原 owner 限制 | E07/E12/E13 | B03/B13/各披露owner | not_executed |
| I11 | 历史 receipt／token-active／旧 cut／PID／本地 flag 替当前知识 | 不能取得当前写入／交接／普通消费许可 | E11/E14/E16 | B01/B03/各原current consumer | not_executed |
| I12 | 初始 actor 获 wildcard、商业 Grant／业务执行／OAD／CredentialGrant | 禁止权利扩大；执行链的明确不适用仅限原建立动作，不由缺失推 N/A | E06/E07/E10 | B01/B03/业务action consumer | not_executed |
| I13 | closure 后 restart／restore／删除本地库／clone 同 mandate | 不变 fresh，不造第二根；独立 continuity 不可核则停止 | E11/E16 | 原 custody与B01/B03 | not_executed |
| I14 | replacement key 自批 rotation 或改 partial 后假装 absence | 须原当前治理或另行合法 recovery mandate，绑定原 claim 与两真实 state；不重开 genesis | E15/E16 | B01/B03/原治理consumer | not_executed |
| I15 | 外部 custody/currentness 不可用或丢根且无合法恢复路径 | 无 offline positive／万能 recovery，保留受阻及原义务 | E14/E16 | 各原 current owner与consumer | not_executed |
| I16 | publication／Audit／claim 回执越权写另一 owner 或闭合其状态 | 拒绝事实越权，不形成隐式联合事务／全局 current | E02/E09–E13 | B01/B03/B16/B17 | not_executed |
| I17 | fixture／Digest／接受记录／Repository review 被当真实委任／Gate／App通过 | 仅相应内容／架构结论，原来源准入／运行／成熟度独立，不创 Kernel 类型／public Port | E17/E18/E19 | B19/B20/全部C1–C7consumer | not_executed |

## 原追溯、实际可达范围与后继

- 29 CSV 为 r29 二十／r30 Grant 三／r31 OAD 三／r33 原供给三，各保原锚点。
  CT209 的 119 源／190 叶／218 未执行要求仍是有限旧 r33 子集，不通过统一
  行 offset、当前输入路径或 59 相同 payload 升格为 r34 全覆盖；U2、r30/r31
  未决全域差异与各原 owner 问题仍开放。
- 现有 Environment r29、Grant r30、BP03 local OAD／单映射 r31 及其它 loader
  保原输入。旧内部 mapping/current、SQLite 根、临时 provider 或 reported
  bytes 不是独立 commissioning mandate／custody continuity／原 Lineage／治理
  current／合法读取。新 profile 未由素材选择变成真实 producer 或正面权限。
- 真实 inputs 可核之后才选有限实现和成熟供给机制／版本准入，不能为推进
  增加 always-unresolved wrapper 或自签材料。不用配置／目录／Blueprint接受
  自证原输入。新增 profile 不创建公共安装 API、Kernel 类型、actor 分支或
  未声明的通用恢复；缺合法原输入／当前性就保持 unresolved 或停止新 use。

下一有限片先拆新增安装原文的有限逐叶追溯与依赖影响；C1 本片只固定完整
新设计输入及差异，C4 编码／当前实现、C5 发行闭包、C6/C7／Application 与
真实初始化资格各自独立，不由内容测试／双审或本表路由推导通过。
