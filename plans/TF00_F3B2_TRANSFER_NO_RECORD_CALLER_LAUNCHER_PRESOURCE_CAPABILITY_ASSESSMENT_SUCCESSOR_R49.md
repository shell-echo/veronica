# TF00 F3B2 transfer no-record caller launcher pre-source capability assessment successor r49

## 状态

`in_progress`。当前唯一 tuple 是
`{r49, in_progress, plan_review, four-path-plan-ProjectControl}`。repository owner 已授权本轮仅写四个
ProjectControl reader；尚无 independent exact-plan review，因而本计划不是 `ready` 或 `accepted`，也不授权
dependency retrieval、source/harness、compile/import/execute/tests、runtime、network、acquisition、retry、F3B3、
BP05、Commit 或 push。

Accepted r48 继续是唯一 accepted current launcher ProjectControl predecessor。r49 不修补或重解释 r48；它只评估
r48 明确保持 unavailable/未证明的完整 pre-source capability bundle，并允许 `remain-blocked` 成为有效结论。

## 问题与已知边界

- r48 已关闭 public-result schema、pipe-03 transport/cleanup separation、owner-scoped projection 与 caller-final
  merge，但没有创建 accepted active launcher、source、harness、bootstrap、manifest 或其十个 future Digests。
- accepted r24 `verify_candidate()` 的 unchanged API 接受 root path，并进行 13 次内部 path-based reads：第一次
  README、11 个 canonical members 和第二次 DECISIONS。当前 accepted inputs 没有 pre-armed descriptor receipt
  或 already-authenticated byte adapter，不能把这些读取的 syscall-return/registration windows 误记为已关闭。
- r48 因而在 `pre48_prefix_complete` 后、unit 48 和 verifier call 前固定
  `r24-verification-capability=unavailable-current-accepted-inputs`。当前 reachable branches 均不得进入 phase 3，
  `final_result` 为 null，不能产生 public output。
- descriptor execution primitive、kernel-loaded-image byte binding 与 cross-process system-wide monotonic cutoff
  在 r48 中只是 declarative requirements，不是已建立的平台能力。pathname exec、descriptor exec 后再 recheck、
  单进程时钟近似或 candidate 自报 receipt 都不能替代这些证明。
- F3B2 继续 `blocked`，历史 no-record cause 继续为 `unknown`；既有 retry authorization 已耗尽，F3B3 与 BP05
  均没有 writer。本 assessment 不把 Repository acceptance 提升为 Blueprint、Contract、Application、Gate/Evidence、
  feasibility disposition、technology selection 或 maturity。

上述事实证明当前 capability 不可用，但不证明任一特定 OS、runtime、library 或 custom approach 必然可行或
不可能。r49 的职责是以有限、可停止的比较把该 unknown 收敛为 `feasible`、`infeasible` 或 `unknown`，而不是先写
实现再反推权威。

## 评估问题与完整 bundle

r49 只回答一个问题：在 current accepted r24/r30/r26/r48 semantics 不被原位修改、降低或替代的前提下，是否有
一个可版本锁定、可审查、可退出的 candidate direction，能同时证明以下四项 required capabilities？

| Capability | 必须证明的最小性质 | 不足以通过的替代 |
|---|---|---|
| `prearmed-acquisition-registration` | 每个适用 acquisition 在 syscall 成功返回后、任何 signal/exception/cleanup 可介入前，已进入唯一 generation/owner/deadline/cleanup ledger；partial state 仍可 fail closed | Python callback、事后枚举、异常文本、finally 中补登记 |
| `r24-internal-read-governance` | unchanged r24 verifier 的全部 13 次读取均绑定同一 authenticated package identity 和 exact bytes，覆盖第一次 README、11 members、第二次 DECISIONS 及重复读取一致性 | 只验证外层 root、只计算预先 Digest、增加 site name、运行后 path recheck |
| `kernel-loaded-image-binding` | launcher 能证明 kernel 实际加载的 executable image 与 caller 已认证 exact bytes/identity 相同，且 proof 不依赖 pathname 在验证后保持不变 | pathname exec、open 后 path exec、descriptor exec 后再 hash、child self-report |
| `cross-process-monotonic-cutoff` | caller、supervisor 及适用 child 对同一 absolute cutoff 的比较具有已证明的同域、顺序和不可延长语义 | wall clock、进程相对 timeout 拼接、日志 timestamp、每步重新分配 budget |

