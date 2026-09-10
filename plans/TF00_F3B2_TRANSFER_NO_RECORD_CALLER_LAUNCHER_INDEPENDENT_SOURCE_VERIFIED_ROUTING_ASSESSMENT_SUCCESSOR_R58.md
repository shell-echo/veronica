# TF00 F3B2 transfer no-record caller launcher independent-source-verified routing assessment successor r58

## 状态

`in_progress`。当前唯一 active tuple 是
`{r58, in_progress, plan_review, thirteen-path-plan-ProjectControl}`，authority token 是
`r58-plan-review-v1`。repository owner 已授权 distinct r58 plan、independent review，并在 plan review=`0/0/0` 后执行
bounded read-only source assessment。P0只允许十三路径ProjectControl candidate、mandatory local authority reads和静态/独立
review；不得执行P1/P2 source program、访问external browser/network、运行Python/tests/target process、查询或修改service、
安装dependency、stage、Commit、retry、F3B3或BP05。

R57 exact plan review=`0 blocker / 5 major / 0 minor`：AuthorityDelta没有逐维quote引用/equality；external receipt与SourceNote
未绑定；outer CUA timeout无法构造完整receipt；P2无法独立验证writer自报的调用流水；overall decision/rationale不total。
R57 immutable rejected，P1从未执行。R58移除tracked tool-receipt schema：浏览器timeout/tab closure只作为实时停止条件，
不伪装成长期事实；retained source text和逐项quote是candidate输入，P2 reviewer对所有支撑结论的external quote做独立同URL复核。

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
- protected accepted r48：`0bc362345070a4361547ec9fdd5ba5b2f736c80f180f6d12d7bab5a45988c15a`。
- protected accepted r30：`542fe06a96ad46e2d5b20c97f7c63e7dfdc3f92199805473ca262d3a72e5ab1a`。
- protected accepted r26：`35c23348e880ac12ba667e2c33153cd1596ee52a010afef498b77c4d1cae8efd`。

Hashes只用于Repository preservation。Rejected plans只提供correction findings，不是semantic/capability input。

## Scope, non-goals and authority

Scope：只读评估direct mature process-controller baseline与pre-existing supervisor/caller-verifiable result-channel directions；把
mechanism facts、accepted authority interpretation、security/dependency/deployment/operations gaps分开；只有全部非route要求闭合
后才归约唯一next owner。没有合法route时保持K0 blocked。

Non-goals：不prototype/compile/test/execute任何candidate；不安装、注册、加载、启动、停止、卸载或查询service；不读launchd
database/process table/login items/credentials；不创建bundle/plist/entitlement/certificate/socket/Mach service/XPC/VM/container/
scratch；不修改`feasibility/**`、`spec/**`、`modules/**`、R49-R57或accepted r24/r26/r30/r48；不采用dependency，不形成
public API/Contract/Gate/Evidence/Application/TF00 report/maturity；不授权Commit/push/retry/F3B3/BP05。

Authoritative inputs只包括根`AGENTS.md`、本计划/三个external readers、accepted r48/r30/r26，以及current accepted r24 tuple/
Digest `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`的五个下列canonical members。
`docs/REFERENCES.md`与external pages仅为non-authoritative read-only mechanism reference；不能分配Veronica authority、产生
dependency acceptance或证明maturity。

## Closed inventory and custom exclusion

| ID | Direction | Assessment boundary |
|---|---|---|
| `K0-retain-blocked` | 保持r48 fail-closed与R54 blocked | mandatory complete fallback；不产生capability |
| `K1-smappservice-launchdaemon-xpc` | signed bundle内privileged LaunchDaemon/Mach/XPC service | registration/system identity/client auth/result/uninstall/authority分别评估 |
| `K2-smappservice-agent-xpc` | signed bundle内user LaunchAgent/login-item/XPC service | same-UID不是hostile confinement；只认明确机制事实 |
| `K3-launchd-per-request-job` | client/supervisor向launchd委托每个target job | private/unsupported semantics与pathname result不成为平台事实 |
| `K4-quicksand-supervisor` | Microsoft Quicksand VM supervisor direction | exact release未锁；dependency/supply chain/upgrade/exit独立治理 |
| `K5-boxlite-supervisor` | BoxLite embedded microVM direction | exact release未锁；no-daemon claim不证明ownership/cleanup |
| `K6-python-popen-controller` | protected CPython 3.14.7 `subprocess.Popen` per-request baseline | 回应R55遗漏；评估launch/ownership/identity/complete result/cleanup |
| `K7-custom-persistent-daemon` | repository-owned daemon/helper comparison reference | 永久`custom-excluded`；R58不以bounded inventory证明市场穷尽 |

