# TF00 F4 source-research execution prerequisite delivery

## 状态

`accepted`。当前唯一断言是：

`CurrentF4SourceResearchExecutionPrerequisiteDelivery={f4-source-research-execution-prerequisite-delivery, accepted, accepted_closeout, four-path-closeout-ProjectControl}; token=f4-source-research-execution-prerequisite-delivery-accepted-v1`

`CandidateReviewState=passed; CandidateReviewCounts={slot1=0/0/0,slot2=0/0/0}; CloseoutPreparationAuthorization=granted; CloseoutPublicationAuthorization=granted; CloseoutReviewState=passed; CloseoutReviewCounts={slot1=0/0/0,slot2=0/0/0}; CloseoutSnapshotSHA256=sha256:252d043234dca4a77e63ae6eebc3d001aaf9cad1060940f02bb2cb6caf02db14; CloseoutPublicationState=effective-on-commit-and-self-check`

本计划只交付已完成 P2R handoff 的 Repository ProjectControl bytes 与当前 readers 的递归本地 Markdown link closure。
两份完整 P3 independent exact-Commit reviews 已各自=`0/0/0`。P5 只允许四 reader 候选准备、静态检查、snapshot 冻结
及逐步获授权的双审，不 stage/Commit。P6 只允许下述有限替换及另行获授权的本地发布；accepted 标记在提交和
self-check 均成功前不生效，不能仅凭工作树或暂存内容主张 acceptance。仍不授权 push、source/network、
Python/tests/process、technical candidate、dependency、CUA/browser、F4 resolution、T5、BP05、部署或外部发布。

## 问题与判断边界

[Execution prerequisite](TF00_F4_SOURCE_RESEARCH_EXECUTION_PREREQUISITE.md) 已形成 reviewed P1 candidate，并以
`P2R / delivery_plan_required` 停止。当前交付树已包含该计划、F4 predecessor/readiness 及 current readers 的递归本地链接目标，
Commit-tree completeness 与两份 P3 reviews 已闭合；`DeliveryPrecondition` 在本 delivery 完成 P6 前仍保持 blocked。
把 rejected/blocked preservation 文件纳入 Commit tree 不会赋予它们 acceptance、source authority、
technical validity 或成熟度。

本计划只解决 Commit-tree completeness、精确 stage 边界、candidate Commit review 与 closeout publication。它不恢复
blocked predecessor，不改变 BoundaryRecord，不派发 future F4 resolution，也不把 ProjectControl 交付提升为
Blueprint/Contract/Gate/Evidence、runtime 或 production 证明。

## 适用输入

- 根 `AGENTS.md`、`STATUS.md`、`plans/README.md` 与
  `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`。
- terminal execution-prerequisite plan SHA-256=
  `sha256:d92e03707b8d3e184f60a7737caa9e85df1b6a4a5e71c658b4e30fe83afdc4e5`。
- `StandardWorkflowBoundaryRecord` revision=`f4-standard-workflow-boundary-v1`，record SHA-256=
  `sha256:718e80d2661bcba465f75fd4b610baf8eab53d31e704bae16f967c15dabff2f1`。
- reviewed P1 candidate snapshot SHA-256=
  `sha256:dd93f205e2c16d288f72fac677ac3e03a4675fa7cc9c9f542f99f2293f8b980b`，两份 independent exact reviews
  各自=`0/0/0`；terminal bytes 明确 `terminal_bytes_independently_reviewed=false`。
- blocked [maturity/materiality predecessor](TF00_F4_PROVIDER_MATURITY_MATERIALITY_RESOLUTION.md) 与
  [F4 readiness](TF00_F4_PROVIDER_REPLACEABILITY_READINESS.md) 只作为 read-only preservation/current-state inputs。
- execution baseline 只在 writer/reviewer 任务上下文临时锁定 actual branch/HEAD/working/staged/untracked/index，不写入
  tracked 文档。任何 drift 都使旧检查失效。

## 当前递归交付清单

当前四个 writable readers 恰为：

1. `plans/TF00_F4_SOURCE_RESEARCH_EXECUTION_PREREQUISITE_DELIVERY.md`
2. `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`
3. `plans/README.md`
4. `STATUS.md`

