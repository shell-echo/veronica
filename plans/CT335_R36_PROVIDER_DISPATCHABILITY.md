# CT335 r36 Provider Dispatchability checkpoint relation

`accepted有限C3 / r36-provider-dispatchability`。在 accepted CT330–CT334 内容关系上补
BP02 Dispatchability 的有限 checkpoint binding：Capability Governance Authority、exact
Port/Profile/scope、operation、activation/resolution 与 current input revisions 必须
保持一致；BP03 security/data/isolation/authorization 与 BP04 capacity/lease/fencing
保持独立，installation/reachability/cache/heartbeat 不能替代 checkpoint。

Scope：新增 `spec/contract/source_inputs/provider_r36/provider_dispatchability.py` 及
定向测试，更新本计划、计划索引、STATUS 与 C2/C3 当前路径。不创建 BP04 dispatch
attempt，不发行 final operation authorization、Credential、budget/capacity fact、
physical resource 或 completion。

Non-goals：真实 Capability Governance issuer 认证、Provider/OS runtime、BP03/BP04
source/current proof、attempt/reconciliation、Credential/Lease/fence 执行、use、Gate
与生产成熟度。

验收：outcome 仅允许 dispatchable/denied/unresolved；exact issuer/identity/scope/
operation/activation/resolution/Digest 与 expected/actual 一致；dispatchable 输入必须
包含 activation、resolution、bp03、budget、capacity、lease、fencing、side_effect_policy
current refs，缺失/stale/revoked/unknown/conflicting、duplicate/heartbeat/cache、drift
与非法类型均 fail closed。结果仍 `unresolved=True`、`dispatchable=False`、
`attempt_created=False`、`final_authorized=False`。

验证：Provider r36 定向 unittest 51/51、`run.py --suite all`、`py_compile`、
`git diff --check` 均通过；两位未参与实现的只读复核各 0/0/0，确认 checkpoint
不会成为 BP04 attempt 或 final authorization。真实 source/current、认证、读取、
physical transaction、runtime/Gate 与全域 C2/C3 仍未闭。