Inventory是本assessment closed set但不是市场穷尽。P1/P2不得添加第九方向、组合candidate或用marketing替代locked-release
fact。K7只有成本/攻击面对照说明，无field results、route、technical eligibility或successor authorization；未来custom提案必须先
由distinct indexed successor建立可复现的适用成熟候选发现/排除边界。

## Exact field records

K1-K6各按以下16个`FieldId`产生一项result；K7 outcome固定`custom-excluded`。

1. `preexisting-bootstrap-identity`：target request前已有exact controller/service code/runtime/config/epoch identity；persistent另需
   registration/currentness，per-request需authenticated invocation identity。
2. `bootstrap-install-authority`：安装/注册/启停/卸载owner，以及admin consent/privilege/entitlement/notarization/deployment policy。
3. `client-request-authentication`：client identity/code requirement/nonce/generation/replay/cross-user/cross-workspace rejection。
4. `operation-authorization-consumption`：current same-lineage authorization/Lease/fencing；presence/connection不授予execution。
5. `ownership-before-execution`：任何target effect前登记request/generation/cutoffs/cleanup；关闭launch interrupted/blocking window。
6. `stable-target-identity`：target/descendants用不受PID/PGID reuse影响的handle/job/VM identity；ownership loss后禁止mutation。
7. `complete-output-channel`：caller观察complete/empty EOF或等价OS-framed completion；prefix/self-length/pathname/outer exit不足。
8. `atomic-result-currentness`：result绑定nonce/epoch/target/cutoffs/bytes/Digests/terminal cleanup且最多一个current。
9. `crash-restart-reconciliation`：caller/supervisor/target crash、response loss、restart/upgrade后的unknown与reconciliation。
10. `same-uid-and-privilege-isolation`：child不能借same-UID/root/helper authority篡改supervisor/channel/namespace/result/cleanup。
11. `filesystem-network-credential-scope`：exact deny/allow、revocation与destroy proof；默认daemon权限不是scope。
12. `audit-and-telemetry-nonauthority`：governed effect可审计；log/trace/heartbeat不写completion/authorization authority。
13. `dependency-and-supply-chain`：exact release/source/license/security/provenance/transitives与适用accepted record；Apple SDK/runtime/
    signing和CPython runtime也覆盖，不能因OS/stdlib名称写not-applicable。
14. `upgrade-rollback-uninstall`：protocol/version migration、rollback、disable/uninstall、orphan cleanup、old-epoch fencing。
15. `operational-cost`：installation UX/admin support/health/diagnostics/resource floor/CI/dev/recovery/on-call/exit cost。
16. `r24-authority-route`：只由下述逐维AuthorityDelta映射，不由external source或candidate preference决定。

`R58QuoteRef=(source_note_ordinal,quote_sha256)`。`R58FieldResult=(field_id,verdict,normalized_value,gap_class,quote_refs,
rationale)`。Fields 1-15 verdict只为`pass | fail | unknown`：pass gap=`none`，fail gap=`candidate-inherent`且引用明确冲突，unknown
gap=`missing-source | dependency-prerequisite | platform-prerequisite`。Field 2 normalized value只为
`none | user-install | user-registration | admin-install | admin-registration | managed-deployment | unknown`；field 13只为
`not-applicable | platform-prerequisite | admission-required | accepted | rejected | unknown`；其他1-15为null。Source沉默、truncated、
推测、marketing或API名只能unknown；“没有看到”不能导出fail。Pass/fail quote_refs非空；每个ref必须解析到对应note中同时列出
当前candidate和field的exact quote。

Field 2 verdict=pass时normalized value不得unknown且quotes须证明该class与authority；verdict=unknown时value必须unknown；fail可
保留已证明class但须有明确authority conflict。Field 13 verdict=pass iff value=`accepted | not-applicable`且满足下述record/source
规则；unknown iff value=`platform-prerequisite | admission-required | unknown`；fail iff value=`rejected`。Field 16 route private时
gap=`none`，其他四值gap=`route-prerequisite`。

