# TF00 F4 controller qualification profile evaluator trust-boundary correction

## 状态与授权

`blocked`

`CurrentF4ControllerQualificationProfileCorrectionR4={f4-controller-qualification-profile-correction-r4, blocked, profile_review_failed, five-path-static-ProjectControl}; token=f4-controller-qualification-profile-correction-r4-profile-review-failed-v1`

`ProfileCorrectionInput=owner-explicit-r3-resolution; ProfileCandidateState=rejected; ProfileReviewState=failed; ProfileReviewCounts={slot1=0/1/0,slot2=0/2/0}; ProfileReviewEffectiveCounts=0/2/0; ProfileReviewSnapshotSHA256=sha256:791750bb296dc17f3e7db6fc7077c7a863c94e4ea479a5948cbee2902fc17097; InventoryState=not-authorized; TerminalDecision=not-issued; BlueprintChange=none; ContractChange=none; CandidateExecutionAuthorization=not-granted; NoAutomaticSuccessor=true`

owner在前一correction R3按`NoAutomaticSuccessor=true`终止后明确授权解决R1有效`2/1/0`。本文件是完整、自包含的新profile candidate，不修改或恢复已拒绝正文；当前只写candidate并锁定R0 snapshot，R1独立审查前不授权inventory。

## Authority boundary and inputs

- 根`AGENTS.md`与`spec/blueprint/AGENTS.md`共同要求Blueprint只定义架构与权威边界，不定义机器Evidence、Application实现或技术验证工具。
- current selected accepted Blueprint仍是`veronica-blueprint-kernel-v1-revision-0024`，declared Blueprint Digest=`sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`。本profile不修改、替换或扩展r24。
- [rejected profile correction R3](TF00_F4_CONTROLLER_QUALIFICATION_PROFILE_CORRECTION_R3.md)在R0 handoff写入前的完整文件SHA-256=`sha256:5dcad65eb5db59c7450a2c22b752fbe3d2cb3575a1675e9209e13877f758e328`；只消费R1有效`2/1/0`、已确认闭合项与owner修正授权。reviewer从当前文件删除首个空行加`## Owner-authorized profile-correction-r4 handoff`标题及其后全部bytes、保留前缀最后一个LF，即可重建并复算该输入。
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

任何本地静态评估都必须从一个不能由被评估对象递归证明的信任根开始。本profile明确把当前Codex command surface、当前host kernel/filesystem以及两个绝对路径observer `/usr/bin/stat`、`/usr/bin/openssl`作为`f4-controller-evaluator-trust-v1`的有限本地信任假设。该假设只授权读取repository/local metadata、计算SHA-256和whole-source base64；observer不进入candidate universe，其输出不能证明自身可信，也不能作为任何candidate满足controller capability的证据。

本地threat boundary固定为`trusted-host-single-writer-non-adversarial`。其前提是两个observer path在整个assessment内始终解析到预期native system binary，且没有进程替换或原位修改这些bytes；这是显式输入假设，不由magic、tuple或observer输出推导。检查覆盖symlink、文件消失、权限变化、输出不完整以及开始/结束identity或digest不一致，但检测只用于宣告本次假设失效并废弃全部结果，不提升为防篡改保证。根`AGENTS.md`的repository single-writer约束必须保持；除此以外，本假设独立要求没有external writer修改observer或被捕获source。

本profile不声称抵抗能够并发修改host system binaries、kernel、filesystem或Codex command surface的恶意root，也不声称检测replace-use-restore或同inode modify-restore。Bash `ENOEXEC` fallback没有可由本profile证明的安全禁止机制；其不可达性完全来自“observer始终为预期native binary且bytes稳定”的前提，而不是shell控制。若任务要求抵抗这些排除的攻击、观察到任何drift/`ENOEXEC`，或无法接受该信任假设，则结果必须为`evaluator-trust-unavailable`并停止；只能由另一个已审切片配置外部attested evaluator，不能在本计划内自制native helper或继续递归自证。

后继inventory只能使用当前Codex command surface、当前shell built-ins（`case,for,if,printf,read,test`、arithmetic、parameter expansion与redirection）以及绝对路径`/usr/bin/stat`、`/usr/bin/openssl`。SHA-256只允许`/usr/bin/openssl dgst -sha256`；whole-source base64只允许`/usr/bin/openssl base64 -A`。禁止PATH lookup、`shasum`、`/dev/fd` executable alias、任何其他utility，以及运行、导入或请求`--help`/`--version`于candidate。不得把shell fallback当成合法路线；若出现或怀疑`ENOEXEC`，本次assessment整体无效。需要增加observer或扩大threat model时必须先建立并审查distinct successor。

