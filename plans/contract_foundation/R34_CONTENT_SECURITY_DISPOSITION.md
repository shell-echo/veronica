# BP03R3 原890父的当前r34处置与剩余规范

[CT298](../CT298_R34_CONTENT_SECURITY_DISPOSITION.md)按[完整accepted r34](BLUEPRINT_INPUT_SCOPE.md)
处置O-03R3-0001..0890全890父，覆盖ContentSafety、Interpretation、SkillSafety、ArtifactScan
四原authority及原consumer/action/失败/phase。它是有限C2分派，不是当前唯一义务总数、
完整C2/C3退出、真实source/current或Gate通过。

## 当前三表与原始字段

| 资产 | 已形成范围及读取方式 |
|---|---|
| [逐父处置](traceability/r34_content_security_disposition.csv) | 890父保原ID/sourceunits/owner/consumer/predicate/role/surface/适用性，给currentphase、具体工作、源、有限机器子覆盖、条件依赖与剩余工作。legacy_record_ref联接未改原表的完整16列，含三case、原实现状态、notes/followup。 |
| [工作](traceability/r34_content_security_work.csv) | 98新R3工作＋8scoped OA＝106行。989 direct与694 context父-work关系分别反查；source-work也分别反查。8OA保external_work_ref、原owner/五类预期及external_context_sources，scope只限本片真实接口。 |
| [来源](traceability/r34_content_security_sources.csv) | 原243来源逐kind/原处置/reason/原parent保留，242literal、1member07包revision声明identity更新，当前四ADR范围已定位；另2已有source-read上下文、2条件classification-binding规范补充，共247导航条。不是247新规范atom或source认证。 |

以legacy_obligation_id与[原890行](traceability/bp03r3_obligations.csv)联接，读取原完整字段和
case_positive/case_negative/case_unknown_failure。以legacy_source_unit联接[原243来源](traceability/bp03r3_sources.csv)。
两原表不改，完整原含义可由tracked内容恢复，不依Git。metadata/context空parent有原结构
理由，不作runtime N-A。direct/context父-work及source-work分别互逆，不把关系数量当通过数。

分类依赖补充源由additional_current_source_ids单列，原sourceunits/direct来源保持原243
联接；source表additional_parent_ids反查实际48父及4工作，来源为member06:82–86、124–132。
只在实际classification-dependent分支生效，原owner先独立绑定完整current DCD identities/
revisions/order/outputs与每source/representation coverage，DHA后比较；不强加全部R2谓词、
新nativewire字段或futureDHD/OAD。revision/order/output/单coverage缺项各自拒，unknown
不能自称independent/N-A，旧序列不续newcurrent。此规范与OA source-read上下文分开。

原30条source-case仍not_executed，每个列表成员/单fault/type/pattern须按原意分别实例化；
原文必然联动的条件不拆成伪独立成功。两个额外context只复用既有A/B/ordinary规则，
没有新增独立case计数，也不复制整OR31379父或声称其机器通过。

## 发行、负面记录、current与实际消费

四type各保完整namespace/key、opaque identity/revision及不可变payload和原source绑定。
每type有独立的完整payload、初发/幂等、后继、负面后继、即时drift失效、实际positive消费、
损坏恢复、上游Ref、exactactionDAG及canonical证据guard工作。namespace不因共部署或
共DB合并；同原type/完整key初发竞争最多一head，不同type/owner/key合法head可并存。

**四type首发absence与后继CAS均已明确**，不能复制R2 firstpending。same-idem+same-payload
是原同次发行，异payload/staleabsence/竞争初发拒；后继逐exactpredecessor identity/rev/Digest
与expected-current原子比较，stale/fork/duplicate/reorder/竞争不隐选winner。此规范不证明
实际服务已实现可靠CAS或真实唯一current。

ContentSafety/SkillSafety只satisfied、Interpretation只allowed、Scan只passed可对相应exact
当前消费提供有限positive。各type原outcome集合分开，failure/revoke等触发词不额外造
outcome。合法denied/failed/unresolved可按原规则发行；duplicate/noncanonical坏payload须
拒发行和消费，不能只改negative outcome洗白。canonical key/order/coverage维度逐type核，
不移植R2 authority+identity排重键、旧numericrevision/contextkey或JCS排序为全域规则。

已知drift在负面后继pending时就阻旧positive消费，历史不重写；cache/receipt/samebytes/
latest/current/旧成功不恢复。multiply-current/damaged停止消费及后继，保冲突immutable
证据并进入单独治理恢复；BP04只能恢复或隔离storage，不能选择semanticwinner。

每actualconsumer核exactidentity/rev/Digest/subject/lineage/mode-action/purpose/repr/policy/
evidence/coverage/expiry/上游current。发行时head快照和静态Ref不证明实际消费时当前。
完整source/current/负面与失败重放协议先由C3定义，再由App提供真实producer/reader/
认证与持久执行；缺规范不能用“归App”消失，未部署也不自动变Blueprint缺口。

## 四种安全含义及生成顺序

ContentSafety只缩减原predicate，不写BP01role/precedence/sourcecut/intent，也不使内容真。
nested/quoted/encoded/stego、Memory/检索/Tool/Provider/model/多媒体/metadata/自称system/
generatedToolcall均仍subject；其自身claim不能补authority/provenance/policy/coverage。
sameTenant不授跨Principal，privilegedintent/Toolargument/callback仍走完整正常链。

