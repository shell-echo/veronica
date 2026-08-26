# RC00 当前权威工作树与历史资产分离

## 状态

`accepted`。R0 只读 readiness 已于 2026-08-26 在 execution baseline
`a758c219fd9f14a015368ab95914ed7386c05afc` 完成；R1 successor `6de85d1` 与 R3 correction candidate `11df0c1`
已通过独立 `0 blocker / 0 major / 0 minor` review 并接受。R2 correction successor `2a513be` 已独立 review=`0/0/0`
并接受；原 candidate `5042795` 的 `0/0/1` finding 已纠正，BP05 对 root historical path 的 ProjectControl 澄清和
156 个 historical Blueprint package 删除已完成；R4 从 baseline `5e305f2` 派发的 candidate `b917d1a` 已完成
self-contained 验证并通过独立 `0/0/0` review，RC00 已接受。
TF00 F3B1 已闭合、F3B2
尚未派发。R0/R1 只记录依赖、分类、入口和 ProjectControl 状态；R3 已删除 15 个 closed plans，R2 删除仅限
本计划冻结的 exact paths。

## 目标

让默认工作树只突出当前项目含义、current selected accepted Blueprint、当前进行中的 feasibility 资产和后继
计划；历史 revision、Candidate、review 与 closeout 只承担按需 provenance，不再成为默认阅读、验证或继续工作
的前置。移除 `.git` 后，保留的 tracked current set 仍必须自包含说明当前架构输入、状态、开放风险和下一步。

## 适用输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md) 与本计划。
- `STATUS.md` 精确选择的 current accepted r24 package、AcceptanceRecord 与 package-external trusted tuple。
- [TF00 计划](TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md)及其当前 F1-F3B1 tracked inputs/results。
- [BP05 计划](BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md)；RC00 不启动 BP05。
- Git history 只可证明历史可恢复性和 provenance，不得成为 current 项目含义或验证的唯一输入。

## Scope

### R0 只读 readiness 与精确分类

- 枚举 tracked 路径及所有 current reader/verifier/link，逐项分类为 `current_authority`、
  `current_in_progress`、`stable_navigation` 或 `historical_repository_only`。这些标签只属于 RC00
  Repository ProjectControl，不形成 Blueprint/Contract taxonomy、平台事实或成熟度。
- 证明 r24 standalone package 不读取 root historical revision、earlier revision package、Git、registry、
  `current`、`latest` 或 filesystem discovery；证明 TF00 F1-F3B1 与未来已声明单元是否读取任何历史路径。
- 形成后继单元的 exact removal/retention/link-rewrite allowlist、验证矩阵、停止条件与恢复入口。R0 writer 仅可
  修改本计划、`plans/README.md` 与 `STATUS.md`；其他路径全部只读。

### R0 readiness record (2026-08-26)

#### Baseline and write boundary

- Branch `main`、`HEAD` 与 `origin/main` 均为 `a758c219fd9f14a015368ab95914ed7386c05afc`；单一 worktree，
  无 staged、unstaged、untracked 或 lock 漂移。
- R0 的实际 writer allowlist 只有本计划、`plans/README.md` 与 `STATUS.md`。本次未修改
  `README.md`、`docs/**`、`spec/**`、`feasibility/**` 或任何历史计划/revision。

#### Tracked-tree classification

`git ls-files` 在该 baseline 得到 236 个 tracked paths。以下分类是 RC00 Repository ProjectControl 标签，
不是 Blueprint/Contract taxonomy、平台事实或成熟度结论；目录前缀均只允许 baseline 中已经列出的文件集合。

| 分类 | baseline exact tracked set | 数量 |
|---|---|---:|
| `current_authority` | r24 canonical members `00_ARCHITECTURE_BASELINE.md`、`01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`、`02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`、`03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`、`04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`、`05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md`、`06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md`、`07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md`、`08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`、`DECISIONS.md`、`README.md`，以及该 package 的 `ACCEPTANCE_RECORD` | 12 |
| `current_in_progress` | `STATUS.md`、`plans/README.md`、本计划、`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`、r24 `verify_revision.py`，以及 baseline 的 40 个 `feasibility/tf00/**` paths（F1-F3B1；没有 F3B2 文件） | 45 |
| `stable_navigation` | 根 `AGENTS.md`、根 `README.md`、4 个 `docs/**` 文件、`spec/blueprint/AGENTS.md` 与 `plans/BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md` | 8 |
| `historical_repository_only` | 根旧 package 的 6 个文件（保留 `spec/blueprint/AGENTS.md`）；revision-0003..0023 的 150 个文件（12 个 accepted predecessor dirs、9 个 unaccepted Candidate dirs）；15 个已关闭 BP00-BP04 plans | 171 |

