# 实施切片计划索引

只有本索引中的切片可以修改 Blueprint、Contract、Application 或 `modules/`。同一
ownership boundary 同时只允许一个 writer；read-only research 可以并行，但不得修改
deliverable 或 authority input。

BP00、BP00R1、BP00R2、BP00R3、BP00R4、BP01、BP02、BP02R1、BP02R2、BP03、BP03R1、BP03R2、BP03R3 与 BP04 均为
`accepted`；TF00 为 `in_progress`，RC00 为 `in_progress`，BP05 为 `planned`。r24 B1、corrected D0 与 D3 exact candidates 均通过 independent `0/0/0`；
D1 trusted tuple、D2 record、current/no-Git strict accepted-consumption、完整负向矩阵与 D4 closeout 已闭合，
r24 为 current selected accepted input。r5、r6、r8、r9、r10、r13、r17、r20 与 r23
standalone snapshot Candidates 均为 unaccepted immutable history。BP02R1 的 r15 standalone snapshot 已完成
B1、D1-D4 与 required independent reviews；BP02R2 的 r16 standalone snapshot 也已完成 B1、D1-D4、
strict accepted-consumption 与 required independent reviews，现为 immutable historical accepted predecessor。
r22、r21、r19、r18、r15、r14、r12 与 r11 也是 immutable historical accepted snapshots，不是 r24 input。BP02 acceptance 只
覆盖已选 Capability Port/Profile identity、compatible evolution 与 classification/non-grant initial slice；它不启动
Contract、Application、Module、TF00、Gate/Evidence 或任何后继 maturity conclusion。P0 split 已把
BP03 前置收缩为 BP02R1 Capability scope/checkpoint + 必要 Provider/Binding boundary，随后 BP02R2
Artifact + transformation + Skill content boundary。BP02R1 已获得本计划精确 B1 allowlist 内的 writer、
本地 commit 与 independent review authorization；
BP02R2 r16 的 B1 Candidate、D0 envelope、D1 tuple、D2 record、D3 independent `0/0/0` review 与 D4
closeout 已闭合。BP03 readiness 已把原单体 Scope 拆为 authorization/Credential、usage/settlement、
data/deletion 与 content security 四个顺序 successor。readiness exact candidate 已通过 independent
`0/0/0`。r17 B1 Candidate 因六/七成员自描述冲突 review=`0/1/0`；原位修复因 identity rebind
review=`1/0/0`，随后已恢复 issued r17 bytes。r17 保持 immutable unaccepted history；distinct r18
successor proposal、B1、corrected D0 与 D3 exact candidate independent review 均=`0/0/0`；D1 tuple、
D2 record、strict accepted-consumption 与 D4 closeout 已闭合，r18 现为 immutable historical accepted predecessor。

## 状态规则

- `planned`：scope、upstream input 或 validation 尚未就绪。
- `ready`：可 dispatch 的 input、ownership 和 validation 已完整。
- `in_progress`：owner-authorized current slice 已在 exact allowlist 内开始工作；是否包含
  canonical artifact 写入只由 active plan 的明确授权决定。
- `blocked`：stop condition 阻止受影响的 follow-on work。
- `accepted`：delivery、verification、必要 review 和 remaining risk 已记录；下游可
  消费其声明的 semantic output。
- `superseded`：已被索引计划替代，不得继续执行。

Git 只承担 Repository provenance。Commit、parent、review target 或 execution baseline
只属于 transient task context，不是 Blueprint identity、canonical Digest input、lifecycle
authority 或长期 ProjectControl fact。

## 当前切片

