# CT331 r36 Provider source verification binding

`accepted / r36-provider-source-verification`。在 accepted CT330 correction2 的
Provider content relation 上补 ExternalProviderServiceRef projection 的有限 source
binding：独立 source issuer、source identity/revision、protected integrity Digest、
四段 governing lineage、verification/currentness/disclosure 字段与 exact ordered
coverage。该片只编码输入关系与 fail-closed 负例，不认证真实 issuer/key、证明真实
current、授予普通读取或 activation/dispatch。

Scope：新增 `spec/contract/source_inputs/provider_r36/provider_source.py` 及定向测试，
更新本计划、计划索引、STATUS 与 C2/C3 当前路径；不修改 CT330 immutable rejected
候选，不发行 Provider 原事实、source authority、current slot、BP03/BP04 predicate
或运行 Gate。

Non-goals：真实密码/attestation 验证、外部服务读取、source owner 的 current head、
合法披露决定、ProviderBinding/Configuration/activation/use、物理事务与生产成熟度。

验收：完整 expected/actual source tuple、exact refs/order、source identity/revision、
issuer、lineage、verification/currentness、lawful disclosure 与 SHA-256 Digest 通过
canonical shape 检查；缺失、foreign、duplicate、reordered、drift、stale/revoked/
unknown、非法 Digest/字段类型均 fail closed。匹配结果仍 `unresolved=True`、
`usable=False`、`source_verified=False`、`current_verified=False`。

验证：Provider source 定向 unittest、provider_r36 `run.py`、`py_compile`、
`git diff --check`；未参与实现的只读复核确认覆盖、顺序、类型和未授权边界。命中
source/current/authentication 缺口时保留可审查 diff，停止后继 activation/use 写入。