当前 inventory 从根 `AGENTS.md`、四个 current readers、terminal prerequisite、blocked predecessor 与 F4 readiness 出发，
递归解析 Repository-local Markdown links。下列 19 个 regular files 已作为 byte-identical preservation 纳入当前交付树；
其余闭包目标保持不变。P5/P6 writer 只可读取这些 preservation 文件和重算
Digest，不得修改、删除、重命名或执行：

| path | expected SHA-256 |
|---|---|
| `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_PRESOURCE_CAPABILITY_ASSESSMENT_SUCCESSOR_R49.md` | `sha256:b48a77e787ceb832edd3207a1b6292a5865bf10e362b10f66b98d71b92f16324` |
| `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_COMPLETE_CAPABILITY_ASSESSMENT_SUCCESSOR_R50.md` | `sha256:b7a14cc0b7bed741f512aa1c22b4e5f8ab5300635ee7e8853cdc4a64ca746cbf` |
| `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_DETERMINISTIC_CAPABILITY_ASSESSMENT_SUCCESSOR_R51.md` | `sha256:79d601c513a6c36d28d2363437bd55161cbfb68f2dc14b6c818785a4be506eae` |
| `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_AUDITABLE_CAPABILITY_ASSESSMENT_SUCCESSOR_R52.md` | `sha256:9b1502153328df3d04fb071638ea14154414452c8dfeac83280f802d5de7d286` |
| `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_TOTAL_CAPABILITY_ASSESSMENT_SUCCESSOR_R53.md` | `sha256:8b228da162515f7d7576c71aef653699e49c2873246a6b0d688ab6b2d53bb737` |
| `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CLOSED_PROJECTION_CAPABILITY_ASSESSMENT_SUCCESSOR_R54.md` | `sha256:7a90e1ace2ae7330a00c5a02cba4a88532959c889b506455934e6b0fb4b261ce` |
| `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_TARGET_READER_CONTROLLER_BOOTSTRAP_SUCCESSOR_R55.md` | `sha256:b45aec2eb17d56c9e73e9b079aba0c0337576a662de2c9bb046646a9fa8dec37` |
| `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_PERSISTENT_SUPERVISOR_AUTHORITY_ASSESSMENT_SUCCESSOR_R56.md` | `sha256:54f20186537b165bc2390fb5b77b7bbc8095296d775d0c48da4cc48174604e6a` |
| `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_DETERMINISTIC_ROUTING_AUTHORITY_ASSESSMENT_SUCCESSOR_R57.md` | `sha256:f05d8bf485fd1742e55cc2009ad16017d8a107ae847be1be11289cf958880667` |
| `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_INDEPENDENT_SOURCE_VERIFIED_ROUTING_ASSESSMENT_SUCCESSOR_R58.md` | `sha256:fbdd90c95a4d1b0ad38cf798fab9407c52fa5086e1170a1faa9025c60848c564` |
| `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_ARCHITECTURE_AUTHORITY_SEPARATED_SOURCE_ASSESSMENT_SUCCESSOR_R59.md` | `sha256:09239aeaa6271b716b2f2937533d2d3c7ee24427811b7b60ec84c10b0f37e126` |
| `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_CANONICAL_CURRENT_STATE_BOUND_SOURCE_ASSESSMENT_SUCCESSOR_R60.md` | `sha256:81d8e51dde692c7933558098d10ca9664a85d72480dcead9b7d374bedc22af0c` |
| `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_BOUNDED_QUOTE_CAPTURE_SOURCE_ASSESSMENT_SUCCESSOR_R61.md` | `sha256:a4bfb8dff8b749c9578a29847486ec6b503bf057a1a926fcd5c38711b106a6c6` |
| `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_EXTERNAL_QUOTE_LIVENESS_SOURCE_ASSESSMENT_SUCCESSOR_R62.md` | `sha256:4e37b9730f9ab00ff2b9aec0f6ce37d966e7dbab8049cdae7380b868d70f84ea` |
| `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_PERSISTENT_TAB_BINDING_SOURCE_ASSESSMENT_SUCCESSOR_R63.md` | `sha256:c9f4ff8a92a670fa0c0033cae6d832e7adb230fd5586368d2b4d9ec1752d84a9` |
| `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_BROWSER_TAB_CLEANUP_RECOVERY_SUCCESSOR_R64.md` | `sha256:7ca8a313dc4042f3fcd076a0951f4631ba5d55748c002306e1b914018bcf3324` |
| `plans/TF00_F4_PROVIDER_REPLACEABILITY_READINESS.md` | `sha256:1466a0de8f20c04d42a8d1743db4f48ae5c3c146ea12c06a5030dbcaac341299` |
| `plans/TF00_F4_PROVIDER_MATURITY_MATERIALITY_RESOLUTION.md` | `sha256:c5d166304f3afb8db6a554c940b3a3ec415f4a3ce27a650149e09cc66f91c8eb` |
| `plans/TF00_F4_SOURCE_RESEARCH_EXECUTION_PREREQUISITE.md` | `sha256:d92e03707b8d3e184f60a7737caa9e85df1b6a4a5e71c658b4e30fe83afdc4e5` |

