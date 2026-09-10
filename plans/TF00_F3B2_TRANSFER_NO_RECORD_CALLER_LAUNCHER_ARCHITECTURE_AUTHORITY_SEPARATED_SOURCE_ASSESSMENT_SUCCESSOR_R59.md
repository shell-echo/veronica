# TF00 F3B2 transfer no-record caller launcher architecture-authority-separated source assessment successor r59

## 状态

`in_progress`。当前唯一active tuple是
`{r59, in_progress, plan_review, fourteen-path-plan-ProjectControl}`，token=`r59-plan-review-v1`。Repository owner已授权distinct
r59 plan、independent review，并在plan review=`0/0/0`后执行bounded read-only source assessment。P0只允许十四路径
ProjectControl candidate、mandatory local authority reads和静态/独立review；不执行P1/P2 source program，不访问external
browser/network，不运行Python/tests/target process，不查询/修改service，不安装dependency，不stage/Commit/retry/F3B3/BP05。

R58 exact plan review=`0 blocker / 4 major / 1 minor`：Field16未隔离Blueprint authority与ProjectControl；truncated branch声称
无法重算的full snapshot hash；truncated quote可决定prerequisite route；强制七组refs disjoint没有语义依据；Deviation段缺失。
R58 immutable rejected，P1从未执行。R59不原位修复；它把architecture、repository state和mechanism evidence分成互斥source
classes，并保留R58已闭合的live browser stop与P2 independent quote verification。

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
`feasibility/**`、`spec/**`、`modules/**`、R49-R58或accepted r24/r26/r30/r48；不采用dependency，不形成public API/Contract/
Gate/Evidence/Application/TF00 report/maturity，不授权Commit/push/retry/F3B3/BP05。

Source authority classes exact且互斥：

- `architecture-authority`：只含accepted r24 local nodes 2..6；只这些nodes可定义Veronica fact writer、authorization/Credential、
  Sandbox lifecycle、public extension/compatibility与deployment trust architecture。
- `repository-state`：root `AGENTS.md` node 1与accepted ProjectControl nodes 7..9；只定义阶段顺序、current accepted/absent输入和
  Repository操作，不定义Veronica architecture。
- `mechanism-reference`：ProjectControl current-mechanism陈述nodes 7..9与external nodes 10..16；只描述candidate/current
  implementation fact，不分配authority或dependency acceptance。

同一quote ref只能属于其source node允许的class；node 7..9若作mechanism ref不能同时作architecture ref。External pages与
`docs/REFERENCES.md`都是non-authoritative design references，不能产生maturity/selection/acceptance。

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

`R59QuoteRef=(source_note_ordinal,quote_sha256)`；`R59FieldResult=(field_id,verdict,normalized_value,gap_class,quote_refs,
rationale)`。Fields 1..15 verdict=`pass | fail | unknown`；pass gap=none，fail gap=candidate-inherent且有explicit conflict，unknown
gap=`missing-source | dependency-prerequisite | platform-prerequisite`。Field2 value=
`none | user-install | user-registration | admin-install | admin-registration | managed-deployment | unknown`；field13 value=
`not-applicable | platform-prerequisite | admission-required | accepted | rejected | unknown`；其他1..15为null。

Field2 pass iff value非unknown且complete quotes证明class/authority；unknown iff value=unknown；fail可保留known class但须authority
conflict。Field13 pass iff value=`accepted | not-applicable`并满足下述record/source；unknown iff value=`platform-prerequisite |
admission-required | unknown`；fail iff rejected。Pass/fail refs非空且只解析complete notes。Source沉默/truncated/推测/marketing/
API名只得unknown；“没有看到”不能导出fail。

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
`R59AuthorityRoute=(dimension_records,contract_requirement,application_requirement,contract_repository_state,
application_repository_state,route)`。