#### Current-reader and link findings

- r24 verifier 由显式 `(revision_id, expected_blueprint_digest, export_root)` 解析固定 package path；静态检查未发现
  对 root/earlier package、Git、registry、`current`、`latest` 或 sibling/filesystem discovery 的读取。代码中的 `.git`
  只出现在 transient self-test 的拒绝 fixture，不是 authority input。
- TF00 F1-F3B1 当前 verifier/runner 均绑定 r24 exact identity/Digest/record tuple；唯一出现
  `revision-0023` 的位置是 `feasibility/tf00/f3/tests/test_reference_model.py` 的错误 identity 负向 fixture，
  用于验证 mismatch rejection，不读取或消费历史 package。
- 236-file no-Git export 中，r24 accepted-consumption、F1、F2A、F2B1、F2B2、F2B3 与 F3B1 runtime verifier
  均通过。F3A verifier 直接作用于包含 F3B1 文件的合并目录会按其 exact-directory contract 拒绝；F3B1 verifier
  对 F3A exact projection 的检查通过，这是当前 F3 layout 的已知边界，不是历史路径依赖。
- 所有 tracked Markdown 共检查 222 个 local links，0 dangling link。当前 stable navigation 唯一指向历史 root package
  的链接是 `README.md -> spec/blueprint/README.md`；r24 的 3 个 current links 已直接指向 r24 members。该旧链接
  必须在 R1 rewrite 中处理，R1/R2 在此之前不得删除 root package。

#### Successor exact allowlist and decision point

- **R1 link/entry rewrite candidate**：允许修改 `README.md`、`docs/TERMINOLOGY.md`，以及本计划和为同步当前状态
  而明确列入的 `STATUS.md`、`plans/README.md`；将 root old-package 描述/链接改为显式 r24 selection/navigation，不能
  修改 r24 canonical bytes、AcceptanceRecord 或 trusted tuple。`docs/REFERENCES.md` 当前 r24 links 无需改写。
- **R3 removal candidate (must precede R2)**：R3 的 ProjectControl writer 可更新本计划与 `STATUS.md` 的状态/验证
  记录，且可先同步保留的 `plans/README.md`，移除指向待删除 closed plans 的索引链接/条目，再处理下列 15 个
  closed plan paths：`plans/BP00_MINIMUM_ARCHITECTURE_BASELINE.md`、
  `plans/BP00R1_BLUEPRINT_REVISION_PACKAGING_AND_EVOLUTION.md`、`plans/BP00R2_ACCEPTED_REVISION_LIFECYCLE_CONSISTENCY.md`、
  `plans/BP00R3_RECURSIVE_BLUEPRINT_REVISION_RESOLUTION.md`、`plans/BP00R4_GENERIC_STANDALONE_SUCCESSOR_SNAPSHOT_PROTOCOL.md`、
  `plans/BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md`、`plans/BP01_SUCCESSOR_REVISION_PROPOSAL.md`、
  `plans/BP02_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`、`plans/BP02R1_CAPABILITY_SCOPE_AND_PROVIDER_BINDING_BOUNDARY.md`、
  `plans/BP02R2_ARTIFACT_TRANSFORMATION_AND_SKILL_CONTENT_BOUNDARY.md`、`plans/BP03_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`、
  `plans/BP03R1_TECHNICAL_USAGE_AND_SETTLEMENT.md`、`plans/BP03R2_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md`、
  `plans/BP03R3_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md`、`plans/BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`。
  The R3 candidate must prove no dangling links after the index update and removal; `AGENTS.md`, RC00, TF00, BP05,
  the retained current index, stable docs and content needed to explain open risks remain.
