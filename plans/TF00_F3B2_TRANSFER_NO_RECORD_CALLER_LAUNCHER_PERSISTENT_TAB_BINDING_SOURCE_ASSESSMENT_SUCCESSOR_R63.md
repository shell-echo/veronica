# TF00 F3B2 transfer no-record caller launcher persistent-tab-binding source assessment successor r63

## 状态

`blocked`。P0 independent exact-plan review=`0 blocker / 0 major / 0 minor`。P1曾进入
`{r63, in_progress, source_assessment, eighteen-path-assessment-ProjectControl}`、token=`r63-source-read-v1`；local nodes1..11按序完成，
external nodes12..15各完成一次create、initial output read与同一持久对象direct close。Node16 create在30秒内未完成导航，tool明确返回
tab ID `11`但未成功返回可供direct close的对象绑定；按stop规则立即停止。唯一允许的tab inventory随后因Mac锁定且自动解锁失败而未能
取得状态，因此node16遗留tab是否存在及known task-tab closure均不可证明。Node16未形成SourceNote，nodes17..18从未启动，P2从未开始。
R63无active phase或剩余source授权；未运行Python/tests/target process，未查询/修改service，未安装dependency，未stage/Commit/retry
F3B2 target/F3B3/BP05。

R62 P0 exact-plan review=`0 blocker / 0 major / 0 minor`，但P1 node12 create在成功创建tab后因未声明JavaScript变量而丢失对象绑定；
为精确关闭tab执行的`getTab`形成禁止的second snapshot。该tab随后关闭且final in-app tab inventory为空，nodes13..18从未启动，
无完整notes/reduction/P2。R62 frozen blocked，hash=`4e37b9730f9ab00ff2b9aec0f6ce37d966e7dbab8049cdae7380b868d70f84ea`。
R63不在R62内retry；它为每个P1/P2 create固定唯一持久`let`变量，并只允许该对象直接close。

R61 P0 exact-plan review=`0 blocker / 1 major / 0 minor`：external SourceNote可含未被reduction引用的quote，而P2只复读实际
external refs；R61又不保留full initial output，因此dangling quote可逃逸source substring/provenance复核。R61 frozen rejected，P1/P2
从未执行，hash=`a4bfb8dff8b749c9578a29847486ec6b503bf057a1a926fcd5c38711b106a6c6`。R63不在R61内修补；它要求external quote
集合精确等于实际external refs，并由P2复读每个含quote的external note。R60的15秒timeout问题仍由30秒create/close界限与不保存
full accessibility snapshot的exact quote记录处理。

P1执行期间，本计划与三个external readers使用的稳定Repository断言是
`RepositoryStateAssertions={r63-contract-absent-v1:absent,r63-application-absent-v1:absent}`；它只陈述当前Repository中无accepted
Contract/Application输入，不定义两者是否为architecture requirement。

## Frozen and protected inputs

- frozen r49：`b48a77e787ceb832edd3207a1b6292a5865bf10e362b10f66b98d71b92f16324`。
- frozen r50：`b7a14cc0b7bed741f512aa1c22b4e5f8ab5300635ee7e8853cdc4a64ca746cbf`。
- frozen r51：`79d601c513a6c36d28d2363437bd55161cbfb68f2dc14b6c818785a4be506eae`。
- frozen r52：`9b1502153328df3d04fb071638ea14154414452c8dfeac83280f802d5de7d286`。
- frozen r53：`8b228da162515f7d7576c71aef653699e49c2873246a6b0d688ab6b2d53bb737`。
- frozen r54：`7a90e1ace2ae7330a00c5a02cba4a88532959c889b506455934e6b0fb4b261ce`。
- frozen r55：`b45aec2eb17d56c9e73e9b079aba0c0337576a662de2c9bb046646a9fa8dec37`。
- frozen r56：`54f20186537b165bc2390fb5b77b7bbc8095296d775d0c48da4cc48174604e6a`。
- frozen r57：`f05d8bf485fd1742e55cc2009ad16017d8a107ae847be1be11289cf958880667`。
- frozen r58：`fbdd90c95a4d1b0ad38cf798fab9407c52fa5086e1170a1faa9025c60848c564`。
- frozen r59：`09239aeaa6271b716b2f2937533d2d3c7ee24427811b7b60ec84c10b0f37e126`。
- frozen r60：`81d8e51dde692c7933558098d10ca9664a85d72480dcead9b7d374bedc22af0c`。
- frozen r61：`a4bfb8dff8b749c9578a29847486ec6b503bf057a1a926fcd5c38711b106a6c6`。
- frozen r62：`4e37b9730f9ab00ff2b9aec0f6ce37d966e7dbab8049cdae7380b868d70f84ea`。
- protected accepted r48：`0bc362345070a4361547ec9fdd5ba5b2f736c80f180f6d12d7bab5a45988c15a`。
- protected accepted r30：`542fe06a96ad46e2d5b20c97f7c63e7dfdc3f92199805473ca262d3a72e5ab1a`。
- protected accepted r26：`35c23348e880ac12ba667e2c33153cd1596ee52a010afef498b77c4d1cae8efd`。

