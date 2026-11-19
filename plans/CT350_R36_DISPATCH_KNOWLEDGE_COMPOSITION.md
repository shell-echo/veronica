# CT350 r36 Dispatch attempt and reconciliation composition

`accepted有限C3 / r36-dispatch-knowledge-composition`。本片依据 accepted r36
Blueprint member08 的 Dispatch knowledge and external side effects，重建一个
有限、无网络的 Dispatch Reliability Authority 模型。它只记录 immutable
attempt、受保护 observation、normalized disposition/outcome 与显式
reconciliation successor，并把 CT346 runtime checkpoint、CT337 OAD、CT349
Credential grant/use 作为 exact typed inputs。

## Scope

- 绑定 operation/payload/actor/lineage/purpose/provider/binding/configuration、
  runtime checkpoint、OAD、Credential grant、Lease generation/token 与
  idempotency identity。
- `begin` 只创建一个 immutable attempt，初始知识为
  `possibly_dispatched/unknown`；不调用 Provider、不发送网络请求、不产生
  physical effect。
- `observe` 只接受同一 attempt 的受保护 transport/Provider/control evidence；
  no-send、accepted、response-loss、success/failure/cancelled 与冲突保持可审计，
  不把观察直接写成 semantic completion。
- `reconcile` 必须绑定 current unknown head、完整 observation cut、policy、
  reason、normalized outcome 与 safe action；只追加 successor，不改写旧 attempt，
  不创建 retry 或 effect grant。
- exact idempotency replay 返回历史结果；不同 payload、stale current、foreign
  source、unknown/negative guard 与跨 operation 复用均 fail closed。

## Authoritative inputs

- accepted r36 BP04 member08 的 dispatch、provider convergence、lease/fencing
  与 unknown/reconciliation 条款。
- accepted CT337/CT346 的 OAD/runtime checkpoint exact binding。
- accepted CT349 的 grant/use composition 作为 Credential 输入边界；本片不读取
  secret material、不替代 Credential Authority。
- 旧 `spec/contract/candidates/dispatch_v1` 仅作历史语义参考，不作为 r36
  authority、source 或实现依赖。

## Non-goals and stop conditions

不连接 Provider、网络、resolver、secret store、真实 Lease/credential issuer，
不证明跨进程/介质 durability、physical fencing、delivery、semantic completion、
runtime/Gate 或生产成熟度。任一 authority/current/OAD/runtime/grant 输入缺失、
malformed、stale、revoked、conflicting 或 lineage/payload drift 时保持
`unresolved`，停止 attempt/reconciliation 写入。

## Verification and acceptance

运行 `dispatch_r36` launcher、定向 unittest、`py_compile` 与 `git diff --check`。
覆盖 begin、exact replay/conflict、unknown quarantine、no-send/accepted/response-loss、
冲突 terminal、late observation、explicit reconciliation、retry prohibition、
Lease fencing、cross-operation/source drift、cancelled normalization 与 all-no-effect flags；
launcher 22/22、`py_compile`、`git diff --check` 通过，边界与语义独立复核最终
P1/P2/P3=0/0/0。切片接受仍仅限有限 C3；真实 source/current/authentication、physical
transaction、Provider convergence、runtime/Gate 与全域 C2/C3 保持 unresolved。

## Rollback and residual risk

只新增本片计划、`spec/contract/source_inputs/dispatch_r36/` 与索引/状态记录；失败时
保留可审查 diff，不修改已 accepted 或 immutable rejected 资产。真实 producer、
transport、fence、durability、completion、usage settlement 与 platform Gate 仍待
后继切片和 owner authorization。
