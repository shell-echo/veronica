# TF00 F5 T6 combined baseline delivery

- 状态：`accepted`
- 阶段：`t6-baseline-v1-accepted`
- 日期：2026-09-17
- 当前状态：
  `CurrentF5T6BaselineDelivery={f5-t6-baseline-delivery, accepted, t6-baseline-v1-accepted, four-path-ProjectControl-plus-six-baseline}; token=f5-t6-baseline-delivery-accepted-v1`
- 当前明细：
  `DeliveryInput=owner-authorized-combined-baseline-delivery; DeliveryCandidateState=accepted; ValidationState=passed; ValidationSummary=22-tests-plus-current-projection-r24-diff; CandidateReviewState=passed; CandidateReviewCounts=0/0/0; BaselineLocksSHA256=sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe; CurrentT6Baseline=f5-t6-baseline-v1; BaselineWriteAuthorization=consumed; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; ExternalScratchState=not-created; ReviewableDiffState=preserved; RouteDisposition=accepted-baseline-only; RemainingUserVisibleSteps=3; NoAutomaticCorrection=true`
- 独立 exact candidate review=`0 blocker / 0 major / 0 minor`；十文件 manifest=
  `sha256:d5f90d7dce46815163534dbf183d75b5b275a679432543486d0e257c9317c727`，无漂移。

## Scope 与目标

本计划把先前 plan-review chain 收敛为一次 combined delivery：计划先索引，然后单一 writer 创建六个 T6-only
baseline 文件、运行静态验证，并由未参与修改者一次审查 exact 四 current readers + 六 baseline files。根
`AGENTS.md` 要求先索引计划和对安全/可靠性候选做独立审查，但不要求独立 plan review；本切片不再增加 P0。

baseline 只替代后继 F5/T6 的 family set、fixture schema 与
`RunOutcome -> CandidateDisposition -> HypothesisDisposition` reducer。原 F1 六文件、T1-T5/T7、F2/F3 结果和
所有历史运行保持不变。

## 适用输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、
  [TF00 主计划](TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md) 与三个 failed T6 baseline plans。
