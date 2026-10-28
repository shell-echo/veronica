# TF00 F3B2 transfer no-record caller launcher deterministic routing authority assessment successor r57

## 状态

`in_progress`。当前唯一 active tuple 是
`{r57, in_progress, plan_review, twelve-path-plan-ProjectControl}`，authority token 是
`r57-plan-review-v1`。repository owner 已授权 distinct r57 plan、independent review，并在 review=`0/0/0` 后执行本计划
冻结的 bounded read-only assessment。P0 只允许十二路径 ProjectControl candidate、根规则要求的 mandatory local authority
reads 与静态/独立 review；不得执行 P1 source program、形成 R57 assessment、访问 external browser/network、运行 Python/tests/
target process、查询或修改 service、安装 dependency、stage、Commit、retry、F3B3 或 BP05。

R56 exact plan review=`0 blocker / 6 major / 0 minor`。它以 non-exhaustive inventory 解锁 custom，未闭合 authority-route
evidence/mapping，允许 route 绕过 candidate-inherent failure，合并 Contract/Application 阶段，未封闭 K1-K3 dependency
acceptance，并缺少可复核的 source timing/task-browser closure receipts。R56 immutable rejected；P1 从未执行。R57 不原位
修正 R56，也不预设任何 mechanism 可行，只建立 distinct、deterministic、fail-closed routing assessment。

## Frozen and protected inputs

- frozen r49：`b48a77e787ceb832edd3207a1b6292a5865bf10e362b10f66b98d71b92f16324`。
- frozen r50：`b7a14cc0b7bed741f512aa1c22b4e5f8ab5300635ee7e8853cdc4a64ca746cbf`。
- frozen r51：`79d601c513a6c36d28d2363437bd55161cbfb68f2dc14b6c818785a4be506eae`。
- frozen r52：`9b1502153328df3d04fb071638ea14154414452c8dfeac83280f802d5de7d286`。
- frozen r53：`8b228da162515f7d7576c71aef653699e49c2873246a6b0d688ab6b2d53bb737`。
- frozen r54：`7a90e1ace2ae7330a00c5a02cba4a88532959c889b506455934e6b0fb4b261ce`。
- frozen r55：`b45aec2eb17d56c9e73e9b079aba0c0337576a662de2c9bb046646a9fa8dec37`。
- frozen r56：`54f20186537b165bc2390fb5b77b7bbc8095296d775d0c48da4cc48174604e6a`。
- protected accepted r48：`0bc362345070a4361547ec9fdd5ba5b2f736c80f180f6d12d7bab5a45988c15a`。
- protected accepted r30：`542fe06a96ad46e2d5b20c97f7c63e7dfdc3f92199805473ca262d3a72e5ab1a`。
- protected accepted r26：`35c23348e880ac12ba667e2c33153cd1596ee52a010afef498b77c4d1cae8efd`。

Hashes 只用于 Repository preservation。Rejected plans只提供 correction findings，不是 semantic/capability input。

## Scope, non-goals and authority

Scope：只读评估 direct mature process-controller baseline 与 pre-existing supervisor/caller-verifiable result-channel directions；
按 accepted authority、mechanism capability、security、dependency、deployment与operations分别给出确定性 gap 和 route。R57只
选择下一 owner，不选择技术；没有满足严格 reduction 的 route 时保留 K0 blocked。

Non-goals：不 prototype/compile/test/execute supervisor、client、channel或target；不安装、注册、加载、启动、停止、卸载或查询
service；不读 launchd database/process table/login items/credentials；不创建 bundle/plist/entitlement/certificate/socket/Mach
service/XPC connection/VM/container/scratch；不修改 `feasibility/**`、`spec/**`、`modules/**`、R49-R56或accepted r24/r26/
r30/r48；不采用 dependency，不形成 public API/Contract/Gate/Evidence/Application/TF00 report/maturity；不授权 Commit/push/
retry/F3B3/BP05。

Authoritative inputs 只包括根 `AGENTS.md`、本计划/三个 external readers、accepted r48/r30/r26，以及 current accepted r24
tuple/Digest `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607` 的五个下列 canonical
members。`docs/REFERENCES.md` 与 external pages 仅是 non-authoritative read-only mechanism reference；不能分配 Veronica
authority、产生 dependency acceptance 或证明 maturity。