每个dimension record=`(dimension_id,value,architecture_refs,mechanism_refs,rationale)`；固定顺序为
`authoritative-fact-writer, authorization-or-credential-owner, sandbox-lifecycle-owner, public-extension-or-compatibility,
deployment-trust-boundary`，value=yes/no/unknown。Requirement record=`(requirement_id,value,architecture_refs,mechanism_refs,
rationale)`，ID=contract/application，value=required/not-required/unknown。Dimension和requirement的architecture refs非空且只来自
nodes2..6；yes/no/required/not-required还须complete mechanism refs（nodes7..16），unknown可因mechanism不足而无mechanism ref。

Quote可支撑多个subrecords，但每个`R59Quote`含explicit `claim_ids`；ref只有在claim_ids含对应dimension/requirement ID且exact
text对该claim有affirmative语义时才合法。共享ref必须逐个满足，禁止靠复制/切分hash制造独立性；R59不要求source-level
independence，只要求每项证据充分。Architecture refs与mechanism refs因node class互斥，不能是同一ref。

Repository state record=`(state_id,value,repository_refs,rationale)`；ID=contract/application，value=`absent | accepted`。Refs非空且
只来自nodes1,7..9；accepted必须引用exact accepted record，absent必须引用current self-contained readers与根阶段规则，不能推导
architecture requirement。当前Contract/Application均absent。

Route first-match：任一dimension yes => Blueprint；否则任一dimension/requirement unknown => unknown；否则contract required且
contract absent => Contract；否则application required且contract absent => Contract；否则application required、contract accepted、
application absent => Application；否则all dimensions no且requirements not-required或对应state accepted => TF00 private。
`AuthorityRoute.route == Field16.value == CandidateAssessment.authority_route`逐字相等。Field16 quote refs等于all subrecord refs按
source ordinal/quote order的duplicate-free union；route本身不接收另一组自由refs。

## P1 source program and source notes

P1恰16 nodes，strict ordinal、once、no search/free traversal；P0 mandatory local review不计入P1：

1. LOCAL_READ root `AGENTS.md` (`repository-state`)。
2. LOCAL_READ accepted r24 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`
   (`architecture-authority`)。
3. LOCAL_READ accepted r24 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`
   (`architecture-authority`)。
4. LOCAL_READ accepted r24 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`
   (`architecture-authority`)。
5. LOCAL_READ accepted r24 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`
   (`architecture-authority`)。
6. LOCAL_READ accepted r24 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`
   (`architecture-authority`)。
7. LOCAL_READ accepted r26 `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CANDIDATE_PHASE_STATE_SUCCESSOR_R26.md`
   (`repository-state | mechanism-reference`)。
8. LOCAL_READ accepted r30 `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CURRENT_PHASE_SELF_DESCRIPTION_SUCCESSOR_R30.md`
   (`repository-state | mechanism-reference`)。
9. LOCAL_READ accepted r48 `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_PUBLIC_RESULT_SCHEMA_CLOSURE_SUCCESSOR_R48.md`
   (`repository-state | mechanism-reference`)。
10. GET `https://developer.apple.com/documentation/servicemanagement/smappservice` (`mechanism-reference`)。
11. GET `https://developer.apple.com/documentation/xpc` (`mechanism-reference`)。
12. GET `https://developer.apple.com/documentation/foundation/nsxpcconnection` (`mechanism-reference`)。
13. GET `https://developer.apple.com/documentation/security` (`mechanism-reference`)。
14. GET `https://docs.python.org/3.14/library/subprocess.html#subprocess.Popen` (`mechanism-reference`)。
15. GET `https://github.com/microsoft/quicksand` (`mechanism-reference`)。
16. GET `https://github.com/boxlite-ai/boxlite` (`mechanism-reference`)。

