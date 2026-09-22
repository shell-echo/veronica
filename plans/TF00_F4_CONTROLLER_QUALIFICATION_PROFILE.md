# TF00 F4 controller qualification profile

## 状态与授权

`blocked`

`CurrentF4ControllerQualificationProfile={f4-controller-qualification-profile, blocked, profile_review_failed, five-path-static-ProjectControl}; token=f4-controller-qualification-profile-review-failed-v1`

`ProfileInput=owner-explicit-authority-correction; ProfileCandidateState=rejected; ProfileReviewState=failed; ProfileReviewCounts={slot1=1/2/0,slot2=1/1/0}; ProfileReviewEffectiveCounts=1/3/0; ProfileReviewSnapshotSHA256=sha256:f948e57c5edf7bdc977da9879b48a8dd14f0157d9b8abda0fada524b0d930d33; InventoryState=not-authorized; TerminalDecision=not-issued; BlueprintChange=none; ContractChange=none; CandidateExecutionAuthorization=not-granted; NoAutomaticSuccessor=true`

owner授权建立并索引本profile candidate。本步骤只写受限技术评估语义并锁定Q0候选；Q1独立审查、后继inventory与assessment均需按步骤继续，不由本次写入提前执行。

## Authority boundary and inputs

- 根`AGENTS.md`与`spec/blueprint/AGENTS.md`共同要求Blueprint只定义架构与权威边界，不定义机器Evidence、Application实现或技术验证工具。
- current selected accepted Blueprint仍是`veronica-blueprint-kernel-v1-revision-0024`，declared Blueprint Digest=`sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`。本profile不修改、替换或扩展r24。
- [R2 controller route correction](TF00_F4_CONTROLLER_ROUTE_DISPOSITION_CORRECTION_R2.md)在Q0 handoff写入前的完整文件SHA-256=`sha256:204c77c1314864082708478ca33c70016aa3b1b49fd16ff2fe4684301b2c7f26`；只消费P1有效`3/3/2`、停止事实与owner新方向授权。reviewer从当前文件删除首个空行加`## Owner-authorized qualification-profile handoff`标题及其后全部bytes、保留前缀最后一个LF，即可重建并复算该输入。
- [F4 standard-workflow research](TF00_F4_STANDARD_WORKFLOW_RESEARCH.md)继续只提供`blocked-no-r3r5`、quarantine与source未授权事实。

本profile是TF00 Repository ProjectControl下的本地、非权威qualification rubric。它不形成Blueprint Decision Revision、Contract、Gate、EvidenceBundle、Provider兼容承诺或成熟度结论。后继assessment只能回答本profile冻结的有限技术问题。

## Scope

本profile只冻结：

1. 四项launch binding与八项supervision capability的可观察`supports|contradicts|unknown`语义；
2. 静态证据如何精确引用source bytes或canonical metadata；
3. evaluator infrastructure与candidate universe的隔离；
4. candidate与overall decision reducer。

本profile不枚举或评估candidate，不执行host inventory，不选择产品，不访问Provider source/network，不运行candidate/controller/preflight。

## Evaluator trust boundary

后继inventory只能使用当前Codex command surface、shell built-ins以及下列只读evaluator utilities：`/usr/bin/stat`、`/usr/bin/openssl dgst -sha256`、`rg`、`awk`、`sort`、`wc`、`od`、`readlink`。这些utilities是本次Repository assessment的observer，不进入candidate universe，其调用结果也不能作为它们自身或其他candidate满足controller capability的证据。

禁止使用`shasum`：当前host的`/usr/bin/shasum`以`/usr/bin/perl`解释，会启动被评估runtime。禁止运行、导入或请求`--help`/`--version`于任何candidate。若后继计划需要增加evaluator utility，必须先更新并重新审查本profile；不得在inventory中临场扩展。

后继inventory必须在开始和结束各记录`/usr/bin/openssl`与`/usr/bin/stat`的no-follow metadata tuple：`path,device,inode,uid,mode,byte_count,object_type`。两次tuple不一致、utility缺失、symlink、非regular或不可执行都使assessment abort；这些tuple只证明observer continuity，不证明candidate capability或供应链可信。

## Static evidence model

每项supports或contradicts必须引用至少一个持久`SourceSlice`；unknown在没有相关静态证据时可使用空引用，有不完整、冲突或受限证据时必须引用可得slice。

`SourceSlice` required-only fields依次为：

`slice_revision,slice_id,source_kind,source_locator,source_digest,byte_start,byte_end_exclusive,content_encoding,content,content_digest`

固定规则：