Interpretation一revision一exactmode，已列八名称非closed全集；unknownextension failclosed，
被当前policy正式认识且充分覆盖的extension不因不在八列而拒。opaque不授parse/decode/
render/model_consume/transform/execute/control。polyglot/active/encrypted等须按exactmode
和完整closure/currentpolicy覆盖判断，不能把旧模型保守拒绝提升成永久禁止；MIME/filename/
wrapper/magic/history/sandbox或parser成功不证明模式许可、完成或资源硬界。

Skill绑定exactBP02classification引用，不等于必须executable-bearing。declarative_only仍需
current安全及对应interpretation；executable-bearing不自动deny，须exactcapability/isolation/
scope/dependency/provenance/policy全覆盖。实际execution同时需两个独立predicate及自身
Handling/OAD和适用BP02后继资格。跨Skillcontent/ArtifactRevision复用scan仅经accepted
exactidentity/revision/Digest映射；bytes/path/name/Provider/Importer/installlocation或Port/Profile
mapping都不能代该接受。缺映射只阻复用分支，独立原subject判断可继续。

0872只检declarative当前Skill与所选interpretation-mode和non-grant，分派W19/SK06/IN06/W22，
不把实际execution的DHD/OAD/BP02资格当该predicate case前置。W20仅0636/0637真实execution。

Scan语义writer是Artifact Scan Authority，engine只供保护观察。passed须完整当前policy
required closure、无unresolvedregion、exactsubject/rule/evidence匹配；每unsupported/skipped/
timeout/error/encrypted/unreachable region都须保留，exit0/cleanProvider/oldpass不能补证据。
新content/repr/output或policy/rule/profile/engineinput/coverage漂移需新exact判断，sourcepass
不继承给output。BP02保completion/eligibility，BP04保attempt/timeout/retry/resource/cleanup。

R3原predicate不消费自身或本次未来决定及downstreamHandling/Auth/attempt/completion/
eligibility/delivery。真实scan/parse/decode/render/modelconsume/transform/install/execute动作
在dispatch前仍需自己的currentDHD/OAD。准备/治理动作有其合法输入及许可，不能以产生
predicate为名豁免，也不能为消环把未来输出预存。无合法无环路径只停该branch；新增
豁免/原含义须返Blueprint，四type已有first规则不能替代实际action/evidence生成DAG。

## 9来源、4证明、1phase及真实接口

| 原父 | 当前缺项及可继续边界 |
|---|---|
| 0847–0855 | ContentSafety policy；Interpretation processor/profile/policy/resourcepolicy；Skillpolicy；Scanpolicy/rules/profile。四decisionissuer不自动发行上游。先补exactpayload/原issuer-reader/currentkey/适用失败，需新归属/key才返原Blueprint。 |
| 0856 | scanneridentity/version/attestation的独立可信producer/保护认证和subject-engine-rule关联，非自报/exitcode或平台publicidentity。 |
| 0857及0840–0843 | 每type canonicalevidence/coverage的原source、规范键/序/唯一/覆盖维度；坏候选拒发行，不用negative outcome洗白。 |
| 0858 | acceptedSkillArtifactmapping的issuer/接受规则及exactcontentidentity关系；只限跨身份复用。 |
| 0859 | 原authority/key unique-current可验证协议与损坏状态单独治理恢复入口；普通first/CAS已明，不由storage恢复选择语义赢家。 |
| 0860 | 各actualaction currentpolicy DAG、requiredsource和证据产生phase及许可。未闭只阻affectedbranch，不造内部privilege或genesis/A豁免。 |

8scoped OA仅OA-G18/19/20/21/22/42/46/51。R3原proof须独立合法路径；A闭集合不含R3
authority，DHA/DCA不能代证其它owner。OA21/22只所选路径确实读nativeOAD自身时，B需
自己的完整Handling/原proof/owncut且无第二OAD，不给每个R3record发行强加B。OA18只真实
selectedtransport，OA42保cut后actualcurrent，OA46保ordinary方向。两个context源为
member06:104–144、member04:438–508，不把R3加入A或将localserialization改remotequery。

A03/A04/A05各实际consumer须有本action的适用矩阵；应用标签不转writer或默认授read。
Memory6/Provider3/approval-use只在实际required原fact/route/nativeuse分支保持U2，不挂全R3。

## 有限机器复用与当前未证

CT26 content_safety_v1有r27 samePrincipal技术read下CT07原source/role/precedence、head/
发行/消费重验并接CT22/CT15；policy/issuer/context及上游current仍protected。CT27的closure/
prerequisites/inputs只有model_consume实际接CT26/CT22/CT15，其它mode供predicate。CT28有
CT13package/classification/manifest与owner/graph/input/consume，creator/samePrincipal有限，
其它Safety/R2为protectednormalizedprojections。CT29有CT11history/source/content和head/
decide/consume，真实scanner/closure完整性仍protected。它们保原r27profile，均不重标全r34。

CT293–296仅商业projection的DHD声明接口，没有完整R3nativepredicate，不能据此登记
真实四owner组合、producer/current、nativeevidence、acceptedmapping、actualaction或整父实现。
原32表/CT297三表/机器/Blueprint/C1不改，所有C3open、30source-case未执行；静态核查和
静态核查通过，修正独立双审各0/0/0、两原P2关闭。r35/r36仍待真实owner回复，供给信任/OS/kernel/安装执行停止点保持，
[完整C2/C3退出](CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)不缩。
