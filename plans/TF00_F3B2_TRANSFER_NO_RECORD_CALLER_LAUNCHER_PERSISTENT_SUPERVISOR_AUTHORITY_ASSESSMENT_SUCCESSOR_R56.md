# TF00 F3B2 transfer no-record caller launcher persistent-supervisor authority assessment successor r56

## 状态

`in_progress`。当前唯一 active tuple 是
`{r56, in_progress, plan_review, eleven-path-plan-ProjectControl}`，authority token 是
`r56-plan-review-v1`。repository owner 已授权 distinct r56 assessment、independent plan review，并在 review=`0/0/0`
后执行本计划冻结的 bounded read-only source assessment。P0 只允许十一路径 ProjectControl candidate、根规则要求的
mandatory local authority reads 与静态/独立 review；不得执行 P1 source program、形成 `R56SourceNote`，也不允许 external
browser/network、target probe、Python/tests/process、helper/daemon install/register/start、
service mutation、dependency retrieval、stage、Commit、retry、F3B3 或 BP05。

R55 exact plan review=`2 blocker / 4 major / 0 minor`。R55 的 per-run stdlib adapter 没有 pre-armed spawn ownership，
leader reap 后 group mutation 有 PGID reuse 风险，候选比较/input bounds/payload contract 不闭合，且 self-framing 不能
从不提供 EOF 的 outer interface 证明没有 hidden suffix。R55 immutable rejected，四个 technical paths 从未创建。
R56 不修 R55，也不预设“persistent supervisor”可行；只判断这些方向能否在 accepted authority 下成为后继候选，还是
必须 route 到 Blueprint、Application/Contract prerequisite、dependency successor 或 remain blocked。

## Frozen predecessors

- frozen r49：`b48a77e787ceb832edd3207a1b6292a5865bf10e362b10f66b98d71b92f16324`。
- frozen r50：`b7a14cc0b7bed741f512aa1c22b4e5f8ab5300635ee7e8853cdc4a64ca746cbf`。
- frozen r51：`79d601c513a6c36d28d2363437bd55161cbfb68f2dc14b6c818785a4be506eae`。
- frozen r52：`9b1502153328df3d04fb071638ea14154414452c8dfeac83280f802d5de7d286`。
- frozen r53：`8b228da162515f7d7576c71aef653699e49c2873246a6b0d688ab6b2d53bb737`。
- frozen r54：`7a90e1ace2ae7330a00c5a02cba4a88532959c889b506455934e6b0fb4b261ce`。
- frozen r55：`b45aec2eb17d56c9e73e9b079aba0c0337576a662de2c9bb046646a9fa8dec37`。
- protected accepted r48：`0bc362345070a4361547ec9fdd5ba5b2f736c80f180f6d12d7bab5a45988c15a`。
- protected accepted r30：`542fe06a96ad46e2d5b20c97f7c63e7dfdc3f92199805473ca262d3a72e5ab1a`。
- protected accepted r26：`35c23348e880ac12ba667e2c33153cd1596ee52a010afef498b77c4d1cae8efd`。

Hashes 只用于 Repository preservation。Rejected plans 只提供 correction findings，不是 semantic/capability input。

## Scope, non-goals and authority

Scope：只读比较 direct mature process-controller baseline，以及 pre-existing supervisor + caller-verifiable complete result
channel 的 bounded architecture directions；记录 bootstrap、identity、execution ownership、result completeness、安全、运维
与退出成本；从 accepted r24/r48 权威边界和 non-authoritative official mechanism references 归约唯一 next route。

Non-goals：不实现/prototype/compile/test任何 supervisor/client/channel；不安装、注册、加载、启动、停止、卸载或查询本机
service；不读 launchd database/process table/login items/credentials；不创建 app bundle、plist、entitlement、certificate、
socket、Mach service、XPC connection、VM/container或scratch；不修改 `feasibility/**`、`spec/**`、`modules/**`、R49-R55、
accepted r24/r26/r30/r48；不采用 dependency、不形成 public API/Contract/Gate/Evidence/Application/TF00 report/maturity；
不授权 Commit/push/retry/F3B3/BP05。