- **R2 removal candidate (after R3 closeout)**：仅在 R3 已移除所有 current plan links to historical package members、
  再次确认零 current reader，并先澄清 BP05 中的历史 root 路径引用后，才可逐项处理
  `spec/blueprint/00_ARCHITECTURE_BASELINE.md`、
  `spec/blueprint/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`、`spec/blueprint/DECISIONS.md`、
  `spec/blueprint/README.md`、`spec/blueprint/ACCEPTANCE_RECORD`、`spec/blueprint/verify_revision.py`，以及
  revision-0003..0023 的 150 个 baseline paths。`spec/blueprint/AGENTS.md`、整个 r24 package（13 paths）和外部
  trusted tuple 永远不在 removal allowlist。BP05 的澄清只允许更新其 ProjectControl ownership 文字，不能创建
  Blueprint 内容或改变其 planned 状态。
- R1-R3 每个后继单元都需要新的 exact candidate、path/link/no-Git 验证和适用的未参与修改者 review；R3 的
  `plans/README.md` 索引同步必须先于 15 个 closed plan 的删除，R3 closeout 必须先于 R2 package removal；R0 记录本身
  不授权删除、Git tag/archive、TF00 F3B2 或 BP05。

### R1 execution record (2026-08-26)

- Execution baseline remains `a758c219fd9f14a015368ab95914ed7386c05afc`; the pre-existing R0 changes in
  `STATUS.md`, `plans/README.md` and this plan are retained as part of the candidate context.
- R1 content paths are `README.md` and `docs/TERMINOLOGY.md`; `STATUS.md`, `plans/README.md` and this plan are
  included only for synchronized ProjectControl status text and the execution record. These updates do not alter
  any authority input.
- The candidate replaces the root historical Blueprint entry with the explicitly selected r24 package navigation
  and states that current authority comes from the selected package plus its revision-scoped `ACCEPTANCE_RECORD`
  and package-external trusted tuple. The r24 package bytes, record, trusted tuple and all historical paths remain
  read-only.

#### R1 candidate verification (2026-08-26)

- Changed paths are exactly the R1 allowlist: `README.md`, `docs/TERMINOLOGY.md`, `STATUS.md`,
  `plans/README.md` and this plan. `git diff --check` passed; all changed files are regular UTF-8 files with LF
  endings and one final LF.
- The root README no longer links to `spec/blueprint/README.md`. Remaining textual references occur in R0
  baseline/history and historical package/plan material; they are not current navigation. The full Markdown set has
  178 files and 224 local links; all resolve with zero dangling links.
- No diff exists under the r24 package, its `ACCEPTANCE_RECORD`, `spec/blueprint/AGENTS.md` or
  `feasibility/tf00/**`. Current and no-Git temporary-export runs passed r24 accepted-consumption, TF00 F1 and TF00
  F3B1 verification. The first default-sandbox F3B1 attempt was blocked by macOS `sandbox-exec` permission
  (`Operation not permitted`); the identical verifier passed after an approved local-permission rerun.
- 原候选 `53764ba` 已冻结但因独立 review 非零而未接受；纠正候选 `6de85d1` 已重新冻结并通过独立 `0/0/0`
  review，R1 closeout 已记录。R2-R4 仍未派发，且没有历史资产被删除、移动或改写。

#### R1 scope correction after review (2026-08-26)

- Independent review of candidate `53764ba` returned `0 blocker / 1 major / 0 minor`: the candidate changed
  this active plan, but the R0 R1 allowlist did not name the plan as an allowed ProjectControl record path.
- The correction is explicit and bounded: R1 content paths remain `README.md` and `docs/TERMINOLOGY.md`; this plan
  is allowed only for ProjectControl execution/verification records, while `STATUS.md` and `plans/README.md` are
  allowed only for synchronized status text. This does not authorize changes under `spec/**`, `feasibility/**` or
  historical assets.
- Candidate `53764ba` remains an immutable failed candidate and is not accepted. Corrected successor `6de85d1` was
  reviewed against the combined diff from execution baseline `a758c219fd9f14a015368ab95914ed7386c05afc`.
