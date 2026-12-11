# CT337 r36 Provider operation authorization content

`accepted有限C3 / r36-provider-operation-authorization-content`。在 accepted CT336 的 Provider
OAD 消费关系上，补 Blueprint 明确要求的 OperationAuthorizationDecision 载荷绑定：
exact actor、BusinessApplication/ClientApplication/Tenant/Principal lineage、purpose、
time/use boundary、idempotency、source cut 与 expected-current predecessor。

Scope：为 Provider r36 增加有限 OAD content relation 和定向测试，验证字段存在、类型、
exact expected/actual、同一 operation/binding/dispatchability 关系以及 authorized 的
reduction-only 内容边界；更新计划索引、STATUS 与 C2/C3 当前路径。

Non-goals：真实 actor/issuer/key/source authentication、合法读取、ApprovalUseReservation、
Credential issuance/use、BP04 admission/attempt/reconciliation/physical effect、runtime、
Gate、生产成熟度和完整跨域 OAD 协议。

验收：六类 current inputs 之外，actor/四段 lineage/purpose/time/use/idempotency/source-cut/
expected-current 均为 exact typed refs；authorized/denied/unresolved 结果集合固定，
缺失、空值、wildcard、cross-lineage、drift、stale/revoked/unknown/conflicting、duplicate
或 cache/heartbeat 均 fail closed；结果仍不创建 BP04 attempt、不发行 Credential、不允许
physical effect。

验证：Provider r36 定向 unittest 64/64、`run.py --suite all`、`py_compile`、
`git diff --check` 均通过；两位未参与实现的只读复核各 0/0/0，确认本片只是内容
绑定，malformed/stale/revoked/unknown/conflicting 及 no-effect 边界均 fail closed。
完整真实 OAD issuance/use、Credential、BP04 attempt/physical effect 与全域 C2/C3
仍保留为未闭边界。
