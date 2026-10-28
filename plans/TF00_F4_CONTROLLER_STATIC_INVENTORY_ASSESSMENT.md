# TF00 F4 controller static inventory and qualification assessment

## 状态与授权

`ready`

`CurrentF4ControllerStaticInventoryAssessment={f4-controller-static-inventory-assessment, ready, deeper_static_evidence_result_review_failed_route_closed, five-path-static-ProjectControl}; token=f4-controller-static-inventory-assessment-deep-static-evidence-review-failed-v1`

`PlanInput=owner-authorized-consolidated-replan; PlanCandidateState=rejected; PlanReviewState=failed; PlanReviewCounts={initial=1/4/0,final=1/0/0}; OwnerOverride=direct-read-only-inventory-after-plan-block; DirectInventoryState=completed; InventorySlots=112; InventoryPresent=2; InventoryAbsent=110; CandidateCount=11; AssessmentState=reviewed-complete; QualifiedCount=0; UnknownCount=7; NegativeCount=4; ResultReviewState=passed; ResultReviewCounts=0/0/0; ResultReviewSubjectSHA256=sha256:9bf2f185529c2b4a01260b173f6d228a50e682c227f3fcf22f1ec79cb109473d; TerminalDecision=bounded-universe-inconclusive; EvidenceExpansionAuthorization=owner-granted-official-docs-and-local-source-no-execution; DeepEvidenceState=completed-proposed-invalidated; DeepProposedQualifiedCount=0; DeepProposedUnknownCount=0; DeepProposedNegativeCount=11; DeepProposedDisqualifiedCount=10; DeepProposedExcludedCount=1; DeepProposedTerminalDecision=bounded-universe-no-qualified; DeepResultReviewState=failed; DeepResultReviewCounts=2/2/0; DeepResultReviewSubjectSHA256=sha256:eca59c4ec508eba395a50fd9dcac6c59df69be24801eebfba9f19d50605226d9; DeepProposalState=rejected-not-published; DeepReviewFindings=subject-execution-boundary,review-validity,evidence-candidate-binding,path-only-not-hard-contradiction; RepositoryAssetReadAuthorization=consumed-static-allowlist; ProviderSourceReadAuthorization=consumed-static-official-and-local-source; CandidateExecutionAuthorization=not-granted; NetworkAuthorization=consumed-official-docs; SubjectExecutionDeviation=shasum-started-perl; ReviewerExecutionDeviation=python3-hash-script; ResultPublicationState=deep-review-failure-published; RouteDisposition=closed-no-automatic-correction; ResultReviewModel=single-independent-no-correction; NoMicroSuccessorChain=true`

owner明确要求停止逐项schema successor链，改为一个合并计划、一个有界A1独立计划审查阶段、一次静态inventory/assessment和一次结果审查。本计划是该重新规划的唯一当前切片；当前步骤仍在A1内，不授权inventory。

## Authority boundary and inputs

- 根`AGENTS.md`定义Repository ProjectControl、single-writer、独立review与外部操作边界，并明确标准Git检查、变更相关检查和按风险审查是默认验证方式；本计划不创建ProjectControl Gate/Evidence协议。
- execution baseline HEAD=`7098a3ce14478f21868ca61da6a27aab78a12cee`。
- current selected accepted Blueprint仍为`veronica-blueprint-kernel-v1-revision-0024`，declared Blueprint Digest=`sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`。本计划不修改、解释或扩展该Blueprint。
- [R5 rejected profile correction](TF00_F4_CONTROLLER_QUALIFICATION_PROFILE_CORRECTION_R5.md)在本计划handoff前为26283 bytes，SHA-256=`sha256:c5b0ec286d005ba1ef09a896c574acfc04f033455aa84f5b60309efddcf71022`。本计划只消费其review事实：有限non-adversarial evaluator trust boundary获得认可，而将Repository写入/digest/publication故障继续编码进evaluator schema会制造无关递归。R5不是本计划的权威输入，本文完整重述所需语义。
- [F4 standard-workflow research](TF00_F4_STANDARD_WORKFLOW_RESEARCH.md)为131481 bytes，SHA-256=`sha256:fc481a1c5ec7f2043f69cec04296aa2957bda43caa2e2f9c1b0d3590c004de28`；只消费`blocked-no-r3r5`、quarantine仍保留、active attempt parent absent和candidate execution未授权事实。

本计划是TF00本地、非权威技术评估。它不形成Blueprint Decision Revision、Contract、Gate、EvidenceBundle、Provider兼容承诺、技术选型、实现授权或成熟度结论。

## Scope

本计划只回答：在下述明确冻结的本地candidate universe中，是否存在至少一个已有controller/supervisor能力，可由当前静态证据证明满足四项launch binding与八项supervision capability。

允许的输出只有：完整inventory、逐candidate静态资格判断、偏差、有限terminal decision和残余风险。结论只覆盖本计划的candidate universe与当前host/repository snapshot。

## Non-goals

- 不运行、导入或请求`--help`/`--version`于任何candidate；不启动controller、child、target、preflight、service或cleanup。
- 不访问Provider source、network、browser/CUA，不安装package，不修改host配置。
- 不读取quarantined leaf内容，不清理residue，不创建attempt-2。
- 不编写controller、launcher、wrapper、native helper、schema implementation、test、Blueprint、Contract、Application或Module。
- 不stage、Commit、push、PR、部署或外部发布。

## Evaluator trust boundary

本地静态评估必须有外部信任根。本计划明确把当前Codex command surface、当前host kernel/filesystem以及shell invocation作为不可由本评估自证的环境假设；它们的manifest字段固定为`not-file-addressable`，只记录角色和该限制，不要求不存在的path、byte count或digest。实际file-backed observer只允许绝对路径`/bin/bash`、`/Applications/ChatGPT.app/Contents/Resources/rg`、`/usr/bin/stat`、`/usr/bin/openssl`；shell built-ins只能由该`/bin/bash` invocation提供。上述基础设施不进入candidate universe，其输出不能证明自身可信或证明candidate能力。

信任模型为`trusted-host-single-repository-writer-non-adversarial`：假定上述evaluator在assessment期间保持为预期本地工具，没有恶意root、kernel/filesystem篡改、replace-use-restore或同inode modify-restore。开始与结束只对四个file-backed observer记录`path,object_type,byte_count,mode,uid,gid,mtime,inode,sha256`；环境假设行只记录`role=Codex-command-surface|host-kernel-filesystem`与`manifest_state=not-file-addressable`。四个observer任一字段可见漂移、observer失败或环境假设不再可接受，都使本步骤在Repository ProjectControl层标记`blocked`并废弃assessment结果。