在首次observer调用前，inventory必须用shell builtin从两个absolute path各读取exact前四bytes，拒绝`#!`、读取失败和非允许Mach-O magic；随后在该显式信任假设下以absolute path调用observer。此magic检查只防止明显interpreter路径，不证明observer可信，也不关闭恶意host TOCTOU；后两者由declared trust boundary承担，禁止把检查提升为安全证明。

inventory开始与结束各记录observer tuple：`path,device,inode,uid,mode,byte_count,object_type,executable,macho_magic,mtime_epoch,ctime_epoch,sha256`。路径必须regular、non-symlink、executable；任一字段变化、读取/解析失败或结果不唯一都abort。SHA由evaluator-trusted OpenSSL产生，仅用于检测声明threat boundary内的意外漂移，不能作为OpenSSL自证。assessment必须持久化一个`EvaluatorTrustRecord`，required-only字段顺序为`trust_revision,trust_scope,trust_basis,threat_boundary,excluded_adversary,observer_paths,start_tuples,end_tuples,drift_state,limitation`：revision=`f4-controller-evaluator-trust-v1`；scope=`current-local-assessment-only`；basis=`declared-projectcontrol-assumption`；threat_boundary=`trusted-host-single-writer-non-adversarial`；excluded_adversary=`concurrent-host-or-root-tamper`；observer_paths固定按ASCII为上述两项；drift_state=`stable|aborted`；limitation=`not-host-attestation`。该record使用本profile的JSON canonicalization与digest规则。

## Static evidence model

每项supports或contradicts必须引用至少一个持久`SourceSlice`；unknown在没有相关静态证据时可使用空引用，有不完整、冲突或受限证据时必须引用可得slice。为避免引入第三个byte-range extractor，file/record SourceSlice必须持久化完整source，不允许部分range。

`SourceSlice` required-only fields依次为：

`slice_revision,slice_id,source_kind,source_locator,source_digest,byte_start,byte_end_exclusive,content_encoding,content,content_digest`

固定规则：

- `slice_revision=f4-controller-source-slice-v1`；slice_id在一次assessment内唯一。
- `source_kind=repository-file|local-file|projectcontrol-record|local-metadata`。
- file/record kinds的source_locator是repository-relative或absolute path；source_digest和content_digest必须相同，均为完整source bytes的`sha256:<64 lowercase hex>`。
- file/record slice固定`byte_start=0`、`byte_end_exclusive=source byte_count`、`content_encoding=base64`；content是evaluator-trusted `/usr/bin/openssl base64 -A`对完整source bytes产生的RFC 4648 canonical base64 text。解码后必须逐byte等于完整source，不得改写、摘要、截断或补字。
- `local-metadata`的source_locator是被观察path；byte_start=0；content_encoding=`utf-8`；content是下述`f4-controller-json-c14n-v1` JSON加LF；byte_end_exclusive等于content UTF-8 byte count；source_digest与content_digest相同，均为完整content bytes的`sha256:<64 lowercase hex>`。

canonical metadata JSON required-only keys依次为：

`metadata_revision,locator,observation,device,inode,uid,mode,byte_count,object_type,executable,error`

revision=`f4-controller-local-metadata-v1`；observation=`present|absent|unknown`；present时device/inode/uid/byte_count为非负integer、mode为四位octal、object_type=`regular|directory|symlink|other`、executable=`yes|no`、error=null；absent时五个identity字段均null、object_type=`none`、executable=`not-applicable`、error=null；unknown时identity均null、object_type=`unknown`、executable=`unknown`、error为`permission-denied|stat-failed|output-incomplete`。

后继candidate/result review复核每个SourceSlice：file/record重新读取完整source，复算digest与whole-source base64；metadata对同locator执行相同no-follow observation并复算canonical JSON。absence不要求locator存在；它要求复算结果仍为同一absent payload。任何referent漂移、消失（对present source）、新出现（对absent source）、不可读或digest不匹配都停止受影响assessment。

所有source_digest、content_digest、slice_digest和后继record digest都固定使用SHA-256，格式恰为`sha256:<64 lowercase hex>`。record digest覆盖`f4-controller-json-c14n-v1` JSON UTF-8 bytes加一个末尾LF。所有EvidenceRef required-only fields为`slice_id,slice_digest`，按slice_id ASCII排序且精确引用同bundle持久SourceSlice；DiscoverySlot也必须持有至少一项EvidenceRef，不能只让CandidateRecord引用证据。

### JSON canonicalization

