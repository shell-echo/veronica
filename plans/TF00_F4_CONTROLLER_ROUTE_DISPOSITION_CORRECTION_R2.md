# TF00 F4 controller route disposition correction R2

## 状态与授权

`blocked`

`CurrentF4ControllerRouteDispositionCorrectionR2={f4-controller-route-disposition-correction-r2, blocked, plan_review_failed, five-path-static-ProjectControl}; token=f4-controller-route-disposition-correction-r2-plan-review-failed-v1`

`CorrectionInput=owner-explicit-complete-four-steps; PlanCandidateState=rejected; PlanReviewState=failed; PlanReviewCounts={slot1=1/2/1,slot2=2/3/1}; PlanReviewEffectiveCounts=3/3/2; PlanReviewSnapshotSHA256=sha256:f52e20c0a1adb617d589f6bbf88c94b93180b5152039a611d640e97fbf8c191a; PlanReviewRecordSHA256=sha256:287110aa764ae8c52bac91d8bf08794c002c244ea605233a42afa9c71df3c5db; InventoryState=not-started; AssessmentState=not-started; TerminalDecision=not-issued; RouteTerminalState=blocked-no-automatic-correction; SourceReadAuthorization=not-granted; ExecutionAuthorization=not-granted; NoAutomaticCorrection=true`

owner已明确授权连续完成本计划固定P0-P3四步。该授权只在P1两份独立审查均为`0/0/0`时允许P2；任一review finding、input drift或P2 abort都按本计划停止，不自动增加步骤。

## 适用输入与baseline

- execution baseline HEAD=`7098a3ce14478f21868ca61da6a27aab78a12cee`。
- [first correction](TF00_F4_CONTROLLER_ROUTE_DISPOSITION_CORRECTION.md)在P0写入R2 handoff前的完整文件SHA-256=`sha256:ee10e6e66d8134eb73af1d5b71c9c9858c6f22703157b248dffcbb8ec61bf51c`；只消费C1有效`2/6/2`、停止事实和owner后继授权。reviewer从当前文件删除首个空行加`## Owner-authorized R2 handoff`标题及其后全部bytes、保留前缀最后一个LF，即可重建并复算该输入。
- [rejected route plan](TF00_F4_CONTROLLER_ROUTE_DISPOSITION.md) current完整文件SHA-256=`sha256:83c0ab3ca503cf3f02c3835423cfc08b636785064ab220d5a9bc856d790024b7`；只消费D1停止事实，不恢复candidate。
- [standard-workflow research](TF00_F4_STANDARD_WORKFLOW_RESEARCH.md)完整文件SHA-256=`sha256:fc481a1c5ec7f2043f69cec04296aa2957bda43caa2e2f9c1b0d3590c004de28`；只消费`blocked-no-r3r5`与quarantine/absent事实。
- [execution-prerequisite delivery](TF00_F4_SOURCE_RESEARCH_EXECUTION_PREREQUISITE_DELIVERY.md)完整文件SHA-256=`sha256:0e729f0876a226b0a4e681d92cea1c43890885f4e44705c1496eb0c676aaab92`；只消费已交付boundary，不继承source或execution授权。

P0/P2 snapshot锁定前任一适用输入漂移都停止对应阶段。P1/P3 publication更新current reader后另记post-publication digest，不回改已审snapshot。

## Scope与结论边界

本计划只判断冻结universe中是否存在至少一个已有controller/supervisor能力，可由当前可复核静态证据证明满足四项binding和八项capability。结论只覆盖本计划明列的9个fixed candidates与112个standalone discovery slots；不得外推为全球无方案、Provider成熟、TF00接受、BP05输入或生产可用。

## Inventory基础设施与candidate隔离

当前Codex `exec_command`/shell command surface以及P2允许的`test`、`printf`、`rg`、`stat`、`shasum`、`readlink`、`sort`、`wc`只属于Repository inventory基础设施，明确排除在candidate universe外；它们的本次自用不得作为任何candidate capability evidence。

