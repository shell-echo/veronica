# CT333 r36 Provider configuration decision relation

`accepted / r36-provider-configuration-decision`。在 accepted CT330–CT332 关系上
补 ProviderConfigurationDecision 的有限内容边：两种 role、exact configuration/
binding/definition/basis refs、Provider Lifecycle Authority issuer、scope/purpose、decision
Digest、outcome 与 current-input refs 保持独立且可重验；basis refs 按 role-specific kind
闭集绑定，definition-bound basis 不得获得 active runtime decision。

Scope：新增 `spec/contract/source_inputs/provider_r36/provider_configuration.py` 及定向
测试，更新本计划、计划索引、STATUS 与 C2/C3 当前路径。不发行真实安装/外部 integration
资格、BP03 predicates、Credential、ProviderActivationDecision、Dispatchability、Lease
或 final authorization。

Non-goals：真实 issuer/current 认证、安装或外部服务读取、Credential/资源/Lease/fence、
activation/dispatch/use、物理事务、Gate 与生产成熟度。

验收：outcome 仅允许 active/inactive/denied/unresolved；exact issuer、role/configuration/
binding/definition/basis/scope/purpose 与 expected/actual decision Digest 必须一致；
basis/runtime refs 只能使用各自允许的 kind 且无重复；active runtime 需要非空、typed、
current 的 declared input refs，并至少同时绑定 installation 或 external_integration 与
BP03 current input；basis active、缺失/重复/foreign refs、drift、非法 outcome/Digest/类型均
fail closed。匹配结果仍
`unresolved=True`、`configuration_authorized=False`、`activation_authorized=False`。

验证：Provider r36 定向 unittest、`run.py`、`py_compile`、`git diff --check`；未参与实现
的只读审查确认 configuration active 不被提升为 activation、Dispatchability 或 final use。
