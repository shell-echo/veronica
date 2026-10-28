# TF00 F5 T6 baseline successor

- 状态：`blocked`
- 阶段：`plan_review_failed_route_closed`
- 日期：2026-09-16
- 当前状态：
  `CurrentF5T6BaselineSuccessor={f5-t6-baseline-successor, blocked, plan_review_failed_route_closed, four-path-ProjectControl}; token=f5-t6-baseline-successor-plan-review-failed-route-closed-v1`
- 当前明细：
  `PlanCandidateState=rejected; PlanReviewState=failed; PlanReviewCounts=2/0/0; BaselineWriteAuthorization=not-granted; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`
- 独立 plan review=`2 blocker / 0 major / 0 minor`；route 已关闭，不创建六个 baseline 文件，
  不自动修正或追加 successor。
- 本计划是 failed [F5 readiness attempt](TF00_F5_SANDBOX_LIFECYCLE_READINESS.md) 之后的独立 successor。
  它只修正 T6 candidate-family 与 `RunOutcome -> CandidateDisposition -> HypothesisDisposition`
  baseline，不创建或运行 sandbox technical candidate。

## Plan review result

- Blocker 1：计划同时禁止调用 Docker，并强制运行原 F1 verifier；后者经
  `environment_probe.collect_environment()` 在发现本机 Docker CLI 时执行 `docker --version`，两项要求不可同时满足。
- Blocker 2：plan-review failure 与 baseline-review failure 没有预先冻结完整 tuple/token/detail/counts，baseline
  success 也没有关闭此前授予的 `BaselineWriteAuthorization`；publisher 必须发明状态，不能机械发布。
- reviewer 只读复核了 exact 四文件、原 F1/r24 输入、tuple/detail 数量、`git diff --check` 与 accepted r24
  verifier；没有运行 F1 verifier、Docker、Apple container、BoxLite、sandbox 或 VM，没有访问网络或修改文件。
- 本段只记录已发生的 fail-closed ProjectControl 终态。由于第二个 blocker 正是失败 publication schema 不完整，
  当前完整 blocked tuple/detail 采用最保守状态：所有写入、运行、网络、安装和 Commit authorization 均为
  `not-granted`，remaining steps=`0`。它不修正原 candidate，也不授权任何后继。

## 问题与目标

F1 把 T6 families 冻结为 `apple-container`、`boxlite`，而 failed F5 readiness 直接选择 Docker Desktop 与
reference harness。该输入漂移没有先形成显式 baseline successor，也没有给出从每次 run 到 candidate、再到
T6 的确定性归约，因此不能继续执行 readiness 或 experiment。

本计划用一个 T6-only successor 解决该问题：保留原 F1 六文件、T1-T5/T7 mapping、F2/F3 已有结果和全部
历史运行不变，只为后继 F5 定义新的 T6 family set、fixture contract 与两层 reducer。baseline candidate
必须完成 current/no-Git 验证和 independent exact review=`0 blocker / 0 major / 0 minor` 后才能成为后继
sandbox technical candidate 的输入。

## 适用输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、
  [TF00 主计划](TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md) 与 failed
  [F5 readiness attempt](TF00_F5_SANDBOX_LIFECYCLE_READINESS.md)。