P2不得启动、导入或请求`--version`/`--help`于任何被评估candidate。特别地，不得运行Python、Perl、Ruby、Swift、launchctl、repository runner/probe/verifier、discovered executable或rejected comparator。inventory基础设施和candidate universe两者不重叠，因此不存在command-surface self-use。

## Frozen universe

### Fixed candidates

required-only顺序与member paths固定如下：

| candidate_id | class | member_paths |
|---|---|---|
| `python3-stdlib-subprocess` | `runtime-api` | `[/usr/bin/python3]` |
| `perl-core-ipc-open3-posix` | `runtime-api` | `[/usr/bin/perl]` |
| `ruby-stdlib-open3-process` | `runtime-api` | `[/usr/bin/ruby]` |
| `swift-foundation-process` | `runtime-api` | `[/usr/bin/swift]` |
| `darwin-launchd-launchctl` | `os-service` | `[/bin/launchctl]` |
| `repo-tf00-runner` | `repository-asset` | `[feasibility/tf00/runner.py]` |
| `repo-tf00-environment-probe` | `repository-asset` | `[feasibility/tf00/environment_probe.py]` |
| `repo-tf00-verify-baseline` | `repository-asset` | `[feasibility/tf00/verify_baseline.py]` |
| `r3r4-custom-shell-perl-comparator` | `rejected-comparator` | `[plans/TF00_F4_STANDARD_WORKFLOW_RESEARCH.md]` |

第9项固定`excluded`。其他fixed candidate只代表明列path，不代表整个runtime、OS或repository。

### Standalone slots

roots按下列顺序固定：`/bin,/opt/homebrew/bin,/opt/homebrew/sbin,/sbin,/usr/bin,/usr/local/bin,/usr/local/sbin,/usr/sbin`。entry names按下列顺序固定：`chpst,daemon,expect,gtimeout,prlimit,runit,runsv,s6-supervise,s6-svscan,script,setsid,supervisorctl,supervisord,timeout`。

8×14=112个slot，按root index再name index排序。`slot_id=standalone-slot/<1-based-root-index>/<1-based-name-index>`，`path=<root>/<name>`。不得扩展root/name；可能遗漏只记Deviation。

## DiscoverySlot schema与一致性reducer

每条canonical compact JSON+LF的required-only keys依次为：

`record_type,slot_revision,slot_id,root_path,entry_name,path,root_state,object_state,object_type,executable_state,device,inode,uid,mode,byte_count,sha256,evidence_state,reason,standalone_candidate_id`

固定值与类型：

- `record_type=discovery-slot`；`slot_revision=f4-controller-discovery-slot-r2-v1`。
- `root_state`=`present-directory|absent|unknown`；`object_state`=`present|absent|not-applicable|unknown`；`object_type`=`regular|directory|symlink|other|none|unknown`；`executable_state`=`yes|no|not-applicable|unknown`。
- device/inode/uid/byte_count为非负integer或`null`；mode为四位octal string或`null`；sha256为`sha256:<64 lowercase hex>`或`null`。
- `evidence_state=complete|unknown`；standalone_candidate_id为`standalone:<path>`或`null`。

只允许下列七种完整tuple；任何无法落入一行的观察都归约为对应unknown行，不得自由组合：

| row | root | object | type | executable | metadata | sha256 | evidence | reason | standalone id |
|---|---|---|---|---|---|---|---|---|---|
| A | absent | not-applicable | none | not-applicable | all null | null | complete | `slot-root-absent` | null |
| B | present-directory | absent | none | not-applicable | all null | null | complete | `slot-entry-absent` | null |
| C | present-directory | present | regular | yes | all non-null | non-null | complete | `slot-complete-present` | `standalone:<path>` |
| D | present-directory | present | regular | no | all non-null | null | complete | `slot-non-executable` | null |
| E | present-directory | present | symlink | not-applicable | all non-null | null | complete | `slot-symlink-excluded` | null |
| F | present-directory | present | directory或other | not-applicable | all non-null | null | complete | `slot-non-regular` | null |
| G1 | unknown | unknown | unknown | unknown | all null | null | unknown | `slot-root-metadata-unknown` | null |
| G2 | present-directory | unknown | unknown | unknown | all null | null | unknown | `slot-entry-metadata-unknown` | null |
| G3 | present-directory | present | regular | yes | all non-null | null | unknown | `slot-hash-unknown` | null |