Hashes只用于Repository preservation；rejected plans只有correction provenance，不是semantic/capability input。

## Scope, non-goals and authority classes

Scope：只读评估direct mature process-controller baseline与pre-existing supervisor/caller-verifiable result-channel directions；先归纳
mechanism facts，再只由accepted r24解释architecture delta，最后由Repository rules/current state确定下一阶段。任何非route
field未闭合时保持K0 blocked。

Non-goals：不prototype/compile/test/executecandidate；不安装/注册/加载/启停/卸载/查询service；不读launchd database/process
table/login items/credentials；不创建bundle/plist/entitlement/certificate/socket/Mach service/XPC/VM/container/scratch；不修改
`feasibility/**`、`spec/**`、`modules/**`、R49-R62或accepted r24/r26/r30/r48；不采用dependency，不形成public API/Contract/
Gate/Evidence/Application/TF00 report/maturity，不授权Commit/push/retry/F3B3/BP05。

Evidence classes exact且对每条quote互斥；source node声明非空`allowed_quote_classes`，quote声明其中恰一个`evidence_class`：

- `architecture-authority`：只允许accepted r24 local nodes 2..8；只这些nodes可定义Veronica fact writer、authorization/Credential、
  Sandbox lifecycle、public extension/compatibility与deployment trust architecture。
- `repository-state`：root `AGENTS.md` node 1与accepted ProjectControl nodes 9..11；只定义阶段顺序、accepted record和Repository
  操作，不定义Veronica architecture；current absence另由下述four-reader assertions证明。
- `mechanism-reference`：ProjectControl current-mechanism陈述nodes 9..11与external nodes 12..18；只描述candidate/current
  implementation fact，不分配authority或dependency acceptance。

Nodes 9..11各允许`{repository-state,mechanism-reference}`，但其每条quote仍只能选择一个class；同一quote ref不能跨class使用，
也绝不能成为architecture ref。External pages与`docs/REFERENCES.md`都是non-authoritative design references，不能产生maturity/
selection/acceptance。

## Closed inventory and custom boundary

| ID | Direction | Assessment boundary |
|---|---|---|
| `K0-retain-blocked` | 保持r48 fail-closed与R54 blocked | mandatory fallback |
| `K1-smappservice-launchdaemon-xpc` | privileged LaunchDaemon/Mach/XPC service | registration/system identity/client auth/result/uninstall/authority |
| `K2-smappservice-agent-xpc` | user LaunchAgent/login-item/XPC service | same-UID不等于hostile confinement |
| `K3-launchd-per-request-job` | launchd per-target job delegation | private/unsupported semantics与pathname result不成为平台事实 |
| `K4-quicksand-supervisor` | Microsoft Quicksand VM supervisor | exact release未锁；dependency/upgrade/exit独立治理 |
| `K5-boxlite-supervisor` | BoxLite embedded microVM | exact release未锁；no-daemon不证明ownership/cleanup |
| `K6-python-popen-controller` | protected CPython 3.14.7 `subprocess.Popen` baseline | 评估launch/ownership/identity/complete result/cleanup |
| `K7-custom-persistent-daemon` | repository-owned daemon comparison | 永久`custom-excluded`；bounded inventory不证明市场穷尽 |

Inventory是本assessment closed set但不穷尽市场。不得添加/组合candidate或用marketing替代locked fact。K7无field results、route、
eligibility或successor authorization；未来custom须distinct indexed discovery/exclusion successor。