四项是原子 go/no-go bundle。`feasible` 要求四项全部通过；一项 `unknown`、`infeasible`、依赖未闭合或 authority
route 不明确，整体只能 `remain-blocked`。不得把多个局部 positive 拼成 success-capable launch authority。

## 候选路径比较

候选名称是 ProjectControl assessment labels，不是公共 Schema、依赖选择或兼容承诺。assessment execution 必须先
核实 exact target environment，再用 primary sources 把具体机制映射到下表；未核实前所有 applicability 均为
`unknown`。

| Candidate | 要评估的机制 | 预期优势 | 必须排除的缺口 | 当前 eligibility/knowledge |
|---|---|---|---|---|
| `C0-retain-blocked` | 不增加 dependency 或实现，保留 r48 fail-closed guard | 无新供应链、运行和 authority 风险；始终可回滚 | 不提供 success-capable path | `applicable-baseline` |
| `C1-platform-native-containment` | target OS 官方支持的 immutable namespace/snapshot、descriptor/process launch、code identity 与 monotonic primitives 的可组合能力 | 可能减少第三方 dependency，并由 OS 强制一部分 identity/lifetime boundary | 必须证明 13 reads、registration window、实际 loaded image、signals/fork/exec 与同一 cutoff 全部闭合；单个 API 存在不等于 bundle 可行 | `unknown` |
| `C2-mature-runtime-or-library-adapter` | 受维护 runtime/library 提供的 already-authenticated bytes/descriptors、sandboxed read view 或 loaded-image attestation adapter | 可能复用已有错误处理、平台支持与维护机制 | 必须保持 r24 exact verification semantics，锁定 version/source/license/security/supply chain，并证明 framework-private object 不进入 Veronica authority | `unknown` |
| `C3-reviewed-exact-byte-verifier-route` | 新 verifier/adapter 只消费已认证 bytes/descriptors，并对 r24 canonical package 与 negative matrix 建立语义等价证明 | 可避免 r24 内部 pathname reopen | 若需要改变 accepted r24 helper identity、acceptance semantics 或 authority，必须返回 precise Blueprint owner；TF00 无权自行替代 verifier | `unknown` |
| `C4-custom-native-shim` | 自定义最小 native shim 同时承载 pre-armed acquisition、exact-byte verification handoff、image load receipt 与 cutoff handoff | 可针对未被成熟方案覆盖的窄缺口 | 只有 C1-C3 逐项证明不满足后才可保留；需独立 source/toolchain/ABI/license/security/supply-chain/upgrade/exit review，且复杂度不能被拆成无界 successor 链 | `not-yet-eligible` |

C1-C3 必须优先于 C4。不能因候选名称听起来接近需求就视为 mature 或 applicable；必须有目标版本的官方
documentation、规范、upstream source/tests 和安全维护证据。若成熟候选只能覆盖 bundle 的一部分，assessment 必须
记录未覆盖项和 Adapter boundary，而不是隐式交给 custom code。

## 有限 assessment inventory

- target environment 恰为一个冻结的 OS product/version/build、architecture 与 CPython implementation/version
  组合；本计划不同时评估第二个平台或可移植性矩阵。
- concrete records 上限为七条：C0 恰一条；C1 最多两条 platform-native compositions；C2 最多两条 mature
  runtime/library adapters；C3 最多一条 exact-byte verifier authority route；C4 最多一条，并且只有 C1-C3 的
  完整缺口已记录后才进入。
- 每条 concrete record 最多引用八个 primary-source identities；同一 source 可被多条 record 复用而不重复计数。
  source identity 必须足以定位 exact revision/version，不以摘录字数、搜索结果数或重复 mirror 增加证据权重。