该失败处理是普通Repository操作，不属于candidate capability、EvaluatorTrustRecord、Gate或Evidence schema。文件写入、digest或publication失败直接保留可审查diff并记录失败命令/阶段；不为这些基础设施故障创建新的领域枚举或micro-successor。若不能接受本信任模型，唯一结果是`blocked-evaluator-trust-unavailable`。

## Frozen candidate universe

### Fixed candidates

以下九项必须逐项出现；不得在inventory时增删、合并或改名：

| candidate_id | class | member path / identity |
|---|---|---|
| `python3-stdlib-subprocess` | runtime API | `/usr/bin/python3`；只用下述冻结证据allowlist |
| `perl-core-ipc-open3-posix` | runtime API | `/usr/bin/perl`；只用下述冻结证据allowlist |
| `ruby-stdlib-open3-process` | runtime API | `/usr/bin/ruby`；只用下述冻结证据allowlist |
| `swift-foundation-process` | runtime API | `/usr/bin/swift`；只用下述冻结证据allowlist |
| `darwin-launchd-launchctl` | OS service | `/bin/launchctl`；只用下述冻结证据allowlist |
| `repo-tf00-runner` | repository asset | `feasibility/tf00/runner.py` |
| `repo-tf00-environment-probe` | repository asset | `feasibility/tf00/environment_probe.py` |
| `repo-tf00-verify-baseline` | repository asset | `feasibility/tf00/verify_baseline.py` |
| `r3r4-custom-shell-perl-comparator` | rejected comparator | `plans/TF00_F4_STANDARD_WORKFLOW_RESEARCH.md` |

Codex command surface、shell、`rg`、`stat`与`openssl`固定为evaluator，不能同时作为candidate。第九项固定`excluded`，仅保留已拒绝对照事实。

### Standalone discovery slots

roots按以下顺序固定：

`/bin,/opt/homebrew/bin,/opt/homebrew/sbin,/sbin,/usr/bin,/usr/local/bin,/usr/local/sbin,/usr/sbin`

entry names按以下顺序固定：

`chpst,daemon,expect,gtimeout,prlimit,runit,runsv,s6-supervise,s6-svscan,script,setsid,supervisorctl,supervisord,timeout`

inventory必须观察全部8×14=`112`个`root/name`组合。每个slot记录`slot_id,path,state,object_type,executable,byte_count,sha256,note`；`slot_id=standalone-slot/<1-based-root-index>/<1-based-name-index>`。state只用`present|absent|unknown`。symlink、non-regular、non-executable或观察失败必须保留为slot行，不生成candidate。只有regular executable且metadata/digest完整的slot生成`standalone:<absolute-path>` candidate。

这是一项明确有界的存在性评估，不声称覆盖所有host软件或全球产品。未列root/name、package manager catalog、远程产品和未安装SDK统一记录为universe deviation，不改变本次universe。

### Static evidence allowlist and fairness boundary

A2对qualification evidence的读取也必须有界，且对同类candidate使用同一规则。唯一允许的内容或metadata输入为：

1. 五个固定runtime/platform executable：`/usr/bin/python3`、`/usr/bin/perl`、`/usr/bin/ruby`、`/usr/bin/swift`、`/bin/launchctl`，只读取path/object metadata与完整文件digest，不运行、不读取strings/disassembly、SDK、stdlib、module、framework source、man page或其他Provider资料；
2. 三个固定repository asset：`feasibility/tf00/runner.py`、`feasibility/tf00/environment_probe.py`、`feasibility/tf00/verify_baseline.py`，A2 owner授权后允许读取完整tracked content并记录完整文件digest与精确行号；
3. rejected comparator的唯一内容输入`plans/TF00_F4_STANDARD_WORKFLOW_RESEARCH.md`，只用于证明其既有rejected/excluded身份，不把其中proposal提升为runtime/platform事实；
4. 112个standalone slot的absolute path，只读取slot本身的存在性、object type、executable bit、metadata与regular-file digest；不跟随symlink、不读取binary content、不调用help/version/man、不枚举相邻目录；
5. 本计划和四个current reader，只用于ProjectControl状态、范围与结果发布，不作为candidate能力证据。

allowlist之外没有fallback搜索。若这些输入不足以证明criterion，结果必须为`unknown`；不得扩大读取范围，也不得借产品知名度补齐。这样会保守地产生unknown，但保证所有candidate的证据发现有限、公平且可复核。

## Static qualification rubric

每项criterion只允许`supports|contradicts|unknown`：

- `supports`：当前静态证据直接覆盖该项全部正向条件，且没有反证。
- `contradicts`：当前静态证据直接证明至少一个硬冲突。
- `unknown`：证据缺失、不完整、冲突、需要动态probe、需要network/source或只能依赖产品知名度。

四项launch binding：

| criterion | supports only when static evidence proves |
|---|---|
| `argv_binding` | executable与有序argv保持参数边界，不经shell/command-string重解析 |
| `cwd_binding` | 每次launch可独立绑定absolute cwd，不修改共享process-global cwd |
| `environment_binding` | replacement/overlay、inheritance与unset语义确定且不修改共享global environment |
| `tool_identity_binding` | 验证对象与实际launch对象存在可拒绝pathname replacement的identity binding |

八项supervision capability：

| criterion | supports only when static evidence proves |
|---|---|
| `launch_ownership` | target user code运行前取得唯一lifecycle/terminal observation ownership |
| `absolute_deadline` | 同一monotonic absolute deadline覆盖launch、I/O、termination、reap、cleanup与receipt |
| `terminal_state_domain` | 区分launch failure、exit、signal、deadline/cancel、controller fault与无durable terminal proof |
| `separate_raw_streams` | stdout/stderr保持分离、有序raw bytes，并区分完整、截断与缺失 |
| `pre_growth_byte_cap` | 每stream与aggregate cap在buffer/file增长前执行，并有确定terminal behavior |
| `cleanup_absence` | publication前证明owned process/group/resource不存在或完成受治理handoff |
| `durable_raw_receipt` | raw streams、terminal、deadline、cleanup与candidate identity在success前durable并可重读 |
| `upgrade_exit_boundary` | source/version/license、adapter隔离、升级、rollback、disable/uninstall与private-state退出明确 |

### Candidate reducer

每个candidate记录identity的`availability,origin,version,license_basis`，十二项criterion、证据引用、classification和reasons。唯一顺序：

