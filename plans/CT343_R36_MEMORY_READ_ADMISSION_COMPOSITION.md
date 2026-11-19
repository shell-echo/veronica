# CT343 r36 Memory read admission composition

`accepted / r36-memory-read-admission-composition`。在 accepted CT339 evidence/
consumer revalidation 与 CT340 read-admission seam 上，补一个有限组合边界：read
admission 的 exact target cut、purpose、representation、request 与 consumer ref 必须
绑定同一 consumer checkpoint；read-admission、source evidence、BP03/current/lawful-read
revalidation 任一失败即 fail closed。

Scope：新增 composition relation 与定向测试，固定 admission-to-consumer exact bindings、
evidence/cut/record coverage、failure precedence 和 no-disclosure flags；更新 Memory
README、计划索引、STATUS 与 C2/C3 路径。

Non-goals：真实 reader/source/policy authentication、ordinary read API、data bytes/release、
Credential、BP04 effect、physical durability、runtime/Gate 与全域 C2/C3。

验收：仅 `outcome='allowed'` 且全部 exact admission/evidence/consumer inputs 匹配时返回
`revalidated` checkpoint，
并保持 `read_authorized=False`、`bytes_returned=False`、`use_authorized=False`；admission
drift、consumer binding drift、evidence drift/coverage failure、stale/revoked/unknown
source、missing BP03 predicate/lawful read、malformed/cache/heartbeat 均 fail closed。

验证：Memory admitted launcher **100/100**、定向 composition 测试 **7/7**、py_compile、
git diff-check；两位未参与实现的只读 reviewer 从 accepted CT339/CT340/CT342 推导正常、
组合失败优先级与 no-disclosure 场景，最终各 **P1/P2/P3=0/0/0**。本切片仅形成
checkpoint，不授真实 read/use，不证明 source/current/authentication、physical durability、
runtime/Gate 或全域 C2/C3。