External reads只用in-app browser visible tabs；每URL一次create navigation，returned initial accessibility state是唯一snapshot，
不click/follow/search。每create/close tool call
`timeout_ms=15000`，读完state立即close；final host只允许developer.apple.com/docs.python.org/github.com；不login/cookie input/
form/download/API/package manager/git clone。正常unavailable/truncated写unknown；tool timeout、unknown tab identity或close failure
立即停止，不构造note或进入P2。调用流水只属transient Repository coordination，不写成authority。

`R59SourceNote=(ordinal,source_class,requested_identity,resolved_identity,access_status,content_identity,retained_snapshot_text,
quotes,limitations)`。Local identity=`(complete,file_sha256,byte_length)`、snapshot=null。External tagged identity exact为：

- complete：`(complete,title,final_url,retained_byte_length,retained_sha256)`，retained length `0..200000`；
- truncated：`(truncated,title,final_url,prefix_byte_length=200000,prefix_sha256,full_sha256=null)`；
- unavailable/redirect-rejected：对应tag、可得title/final_url或null、retained length/hash或null。

Retained text是canonical JSON string，decoded UTF-8 bytes按tag重算full retained hash或prefix hash；P2不要求truncated full hash。
Status=`complete | unavailable | truncated | redirect-rejected`。`R59Quote=(quote_sha256,exact_text,zh_explanation,
candidate_ids,field_ids,claim_ids)`；每note内quote SHA unique，text是decoded snapshot/local bytes连续substring。只有complete note可被
pass/fail或Authority dimension/requirement yes/no/required/not-required引用；truncated/unavailable只能说明unknown，绝不决定route。

## P2 independent source verification

P1完成notes/reduction并关闭known task tabs后content-first进入P2。Reviewer从candidate计算`verification_ordinals`：收集所有
pass/fail FieldResult和Authority dimension/requirement使用的external refs，去重升序，范围10..16、最多7项。Reviewer按相同URL/
host/in-app-browser约束各create一次、读initial snapshot并立即close；每条引用quote须为review snapshot连续文本。任一quote
缺失、normal page unavailable、tool timeout、tab/close不确定都是finding；无引用的unknown external note不重读。

Reviewer从retained JSON重算complete/prefix hash、quote hash/substring；从repository bytes复核local refs；验证每个quote的
candidate/field/claim IDs与subrecord evidence sufficiency；再重算15x6 fields、AuthorityRoute、candidate outcomes和overall。
External verification不把页面/reviewer提升为architecture authority。

## Total reduction

K1-K6各输出
`R59CandidateAssessment=(candidate_id,sixteen_field_results,mandatory_gap_ids,candidate_inherent_fail_ids,authority_route,
dependency_state,install_side_effect_class,outcome)`；K7固定custom-excluded。Outcome first-match：

1. inherent fail非空 => remain-blocked。
2. mandatory gaps恰field13、gap=dependency-prerequisite、dependency=admission-required、authority private => dependency-route。
3. mandatory gaps非空 => remain-blocked。
4. authority unknown => remain-blocked。
5. authority Blueprint/Contract/Application => 对应route。
6. 15 fields全pass、dependency accepted/not-applicable、authority private => tf00-technical-candidate。
7. 其余type-valid case => remain-blocked。

因此fail/unknown先于upstream route；Blueprint/Contract/Application仅是其他15 fields全pass后的唯一gap；dependency route只处理
field13；K7不参与。

Overall escalation order=`K6,K2,K3,K1,K4,K5`；按technical、dependency、Contract、Application、Blueprint、K0类别依次first-
match。`R59OverallAssessment=(candidate_outcomes,route_focus_candidate,overall_decision,next_route,rationale_field_ids)`；outcomes恰
K1..K7 ID顺序。Mapping total：technical => eligible/tf00 successor/all16 FieldIds；dependency => remain-blocked/dependency successor/
`(dependency-and-supply-chain,r24-authority-route)`；Contract/Application/Blueprint => remain-blocked/同名successor/
`(r24-authority-route)`；无nonblocked/nonexcluded => K0/remain-blocked/none/empty。Within-class取escalation order第一个；focus不是
selection/adoption。