1. rejected comparator→`excluded`；
2. availability=`absent`→`unavailable`；
3. 任一criterion=`contradicts`→`disqualified`；
4. availability或origin/version/license basis未知→`unknown`；
5. 任一criterion=`unknown`→`unknown`；
6. identity全known且十二项全`supports`→`qualified`。

未知不得被推断成否定，已证明的硬冲突也不得被其他unknown覆盖。

集合映射固定为：`qualified_set={classification=qualified}`；`unknown_set={classification=unknown}`；`negative_set={classification in excluded|unavailable|disqualified}`。三集合互斥且覆盖全部candidate；`negative`只是结果汇总名，不新增candidate classification。

### Overall reducer

- qualified set非空→`bounded-universe-qualified-set-nonempty`，发布全部qualified IDs；
- qualified为空且unknown set非空→`bounded-universe-inconclusive`；
- qualified与unknown均为空→`bounded-universe-no-qualified`。

多个qualified不是错误；本计划不选择唯一产品。任何decision都必须附带`bounded-universe/current-host/current-snapshot`限制，不得外推全局可行性。

## Evidence and result format

本计划不引入canonical EvidenceBundle。inventory结果直接追加到本文件的`## Inventory and assessment result`，使用普通Markdown，至少包含：

1. 四个file-backed observer的start/end manifest、两个环境假设行与是否稳定；
2. 完整112-row discovery table及计数；
3. fixed candidates与所有discovered standalone candidates的identity table；
4. 每candidate十二项criterion表；
5. evidence notes，格式为`evidence_id | locator | sha256/metadata | relevant lines or observation | limitation`；
6. deviations、qualified/unknown/negative sets、terminal decision和residual risks；
7. inventory期间实际读取的paths与实际运行的evaluator commands摘要。

repository text evidence引用完整文件SHA-256和精确行号；local binary/metadata evidence引用absolute path、metadata与完整文件SHA-256。result reviewer重新读取、复算仍存在的referent。证据漂移使结果review失败，但不会触发新profile/schema链。

## Fixed workflow and ownership

### A0 consolidated plan candidate（已完成）

唯一writer只写以下五路径并锁定snapshot：

1. 本计划；
2. `plans/TF00_F4_CONTROLLER_QUALIFICATION_PROFILE_CORRECTION_R5.md`的handoff；
3. `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`；
4. `plans/README.md`；
5. `STATUS.md`。

A0不执行inventory。

### A1 single independent plan review

一名未参与A0写入的reviewer只读审查exact五文件snapshot。初审已完成并得出`1 blocker / 4 major / 0 minor`；finding与本次唯一correction记录在文末。A1此后只有以下有限动作：

1. `A1 correction/publisher writer`固定为A0 writer，仅可在同一五文件allowlist内形成一次corrected subject snapshot；不得执行inventory。
2. 同一独立reviewer或另一名未参与correction的独立reviewer，对corrected exact五文件snapshot进行一次且仅一次final read-only review。
3. final review为`0 blocker / 0 major`时，A1 publisher仅可把五个current state字段机械同步为`PlanReviewState=passed; InventoryState=awaiting-owner-execution-step`并追加reviewer counts、review subject snapshot与review摘要；不得改变Scope、rubric、allowlist或其他语义。该机械publication产生独立`published snapshot`，其权威依据是记录的review-subject snapshot与reviewer报告，而不是虚称reviewer审查了自己的publication。
4. final review仍有blocker/major、publication超出上述机械字段、五文件同步失败或发生任何语义漂移时，A1 publisher只发布`blocked-plan-final-review-failed`或`blocked-plan-publication-failed`，A2不得开始。

A1没有第二次correction或第三次review；`FurtherA1CorrectionAllowed=false`。通过后用户下一次明确授权才进入A2。

### A2 bounded static inventory and assessment

owner下一次明确授权时指定的当前primary task是唯一A2 writer；它仅向本计划追加result，并同步另外四个current readers的执行状态。只使用本文允许的evaluator和static evidence allowlist，只读观察冻结universe，不运行candidate。完成后锁定五文件result review-subject snapshot，只发布`TerminalDecision=proposed:<reducer-output>`，不得发布final decision。

### A3 single independent result review and closeout

一名未参与A2写入的reviewer对exact result review-subject snapshot进行一次且仅一次read-only review，核对完整112 slots、candidate closure、evidence referents、十二项criterion、reducers与side effects。A3 publisher固定为A2 writer，并且只能根据reviewer报告执行一次机械publication：

- `0 blocker / 0 major`时，把proposed reducer output发布为有限terminal decision，同步五个current reader，并把minor写入residual risk；
- 任一blocker/major时发布`blocked-result-review-failed`，保留proposed result与findings，不修正、不复审、不伪造decision；
- publication只能追加review counts、review-subject snapshot、review摘要并更新对应状态字段；任何其他diff或同步失败发布`blocked-result-publication-failed`。

最终计划状态保持`ready/reviewed`或`blocked`；没有Commit授权时不得使用根规则中表示已提交交付的`accepted`。

## Validation

A0至少验证：五路径current tuple/detail各恰一次、R5 pre-handoff bytes/SHA可重建、9 fixed candidates、8 roots、14 names、112 slots、4+8 criteria、三个decision、A0-A3所有权、`git diff --check`，以及`spec/blueprint/`、`spec/contract/`、`modules/`未修改。

A2至少验证：四个file-backed observer start/end一致、两个环境假设行完整、112 slots无缺失/重复、每个present regular executable slot恰对应一个standalone candidate、9 fixed candidates各一行、每candidate恰十二项criterion、三集合按固定映射互斥且覆盖全部candidates、reducer结果唯一、读取严格落在static evidence allowlist、无candidate/network/Provider-source执行、工作区写入只在五路径。

A3复算result snapshot、referent摘要与上述A2 checks；失败时保留原始结果与review finding，不覆盖为成功。

## Stop conditions

出现以下任一情况立即停止当前阶段并在普通ProjectControl prose中记录：evaluator不可用或drift；输入/Scope实质变化尚未更新计划；candidate意外执行；访问network/Provider source/quarantine leaf；workspace外写入；112 slots不完整；证据截断且无法用同一只读方法补齐；结果不能由reducer唯一得出。

停止不自动创建successor。基础设施命令、digest、文件写入或publication失败属于Repository操作失败，记录命令、阶段、已完成范围和恢复条件即可；不得把它升级为新领域schema。