| ID | 状态 | 唯一交付责任 | 计划 | 当前依赖 |
|---|---|---|---|---|
| BP00 | `accepted` | 核心 architecture authority 与原始 acceptance boundary | [最小架构基线](BP00_MINIMUM_ARCHITECTURE_BASELINE.md) | accepted baseline package |
| BP00R1 | `accepted` | historical revision packaging/evolution | [Revision packaging and evolution](BP00R1_BLUEPRINT_REVISION_PACKAGING_AND_EVOLUTION.md) | retained historical revision |
| BP00R2 | `accepted` | 历史 accepted lifecycle-neutral Blueprint revision | [Accepted revision lifecycle consistency](BP00R2_ACCEPTED_REVISION_LIFECYCLE_CONSISTENCY.md) | retained revision-0004 package 与 external tuple |
| BP00R3 | `accepted` | standalone snapshot packaging、selection、integrity 与 acceptance closeout boundary | [独立 Blueprint 快照重规划](BP00R3_RECURSIVE_BLUEPRINT_REVISION_RESOLUTION.md) | retained historical r7 package、revision-scoped record 与 package-external trusted tuple |
| BP00R4 | `accepted` | successor standalone snapshot 的 issuance、canonicalization、package 与 verifier boundary | [通用独立后继快照协议](BP00R4_GENERIC_STANDALONE_SUCCESSOR_SNAPSHOT_PROTOCOL.md) | immutable historical accepted r11 standalone snapshot；r8-r10 Candidates 均为 immutable unaccepted history |
| BP01 | `accepted` | Agent execution、context、workspace、recovery 与 multi-agent semantics | [Agent execution and multi-agent](BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md) | accepted r12 standalone snapshot；r11 仅为 historical accepted snapshot，BP01 acceptance 不授权后继 implementation |
| BP02 | `accepted` | Capability Port/Profile identity、compatible evolution 与 classification/non-grant boundary 的 initial slice | [Extension and Provider model](BP02_EXTENSION_PROVIDER_MODULE_AND_MODEL.md) | r14 historical accepted binding；其 deferred concerns 由独立后继切片治理 |
| BP02R1 | `accepted` | Capability scope/checkpoint 与必要 Provider/Binding reference boundary | [Capability scope and Provider binding](BP02R1_CAPABILITY_SCOPE_AND_PROVIDER_BINDING_BOUNDARY.md) | r15 lifecycle 与 required independent reviews 已闭合；r15 为 immutable historical accepted predecessor，不是 r16 input |
| BP02R2 | `accepted` | Artifact、transformation lifecycle/completion 与 Skill content classification boundary | [Artifact transformation and Skill content](BP02R2_ARTIFACT_TRANSFORMATION_AND_SKILL_CONTENT_BOUNDARY.md) | r16 lifecycle 已闭合，现为 immutable historical accepted predecessor |
| BP03 | `accepted` | Authorization、Approval/control 与 Credential boundary | [Authorization and Credential](BP03_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md) | r18 lifecycle 已闭合；r18 为 immutable historical accepted predecessor，r17 为 immutable unaccepted history |
| BP03R1 | `accepted` | Technical usage、Budget、adjustment、settlement 与 closure/reopen boundary | [Technical usage and settlement](BP03R1_TECHNICAL_USAGE_AND_SETTLEMENT.md) | r19 lifecycle 已闭合，现为 immutable historical accepted predecessor |
| BP03R2 | `accepted` | Data classification、Conversation/Memory、retention/deletion 与 export governance | [Data Conversation Memory and deletion](BP03R2_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md) | r21 lifecycle 已闭合，现为 immutable historical accepted predecessor |
| BP03R3 | `accepted` | Untrusted content、multimedia、Skill safety 与 ArtifactScanDecision predicates | [Content Skill and Artifact security](BP03R3_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md) | r22 lifecycle 已闭合，现为 immutable historical accepted predecessor |
| BP04 | `accepted` | Control plane、reliability、recovery、capacity 与 operations | [Reliability and operations](BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md) | r23 immutable unaccepted；r24 B1/corrected D0/D3 reviews、D1-D2、strict consumption、负向矩阵与 D4 closeout 已闭合；r24 为 current selected accepted input |
| TF00 | `in_progress` | BP04 T1-T7 受限、非权威技术可行性验证 | [Bounded technology feasibility](TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md) | F2完成且T1/T4均为`pass`；F3A已闭合。F3B1五路径、34项测试、7个精确artifact的受限runtime/version inspection、current/no-Git全链与最终累计独立`0/0/0`已闭合；未启动service/workflow或形成disposition/report。下一步F3B2仍需新的三路径ProjectControl，当前未派发。 |
| RC00 | `in_progress` | current authority worktree 与 historical Repository asset 分离 | [Active-tree history separation](RC00_ACTIVE_TREE_HISTORY_SEPARATION.md) | R0 只读 readiness 已完成；R1 初始 candidate `53764ba` review=`0/1/0`，纠正候选正在收敛，尚未重新 freeze/review；R2-R4 尚未派发，当前无删除 writer |
| BP05 | `planned` | Witness、freeze input 与 later evaluation | [Witness and freeze acceptance](BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md) | BP04 dependency 已满足；继续等待 TF00 accepted report；随后先完成 runtime-composition completeness disposition，当前无 writer |

