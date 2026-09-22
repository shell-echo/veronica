# TF00 F4 controller route disposition correction

## 状态与授权

`blocked`

`CurrentF4ControllerRouteDispositionCorrection={f4-controller-route-disposition-correction, blocked, plan_review_failed, five-path-static-ProjectControl}; token=f4-controller-route-disposition-correction-plan-review-failed-v1`

`CorrectionInput=owner-explicit-resolution; PlanCandidateState=rejected; PlanReviewState=failed; PlanReviewCounts={slot1=1/4/1,slot2=1/3/2}; PlanReviewEffectiveCounts=2/6/2; InventoryState=not-started; AssessmentState=not-started; TerminalDecision=not-issued; RouteTerminalState=blocked-no-automatic-correction; SourceReadAuthorization=not-granted; ExecutionAuthorization=not-granted; NoAutomaticCorrection=true`

本切片由owner在前计划按`NoAutomaticSuccessor=true`终止后明确授权。它是独立correction，不修改、恢复或执行
已拒绝的plan candidate；当前只授权C0计划候选写入与静态验证。

## 适用输入与事实边界

- 根`AGENTS.md`：Repository ProjectControl、成熟机制优先、变更白名单、独立review、外部操作与成熟度边界。
- [rejected controller route disposition](TF00_F4_CONTROLLER_ROUTE_DISPOSITION.md)，owner handoff后的完整文件SHA-256=
  `sha256:b3646775e6592a2ba726ad93a009fbba3c993b36d79e66fd578b2c264b54f3eb`。只消费D1有效`1/4/0`、停止事实和
  owner-explicit handoff；不继承其candidate为可执行输入。
- [F4 standard-workflow Provider research](TF00_F4_STANDARD_WORKFLOW_RESEARCH.md)，当前完整文件SHA-256=
  `sha256:fc481a1c5ec7f2043f69cec04296aa2957bda43caa2e2f9c1b0d3590c004de28`；只消费`blocked-no-r3r5`、R3R4 finding与
  quarantine/absent事实。
- [F4 source-research execution prerequisite delivery](TF00_F4_SOURCE_RESEARCH_EXECUTION_PREREQUISITE_DELIVERY.md)，SHA-256=
  `sha256:0e729f0876a226b0a4e681d92cea1c43890885f4e44705c1496eb0c676aaab92`；只消费已交付boundary，不继承历史授权。
- source execution identity仍为`f4-provider-maturity-materiality-source-execution-v1`，但本计划不创建或执行该execution。

上述Digest只锁定C0 dispatch input。C1/C3 publication对current reader的状态同步必须另记post-review Digest，不回溯改受审snapshot。
任一输入在对应受审candidate锁定前漂移都停止该阶段。

## Scope

本计划只回答有限存在性问题：在下述冻结universe中，是否至少一个已有controller/supervisor能力可以在不试运行、
不安装依赖、不读取source/network的条件下，仅依靠当前可复核静态证据证明满足八项能力要求。

结论只对该frozen universe有效。本计划不声称枚举所有可能产品、host软件或全球方案，也不允许用本次无qualified结果
推导全局不可行。

## Frozen candidate universe

### Fixed logical candidates

required-only顺序如下；不得在C2增删、合并或重命名：

1. `codex-exec-command-surface`
2. `python3-stdlib-subprocess`
3. `perl-core-ipc-open3-posix`
4. `ruby-stdlib-open3-process`
5. `swift-foundation-process`
6. `darwin-launchd-launchctl`
7. `repo-tf00-runner`
8. `repo-tf00-environment-probe`
9. `repo-tf00-verify-baseline`
10. `r3r4-custom-shell-perl-comparator`

每个fixed candidate的class与member_paths恰为：