## Sixteen fields and field schema

K1-K6各有以下16项；K7固定excluded。

1. `preexisting-bootstrap-identity`：target request前exact controller/service code/runtime/config/epoch identity与currentness。
2. `bootstrap-install-authority`：install/register/start/stop/uninstall owner、admin/privilege/entitlement/notarization/deployment policy。
3. `client-request-authentication`：client identity/code requirement/nonce/generation/replay/cross-user/workspace rejection。
4. `operation-authorization-consumption`：current same-lineage authorization/Lease/fencing；presence/connection不授予execution。
5. `ownership-before-execution`：target effect前登记request/generation/cutoffs/cleanup并关闭launch interruption window。
6. `stable-target-identity`：不受PID/PGID reuse影响的handle/job/VM identity；ownership loss后禁mutation。
7. `complete-output-channel`：caller观察complete/empty EOF或OS-framed completion；prefix/self-length/path/outer exit不足。
8. `atomic-result-currentness`：result绑定nonce/epoch/target/cutoffs/bytes/Digests/terminal cleanup且最多一个current。
9. `crash-restart-reconciliation`：caller/supervisor/target crash、response loss、restart/upgrade后的unknown/reconciliation。
10. `same-uid-and-privilege-isolation`：child不能借same-UID/root/helper篡改supervisor/channel/namespace/result/cleanup。
11. `filesystem-network-credential-scope`：exact deny/allow、revocation、destroy；默认daemon权限不是scope。
12. `audit-and-telemetry-nonauthority`：governed effect可审计；telemetry不写completion/authorization authority。
13. `dependency-and-supply-chain`：exact release/source/license/security/provenance/transitives与accepted record；Apple SDK/runtime/
    signing、CPython runtime也覆盖。
14. `upgrade-rollback-uninstall`：protocol/version migration、rollback、disable/uninstall、orphan cleanup、epoch fencing。
15. `operational-cost`：install UX/admin support/health/diagnostics/resource/CI/dev/recovery/on-call/exit cost。
16. `r24-authority-route`：由architecture delta和repository state的闭合映射产生。

`R63QuoteRef=(source_note_ordinal,quote_sha256)`；`R63FieldResult=(candidate_id,field_id,verdict,normalized_value,gap_class,quote_refs,
rationale)`。Fields 1..15 verdict=`pass | fail | unknown`；pass gap=none，fail gap=candidate-inherent且有explicit conflict，unknown
gap=`missing-source | dependency-prerequisite | platform-prerequisite`。Field2 value=
`none | user-install | user-registration | admin-install | admin-registration | managed-deployment | unknown`；field13 value=
`not-applicable | platform-prerequisite | admission-required | accepted | rejected | unknown`；其他1..15为null。

Field2 pass iff value非unknown且complete quotes证明class/authority；unknown iff value=unknown；fail可保留known class但须authority
conflict。Field13 pass iff value=`accepted | not-applicable`并满足下述record/source；unknown iff value=`platform-prerequisite |
admission-required | unknown`；fail iff rejected。Pass/fail refs非空且只解析complete notes；unknown refs必须为空。Source沉默/
truncated/推测/marketing/API名只得unknown；“没有看到”不能导出fail。

`R63ConsumerId`是以下namespaced closed union：K1..K6各有`field/<candidate_id>/<field_id>`十五项、
`dimension/<candidate_id>/<dimension_id>`五项、`requirement/<candidate_id>/contract`与`requirement/<candidate_id>/application`；另有
`repository-policy/contract`与`repository-policy/application`。任何FieldResult ref只有在quote含exact field consumer ID时合法；任何
dimension/requirement/policy ref也必须含其exact consumer ID。Quote可含多个consumer IDs，但每个consumer都须由exact text独立充分
支撑；candidate、field或subrecord错配一律finding。

`mandatory_gap_ids`精确等于fields1..15的fail/unknown IDs；`candidate_inherent_fail_ids`精确等于fail IDs。CandidateAssessment的
install/dependency/authority values逐字等于fields2/13/16 values，不另设自由metadata。

