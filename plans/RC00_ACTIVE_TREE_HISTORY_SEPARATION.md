# RC00 当前权威工作树与历史资产分离

## 状态

`planned`。当前无 writer。TF00 F3B1 已闭合、F3B2 尚未派发；RC00 推荐在下一台电脑先执行只读 R0
readiness，证明 current r24、TF00 与稳定文档对历史路径的实际依赖，再由 repository owner 决定是先完成
cleanup，还是恢复 TF00 F3B2。R0 本身不删除、移动或改写任何历史资产。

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

### R1 current entry 与稳定文档收敛

- 在独立派发和 exact allowlist 下，把 `spec/blueprint/` 根从容易误读的 historical revision-0002
  materialization 收敛为非权威 current-selection/navigation 入口；current authority 仍只来自显式选择的 r24
  package + trusted AcceptanceRecord tuple。
- `README.md`、`STATUS.md`、`docs/**` 与 `plans/README.md` 只保留当前状态、当前输入、开放风险和后继计划，
  不复制可由 Git 恢复的 candidate/review/closeout 流水或整套历史 Digest。
- 不在原历史 identity 上修补 canonical bytes；路径角色变化必须通过显式删除/新增 diff 表达，并保持 Git
  provenance 可恢复。

### R2 historical Blueprint package 退出 active tree

- 在 R0 证明零 current consumer 后，先处理 immutable unaccepted Candidates，再处理已被 standalone r24
  取代的 historical accepted predecessors；current r24 package、record、verifier 与 trusted tuple 永远不在
  removal allowlist。
- 是否仅依赖 Git history、增加 tag、archive branch 或独立 release bundle，必须由 repository owner 在 R0
  结果后另行授权；未经授权不创建或 push tag/branch/archive。
- 删除 historical tracked paths 只改变 active Repository presentation，不改变其历史内容、旧 identity、旧
  verdict 或 r24 architecture meaning，也不声称历史从未存在。

### R3 historical ProjectControl 收敛

- 只在证明不被 current plan、link 或 verifier 消费后，将 closed BP00-BP04 plan/proposal 流水退出默认 active
  plan set；保留 `AGENTS.md`、当前计划索引、TF00、BP05、RC00 和仍未关闭风险所需内容。
- `STATUS.md` 只保留 current selected r24、TF00 current unit、RC00/BP05 状态、开放风险和下一步；历史 finding
  与 exact commit/review sequence 留给 Git provenance。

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