## Ownership and phases

P0-P4 exact candidate set恰十四paths：四个writable readers（本R59、`plans/README.md`、主TF00 plan、`STATUS.md`）加R49-R58
十个frozen paths。Protected r26/r30/r48也匹配上述hashes；其他paths只读。

| Phase | Exact tuple | Token | Allowed effect |
|---|---|---|---|
| P0 | `{r59, in_progress, plan_review, fourteen-path-plan-ProjectControl}` | `r59-plan-review-v1` | local authority reads、static candidate、independent plan review |
| P1 | `{r59, in_progress, source_assessment, fourteen-path-assessment-ProjectControl}` | `r59-source-read-v1` | plan review=0/0/0后16-node reads/notes/reduction |
| P2 | `{r59, in_progress, source_and_assessment_review, fourteen-path-assessment-ProjectControl}` | `r59-assessment-review-v1` | independent bounded quote verification与candidate review |
| P3 | `{r59, ready, closeout_authorization_pending, fourteen-path-closeout-ProjectControl}` | `r59-closeout-pending-v1` | review=0/0/0后等待owner；index empty |
| P4 | `{r59, in_progress, candidate_commit_review, fourteen-path-closeout-ProjectControl}` | `r59-candidate-commit-v1` | 新owner授权后stage/Commit/exact review |
| P5 | `{r59, accepted, accepted_closeout, four-path-closeout-ProjectControl}` | `r59-accepted-closeout-v1` | candidate review=0/0/0后four-reader closeout Commit/review |

Transition全部content-first：核前tuple/hashes，只改four readers先建立相同next tuple，静态验证后才产生phase effect。P0/P2 review
任一finding整体reject且不原位修复；P0=0/0/0且现有owner授权才进P1；P1完成fixed notes/reduction和known task-tab closure后进
P2；P2=0/0/0只进P3。P3无Commit授权；P4/P5需新的owner明确授权。Mixed tuple、staged transient、input/path/phase drift或
越phase effect立即停止。

## Validation, stop and rollback

P0：HEAD/branch/three trees、fourteen-path allowlist、technical/service paths unchanged/absent、all hashes、four-reader singleton、
`git diff --check`、R49-R59 no-index whitespace、regular UTF-8/LF/final-LF、links、no secret。P1/P2：16 nodes、tagged hash/
substring、verification ordinals、source-class separation、quote claim IDs、15x6 fields、AuthorityRoute equality、K7 exclusion、
dependency record、unknown preservation、total reduction和known task-tab closure。不得用service presence/API availability/marketing/
self-report/rejected design恢复eligibility。

Stop：accepted authority/hash/source/host/candidate/field/path/phase drift；需要login/download/target/service query/install/uninstall/
entitlement/certificate/service mutation、fixed pages外source、second URL/extra snapshot/navigation，或P1/P2 tool/tab lifecycle不确定。
Source不足写unknown；tool/tab不确定整体停止。Reviewer finding需distinct successor。

Rollback：P0-P3未提交只撤R59与三个external readers，保留R49-R58。P4/P5需新owner授权；已提交错误用new indexed successor/
Commit，不amend/rewrite。

## Deviations and remaining risks

Accepted authority deviation：none。相对rejected R57/R58，R59有意不把transient CUA调用流水复制为tracked Evidence；它用实时
timeout/closure stop与P2 independent quote re-read治理过程，这符合Repository默认Git检查/风险审查边界，不是平台Gate/Evidence。

Remaining risks：dynamic page可能在P1/P2间漂移，accessibility text可能不完整，Apple政策和project releases会变化，persistent
service扩大攻击面/on-call成本，bounded inventory不穷尽；因此custom永久excluded，K0始终是合法完整结果。

## R59 source notes and assessment

P0为空。只有P1可追加fixed notes、candidate assessments与overall assessment。