## Closed assessment inventory

| ID | Direction | Assessment boundary |
|---|---|---|
| `K0-retain-blocked` | 保持 r48 fail-closed 与 R54 blocked | mandatory complete fallback；不产生 capability |
| `K1-smappservice-launchdaemon-xpc` | signed bundle 内的 privileged LaunchDaemon/Mach/XPC service | 分别评估 registration、system identity、client auth、result、uninstall与authority |
| `K2-smappservice-agent-xpc` | signed bundle 内的 user LaunchAgent/login-item/XPC service | same-UID不等于hostile confinement；只评估可证明的有限用途 |
| `K3-launchd-per-request-job` | client/supervisor向launchd委托每个target job | private/unsupported semantics与pathname result不得成为平台事实 |
| `K4-quicksand-supervisor` | Microsoft Quicksand VM supervisor direction | exact release未锁定；dependency/supply chain/upgrade/exit独立治理 |
| `K5-boxlite-supervisor` | BoxLite embedded microVM direction | exact release未锁定；no-daemon claim不证明ownership/cleanup |
| `K6-python-popen-controller` | protected CPython 3.14.7 `subprocess.Popen` per-request baseline | 直接回应R55遗漏；评估launch、ownership、identity、complete result与cleanup |
| `K7-custom-persistent-daemon` | repository-owned daemon/helper comparison reference | 永久`custom-excluded`；本inventory不穷尽市场，R57绝不解锁custom |

Inventory是本assessment的closed set，但不是市场穷尽。P1不得添加第九方向、组合candidate或把marketing claim当作locked-
release fact。K7只保留攻击面、维护、升级和退出成本的对照说明；不产生field pass、route、technical eligibility或后继custom
authorization。未来若要提出custom，必须先用distinct indexed successor建立可复现的适用成熟候选发现/排除边界。

## Exact fields and evidence projection

K1-K6各按以下16个`FieldId`产生一项result；K7没有field results且outcome固定`custom-excluded`。

1. `preexisting-bootstrap-identity`：target request接受前已有exact controller/service code、runtime、config与epoch identity；
   persistent candidate另需registration/currentness，per-request candidate需authenticated invocation identity。
2. `bootstrap-install-authority`：安装/注册/启停/卸载owner，admin consent、privilege、entitlement、notarization与deployment policy。
3. `client-request-authentication`：client identity、code requirement、nonce/generation、replay/cross-user/cross-workspace rejection。
4. `operation-authorization-consumption`：current same-lineage authorization/Lease/fencing；presence/connection不授予execution。
5. `ownership-before-execution`：任何target effect前登记request/generation/cutoffs/cleanup；关闭launch interrupted/blocking window。
6. `stable-target-identity`：target/descendants用不受PID/PGID reuse影响的handle/job/VM identity；ownership loss后禁止mutation。
7. `complete-output-channel`：caller可观察complete/empty EOF或等价OS-framed completion；prefix/self-length/pathname/outer exit不足。
8. `atomic-result-currentness`：result绑定nonce/epoch/target/cutoffs/bytes/Digests/terminal cleanup且最多一个current。
9. `crash-restart-reconciliation`：caller/supervisor/target crash、response loss、restart/upgrade后的unknown与reconciliation；不blind retry。
10. `same-uid-and-privilege-isolation`：child不能借same-UID/root/helper authority篡改supervisor/channel/namespace/result/cleanup。
11. `filesystem-network-credential-scope`：exact deny/allow、revocation与destroy proof；默认daemon权限不是scope。
12. `audit-and-telemetry-nonauthority`：governed effect可审计；log/trace/heartbeat不写completion/authorization authority。
13. `dependency-and-supply-chain`：exact release/source/license/security/provenance/transitive dependency与适用accepted record；Apple
    SDK/runtime/signing与CPython runtime也必须覆盖，不能因OS/stdlib名称写not-applicable。
