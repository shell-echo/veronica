# CT340 r36 Memory read admission seam

`accepted / r36-memory-read-admission-seam`。在 accepted CT339 evidence/revalidation
composition 上，补 Blueprint independent trust/read boundary 的有限 typed relation：exact
reader、target cut、action、purpose、representation、destination、environment、request、
BP03 read policy 与 original source mapping/disclosure 必须共同 current。

Scope：新增 read-admission seam relation 与定向测试，固定 BP03 Authorization Authority 的
policy issuer、独立 source owner/disclosure issuer 字段、outcome 集合和 current input
cardinality；更新计划索引、STATUS 与 C2/C3 路径。

Non-goals：真实 Lineage reader authentication、source owner/key authentication、policy
provisioning/rotation/revocation、ordinary read API、data bytes/release、Credential、BP04
effect、runtime/Gate 与全域 C2/C3。

验收：`allowed` 仅在 exact reader/target/action/purpose/representation/destination/environment/
request、policy/source-mapping/disclosure refs 与六类 current inputs 完整且一致时保持
revalidated；missing/stale/revoked/unknown/conflicting/duplicate、wildcard/cache/heartbeat、
drift 或 malformed 均 fail closed。即使 allowed，结果仍 `read_authorized=False`,
`bytes_returned=False`, `use_authorized=False`，不返回或披露数据。

验证：Memory admitted launcher 83/83、py_compile、git diff-check；两位未参与实现的只读
reviewer 从 accepted r36/CT338/CT339 推导正常、边界、失败与 no-disclosure 场景，最终各
0/0/0。malformed outcome 的 typed fail-closed 修正已覆盖 list 负例；结果不授真实 read、
bytes 或 use，真实 source/current/authentication 与全域 C2/C3 仍未闭。