“metadata all non-null”恰指device、inode、uid、mode、byte_count五项。slot canonical digest取完整JSON行含末尾LF的SHA-256。

## DiscoveryMatrix与universe closure

唯一matrix required-only keys依次为：

`record_type,matrix_revision,universe_revision,ordered_slot_refs,complete_slot_count,unknown_slot_count,standalone_candidate_ids,decision`

固定`record_type=discovery-matrix`、`matrix_revision=f4-controller-discovery-matrix-r2-v1`、`universe_revision=f4-controller-bounded-universe-r2-v1`。每个ordered_slot_ref required-only keys为`slot_id,slot_sha256`，恰112项。counts从slot evidence_state机械计数；standalone IDs恰等于112个slot中非null standalone_candidate_id的ASCII排序唯一集合。只有112 refs digest全部匹配且unknown count=0时decision=`complete`，否则decision=`incomplete`并走AssessmentAbort。

每个matrix standalone ID必须恰有一条CandidateRecord；其`source_slot_id`等于对应slot_id且`member_paths=[slot.path]`。每个C行必须恰映射一条standalone record，非C行不得映射。另有且只有9条fixed records。该双向一一规则定义universe closure。

## Persistent EvidenceNote与EvidenceRef

所有EvidenceRef的referent必须作为EvidenceNote持久化在同一P2 plan bytes内，P3 snapshot因此自包含referent内容。

EvidenceNote required-only keys依次为：

`record_type,evidence_revision,evidence_id,evidence_kind,source_locator,source_scope,source_sha256,content_encoding,content,byte_count,content_sha256`

固定`record_type=evidence-note`、revision=`f4-controller-evidence-note-r2-v1`、encoding=`utf-8`。kind=`repository-file|local-file|local-metadata|prior-reviewed-record`；scope=`complete-file-digest|lstat-record|projectcontrol-record`。content必须是完整、非截断的canonical UTF-8 evidence payload；byte_count与content_sha256对应content bytes。source_sha256对应source_scope：完整文件bytes、canonical lstat payload或被复制ProjectControl record的UTF-8 bytes。

EvidenceRef required-only keys依次为`evidence_id,content_sha256`。数组按evidence_id ASCII排序且唯一，必须精确匹配同bundle EvidenceNote。P3在review前逐项验证全部note/ref、重新读取仍存在的source_locator并按source_scope复算source_sha256；referent消失、变化或不可读均是P3 input drift并使assessment review失败，不发布decision。这样外部source不能在C2与C3之间静默漂移。

## CandidateRecord完整schema

required-only keys依次为：

`record_type,candidate_revision,candidate_id,candidate_class,source_slot_id,member_paths,identity,bindings,capabilities,classification,reasons`

固定`record_type=candidate-record`、revision=`f4-controller-candidate-record-r2-v1`。class=`runtime-api|os-service|repository-asset|rejected-comparator|standalone`。source_slot_id对fixed为`null`，对standalone为对应slot_id。member_paths为ASCII排序唯一string array，并满足上述fixed表或standalone一一规则。

identity required-only keys依次为`availability_state,origin_state,origin,version_state,version_or_revision,license_basis_state,license_or_platform_basis,evidence_refs`：

- availability=`present|absent|unknown`。
- origin/version/license state均为`known|unknown`；state known时对应value为非空string，unknown时必须为`null`。
- evidence_refs按evidence_id排序、唯一且至少一项，证明availability及所有known值；unknown值不要求另造证据。

bindings required-only keys依次为`argv_binding,cwd_binding,environment_binding,tool_identity_binding`；capabilities required-only keys依次为`launch_ownership,absolute_deadline,terminal_state_domain,separate_raw_streams,pre_growth_byte_cap,cleanup_absence,durable_raw_receipt,upgrade_exit_boundary`。每项均为EvidenceCell。

