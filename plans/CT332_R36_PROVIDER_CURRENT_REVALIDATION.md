# CT332 r36 Provider current revalidation relation

`accepted / r36-provider-current-revalidation`。在 accepted CT330/CT331 内容关系上
补 Provider binding/configuration 的有限逐次 current revalidation：精确 immutable
binding/configuration identity、Provider Lifecycle decision ref/Digest、ordered source
refs/current observations、scope、四段 lineage 与 request purpose 必须保持一致；
stale/revoked/conflicting/unknown 或 drift fail closed。

Scope：新增 `spec/contract/source_inputs/provider_r36/provider_current.py` 及定向测试，
更新本计划、计划索引、STATUS 与 C2/C3 当前路径。不重写 CT330/CT331，不发行 current
head、真实 source authority、BP03 predicate、BP04 Lease/resource、ordinary read、
Provider activation、Dispatchability 或 final authorization。

Non-goals：密码/attestation 或真实 Provider Lifecycle Authority 认证、外部读取、物理
事务/恢复、Credential/Lease/fencing、activation/dispatch/use 与 Gate/生产结论。

验收：输入对象类型、identity/Digest、source ref/status/watermark cardinality、scope/
lineage/purpose 和 decision authority 均 exact；binding/configuration/request drift、
missing/duplicate source ref、stale/revoked/conflicting/unknown currentness、非法字段
类型均 fail closed。完整匹配只返回 `revalidated=True, unresolved=True`，并保持
`usable/current_verified/read_authorized/use_authorized/activation_authorized=False`。

验证：Provider r36 定向 unittest、`run.py`、`py_compile`、`git diff --check`；未参与
实现的只读边界/语义复核确认 current observation 不能被误报为 source authentication、
ordinary read 或 activation。命中 finding 时保留 diff，停止后继 use/activation 写入。
