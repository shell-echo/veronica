# CT351 r36 Provider convergence observation composition

`accepted有限C3 / r36-provider-convergence-observation-composition`。本片依据 accepted
r36 Blueprint member08 的 Provider convergence 条款，在 CT350 dispatch knowledge
之后重建一个有限、无网络的 callback/poll observation owner。它绑定 exact
operation/attempt、Provider binding/configuration revision、protected Provider
identity、callback endpoint 或 poll cursor、authentication、payload Digest、source
sequence、Lease fencing 与 observed time，并保留 normalized outcome 的 unknown
边界。

## Scope

- 注册一个与 CT350 attempt exact binding 的 bounded Provider convergence subject。
- 接受 callback/poll observation；同 source identity/sequence 的相同 payload
  幂等，payload/signal drift 冲突，terminal conflict 归一为 `unknown`。
- 允许 pending-before-registration observation 进入待绑定区；只有 exact attempt
  注册后才能进入当前 observation cut。
- 记录 cancel/revoke/disconnect control facts；late success 作为 evidence 保留，
  不恢复 authorization、dispatch permission 或 semantic completion。
- 显式 reconciliation 只消费当前 unknown head 和完整 ordered cut，追加 successor，
  不改写 observation、不创建 DeliveryAttempt/DeliveryReceipt/ProviderMigrationDecision。

## Authoritative inputs

- accepted r36 BP04 member08 “Provider convergence, delivery, and migration”。
- accepted CT350 Dispatch attempt/reconciliation composition。
- accepted CT346/CT337 runtime/OAD exact refs 作为 protected input premise；本片不
  重新发行这些事实。
- 旧 `provider_convergence_v1` 仅作历史候选语义参考，不作为 r36 authority 或依赖。

## Non-goals and stop conditions

不连接 Provider、callback endpoint、poll service、网络、Credential/resolver，不创建
physical DeliveryAttempt/Receipt、Artifact eligibility、BP02 completion、BP01 recovery、
Provider migration、runtime/Gate 或生产可靠性结论。缺失、stale、foreign、malformed、
sequence/payload conflict、Lease/token drift 或 incomplete cut 均 fail closed；late
success 只能保留为 evidence。

## Verification and acceptance

运行 `provider_convergence_r36` launcher、定向 unittest、`py_compile` 与 `git diff --check`。
覆盖 registration/pending-before-registration、callback/poll binding、duplicate/conflict、
terminal conflict、cancel/revoke late success、unknown reconciliation、identity/current
drift 与 all-no-effect flags；launcher 13/13、`py_compile`、`git diff --check` 及独立
boundary/semantic review 最终 P1/P2/P3=0/0/0。`observed_at` 作为受保护的 typed
observation 保留，不被解释为全局时钟或 current watermark。
接受结果仅限有限 C3；真实 Provider source/authentication、physical delivery/migration、
runtime/Gate 与全域 C2/C3 保持 unresolved。

## Rollback and residual risk

只新增本片计划、`spec/contract/source_inputs/provider_convergence_r36/` 与索引/状态记录；
失败时保留可审查 diff，不修改 CT350 或其他 accepted/immutable rejected 资产。