Authoritative inputs 只包括根 `AGENTS.md`、本计划/三个 external readers、accepted r48/r30/r26 和 current accepted r24
tuple/Digest `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`，尤其 r24
`01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`、`02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`、
`03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`、`04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`、
`08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`。`docs/REFERENCES.md` 与 external official pages 仅为候选机制的
non-authoritative read-only design reference；不能分配 Veronica authority、准入 dependency 或证明 maturity。

## Closed candidate inventory

| ID | Direction | Boundary |
|---|---|---|
| `K0-retain-blocked` | 保持 r48 fail-closed 与 R54 blocked | mandatory baseline；不产生新 capability |
| `K1-smappservice-launchdaemon-xpc` | signed app bundle 内由 `SMAppService` 注册的 privileged LaunchDaemon/Mach/XPC service | 必须分别证明 registration、system-domain identity、client authentication、uninstall与authority route |
| `K2-smappservice-agent-xpc` | signed app bundle 内的 user LaunchAgent/login-item/XPC service | same-UID 不自动提供 hostile confinement；必须独立证明其有限用途 |
| `K3-launchd-per-request-job` | persistent client/supervisor 向 launchd 委托每个 target job | private/unsupported job semantics、dynamic registration 或 pathname output 不能成为平台事实 |
| `K4-quicksand-supervisor` | Microsoft Quicksand VM supervisor direction | 尚未锁定 exact stable release；external dependency 的version/license/security/supply-chain/upgrade/exit/admission 独立治理 |
| `K5-boxlite-supervisor` | BoxLite embedded microVM direction | 尚未锁定 exact stable release；“无 daemon”不等于无 ownership/cleanup问题，dependency独立治理 |
| `K6-python-popen-controller` | current protected CPython 3.14.7 runtime 的 `subprocess.Popen` per-request controller baseline | R55遗漏的直接成熟候选；必须独立关闭 launch、pre-armed ownership、stable identity、complete outer result 与cleanup边界 |
| `K7-custom-persistent-daemon` | repository-owned standalone daemon/helper | 只在 K1-K6 每个成熟/平台候选都有candidate-inherent explicit fail时可继续；unknown或prerequisite route不能解锁custom |

inventory 不是市场穷尽，但它是本 assessment 的 closed set。P1不得添加第九方向、跨 candidate 拼接、用 K2 的 channel补
K1 identity，或用 K4/K5 marketing claim替代 locked-release facts。

## Exact assessment fields

每个 K1-K7 必须按以下 16 个 `FieldId` 各有一个 `pass | fail | unknown | route-only` verdict；K0 无 fields。

1. `preexisting-bootstrap-identity`：接受target request前已有exact controller/service code、runtime、config与epoch identity；
   persistent candidate还须有registration回执、重启persistence与currentness，per-request candidate须有authenticated invocation identity。
2. `bootstrap-install-authority`：谁可安装/注册/启停/卸载，是否需要 admin consent、privilege、entitlement、notarization或
   deployment policy；这些成本不能隐去。
3. `client-request-authentication`：supervisor 对 client identity、code-signing requirement、request nonce/generation与
   replay/cross-user/cross-workspace rejection 有可验证边界。
4. `operation-authorization-consumption`：supervisor 只消费 current same-lineage authorization/Lease/fencing；service presence
   或连接成功不授予 execution。
5. `ownership-before-execution`：执行 owner 在任何 target effect 前登记 exact request/generation/cutoffs/cleanup责任；若仍
   调用 spawn，必须关闭“child created but no stable identity/receipt”的 interrupted/blocking window。
6. `stable-target-identity`：target及descendants使用不会因 PID/PGID reuse误命中的稳定 handle/OS-owned job/VM identity；
   ownership loss 后禁止 mutation。
7. `complete-output-channel`：caller 可观察 stdout/stderr complete/empty EOF 或等价 OS-framed message completion；buffer
   prefix、自报length/hash、pathname存在或outer command exit不能单独 pass。
8. `atomic-result-currentness`：结果绑定 request nonce、supervisor epoch、target identity、cutoffs、bytes/Digests与 terminal
   cleanup state；publication/ack/recovery不能产生两个 current results。
9. `crash-restart-reconciliation`：caller/supervisor/target任一 crash、response loss、service restart/upgrade 后有 unknown与
   reconciliation路径；不得 blind retry。
10. `same-uid-and-privilege-isolation`：untrusted child不能借 same-UID/root/helper authority篡改 supervisor、channel、namespace、
    credential、result或cleanup；若 candidate只支持reviewed-code，必须显式 fail/route，不得称 confinement。