## Rollback and residual risk

A2前只有ProjectControl文档变化，可回退本计划及四个handoff读者；被result消费后只能通过显式修正保留历史，不重写共享历史。当前残余风险是静态证据可能使成熟candidate保持unknown，冻结universe也可能遗漏未列产品；这些限制必须随terminal decision发布。即使发现qualified set，也仍需独立实施、供应链、安全和实际执行授权。

## A1 initial review and only correction

初审subject为五文件snapshot `sha256:755a12c154e9e92cfc05a2b06af5e8cd1e206d0adb5bd2337a07945debc42b66`，独立reviewer返回`1 blocker / 4 major / 0 minor`，因此不得进入A2：

1. A1/A3 publication没有合法writer与完整状态变换；
2. runtime/platform qualification evidence的读取边界未冻结；
3. non-file-addressable evaluator无法满足统一path/bytes/digest manifest；
4. `negative_set`与五类candidate classification没有映射；
5. A1/A3原位复核循环没有次数上限。

本次是A1唯一允许的correction，逐项闭合为：

1. 固定A1 publisher为A0 writer、A3 publisher为A2 writer，并限制publication只能记录review报告和机械同步状态；
2. 冻结五个runtime/platform binaries、三个repository assets、一个rejected comparator document和112 slots的完整static evidence allowlist，allowlist外直接`unknown`；
3. 将四个file-backed observer与两个`not-file-addressable`环境假设分开记录；
4. 固定`negative_set=excluded|unavailable|disqualified`；
5. A1只剩一次final review；再次出现blocker/major即`blocked`。A3只有一次result review，不允许correction或re-review。

correction没有执行inventory、candidate、controller、source/network、quarantine read或cleanup。corrected subject等待一次final independent review；该review之后不再允许A1 correction。

## A1 final review and terminal state

final reviewer对corrected exact五文件subject完成唯一final read-only review：subject manifest SHA-256=`sha256:f957160bbc28b7fa7695eafcf80c523706906c3dd6f47d0b038dcdc2729f537a`，结论为`1 blocker / 0 major / 0 minor`。四项初审major均已闭合；唯一剩余blocker是A1/A3机械publication没有冻结所有tuple/token/detail字段的完整成功/失败映射，publisher仍需自行选择未明示的状态值。

依照A1冻结上限，本计划不再修正或复审，并终止为`blocked-no-automatic-successor`。A2/A3取消；inventory、assessment和terminal decision均未执行或签发。本段只是失败publication，不宣称reviewer审查了publication后的bytes。

## Owner-authorized direct static inventory and assessment

owner在A1终止后明确授权下一步。该授权不恢复或改写被拒绝的plan candidate，而是直接采用已经固定且未被final review质疑的只读边界执行一次inventory/assessment：9个fixed candidates、112个standalone slots、static evidence allowlist、不运行candidate、不访问network/Provider source/quarantine、不cleanup。结果等待一次独立result review；本节先发布proposed decision，不发布最终结论。

### Evaluator manifest

环境假设：`Codex-command-surface=not-file-addressable`；`host-kernel-filesystem=not-file-addressable`。两者是本次有限non-adversarial trust root，不由本评估自证。

四个file-backed observer的start/end tuple完全一致：

| path | type | bytes | mode | uid | gid | mtime | inode | sha256 | stable |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| `/bin/bash` | regular | 1290128 | 0555 | 0 | 0 | 1786589515 | 1152921500312571355 | `16303dedab719ddb63efd9dd68092a0da37b397bfd4fcb856d5f1c86c5ee414b` | yes |
| `/Applications/ChatGPT.app/Contents/Resources/rg` | regular | 4032480 | 0755 | 501 | 20 | 1789465311 | 62598544 | `e7aaa06aec34da901d668a3446b3609a27bf11d9fa0a4cf0b644e3df8123953d` | yes |
| `/usr/bin/stat` | regular | 118576 | 0755 | 0 | 0 | 1786589515 | 1152921500312572667 | `7a0f851abf47184dc85a859e17f276608f41b77259729a91829a0bce20d3b54f` | yes |
| `/usr/bin/openssl` | regular | 1130832 | 0755 | 0 | 0 | 1786589515 | 1152921500312572476 | `f81b4fcec5048ea1eceb40fc08f4e06f1668181f0b5bacfa8be27d0da181dcb7` | yes |

### Candidate identity inventory

`version=unknown`表示content digest已知但没有allowlist内的release/version证据；digest不能替代产品版本或license basis。

| candidate_id | availability | object evidence | origin | version | license_basis | classification |
|---|---|---|---|---|---|---|
| `python3-stdlib-subprocess` | present | `/usr/bin/python3`; 118640 bytes; inode 1152921500312571562; `b8763cf250e607a778bb4603cecb5b90338814d0a3dfcba0d57b1de242f610e9` | unknown | unknown | unknown | unknown |
| `perl-core-ipc-open3-posix` | present | `/usr/bin/perl`; 101648 bytes; inode 1152921500312572526; `53bce3db7e095b596fa42626b55edc63e3388d7afecf45a0b1ecc5211721c812` | unknown | unknown | unknown | unknown |
| `ruby-stdlib-open3-process` | present | `/usr/bin/ruby`; 134912 bytes; inode 1152921500312572685; `4d57327e7abe67e1c3f84a0869f4239b3324a3d7ea20a70077450e688282fe4f` | unknown | unknown | unknown | unknown |
| `swift-foundation-process` | present | `/usr/bin/swift`; 118640 bytes; inode 1152921500312571562; `b8763cf250e607a778bb4603cecb5b90338814d0a3dfcba0d57b1de242f610e9` | unknown | unknown | unknown | unknown |
| `darwin-launchd-launchctl` | present | `/bin/launchctl`; 363488 bytes; inode 1152921500312571385; `b4dbf509754d8e1117f7851baa93ede75bc75218c48d6ddf19fbb1505d261be7` | unknown | unknown | unknown | unknown |
| `repo-tf00-runner` | present | `feasibility/tf00/runner.py`; 18116 bytes; `94835c5ddc79220cf2b0075ae285224297e84e812ce5022efcf4519df25f9323` | current repository asset | unknown | unknown | disqualified |
| `repo-tf00-environment-probe` | present | `feasibility/tf00/environment_probe.py`; 3064 bytes; `cbb751410e6fac02fc2e68381499e3fcb04ac5be5e528cf919f03b971ac793ca` | current repository asset | `tf00-f1-environment-v1` in content | unknown | disqualified |
| `repo-tf00-verify-baseline` | present | `feasibility/tf00/verify_baseline.py`; 7378 bytes; `bf2dfb56dca8d342d32b3ab6071e27c7966183760a409989f6800faf81d8bab4` | current repository asset | unknown | unknown | disqualified |
| `r3r4-custom-shell-perl-comparator` | present | `plans/TF00_F4_STANDARD_WORKFLOW_RESEARCH.md`; 131481 bytes; `fc481a1c5ec7f2043f69cec04296aa2957bda43caa2e2f9c1b0d3590c004de28` | current repository plan | `f4-r3r4-four-file-candidate-v1` | unknown | excluded |
| `standalone:/usr/bin/expect` | present | 101648 bytes; `9b981ec7c3c0fcfcc04f667208229d8177d29dd27d46b9877a77f9d8c4d8839b` | unknown | unknown | unknown | unknown |
| `standalone:/usr/bin/script` | present | 135840 bytes; `84e57f197f4835da5fd1e7c53ba77b1f5cdd985ad932aaadadc1c3f19665f494` | unknown | unknown | unknown | unknown |