- 达到任一上限而仍无法关闭 exact requirement 时，该 capability/candidate 记为 `unknown`，整体
  `remain-blocked`。扩大环境、candidate 或 source inventory 属于 Scope 实质变化，必须停止并先重审计划，不能在
  assessment execution 中静默扩张。

## 证据与判定记录

assessment execution 后，每个 concrete candidate 必须形成一条
`R49CandidateAssessment=(candidate_id,mechanism_identity,target_environment,capabilities,primary_sources,
version,source_origin,license,security_posture,supply_chain,upgrade_exit,authority_route,validation_route,
operational_cost,residual_unknowns,decision)`。这是 plan-owned comparison record，不是 Contract 或 platform fact。

- `target_environment` 至少固定 OS product/version/build、architecture、CPython implementation/version、process
  model 与适用 filesystem assumptions；不能从开发机单点事实外推其他环境。
- `primary_sources` 只接受适用标准、OS/runtime 官方文档、对应版本 upstream source/tests、正式 release/security
  advisory 与许可证文本。博客、搜索摘要、issue 评论和模型推测只能作为 locator，不能单独支持结论。
- `source_origin` 与 `supply_chain` 必须区分规范 Revision、SDK/library Revision、source release、binary/toolchain
  provenance 和 transitive dependency；不能用 package version 代替协议或实现 Revision。
- `authority_route` 只能是 `tf00-technical-successor-eligible`、`blueprint-successor-required`、
  `external-dependency-review-required` 或 `remain-blocked`。需要改变 r24 accepted semantics、canonical members、
  verifier authority 或 Blueprint obligation 的 candidate 必须选 `blueprint-successor-required`，r49 不得修补。
- `decision` 只能是 `feasible`、`infeasible` 或 `unknown`。缺 source、版本、许可证、安全、供应链、upgrade/exit、
  exact negative proof 或任一 bundle capability 时必须是 `unknown`，不能降格为 conditional pass。

只有一条 candidate 同时满足完整 bundle、dependency review 和无 Blueprint authority gap 时，r49 才可建议一个
`tf00-technical-successor-eligible` direction。该建议仍不授权技术 writer 或 dependency adoption。若没有，则接受
`C0-retain-blocked`，记录 no-go，并停止继续拆分局部 schema successor。

## Scope

1. 冻结上述四项 capability bundle、候选集合、证据字段、优先顺序、authority routing 和 exact go/no-go rule。
2. 在 plan 通过 independent exact-plan review 且 repository owner 另行授权后，只读核对 target OS/runtime 的
   primary sources，比较 C1-C3；仅在其明确缺口已记录后评估 C4。
3. 将每个 concrete candidate 的覆盖、失败、成本、dependency posture 和 remaining unknowns 写回本计划及三个
   current readers，并给出唯一整体结论：`technical-successor-eligible` 或 `remain-blocked`。
4. 若结论为 `remain-blocked`，明确 F3B2/F3B3、TF00 report 与 BP05 均继续 blocked，并把后继选择限于另一项
   mature technology candidate 或 precise upstream Blueprint owner；不为获得 positive result 而继续新增只关闭
   单一字段的 launcher plan。

## Non-goals

- 当前 `plan_review` 不访问网络、不下载或安装 dependency、不运行 source、Python、compiler、tests、prototype、
  process、service、worker、workflow、T2/T3 或任何 acquisition；不创建 scratch、observation、report 或 runtime evidence。
- 不创建或修改 `feasibility/**`、`spec/**`、`modules/**`、accepted r24/r30/r26/r48 bytes、rejected r31-r47 provenance、
  existing untracked files、lock、URL、Digest、deadline、retry policy 或 environment。
- 不把 source review、文档声称、code signing、hash equality、open descriptor、sandbox presence 或 monotonic API
  availability 单独提升为 loaded-image、complete acquisition、security、reliability 或 production proof。
- 不选择 dependency、批准 license/security/supply chain、不形成 public API/Contract/Gate/Evidence，不授权 technical
  dispatch、local Commit、push、network retry、F3B3 或 BP05。
