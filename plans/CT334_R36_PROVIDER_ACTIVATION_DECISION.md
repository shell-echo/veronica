# CT334 r36 Provider activation decision relation

`accepted / r36-provider-activation-decision`。在 accepted CT330–CT333 内容关系上补
ProviderActivationDecision 的有限 binding：exact activation/configuration/binding/
instance/resource/admission identities、scope/purpose、expected-current、outcome、
BP03 current predicate refs 与 BP04 capacity/Lease/fencing refs 必须一致；process
reachability/heartbeat 不进入 authority。

Scope：新增 `spec/contract/source_inputs/provider_r36/provider_activation.py` 及定向测试，
更新本计划、计划索引、STATUS 与 C2/C3 当前路径。不发行真实 resource/Lease/fence、
BP03 authentication、Dispatchability、final authorization、dispatch/use 或物理事务。

Non-goals：真实 Provider instance、安装/外部 integration、Credential、OS/resource
运行、密码认证、current head、recovery、Gate 与生产成熟度。

验收：decision issuer 精确为 Provider Lifecycle Authority，outcome 仅允许
active/draining/inactive/denied/unresolved；所有 exact identities,
scope/purpose/expected-current/Digest 与 expected/actual decision 一致；active 需要
BP03 predicate、capacity、lease、fencing 三类 current inputs，缺失/stale/revoked/
unknown/conflicting、duplicate/foreign/drift、非法类型均 fail closed。结果仍
`unresolved=True`、`activation_authorized=False`、`dispatchable=False`、
`final_authorized=False`。

验证：Provider r36 定向 unittest、`run.py`、`py_compile`、`git diff --check`；未参与实现
的只读审查确认 activation decision 不被提升为实际 activation、Dispatchability 或 final
operation authorization。
