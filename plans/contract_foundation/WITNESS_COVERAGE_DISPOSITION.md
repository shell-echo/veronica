# r34 Witness覆盖、独立性、执行与Evaluation当前处置

## 当前范围与可读入口

[CT285](../CT285_WITNESS_COVERAGE_DISPOSITION.md)处理272旧入口：O-05-0047至
0313，以及0842/0844/0847/0848/0853。扣除[CT284的53行](WITNESS_DESIGN_DISPOSITION.md)
后，它们恰为原BP05表剩余以M10为首source的全部记录；不是当前全域义务
总数，也没有覆盖其余Gate/subject/Environment/Evidence/freeze所有义务。
0842包含非Witness restricted-test producer，0853保readiness/production
的原source和独立许可，不因主源为M10把这些边删掉。

当前权威为[C1完整accepted r34](BLUEPRINT_INPUT_SCOPE.md)。原
[bp05 860行](traceability/bp05_obligations.csv)、原32表、CT284的53/39和
机器/pins均保持。新内容为：

- [272行当前处置](traceability/r34_witness_coverage_disposition.csv)：保存逐原子
  要求、当前原文、当前语义profile、owner/角色拆分、生成/消费phase、适用性/
  条件owner依赖、具体已有coverage、缺项与正常/单fault/unknown预期。
- [74行分派与复用](traceability/r34_witness_coverage_gaps.csv)：43个新工作项、
  31个WD scoped引用；每项有全部反向父ID、实际工作/责任/适用域，以及正常/
  负面/unknown/replay/phase错置要求。所有缺项仍open、case仍not_executed。

272、43、31及2,146条直接工作边/367条上下文关联是本片Repository处置数量，不是平台atom、
测试总数、source认证或Gate结果。当前分派不宣称C3实现或全域C2完成。

## 当前原子要求与语义profile的关系

父表`current_atomic_predicate`复用原有效人工分解的本type原子要求，逐项由
当前完整原文和本片`current_interpretation`核定其适用含义；不是因literal
相同便自动升r34。每行还要合用当前profile/phase/条件依赖，不能单独把旧
泛化字段模板当所有type共用head、来源协议或前置。原source字面位置复用
CT280，当前owner/数据与控制输入的含义在下列profile另作裁决。