## Per-dimension authority mapping

Field 16 verdict恒`route-only`，gap=`none | route-prerequisite`，normalized value只为
`tf00-private-mechanism | blueprint-successor-required | contract-prerequisite | application-prerequisite | unknown`。它包含
`R58AuthorityDelta=(dimension_records,contract_record,application_record,route)`。

每个dimension record恰为`(dimension_id,value,local_authority_refs,mechanism_refs,rationale)`；固定顺序为
`authoritative-fact-writer, authorization-or-credential-owner, sandbox-lifecycle-owner, public-extension-or-compatibility,
deployment-trust-boundary`，value=`yes | no | unknown`。每个prerequisite record恰为
`(prerequisite_id,state,local_authority_refs,mechanism_refs,rationale)`；ID为`contract`或`application`，state分别只为
`not-required | required-unaccepted | accepted`和`not-required | required-unavailable | accepted-input`。

每个subrecord的local refs非空且只能指向local nodes 1-9；value yes/no或state not-required/required-*还须nonempty mechanism
refs，unknown可没有mechanism refs。七个subrecords的local ref sets pairwise disjoint，mechanism ref sets也pairwise disjoint；
所有refs都必须解析到对应note中candidate Kx、field 16的quote。External mechanism quote只描述candidate fact，不能定义
authority。`accepted | accepted-input`须引用exact accepted record；当前inputs没有Contract/Application record，因此不得写入。

Route按first-match：任一dimension yes => Blueprint；否则任一dimension unknown => unknown；否则contract required-unaccepted =>
Contract；否则application required-unavailable且contract accepted => Application；否则application required而Contract不accepted =>
Contract；否则二者均not-required/accepted => TF00 private。`AuthorityDelta.route == Field16.normalized_value ==
CandidateAssessment.authority_route`必须逐字相等；Field16 quote_refs等于七个subrecords全部refs按source ordinal/quote出现顺序的
duplicate-free union，不能另加或遗漏。

`mandatory_gap_ids`精确等于fields 1-15中fail/unknown的ordered IDs；`candidate_inherent_fail_ids`精确等于其中fail IDs。
CandidateAssessment的install/dependency/authority values逐字等于fields 2/13/16 normalized values，不另设自由metadata。

Dependency `accepted`对K1-K6一律只在quote ref解析到authoritative input中的
`DependencyAcceptanceRef=(record_id,candidate_id,exact_version,artifact_digest)`时合法；当前没有该record。K1-K3涉及Apple platform/
SDK/signing时只能`platform-prerequisite | unknown`；K4/K5只能`admission-required`；K6 protected runtime identity不等于dependency
acceptance，只能`admission-required | unknown`。`not-applicable`仅在affirmative sources证明无新增runtime/package/SDK/signing且
accepted inputs已覆盖时合法。

## P1 source program

P1 source program恰16 nodes，strict ordinal、once、no search/free traversal。P0 mandatory local review不执行本program：

1. LOCAL_READ root `AGENTS.md`。
2. LOCAL_READ accepted r24 `01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`。
3. LOCAL_READ accepted r24 `02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`。
4. LOCAL_READ accepted r24 `03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`。
5. LOCAL_READ accepted r24 `04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`。
6. LOCAL_READ accepted r24 `08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`。
7. LOCAL_READ `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CANDIDATE_PHASE_STATE_SUCCESSOR_R26.md`。
8. LOCAL_READ `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CURRENT_PHASE_SELF_DESCRIPTION_SUCCESSOR_R30.md`。
9. LOCAL_READ `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_PUBLIC_RESULT_SCHEMA_CLOSURE_SUCCESSOR_R48.md`。
10. GET `https://developer.apple.com/documentation/servicemanagement/smappservice`。
11. GET `https://developer.apple.com/documentation/xpc`。
12. GET `https://developer.apple.com/documentation/foundation/nsxpcconnection`。
13. GET `https://developer.apple.com/documentation/security`。
14. GET `https://docs.python.org/3.14/library/subprocess.html#subprocess.Popen`。
15. GET `https://github.com/microsoft/quicksand`。
16. GET `https://github.com/boxlite-ai/boxlite`。