- 不假设 success 必须可达。`infeasible` 或 `unknown` 后保持 blocked 是合格结果，不需要用 custom implementation
  消除负面结论。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、本计划与
  `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`。
- accepted r48 public-result schema closure plan；accepted r30/r26 ProjectControl semantics；current selected accepted
  r24 Blueprint package，Blueprint Digest
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`。它们全部只读。
- r48 明确冻结的 13-read verifier boundary、`pre48_prefix_complete` guard、130-site/83-receipt/17-pipe/209-cutoff
  declarative bounds 和 current unreachable-success conclusion。r49 只引用这些 accepted constraints，不重新拥有。
- `docs/REFERENCES.md` 只作为候选 locator，不是 authority、selection 或 dependency admission。外部项目、当前机器
  API 和既有资料只能作为非权威只读 evidence candidate，不能成为 Veronica 架构事实。
- r31-r47 全部是 rejected/excluded/non-input；其中 untracked files 无 link/presence requirement，也不得被 r49
  消费、修改、删除、暂存或误报为 current dependency。

## 所有权边界与阶段

当前 writer allowlist 恰为：

- `plans/TF00_F3B2_TRANSFER_NO_RECORD_CALLER_LAUNCHER_PRESOURCE_CAPABILITY_ASSESSMENT_SUCCESSOR_R49.md`
- `plans/README.md`
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`
- `STATUS.md`

同一边界只有一个 writer。所有其他 tracked/untracked paths 均只读。当前 execution baseline 在任务上下文临时锁定
于开始写入前无 tracked/index drift 的 HEAD；Git identity、Commit chain 和命令记录不进入本计划的长期 authority。

| Phase | 允许动作 | 进入条件 | 退出条件 |
|---|---|---|---|
| `plan_review` | 仅四 reader content-first 写入与静态检查 | owner 已授权本轮 plan-only writer | exact four-path candidate 冻结并接受 independent `0/0/0` review |
| `assessment_execution` | 只读收集 primary sources，并仅在四 reader 内写 comparison records | plan review=`0/0/0`；owner 对 exact source/network boundary 另行授权 | bounded inventory 内所有适用记录与 bundle matrix 完整；无 install/execute/prototype |
| `assessment_review` | 未参与 assessment 写入者对 frozen four-path candidate 做 exact review | evidence identities、target environment、decision matrix 均冻结 | verdict=`0/0/0`；任何 finding 整体拒绝当前 candidate |
| `accepted_closeout` | 四 reader 同步最终 tuple、静态 staged checks、经另行授权的一次 local Commit 与 exact-Commit review | assessment review=`0/0/0` 且 owner 明确授权 closeout | exact-Commit review=`0/0/0` 后 assessment 结论生效；不自动授权技术工作 |

当前只处于 `plan_review`。后续 phase、外部只读 network、Commit 和技术工作都没有被本轮授权隐式获得。

## 验证

### 当前 plan candidate

- `git diff --check` 与新计划的 no-index check；working candidate 恰为三个 tracked reader 修改加一个 untracked
  new plan，empty index，无其他 tracked drift；existing untracked paths 不属于 allowlist 且 writer 未触碰。
- 四 reader 中恰有一个 active tuple，且完全等于
  `{r49, in_progress, plan_review, four-path-plan-ProjectControl}`；r48 在每个 reader 中保持 accepted predecessor，
  r31-r47 保持 rejected/excluded/non-input。
- 新 plan link 从 `plans/README.md`、TF00 主计划和 `STATUS.md` 可解析；regular UTF-8/LF、final LF、无 symlink、
  无 secret、无 Git Commit/Parent 作为 durable project input。
- 逐项核对本计划含 Scope、Non-goals、适用权威输入、状态/阶段、ownership、validation、stop conditions、Rollback、
  deviation 和 remaining risks；候选比较同时包含 retain-blocked、mature/platform、mature/runtime-library、
  exact-byte verifier route 与 custom route。

### 后继 assessment candidate

- 每个 concrete candidate 对四项 capability 各有 `pass`、`fail` 或 `unknown` 及 primary-source citation；没有空白、
  聚合跳跃或 representative-only positive claim。