- accepted BP04 r24 tuple：revision=`veronica-blueprint-kernel-v1-revision-0024`；Blueprint Digest=
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`；AcceptanceRecord=
  `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`；record Digest=
  `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`。
- immutable F1 exact SHA mapping记录在新 `LOCKS.json`；新 verifier 只读/stat/hash，不 import、compile、exec 或
  subprocess 原 F1，也不调用原 F1 verifier/tests/environment probe。

## Ownership 与 Non-goals

ProjectControl writable paths 恰为本计划、TF00主计划、`plans/README.md`、`STATUS.md`。baseline writable paths：

- `feasibility/tf00/f5_baseline_v1/README.md`
- `feasibility/tf00/f5_baseline_v1/CANDIDATES.md`
- `feasibility/tf00/f5_baseline_v1/LOCKS.json`
- `feasibility/tf00/f5_baseline_v1/t6_reducer.py`
- `feasibility/tf00/f5_baseline_v1/verify_t6_baseline.py`
- `feasibility/tf00/f5_baseline_v1/tests/test_t6_reducer.py`

其余路径只读。不得创建 external scratch/no-Git temp export，不调用或探测 Docker、Apple container、BoxLite、
sandbox/container/VM/daemon，不访问网络、安装/下载、读取credential、提权或修改宿主配置。不形成实际 run、
T6 disposition、Application选型/依赖锁、Blueprint/Contract/Gate/Evidence或成熟度结论。

## Frozen semantic boundary

- families exact：`apple-container`、`boxlite`、`docker-desktop`、`t6-reference-harness`。前三者是mature slots，
  pass mode=`any`；reference mandatory pass但不能单独使T6 pass。
- fixtures exact：expected-absent race、stale-token after renew、wall-clock jump observation-only、renew/expire CAS、
  authorized reconnect、四种unauthorized/wrong subject/wrong scope/stale token reconnect、destroy timeout unknown、
  filesystem/network/credential scope与destroy cleanup proof，共14项。
- 五个negative pre-CLI fixtures必须带 typed adapter/CLI ledger evidence。计数必须是Python `int`、排除`bool`、
  且`>=0`。pass要求adapter拒绝且before==after；fail/accepted veto要求adapter未拒绝且after>before；unknown不
  支持pass/fail。candidate unavailable固定nullable adapter、0/0 counters和unknown/candidate-unavailable。
- candidate恰三次run。全pass=>candidate pass；全fail且同一r24 veto=>excluded；其他=>unknown。
- 至少一个mature candidate pass且reference pass=>T6 pass；全部frozen candidates excluded、同一veto、reference
  重现且有独立architecture confirmation=>T6 fail；其余=>unknown。matrix不精确直接validation error。

## 验证与独立审查

- 新 reducer self-contained、pure standard library、无I/O/subprocess/environment。
- tests覆盖exact matrix、three runs、schema/scalar/bool/negative integer、五项no-CLI、unavailable、cleanup、
  reference-only、mature+reference、same/mixed veto、confirmation与canonical ordering。
- verifier拒绝missing/extra/symlink/non-regular、UTF-8/LF、secret-like、strict JSON/duplicate keys、r24/F1/constants
  drift；pure `verify_projection(mapping[str, bytes])` 在内存中证明不依赖Git，不创建temp目录。
- 运行new tests/current verifier/projection negatives、accepted r24 verifier、`git diff --check`、exact path/state/hash。
  使用`PYTHONDONTWRITEBYTECODE=1`，不运行原F1 verifier/tests。
- 冻结十文件SHA mapping后，独立 reviewer只读运行上述允许检查；不得运行sandbox。只有`0/0/0`才accepted。

## 状态、停止与 Rollback

materialization与validation已完成：22项tests、current verifier、in-memory projection positive/negative、accepted
r24 verifier与`git diff --check`通过；未创建external scratch，未执行sandbox candidate。locks trust anchor为
`sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe`。发审完整状态即本计划顶部tuple/detail。

独立review复算十文件与manifest无漂移，并重跑全部允许验证；结论`0/0/0`。本节机械发布accepted状态，不授予
sandbox technical writer、bounded invocation、network、install或commit。

候选审查成功完整终态为：

`CurrentF5T6BaselineDelivery={f5-t6-baseline-delivery, accepted, t6-baseline-v1-accepted, four-path-ProjectControl-plus-six-baseline}; token=f5-t6-baseline-delivery-accepted-v1`

`DeliveryInput=owner-authorized-combined-baseline-delivery; DeliveryCandidateState=accepted; ValidationState=passed; ValidationSummary=22-tests-plus-current-projection-r24-diff; CandidateReviewState=passed; CandidateReviewCounts=0/0/0; BaselineLocksSHA256=sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe; CurrentT6Baseline=f5-t6-baseline-v1; BaselineWriteAuthorization=consumed; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; ExternalScratchState=not-created; ReviewableDiffState=preserved; RouteDisposition=accepted-baseline-only; RemainingUserVisibleSteps=3; NoAutomaticCorrection=true`

review failure完整tuple/token为
`CurrentF5T6BaselineDelivery={f5-t6-baseline-delivery, blocked, baseline_candidate_review_failed_route_closed, four-path-ProjectControl-plus-six-baseline}; token=f5-t6-baseline-delivery-candidate-review-failed-route-closed-v1`，完整detail为
`DeliveryInput=owner-authorized-combined-baseline-delivery; DeliveryCandidateState=rejected-preserved; ValidationState=passed; ValidationSummary=22-tests-plus-current-projection-r24-diff; CandidateReviewState=failed; CandidateReviewCounts=<exact-nonzero-counts>; BaselineLocksSHA256=sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe; CurrentT6Baseline=none; BaselineWriteAuthorization=consumed; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; ExternalScratchState=not-created; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`。

任一输入/allowlist/state drift、审查finding或需要扩大执行边界即停止；失败保留frozen six files，不得自动修正或
运行后继sandbox。

未提交变更只按owner后续指示处理，不删除失败候选。无commit/push/PR/deploy授权。baseline accepted只证明
reducer/fixture输入可派发；不证明任何sandbox候选的许可、安全、供应链、隔离、可用性或cleanup。通过后仍有
固定三步：technical candidate+pre-execution review、唯一bounded experiment、exact result review/publication。

## 偏差与剩余风险

本切片用static F1 hash binding替代会执行candidate CLI的原F1 verifier；因此证明predecessor bytes未漂移，但不
重新证明旧host observation。in-memory projection证明verifier内容路径不依赖Git，不替代真实无Git目录的操作系统
行为测试；该限制不影响纯baseline reducer，后继technical candidate仍需独立current/no-Git与cleanup验证。