- Follow-up review also found two independent ordering gaps: R2 would remove historical package members still linked
  by closed plans, and R3 would remove closed plans still linked from `plans/README.md`. The corrected order is R3
  first (synchronize the retained index, then remove the 15 closed plans), followed by R2 package removal; each
  successor must re-run the full link and no-Git checks.

#### R1 closeout record (2026-08-26)

- Exact candidate `6de85d1` was reviewed against the combined diff from baseline `a758c219fd9f14a015368ab95914ed7386c05afc`;
  the independent verdict is `0 blocker / 0 major / 0 minor`.
- `git show --check`, exact-path allowlist, UTF-8/LF/final-LF, Markdown local-link (`178` files, `224` links, `0`
  dangling), protected-path, current verifier and no-Git export checks all passed. r24 accepted-consumption, TF00 F1
  and TF00 F3B1 verification passed without changing canonical or feasibility inputs.
- R1 is accepted as a Repository maintenance unit. RC00 remains `in_progress`; R3 must be separately dispatched and
  completed before R2 package removal. TF00 F3B2 remains 未派发.

### R3 execution record (2026-08-26)

- R3 dispatch was prepared from `fba44c0`; dispatch record `e029ad0` then became the execution baseline for the R3
  removal candidate. The exact R3 path set is this plan and `STATUS.md` for ProjectControl records, `plans/README.md`
  for index/status synchronization, and the 15 closed plan paths listed in the R3 removal allowlist; no `spec/**`,
  `feasibility/**`, r24 package or trusted tuple path is writable.
- Before deletion, `plans/README.md` must remove all 15 table rows and its inline link to
  `BP01_SUCCESSOR_REVISION_PROPOSAL.md`; the 15 target files are then removed in the same candidate so the retained
  tree has no dangling links. Historical content remains recoverable through Git provenance and is not reinterpreted.
- R3 candidate verification must include exact deletion-target checks, post-removal Markdown link comparison, no-Git
  current r24/TF00 checks, and independent review. R2、R4 尚未派发.

### R3 removal candidate staging (2026-08-26)

- The candidate starts from execution baseline `e029ad0`. `plans/README.md` now retains only active/current slices and
  no longer links to the 15 closed plans; `git rm` stages exactly those 15 paths from the frozen R3 allowlist.
- The candidate does not touch `AGENTS.md`, the r24 package or its `ACCEPTANCE_RECORD`, `spec/blueprint/AGENTS.md`,
  TF00 F1-F3B1 assets, BP05, or the trusted tuple. Verification and independent review remain open until the exact
  candidate commit is frozen.

### R3 candidate verification (2026-08-26, pre-review)

- `git diff --check` and the exact 18-path allowlist passed: three ProjectControl files plus the 15 frozen deletion
  targets. All 15 targets are absent; the retained tree has 221 tracked paths. Protected r24, TF00, `AGENTS.md`,
  `spec/blueprint/AGENTS.md`, and BP05 paths are unchanged.
- The retained Markdown set has 163 files and 157 local links with zero dangling targets. All 221 present tracked files
  are regular UTF-8/LF files with exactly one final LF, and the repository-wide secret-pattern scan found no matches.
- Current-tree verification passed for r24 accepted-consumption, TF00 F1, F2A, F2B1, F2B2, F2B3, F3A projection and
  F3B1 completed observation. A no-Git export also passed r24 accepted-consumption, F1, F2A, F2B1, F2B2, F2B3 and
  F3B1; the direct F3A verifier rejection on the merged F3 tree remains the known exact-directory boundary and is
  covered by the F3B1 F3A-only projection.
- The candidate is ready to freeze as an exact commit and send to an independent reviewer; R3 remains `in_progress`
  until that review returns `0 blocker / 0 major / 0 minor` and the closeout record is written.

### R3 candidate review and correction dispatch (2026-08-26)

- Independent review of exact candidate `f99ed1c` against `e029ad0` returned `0 blocker / 0 major / 2 minor`.
  The findings were a stale current-status statement spanning the RC00 rows/continuation entries in `STATUS.md` and
  `plans/README.md`, plus ambiguous wording that conflated the R3 dispatch baseline `fba44c0` with the deletion
  candidate baseline `e029ad0`.