11. `filesystem-network-credential-scope`：exact deny/allow scope、revocation与destroy proof，不以默认daemon权限替代。
12. `audit-and-telemetry-nonauthority`：完整受治理 effect可审计；log/trace/heartbeat不能写 completion/authorization authority。
13. `dependency-and-supply-chain`：exact release/source/license/security/provenance/transitive dependencies与 accepted dependency
    record；K1-K3也必须覆盖Apple SDK/runtime/signing supply chain，不能写 not-applicable。
14. `upgrade-rollback-uninstall`：version migration、protocol compatibility、rollback、disable/uninstall、orphan cleanup与旧
    epoch fencing完整；卸载不能破坏已提交result或留下privileged residue。
15. `operational-cost`：installation UX、admin support、service health、diagnostics、resource floor、CI/dev compatibility、
    recovery/on-call与退出成本有界且明确。
16. `r24-authority-route`：该 direction 是否只实现 existing r24 private mechanism，或新增/改变 authoritative fact writer、
    public extension/compatibility、Credential/authorization owner、Sandbox lifecycle owner、deployment trust boundary。

`pass` 只允许引用一条或多条明确 affirmative source statements并满足 accepted input；source沉默、页面截断、推测、营销
摘要或仅存在API名一律 `unknown`。明确冲突是 `fail`。第16项只输出
`tf00-private-mechanism | blueprint-successor-required | application-contract-prerequisite | unknown`，field verdict=`route-only`。

## Source program

P1 source program 在 P0 后保持固定，恰为以下 15 nodes，strict ordinal、once、no search/free traversal。P0 为满足根
`AGENTS.md` 必读顺序而进行的 local authority review 不执行本 program、不产生 note，也不计作 P1 node invocation：

1. LOCAL_READ accepted r24 `01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`。
2. LOCAL_READ accepted r24 `02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`。
3. LOCAL_READ accepted r24 `03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`。
4. LOCAL_READ accepted r24 `04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`。
5. LOCAL_READ accepted r24 `08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`。
6. LOCAL_READ `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CANDIDATE_PHASE_STATE_SUCCESSOR_R26.md`。
7. LOCAL_READ `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CURRENT_PHASE_SELF_DESCRIPTION_SUCCESSOR_R30.md`。
8. LOCAL_READ `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_PUBLIC_RESULT_SCHEMA_CLOSURE_SUCCESSOR_R48.md`。
9. GET `https://developer.apple.com/documentation/servicemanagement/smappservice`。
10. GET `https://developer.apple.com/documentation/xpc`。
11. GET `https://developer.apple.com/documentation/foundation/nsxpcconnection`。
12. GET `https://developer.apple.com/documentation/security`。
13. GET `https://docs.python.org/3.14/library/subprocess.html#subprocess.Popen`。
14. GET `https://github.com/microsoft/quicksand`。
15. GET `https://github.com/boxlite-ai/boxlite`。

External access 只用 in-app browser visible pages，redirect后 final host只允许 `developer.apple.com`、`docs.python.org` 或
`github.com`，无 login/cookie输入/form/download/API/package manager/git clone。最多 7 network pages、每页最多一次 initial navigation加一次
accessibility snapshot、单页等待<=15s、总source phase<=120s。不得点击、运行页面代码、跟link或下载asset。页面 unavailable/
truncated/no relevant accessibility text 时对应 fields unknown，不换 mirror/search/cache。Local nodes 直接读取 repository
exact bytes，不运行 verifier/Python。

每 node 恰一 `R56SourceNote=(ordinal,source_kind,requested_identity,resolved_identity,accessed_at_utc,access_status,
content_identity,retained_snapshot_text,quotes,limitations)`。`source_kind=local | external`；`access_status=complete | unavailable | truncated |
timeout | redirect-rejected`；UTC使用`YYYY-MM-DDTHH:MM:SSZ`。local `content_identity` 是 exact file SHA-256；external
`content_identity` 是 snapshot title、final URL 与完整 accessibility snapshot UTF-8 bytes SHA-256 的有序三元组，非complete
仍保留可得值并在limitations说明边界。local `retained_snapshot_text=null`；external必须把工具返回的完整accessibility
snapshot逐字保留为该字段，UTF-8 byte length必须<=200000，超界只保留bounded prefix并标记truncated，不能支持pass。
`quotes` 是按原出现顺序的
`R56Quote=(quote_sha256,exact_text,zh_explanation,candidate_ids,field_ids)` tuple；candidate与field IDs均canonical-order、
duplicate-free。external quote必须是 retained snapshot中连续可见文本，local quote必须是frozen file bytes解码后的连续文本；
quote SHA-256由exact UTF-8 text重算。source note只是ProjectControl reference，不是 Contract Evidence。禁止用“没有看到”
导出fail，禁止截断quote改变限定语；`pass`引用的每个quote必须有完整`content_identity`，否则降为unknown。