Dependency accepted只在ref解析到authoritative input中的
`DependencyAcceptanceRef=(record_id,candidate_id,exact_version,artifact_digest)`时合法；当前无该record。K1-K3涉及Apple platform/
SDK/signing时只能platform-prerequisite/unknown；K4/K5只能admission-required；K6 protected runtime不是acceptance，只能
admission-required/unknown。Not-applicable须complete affirmative sources证明无新增runtime/package/SDK/signing且accepted input已覆盖。

## Architecture delta and repository routing

Field16 verdict恒`route-only`；value=
`tf00-private-mechanism | blueprint-successor-required | contract-prerequisite | application-prerequisite | unknown`；private gap=none，
其他gap=route-prerequisite。它包含
`R63AuthorityRoute=(dimension_records,contract_requirement,application_requirement,contract_repository_state,
application_repository_state,route)`。

每个dimension record=`(candidate_id,dimension_id,value,architecture_refs,mechanism_refs,rationale)`；固定顺序为
`authoritative-fact-writer, authorization-or-credential-owner, sandbox-lifecycle-owner, public-extension-or-compatibility,
deployment-trust-boundary`，value=yes/no/unknown。Requirement record=`(candidate_id,requirement_id,value,architecture_refs,mechanism_refs,
rationale)`，ID=contract/application，value=required/not-required/unknown。Dimension和requirement的architecture refs非空且只来自
nodes2..8；yes/no/required/not-required还须complete mechanism refs（nodes9..18），unknown可因mechanism不足而无mechanism ref。

Quote可支撑多个subrecords，但ref只有在`consumer_ids`含对应namespaced dimension/requirement ID且exact text对该consumer有
affirmative语义时才合法。共享ref必须逐个满足，禁止靠复制/切分hash制造独立性；R63不要求source-level independence，只要求
每项证据充分。Architecture refs与mechanism refs的quote class互斥，不能是同一ref。

Repository state record=`(state_id,value,repository_policy_refs,current_state_refs,rationale)`；ID=contract/application，value=
`absent | accepted`。Policy refs非空，只来自complete node 1 repository-state quotes且须含exact repository-policy consumer ID。
`R63CurrentStateRef=(reader_path,assertion_id,value)`；absent时`current_state_refs`必须恰为本R63、`plans/README.md`、主TF00 plan与
`STATUS.md`各一条，并分别包含对应稳定assertion恰一次。Ref只在四reader同时具有同一current r63 phase tuple、index empty、assertion
value相同且当前索引无accepted Contract/Application输入时合法。Accepted则必须另有exact current AcceptanceRecord并由四reader一致
索引；输入变化命中stop并要求distinct successor。Repository state不从历史closeout推导architecture requirement。当前两者均absent。

Route first-match：任一dimension yes => `blueprint-successor-required`；否则任一dimension/requirement unknown => `unknown`；否则
contract required且contract absent => `contract-prerequisite`；否则application required且contract absent => `contract-prerequisite`；
否则application required、contract accepted、application absent => `application-prerequisite`；否则all dimensions no且requirements
not-required或对应state accepted => `tf00-private-mechanism`。
`AuthorityRoute.route == Field16.value == CandidateAssessment.authority_route`逐字相等。Field16 quote refs等于所有architecture、
mechanism与repository-policy quote refs按source ordinal/quote order的duplicate-free union；four-reader state refs只出现在
AuthorityRoute的repository state records，不能伪装成quote refs。Route本身不接收另一组自由refs。

## P1 source program and source notes

P1恰18 nodes，strict ordinal、once、no search/free traversal；P0 mandatory local review不计入P1。P0还须按current accepted r24
record/trusted tuple静态确认nodes 2..8都是exact r24 canonical members；失败即stop，不得把path或ProjectControl状态当作acceptance：

1. LOCAL_READ root `AGENTS.md` (`repository-state`)。
2. LOCAL_READ accepted r24 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/00_ARCHITECTURE_BASELINE.md`
   (`architecture-authority`)。
3. LOCAL_READ accepted r24 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/DECISIONS.md`
   (`architecture-authority`)。
4. LOCAL_READ accepted r24 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`
   (`architecture-authority`)。
5. LOCAL_READ accepted r24 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`
   (`architecture-authority`)。
6. LOCAL_READ accepted r24 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`
   (`architecture-authority`)。
7. LOCAL_READ accepted r24 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`
   (`architecture-authority`)。