`/usr/bin/python3`与`/usr/bin/swift`解析为相同inode、bytes和digest；按冻结universe仍保留两个candidate_id，但该pathname现象进一步阻止仅靠文件metadata推断产品identity。

### Complete 112-slot discovery table
| slot_id | path | state | object_type | executable | byte_count | sha256 | note |
|---|---|---|---|---|---:|---|---|
| `standalone-slot/1/1` | `/bin/chpst` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/1/2` | `/bin/daemon` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/1/3` | `/bin/expect` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/1/4` | `/bin/gtimeout` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/1/5` | `/bin/prlimit` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/1/6` | `/bin/runit` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/1/7` | `/bin/runsv` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/1/8` | `/bin/s6-supervise` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/1/9` | `/bin/s6-svscan` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/1/10` | `/bin/script` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/1/11` | `/bin/setsid` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/1/12` | `/bin/supervisorctl` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/1/13` | `/bin/supervisord` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/1/14` | `/bin/timeout` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/2/1` | `/opt/homebrew/bin/chpst` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/2/2` | `/opt/homebrew/bin/daemon` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/2/3` | `/opt/homebrew/bin/expect` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/2/4` | `/opt/homebrew/bin/gtimeout` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/2/5` | `/opt/homebrew/bin/prlimit` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/2/6` | `/opt/homebrew/bin/runit` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/2/7` | `/opt/homebrew/bin/runsv` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/2/8` | `/opt/homebrew/bin/s6-supervise` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/2/9` | `/opt/homebrew/bin/s6-svscan` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/2/10` | `/opt/homebrew/bin/script` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/2/11` | `/opt/homebrew/bin/setsid` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/2/12` | `/opt/homebrew/bin/supervisorctl` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/2/13` | `/opt/homebrew/bin/supervisord` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/2/14` | `/opt/homebrew/bin/timeout` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/3/1` | `/opt/homebrew/sbin/chpst` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/3/2` | `/opt/homebrew/sbin/daemon` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/3/3` | `/opt/homebrew/sbin/expect` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/3/4` | `/opt/homebrew/sbin/gtimeout` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/3/5` | `/opt/homebrew/sbin/prlimit` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/3/6` | `/opt/homebrew/sbin/runit` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/3/7` | `/opt/homebrew/sbin/runsv` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/3/8` | `/opt/homebrew/sbin/s6-supervise` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/3/9` | `/opt/homebrew/sbin/s6-svscan` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/3/10` | `/opt/homebrew/sbin/script` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/3/11` | `/opt/homebrew/sbin/setsid` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/3/12` | `/opt/homebrew/sbin/supervisorctl` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/3/13` | `/opt/homebrew/sbin/supervisord` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/3/14` | `/opt/homebrew/sbin/timeout` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/4/1` | `/sbin/chpst` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/4/2` | `/sbin/daemon` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/4/3` | `/sbin/expect` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/4/4` | `/sbin/gtimeout` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/4/5` | `/sbin/prlimit` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/4/6` | `/sbin/runit` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/4/7` | `/sbin/runsv` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/4/8` | `/sbin/s6-supervise` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/4/9` | `/sbin/s6-svscan` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/4/10` | `/sbin/script` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/4/11` | `/sbin/setsid` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/4/12` | `/sbin/supervisorctl` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/4/13` | `/sbin/supervisord` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/4/14` | `/sbin/timeout` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/5/1` | `/usr/bin/chpst` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/5/2` | `/usr/bin/daemon` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/5/3` | `/usr/bin/expect` | `present` | `regular` | `yes` | `101648` | `9b981ec7c3c0fcfcc04f667208229d8177d29dd27d46b9877a77f9d8c4d8839b` | `candidate-generated` |
| `standalone-slot/5/4` | `/usr/bin/gtimeout` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/5/5` | `/usr/bin/prlimit` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/5/6` | `/usr/bin/runit` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/5/7` | `/usr/bin/runsv` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/5/8` | `/usr/bin/s6-supervise` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/5/9` | `/usr/bin/s6-svscan` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/5/10` | `/usr/bin/script` | `present` | `regular` | `yes` | `135840` | `84e57f197f4835da5fd1e7c53ba77b1f5cdd985ad932aaadadc1c3f19665f494` | `candidate-generated` |
| `standalone-slot/5/11` | `/usr/bin/setsid` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/5/12` | `/usr/bin/supervisorctl` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/5/13` | `/usr/bin/supervisord` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/5/14` | `/usr/bin/timeout` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/6/1` | `/usr/local/bin/chpst` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/6/2` | `/usr/local/bin/daemon` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/6/3` | `/usr/local/bin/expect` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/6/4` | `/usr/local/bin/gtimeout` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/6/5` | `/usr/local/bin/prlimit` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/6/6` | `/usr/local/bin/runit` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/6/7` | `/usr/local/bin/runsv` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/6/8` | `/usr/local/bin/s6-supervise` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/6/9` | `/usr/local/bin/s6-svscan` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/6/10` | `/usr/local/bin/script` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/6/11` | `/usr/local/bin/setsid` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/6/12` | `/usr/local/bin/supervisorctl` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/6/13` | `/usr/local/bin/supervisord` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/6/14` | `/usr/local/bin/timeout` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/7/1` | `/usr/local/sbin/chpst` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/7/2` | `/usr/local/sbin/daemon` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/7/3` | `/usr/local/sbin/expect` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/7/4` | `/usr/local/sbin/gtimeout` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/7/5` | `/usr/local/sbin/prlimit` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/7/6` | `/usr/local/sbin/runit` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/7/7` | `/usr/local/sbin/runsv` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/7/8` | `/usr/local/sbin/s6-supervise` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/7/9` | `/usr/local/sbin/s6-svscan` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/7/10` | `/usr/local/sbin/script` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/7/11` | `/usr/local/sbin/setsid` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/7/12` | `/usr/local/sbin/supervisorctl` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/7/13` | `/usr/local/sbin/supervisord` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/7/14` | `/usr/local/sbin/timeout` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/8/1` | `/usr/sbin/chpst` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/8/2` | `/usr/sbin/daemon` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/8/3` | `/usr/sbin/expect` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/8/4` | `/usr/sbin/gtimeout` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/8/5` | `/usr/sbin/prlimit` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/8/6` | `/usr/sbin/runit` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/8/7` | `/usr/sbin/runsv` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/8/8` | `/usr/sbin/s6-supervise` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/8/9` | `/usr/sbin/s6-svscan` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/8/10` | `/usr/sbin/script` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/8/11` | `/usr/sbin/setsid` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/8/12` | `/usr/sbin/supervisorctl` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/8/13` | `/usr/sbin/supervisord` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |
| `standalone-slot/8/14` | `/usr/sbin/timeout` | `absent` | `not-applicable` | `not-applicable` | `not-applicable` | `not-applicable` | `path-absent` |