EvidenceCell required-only keys依次为`state,evidence_refs,reason`。state=`supports|contradicts|unknown`；refs按evidence_id排序且唯一。supports/contradicts必须非空；unknown可以为空，若已有不完整或冲突证据则必须引用。reason只可为对应字段的`binding:<kebab-field>:<state>`或`capability:<kebab-field>:<state>`。

classification=`qualified|disqualified|unknown|unavailable|excluded`。reasons必须等于下列派生集合ASCII排序去重后的完整数组，不得增删：

- `classification:<classification>`；
- `identity:availability:<availability_state>`、`identity:origin:<origin_state>`、`identity:version:<version_state>`、`identity:license-basis:<license_basis_state>`；
- 12个EvidenceCell的reason。

candidate reducer顺序唯一：rejected comparator→excluded；availability absent→unavailable；任一cell contradicts→disqualified；availability unknown或任一identity state unknown→unknown；任一cell unknown→unknown；否则12 cells全supports且identity全known→qualified。

## Deviation、AssessmentSummary与decision

Deviation是独立record，required-only keys依次为`record_type,deviation_revision,deviation_id,category,subject,evidence_refs,impact,state`；固定revision=`f4-controller-route-deviation-r2-v1`，category=`possible-universe-omission|evidence-limit|other`，state=`recorded-non-expanding`，refs按evidence_id排序。

AssessmentSummary required-only keys依次为：

`record_type,assessment_revision,universe_revision,discovery_matrix_ref,ordered_candidate_refs,ordered_deviation_refs,qualified_candidate_ids,unknown_candidate_ids,negative_candidate_ids,decision,reasons`

固定revision=`f4-controller-route-assessment-r2-v1`。matrix ref keys=`matrix_revision,matrix_sha256`；candidate ref keys=`candidate_id,candidate_sha256`，覆盖全部9 fixed和全部standalone；deviation ref keys=`deviation_id,deviation_sha256`。三个ID arrays按ASCII排序、互斥并覆盖全部candidate：negative恰含disqualified/unavailable/excluded。

- qualified非空→decision=`bounded-universe-qualified-set-nonempty`，reasons恰为`[decision:qualified-set-nonempty]`。
- qualified为空且unknown非空→decision=`bounded-universe-inconclusive`，reasons恰为`[decision:unknown-set-nonempty]`。
- qualified与unknown均为空→decision=`bounded-universe-no-qualified`，reasons恰为`[decision:all-candidates-negative]`。

多个qualified是成功的nonempty set，不在本计划选唯一实施方案。

## AssessmentAbort完整schema与生命周期

若matrix incomplete、tool output截断、capacity超限、unexpected workspace side effect、source drift或bundle validation失败，P2停止正常reduction，写恰一条AssessmentAbort。required-only keys依次为：

`record_type,abort_revision,phase,completed_slot_count,last_completed_slot_id,reason,evidence_refs,state`

固定`record_type=assessment-abort`、revision=`f4-controller-assessment-abort-r2-v1`、phase=`slot-inventory|record-construction|bundle-validation`、completed count为0..112 integer；count=0时last ID必须null，否则必须是ordered slots第count项；reason=`slot-evidence-unknown|tool-output-incomplete|capacity-exceeded|workspace-side-effect|source-drift|bundle-validation-failed`；refs按evidence_id排序；state=`assessment-aborted`。

Abort bundle只含已完成的ordered slots、其EvidenceNotes、可得matrix和恰一条Abort；不得含AssessmentSummary。P2 abort不会跳过P3：两名reviewer仍审同一abort snapshot。两份0/0/0后publisher只发布`blocked-assessment-aborted`事实；任一finding发布`blocked-assessment-abort-review-failed`。两者都不发布三种decision。

## Capacity与canonical bundle

每条record均为canonical compact JSON、UTF-8、末尾LF。上限：112 DiscoverySlot×2048；1 DiscoveryMatrix×32768；最多121 CandidateRecord×16384（9 fixed+112 standalone）；最多256 EvidenceNote×8192；最多64 Deviation×2048；1 AssessmentSummary×65536，或互斥的1 AssessmentAbort×16384。

正常路径最大records=`112+1+121+256+64+1=555`；最大bytes=`229376+32768+1982464+2097152+131072+65536=4538368`。任一单条、类型数量或总量超限都写capacity-exceeded Abort，不截断或扩容。