8. LOCAL_READ accepted r24 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`
   (`architecture-authority`)。
9. LOCAL_READ accepted r26 `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CANDIDATE_PHASE_STATE_SUCCESSOR_R26.md`
   (`{repository-state,mechanism-reference}`)。
10. LOCAL_READ accepted r30 `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CURRENT_PHASE_SELF_DESCRIPTION_SUCCESSOR_R30.md`
    (`{repository-state,mechanism-reference}`)。
11. LOCAL_READ accepted r48 `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_PUBLIC_RESULT_SCHEMA_CLOSURE_SUCCESSOR_R48.md`
    (`{repository-state,mechanism-reference}`)。
12. GET `https://developer.apple.com/documentation/servicemanagement/smappservice` (`mechanism-reference`)。
13. GET `https://developer.apple.com/documentation/xpc` (`mechanism-reference`)。
14. GET `https://developer.apple.com/documentation/foundation/nsxpcconnection` (`mechanism-reference`)。
15. GET `https://developer.apple.com/documentation/security` (`mechanism-reference`)。
16. GET `https://docs.python.org/3.14/library/subprocess.html#subprocess.Popen` (`mechanism-reference`)。
17. GET `https://github.com/microsoft/quicksand` (`mechanism-reference`)。
18. GET `https://github.com/boxlite-ai/boxlite` (`mechanism-reference`)。

External reads只用in-app browser visible tabs；每URL一次create navigation，returned initial accessibility output是唯一page read，
不click/follow/search/reload/second snapshot。每个P1 create必须在单次调用中使用唯一持久声明
`let r63NodeNNTab = await cua.createBrowserTab("iab", exact_url, { visible: true });`，其中NN是两位ordinal；只有该已绑定对象可由后续
`await r63NodeNNTab.close();`直接关闭，不允许未声明赋值、对象重取或`getTab`。每create与close tool call分别
`timeout_ms=30000`，read后立即close；final host只允许developer.apple.com/docs.python.org/github.com；不login/cookie input/form/
download/API/package manager/git clone。Tool timeout、binding/reference error、unknown tab identity或close failure立即停止，不构造该
node note或进入P2；只允许一次tab inventory与exact matching cleanup，不恢复P1。调用流水只属transient Repository coordination，
不写成authority。

`R63SourceNote=(ordinal,allowed_quote_classes,requested_identity,resolved_identity,access_status,quotes,limitations)`；
`allowed_quote_classes`逐字等于fixed node声明。Local requested/resolved identity分别为path与
`(path,file_sha256,byte_length)`，status=`complete`。External requested identity是exact URL，resolved identity=
`(observed_title,observed_final_url)`或可得部分；status=`complete | content-incomplete | output-truncated | unavailable |
redirect-rejected`。Initial output没有相关正文则content-incomplete；tool向model标记截断则output-truncated。两者都不是页面不存在，
但均禁止positive evidence。

`R63Quote=(quote_sha256,exact_text,zh_explanation,evidence_class,consumer_ids)`；evidence class是node allowed set中恰一项，consumer IDs
是上述closed domain的duplicate-free nonempty subset。每note内quote SHA unique；local quote是exact file bytes连续UTF-8 substring；
external quote必须在returned initial output中完整连续出现且P2同URL可复现。只有complete note可被任何FieldResult、Authority或
repository-policy ref引用；unknown FieldResult无refs，content-incomplete/output-truncated/unavailable/redirect-rejected notes的
quotes必须为空且只保留limitation，绝不决定pass/fail或route。所有external notes的quote refs集合必须精确等于FieldResult与Authority
records实际使用的external refs之duplicate-free union；每条external quote必须被至少一个合法consumer实际引用，不允许dangling或
missing external quote。R63不声称或存储full page/snapshot Digest；quote Digest只绑定explicit exact text。

## P2 independent source verification

P1完成notes/reduction并关闭known task tabs后content-first进入P2。Transition前从candidate计算
`actual_external_refs`：收集所有FieldResult与Authority dimension/requirement实际使用的external refs并去重；它必须精确等于
external notes中全部quote refs集合，每条quote至少被一个合法consumer实际引用。Reviewer再从每个quotes非空的external note计算
`verification_ordinals`，去重升序，范围12..18、最多7项；因此不存在不复读的external quote。Reviewer按相同URL/host/in-app-browser
与30秒create/close约束各create一次；每个create使用唯一持久
`let r63P2NodeNNTab = await cua.createBrowserTab("iab", exact_url, { visible: true });`并只以
`await r63P2NodeNNTab.close();`直接关闭，读returned initial accessibility output后立即close；该note的每条quote都须为review output
连续文本。任一quote缺失、normal page unavailable、tool timeout、tab/close不确定或external quote/ref liveness不相等都是finding；
quotes为空的unknown external note不重读。