RC00 R0 的 2026-08-26 readiness record 已确认：r24 package 与 TF00 F1-F3B1 不读取历史 revision；完整 236-file
no-Git export 的 r24 accepted-consumption、F1、F2A-F2B3 与 F3B1 runtime verifier 均通过。F3A verifier 直接对含
F3B1 文件的合并目录运行会按 exact-directory contract 拒绝，但 F3B1 verifier 的 F3A exact projection 已通过；该
layout boundary 不是历史路径依赖。R1 candidate 已把根 README 的 stable navigation 改写为显式 r24 package 入口，并
同步术语路径职责；初始 candidate `53764ba` review=`0/1/0`，纠正候选尚未重新 freeze/review；R2-R4 尚未派发。
R3 必须先同步并移除 closed-plan links，再进入 R2 removal；R0/R1 均不删除、移动或改写历史资产。

BP01 successor revision proposal、D0 acceptance envelope、D1 external tuple、D2 record、D3
exact-candidate review 与 D4 closeout 均已完成；其历史 ProjectControl 记录见
[proposal envelope](BP01_SUCCESSOR_REVISION_PROPOSAL.md)。这些记录不替代 r12
AcceptanceRecord 或 package-external trusted tuple，也不构成后继 implementation authorization。

BP02 的 r13 B1 Candidate review 未满足 `0/0/0`：README 选择 successor revision，但三个保留的规范
成员仍声明 r12 self-identity，其中一项仍声明五成员 package。r13 保持 immutable、unaccepted historical
Candidate；不得 repair in place、amend、rebind、accept 或进入 lifecycle。r14 以六个 r14-local canonical
members 形成 standalone snapshot，r12 或 r13 均未成为 r14 input；r14 已完成 B1、D1、D2、D3 与 D4，
曾成为 selected accepted input，现为 r15 之前的 immutable historical accepted snapshot。其 D3 independent review 为 `0 blocker / 0 major / 0 minor`；该
Repository review 不替代 r14 AcceptanceRecord 或 package-external trusted tuple。

