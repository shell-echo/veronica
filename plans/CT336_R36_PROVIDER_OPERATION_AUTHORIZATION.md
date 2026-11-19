# CT336 r36 Provider operation authorization consumption

`accepted有限C3 / r36-provider-operation-authorization`。在 accepted CT330–CT335 有限关系上，
补 BP03 `OperationAuthorizationDecision` 在 Provider side-effect boundary 的有限消费
绑定：BP03 Authorization Authority、exact operation/Port/Profile/scope、Provider
binding/configuration/activation、CT335 dispatchability 与当前授权输入必须保持一致。

Scope：新增 Provider r36 的有限 OperationAuthorizationDecision consumption relation 及
定向测试，更新计划索引、STATUS 与 C2/C3 当前路径。该片只验证独立授权决定的精确
引用、结果集合、current 输入和 expected/actual 一致性。

Non-goals：真实 issuer/key/source authentication、合法读取、Credential issuance/use、
ApprovalUseReservation、BP04 admission/attempt/reconciliation/physical effect、runtime、
Gate、生产成熟度，以及把合成输入提升为真实授权。

验收：issuer 必须是 `BP03 Authorization Authority`；exact operation、Port/Profile、
scope、binding、configuration、activation、dispatchability refs 与 Digest/type 必须
闭合；outcome 仅允许 `authorized`/`denied`/`unresolved`；`authorized` 必须有
`dispatchability`、`activation`、`configuration`、`binding`、`bp03`、`operation_policy`
六类唯一 current input，缺失/stale/revoked/unknown/conflicting、duplicate、heartbeat、
cache 或 drift 均 fail closed。结果不创建 BP04 attempt，不发行 Credential，不改变
真实 final authorization 状态。

验证：Provider r36 定向 unittest 58/58、`run.py --suite all`、`py_compile`、
`git diff --check` 均通过；两位未参与实现的只读复核各 0/0/0，确认该关系只消费
授权决定，不越权创建 BP04 effect。完整 OAD 的 actor/lineage/purpose/time/use/
idempotency/source-cut/expected-current 语义仍是后继工作，不由本片提升。