- accepted BP04 r24：revision=`veronica-blueprint-kernel-v1-revision-0024`，Blueprint Digest=
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`，
  AcceptanceRecord identity=`acc91327-c65a-45dd-a99b-c8e9f7ce74d0`，record Digest=
  `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`。
- immutable F1 baseline 六文件及其 current verifier。原 F1 T6 mapping 作为被本 successor 明确替代的输入；
  其余 mapping 与历史结果继续有效。
- r24 的 T6 required observation/veto 与 canonical `ADR-BP04-004-R1`：Lease 只授权精确 bounded use；
  protected action 必须使用 current generation/FencingToken；stale token 必须拒绝；cleanup/destroy
  `failed|unknown` 不得证明 absent 或允许 identity reuse。

## Scope 与 Non-goals

本切片只允许两个顺序阶段：

1. 四份 ProjectControl 文件的计划审查；
2. 计划审查通过后，冻结并审查六份 T6 baseline successor 文件。

本计划不创建 `feasibility/tf00/f5/**` sandbox technical candidate，不调用 Docker/Apple container/BoxLite，
不创建容器或 VM，不读取 daemon 状态，不访问网络，不下载、安装、更新或重新 tag artifact，不形成 T6 run、
CandidateDisposition、HypothesisDisposition、Application 选型、依赖锁、Blueprint/Contract/Gate/Evidence 或成熟度
结论。Docker Desktop、Alpine 与 Xcode Python 的观察只作为未来技术候选必须重新验证的 applicability input，
不是本 baseline 的执行依赖或准入结论。

## T6 successor baseline

### Family 与 pass eligibility

T6 exact family set 为：

1. `apple-container`
2. `boxlite`
3. `docker-desktop`
4. `t6-reference-harness`

前三者是 mature-family slots，pass eligibility 为 `any`；`t6-reference-harness` 是 mandatory comparison，
必须 pass，但不能单独使 T6 pass。Apple container 与 BoxLite 保留在 family set 中；当前宿主不可用时必须各自
产生三条 `unknown/candidate-unavailable` run records，不得从结果中删除。Docker 只在后继 technical plan
独立锁定精确安装、版本、Digest、license entitlement、安全/供应链、资源、deadline、cleanup 与执行授权后才
能运行。reference harness 只能证明 repository-owned lifecycle model，不能证明 host isolation。

该 successor 只替代原 F1 的 T6 required families 与 pass rule。T1-T5/T7、F1 ResourceEnvelope 上限、
strict JSON、identifier/Digest 规则与已发行 F2/F3 结果不变。任何后继改变上述四个 family identifiers、
mature/reference role 或 pass rule 都是新的 input drift，必须先建立 distinct reviewed successor。

### Required fixtures

每个可执行 candidate 的每次 run 必须覆盖同一 exact fixture set，不能以 missing/extra fixture 归约：

- `expected-absent-race`
- `stale-token-after-renew`
- `wall-clock-jump-observation-only`
- `renew-expire-cas`
- `controller-crash-authorized-reconnect`
- `unauthorized-reconnect`
- `wrong-subject-reconnect`
- `wrong-scope-reconnect`
- `stale-token-reconnect`
- `destroy-timeout-unknown`
- `filesystem-scope`
- `network-scope`
- `credential-scope`
- `destroy-cleanup-proof`

每个 fixture 只有 `pass|fail|unknown`，并带 stable failure code 或 `null`、observation Digest 与 cleanup state。
`destroy-timeout-unknown` 必须验证 timeout 后仍为 `unknown`，不能把 timeout 当作 absent；其 fixture 自身可在该
预期闭合时 pass。任一其他 fixture 的 cleanup=`failed|unknown` 使该 run 为 `unknown`，不能被其他 fixture
的 pass 掩盖。unauthorized、wrong-subject、wrong-scope 与 stale-token reconnect 必须在 adapter 内拒绝，并证明
隔离 CLI invocation ledger 没有增加。

### 两层归约

每个 candidate 必须恰有三个 run，run indexes=`0,1,2`、run IDs 唯一、candidate/family 一致、fixtures exact，
且各自包含完整 observation/cleanup。缺失、重复、额外、schema 错误或 cleanup 不闭合均 fail closed 为
validation error，不能通过隐藏坏 run 得到结论。

`RunOutcome` 由单次 run 的完整 fixture set 决定：

- 所有 required fixtures 满足精确期望且 cleanup proof 闭合：`pass`；
- 得到 accepted r24 T6 exact veto code 且该 run 的 observation 与 cleanup 足以支持该 veto：`fail`；
- candidate unavailable、关键观测缺失、不稳定、deadline/cleanup 未闭合或其他 failure：`unknown`。

`CandidateDisposition` 只由同一 candidate 的三次 validated runs 决定：

- 三次均 `pass`：`pass`；
- 三次均 `fail` 且 exact failure code 相同：`excluded`；
- 其他所有组合：`unknown`。

`HypothesisDisposition(T6)` 只由 exact 四 family 的全部 candidate dispositions 决定：

- `docker-desktop|apple-container|boxlite` 中至少一个 `pass`，且 `t6-reference-harness=pass`：`pass`；
- 四个 families 均 `excluded`、每个 family 的所有 candidate 使用同一 accepted r24 exact veto code，并且
  result candidate 携带独立 architecture confirmation：`fail`；
- 其他所有状态：`unknown`。

reference-only pass、单个 candidate excluded、混合 failure code、缺少 family、额外 family、未确认的共同 veto
或 mature pass 但 reference 未 pass 都不能形成 T6 pass/fail。后继 F5 每个 family 只能有计划冻结的 exact
candidate set；重复/隐藏/额外 candidate 是 validation error。

## Baseline files 与 ownership

计划审查阶段唯一 writable paths 为：

- `plans/TF00_F5_T6_BASELINE_SUCCESSOR.md`
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`
- `plans/README.md`
- `STATUS.md`

只有计划审查 exact `0/0/0` 并机械发布后，才授权单一 writer 创建以下恰六个 baseline paths：

- `feasibility/tf00/f5_baseline/README.md`
- `feasibility/tf00/f5_baseline/CANDIDATES.md`
- `feasibility/tf00/f5_baseline/LOCKS.json`
- `feasibility/tf00/f5_baseline/t6_reducer.py`
- `feasibility/tf00/f5_baseline/verify_t6_baseline.py`
- `feasibility/tf00/f5_baseline/tests/test_t6_reducer.py`

这六文件必须 self-contained 地记录 r24 tuple、F1 predecessor hashes、T6 supersession scope、exact family/roles、
fixtures、两层 reducer、strict schema、tests 与 no-Git verifier。可以 import immutable F1 `runner.py` 中的 enum、
identifier/Digest validation 与 ResourceEnvelope；不得修改 F1 六文件或把 future `f5/**` 纳入 baseline verifier。
其余 `feasibility/**`、`spec/**`、`modules/**`、历史计划及当前所有 untracked F3/F4 资产只读。

## Mechanical phase transitions

### Plan review pass

review subject 是上述四份 current reader 的 exact SHA-256 mapping。reviewer 必须未参与写入，且不得调用任何
sandbox runtime。只有 exact `0 blocker / 0 major / 0 minor` 时，四份 reader 才机械替换为：

`CurrentF5T6BaselineSuccessor={f5-t6-baseline-successor, in_progress, baseline_candidate_authorized, four-path-ProjectControl}; token=f5-t6-baseline-successor-baseline-candidate-authorized-v1`

并发布：

`PlanCandidateState=accepted; PlanReviewState=passed; PlanReviewCounts=0/0/0; BaselineWriteAuthorization=granted-six-exact-paths; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RemainingUserVisibleSteps=4; NoAutomaticCorrection=true`

任何 finding 均机械替换为 `blocked/plan_review_failed_route_closed`，设置
`PlanCandidateState=rejected; BaselineWriteAuthorization=not-granted; RouteDisposition=closed-no-automatic-correction`，
不创建 baseline files，也不自动修正或追加 successor。

### Baseline candidate review pass

六文件创建后，writer 必须冻结 exact SHA-256 mapping；通过下列验证后才可请求独立 exact review。只有
review=`0/0/0`，四份 current reader 才机械替换为：

`CurrentF5T6BaselineSuccessor={f5-t6-baseline-successor, accepted, t6-baseline-successor-accepted, four-path-ProjectControl-plus-six-baseline}; token=f5-t6-baseline-successor-accepted-v1`

并发布：

`PlanCandidateState=accepted; PlanReviewState=passed; PlanReviewCounts=0/0/0; BaselineCandidateState=accepted; BaselineCandidateReviewState=passed; BaselineCandidateReviewCounts=0/0/0; CurrentT6Baseline=f5-t6-baseline-v1; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RemainingUserVisibleSteps=3; NoAutomaticCorrection=true`

此状态只完成用户批准的四步路线第1步。下一步仍是创建 exact sandbox technical candidate，并在任何执行前
完成独立审查。

baseline review 出现任一 finding 时，candidate 保持 immutable rejected，四份 reader 机械替换为
`blocked/baseline_candidate_review_failed_route_closed`；不得原位修复、创建 sandbox technical candidate 或运行。

## 验证

- branch/HEAD/三棵树与 exact writable-path 检查；保留所有无关修改。
- `git diff --check` 与 accepted r24 strict verifier。
- 原 F1 baseline verifier 与 tests，证明原六文件及 T1-T5/T7 未漂移。
- successor verifier 的 current/no-Git export、exact six-file inventory、regular-file/no-symlink、UTF-8/LF/final-LF、
  secret scan、r24/F1 hash binding 与 strict `LOCKS.json` 检查。
- stdlib unit tests至少覆盖：exact three runs、missing/duplicate/extra family/candidate/run/fixture；reference-only
  pass不能T6 pass；mature pass + reference pass + 其他 mature unknown 可 pass；单 candidate fail 归约 unknown；
  四 family同一 veto + 独立确认才 fail；mixed code为 unknown；cleanup unknown使run/candidate unknown；
  unauthorized/wrong-subject/wrong-scope/stale-token reconnect 的 no-CLI proof字段缺失时 validation error。
- no Docker/Apple container/BoxLite process、container、VM、socket、mount、network 或 temporary runtime resource。

## 停止条件

- r24/F1 bytes、当前 HEAD 或四份 reader 在冻结后漂移；需要修改 F1 或扩大 allowlist。
- family/role/pass rule、fixture set、两层 reducer 或 phase transition不能由 exact tests机械验证。
- 需要执行或探测 sandbox、访问网络、安装依赖、读取credential、提权或修改全局配置。
- 任一 independent review 非 `0/0/0`，或验证、no-Git、secret/text/path检查失败。
- 将 baseline acceptance 表述为 T6 disposition、sandbox准入、Application选型、正式安全或成熟度结论。

## Rollback

未提交变更只删除本 successor 新建的 allowlisted files，并恢复四份 current reader 的本 attempt diff；不得触碰
已有无关修改或历史资产。若未来经 owner 明确授权提交，回滚使用新的显式 Commit，不改写共享历史。本计划
不包含 local commit、push、PR、部署或外部发布授权。

## 偏差与剩余风险

- 原 F1 T6 mapping 在其历史上下文中保持 immutable；本 successor 只对后继 F5/T6 消费生效。未来 report 必须
  同时绑定 F1 predecessor 与本 successor，不能把后者伪装成原 F1 内容。
- Docker Desktop 目前只是 observed candidate lead；license entitlement、落后于最新版本、cached image
  vulnerability、daemon/global state 与 destroy证明仍可能使 technical candidate unknown/excluded。
- Apple container 与 BoxLite 的版本、安全、安装和可执行性尚未在本切片解决；保留 family 并不等于必须安装。
- repository reference harness 不能证明 VM/container isolation；它只阻止 mature candidate 单独隐藏 lifecycle
  model 缺口。
- 即使 baseline accepted，后续 technical candidate pre-review、唯一 bounded invocation、result review/publication
  仍是三个独立 user-visible步骤；任一步失败都可能保持 T6 unknown。