External reads只用in-app browser visible tabs。每个URL一次create navigation；returned initial accessibility state就是唯一snapshot，
不再snapshot/click/follow link。每个create/close tool call设置`timeout_ms=15000`，returned tab在读完state后立即close。Final host只
允许`developer.apple.com | docs.python.org | github.com`；不得login/cookie input/form/download/API/package manager/git clone。
页面正常返回unavailable/truncated时记录unknown；create/close tool timeout、unknown tab identity或close failure立即停止R58，
不得把不完整lifecycle写成ordinary unknown或进入P2。工具调用流水是transient Repository coordination，不复制成tracked authority。

每node恰一`R58SourceNote=(ordinal,source_kind,requested_identity,resolved_identity,access_status,content_identity,
retained_snapshot_text,quotes,limitations)`。Local identity是exact file SHA-256、snapshot null。External identity是snapshot title/final
URL/完整accessibility snapshot UTF-8 SHA-256三元组；snapshot作为canonical JSON string保留，decoded UTF-8 length<=200000，
超界保留bounded prefix且status=`truncated`。Status只为`complete | unavailable | truncated | redirect-rejected`。
`R58Quote=(quote_sha256,exact_text,zh_explanation,candidate_ids,field_ids)`按原文顺序；quote是local bytes或decoded snapshot连续
文本；每个note内quote SHA-256必须unique，使`(ordinal,quote_sha256)`只解析到一条quote。只有complete note可支持pass/fail/
AuthorityDelta yes/no；notes与quotes是non-authoritative assessment reference。

## P2 independent source verification

P1完成notes/reduction并关闭全部known task tabs后，先content-first切换P2。Reviewer从frozen candidate计算
`verification_ordinals`：收集所有pass/fail FieldResult和AuthorityDelta/prerequisite subrecord引用的external note ordinals，
去重并升序；只允许10..16，最多7项。Reviewer逐ordinal用相同URL、同一in-app browser约束各create一次并立即close；不得search/
mirror/click。每条被引用exact quote必须是review snapshot的连续文本，final host必须相同allowlisted host。任一quote缺失、页面/
tool timeout、tab identity/close不确定都形成finding并拒绝candidate；无引用的unknown external note不重读。

Reviewer还从retained JSON text重算content/quote SHA-256与substring，直接从repository bytes复核全部local quote refs，再重算
15x6 fields、AuthorityDelta、candidate outcomes和overall。P2 external verification只验证non-authoritative mechanism statements没有
被伪造/漂移；它不把页面或reviewer变成Veronica authority。

## Total reduction

K1-K6各输出
`R58CandidateAssessment=(candidate_id,sixteen_field_results,mandatory_gap_ids,candidate_inherent_fail_ids,authority_route,
dependency_state,install_side_effect_class,outcome)`；K7固定`(K7-custom-persistent-daemon,custom-excluded)`。

Candidate outcome按first-match：

1. candidate_inherent_fail_ids非空 => `remain-blocked`。
2. mandatory_gap_ids恰`(13)`、field13 gap=dependency-prerequisite、dependency=admission-required且authority=tf00 private =>
   `dependency-route`。
3. mandatory_gap_ids非空 => `remain-blocked`。
4. authority unknown => `remain-blocked`。
5. authority blueprint/contract/application prerequisite => 对应`blueprint-route | contract-route | application-route`。
6. 全15 fields pass、dependency=`accepted | not-applicable`、authority=tf00 private => `tf00-technical-candidate`。
7. 其余type-valid case => `remain-blocked`。

因此任何technical/security fail或unknown先于上游route；Blueprint/Contract/Application只能是其他15项全部pass后的唯一gap，
dependency route只处理field13一个gap；K7永不进入reduction。

Overall escalation order固定`K6,K2,K3,K1,K4,K5`。先找technical，否则dependency、Contract、Application、Blueprint route，
否则K0。输出`R58OverallAssessment=(candidate_outcomes,route_focus_candidate,overall_decision,next_route,
rationale_field_ids)`；candidate outcomes恰K1..K7按ID顺序。Exact mapping：

- technical focus => decision=`technical-candidate-eligible`、next=`tf00-technical-successor`、rationale IDs=全部16个FieldId按声明顺序；
- dependency focus => decision=`remain-blocked`、next=`dependency-successor`、rationale IDs=
  `(dependency-and-supply-chain,r24-authority-route)`；