| candidate_id | candidate_class | member_paths |
|---|---|---|
| `codex-exec-command-surface` | `task-surface` | `[]` |
| `python3-stdlib-subprocess` | `runtime-api` | `[/usr/bin/python3]` |
| `perl-core-ipc-open3-posix` | `runtime-api` | `[/usr/bin/perl]` |
| `ruby-stdlib-open3-process` | `runtime-api` | `[/usr/bin/ruby]` |
| `swift-foundation-process` | `runtime-api` | `[/usr/bin/swift]` |
| `darwin-launchd-launchctl` | `os-service` | `[/bin/launchctl]` |
| `repo-tf00-runner` | `repository-asset` | `[feasibility/tf00/runner.py]` |
| `repo-tf00-environment-probe` | `repository-asset` | `[feasibility/tf00/environment_probe.py]` |
| `repo-tf00-verify-baseline` | `repository-asset` | `[feasibility/tf00/verify_baseline.py]` |
| `r3r4-custom-shell-perl-comparator` | `rejected-comparator` | `[plans/TF00_F4_STANDARD_WORKFLOW_RESEARCH.md]` |

表内member_paths是完整集合，C2不得追加runtime module或实现路径；其他文件只能作为EvidenceRef，不改变candidate identity。
第10项固定`excluded`，只作已拒绝对照；不得因其静态字段较齐全而重新评为qualified。第7–9项只代表对应当前文件，
不代表整个仓库或历史实现。

### Bounded standalone discovery slots

roots恰为ASCII排序的
`/bin,/opt/homebrew/bin,/opt/homebrew/sbin,/sbin,/usr/bin,/usr/local/bin,/usr/local/sbin,/usr/sbin`；entry names恰为ASCII排序的
`chpst,daemon,expect,gtimeout,prlimit,runit,runsv,s6-supervise,s6-svscan,script,setsid,supervisorctl,supervisord,timeout`。

C2必须对全112个`root/name`槽位各生成一条DiscoverySlot，不得只记录present项。root absent、entry absent、symlink、non-regular、non-executable、
permission denied、realpath failure和证据工具结果不完整都有独立状态。DiscoverySlot required-only keys依次为
`slot_revision,slot_id,root_path,entry_name,path,root_state,lstat_state,object_type,executable_state,device,inode,uid,mode,byte_count,
sha256,realpath_state,realpath,evidence_state,reason`。

`evidence_state` enum恰为`complete,unknown`。只有regular executable、identity完整、realpath成功且文件完整hash成功的slot才生成
standalone CandidateRecord，candidate_id固定为`standalone:<path>`。其他slot仍保留在matrix，但不伪造可用候选。

`slot_revision=f4-controller-discovery-slot-v1`。roots与names分别按上述顺序使用1-based index，slot_id固定为
`standalone-slot/<root-index>/<name-index>`。`root_state` enum恰为`present-directory,absent,unknown`；`lstat_state` enum恰为
`present,absent,unknown`；`object_type` enum恰为`regular,directory,symlink,other,none,unknown`；`executable_state` enum恰为
`yes,no,not-applicable,unknown`；`realpath_state` enum恰为`resolved,not-applicable,unknown`。device/inode/uid/byte_count是非负integer或`null`，
mode是四位octal string或`null`，sha256是`sha256:<64 lowercase hex>`或`null`，realpath是absolute path或`null`。
reason enum恰为`slot-complete-present,slot-complete-absent,slot-root-absent,slot-symlink,slot-non-regular,slot-non-executable,
slot-permission-denied,slot-realpath-failed,slot-hash-incomplete,slot-metadata-unknown`。

112条slot后唯一DiscoveryMatrix record的required-only keys依次为
`matrix_revision,universe_revision,ordered_slot_refs,complete_slot_count,unknown_slot_count,decision`；matrix revision=
`f4-controller-discovery-matrix-v1`，universe revision=`f4-controller-bounded-universe-v1`。ordered_slot_refs恰为112项，每项keys依次为
`slot_id,slot_sha256`，按root-index再name-index排列。decision enum恰为`complete,incomplete`；只有unknown_slot_count=0且所有ref digest匹配才为
`complete`，否则C2只能写AssessmentAbort。

### Universe closure

universe恰由10个fixed logical candidates、112个DiscoverySlot与从complete/present slots确定生成的standalone CandidateRecords组成。
C2不得新增其他root、name、runtime、SDK、service、tool surface或repo asset；发现可能遣漏只能记为Deviation，不改变本次
bounded conclusion。因此`bounded-universe-no-qualified`不是“所有方案都不可行”。

## Typed evidence schema

### CandidateRecord

top-level required-only keys依次为
`candidate_revision,candidate_id,candidate_class,member_paths,identity,bindings,capabilities,classification,reasons`。