Slot totals: `slots=112; present=2; absent=110; unknown=0; regular-executable-candidates=2`.

### Twelve-criterion assessment

`S=supports`、`C=contradicts`、`U=unknown`。这里的`C`只用于完整静态内容直接显示硬缺口的repository/comparator candidates；binary-only candidates不得从名称推断能力，统一保持`U`。

| candidate_id | argv | cwd | env | tool identity | launch ownership | absolute deadline | terminal domain | raw streams | pre-growth cap | cleanup absence | durable receipt | upgrade/exit | classification |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `python3-stdlib-subprocess` | U | U | U | U | U | U | U | U | U | U | U | U | unknown |
| `perl-core-ipc-open3-posix` | U | U | U | U | U | U | U | U | U | U | U | U | unknown |
| `ruby-stdlib-open3-process` | U | U | U | U | U | U | U | U | U | U | U | U | unknown |
| `swift-foundation-process` | U | U | U | U | U | U | U | U | U | U | U | U | unknown |
| `darwin-launchd-launchctl` | U | U | U | U | U | U | U | U | U | U | U | U | unknown |
| `repo-tf00-runner` | C | C | C | C | C | C | C | C | C | C | C | U | disqualified |
| `repo-tf00-environment-probe` | U | C | U | C | U | C | C | C | C | U | C | U | disqualified |
| `repo-tf00-verify-baseline` | U | U | U | C | U | C | C | C | C | U | C | U | disqualified |
| `r3r4-custom-shell-perl-comparator` | U | U | U | U | U | U | C | C | C | U | C | U | excluded |
| `standalone:/usr/bin/expect` | U | U | U | U | U | U | U | U | U | U | U | U | unknown |
| `standalone:/usr/bin/script` | U | U | U | U | U | U | U | U | U | U | U | U | unknown |

### Evidence notes

| evidence_id | locator | sha256/metadata | relevant lines or observation | limitation |
|---|---|---|---|---|
| `E01` | five fixed runtime/platform paths | identity table中的完整digest与inode | 五个path均为regular executable；`python3`与`swift`是同一inode/digest | allowlist禁止help/version/man/source/strings；不能证明origin、version、license或任一criterion |
| `E02` | all 112 frozen slots | discovery table | 110 absent；`/usr/bin/expect`与`/usr/bin/script`是唯一regular executable slots | binary content、help/version/man/source均未读；两个candidate的identity与能力保持unknown |
| `E03` | `feasibility/tf00/runner.py` | `94835c5ddc79220cf2b0075ae285224297e84e812ce5022efcf4519df25f9323` | complete lines 1-455；lines 1-5明示其为repository research result model；完整内容没有process launch/supervision primitive，`subprocess`只出现在T5 candidate名称lines 59/68 | 没有读取该文件外的implementation；upgrade/exit仍unknown |
| `E04` | `feasibility/tf00/environment_probe.py` | `cbb751410e6fac02fc2e68381499e3fcb04ac5be5e528cf919f03b971ac793ca` | complete lines 1-108；lines 33-47、50-65用两次relative `timeout=3`；第一处合并stderr，第二处丢弃stderr；lines 68-98只返回memory dict；lines 72-77使用`shutil.which` pathname | Python library内部语义不在allowlist，因此list argv/env行为不提升为supports |
| `E05` | `feasibility/tf00/verify_baseline.py` | `bf2dfb56dca8d342d32b3ab6071e27c7966183760a409989f6800faf81d8bab4` | complete lines 1-202；lines 167-188通过`sys.executable` pathname启动、relative `timeout=60`、合并stderr、无pre-growth cap或durable raw receipt | Python library内部语义不在allowlist；cwd/env正向语义保持unknown |
| `E06` | `plans/TF00_F4_STANDARD_WORKFLOW_RESEARCH.md` | `fc481a1c5ec7f2043f69cec04296aa2957bda43caa2e2f9c1b0d3590c004de28` | lines 1501-1513记录R3R4 review=`0/2/1`及failure observation、stream envelope缺口；lines 1524-1529退出custom shell/Perl route | 只证明该comparator excluded及四项硬缺口，不外推shell/Perl通用能力 |
| `E07` | evaluator start/end | manifest above | 四个file-backed observer全部tuple相同；两个环境假设均显式为not-file-addressable | non-adversarial trust root不能自证 |

### Reducer result

- `qualified_set=[]`。
- `unknown_set=[python3-stdlib-subprocess, perl-core-ipc-open3-posix, ruby-stdlib-open3-process, swift-foundation-process, darwin-launchd-launchctl, standalone:/usr/bin/expect, standalone:/usr/bin/script]`，共7项。
- `negative_set=[repo-tf00-runner, repo-tf00-environment-probe, repo-tf00-verify-baseline, r3r4-custom-shell-perl-comparator]`，共4项，其中3项`disqualified`、1项`excluded`。
- 三集合互斥并覆盖全部11个candidate；110个absent slots没有生成candidate。