P2 bundle以`## P2 bounded inventory candidate`标题追加到本计划，随后是一个`jsonl` fenced block。record顺序固定为slots、matrix、EvidenceNotes按evidence_id、CandidateRecords按candidate_id、Deviations按deviation_id、最后Summary或Abort。bundle SHA-256对应fence内所有JSONL bytes（不含fence）。

## Exact snapshot与review record

五个current reader固定为：

1. 本计划；
2. `plans/TF00_F4_CONTROLLER_ROUTE_DISPOSITION_CORRECTION.md`；
3. `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`；
4. `plans/README.md`；
5. `STATUS.md`。

snapshot manifest按上述顺序，每行恰为`<path>\t<decimal-byte-count>\tsha256:<64 lowercase hex>\n`；snapshot SHA-256为完整manifest UTF-8 bytes的SHA-256。reviewer开始与结束都复算manifest和snapshot。

PlanReviewRecord和AssessmentReviewRecord均以canonical compact JSON+LF追加到本计划，required-only keys依次为`record_type,review_revision,snapshot_sha256,slot_results,effective_findings,outcome`。slot_results恰两项，keys=`slot,blocker_count,major_count,minor_count`；effective_findings是按`finding_id` ASCII排序的required-only records，keys=`finding_id,severity,summary`；outcome=`passed|failed`。review record SHA-256对应完整JSON行含LF。plan revision=`f4-controller-plan-review-r2-v1`；assessment revision=`f4-controller-assessment-review-r2-v1`。

## P0-P3固定步骤与所有权

### P0 plan candidate

唯一writer写本计划、first correction handoff、feasibility current state、plans index和STATUS，共五文件。本步骤结束锁定五文件snapshot。P0不得inventory或运行candidate。

### P1 dual plan review and exact publication

两名未参与P0写入的reviewer只读审同一snapshot。唯一publisher只把ReviewRecord追加到本计划并在五reader替换current tuple/detail；不得修计划正文。

P1通过模板：

- tuple=`CurrentF4ControllerRouteDispositionCorrectionR2={f4-controller-route-disposition-correction-r2, in_progress, inventory_authorized, five-path-static-ProjectControl}; token=f4-controller-route-disposition-correction-r2-inventory-authorized-v1`
- detail=`CorrectionInput=owner-explicit-complete-four-steps; PlanCandidateState=accepted-for-execution; PlanReviewState=passed; PlanReviewCounts={slot1=0/0/0,slot2=0/0/0}; PlanReviewSnapshotSHA256=<snapshot>; PlanReviewRecordSHA256=<record>; InventoryState=authorized; AssessmentState=not-started; TerminalDecision=not-issued; RouteTerminalState=active; SourceReadAuthorization=not-granted; ExecutionAuthorization=owner-granted-bounded-inventory; NoAutomaticCorrection=true`

任一finding模板：status blocked；tuple phase=`plan_review_failed`、token suffix=`plan-review-failed-v1`；detail把PlanCandidateState=`rejected`、PlanReviewState=`failed`、写入原始counts、effective counts、两个SHA，把InventoryState=`not-started`、AssessmentState=`not-started`、RouteTerminalState=`blocked-no-automatic-correction`、ExecutionAuthorization=`not-granted`，其余字段保持模板顺序和值。

### P2 bounded inventory and assessment candidate

只在P1通过后，唯一P2 writer使用上述基础设施，按schema向本计划追加bundle。P2期间其余四reader不变，顶部current state也保持P1 publication值，避免未审结果进入current state。正常或Abort bundle完成后锁定新的五文件snapshot；不得进行publication。

### P3 dual assessment review and exact publication

两名未参与P2写入的reviewer审同一P2 snapshot、全部referent与reducer。唯一publisher追加AssessmentReviewRecord并同步五reader。