Reviewer从repository bytes复核全部local quote hash/substring；对每个quotes非空的external note同URL重新读取一次，复核title/final
URL、每条exact quote连续出现与quote hash；验证每个quote的evidence class、namespaced consumer IDs、实际ref liveness与逐consumer
evidence sufficiency；重新验证four-reader assertions/current tuple/index，再重算15x6 fields、AuthorityRoute、candidate outcomes和
overall。External verification不把页面/reviewer提升为architecture authority。

## Total reduction

K1-K6各输出
`R63CandidateAssessment=(candidate_id,sixteen_field_results,mandatory_gap_ids,candidate_inherent_fail_ids,authority_route,
dependency_state,install_side_effect_class,outcome)`。Outcome closed domain=`remain-blocked | dependency-route | blueprint-route |
contract-route | application-route | tf00-technical-candidate | custom-excluded`；K7固定`custom-excluded`。K1-K6 first-match：

1. inherent fail非空 => remain-blocked。
2. mandatory gaps恰field13、gap=dependency-prerequisite、dependency=admission-required、authority=`tf00-private-mechanism` =>
   dependency-route。
3. mandatory gaps非空 => remain-blocked。
4. authority=`unknown` => remain-blocked。
5. authority=`blueprint-successor-required` => blueprint-route；`contract-prerequisite` => contract-route；
   `application-prerequisite` => application-route。
6. 15 fields全pass、dependency accepted/not-applicable、authority=`tf00-private-mechanism` => tf00-technical-candidate。
7. 其余type-valid case => remain-blocked。

因此fail/unknown先于upstream route；Blueprint/Contract/Application route仅是其他15 fields全pass后的唯一gap；dependency route
只处理field13；K7不参与。

Overall escalation order=`K6,K2,K3,K1,K4,K5`；按technical、dependency、Contract、Application、Blueprint、K0类别依次first-
match。`R63OverallAssessment=(candidate_outcomes,route_focus_candidate,overall_decision,next_route,rationale_field_ids)`；outcomes恰
K1..K7 ID顺序；overall decision=`eligible | remain-blocked`，next route=`tf00-successor | dependency-successor | contract-successor |
application-successor | blueprint-successor | none`。Mapping total：technical => `eligible/tf00-successor`/all16 FieldIds；dependency =>
`remain-blocked/dependency-successor`/`(dependency-and-supply-chain,r24-authority-route)`；Contract/Application/Blueprint =>
`remain-blocked/<matching-successor>`/`(r24-authority-route)`；无nonblocked/nonexcluded => K0/`remain-blocked/none`/empty。
Within-class取escalation order第一个；focus不是selection/adoption。

## Ownership and phases

P0-P4 exact candidate set恰十八paths：四个writable readers（本R63、`plans/README.md`、主TF00 plan、`STATUS.md`）加R49-R62
十四个frozen paths。Protected r26/r30/r48也匹配上述hashes；其他paths只读。

| Phase | Exact tuple | Token | Allowed effect |
|---|---|---|---|
| P0 | `{r63, in_progress, plan_review, eighteen-path-plan-ProjectControl}` | `r63-plan-review-v1` | local authority reads、static candidate、independent plan review |
| P1 | `{r63, in_progress, source_assessment, eighteen-path-assessment-ProjectControl}` | `r63-source-read-v1` | plan review=0/0/0后18-node reads/notes/reduction |
| P2 | `{r63, in_progress, source_and_assessment_review, eighteen-path-assessment-ProjectControl}` | `r63-assessment-review-v1` | independent bounded quote verification与candidate review |
| P3 | `{r63, ready, closeout_authorization_pending, eighteen-path-closeout-ProjectControl}` | `r63-closeout-pending-v1` | review=0/0/0后等待owner；index empty |
| P4 | `{r63, in_progress, candidate_commit_review, eighteen-path-closeout-ProjectControl}` | `r63-candidate-commit-v1` | 新owner授权后stage/Commit/exact review |
| P5 | `{r63, accepted, accepted_closeout, four-path-closeout-ProjectControl}` | `r63-accepted-closeout-v1` | candidate review=0/0/0后four-reader closeout Commit/review |