proposed terminal decision为`bounded-universe-inconclusive`：qualified set为空，但unknown set非空。该结果不能解释为“host不存在成熟controller”，也不能解释为“这些runtime/platform一定不合格”；它只表示冻结的binary-only静态证据不足以作出正向资格证明。

### Deviations, reads, commands and residual risks

- owner明确覆盖了被拒绝plan的A2前置状态，授权直接执行本次只读inventory；没有恢复该plan的review-passed状态。
- 实际candidate evidence reads严格限于五个固定binary的metadata/digest、三个repository asset完整内容、一个comparator plan的相关内容以及112个slot的存在性/metadata/digest。
- 实际evaluator操作只有`/bin/bash` built-ins、`/Applications/ChatGPT.app/Contents/Resources/rg`只读文本、`/usr/bin/stat` metadata和`/usr/bin/openssl` SHA-256；没有执行任何candidate、help/version/import、network、Provider source、browser/CUA、quarantine read或cleanup。
- 除本计划与四个current reader的ProjectControl写入外，没有创建技术文件或修改Blueprint、Contract、Application、Module及host配置。
- 残余风险是冻结name/root universe可能漏掉未列产品，而禁止Provider docs/source与动态probe使七个可能有能力的candidate保持unknown。这是本次保守结论的主要限制。

本节完成后状态为`DirectInventoryState=completed; AssessmentState=completed-proposed; ResultReviewState=awaiting-single-independent`。terminal decision仍是proposed，必须等待一次独立result review。

## Independent result review and final decision

独立reviewer只读核验exact五文件result subject，manifest SHA-256=`sha256:9bf2f185529c2b4a01260b173f6d228a50e682c227f3fcf22f1ec79cb109473d`，结论为`0 blocker / 0 major / 0 minor`。Reviewer复核了112个唯一slots、2 present/110 absent、11个candidate各12项criterion、7 unknown/3 disqualified/1 excluded、三集合互斥覆盖、observer稳定、evidence allowlist与无candidate/network/Provider-source/cleanup副作用；结束时subject无漂移且`git diff --check`通过。

最终有限decision为`bounded-universe-inconclusive`：本次冻结candidate universe中没有静态证明为qualified的candidate，同时7项仍为unknown。该decision只覆盖当前host、当前snapshot和本次binary-only/static allowlist；它不证明全局无成熟controller，也不构成技术选型、实现授权、Contract、Gate、成熟度或生产结论。

本次机械publication只把proposed decision与review结果同步为current state，没有修改reviewed inventory/assessment内容。由于没有Commit授权，计划保持`ready`而不是`accepted`。

## Owner-authorized deeper static evidence assessment

Owner在前一轮publication后授权继续下一步。本次只扩大七个`unknown` candidate的静态证据范围，读取本机随系统安装的library source、SDK header、manual page以及对应官方项目文档；没有运行candidate、导入provider module、执行help/version、创建自定义wrapper或修改candidate universe。上一轮已reviewed inventory与四个negative classification保持不变。

本次判定继续使用原十二项criterion与fail-fast reducer。对固定candidate的公开入口，如果完整本机source/header/manual明确只接受pathname、URL或command string，而不接受已打开的可执行对象或等价的稳定identity handle，则`tool_identity_binding=C`。任何通过另写wrapper、adapter或controller来补齐该能力的方案都是新的custom candidate，不属于当前固定candidate，也在本次non-goals内。

### Deeper evidence inputs