- Summary review通过：status=`accepted`；tuple phase=`assessment_review_passed`，token suffix分别由decision固定为`qualified-set-nonempty-v1`、`inconclusive-v1`或`no-qualified-v1`；detail写Plan pass字段、`InventoryState=completed; AssessmentState=reviewed; AssessmentCandidateSnapshotSHA256=<snapshot>; AssessmentReviewState=passed; AssessmentReviewCounts={slot1=0/0/0,slot2=0/0/0}; AssessmentReviewRecordSHA256=<record>; TerminalDecision=<decision>; RouteTerminalState=completed; SourceReadAuthorization=not-granted; ExecutionAuthorization=consumed`。
- Summary review任一finding：status=`blocked`；phase/token=`assessment_review_failed`/`assessment-review-failed-v1`；detail写原始/effective counts，`InventoryState=completed; AssessmentState=rejected; TerminalDecision=not-issued; RouteTerminalState=blocked-no-automatic-correction; ExecutionAuthorization=consumed`。
- Abort review通过：status=`blocked`；phase/token=`assessment_aborted`/`assessment-aborted-v1`；detail写`InventoryState=aborted; AssessmentState=abort-reviewed`及review SHA/counts，`TerminalDecision=not-issued; RouteTerminalState=blocked-assessment-aborted; ExecutionAuthorization=consumed`。
- Abort review任一finding：status=`blocked`；phase/token=`assessment_abort_review_failed`/`assessment-abort-review-failed-v1`；detail写`InventoryState=aborted; AssessmentState=abort-review-failed`、原始/effective counts，`TerminalDecision=not-issued; RouteTerminalState=blocked-assessment-abort-review-failed; ExecutionAuthorization=consumed`。

所有P3 detail沿用P1模板相同字段顺序；新增assessment字段紧随AssessmentState。所有`<snapshot>`、`<record>`、counts与decision只能由受审bytes和review结果机械代入，publisher不得发明其他字段或值。

## Non-goals

- 不运行controller、target process、preflight或candidate，不读取Provider source/network/browser/CUA，不安装package或修改环境。
- 不选唯一产品，不编写Adapter，不修改Blueprint、Contract、Application、Module或accepted technical asset。
- 不读取quarantined leaf内容，不清理旧residue，不创建attempt-2 parent。
- 不stage、Commit、push、PR、部署或发布。

## 验证与停止条件

每步至少核对HEAD、三棵树、白名单、输入digest、五reader唯一current state、`git diff --check`、旧residue identity与attempt-2 absent。P1/P3任一finding、snapshot/input drift、ownership冲突即停止。P2只有按schema持久化Abort后进入P3；不得跳过review。任何需要扩展universe/schema/reducer/capacity/白名单或运行candidate/source/network的情况都停止。

固定总步骤只有P0、P1、P2、P3。P1失败时剩余0；P2 abort后只剩P3；P3后剩余0。不得原位修正失败candidate，也不得自动派生第三版correction。

## Rollback、偏差与剩余风险

本计划在P3 publication前不产生可供下游消费的controller结论。未提交且未被消费的ProjectControl diff可回退；已提交或已消费的变更只通过新显式切片回退。即使P3发布qualified nonempty，仍需独立选型与实施计划；inconclusive或no-qualified也只约束本冻结universe。F4、TF00与BP05不会因P0-P2提升成熟度。

## P1 dual plan review result

两名独立reviewer审查的五文件snapshot SHA-256为
`sha256:f52e20c0a1adb617d589f6bbf88c94b93180b5152039a611d640e97fbf8c191a`，开始与结束均无drift。slot1为
`1 blocker / 2 major / 1 minor`，slot2为`2 blocker / 3 major / 1 minor`；有效去重为
`3 blocker / 3 major / 2 minor`。

