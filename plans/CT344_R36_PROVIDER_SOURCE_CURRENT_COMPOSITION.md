# CT344 r36 Provider source/current composition

`accepted / r36-provider-source-current-composition`。在 accepted CT331 source
verification 与 CT332 current revalidation 上补一个有限组合边界：同一 Provider
binding/configuration request 必须先通过 ordered source evidence，再用完全相同的
source refs 进入逐次 current observation；任一层失败即 fail closed。

Scope：新增 Provider source/current composition relation 与定向测试，固定 source
coverage/order、binding/configuration/scope/lineage/purpose 与 current observation 的
跨层 exact binding，并要求每条 source evidence 的 governing lineage 与 current request
完全一致；同时固定失败优先级和 no-authorization flags；更新 Provider README、计划
索引、STATUS 与 C2/C3 路径。

Non-goals：真实 issuer/key 或 source-head authentication、外部服务读取、ordinary
lawful read、Credential、activation/dispatch/use、physical transaction、runtime/Gate
与全域 C2/C3。

验收：source expected/actual tuple 完整且 exact、source refs 与 current observation
完全一致，并且 request/current revalidation 通过时返回组合 checkpoint；source drift、
coverage/order/duplicate/stale/revoked/unknown/lawful-disclosure failure 优先于
cross-layer binding 和 current failure。成功保持 `unresolved=True`、`usable=False`、
`source_verified=False`、`current_verified=False`、`read_authorized=False`、
`use_authorized=False`、`activation_authorized=False`。

验证：Provider 定向 composition 测试 **6/6**、`provider_r36/run.py` **70/70**、
`py_compile`、`git diff --check`；两位未参与实现的只读 reviewer 从 accepted CT331/CT332
推导正常、跨层 drift、失败优先级和 no-authorization 场景，最终各
**P1/P2/P3=0/0/0**。本切片只形成 source/current checkpoint，不证明真实 issuer/source-head
authentication、ordinary lawful read、activation/dispatch/use、physical transaction、
runtime/Gate 或全域 C2/C3。