## Total reduction

每个 K1-K7 输出 `R56CandidateAssessment=(candidate_id,sixteen_field_results,mandatory_gap_ids,authority_route,
dependency_state,install_side_effect_class,custom_precondition,outcome)`。每个 field result 恰为
`R56FieldResult=(field_id,verdict,normalized_value,source_note_ordinals,quote_sha256s,rationale)`；fields恰16项、按FieldId顺序。
第1-15项 verdict只为`pass | fail | unknown`；只有field 2的`normalized_value`可为install enum、field 13可为dependency enum，
其余第1-15项必须为null。第16项verdict=`route-only`且normalized_value恰为上文四个authority-route值之一。
source ordinals升序唯一，quote Digests顺对应notes内出现顺序，且每条引用quote必须在对应note中同时列出当前candidate与field。
`pass`须至少一条qualifying quote；`fail`须引用明确冲突quote；
`unknown`不得被空白rationale升级。`mandatory_gap_ids`精确等于第1-15项中`fail | unknown`的FieldId tuple；CandidateAssessment
的`install_side_effect_class`、`dependency_state`与`authority_route`分别逐字等于field 2、13、16的normalized_value。security
boundary与operational costs只由对应field results表达，不另设可矛盾副本。

`dependency_state = not-applicable | admission-required | accepted | rejected | unknown`；它必须是field 13的唯一projection。
K4/K5 在当前没有 accepted record时只能`admission-required`；K6若没有accepted protected runtime dependency record也只能
`admission-required | unknown`，不能因stdlib名称写not-applicable。`install_side_effect_class = none | user-install |
user-registration | admin-install | admin-registration | managed-deployment | unknown`，且必须是field 2的唯一projection；
source没有affirmative statement时不得写none。当前assessment不把owner尚未授权实际install误写为candidate技术缺口；任何未来
install/register仍须distinct plan与owner授权。`custom_precondition`对K1-K6恒为`not-applicable`；K7只有在K1-K6每个都至少有
一个由affirmative source conflict支持、且不是missing input/admission/authorization导致的mandatory `fail`时才为`satisfied`，
否则为`not-satisfied`。

每 candidate outcome按first-match：

1. K7且custom precondition不是satisfied => `remain-blocked`。
2. authority route=`blueprint-successor-required` => `blueprint-route`。
3. authority route=`application-contract-prerequisite` => `application-prerequisite-route`。
4. dependency state=`admission-required`，且除field 13外没有mandatory fail/unknown => `dependency-route`。
5. dependency state=`rejected | unknown`，任一 mandatory field fail/unknown，或route unknown => `remain-blocked`。
6. 其余且全部15 mandatory fields pass、dependency state=`accepted | not-applicable`、route=tf00-private-mechanism =>
   `tf00-technical-candidate`。

Overall按固定 escalation order `K6,K2,K3,K1,K4,K5,K7` first-match：先找`tf00-technical-candidate`，否则找
`dependency-route`，否则找`application-prerequisite-route`，否则找`blueprint-route`，否则K0。这个顺序只用于最小化
custom、privilege与上游权威变更的next-route focus，不是technology selection或adoption。输出
`R56OverallAssessment=(candidate_outcomes,route_focus_candidate,overall_decision,next_route,rationale_field_ids)`，其中
`overall_decision=remain-blocked | technical-candidate-eligible`；`next_route=blueprint-successor |
application-contract-prerequisite | tf00-technical-successor | dependency-successor | none`。route只允许后继计划，不授权
implementation/install/service mutation。`route_focus_candidate`不表示selected/admitted dependency；rationale IDs必须精确等于
触发该candidate outcome的FieldId tuple。`candidate_outcomes`恰为K1..K7按ID顺序的`(candidate_id,outcome)` tuple；focus outcome
到next route的映射恰为technical/dependency/application/blueprint四类到同名successor，只有technical使overall decision为
`technical-candidate-eligible`。无非blocked outcome时focus=`K0-retain-blocked`、rationale为空、decision=`remain-blocked`且
next route=`none`。鉴于当前无 accepted Application/Contract、无 dependency admission、无install authorization，assessment
不能把这些缺口推测为pass；K0是合法完整结果。