- `candidate_revision=f4-controller-candidate-record-v1`。
- `candidate_class` enum恰为`task-surface,runtime-api,os-service,standalone,repository-asset,rejected-comparator`。
- `member_paths`是ASCII排序、唯一的absolute/repository-relative path array；无path的task surface为空array。
- `identity` required-only keys依次为
  `availability_state,origin_state,origin,version_state,version_or_revision,license_basis_state,license_or_platform_basis,evidence_refs`。
  availability enum恰为`present,absent,unknown`；origin/version/license各state enum恰为`known,unknown`。
  `evidence_refs`始终为ASCII排序、唯一且非空的EvidenceRef array；absent/unknown也必须引用对应的静态缺席或不完整证据。
- `bindings` required-only keys依次为
  `argv_binding,cwd_binding,environment_binding,tool_identity_binding`；四项各为EvidenceCell，不得合并成一个自由文本。
- `capabilities` required-only keys依次为
  `launch_ownership,absolute_deadline,terminal_state_domain,separate_raw_streams,pre_growth_byte_cap,cleanup_absence,
  durable_raw_receipt,upgrade_exit_boundary`；八项各为EvidenceCell。
- `classification` enum恰为`qualified,disqualified,unknown,unavailable,excluded`。
- `reasons`为非空、ASCII排序、唯一reason-code array，不得以叙述文本改变reducer。

### EvidenceCell

required-only keys依次为`state,evidence_refs,reason`。`state` enum恰为`supports,contradicts,unknown`；`evidence_refs`为ASCII排序、唯一的
EvidenceRef array。`supports/contradicts`必须非空；`unknown`只有在完全缺失证据时可以为空，已有不完整、冲突、截断或
“需要未授权方法”证据时必须引用完整可得证据。`reason`为单一预定ReasonCode。缺失、不完整、tool-display truncation、
需要动态probe、需要network/source或存在互相冲突的证据都固定为`unknown`，不得记为`contradicts`。

EvidenceRef required-only keys依次为`evidence_id,evidence_kind,locator,byte_range_or_field,sha256`。`evidence_kind` enum恰为
`repository-file,local-file,local-metadata,task-tool-contract,prior-reviewed-record`。摘要必须对应完整文件/record Digest或明确字段域；
不得使用搜索结果摘要、知名度、未锁定网页或writer无证据声明。

`sha256`始终为`sha256:<64 lowercase hex>`；repository/local file域是完整文件bytes，prior-reviewed-record域是其canonical bytes，
local-metadata与task-tool-contract域是对应EvidenceNote `content`的完整UTF-8 bytes。EvidenceNote required-only keys依次为
`evidence_revision,evidence_id,evidence_kind,locator,content_encoding,content,byte_count,sha256`；revision=
`f4-controller-evidence-note-v1`，encoding固定`utf-8`，content是完整非截断文本，byte_count与sha256都对应content bytes。
所有evidence_id在C2内唯一；local-metadata/task-tool-contract的EvidenceRef必须与同ID EvidenceNote的kind、locator和content Digest完全相同。

ReasonCode只允许下列grammar，其中占位符只能取本计划已列的field/enum名：

- `identity:<availability|origin|version|license-basis>:<present|absent|known|unknown>`
- `binding:<argv-binding|cwd-binding|environment-binding|tool-identity-binding>:<supports|contradicts|unknown>`
- `capability:<launch-ownership|absolute-deadline|terminal-state-domain|separate-raw-streams|pre-growth-byte-cap|cleanup-absence|durable-raw-receipt|upgrade-exit-boundary>:<supports|contradicts|unknown>`
- `evidence:<missing|incomplete|conflicting|requires-dynamic-probe|requires-network-or-source|tool-output-truncated>`
- `classification:<qualified|disqualified|unknown|unavailable|excluded>`
- `excluded:rejected-r3r4`

## Reducer

每个CandidateRecord按下列唯一顺序归约：

1. `r3r4-custom-shell-perl-comparator` -> `excluded`。
2. availability=`absent` -> `unavailable`。
3. bindings或capabilities任一EvidenceCell=`contradicts` -> `disqualified`。
4. availability=`unknown`，或identity的origin/version/license任一state=`unknown` -> `unknown`。
5. bindings或capabilities任一EvidenceCell=`unknown` -> `unknown`。
6. 只有identity全known、四bindings与八capabilities全`supports` -> `qualified`。