- Contract/Application/Blueprint focus => decision=`remain-blocked`、next分别同名successor、rationale IDs只含
  `(r24-authority-route)`；
- no nonblocked/nonexcluded outcome => focus=K0、decision=`remain-blocked`、next=`none`、rationale IDs=empty。

Within-class focus取escalation order第一个，不能自由选择。Focus只确定最窄next owner，不是candidate selection/adoption。

## Ownership and phases

P0-P4 exact candidate set恰十三paths。Writable readers恰本R58、`plans/README.md`、
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`、`STATUS.md`；R49-R57九个paths byte-identical。Protected r26/r30/r48也须匹配
上述hashes；其他paths只读。

| Phase | Exact tuple | Token | Allowed effect |
|---|---|---|---|
| P0 | `{r58, in_progress, plan_review, thirteen-path-plan-ProjectControl}` | `r58-plan-review-v1` | mandatory local authority reads、static candidate、independent plan review only |
| P1 | `{r58, in_progress, source_assessment, thirteen-path-assessment-ProjectControl}` | `r58-source-read-v1` | plan review=0/0/0后16-node reads、notes与reduction only |
| P2 | `{r58, in_progress, source_and_assessment_review, thirteen-path-assessment-ProjectControl}` | `r58-assessment-review-v1` | task tabs closed后bounded independent source verification与exact candidate review |
| P3 | `{r58, ready, closeout_authorization_pending, thirteen-path-closeout-ProjectControl}` | `r58-closeout-pending-v1` | assessment review=0/0/0后等待owner；index empty |
| P4 | `{r58, in_progress, candidate_commit_review, thirteen-path-closeout-ProjectControl}` | `r58-candidate-commit-v1` | owner另行明确授权后stage/Commit/exact review |
| P5 | `{r58, accepted, accepted_closeout, four-path-closeout-ProjectControl}` | `r58-accepted-closeout-v1` | candidate review=0/0/0后four-reader closeout Commit/review |

Transitions全部content-first：核前tuple/hashes，只改four readers并先建立四者相同next tuple，静态验证后才产生phase effect。
P0 review非零整体reject且不原位修复；0/0/0且当前owner授权才进P1。P1完成fixed reads/notes/reduction、关闭known task tabs后
进P2；P2 reviewer独立source verification与candidate review任一finding整体reject，0/0/0只进P3。P3无Commit授权；P4/P5等待
新的owner授权。Mixed tuple、staged transient、candidate/source/scope/authority drift或越phase effect立即停止。

## Validation, stop, rollback and risks

P0：baseline HEAD/branch/three trees、thirteen-path allowlist、technical/service paths unchanged/absent、all frozen/protected hashes、
four-reader singleton、`git diff --check`、R49-R58 no-index whitespace、regular UTF-8/LF/final-LF、local links、no secret。P1/P2：
16 nodes、retained snapshot/Digest/substring、review verification ordinals、quoted external statements、15x6 fields、逐维disjoint refs、
AuthorityDelta equality、K7 exclusion、dependency exact acceptance、all unknown preservation、candidate/overall reduction重算与known task
tab closure。不得用local service presence、API availability、marketing、single happy path、self-report或rejected design恢复eligibility。

停止：任何accepted authority/hash/source/host/candidate/field/path/phase drift；需要login/download/target/service query/install/
uninstall/entitlement/certificate/service mutation、fixed pages外dependency source、second URL、extra snapshot/navigation，或任一P1/P2
tool timeout/tab lifecycle不确定。Source不足写unknown；tool/tab不确定整体停止，不扩大查询。Reviewer finding需distinct successor。

Rollback：P0-P3未提交只撤R58与三个external readers，保留R49-R57。P4/P5需新owner授权；已提交错误用new indexed successor/
Commit，不amend/rewrite。残余风险是dynamic page可能在P1/P2间漂移、accessibility text可能不完整、Apple政策与project release会
变化、persistent service扩大攻击面/on-call成本、bounded inventory不穷尽；因此custom保持excluded且K0始终是合法完整结果。

## R58 source notes and assessment

P0为空。只有P1可按fixed ordinals追加notes、candidate assessments与overall assessment。