P2/P3 delivery candidate 的 exact changed-path set 为上述 4 writable readers 加 19 preservation paths，共 23 paths。
P5/P6 write boundary 仅为上述四个 readers，19 项 preservation 保持只读；P5 不stage，P6获授权后只stage这四个readers。
其他 tracked/untracked 文件均属于用户或其他切片；不得编辑、stage、删除或用作本计划
交付输入。尤其不 stage 当前未跟踪的 F3B2 Python launcher 文件或其他未被递归 Markdown closure 引用的计划。

closeout candidate 与 P6 publication 必须从 actual bytes 重验 inventory：所有 Repository-local links 解析为 regular、非 symlink 文件；
四 reader 之外的 targets 必须保持 unchanged，19 个 preservation hashes 必须逐项相等。P5修改恰四readers且index为空；
P6先验证空index，再只stage四readers并检查staged bytes等于下述有限替换的结果。
任何新增/缺失/替换/link drift 都先停止并更新本计划、重新审查。

## 阶段与授权

| phase | current tuple/token | 允许动作与 gate |
|---|---|---|
| P0 | `{f4-source-research-execution-prerequisite-delivery, in_progress, plan_review, four-path-static-ProjectControl}` / `f4-source-research-execution-prerequisite-delivery-plan-review-v1` | 已完成历史阶段；四 reader authoring、静态检查、冻结 exact candidate，两名未参与 writer 者各自 review=`0/0/0` |
| P1 | P0 bytes 保持不变，task context=`plan-review-passed-awaiting-owner-authorization` | 已完成历史等待阶段；报告两份 raw verdict 后取得 owner 的 P2 authorization，期间未 stage、未 Commit、未更新 reader |
| P2 | `{f4-source-research-execution-prerequisite-delivery, in_progress, candidate_commit, twenty-three-path-candidate-ProjectControl}` / `f4-source-research-execution-prerequisite-delivery-candidate-commit-v1` | candidate delivery阶段；owner authorization后先同步四readers，再分步执行exact stage、staged/no-Git checks与local candidate Commit，不push |
| P3 | P2 bytes保持，task context=`candidate-commit-review` | 两名未参与 writer 者各自核对 exact candidate Commit、唯一 Parent、23-path diff/tree/closure/hashes与边界，均=`0/0/0`才可继续 |
| P4 | P2 bytes保持，task context=`closeout-awaiting-owner-authorization` | 只报告 candidate review；等待 owner 另行明确授权四-reader closeout candidate、两份exact snapshot reviews及其通过后的一个local closeout Commit |
| P5 | `{f4-source-research-execution-prerequisite-delivery, in_progress, closeout_candidate, four-path-closeout-ProjectControl}` / `f4-source-research-execution-prerequisite-delivery-closeout-candidate-v1` | 获授权后准备四reader候选并冻结snapshot；双审须逐步确认，不stage/Commit；两名未参与writer者对同一snapshot各自review=`0/0/0`才可请求P6发布授权 |
| P6 | `{f4-source-research-execution-prerequisite-delivery, accepted, accepted_closeout, four-path-closeout-ProjectControl}` / `f4-source-research-execution-prerequisite-delivery-accepted-v1` | 以同一reviewed P5 snapshot为输入，只执行下节有限替换；另行获授权后stage恰四reader并创建一个local closeout Commit，完成提交者self-check才使acceptance生效并停止，不push、不派发source |

两份 P3 reviews 绑定同一精确交付候选且各自为`0/0/0`。P5的closeout review counts保持null，不能复用P3 counts。
P5双审与P6本地提交分别需要owner确认；阶段表是转换规则，不声明所有阶段同时active。
任何 review、Commit 或工具 outcome unknown 都不能写成通过。

## P5 snapshot 与 P6 有限替换