- `f99ed1c` remains an immutable failed candidate. The correction successor changes only the three ProjectControl
  records: it records the `0/0/2` finding, makes the status row match the frozen candidate/review state, and
  distinguishes dispatch from candidate baselines. The 15 deletion paths and all protected inputs remain unchanged.

### R3 correction candidate verification (2026-08-26, pre-review)

- The correction successor starts from `f99ed1c` and changes exactly the three ProjectControl records. It updates
  both current-status continuations to reflect the 15 closed-plan deletions and retains the root historical Blueprint
  package as not yet removed; no deletion target or protected input changes.
- `git diff --check`, the 163-file/157-link Markdown check with zero dangling targets, and regular-file/UTF-8/LF/
  final-LF validation passed. Current and no-Git checks for r24 accepted-consumption, TF00 F1 and TF00 F3B1 passed;
  F3B1's F3A-only projection also passed. The correction candidate is ready for independent re-review.

### R3 closeout record (2026-08-26)

- Exact correction candidate `11df0c1` was reviewed against the combined R3 baseline `e029ad0` by an independent
  reviewer. The final verdict was `0 blocker / 0 major / 0 minor`; the earlier `f99ed1c` `0/0/2` findings were
  corrected without changing the 15-path deletion set.
- The final candidate passed exact allowlist and protected-path checks, 221 tracked-path regular-file/UTF-8/LF/
  final-LF and secret checks, 163-file/157-link Markdown validation with zero dangling targets, and Git recovery
  checks for all 15 deleted plans. Current and no-Git r24 accepted-consumption, TF00 F1/F2A/F3A/F3B1 verification
  passed, with F3B1's F3A-only projection covering the known merged-tree exact-directory boundary.
- R3 is accepted as a Repository maintenance unit. The 15 closed BP00-BP04 plans are removed from the active tree;
  their content remains recoverable from the parent of `f99ed1c`. The root historical Blueprint package is unchanged
  and remains present. RC00 stays `in_progress`; R2、R4 尚未派发，TF00 F3B2 也仍未派发.

### R2 dispatch record (2026-08-26)

- R2 starts from clean closeout baseline `9636bdd`, after R3 has completed with independent `0 blocker / 0 major /
  0 minor` review. R2 is a separate Repository maintenance unit; it does not modify accepted r24 bytes, TF00 assets,
  `spec/blueprint/AGENTS.md`, or the package-external trusted tuple.
- The exact deletion set is 156 paths: the six root historical package files
  (`spec/blueprint/00_ARCHITECTURE_BASELINE.md`, `01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`, `DECISIONS.md`,
  `README.md`, `ACCEPTANCE_RECORD`, `verify_revision.py`) plus all 150 baseline paths under revision-0003 through
  revision-0023. The exact retained Blueprint set is `spec/blueprint/AGENTS.md` and all 13 r24 package paths.
- A readiness check found that retained BP05 still named old root paths in its prospective Blueprint ownership text.
  The R2 ProjectControl allowlist therefore includes `plans/BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md` for one
  clarification that those paths are future candidate outputs, not current authority or input; it may not create
  Blueprint content or change BP05's `planned` status. `STATUS.md`, `plans/README.md` and this plan remain status/
  execution-record paths.
- Before any deletion, the candidate must update that BP05 clarification, prove no retained current reader/link
  consumes the root or revision-0003..0023 paths, and rerun exact path, Markdown, no-Git r24/TF00 and recoverability
  checks. R2 deletion and BP05 clarification are one candidate; R4 and TF00 F3B2 remain un派发.

### R2 removal candidate staging (2026-08-26)

- The candidate starts from dispatch baseline `26eadb4`. It updates the BP05 ownership paragraph to mark the old root
  package and revision-0003..0023 as provenance-only, then deletes the exact 156-path R2 removal set. The six root
  package files and 150 revision paths are validated against the baseline tracked set before deletion.
- `STATUS.md`, `plans/README.md` and this plan carry only synchronized ProjectControl state/verification records.
  `spec/blueprint/AGENTS.md`, all 13 r24 package paths, TF00, the trusted tuple and BP05 semantic scope remain read-only
  apart from the single clarified ownership paragraph. Independent review and closeout remain open.

### R2 candidate verification (2026-08-26, pre-review)