- 逐项负向检查 signal/exception 介入 acquisition-return/register gap、first/second read drift、symlink/rename/hardlink/
  mount or namespace replacement、descriptor/path ABA、loaded-image mismatch、child self-report forgery、clock-domain
  mismatch、deadline extension、unsupported OS/architecture、license/security/advisory/source unavailable 和 dependency exit。
- 对 C1-C4 记录 exact version、source、license 或 existing-platform disposition、security、upgrade/exit、transitive
  dependency 与 Adapter boundary；framework/private identity 不进入 Application-facing Contract 或平台事实。
- `technical-successor-eligible` 只在四项 bundle 全 pass 且 authority/dependency route closed 时出现一次；其余任何
  组合都机械导出 `remain-blocked`。结论不创建 source、执行授权或 maturity claim。

## 停止条件

- current reader、accepted input、Scope、Non-goals、candidate set、evidence rule、writer allowlist 或 target environment
  实质漂移；先停止并更新计划，旧 review/evidence 不得覆盖新输入。
- 当前 `plan_review` 出现 network、dependency retrieval/install、Python/compiler/tests、prototype、runtime/process、
  scratch、source/harness 或 allowlist 外写入；立即停止并保留可审查 diff。
- 任一 candidate 依赖修改 accepted r24/r30/r26/r48 semantics、用 TF00 发明 Blueprint authority、用 framework private
  object 形成平台事实，或未完成 version/source/license/security/supply-chain/upgrade-exit review；不得判为 feasible。
- 任一 bundle capability 为 `unknown`/`fail`，或只能用 pathname recheck、self-report、日志、异常文本、wall clock、
  representative test、单环境未锁定观察证明；整体必须 `remain-blocked`。
- plan、assessment 或 exact-Commit review 出现任一非零 finding；当前 candidate 整体拒绝，不 amend、不原位修复，
  需要 distinct indexed successor。该规则不能被用来制造无界局部 closure；没有完整 bundle direction 时应接受 no-go。
- 任何外部副作用未收敛、evidence identity 无效或 upstream drift 未关闭；F3B2/F3B3/BP05 继续停止。

## Rollback

提交前 rollback 只限本计划的 exact four-path diff，不触碰 existing untracked/rejected provenance。任何 local Commit
仍需 repository owner 另行明确授权。已提交或已被后继消费的错误 ProjectControl 使用新的 indexed successor 修正，
不 amend、不重写共享历史、不修改 accepted r48 或其他 immutable inputs。未通过 review 的 r49 不授权恢复 runtime。

## 偏差与剩余风险

- 当前阶段没有读取 target OS/runtime 的外部 primary sources，也没有执行 probe；因此 C1-C3 保持 `unknown`，
  C4 保持 `not-yet-eligible`。这是计划候选，不是 capability assessment verdict。
- exact loaded-image attestation、pre-armed acquisition 和跨进程 cutoff 可能需要 privileged/native mechanisms，带来
  toolchain、ABI、签名、entitlement、sandbox、部署、运维与 portability 成本；这些成本不能由静态 API presence 隐去。
- 新 exact-byte verifier route 可能触及 accepted r24 helper/acceptance authority。若语义等价和 ownership 不能在
  TF00 边界内证明，唯一合法路由是返回 precise Blueprint owner，而不是在 feasibility harness 内复制规范。
- target-specific positive result不能外推其他 OS、architecture、filesystem 或 CPython revision；negative result 也只
  对冻结环境和候选集合成立。
- 即使完整 bundle 后续可行，也只允许规划新的 technical dispatch；它不解释历史 no-record cause，不恢复已耗尽
  retry，不形成 TF00 report、BP05 input 或生产成熟度。
- 如果没有 candidate 关闭完整 bundle，继续追加只修一个字段的 launcher successor 会增加审查成本而不改变可达性。
  r49 因而把 `remain-blocked` 作为首等结束状态；TF00 report 与 BP05 继续 blocked，后继只能比较另一成熟技术候选
  或返回 precise upstream Blueprint owner，而不是追求预设成功。