Transition全部content-first：核前tuple/hashes，只改four readers先建立相同next tuple，静态验证后才产生phase effect。P0/P2 review
任一finding整体reject且不原位修复；P0=0/0/0且现有owner授权才进P1；P1完成fixed notes/reduction和known task-tab closure后进
P2；P2=0/0/0只进P3。P3无Commit授权；P4/P5需新的owner明确授权。Mixed tuple、staged transient、input/path/phase drift或
越phase effect立即停止。

## Validation, stop and rollback

P0：HEAD/branch/three trees、eighteen-path allowlist、technical/service paths unchanged/absent、all hashes、four-reader singleton/state
assertions、r24 accepted identity与canonical node membership、`git diff --check`、R49-R63 no-index whitespace、regular UTF-8/LF/final-LF、
links、no secret。P1/P2：18 nodes、identity/status/quote hash/substring、external quote/ref exact liveness、verification ordinals、per-quote evidence class、namespaced consumer IDs、
four-reader current-state refs、15x6 fields、AuthorityRoute equality、K7 exclusion、dependency record、unknown refs empty、total reduction和
known task-tab closure。不得用service presence/API availability/marketing/self-report/rejected design恢复eligibility。

Stop：accepted authority/hash/source/host/candidate/field/path/phase drift；需要login/download/target/service query/install/uninstall/
entitlement/certificate/service mutation、fixed pages外source、second URL/extra snapshot/navigation，或P1/P2 tool/tab lifecycle不确定。
Source不足写unknown；tool/tab不确定整体停止。Reviewer finding需distinct successor。

Rollback：P0-P3未提交只撤R63与三个external readers，保留R49-R62。P4/P5需新owner授权；已提交错误用new indexed successor/
Commit，不amend/rewrite。

## Deviations and remaining risks

Accepted authority deviation：none。相对R62，R63只增加每次create的唯一持久`let`对象绑定与direct-close规则，防止为恢复
丢失句柄而产生second snapshot；R61引入的external quote/ref exact liveness与P2逐项同URL复读边界保持不变。R63仍不存储full initial
AX output，只保存无dangling项的exact quote hash。Transient CUA调用流水只属Repository coordination，不是平台Gate/Evidence；
30秒是tool-call wall bound，不是candidate runtime结论。

Remaining risks：dynamic page可能在P1/P2间漂移，accessibility text可能不完整，Apple政策和project releases会变化，persistent
service扩大攻击面/on-call成本，bounded inventory不穷尽；因此custom永久excluded，K0始终是合法完整结果。

## R63 source notes and assessment

P0 independent exact-plan review=`0 blocker / 0 major / 0 minor`。P1按序重新读取local nodes1..11；external nodes12..15各完成一次
create、returned initial accessibility output read与同一持久对象direct close。Nodes12..15的initial output都只有Apple全局导航/页脚，
没有对应页面相关正文；若P1曾完成，它们只能归约为`content-incomplete`、`quotes=()`，但R63没有形成完整18-node SourceNote集合。

Node16对fixed Python URL的create调用在30秒超时；tool报告正在等待tab ID `11`导航，但调用没有返回成功对象，故计划要求的direct-close
绑定不可用。按stop规则没有构造node16 SourceNote且未启动nodes17..18。超时后执行唯一允许的tab inventory，但Mac已锁定且自动解锁失败，
因此未取得inventory，不能证明tab 11已关闭或final in-app tab list为空；不得再次尝试CUA、不得在R63内cleanup/retry或恢复P1。

R63未形成完整18-node notes、15x6 fields、AuthorityRoute、candidate assessments或overall assessment；不得从partial reads导出
capability或route，也不得进入P2。恢复条件是先人工解锁Mac，再由distinct indexed cleanup/recovery successor只收敛可能遗留的exact
Python tab并证明final inventory；其后若仍需source assessment，必须由另一个distinct indexed successor重新通过independent exact-plan
review并从node1开始，不得续接R63观察。
