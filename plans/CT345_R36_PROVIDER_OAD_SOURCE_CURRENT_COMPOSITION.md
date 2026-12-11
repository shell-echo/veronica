# CT345 r36 Provider OAD/source-current composition

`accepted / r36-provider-oad-source-current-composition`。在 accepted CT337 OAD
content 与 CT344 source/current composition 上补一个有限组合边界：只有 authorized 的
OAD content checkpoint，且其 binding/configuration/lineage/purpose/source-cut/
expected-current 与同一次 source/current checkpoint 完全一致时，才能形成组合结果。

Scope：新增 OAD/source-current composition relation 与定向测试，固定 OAD content
validation、authorized gate、source/current failure precedence、exact cross-layer refs
与 no-effect flags；更新 Provider README、计划索引、STATUS 与 C2/C3 路径。

Non-goals：真实 BP03 issuer/authentication、Credential issuance/use、BP04 attempt or
physical effect、ordinary lawful read、activation/dispatch/runtime、durable transaction、
runtime/Gate 与全域 C2/C3。

验收：OAD expected/actual content 先 exact revalidate；仅 `outcome='authorized'` 可进入
组合，并且 OAD binding/configuration/lineage/purpose/source-cut/expected-current 分别与
current request、source-cut input 和 current decision ref exact 一致；OAD/source/current
任一 failure fail closed。成功只返回组合 checkpoint，保持 `authorized=False`、
`credential_issued=False`、`attempt_created=False`、`effect_permitted=False`。

验证：Provider 定向 composition 测试 **6/6**、`provider_r36/run.py` **76/76**、`py_compile`、
`git diff --check`；两位未参与实现的只读 reviewer 从 accepted CT337/CT344 推导正常、
denied/unresolved、跨层 drift、失败优先级和 no-effect 场景，最终各
**P1/P2/P3=0/0/0**。本切片只形成 OAD/source/current checkpoint，不发行 Credential、不创建
BP04 attempt、不授 effect；真实认证、ordinary read、activation/dispatch/runtime、physical
transaction、runtime/Gate 与全域 C2/C3 仍未闭。