- `git diff --check` and the exact 160-path candidate scope passed: four ProjectControl paths (including the single
  BP05 clarification) plus the 156 frozen deletion targets. The resulting tree has 65 tracked paths; Blueprint retains
  only `spec/blueprint/AGENTS.md` and the 13 r24 package paths.
- All 156 deletion targets are absent, while each remains recoverable from dispatch baseline `26eadb4`. The retained
  Markdown set has 33 files and 47 local links with zero dangling targets; all 65 present tracked files are regular
  UTF-8/LF files with exactly one final LF, and the repository-wide secret-pattern scan found no matches.
- Current and no-Git verification passed for r24 accepted-consumption and TF00 F1, F2A, F2B1, F2B2, F2B3 and F3B1;
  F3B1's F3A-only projection passed. No retained current reader consumes the deleted root or revision-0003..0023
  paths; BP05 now labels its prospective output paths and historical package references accordingly. Independent review
  and closeout remain open.

### R2 candidate review and correction dispatch (2026-08-26)

- Independent review of exact candidate `5042795` against dispatch baseline `26eadb4` returned `0 blocker / 0 major / 1
  minor`. The finding was stale current-status wording in `STATUS.md` and `plans/README.md` that still said the root
  historical Blueprint package had not been deleted, despite the frozen candidate removing it.