- `slice_revision=f4-controller-source-slice-v1`；slice_id在一次assessment内唯一。
- `source_kind=repository-file|local-file|projectcontrol-record|local-metadata`。
- file/record kinds的source_locator是repository-relative或absolute path；source_digest是完整source bytes的`sha256:<64 lowercase hex>`。
- file/record slice满足`0 <= byte_start < byte_end_exclusive <= source byte_count`；content必须恰等于该half-open byte range，不能改写、摘要或补字；content_digest覆盖content原始bytes。
- text content使用`utf-8`且必须严格解码；任意bytes使用`base64`，content是RFC 4648 canonical base64 text，content_digest仍覆盖解码后的原始bytes。
- `local-metadata`的source_locator是被观察path；byte_start=0；content_encoding=`utf-8`；content是下述canonical compact JSON加LF；byte_end_exclusive等于content UTF-8 byte count；source_digest与content_digest相同并覆盖完整content bytes。

canonical metadata JSON required-only keys依次为：

`metadata_revision,locator,observation,device,inode,uid,mode,byte_count,object_type,executable,error`

revision=`f4-controller-local-metadata-v1`；observation=`present|absent|unknown`；present时device/inode/uid/byte_count为非负integer、mode为四位octal、object_type=`regular|directory|symlink|other`、executable=`yes|no`、error=null；absent时五个identity字段均null、object_type=`none`、executable=`not-applicable`、error=null；unknown时identity均null、object_type=`unknown`、executable=`unknown`、error为`permission-denied|stat-failed|output-incomplete`。

P2/P3复核每个SourceSlice：file/record重新读取完整source、复算source digest与exact range；metadata对同locator执行相同no-follow observation并复算canonical JSON。absence不要求locator存在；它要求复算结果仍为同一absent payload。任何referent漂移、消失（对present source）、新出现（对absent source）、不可读或digest不匹配都停止受影响assessment。

所有后继record digest统一覆盖canonical compact JSON UTF-8 bytes加一个末尾LF，格式为`sha256:<64 lowercase hex>`。所有EvidenceRef required-only fields为`slice_id,slice_digest`，按slice_id ASCII排序且精确引用同bundle持久SourceSlice；DiscoverySlot也必须持有至少一项EvidenceRef，不能只让CandidateRecord引用证据。

## Evidence-state common reducer

对以下十二项标准分别应用：

1. 静态证据直接证明全部supports条件且没有contradictory slice：`supports`。
2. 任一静态证据直接证明任一contradicts条件：`contradicts`；其他未知不能覆盖该反证。
3. 其余情况，包括证据缺失、不完整、冲突、截断、只证明名称/存在/版本、需要动态probe或需要未授权source/network：`unknown`。

“常见实现”“文档声称成熟”“进程存在”“历史运行成功”都不能替代逐项supports证据。一个slice可以被多项引用，但每项独立归约。

## Four launch bindings

| field | supports only when static evidence proves | contradicts when static evidence proves |
|---|---|---|
| `argv_binding` | caller提供的executable与有序argv元素按字节边界传入launch primitive，不经过shell或command-string重解析；空值与参数边界有确定表示 | 必须拼接command string、经shell/eval解析，或无法保持参数边界 |
| `cwd_binding` | 每次launch携带独立absolute working-directory value，并在child执行前应用；不会修改共享process-global cwd | 只能继承或修改共享global cwd，或不支持per-launch cwd |
| `environment_binding` | 每次launch明确区分exact replacement或documented overlay；key/value字节域、继承规则与unset语义确定且不修改共享global environment | 依赖未声明ambient inheritance、修改共享global environment，或无法表达required key removal |
| `tool_identity_binding` | 被launch对象在验证与实际exec之间绑定同一immutable bytes/object identity；descriptor/image/digest binding能拒绝path replacement | 验证后仍按可替换pathname重新解析，或允许未绑定对象替换而继续launch |

## Eight supervision capabilities