BP03 readiness 已确认 r16 提供所需 BP00 lineage、BP01 execution/context 与 BP02 Artifact/
transformation/Skill directed seams，但原 BP03 同时拥有 authorization、accounting、data governance 与
content security 四条不同事实链，不能作为一个 writer。索引现按 BP03 -> BP03R1 -> BP03R2 -> BP03R3
顺序拆分；每个 successor 必须消费前一 accepted standalone snapshot 并独立完成 readiness、writer、
validation、review 与 lifecycle。r17 failed Candidate 已恢复 issued bytes并保持 immutable unaccepted；
r18 distinct successor proposal、B1、corrected D0 与 D3 exact candidate review 均=`0/0/0`，D1 tuple、
D2 record、strict accepted-consumption 与 D4 closeout 已闭合。r18 现为 immutable historical accepted
predecessor；该 acceptance 不形成 Contract 或实现。
BP03R1 readiness candidate 已把历史 r17 placeholder 协调到 accepted r18，区分 Usage、Budget、Settlement
logical authorities，并提出 r19 八成员/二十九 effective ADR standalone successor。当前仅三条
ProjectControl path 完成 readiness；首次 review 的 late-original Major 已修正，corrected candidate=`0/0/0`，
BP03R1 已转为 `ready`；repository owner 随后授权 exact r19 writer、本地 candidate commits 与 independent
review。r19 exact B1、D0 与 D3 candidates 均通过 `0/0/0`；D1 trusted tuple、D2 sole noncanonical
AcceptanceRecord、strict accepted-consumption 与 D4 closeout 已闭合；r19 曾成为 current selected accepted
input，现为 immutable historical accepted predecessor，BP03R1=`accepted`。该 closeout 不启动 Contract、
Application 或任何 maturity。BP03R2 当时在三条 ProjectControl path 形成 readiness candidate：它把 r16 historical placeholder 协调为
唯一 selected accepted r19-local input，提出 r20 九成员/四 ADR、唯一 semantic writers、验证矩阵和未来
B1 allowlist。首次 exact candidate independent security/privacy review=`0 blocker / 3 major / 0 minor`：缺少
完整 issuance inputs、handling/final authorization 有循环歧义、consent/policy authority 未闭合。当前在相同
三路径形成 distinct successor correction，增加 existing protocol/package/noncanonical helper 与完整十路径，
固定 predicates -> handling -> final authorization -> executor，并补齐 consent source/projection/policy/basis
writer。该 successor exact review=`0 blocker / 1 major / 1 minor`：handling 仍可消费裸 classification label，
停止条件也遗漏两个 authority/仍写九路径。当前 distinct correction 固定完整
`DataClassificationDecision` contract 与 current reference consumption，并统一六 authority/十路径；其 exact
review=`0 blocker / 2 major / 0 minor`：evidence sequence unique/canonical/mismatch fail-closed 不完整，export
仍可包装裸 classifications。最终 distinct correction 已固定 canonical unique evidence/output sequences，并
要求 privacy/lifecycle/export 与 handling 匹配同组 exact current classification decisions；corrected self-check
与 exact independent review=`0 blocker / 0 major / 0 minor` 已闭合，BP03R2 曾转为 `ready`。随后 r20
九个 canonical members 与唯一 noncanonical helper 已按十路径 proposal 物化，helper 又完成 successive
fail-closed hardening；九个 canonical bytes 与 Blueprint Digest
`sha256:49ea7bb0317982f5b4b93eb7fe65e93a81c45dc57626335dd9662509e241a29a` 保持稳定，candidate integrity 与
no-Git self-test 已通过。repository owner 当时授权冻结该 exact B1 Candidate、三路径 ProjectControl
reconciliation、必要本地 commit 与未参与修改者 review；`spec/**` 随后恢复只读。BP03R2 当时为 `in_progress`，
r20 尚无 AcceptanceRecord、trusted tuple 或 acceptance。其 exact B1 review=`0 blocker / 2 major / 0 minor`：
helper 可被 ADR 关键词内部 Unicode format character 绕过，且 privacy/lifecycle/export 决策缺少完整具名
identity/closed outcome/current successor contract。r20 保持 immutable unaccepted，不原位修复或进入 D0。
当前三路径 distinct r21 correction 保留 `ADR-BP03R2-001-R1`，为 privacy、lifecycle、export 提出 R2 identities，
其首次 review=`0 blocker / 2 major / 0 minor`：active plan 仍混用 r20 current wording，且 blanket Unicode
rejection 越权收紧 accepted protocol grammar。当前 distinct successor correction 已把 Scope/Validation/
Rollback/Risk 统一为 r21，并只对移除 `Cf`/非 LF `Cc` 后暴露 forbidden governance field 的 line fail closed，
不拒绝其他 protocol-valid Unicode/TAB payload。corrected proposal 最终 review=`0/0/0`；repository owner 已
授权 exact r21 十路径 writer、必要本地 candidate commits 与未参与修改者 B1 review。首次 B1 review=`0/1/0`：
helper 未对 README/普通 canonical members 执行 hidden-governance shadow；successor helper 已闭合并补齐
adversarial fixtures，九 canonical bytes 与 Blueprint Digest
`sha256:b92107877586eb761c5d932833b829ab43f13c83114c71529764fb3d6b965dbb` 不变，最终 exact B1
review=`0/0/0`。owner 随后授权 r21 D0-D4 staged lifecycle；首次 D0 review=`0/1/0`，因为 envelope 未唯一
冻结 D1 tuple fields、D2 record contract、D3 strict-consumption matrix 与 D4 三路径状态转换。当前 successor
已在本索引、BP03R2 计划与 `STATUS.md` 三路径补齐派发契约，corrected D0 review=`0/0/0`。D1 trusted tuple、
D2 sole noncanonical record、D3 exact `0/0/0` review、current/no-Git strict accepted-consumption 与错误
tuple/ADR/record/canonical bytes fail-closed 均已闭合。D4 仅更新同三份 ProjectControl：BP03R2=`accepted`，
r21 为 current selected accepted input，r19 为 immutable historical accepted predecessor，r20 继续 immutable
unaccepted；该 D4 closeout 当时保持 BP03R3=`planned` 且无 writer，也未启动 Contract、Application 或 maturity。