`f4-controller-json-c14n-v1`只允许schema声明顺序的required-only object keys，不允许额外空白。array顺序由对应schema固定。`null/true/false`只用lowercase；integer为base-10、无sign、无leading zero（零只写`0`）；不允许float。string输入必须是Unicode scalar sequence、不得含lone surrogate，也不做Unicode normalization。输出以双引号包围：quotation mark与reverse solidus分别写作`\"`与`\\`；U+0008/U+0009/U+000A/U+000C/U+000D分别写作`\b,\t,\n,\f,\r`；其他U+0000..U+001F写作lowercase `\u00xx`；solidus不escape；其余scalar直接输出其最短UTF-8 bytes，禁止`\uXXXX`或surrogate-pair替代。JSON document无BOM、使用UTF-8，record恰加一个末尾LF。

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

每个candidate必须有identity required-only states `availability_state,origin_state,version_state,license_basis_state`、四bindings、八capabilities和classification。availability=`present|absent|unknown`，其余三项=`known|unknown`。唯一顺序：

1. profile预先标记的历史rejected comparator→`excluded`；
2. candidate bytes/object在冻结universe中不存在→`unavailable`；
3. 任一binding/capability=`contradicts`→`disqualified`；
4. availability=`unknown`→`unknown`；
5. origin、version或license basis任一unknown→`unknown`；
6. 任一binding/capability=`unknown`→`unknown`；
7. availability=`present`、其余identity全known且十二项全supports→`qualified`。

contradicts优先于unknown，避免已证明硬缺口被证据不足覆盖。`unavailable|excluded|disqualified`组成negative set。

## Overall decision reducer

- qualified set非空→`bounded-universe-qualified-set-nonempty`，保留全部qualified IDs；多个qualified不是错误。
- qualified为空且unknown set非空→`bounded-universe-inconclusive`。
- qualified与unknown均为空→`bounded-universe-no-qualified`。

任何decision只覆盖后继计划明确冻结并完整盘点的candidate universe，并以`EvaluatorTrustRecord.drift_state=stable`为前提；必须同时发布该record的digest与`trust_scope=current-local-assessment-only`。它不外推全局可行性、不选唯一产品，也不构成host attestation、安全结论或平台Evidence。

## R0-R1 workflow and publication

五个current readers固定为：

1. 本计划；
2. `plans/TF00_F4_CONTROLLER_QUALIFICATION_PROFILE_CORRECTION_R3.md`；
3. `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`；
4. `plans/README.md`；
5. `STATUS.md`。

R0由唯一writer写这五个路径，锁定exact candidate snapshot；不修改Blueprint、Contract或technical asset。R1由两名未参与R0写入的reviewer只读审同一snapshot。reviewer必须核对R3 R1的`2/1/0`、明确且有限的evaluator trust root、非对抗性threat boundary、conditional result publication，以及其余已确认闭合语义没有回归。

R1后唯一publisher只在上述五路径记录结果：

- 两份均`0/0/0`：status=`ready`；tuple=`CurrentF4ControllerQualificationProfileCorrectionR4={f4-controller-qualification-profile-correction-r4, ready, profile_review_passed, five-path-static-ProjectControl}; token=f4-controller-qualification-profile-correction-r4-review-passed-v1`；detail=`ProfileCorrectionInput=owner-explicit-r3-resolution; ProfileCandidateState=reviewed; ProfileReviewState=passed; ProfileReviewCounts={slot1=0/0/0,slot2=0/0/0}; ProfileReviewSnapshotSHA256=<snapshot>; InventoryState=awaiting-separate-plan; TerminalDecision=not-issued; BlueprintChange=none; ContractChange=none; CandidateExecutionAuthorization=not-granted; NoAutomaticSuccessor=true`。该状态只表示未提交的rubric已reviewed且后继计划输入完整，不是accepted交付、Commit或平台成熟度。
- 任一finding：status=`blocked`；tuple phase/token=`profile_review_failed`/`profile-review-failed-v1`；detail字段顺序固定为`ProfileCorrectionInput=owner-explicit-r3-resolution; ProfileCandidateState=rejected; ProfileReviewState=failed; ProfileReviewCounts={slot1=<b/m/n>,slot2=<b/m/n>}; ProfileReviewEffectiveCounts=<b/m/n>; ProfileReviewSnapshotSHA256=<snapshot>; InventoryState=not-authorized; TerminalDecision=not-issued; BlueprintChange=none; ContractChange=none; CandidateExecutionAuthorization=not-granted; NoAutomaticSuccessor=true`。

publisher在本计划追加两份原始counts、去重counts和finding列表；不得修改profile正文。`<snapshot>`与counts只由受审bytes与review结果机械代入。

## Validation

R0至少验证：