已有binding/capability contradiction不会被identity或其他capability unknown覆盖。每个归约结果都必须与`reasons`的预定
ReasonCode集合一致。

## Overall decision reducer

AssessmentSummary required-only keys依次为
`assessment_revision,universe_revision,discovery_matrix_ref,ordered_candidate_refs,qualified_candidate_ids,
unknown_candidate_ids,negative_candidate_ids,deviations,decision,reasons`。三个ID arrays都按candidate_id ASCII排序且互斥；
`ordered_candidate_refs`覆盖全部fixed与stand-alone CandidateRecords。

`assessment_revision=f4-controller-route-assessment-v1`，`universe_revision=f4-controller-bounded-universe-v1`。
discovery_matrix_ref required-only keys依次为`matrix_revision,matrix_sha256`；ordered_candidate_refs每项keys依次为
`candidate_id,candidate_sha256`。negative_candidate_ids恰包含`disqualified,unavailable,excluded`；unknown和qualified分别只进入同名array。
`deviations`最多64项，每项required-only keys依次为
`deviation_revision,deviation_id,category,subject,evidence_refs,impact,state`；revision=`f4-controller-route-deviation-v1`，category enum恰为
`possible-universe-omission,evidence-limit,other`，state固定`recorded-non-expanding`。Deviation只显式限定结论，不改变universe或reducer。

decision恰为：

- 若`qualified_candidate_ids`非空：`bounded-universe-qualified-set-nonempty`。保留全部qualified IDs，不在本计划中选唯一实施方案。
- 否则若`unknown_candidate_ids`非空：`bounded-universe-inconclusive`。
- 否则：`bounded-universe-no-qualified`。该结论只表示冻结universe中全部非qualified，不是全局infeasible。

多个qualified candidate不是错误或停止条件；本计划只证明非空集合并完整发布该集合。后续选型若被owner授权，
必须在独立实施计划中比较Adapter、供应链、运维、升级与退出成本。

## C2 evidence acquisition boundary

C2只允许：

- 读取冻结repository files、可读local files、filesystem metadata与当前task已暴露的tool contract。
- 使用`rg`、`rg --files`、`stat`、`shasum`及等价的只读Repository/host inventory命令，但不得以`--version`、`--help`、导入runtime module
  或任何其他方式启动被评估候选。
- 对无静态证据的能力写`unknown`并继续完成matrix/reducer，不把“需要动态probe/network/source”当作阶段级停止。

C2不允许读取quarantined leaf内容、运行controller/target process、preflight、source/network/browser/CUA、安装package、修改环境或生成
technical artifact。如果无法完成112-slot matrix、只读tool输出被截断且无法用同一已授权方法分页、或发生workspace外部副作用，
C2 writer只追加AssessmentAbort required-only record
`abort_revision,phase,completed_slot_count,last_completed_slot_id,reason,available_evidence_refs,state`，state=`assessment-aborted`，然后停止。

C2持久化上限固定为：112条DiscoverySlot各不超过2048 bytes；最多122条CandidateRecord各不超过16384 bytes；
最多256条EvidenceNote各不超过8192 bytes；最多64条Deviation各不超过2048 bytes；AssessmentSummary不超过65536 bytes；
AssessmentAbort不超过16384 bytes。所有记录均为canonical compact JSON及末尾LF。AssessmentSummary与AssessmentAbort互斥，
因此C2最多555条记录；C2新增记录总上限为4718592 bytes。任一单条或总量超限
都使用AssessmentAbort，不截断证据或扩大上限。

## 固定阶段、writer与publication

### C0 plan candidate

写入本计划、前计划handoff与三个current reader，生成精确五文件candidate snapshot。当前只授权C0。

### C1 plan review and publication

两名fresh reviewer只读审查同一C0 snapshot。两份结果都返回后，由未参与review的唯一ProjectControl publisher写入review原始/去重结果，
并同步五reader。publisher白名单恰为：