## Ownership and phases

P0-P4 exact candidate set恰十一paths。

Writable readers：

- `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_PERSISTENT_SUPERVISOR_AUTHORITY_ASSESSMENT_SUCCESSOR_R56.md`
- `plans/README.md`
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`
- `STATUS.md`

Byte-identical preservation：R49、R50、R51、R52、R53、R54、R55 的上述 exact paths/hashes；protected accepted
r26/r30/r48也必须匹配上述hashes。其他paths只读。

| Phase | Exact tuple | Token | Allowed effect |
|---|---|---|---|
| P0 | `{r56, in_progress, plan_review, eleven-path-plan-ProjectControl}` | `r56-plan-review-v1` | mandatory local authority reads、static candidate与independent review only |
| P1 | `{r56, in_progress, source_assessment, eleven-path-assessment-ProjectControl}` | `r56-source-read-v1` | plan review=0/0/0后15-node bounded reads与R56 notes/assessment only |
| P2 | `{r56, in_progress, assessment_review, eleven-path-assessment-ProjectControl}` | `r56-assessment-review-v1` | browser/network quiescent；exact candidate independent review only |
| P3 | `{r56, ready, closeout_authorization_pending, eleven-path-closeout-ProjectControl}` | `r56-closeout-pending-v1` | review=0/0/0后等待owner；index empty |
| P4 | `{r56, in_progress, candidate_commit_review, eleven-path-closeout-ProjectControl}` | `r56-candidate-commit-v1` | owner另行明确授权后stage/Commit/exact review |
| P5 | `{r56, accepted, accepted_closeout, four-path-closeout-ProjectControl}` | `r56-accepted-closeout-v1` | candidate review=0/0/0后four-reader closeout Commit/review |

所有transition content-first：先核前tuple/frozen hashes，只改four readers并建立四者相等的next tuple，静态验证后才产生
phase effect。P0 review非零整体reject且不原位修复；0/0/0且当前owner授权才进P1。P1完成固定reads、notes、total
reduction并确认browser quiescent后进P2；review非零reject，0/0/0只进P3。P3没有Commit授权；P4/P5必须等待新的owner
明确授权。mixed tuple、staged transient、candidate/source/scope/authority drift或越phase effect立即停止。

## Validation, stop, rollback and risks

P0：baseline HEAD/branch/three trees、eleven-path allowlist、technical/service paths unchanged/absent、frozen hashes、four-reader
singleton、`git diff --check`、R49-R56 no-index whitespace、regular UTF-8/LF/final-LF、local links、no secret。P1/P2：exact
15 nodes once、host/request/time caps、no clicks/download/auth、source notes完整、16 fields/K1-K7 cardinality、all unknowns
preserved、total reduction重算、browser/network quiescent。不得用 local service presence、API availability、marketing text、
single happy path、self-report或r55 rejected design恢复eligibility。

停止：任何 accepted authority/hash/source/host/candidate/field/path/phase drift；需要login、download、target query、install/
uninstall、entitlement/certificate、service mutation、dependency source/download beyond the fixed pages、second URL或无法确认browser quiescence；source不足则
unknown而非扩大查询。任一 reviewer finding拒绝当前candidate，需distinct successor。

Rollback：P0-P3未提交只撤R56与三个external readers，保留R49-R55。P4/P5需新owner授权；已提交错误用新indexed
successor/Commit，不amend/rewrite。主要残余风险是Apple文档动态页面对accessibility snapshot不完整、产品版本与部署
政策变化、privileged helper显著的签名/支持/安全成本，以及任何persistent service都扩大攻击面与on-call负担。这些风险
不能因OS框架成熟而归零。

## R56 source notes and assessment

P0为空。只有P1可按固定ordinals append notes、candidate assessments与overall assessment。