BP03R3 现只在本计划、计划索引与 `STATUS.md` 三路径执行独立 readiness reconciliation。它把历史 r16
placeholder 协调为 current selected accepted r21-local input，提出 r22 standalone successor：十个 canonical
members 加一个 noncanonical verifier、三十七项 effective ADR、empty replacements，以及 Content Safety、
Content Interpretation Safety、Skill Safety、Artifact Scan 四个不可互相替代的 semantic writers。proposal
固定 exact subject/action/purpose/representation/policy/evidence/currentness、predicates -> DataHandling -> final
authorization 的反循环顺序及 adversarial security matrix。此前 `in_progress` 只表示 readiness 写入已开始；
首次 exact review=`0/1/0`：四类 decision 缺少统一 initial expected-absence、exact predecessor CAS、single
current head与 negative/stale/conflicting/multiply-current no-grant。successor correction 已补齐 immutable
own identity/revision/payload Digest、atomic CAS、unique-current positive consumption与损坏head fail-closed，
exact independent review=`0/0/0`。随后 r22 十 canonical members、一个 noncanonical verifier 与三十七项
effective ADR 已形成 B1 Candidate；Blueprint Digest 为
`sha256:c39b130005333e6d4894a62d649556ddf92a279881843ba6d3dfcd1dc91d28b7`，candidate/no-Git self-test、继承
payload byte comparison 与 exact independent B1 review=`0/0/0` 均通过。D0 与 D3 exact reviews=`0/0/0`；
D1 tuple、D2 sole noncanonical record、current/no-Git strict accepted-consumption 与 D4 closeout 已闭合。
BP03R3=`accepted`，r22 为 current selected accepted input，r21 为 immutable historical accepted predecessor；
BP04 随后只在active plan、本索引与`STATUS.md`三路径开始readiness reconciliation。r23 proposal包含十一
canonical members、一个noncanonical verifier、三十七项inherited与九项新R1 ADR，并显式分离append-only
facts和versioned current-head decisions。r23 B1 Candidate随后以Blueprint Digest
`sha256:5e6895fec2178209a0faeef8b80e66cebb122414f3003b10b9a3b7c7662f3d9c`发行；CandidateIntegrity、self-test、
no-Git export、37 inherited payload comparison与结构检查均通过，但exact B1 review=`0/1/0`。唯一Major是
`08`把`commit-before crash`误写为无final receipt/successor并允许重试，与正确ADR规则矛盾。r23保持immutable
unaccepted，不得原位修复、amend、rebind、accept或进入lifecycle。三路径随后提出distinct r24：十一canonical+
one helper，46 inherited/effective ADR且payload byte-identical、empty replacements，只修正两处crash-window
分支与r24 identity/self-description。r24三路径ProjectControl successor exact independent review=`0/0/0`，
随后r24 B1 Candidate以
Blueprint Digest `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`发行；
CandidateIntegrity、current/no-Git self-test、46项ADR payload comparison与exact B1 independent review=`0/0/0`
均已闭合。owner随后授权r24 D0-D4 staged lifecycle；D0 envelope冻结D1五字段external tuple、D2 sole
noncanonical record、D3 exact review/current+no-Git strict consumption与负向矩阵、D4三路径状态转换。
首次D0 exact review=`0/1/0`，envelope本体无finding，唯一Major是active plan顶部残留r24未发行/D0未授权的
旧阶段文字；successor correction统一active D0语义后corrected D0 review=`0/0/0`。D1 tuple绑定authority
`veronica-repository-owner`、record identity `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`与record Digest
`sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`；D2 sole noncanonical
AcceptanceRecord精确绑定r24与有序46项ADR。D3 exact review=`0/0/0`，current/no-Git strict
accepted-consumption及全部tuple/ADR/record/canonical/missing/duplicate/extra负向矩阵通过。D4只更新本索引、
BP04计划与`STATUS.md`：BP04=`accepted`，r24为current selected accepted input，r22为immutable historical
accepted predecessor，r23继续immutable unaccepted，BP05保持`planned`且无writer。未启动TF00、Contract、
Application、Gate/Evidence、technology selection或maturity；未授权push或外部发布。
首次exact review=`0/2/0`：InboxProcessingAttempt缺唯一writer，DK1/PC1可能双写同一convergence outcome。
successor correction现固定Outbox/Inbox逐事实producer与事务方向，并规定PC1只写protected observations、
delivery/migration facts，callback/poll observation单向进入DK1 sole outcome再由BP02 completion消费；corrected
exact review=`0/0/0`，BP04当时=`ready`。
该历史readiness结论随后允许r23 writer，不覆盖上述r23 B1 Major，也不构成r24 review或acceptance。

