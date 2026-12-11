# CT346 r36 Provider runtime checkpoint composition

`accepted / r36-provider-runtime-checkpoint-composition`。在 accepted CT334
activation decision、CT335 dispatchability、CT337 OAD content 与 CT345 OAD/source-current
composition 上补一个有限组合边界：activation、dispatchability 和 OAD 必须共同引用同一
binding/configuration/activation/operation/scope/purpose/current checkpoint，才形成组合结果。

Scope：新增 runtime checkpoint composition relation 与定向测试，固定 activation active
gate、dispatchable gate、OAD/source-current prerequisite、cross-layer exact refs、failure
precedence 和 no-effect flags；更新 Provider README、计划索引、STATUS 与 C2/C3 路径。

Non-goals：真实 resource/lease/fence、Credential issuance/use、BP04 attempt/reconciliation/
physical effect、ordinary read、runtime dispatch、OS boundary、runtime/Gate 与全域 C2/C3。

验收：activation 与 dispatchability content/current inputs exact revalidate，只有 active/
dispatchable outcome 可进入；CT345 OAD/source-current checkpoint 必须成功；activation/binding/
configuration/operation/port-profile/scope/purpose/expected-current refs 全部 exact 一致。
成功只返回 unresolved checkpoint，保持 `activation_authorized=False`、`dispatchable=False`、
`final_authorized=False`、`authorized=False`、`credential_issued=False`、
`attempt_created=False`、`effect_permitted=False`。

验证：Provider 定向 composition 测试 **6/6**、`provider_r36/run.py` **82/82**、`py_compile`、
`git diff --check`；两位未参与实现的只读 reviewer 从 accepted CT334/CT335/CT337/CT345
推导 active/dispatchable、denied/unresolved、drift、失败优先级和 no-effect 场景，最终各
**P1/P2/P3=0/0/0**。本切片只形成 unresolved runtime checkpoint，不授 activation、dispatch、
Credential、BP04 attempt 或 effect；真实 runtime/Gate 与全域 C2/C3 仍未闭。