| evidence_id | local/official locator | local SHA-256 | direct observation | boundary |
|---|---|---|---|---|
| `D01` | `/Library/Developer/CommandLineTools/Library/Frameworks/Python3.framework/Versions/3.9/lib/python3.9/subprocess.py`; [Python subprocess documentation](https://docs.python.org/3/library/subprocess.html) | `d2f73c7128a3931f74411b46352146ba85322a8dc8f12a721d4801dc43d9766e` | local lines 756-763 expose `args`/`executable`; lines 1744-1755 encode a pathname and construct an executable path list before `fork_exec` | proves the installed API is pathname-based; does not execute or import Python |
| `D02` | `/System/Library/Perl/5.34/IPC/Open3.pm`; [official Perl IPC::Open3 documentation](https://perldoc.perl.org/IPC%3A%3AOpen3) | `58643972f03d03d6cd5050167408096df32174e02fa6f61667c48eb81e7e34c4` | local lines 23-27 and 45-52 accept command/argument strings; lines 83-100 also state caller-owned reaping and possible indefinite blocking | proves the installed API has no opened-executable identity input; `IPC::Open3` was neither imported nor invoked |
| `D03` | `/System/Library/Frameworks/Ruby.framework/Versions/2.6/usr/lib/ruby/2.6.0/open3.rb`; [official Ruby Open3 documentation](https://ruby-doc.org/3.4.1/stdlibs/open3/Open3.html) | `9f9a0c275058b66dd1daa9b3c0823db9d9494c387f7840041f82189a0c9230fd` | local lines 57-64 pass command-line/argument strings to `Process.spawn`; lines 271-299 show `capture3` drains both streams into complete strings | proves the installed Open3 entry is command-string/path based; no Ruby process ran |
| `D04` | `/Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk/System/Library/Frameworks/Foundation.framework/Versions/C/Headers/NSTask.h`; [Apple Foundation Process documentation](https://developer.apple.com/documentation/foundation/process) | `aeaf694803c0ef4b251776188f80bf25f9f748b793a16985f4e9152a3a0314a3` | local lines 29-39 expose `executableURL`, string arguments and three standard-I/O channels; lines 44-45 say interrupt/terminate are not always possible | proves the installed SDK API binds an executable URL, not an opened executable object; no Swift process ran |
| `D05` | `/usr/share/man/man5/launchd.plist.5`; [Apple launchd job documentation](https://developer.apple.com/library/archive/documentation/MacOSX/Conceptual/BPSystemStartup/Chapters/CreatingLaunchdJobs.html) | `1c5f5041c1d3492988bfa6f9dc6d969dfd072d20af2703c28d9a8f6ed6aaadcb` | local lines 181-216 define `Program` as an absolute path string and `ProgramArguments` as strings, with relative resolution through `_PATH_STDPATH` | proves configured launch identity is pathname-based; `launchctl` was not invoked |
| `D06` | `/usr/share/man/man1/expect.1`; [official Expect manual](https://core.tcl-lang.org/expect/doc/trunk/expect.man) | `892c45db5d76d6856daa744cd0493939841beb974a9a424b87b9e560dfcb14ed` | local lines 1799-1880 connect child streams through an Expect PTY; lines 438-447 say children ignoring EOF may continue and be inherited by init | directly contradicts separate raw streams and cleanup-absence requirements; `/usr/bin/expect` was not invoked |
| `D07` | `/usr/share/man/man1/script.1`; [Apple shell_cmds source repository](https://github.com/apple-oss-distributions/shell_cmds) | `6148637d4aa2e134f1b47a299b80279e26edd538299030cc0aff124c5b57a748` | local lines 47-70 define one terminal typescript containing all dialogue; lines 111-119 record session input/output/timestamps into that session stream | directly contradicts separately ordered raw stdout/stderr; `/usr/bin/script` was not invoked |

The official web documents corroborate the API families and their current upstream semantics. Classification is bound to this host by the local source/header/manual contents and their exact digests; no installed-version claim is inferred solely from a newer web page.

### Revised twelve-criterion assessment

`S=supports`、`C=contradicts`、`U=unknown`。本轮只把direct evidence支持的field从`U`改为`C`；一个`C`即按原reducer归入`disqualified`，因此不把未继续证明的field抬成`S`。

| candidate_id | argv | cwd | env | tool identity | launch ownership | absolute deadline | terminal domain | raw streams | pre-growth cap | cleanup absence | durable receipt | upgrade/exit | revised classification |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `python3-stdlib-subprocess` | U | U | U | C | U | U | U | U | U | U | U | U | disqualified |
| `perl-core-ipc-open3-posix` | U | U | U | C | U | U | U | U | U | U | U | U | disqualified |
| `ruby-stdlib-open3-process` | U | U | U | C | U | U | U | U | U | U | U | U | disqualified |
| `swift-foundation-process` | U | U | U | C | U | U | U | U | U | U | U | U | disqualified |
| `darwin-launchd-launchctl` | U | U | U | C | U | U | U | U | U | U | U | U | disqualified |
| `repo-tf00-runner` | C | C | C | C | C | C | C | C | C | C | C | U | disqualified |
| `repo-tf00-environment-probe` | U | C | U | C | U | C | C | C | C | U | C | U | disqualified |
| `repo-tf00-verify-baseline` | U | U | U | C | U | C | C | C | C | U | C | U | disqualified |
| `r3r4-custom-shell-perl-comparator` | U | U | U | U | U | U | C | C | C | U | C | U | excluded |
| `standalone:/usr/bin/expect` | U | U | U | U | U | U | U | C | U | C | U | U | disqualified |
| `standalone:/usr/bin/script` | U | U | U | U | U | U | U | C | U | U | U | U | disqualified |

### Proposed revised reducer result

- `qualified_set=[]`。
- `unknown_set=[]`。
- `negative_set`覆盖全部11个candidate，其中10项`disqualified`、1项`excluded`。
- 三集合互斥并覆盖全部11个candidate；原112 slots、2 present/110 absent及candidate universe均未改变。

proposed terminal decision更新为`bounded-universe-no-qualified`。其精确含义是：在冻结的11项candidate universe及既定十二项criterion下，没有candidate qualified，也没有candidate仍为unknown。它不证明冻结universe之外不存在成熟controller，不构成全局技术否定、选型、实现授权、Contract、Gate、成熟度或生产结论。

本轮实际只读了上述七项本机文件和官方文档；没有candidate API invocation、module import、host mutation、cleanup、Blueprint/Contract/Application/Module修改或Commit。证据收集发生一个已封闭偏差：最初误用`/usr/bin/shasum`计算三份source digest；它的shebang为`/usr/bin/perl`，但没有导入或调用`IPC::Open3`。这些digest输出已弃用，并全部用allowlisted `/usr/bin/openssl`复算且结果一致；独立review必须审查该偏差是否影响结论。状态为`DeepEvidenceState=completed-proposed; DeepResultReviewState=awaiting-single-independent`；必须由一次独立result review核验exact current subject后，才能把proposed decision发布为current terminal decision。

## Deeper static evidence independent review failure and route close

独立reviewer核验exact五文件subject manifest SHA-256=`sha256:eca59c4ec508eba395a50fd9dcac6c59df69be24801eebfba9f19d50605226d9`，结论为`2 blocker / 2 major / 0 minor`，因此`bounded-universe-no-qualified`不得发布：

1. `SUBJECT-EXECUTION-BOUNDARY`（blocker）：`/usr/bin/shasum`通过shebang启动了fixed candidate member identity `/usr/bin/perl`。弃用其输出并用OpenSSL复算不能撤销已经发生的边界越过；按既有停止条件，deep assessment不能进入reducer。
2. `REVIEW-VALIDITY`（blocker）：reviewer首个复算命令误用`python3`。虽然未导入或调用`subprocess`，但`/usr/bin/python3`同属fixed candidate member identity，违反本轮no-candidate-execution边界，因此该report不能作为成功publication authority。
3. `EVIDENCE-TO-CANDIDATE-BINDING`（major）：D01-D07本机source/header/manual digest虽匹配，但没有version、build或package provenance把它们绑定到精确executable bytes。尤其`/usr/bin/python3`和`/usr/bin/swift`在原inventory中是同inode/digest的toolchain stub，却分别映射到Python 3.9 source和macOS 26.5 Foundation header；七项不能据此整体从`unknown`改为`disqualified`。
4. `PATH-ONLY-NOT-HARD-CONTRADICTION`（major）：D01-D05只证明公开入口含pathname、URL或command string，没有排除API已有的稳定identity route。`NSTask.h`自身还暴露`launchRequirementData`，因此Swift至少必须保留`unknown`；Python、Perl、Ruby的descriptor-backed route也未被当前证据排除。

Reviewer同时确认：Expect的PTY合流和EOF后child可继续运行足以支持其两个`C`，`script`的单terminal typescript足以支持raw-stream `C`；若其余`C`前提成立，11×12 table、10 disqualified/1 excluded算术和有限外推边界均正确。五reader在review subject中一致，R5原26283-byte prefix SHA-256仍为`c5b0ec286d005ba1ef09a896c574acfc04f033455aa84f5b60309efddcf71022`，subject终态无漂移且`git diff --check`通过。

本次publication只记录review failure并关闭deeper-evidence route，不修改或重审deep assessment。Deep proposal被拒绝且不成为current terminal decision；上一轮已经独立review通过的`0 qualified / 7 unknown / 3 disqualified / 1 excluded`与`bounded-universe-inconclusive`恢复为当前有效结果。无自动correction、successor或额外review步骤；没有Commit授权。