| field | supports only when static evidence proves | contradicts when static evidence proves |
|---|---|---|
| `launch_ownership` | controller在target user code释放前取得唯一lifecycle handle与reap/terminal observation ownership；没有竞争reaper | target可先运行再登记、detached后无owner，或多个主体可竞争consume terminal state |
| `absolute_deadline` | 一个monotonic absolute deadline覆盖launch、I/O、termination、reap、cleanup与receipt；任一内部阶段不能重置或延长它 | 使用wall clock、阶段relative timers可累计越过总界限，或cleanup/receipt无同一deadline |
| `terminal_state_domain` | 穷尽且互斥地区分pre-launch failure、running、normal exit code、signal termination、deadline/cancel、controller fault与indeterminate/no durable terminal observation | 把unknown映射为success/ordinary exit，或存在无法表示的launch/terminal failure |
| `separate_raw_streams` | stdout/stderr以独立有序raw-byte streams捕获；在receipt前不merge、不text-decode、不newline normalize、不静默截断 | 只提供合并流、文本对象、post-decode内容或未标记截断 |
| `pre_growth_byte_cap` | 每个stream及aggregate cap在写入buffer/file之前检查；下一段会超限时不增长并产生确定terminal classification | 先无界增长再截断、只做post-hoc size check，或cap命中没有确定结果 |
| `cleanup_absence` | terminal publication前，在同一deadline内证明owned target/process group/job及controller-owned临时资源均不存在或完成受治理handoff | 只观察leader exit、允许descendant/resource遗留，或在absence未知时发布success |
| `durable_raw_receipt` | exact raw streams、terminal classification、deadline/cleanup状态与candidate identity在success publication前原子或可证明顺序地durable commit；重读可验证 | 只保存在易失内存、success先于durable commit，或receipt不含exact raw/terminal/cleanup binding |
| `upgrade_exit_boundary` | version/source/license被锁定；平台只消费归一化adapter boundary；升级、rollback、disable/uninstall和private-state migration/abandonment路径明确 | framework-private object进入公共契约，版本/来源未锁定，或没有可执行退出/rollback边界 |

这些条件是本次TF00 assessment rubric，不是平台Contract。后继实现仍只能消费accepted Blueprint与未来Contract授权的语义。

## Candidate classification reducer

每个candidate必须有identity state、四bindings、八capabilities和classification。唯一顺序：

1. profile预先标记的历史rejected comparator→`excluded`；
2. candidate bytes/object在冻结universe中不存在→`unavailable`；
3. 任一binding/capability=`contradicts`→`disqualified`；
4. identity来源、版本或license basis任一unknown→`unknown`；
5. 任一binding/capability=`unknown`→`unknown`；
6. identity全部known且十二项全supports→`qualified`。

contradicts优先于unknown，避免已证明硬缺口被证据不足覆盖。`unavailable|excluded|disqualified`组成negative set。

## Overall decision reducer

- qualified set非空→`bounded-universe-qualified-set-nonempty`，保留全部qualified IDs；多个qualified不是错误。
- qualified为空且unknown set非空→`bounded-universe-inconclusive`。
- qualified与unknown均为空→`bounded-universe-no-qualified`。

任何decision只覆盖后继计划明确冻结并完整盘点的candidate universe，不外推全局可行性，也不选唯一产品。

## Q0-Q1 workflow and publication

五个current readers固定为：

1. 本计划；
2. `plans/TF00_F4_CONTROLLER_ROUTE_DISPOSITION_CORRECTION_R2.md`；
3. `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`；
4. `plans/README.md`；
5. `STATUS.md`。

Q0由唯一writer写这五个路径，锁定exact candidate snapshot；不修改Blueprint、Contract或technical asset。Q1由两名未参与Q0写入的reviewer只读审同一snapshot。reviewer必须核对12项语义、source slice derivation、metadata absence、digest domain、evaluator/candidate隔离、reducers和authority boundary。

Q1后唯一publisher只在上述五路径记录结果：

- 两份均`0/0/0`：status=`accepted`；tuple=`CurrentF4ControllerQualificationProfile={f4-controller-qualification-profile, accepted, profile_review_passed, five-path-static-ProjectControl}; token=f4-controller-qualification-profile-review-passed-v1`；detail=`ProfileInput=owner-explicit-authority-correction; ProfileCandidateState=accepted; ProfileReviewState=passed; ProfileReviewCounts={slot1=0/0/0,slot2=0/0/0}; ProfileReviewSnapshotSHA256=<snapshot>; InventoryState=awaiting-separate-plan; TerminalDecision=not-issued; BlueprintChange=none; ContractChange=none; CandidateExecutionAuthorization=not-granted; NoAutomaticSuccessor=true`。
- 任一finding：status=`blocked`；tuple phase/token=`profile_review_failed`/`profile-review-failed-v1`；detail字段顺序固定为`ProfileInput; ProfileCandidateState=rejected; ProfileReviewState=failed; ProfileReviewCounts={slot1=<b/m/n>,slot2=<b/m/n>}; ProfileReviewEffectiveCounts=<b/m/n>; ProfileReviewSnapshotSHA256=<snapshot>; InventoryState=not-authorized; TerminalDecision=not-issued; BlueprintChange=none; ContractChange=none; CandidateExecutionAuthorization=not-granted; NoAutomaticSuccessor=true`。