| 旧入口 / WC profile | 当前必须保留的关系 | 本片具体分派 |
|---|---|---|
| 0047–0058 / 01 | Core exact lineage、grant、admission、一个WorkOrder/root、bounded invocation、normalized outcome与Artifact/明确无Artifact；state与audit/recording/telemetry分开 | BP03发相应grant、BP01在自己事务创建，不写别owner事实或新增future grant/instance前置OAD；每lineage/伪service/duplicate/absence/private ID错误独立核 |
| 0059–0069 / 02 | classification/Port/Profile/scope、各自discover/resolve/dispatch与Provider chain、operation auth、attempt knowledge | 当前source/Binding/config、缺semantic completion与unknown dispatch分别处理；仅真实需三原fact的chain附WC-G42，不把全Provider lifecycle标未知 |
| 0070–0081 / 03 | governed Spawn/direct-child Handoff、child grant/accounting、结果传播/取消/Workspace贡献 | self/ancestor/sibling/cross-tree/cross-WorkOrder和late resurrection逐原边界；parent OAD不消费future child grant，协作edge不授authority |
| 0082–0092 / 04 | source cut、provenance/precedence、allocation/loss、fork/merge、Artifact promotion | Context/Workspace、Artifact、data/content各自原owner；Memory仅实际选择原fact/cut/reuse时附WC-G41，不默认Context Authority补writer |
| 0093–0108 / 05 | source+Outbox本地原子、独立Inbox/receipt、pause/cancel/crash/checkpoint/fence/migration/reconcile | 不扩成全链共同事务；commit/receipt前后crash、clock跳变/暂停、generation/Lease race、possibly-dispatched retry和第二次crash分别保知识 |
| 0109–0119 / 06 | snapshot/event gap、exact chunks/ranges、授权/目的地/receipt；partial与semantic final分开 | duplicate/overlap/missing、stale cursor、late cancel、Backpressure、错Digest/recipient和cleanup失败不造final或第二completion |
| 0120–0131 / 07 | 两产品各Client/Tenant/Principal的隔离，shared/private、Credential/content/export、实际cleanup各自原owner | Credential last-use/rotate不能改名approval-use；nested injection/media/stale scan/no-export/销毁不确定各自拒绝新effect并保未决 |
| 0132–0151 / 08 | semantic recognition/decision、applied Entry、reservation/correction/reversal/late original、closure/reopen/finalization | 原Accounting与BP04 application/reconcile分开；unapplied不当已应用、pending dispatch不当零，telemetry不造usage，原fact不改写 |
| 0152–0163 / 09 | classification有序完整、purpose Handling、privacy/consent/share/revoke、logical deletion和全部copy physical convergence | Data/Export/Content/物理owner各自；decision/共享key擦除/backup restore不当全删或匿名，Memory只条件依赖 |
| 0164–0174 / 10 | model与non-model/各阶段关联，sampling/no-export/redaction先于export，backup/restore/rotation与usage单向投影 | 不强加model-only字段；required evidence不可得则该operability义务不能pass，不把observation当current domain fact |
| 0175–0182 / 11 | selected exact Profile自身role/spec/SDK/impl、conformance、两real及不改consumer替换 | 当前accepted empty只有零per-profile成员；本coverage及Kernel两real仍required；unknown声明不算空，也不借别Profile义务或下游加target |
| 0183–0187 / 12 | 四scope治理case独立required；admitted synthetic normalized integration与协议支持分开 | shared/private及foreign Lineage拒绝仍须；wire兼容另按BP02精确角色/spec/SDK/implementation和conformance |
| 0188–0194 / 13 | reference/probe/mock/replay/wrapper/改endpoint-model/同stateful engine均不能凑第二real | reference/probe保自己oracle/侦测用途，不以不同名字、source/Digest断言发真实独立性 |
| 0195–0206 / 14 | source/build/dependency、state、transport/lifetime、adapter、independent failure、actual work及fixed normalized consumer分别证明 | WC-G29至33拆维度；共享stdlib/infra本身不否独立，同authoritative engine不算两个；每实现可有各自合法Environment并明确比较 |
| 0207–0213 / 15 | positive parity、duplicate/idempotency、cancel、failure、partial/unknown、recovery六类不改consumer替换 | WC-G34保完整真实行为证据；Kernel与每nonempty exact target分别计数，T5/replay/普通Kernel provider不自动成Profile实现 |
| 0214–0226 / 16 | 每required branch同execution个别passed/failed/unresolved；负例须原outcome及每effect自己的absence/cleanup | WD-G12/19/22/27按各自scope复用；domain expected unresolved若规则允许且全部absence有效可满足负例，缺/invalid证据自身的unknown仍阻branch passed；aggregate不覆盖 |
| 0227–0233 / 17 | ordering/repetitions/seeds/fault/counts/threshold先定，确定性无冲突，非确定性完整分布/uncertainty | 不删failed挑best；implementation/env drift使受影响观察失效，新执行新identity及原因，旧历史不改 |
| 0234–0243 / 18 | actual MinimumTestAdmission、BP03、resource/data各自当前输入 | 设计/Ref/Applicability不授实际执行；Witness success不授install/activation/business/formal/traffic/freeze；供给/信任/OS未闭执行继续关闭 |
| 0244–0245 / 19 | Evaluation Authority只写Profile/Decision，必需消费仅ProductionReadinessGate | 早期研究不阻/满足Kernel freeze，不替Module兼容安全；deployment/readiness/Approval各自事实不归Evaluation代写 |
| 0246–0279 / 20 | 33个字段组各自native输入、合法来源、支持域/单位/阈值/sampling/cleanup/window执行前冻结 | exact Kernel/Contract/App、formal set、env/data/Handling、evaluator/model/offering/Binding/prompt/Skill/Context policies分别核；future measurement非Profile前置，unknown classifier/auth阻执行 |
| 0280–0290 / 21 | 六metric group独立，quality不替Kernel/Contract/security/reliability/compatibility | WC-G35至40分别核quality、Artifact正确性、latency、原technical cost、human intervention、operational recovery；cost源member05，不能用telemetry估计或缺测填零 |
| 0291–0302 / 22 | EvaluationDecision恰satisfied/not-satisfied/unresolved，所有required threshold及applicability成立才satisfied | 缺源/invalid/unknown measurement仍unresolved；negative只影响bound deployment readiness；model/prompt/data/evaluator/activation/env/threshold改变需新profile/execution，旧satisfied不静默沿用 |
| 0303–0313 / 23 | 指定单项架构反例独立：Kernel waiver、借modality、unbound/cherrypick、假real、错subject/authority、score、安全/phase/no-export | 每项预期outcome与全effectabsence/cleanup分别证，不用多错综合失败掩漏，不把负例成功改成domain成功 |
| 0842 / 24 | restricted-test executor、Witness execution、branch verdict各真实producer与原payload分开 | WD-G22/23/27/33只按实际类型复用；不自设BP05-WitnessObservation authority或让runner代签 |
| 0844 / 25 | evaluator/threshold/repeat/seed等具体值各原issuer与合法范围 | WD-G07/16/29/30/36分项复用，GateDefinition issuer不自动拥有所有原policy；看结果倒定值拒绝 |
| 0847 / 26 | atomic obligation-owner map、native source/cut、合法observation与实际消费各自关联 | WD-G01/05/08/09/10/24/26/27/38按对应关系；coverage key、owner摘要hash、expected和响应不能自补source；Scenario自身选择仍WD-G28待决 |
| 0848 / 27 | real source/build/state/lifetime/adapter、actual work/替换和独立失败完整证据 | WD execution/row关系只是其中部分，另WC-G29至34，不能Reference/T5/同engine包装凑数 |
| 0853 / 28 | 每metric原source、actual evaluator、data/env/formalset，readiness与Approval/商业/BP03独立许可 | WD-G29/31/36/37/38及WC-G35至40保member12第106–125行实际production边，不把readiness当traffic或score当usage |