14. `upgrade-rollback-uninstall`：protocol/version migration、rollback、disable/uninstall、orphan cleanup与old-epoch fencing。
15. `operational-cost`：installation UX、admin support、health、diagnostics、resource floor、CI/dev、recovery/on-call与exit cost。
16. `r24-authority-route`：只按下述AuthorityDelta映射，不由external source、candidate preference或writer自由决定。

`R57FieldResult=(field_id,verdict,normalized_value,gap_class,source_note_ordinals,quote_sha256s,rationale)`。第1-15项verdict只为
`pass | fail | unknown`；pass的gap=`none`，fail的gap只能`candidate-inherent`并引用明确冲突，unknown的gap只能
`missing-source | dependency-prerequisite | platform-prerequisite`。只有field 2 normalized value可为
`none | user-install | user-registration | admin-install | admin-registration | managed-deployment | unknown`，field 13可为
`not-applicable | platform-prerequisite | admission-required | accepted | rejected | unknown`，其他第1-15项必须null。Source沉默、
页面截断、推测、marketing或API名只能unknown；“没有看到”不能导出fail。

Field 16 verdict恒为`route-only`，gap=`none | route-prerequisite`，normalized value只为
`tf00-private-mechanism | blueprint-successor-required | contract-prerequisite | application-prerequisite | unknown`。它内嵌
`R57AuthorityDelta=(dimension_results,contract_state,application_state,local_authority_quote_ids,mechanism_quote_ids,route)`；
dimension顺序固定为`authoritative-fact-writer, authorization-or-credential-owner, sandbox-lifecycle-owner,
public-extension-or-compatibility, deployment-trust-boundary`，每项只为`yes | no | unknown`。

Authority route按first-match唯一映射：任一dimension yes => Blueprint；否则任一unknown => unknown；否则
`contract_state=required-unaccepted` => Contract；否则`application_state=required-unavailable`且contract_state=accepted =>
Application；否则application required但Contract不是accepted => Contract；否则二者均`not-required | accepted` => TF00 private。
`contract_state=not-required | required-unaccepted | accepted`、`application_state=not-required | required-unavailable |
accepted-input`；`accepted`/`accepted-input`必须引用exact accepted record，当前inputs没有这两类record，因此R57不得写它们。
每个dimension、contract/application state至少引用一条accepted local authority quote；每个`yes | no` dimension还须引用至少
一条candidate mechanism quote，unknown可由缺失机制事实导出。Mechanism quote只说明candidate fact，不能定义authority
mapping。Field 16的source notes必须包含local nodes 1-9，external quote不能单独产生route。

所有FieldResult source ordinals升序唯一，quote Digests按notes内出现顺序；每条quote须在对应note同时列当前candidate/field。
Pass须有qualifying affirmative quote，fail须有explicit conflict quote。`mandatory_gap_ids`精确等于fields 1-15中fail/unknown的
ordered IDs；`candidate_inherent_fail_ids`精确等于其中fail IDs。CandidateAssessment的install/dependency/authority values逐字
等于fields 2/13/16 normalized values，不允许重复自由metadata。

Dependency `accepted` 对K1-K6一律只在引用`DependencyAcceptanceRef=(record_id,candidate_id,exact_version,artifact_digest)`且该
record属于authoritative inputs时合法；当前没有这样的record。K1-K3需要Apple platform/SDK/signing input时只能
`platform-prerequisite | unknown`；K4/K5当前只能`admission-required`；K6 protected runtime identity不是dependency acceptance，
只能`admission-required | unknown`。`not-applicable`只在affirmative sources证明没有任何新增runtime/package/SDK/signing
component且accepted inputs已覆盖时合法。

## Fixed source program and receipts

P1 source program恰16 nodes，strict ordinal、once、no search/free traversal。P0按根规则进行的local authority review不执行
本program、不产生note，也不计作P1 invocation：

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

External reads只用in-app browser visible tabs；第一个固定URL的create-tab调用同时初始化CUA，不另做browser/state inventory。
每个URL恰一次initial navigation；create-tab返回的initial accessibility state就是唯一snapshot，不再snapshot/click/follow link。每个navigation工具
调用设置`timeout_ms=15000`；每个task-created tab在读取返回state后立即用一次close调用，close timeout同为15000。不得login/
cookie input/form/download/API/package manager/git clone。Final host只允许`developer.apple.com | docs.python.org | github.com`；
unavailable/truncated/timeout/disallowed redirect对应unknown，不换mirror/search/cache。