## 执行规则

1. 写入前读取根 `AGENTS.md`、`STATUS.md`、本索引、active plan 与 plan 声明的输入。
2. 重新验证 branch、HEAD、worktree、index、untracked、worktree topology、lock state 和
   exact write boundary。只有 owner-authorized writer 开始时，才在 visible task context
   临时锁定 execution baseline。
3. 核对实际 changed paths、`git diff --check`、relevant tests/document checks 以及
   plan 的 protected inputs。
4. independent review 前必须 freeze candidate。reviewer 审查 exact immutable candidate，
   不得审查 mutable worktree；非零 verdict 一律 fail closed。
5. 不得把 candidate creation、review、acceptance、closeout、readiness、dispatch 与
   implementation 合并为同一阶段。

## 依赖拓扑

以下只表达 implementation order，不是 dispatch authorization 或 platform maturity
state machine：

```text
BP00 -> BP01 -> BP02 -> BP02R1 -> BP02R2 -> BP03 -> BP03R1 -> BP03R2 -> BP03R3 -> BP04
  -> TF00 technology feasibility
  -> BP05
  -> Contract -> Application dependency lock -> Application implementation
```

BP00R4 was a required BP00-owned predecessor to BP01 reconciliation. Its plan-only work did
not dispatch BP01 or change the implementation order above.

TF00现已单独索引，F1与F2A-F2B3均已闭合；F2完成，T1/T4 HypothesisDisposition均为`pass`且Python reference
exclusions保持可见。F3A六路径、28项测试、current/no-Git验证与最终独立`0/0/0`已闭合。F3B1随后完成五路径、
34项测试、7个精确artifact共`80194803` bytes的受限acquisition/runtime/version inspection、current/no-Git
F1/F2/F3A/F3B1/r24全链及最终累计独立`0/0/0`；观察到CLI `1.8.2`、embedded Server `1.31.2`、
Python `3.14.7`与Temporal SDK `1.31.0`，未启动service/workflow、运行T2/T3或形成disposition。
下一步F3B2仍需新的三路径ProjectControl冻结loopback dev-server边界，当前未派发。
它是non-authoritative feasibility slice，不形成
Gate/Evidence、selection authority或maturity，当前尚未发行TF00 report。Contract编码accepted Blueprint semantics；Application
消费 accepted Contract inputs；两者均不得反向定义 upstream authority boundary。

RC00 是独立 Repository maintenance lane，不属于上述平台成熟度顺序。R0 只读 readiness 已完成并冻结后继
exact allowlist；R1 当前只处理入口与术语收敛，R2-R4 仍需 repository owner 另行派发，或恢复 TF00 F3B2。RC00 与 TF00
共享状态/计划 writer，不能并行写入；在 R1-R4 未完成前不得删除历史 package，F3B2 也仍需新的三路径
ProjectControl 冻结 loopback dev-server 边界。