## 三组条件上游缺口

WC-G41挂[Memory六原行](traceability/bp01_obligations.csv)O-01-0103至0108，
WC-G42挂[Provider三原行](traceability/bp02_obligations.csv)O-02-0759至0761，
WC-G43挂[approval-use原子四行](traceability/bp03_core_obligations.csv)O-03C-0249
至0252。它们只是已核U2在本片实际输入分支的依赖，不创建新owner/key，
[CT279](OWNER_ALLOCATION_BLUEPRINT_PROPOSAL.md)和[CT283](SCENARIO_SOURCE_SEMANTICS_PROPOSAL.md)
均未接受，不能当答案。

父表`conditional_owner_dependencies`写明触发条件：未选择Memory原fact/cut
的Context/Workspace不因G41自动受阻；已明确的Provider configuration/
activation/instance不被G42整域变未知；没有approval要求的普通操作不因
G43受阻，Credential last-use也不改成approval-use。另一方面，确实需要
这些原输入的分支不能凭coverage/expected/pass标签把原缺口抹掉。原source
role待核首先按C3核，不凭无服务/代码断言另一Blueprint缺口。

## scoped WD复用与实际读取

74行子表中31个`reused_scoped`条目保留WD原ID/工作/五类预期及`reuse_of`
精确本地定位，反向父项只描述本片272的新消费关系；原CT284表不改。这
不是31个新增任务，也不扩原WD scope。当前语义profile是WC-G01至28；
WC-G29至40拆独立性维度和metric源，WC-G41至43为上述条件上游依赖。

父表`gap_ids`与子表`legacy_parent_ids`只记录该原子要求自身的直接工作；
`context_gap_ids`与`context_parent_ids`另反查完整Profile、原读取边界及后续
消费者工作。每个context还有`context_relation_notes`说明对象与实际phase。
context不是可删除义务，也不构本字段初发或本Decision发行的既存事实前置；
到其实际source/read/measurement/Gate/production阶段仍须满足原scope。
这两类是Repository工作关系，不是新增平台分类或可直接运行的Gate图。

EvaluationProfile逐字段处理：exact Contract直接关联本Contract/native定义，
cleanup字段直接保前定native要求，实际cleanup/absence保WD-G19 context；
metric/unit/source authority声明不要求未来WC-G35至40测量值。具体前定参数
来源直接复用WC-G25，不将WD-G16后续处理repeat/measurement的全部case当
字段完成条件。WD-G33实际test/formal环境、WD-G36 measurement/readiness、
WD-G38实际protected读取亦按各自phase保context；并未给纯字段加未来许可。

原metric记录可以忠实含不达标/未知值，EvaluationDecision消费自身所需有效
measurement/evidence；后继GateResult的EvidenceManifest/Bundle不先成为这两者
的发行前置。WD-G31仍在后继Gate阶段必需，WD-G37 ProductionApproval只在
对应生产边界，不先于Evaluation Authority/Decision。原metric与Decision所需
证据保WC-G21/22及对应source工作，不因移为context被省略。

子表主要来源并集是该工作所覆盖直接父要求的阅读上下文，不表示每个父字段
强制全部段落；仅有context的工作保自己的适用源。
`reuse_of`为原WD责任的引用，真正恢复须两表一致理解；原WD typed Definition、
execution/source、lawful reads、C4迁移不因被引用就已完成。

WD-G38仅实际读取/处理protected source时适用：原classification/privacy/
lifecycle/export/content predicates→exact Handling→BP03 final OAD及source
披露/current重验。OAD A/B仅exact OAD/control对象，Scenario/measurement不
在其豁免集合。设计字段/计划Ref不预存未来execution授权；实际读取本身
也不因“还在设计”免权限，响应/clock/自身Digest不能补初始trust。