snapshot 字节域为按“当前递归交付清单”四 reader 顺序连接的四行：每行恰为该文件完整原始字节的 SHA-256
小写64位hex、两个ASCII空格、repository-relative path、一个LF。清单使用UTF-8、无BOM，无空行或额外字节；
snapshot Digest 是该清单的 SHA-256。P5 的清单和四文件原始字节冻结在审查上下文，两个reviewer均须独立重算并绑定
同一Digest。P5各文件的 `CloseoutSnapshotSHA256` 保持 `not-recorded`；P6填入的只指向已审P5输入，不是P6自身摘要。
不将清单或Git identity新增为tracked文件。实际bytes改变即形成新snapshot，旧review不得沿用。

P6仅在同一P5 snapshot双审各自0/0/0、独立记录齐备、owner另行明确授权本地发布且基线和保护输入未漂移后执行。
先重读四份P5文件并比对冻结清单，再仅在以下四个当前记录区域进行替换：本计划`## 状态`至下一个二级标题之前；
主TF00的`### F4 source-research execution prerequisite delivery (2026-09-10)`至下一个三级标题之前；
计划索引与STATUS中首列恰为`TF00-F4-SOURCE-RESEARCH-EXECUTION-PREREQUISITE-DELIVERY`的唯一表格行。
本节规则文字、阶段表、其他章节及其他行不是替换目标。每个区域的current tuple和状态记录必须各恰一份，否则停止。

| 目标（只限上述区域） | P5值 | P6值 |
|---|---|---|
| 本计划开头独立状态标记；索引与STATUS该行第二列（共3处） | `in_progress` | `accepted` |
| 四处current tuple的状态、阶段、边界（三个有序字段） | `in_progress, closeout_candidate, four-path-closeout-ProjectControl` | `accepted, accepted_closeout, four-path-closeout-ProjectControl` |
| 四处current token | `f4-source-research-execution-prerequisite-delivery-closeout-candidate-v1` | `f4-source-research-execution-prerequisite-delivery-accepted-v1` |
| 四处`CloseoutPublicationAuthorization` | `not-granted` | `granted` |
| 四处`CloseoutReviewState` | `pending` | `passed` |
| 四处`CloseoutReviewCounts` | `null` | `{slot1=0/0/0,slot2=0/0/0}` |
| 四处`CloseoutSnapshotSHA256` | `not-recorded` | `sha256:`加上述同一已审P5清单的64位小写hex摘要 |
| 四处`CloseoutPublicationState` | `awaiting-review` | `effective-on-commit-and-self-check` |

上述替换是全部允许delta。字段顺序、标点、LF、日期、链接、P3 counts、准备授权、历史P1 unknown、所有阶段条件说明及
保护输入均保持原字节；没有其他正文需要随P6改写。owner授权仅允许执行这组映射，不能扩大它。
writer先在内存计算预期四文件，与actual及staged bytes逐项比较；除这组映射以外的任何delta都停止并形成新P5候选重审。

四reader同步完成前不得stage；staged set必须恰四路径，staged四文件必须等于上述预期结果，其他tracked/untracked工作不动。
完成diff/text/link/保护输入检查后只创建一个获授权的local closeout Commit。提交者随后核对成功Commit的唯一Parent为
任务上下文锁定基线、changed paths恰四项、tree bytes逐项等于已验staged结果、index为空且四reader没有未提交漂移，
并在任务上下文记录self-check结果。仅当这些条件全部成立，四份文件中的accepted才生效。
失败、unknown或漂移时保持交付未生效，报告实际状态，禁止后继消费和盲目重试，不amend或扩写成功；恢复另行显式处理。
该生效只关闭本delivery，不重写immutable prerequisite的historical blocked记录，不自动派发source或提升成熟度。

## Scope

- 协调本 delivery plan、主 TF00、计划索引和状态页为一致的当前阶段；P5准备并审查候选，P6按有限替换发布。
- 保持19项preservation与其余只读输入不变；P5/P6均只修改四readers，staging仅在获授权P6执行。
- 定义 plan review、单独 owner candidate-Commit authorization、content-first stage/Commit、exact-Commit review、单独
  closeout authorization、reviewed closeout candidate 与 deterministic acceptance publication 顺序。
- 定义 current-HEAD recursive link closure、no-Git readability、漂移与 unknown outcome 的 fail-closed 处理。