publisher在本计划追加两份原始counts、去重counts和finding列表；不得修改profile正文。`<snapshot>`与counts只由受审bytes与review结果机械代入。

## Validation

Q0至少验证：

- exact five-path allowlist、HEAD与三棵树、`git diff --check`、UTF-8/LF/无trailing whitespace；
- 五reader current tuple/detail各恰一次，R2与r24输入绑定未漂移；
- 4+8字段恰好十二项，每项supports/contradicts/unknown可机械归约；
- SourceSlice exact byte-range、metadata present/absent/unknown、EvidenceRef和record digest domain闭合；
- `shasum`明确禁止，OpenSSL observer不进入candidate universe；
- no Blueprint/Contract/Gate/EvidenceBundle/maturity claim。

Q1任一finding、snapshot或输入漂移、writer/reviewer冲突都终止；不进入inventory。

## Non-goals

- 不修改`spec/blueprint/`、`spec/contract/`、Application或`modules/`。
- 不创建r25、ADR、AcceptanceRecord、trusted tuple、Contract schema或平台Evidence。
- 不执行inventory、candidate、controller、target、preflight、cleanup、source/network/browser/CUA。
- 不清理quarantine，不创建attempt-2，不stage、Commit、push、PR、部署或发布。

## Rollback、偏差与剩余风险

本profile未被后继assessment消费前可连同五reader handoff回退；被消费后只能由显式新切片替换，不原位改写已审语义。即使Q1通过，F4仍没有qualified controller，inventory仍需独立计划和独立结果审查。静态证据可能使成熟candidate保持unknown；这是保守结果，不得降低判定标准或转写为全局不可行。

## Q1 independent review result

两名独立reviewer审查同一五文件snapshot
`sha256:f948e57c5edf7bdc977da9879b48a8dd14f0157d9b8abda0fada524b0d930d33`，开始与结束均无drift。slot1为
`1 blocker / 2 major / 0 minor`，slot2为`1 blocker / 1 major / 0 minor`；有效去重为
`1 blocker / 3 major / 0 minor`。

唯一blocker是candidate availability为`unknown`时reducer无classification：metadata明确允许unknown，但reducer只处理absent，并可能让其余identity known且十二项supports的candidate无结果或被误解为qualified。

三个major为：

1. 只给`/usr/bin/openssl`与`/usr/bin/stat`绝对路径及连续性tuple；`rg`、`awk`、`sort`、`wc`、`od`、`readlink`仍经PATH解析且未绑定identity，可能改变evidence或重新引入interpreter/candidate overlap。
2. “canonical compact JSON”没有冻结escaping、非ASCII、control character与唯一canonicalization revision，同一值可产生不同bytes与digest。
3. `content_digest`没有明确固定为带`sha256:`前缀的64位lowercase SHA-256；metadata的source/content digest因此不能机械复算。

reviewers共同确认TF00/Blueprint/Contract边界、4+8基本判定、SourceSlice range和UTF-8/base64、metadata absence复核、EvidenceRef、OpenSSL替代`shasum`、overall三终态与Q1 publication结构已有实质闭合。

Q1期间没有修改Blueprint/Contract，没有开始inventory，也没有运行candidate、controller、preflight、source/network或cleanup。本candidate immutable rejected，终止为`blocked-no-automatic-successor`；不原位修正，不自动派生后继。

## Owner-authorized profile-correction handoff

owner随后明确授权解决Q1有效`1/3/0`。因此独立索引
[controller qualification profile correction](TF00_F4_CONTROLLER_QUALIFICATION_PROFILE_CORRECTION.md)；该计划不修改或恢复本候选。

`CurrentF4ControllerQualificationProfileCorrection={f4-controller-qualification-profile-correction, blocked, profile_review_failed, five-path-static-ProjectControl}; token=f4-controller-qualification-profile-correction-review-failed-v1`

`ProfileCorrectionInput=owner-explicit-q1-resolution; ProfileCandidateState=rejected; ProfileReviewState=failed; ProfileReviewCounts={slot1=1/1/0,slot2=0/0/0}; ProfileReviewEffectiveCounts=1/1/0; ProfileReviewSnapshotSHA256=sha256:8159d809a52d58fa4b4213fddcf8765fd8815265f4d28dd29ca152d930d6ed64; InventoryState=not-authorized; TerminalDecision=not-issued; BlueprintChange=none; ContractChange=none; CandidateExecutionAuthorization=not-granted; NoAutomaticSuccessor=true`

C1双审分别为`1/1/0`与`0/0/0`，有效`1/1/0`；candidate immutable rejected，inventory保持未授权且不自动派生后继。