- `plans/TF00_F4_CONTROLLER_ROUTE_DISPOSITION_CORRECTION.md`
- `plans/TF00_F4_CONTROLLER_ROUTE_DISPOSITION.md`
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`
- `plans/README.md`
- `STATUS.md`

两份址/0/0时publisher只能将C2置为`ready-awaiting-owner-authorization`；任一finding时将candidate置为immutable rejected、路线终止为
`blocked-no-automatic-correction`。publisher不得修改candidate Scope/schema/reducer或在同步中开始C2。

### C2 bounded inventory and assessment candidate

只有C1双审0/0/0且owner另行授权后，唯一C2 writer才能按本计划append DiscoveryMatrix、EvidenceRefs、CandidateRecords、
Deviations与AssessmentSummary或AssessmentAbort。C2 writer只能写本计划；其他四reader在C3 publication前不改变。

### C3 assessment review and publication

两名fresh reviewer只读审查同一C2 exact candidate。两份结果都返回后，由未参与review的唯一ProjectControl publisher在上述同一五文件
白名单内记录review结果并同步current state。两份址0/0/0时才能发布AssessmentSummary已经reviewed的decision；任一finding时
assessment candidate immutable rejected，不发布路线结论。AssessmentAbort只发布aborted事实，不冒充三种assessment decision。

C0完成后恰剩C1、C2、C3三个user-visible步骤。C1或C3失败、C2 abort都终止本计划；不原位修正、不自动派生correction，
步骤数不增长。

## Non-goals

- 不在本计划选定唯一产品、编写Adapter/controller、执行preflight或读取Provider source。
- 不修改Blueprint、Contract、Application、Module、accepted runner或被评估候选。
- 不将bounded-universe decision提升为Provider maturity、T5 disposition、TF00 acceptance、BP05 input或生产成熟度。
- 不清理或接管quarantined residue，不创建attempt-2 parent。
- 不授权stage、Commit、push、PR、部署或外部发布。

## 验证

C0自检至少包含：

- HEAD、三棵树、实际白名单、`git diff --check`和五reader唯一状态。
- 三个文件输入Digest、R3/D1停止事实、旧residue identity与attempt-2 parent absent。
- 10 fixed candidates、8 roots×14 names=112 slots、DiscoverySlot 19 keys、CandidateRecord/nested schema、EvidenceCell/EvidenceRef/EvidenceNote enum。
- per-candidate reducer六步、overall reducer三终态、multi-qualified、unknown与stop/abort分离。
- C1/C3 reviewer、publisher、C2 writer、五文件白名单与C0-C3三个剩余步骤的唯一性。

C1/C3 reviewer必须核对exact candidate snapshot并分类blocker/major/minor。publisher只记录review事实和预定状态转移，不得用出版修补finding。

## 停止条件

- C1/C3任一review finding；受审snapshot或锁定输入漂移；writer/reviewer/publisher所有权冲突。
- C2无法完成全112 slots或全部CandidateRecords；只读证据输出不完整；出现非预期外部副作用。
- 需要扩展universe、schema、enum、reducer、decision或白名单；需要运行候选、network/source、安装package或读取quarantine内容。

候选级证据不足、需要dynamic probe或network/source才能补齐不是C2停止条件；它必须写为`unknown`并进入overall reducer。
C2阶段级无法完成完整matrix/records才使用AssessmentAbort。

## Rollback、偏差与剩余风险

本切片在C3前都不产生可供下游消费的controller结论。未提交且未被消费的ProjectControl diff可回退；已提交或已被消费后只通过
新的显式切片回退，不重写共享历史。当前偏差仍是F4没有qualified controller；旧residue仍quarantine；F3B2另行blocked；
TF00和BP05不会因本计划提升状态。即使C3通过且decision为nonempty，仍需要owner另行授权的独立选型/实施切片。

## C1 independent plan review results

C1两名fresh reviewer审查了同一五文件candidate snapshot
`f4-controller-route-disposition-correction-c0-five-file-candidate-v1`，snapshot SHA-256=
`sha256:ba6649de48086ecabd6836e2690a40c34423e97b1d8681cd3d9f94cfa786cfe9`。slot1结果为
`1 blocker / 4 major / 1 minor`，slot2结果为`1 blocker / 3 major / 2 minor`；去重后的有效结果为
`2 blocker / 6 major / 2 minor`。candidate因此immutable rejected。

两个blocker为：

1. C1/C3 publication只给出writer与目标状态，没有冻结成功、失败、abort各分支的publication transformation与完整字段，publisher必须自行发明current tuple、token、review digest等内容。
2. `codex-exec-command-surface`既是被评估candidate，又是C2执行`rg`、`stat`、`shasum`等inventory命令所必需的命令面；计划同时禁止启动被评估candidate，形成自用矛盾。

六个major为：

1. DiscoverySlot没有冻结字段组合的一致性reducer，`unknown`元数据仍可能与`evidence_state=complete`并存并错误完成matrix。
2. AssessmentAbort只列keys，缺少完整enum、null规则、reason与生命周期；C2“立即停止”也没有和C3 abort publication闭合。
3. capacity计算遗漏DiscoveryMatrix且record总数至少为556；Deviation归属与AssessmentSummary大小上限也不一致，因此555条与4718592 bytes上限不可推导。
4. EvidenceRef referent没有全部持久化进C2/C3 snapshot，也没有C3复核时的存在性与digest重验规则，静态证据可能漂移或消失。
5. DiscoverySlot到standalone CandidateRecord缺少强制一对一引用与`member_paths`绑定；`identity完整`也未定义，universe closure不可机械核对。
6. identity各字段类型/null规则、EvidenceRef排序、完整ReasonCode一致性、AssessmentSummary reasons及AssessmentAbort等required artifact schema/reducer仍不完整。

两个minor为两组文字错误：C1/C3中的“两份址/0/0”“两份址0/0/0”，以及“可能遣漏”。reviewers同时确认本候选已实质改进
publisher授权、bounded scope、multiple-qualified outcome、unknown/no-qualified reducer、candidate-level unknown与phase abort区分，以及固定步骤数。

C1期间没有开始inventory，没有运行controller、target process、preflight，也没有读取source/network、浏览器/CUA或quarantine内容。
输入锁`sha256:b3646775e6592a2ba726ad93a009fbba3c993b36d79e66fd578b2c264b54f3eb`是dispatch时的rejected route plan；
C1 publication同步其current reader状态后的完整文件SHA-256为
`sha256:83c0ab3ca503cf3f02c3835423cfc08b636785064ab220d5a9bc856d790024b7`，不改变受审snapshot。

本切片终止为`blocked-no-automatic-correction`。按`NoAutomaticCorrection=true`，C2与C3取消；不原位修复，也不自动派生新的correction或增加步骤。

## Owner-authorized R2 handoff

owner随后明确授权在动作可控时连续完成新的固定四步路线。因此独立索引
[controller route disposition correction R2](TF00_F4_CONTROLLER_ROUTE_DISPOSITION_CORRECTION_R2.md)；该计划不恢复或原位修改本候选。

`CurrentF4ControllerRouteDispositionCorrectionR2={f4-controller-route-disposition-correction-r2, blocked, plan_review_failed, five-path-static-ProjectControl}; token=f4-controller-route-disposition-correction-r2-plan-review-failed-v1`

`CorrectionInput=owner-explicit-complete-four-steps; PlanCandidateState=rejected; PlanReviewState=failed; PlanReviewCounts={slot1=1/2/1,slot2=2/3/1}; PlanReviewEffectiveCounts=3/3/2; PlanReviewSnapshotSHA256=sha256:f52e20c0a1adb617d589f6bbf88c94b93180b5152039a611d640e97fbf8c191a; PlanReviewRecordSHA256=sha256:287110aa764ae8c52bac91d8bf08794c002c244ea605233a42afa9c71df3c5db; InventoryState=not-started; AssessmentState=not-started; TerminalDecision=not-issued; RouteTerminalState=blocked-no-automatic-correction; SourceReadAuthorization=not-granted; ExecutionAuthorization=not-granted; NoAutomaticCorrection=true`

P1双审分别为`1/2/1`与`2/3/1`，有效去重`3/3/2`；candidate immutable rejected，P2/P3取消且不自动派生后继。P0 hash自检使用的`shasum`经Perl shebang间接启动了被评估runtime，是停止依据；未运行controller、target或preflight，未访问Provider source/network。