- exact five-path allowlist、HEAD与三棵树、`git diff --check`、UTF-8/LF/无trailing whitespace；
- 五reader current tuple/detail各恰一次，rejected correction与r24输入绑定未漂移；
- 4+8字段恰好十二项，每项supports/contradicts/unknown可机械归约；
- SourceSlice whole-source capture、metadata present/absent/unknown、JSON c14n、EvidenceRef和全部digest domain闭合；
- evaluator trust assumption、非对抗性threat boundary与failure route均显式；observer只用绝对路径，`shasum`和candidate execution明确禁止；OpenSSL/stat不进入candidate universe；
- no Blueprint/Contract/Gate/EvidenceBundle/maturity claim。

R1任一finding、snapshot或输入漂移、writer/reviewer冲突都终止；不进入inventory。

## Non-goals

- 不修改`spec/blueprint/`、`spec/contract/`、Application或`modules/`。
- 不创建r25、ADR、AcceptanceRecord、trusted tuple、Contract schema或平台Evidence。
- 不执行inventory、candidate、controller、target、preflight、cleanup、source/network/browser/CUA。
- 不清理quarantine，不创建attempt-2，不stage、Commit、push、PR、部署或发布。

## Rollback、偏差与剩余风险

本profile未被后继assessment消费前可连同五reader handoff回退；被消费后只能由显式新切片替换，不原位改写已审语义。即使R1通过，F4仍没有qualified controller，inventory仍需独立计划和独立结果审查。静态证据可能使成熟candidate保持unknown；这是保守结果，不得降低判定标准或转写为全局不可行。

## R1 independent review result

两名独立reviewer均核对baseline HEAD、五文件byte count/SHA-256、R3可重建输入、standard-workflow输入、五reader状态与`git diff --check`；开始和结束的受审snapshot均为`sha256:791750bb296dc17f3e7db6fc7077c7a863c94e4ea479a5948cbee2902fc17097`，没有drift。

原始counts为：

- slot1：`0 blocker / 1 major / 0 minor`；
- slot2：`0 blocker / 2 major / 0 minor`。

有效去重结论为`0 blocker / 2 major / 0 minor`：

- major `R4-R1-M01-EVALUATOR-TRUST-RECORD-NOT-TOTAL`：`ObserverTuple`没有required-only嵌套schema、字段JSON类型/格式和值域，`start_tuples/end_tuples`没有冻结容器、cardinality和排序；首次观察前失败、partial start、结束observer已失信等abort也没有缺失tuple表示与digest可用性规则。因此`EvaluatorTrustRecord`不能对`stable|aborted`全部路径产生唯一canonical bytes与可复算digest，`evaluator-trust-unavailable`也没有完整机械publication路径。
- major `R4-R1-M02-MACHO-ALLOWLIST-UNDEFINED`：profile要求拒绝非允许Mach-O magic，但没有列出允许四字节集合、bytes到canonical `macho_magic`的映射、locale及exact-byte比较规则。后继inventory必须临场决定是否执行observer，无法机械证明明显interpreter/ENOEXEC路径被拒绝。

两名reviewer均确认有限local trust root与非对抗性threat boundary本身可以成立；R3的`2/1/0`已在语义层面正确处理，结果范围也保持`current-local-assessment-only`。authority boundary、4+8/reducer、publication与五reader状态没有其他finding。

本candidate immutable rejected，终止为`blocked-no-automatic-successor`；不进入inventory，不原位修正，不自动派生后继。R1期间没有修改Blueprint/Contract，没有运行inventory、candidate、controller、preflight、source/network或cleanup。

## Owner-authorized profile-correction-r5 handoff

owner随后明确授权解决R1有效`0/2/0`。因此独立索引
[profile trust-record and magic correction](TF00_F4_CONTROLLER_QUALIFICATION_PROFILE_CORRECTION_R5.md)；该计划不修改或恢复本候选。

`CurrentF4ControllerQualificationProfileCorrectionR5={f4-controller-qualification-profile-correction-r5, blocked, profile_review_failed, five-path-static-ProjectControl}; token=f4-controller-qualification-profile-correction-r5-profile-review-failed-v1`

`ProfileCorrectionInput=owner-explicit-r4-resolution; ProfileCandidateState=rejected; ProfileReviewState=failed; ProfileReviewCounts={slot1=0/1/0,slot2=0/1/0}; ProfileReviewEffectiveCounts=0/1/0; ProfileReviewSnapshotSHA256=sha256:b264692406970c75280dd8fbff5741812dac5428028cdffb8fc13a1126177f28; InventoryState=not-authorized; TerminalDecision=not-issued; BlueprintChange=none; ContractChange=none; CandidateExecutionAuthorization=not-granted; NoAutomaticSuccessor=true`

R1双审均为`0/1/0`，有效`0/1/0`；end observation之后的digest计算、digest写入及publication写入失败没有total终态。candidate immutable rejected，不进入inventory且不自动派生后继。