## 旧机器素材的实际处置

[CT281设计关系](WITNESS_BRANCH_BINDING.md)及[CT282整体内容](WITNESS_SCENARIO_CONTENT.md)
已有typed root/branch/row、逐owner/outcome/effect、null absence和完整声明
反查，20/21有效测试按未变范围复用。它们未核完整原链/native predicate、
真实observation/source或actual verdict。parent按具体family写其覆盖，不
把`Definition`存在或十五coverage key当total mapping。

[CT47](../../spec/contract/candidates/witness_execution_v1/README.md)和
[CT48](../../spec/contract/candidates/evaluation_v1/README.md)均锁r27，保持
原pins和机器输入。前定schedule、报告/失败保留、阈值/单位/缺测与readiness
consumer等算法/反例可参考；CT47的共同Environment、BP05-WitnessObservation/
Independence自设标签、聚合absence、synthetic permit/verified不能照搬为
当前r34事实/原source/全effect证明。CT48 source_kind、validity=verified和
protected guards同样不提供measurement真实性。C4的唯一实现/consumer及
全部版本迁移仍复用WD-G39保持open，不把此文变成当前实现选择。

## 当前来源与验证边界

当前32个旧source单位的实际位置如下，复用CT280有效定位；当前语义已由
上文profiles/逐行表与跨owner条件另核，而非以位置相同自动宣告义务满足。
完整同包有效ADR-BP05-001-R1在3360–3389，BP05-004-R1在3450–3479；表里
MD单位是其中对应原句，不能省略同ADR其余约束。

| 原source unit | 当前r34规范成员 | 当前行 |
|---|---|---|
| M10-U0004 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 12–21 |
| M10-U0006 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 25–34 |
| M10-U0007 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 36–39 |
| M10-U0010 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 43–43 |
| M10-U0011 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 44–44 |
| M10-U0012 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 45–45 |
| M10-U0013 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 46–46 |
| M10-U0014 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 47–47 |
| M10-U0015 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 48–48 |
| M10-U0016 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 49–49 |
| M10-U0017 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 50–50 |
| M10-U0018 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 51–51 |
| M10-U0019 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 52–52 |
| M10-U0020 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 53–53 |
| M10-U0021 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 55–60 |
| M10-U0023 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 64–68 |
| M10-U0024 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 70–79 |
| M10-U0025 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 81–86 |
| M10-U0027 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 90–96 |
| M10-U0028 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 98–105 |
| M10-U0029 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 107–109 |
| M10-U0031 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 113–119 |
| M10-U0032 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 121–129 |
| M10-U0033 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 131–136 |
| M10-U0034 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 138–145 |
| M10-U0036 | [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md) | 149–155 |
| M11-U0074 | [11_ARCHITECTURE_ACCEPTANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/11_ARCHITECTURE_ACCEPTANCE.md) | 162–168 |
| M11-U0077 | [11_ARCHITECTURE_ACCEPTANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/11_ARCHITECTURE_ACCEPTANCE.md) | 182–191 |
| M12-U0028 | [12_EXTENSION_AND_KERNEL_FREEZE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/12_EXTENSION_AND_KERNEL_FREEZE.md) | 106–111 |
| M12-U0029 | [12_EXTENSION_AND_KERNEL_FREEZE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/12_EXTENSION_AND_KERNEL_FREEZE.md) | 113–125 |
| MD-U1354 | [DECISIONS.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/DECISIONS.md) | 3374–3374 |
| MD-U1393 | [DECISIONS.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/DECISIONS.md) | 3464–3464 |

本片选择集以外的数量不推新全域分母；与CT284合计是325个旧入口已有当前
处置，仍非“当前BP05已全部闭合”。其余旧Gate/subject/env/Evidence/freeze、
当前r30/r31/r33/r34增量及完整传递/原子穷尽按各自输入继续。C3缺项全部
open，五类预期均not_executed，不把字段数量作已跑测试。

定向检查通过：272选择/自然模块无漏且与CT284不交叠、43新/31 scoped
引用、2,146直接/367上下文关联、32独立选定当前位置、条件U2及原WD工作/五类要求、
CSV往返、十一白名单/58新增本地链接/UTF8LF/diff。初审一条P2指出共享分派
误作字段或Decision前置的歧义，已按上述关系/phase修正；[独立实质复核](CT285_REVIEW.md)
两路均0/0/0，原P2关闭，无必要finding。登记新增review链接共59条，表的
实质内容未因登记改变；发布/实际远端另核，不预称完成。
没有机器行为变更、新领域测试、SDK/VM或Gate运行；C1仍r34、r35/r36无
真实owner答复，安装执行继续关闭。