## Non-goals

- P5不stage、不创建Git object/Commit/ref；P6仅允许上述获授权的四路径本地发布，不push、不修改19个preservation files。
- 不修改 terminal BoundaryRecord/review summary，不恢复 blocked maturity/materiality predecessor 或 F4 readiness。
- 不创建或修改 `feasibility/tf00/f4*`，不访问 source/network，不运行 Python/tests/process/provider/service/CUA/browser。
- 不比较或选择 controller、Provider、model、SDK、framework，不形成 T5、BP05、Gate/Evidence 或成熟度结论。
- 不清理、归档、删除或吸收 23-path allowlist 外的用户 tracked/untracked work。

## 验证

- actual branch/HEAD、working/staged/untracked、阶段要求的index状态、sole writer与四-path write boundary。
- 四 current readers 各恰一份相同 tuple/token，delivery plan link在主 TF00、索引和状态页各恰一次；terminal prerequisite
  仍是 blocked P2R historical input，不再声明 active。
- `git diff --check`、regular/no-symlink、UTF-8/LF/final-LF、本地 Markdown links、secret scan。
- terminal prerequisite、BoundaryRecord、P1 snapshot 与 blocked predecessor/readiness hashes逐项重算一致。
- 19-path preservation table path唯一、hash逐项匹配且与HEAD bytes相同；current link closure中四reader之外的targets已在HEAD且unchanged。
- P5 actual changed paths恰四readers，index始终为空，不创建closeout Commit或stage其他文件。
- 两份完整 P3 reviews绑定同一交付候选且各自=`0/0/0`；四reader保留raw counts；P5不预填closeout verdict，P6仅填实际双审结果。
- 双审与提交分步确认，P6只能消费同一reviewed P5 snapshot且实际delta等于上述映射。每次content-first reader
  transition、stage、Commit与review都按phase重验。

## 停止条件

- input/Scope/Non-goal/reader/phase/stage set实质变化，terminal/preservation hash或recursive link closure漂移。
- index预先非空、第二 writer、四 readers missing/duplicate/mixed/stale，或 scope 外文件被本 writer 修改。
- 19-path preservation任一missing、extra、substituted、non-regular、symlink或Digest mismatch；P2的23-path staged set
  或P6的4-path staged set多/少任一路径；P5 index非空。
- P0 review任一 finding 非零、未完成、未绑定同一candidate，或修正后尝试复用旧review。
- 未经 owner 分别授权就进入 P2/P5，P5 snapshot双审未闭合却进入P6，reader 尚未 content-first 同步就stage，Commit
  outcome unknown却继续，或改写/amend历史。
- candidate/closeout Commit Parent、diff、tree、no-Git closure、cached checks或independent review任一不成立。
- 把 preservation纳入tree解释为其 accepted/current，或把delivery/review解释为source/runtime/T5/Gate/Evidence/成熟度。
- 运行source/network/Python/tests/process、创建technical path，或执行push/PR/deploy/生产写入/外部发布。

## Rollback

P5候选未提交时，回退只覆盖本计划与三个current readers的本轮diff，不删除或覆盖其他用户内容。已提交阶段禁止history rewrite；
任何修正使用新的 indexed successor 或显式后继 Commit。Commit outcome unknown 时先只读重核 HEAD、index、tree 与 actual bytes，
不得盲目重试。

## 偏差与剩余风险

- 交付树包含16个F3B2 rejected/blocked plans与3个F4 inputs作为preservation；这修复链接和当前状态的
  自包含性，不改变它们的 rejection/block/authority/maturity。
- 当前闭包只按 Repository-local Markdown links 与明确 current inputs计算；plain-text historical object、Git history和
  external URL不因交付而成为权威输入。
- 历史 P1 四份 candidate 原始文件未重新验证，仍为 unknown；重建 snapshot JSON 并匹配 Digest 不证明这些原文或历史
  review 执行过程。两份 P3 reviews 均判定该限制不阻止本次 delivery；它们没有将该限制提升为已验证事实。
- 本次修正仅闭合P5至P6的有限发布规则，不改变上游输入或领域语义；P5不是acceptance，P6生效条件由上节限定。
- detached HEAD和用户其他未跟踪工作保持不变；P6提交前须另行授权并再次核对边界。
- terminal execution prerequisite 仍未成为 source authority；future resolution 需要单独索引、重新锁定输入并从 P0 review。