每个external node保留
`R57ExternalReadReceipt=(ordinal,tab_id,requested_url,final_url,final_host,navigation_started_monotonic_ms,
navigation_ended_monotonic_ms,navigation_elapsed_ms,navigation_count,snapshot_count,configured_timeout_ms,access_status,
close_started_monotonic_ms,close_ended_monotonic_ms,close_elapsed_ms,close_result)`。elapsed必须分别等于end-start且在`0..15000`；
counts必须`1,1`；close_result只为`closed | close-failed`。所有timing值是同一persistent CUA session中
`floor(performance.now())`产生的strict nonnegative integer；每个create/close API前后各取一次，第一轮初始化了一个create API且
没有额外snapshot/state call。`tab_id`是returned nonempty string，URL是长度1..2048的exact returned string，configured timeout
恒为15000；access status只为`complete | unavailable | truncated | timeout | redirect-rejected`。`R57SourcePhaseReceipt`记录exact七个external
receipts、tool elapsed总和、task-created tab IDs、closed tab IDs与unclosed IDs；总和必须<=210000ms，unclosed必须空。这里不声称
全局browser/network quiescence，只证明无pending CUA call且R57创建的tabs全部关闭；close-failed立即停止且不形成assessment。

每个node恰一
`R57SourceNote=(ordinal,source_kind,requested_identity,resolved_identity,accessed_at_utc,access_status,content_identity,
retained_snapshot_text,quotes,limitations,external_receipt_ordinal)`。Local content identity是exact file SHA-256、snapshot null、
receipt null。External content identity是snapshot title/final URL/完整accessibility snapshot UTF-8 SHA-256三元组；snapshot原文
作为canonical JSON string逐字保留，标准JSON解码后的UTF-8 bytes是hash input且byte length<=200000；超界只保留bounded prefix并
标记truncated。`source_kind=local | external`，UTC严格为`YYYY-MM-DDTHH:MM:SSZ`，source note access status使用上述同一闭合域。
`limitations`是ordered string tuple，空tuple表示没有已知限制。`R57Quote=(quote_sha256,exact_text,
zh_explanation,candidate_ids,field_ids)`按原文顺序；quote必须是对应local bytes或retained snapshot的连续文本。只有complete
content identity可支持pass。Source note/receipt只是Repository assessment reference，不是Contract Evidence。

## Total reduction

K1-K6各输出
`R57CandidateAssessment=(candidate_id,sixteen_field_results,mandatory_gap_ids,candidate_inherent_fail_ids,authority_route,
dependency_state,install_side_effect_class,outcome)`；K7输出固定`(K7-custom-persistent-daemon,custom-excluded)`。

Candidate outcome按first-match：

1. candidate_inherent_fail_ids非空 => `remain-blocked`。
2. mandatory_gap_ids恰为`(13)`、field 13 gap=`dependency-prerequisite`、dependency=`admission-required`且authority route=
   tf00-private-mechanism => `dependency-route`。
3. mandatory_gap_ids非空 => `remain-blocked`。
4. authority route=unknown => `remain-blocked`。
5. authority route=blueprint/contract/application prerequisite => 对应`blueprint-route | contract-route | application-route`。
6. 全部15 fields pass、dependency=`accepted | not-applicable`、authority=tf00-private-mechanism =>
   `tf00-technical-candidate`。
7. 其余type-valid case => `remain-blocked`。

因此上游route不能掩盖任何technical/security fail或unknown；Blueprint/Contract/Application只有在其他15项全部pass时才是唯一
剩余gap。Dependency route只处理field 13一个gap。K7永不进入reduction。