```jsonl
{"record_type":"plan-review-record","review_revision":"f4-controller-plan-review-r2-v1","snapshot_sha256":"sha256:f52e20c0a1adb617d589f6bbf88c94b93180b5152039a611d640e97fbf8c191a","slot_results":[{"slot":"slot1","blocker_count":1,"major_count":2,"minor_count":1},{"slot":"slot2","blocker_count":2,"major_count":3,"minor_count":1}],"effective_findings":[{"finding_id":"R2-P1-B01-CAPABILITY-SEMANTICS-UNDEFINED","severity":"blocker","summary":"十二项binding/capability缺少supports、contradicts与unknown的可观察判定语义。"},{"finding_id":"R2-P1-B02-SHASUM-PERL-CANDIDATE-OVERLAP","severity":"blocker","summary":"shasum以Perl执行，inventory基础设施与Perl candidate实际重叠。"},{"finding_id":"R2-P1-B03-PUBLICATION-TEMPLATES-NONEXACT","severity":"blocker","summary":"failure publication与ReviewRecord仍缺完整字段和值域，publisher仍需临场设计。"},{"finding_id":"R2-P1-M01-EVIDENCE-DERIVATION-UNBOUND","severity":"major","summary":"EvidenceNote content、kind/scope与source bytes或canonical metadata字段没有机械绑定。"},{"finding_id":"R2-P1-M02-DISCOVERY-SLOT-REFERENTS-UNBOUND","severity":"major","summary":"DiscoverySlot未引用持久EvidenceNote，非candidate slot可能在P2与P3之间漂移。"},{"finding_id":"R2-P1-M03-RECORD-REF-DIGEST-DOMAIN-UNDEFINED","severity":"major","summary":"matrix、candidate与deviation引用digest的bytes域和格式未冻结。"},{"finding_id":"R2-P1-m01-SUMMARY-DEVIATION-SCHEMA-ORDER","severity":"minor","summary":"summary ref排序、universe值及Deviation字段类型和cardinality未完全冻结。"},{"finding_id":"R2-P1-m02-DISCOVERY-ROW-COUNT-MISMATCH","severity":"minor","summary":"文案称七种tuple，实际表列九种。"}],"outcome":"failed"}
```

ReviewRecord完整JSON行含LF的SHA-256为`sha256:287110aa764ae8c52bac91d8bf08794c002c244ea605233a42afa9c71df3c5db`。

三个blocker分别为：十二项binding/capability没有冻结可观察判定语义；`shasum`实际通过`/usr/bin/perl`运行，导致inventory基础设施与Perl candidate重叠；failure publication与ReviewRecord仍缺完整字段和值域。三个major分别为EvidenceNote derivation没有机械绑定source bytes/metadata、DiscoverySlot没有持久referent、record ref digest domain未冻结。两个minor为summary/deviation剩余schema与排序缺口，以及“七种tuple”与实际九种不符。

P0自检和review复算使用了`shasum`。该命令是只读hash操作，没有运行controller、target、preflight，也没有读取Provider source/network或改变quarantine；但其Perl shebang意味着间接启动了被评估的Perl runtime，违反本计划candidate隔离，因此构成实际停止依据，不能进入P2。

按P1停止条件，本candidate immutable rejected，路线终止为`blocked-no-automatic-correction`。P2/P3取消，不原位修改，不自动派生后继。

## Owner-authorized qualification-profile handoff

owner随后授权继续正确的下一步。核对Blueprint层规则后，controller评估语义、证据引用与hash observer被确认属于TF00受限技术验证，不能写入Blueprint。因此独立索引
[F4 controller qualification profile](TF00_F4_CONTROLLER_QUALIFICATION_PROFILE.md)，不创建r25且不恢复本候选。

`CurrentF4ControllerQualificationProfile={f4-controller-qualification-profile, blocked, profile_review_failed, five-path-static-ProjectControl}; token=f4-controller-qualification-profile-review-failed-v1`

`ProfileInput=owner-explicit-authority-correction; ProfileCandidateState=rejected; ProfileReviewState=failed; ProfileReviewCounts={slot1=1/2/0,slot2=1/1/0}; ProfileReviewEffectiveCounts=1/3/0; ProfileReviewSnapshotSHA256=sha256:f948e57c5edf7bdc977da9879b48a8dd14f0157d9b8abda0fada524b0d930d33; InventoryState=not-authorized; TerminalDecision=not-issued; BlueprintChange=none; ContractChange=none; CandidateExecutionAuthorization=not-granted; NoAutomaticSuccessor=true`

Q1双审分别为`1/2/0`与`1/1/0`，有效去重`1/3/0`；profile immutable rejected，inventory保持未授权且不自动派生后继。