- Candidate `5042795` remains immutable and is not accepted. The correction successor changes only the synchronized
  current ProjectControl status records (including this plan's status header and execution record); the 156-path deletion
  set, BP05 clarification, retained r24 package, and all protected inputs remain unchanged.

### R2 closeout record (2026-08-26)

- Exact correction successor `2a513be` was reviewed against the combined R2 baseline `26eadb4`; the independent final
  verdict was `0 blocker / 0 major / 0 minor`. The earlier `5042795` `0/0/1` finding was corrected without changing the
  156-path deletion set or BP05 clarification.
- The successor passed the exact 160-path scope check (4 ProjectControl modifications plus 156 deletions), protected-path
  and recoverability checks, 65-file UTF-8/LF/final-LF and secret scan, and 33-file/47-link/0-dangling Markdown validation.
  Current and no-Git r24 accepted-consumption, TF00 F1, F2A, F2B1, F2B2, F2B3 and F3B1 verification passed; F3B1
  subprocess tests required the documented escalated local permission and started no service or workflow.
- R2 is accepted as a Repository maintenance unit. The six root historical package files and all 150 revision-0003..0023
  paths are removed from the active tree and remain recoverable from dispatch baseline `26eadb4`; `spec/blueprint/AGENTS.md`,
  the complete r24 package, TF00 assets, BP05 semantics and the external trusted tuple remain unchanged. RC00 remains
  `in_progress`; R4 and TF00 F3B2 remain un派发.

### R4 dispatch record (2026-08-26)

- R4 starts from clean accepted R2 closeout baseline `5e305f2`. It is a Repository ProjectControl closeout only; the exact
  writer allowlist is `STATUS.md`, `plans/README.md` and this active plan for synchronized status, dispatch, verification
  and closeout records. No Blueprint, TF00, BP05 semantic, trusted-tuple or historical-content path is writable.
- R4 must prove that a no-`.git` export of the 65-path retained tree is self-contained: a reader can proceed through
  `AGENTS.md` -> `STATUS.md` -> `plans/README.md` -> this active plan -> the selected r24 package, with current state,
  open risks, validation entries and next-step order visible without Git. It must rerun current/no-Git checks and obtain an
  independent `0 blocker / 0 major / 0 minor` review before RC00 can be accepted.

### R4 candidate verification (2026-08-26)

- The candidate starts from dispatch baseline `71e5d73` and changes only the three R4 ProjectControl paths: `STATUS.md`,
  `plans/README.md` and this active plan. No Blueprint, TF00, BP05 semantic, trusted-tuple or historical-content path
  changed.
- A no-`.git` archive of the retained tree contains 65 regular files and no Git metadata. The required reader chain
  (`AGENTS.md` -> `STATUS.md` -> `plans/README.md` -> this active plan -> selected r24 package) is present; its Markdown
  set has 33 files, 47 local links and zero dangling targets. Current and no-Git r24 accepted-consumption, TF00 F1, F2A,
  F2B1, F2B2, F2B3 and F3B1 verification all passed; F3B1 used the documented escalated local permission and started no
  service or workflow.
- The candidate preserves the 65-path retained set, the r24 exact identity/Digest/AcceptanceRecord tuple, current TF00
  state, open risks and next-step order without Git. It is ready for the required independent review; RC00 remains
  `in_progress` until that review returns `0 blocker / 0 major / 0 minor`.

### R4 closeout record (2026-08-26)

- Exact R4 candidate `b917d1a` was reviewed against dispatch baseline `71e5d73`; the independent final verdict was
  `0 blocker / 0 major / 0 minor`. The candidate changed only the three R4 ProjectControl paths and introduced no
  authority, semantic or protected-input drift.
- The no-`.git` retained tree contains 65 regular files with the required `AGENTS.md` -> `STATUS.md` -> `plans/README.md`
  -> active plan -> selected r24 reader chain. Its Markdown set has 33 files, 47 local links and zero dangling targets;
  current and no-Git r24 accepted-consumption, TF00 F1, F2A, F2B1, F2B2, F2B3 and F3B1 verification passed, with no
  service or workflow started. The F3B1 subprocess checks used the documented escalated local permission.
- R4 and RC00 are accepted as Repository maintenance. The retained active tree is self-contained for current meaning,
  selected r24 input, TF00 state, open risks and next-step order without Git. TF00 F3B2 remains un派发 and requires its
  own three-path ProjectControl freeze; BP05 remains `planned` pending a TF00 accepted report.

### R1 current entry 与稳定文档收敛

- 在不修改 `spec/**` 的前提下，稳定文档不再把 `spec/blueprint/` 根的 historical revision-0002
  materialization 作为默认入口；该根在 R2 前继续只读保留。current authority 仍只来自显式选择的 r24 package
  + trusted AcceptanceRecord tuple。
- R1 改写的 `README.md`、`docs/TERMINOLOGY.md` 与同步状态文字只表达当前入口、当前输入、开放风险和后继计划；
  `STATUS.md` 与 `plans/README.md` 中已有的历史 ProjectControl 流水保留到 R3 收敛，不在 R1 新增或复制历史
  candidate/review/closeout 流水或整套历史 Digest。
- 不在原历史 identity 上修补 canonical bytes；路径角色变化必须通过显式删除/新增 diff 表达，并保持 Git
  provenance 可恢复。

### R2 historical Blueprint package 退出 active tree (after R3)

- 在 R3 closeout 证明没有残留 historical-plan links 后，且 R0 仍证明零 current consumer，先处理 immutable unaccepted Candidates，再处理已被 standalone r24
  取代的 historical accepted predecessors；current r24 package、record、verifier 与 trusted tuple 永远不在
  removal allowlist。
- 是否仅依赖 Git history、增加 tag、archive branch 或独立 release bundle，必须由 repository owner 在 R0
  结果后另行授权；未经授权不创建或 push tag/branch/archive。
- 删除 historical tracked paths 只改变 active Repository presentation，不改变其历史内容、旧 identity、旧
  verdict 或 r24 architecture meaning，也不声称历史从未存在。

### R3 historical ProjectControl 收敛 (before R2)

- R3 必须先证明其待删除的 closed plans 不再被 current links 消费，再将 closed BP00-BP04 plan/proposal 流水退出
  默认 active plan set；保留 `AGENTS.md`、当前计划索引、TF00、BP05、RC00 和仍未关闭风险所需内容。
- 删除前先同步保留的 `plans/README.md`，移除指向 15 个待删除计划的表格条目/链接；再删除 exact plan paths，
  并验证无 dangling links。`STATUS.md` 只在 R3 明确需要时收敛历史 ProjectControl 流水；历史 finding 与 exact
  commit/review sequence 留给 Git provenance。

### R4 self-contained closeout

- 从无 `.git` 临时 export 验证 current tracked set；reader 只按 `AGENTS.md` -> `STATUS.md` ->
  `plans/README.md` -> active plan -> selected r24 package 即可继续工作。
- 对 exact cleanup candidate 做未参与修改者独立审查；只有 `0 blocker / 0 major / 0 minor`、全部 current/no-Git
  验证通过且无 current consumer 漂移，RC00 才可 `accepted`，随后才恢复 TF00 F3B2 dispatch。

## Non-goals

- 不修改 current r24 canonical bytes、ADR payload、AcceptanceRecord、trusted tuple 或 architecture semantics。
- 不修改、重跑、重新解释或删除 TF00 F1-F3B1 code、lock、observation、result、fixture 或 disposition。
- 不创建 Blueprint successor、Contract、Application、Module、Gate/Evidence、技术选型或成熟度结论。
- 不重写 Git history，不使用 force push，不把历史删除解释为 acceptance 撤销或旧 verdict 失效。
- 不因 Hash 数量直接删除内容；只有 R0 证明 `historical_repository_only` 且验证闭合的 exact path 才可进入后继
  removal allowlist。

## 所有权边界

- R0 writer：仅本计划、`plans/README.md`、`STATUS.md`。
- R1-R3 writer：必须由 R0 后继 ProjectControl 冻结 exact path allowlist；默认所有 `spec/**`、
  `feasibility/**`、历史 plans 与稳定文档均只读。
- current r24 package、`feasibility/tf00/**`、Contract/Application/Module/Gate/Evidence 路径在全部 RC00 单元中
  保持只读。
- RC00 与 TF00 共享 `STATUS.md`/`plans/README.md` ownership；同一时刻只能有一个 writer。RC00 writer 活跃时
  不派发 F3B2，F3B2 writer 活跃时不执行 RC00。

## 验证

- branch/HEAD、working/staged/untracked、exact allowlist、regular file、UTF-8/LF/final-LF、本地链接、secret
  与 `git diff --check`。
- r24 package-local strict accepted-consumption、错误 tuple/record/package bytes fail-closed 与无 Git export。
- TF00 F1 baseline、F2 current verifiers/results、F3 current runtime verifier和适用测试；不得通过删除历史 fixture
  或放宽 verifier 获得通过。
- 删除前后的 current path dependency graph、tracked file set 与 Markdown link comparison；任何 dangling link、
  fallback 到 historical path 或目录扫描均失败。
- 无 Git export 中必须仍能识别 current r24 exact identity/Digest/record tuple、TF00 当前状态、开放风险、下一步
  RC00/TF00/BP05 顺序和所有 active validation entry。
- R1-R4 exact candidate 需要未参与修改者独立审查，覆盖 current meaning、authority、recoverability、TF00
  reproducibility、误删和跨电脑续作。

## 停止条件

- 任一 current reader、verifier、test、link、TF00 后继单元或 BP05 input 实际读取待退出路径。
- current 项目含义、r24 selection/acceptance、TF00 state、开放风险或下一步必须依赖 Git history 才能理解。
- 需要修改 current r24/TF00 bytes、放宽 fail-closed、重写历史或把 Repository cleanup 变成 Blueprint 决定。
- historical accepted/unaccepted 身份、verdict 或可恢复位置无法区分，标准 clone 无法按记录恢复所需历史。
- worktree 漂移、超出 allowlist、链接/编码/验证失败、独立 review 非 `0/0/0` 或 cleanup 与 F3B2 writer 重叠。

## Rollback

未提交单元只撤销该单元 exact allowlist。已提交删除或入口变化使用显式后继 Commit 恢复，不 amend、reset 或
重写共享历史。已 push 的 cleanup 若需恢复，使用新的恢复 Commit；Git/tag/archive 外部操作必须遵守单独授权。

## 偏差与剩余风险

- active tree 收敛提高默认可读性，但会降低无需 Git history 时浏览旧 Candidate 的便利；这正是 current meaning
  与 historical provenance 的有意分离。
- 历史 package 可能被尚未发现的脚本、人工流程或未来计划引用；因此 R0 必须先形成精确 dependency inventory，
  不允许按目录年龄或 Hash 数量猜测删除。
- full clone 可恢复历史不等于 shallow/export 用户可直接浏览历史；若项目需要离线历史审计，必须另行授权并
  设计 archive/release，而不是继续把全部历史放在默认工作树。
- 本计划不预判 R2 必须删除全部历史；任何无法证明 `historical_repository_only` 的路径继续保留并记录原因。