Overall escalation order固定`K6,K2,K3,K1,K4,K5`。先在该顺序找technical candidate，否则dependency route，否则contract
route，否则application route，否则blueprint route，否则K0。这个顺序只选择最窄next owner：现有成熟direct mechanism、较低
privilege/OS delegation、privileged service、external isolation；不形成technology selection。输出
`R57OverallAssessment=(candidate_outcomes,route_focus_candidate,overall_decision,next_route,rationale_field_ids)`；outcomes恰K1..
K7按ID顺序。Focus outcome到next route逐字映射为`tf00-technical-successor | dependency-successor | contract-successor |
application-successor | blueprint-successor`；只有TF00 route使decision=`technical-candidate-eligible`。无非blocked/excluded
outcome时focus=K0、rationale空、decision=`remain-blocked`、next route=`none`。Focus不是candidate adoption。

## Ownership and phases

P0-P4 exact candidate set恰十二paths。Writable readers恰为本R57、`plans/README.md`、
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`、`STATUS.md`；R49-R56八个frozen paths byte-identical preservation。Protected
r26/r30/r48也必须匹配上述hashes；其他paths只读。

| Phase | Exact tuple | Token | Allowed effect |
|---|---|---|---|
| P0 | `{r57, in_progress, plan_review, twelve-path-plan-ProjectControl}` | `r57-plan-review-v1` | mandatory local authority reads、static candidate、independent review only |
| P1 | `{r57, in_progress, source_assessment, twelve-path-assessment-ProjectControl}` | `r57-source-read-v1` | plan review=0/0/0后16-node reads、receipts、notes与reduction only |
| P2 | `{r57, in_progress, assessment_review, twelve-path-assessment-ProjectControl}` | `r57-assessment-review-v1` | task tabs closed；exact candidate independent review only |
| P3 | `{r57, ready, closeout_authorization_pending, twelve-path-closeout-ProjectControl}` | `r57-closeout-pending-v1` | assessment review=0/0/0后等待owner；index empty |
| P4 | `{r57, in_progress, candidate_commit_review, twelve-path-closeout-ProjectControl}` | `r57-candidate-commit-v1` | owner另行明确授权后stage/Commit/exact review |
| P5 | `{r57, accepted, accepted_closeout, four-path-closeout-ProjectControl}` | `r57-accepted-closeout-v1` | candidate review=0/0/0后four-reader closeout Commit/review |

Transitions全部content-first：核前tuple/hashes，只改four readers并先建立四者相同next tuple，静态验证后才产生phase effect。
P0 review非零整体reject且不原位修复；0/0/0且当前owner授权才进P1。P1完成固定reads/receipts/notes/reduction且task tabs全部
closed后进P2；review非零reject，0/0/0只进P3。P3无Commit授权；P4/P5等待新的owner明确授权。Mixed tuple、staged
transient、candidate/source/scope/authority drift或越phase effect立即停止。

## Validation, stop, rollback and risks

P0验证：baseline HEAD/branch/three trees、twelve-path allowlist、technical/service paths unchanged/absent、all frozen/protected hashes、
four-reader singleton、`git diff --check`、R49-R57 no-index whitespace、regular UTF-8/LF/final-LF、local links、no secret。P1/P2：
16 nodes once、7 external receipts、timeout/count/host/tab closure、15x6 field cardinality、AuthorityDelta local-evidence partition、
K7 exclusion、dependency acceptance rule、all unknown preservation与total reduction重算。不得用local service presence、API
availability、marketing、single happy path、self-report或rejected design恢复eligibility。

停止：任何accepted authority/hash/source/host/candidate/field/path/phase drift；需要login/download/target/service query/install/
uninstall/entitlement/certificate/service mutation、fixed pages以外dependency source、second URL、extra navigation/snapshot或task tab
无法关闭。Source不足写unknown，不扩大查询。任一review finding拒绝candidate，需distinct successor。

Rollback：P0-P3未提交只撤R57与三个external readers，保留R49-R56。P4/P5需新owner授权；已提交错误用新indexed successor/
Commit，不amend/rewrite。残余风险包括dynamic accessibility文本不完整、Apple部署政策与project releases变化、persistent service
攻击面/on-call成本，以及本次bounded inventory不能证明市场穷尽；因此R57永久排除custom unlock并允许K0完整收敛。

## R57 source notes and assessment

P0为空。只有P1可按固定ordinals追加receipts、notes、candidate assessments与overall assessment。
