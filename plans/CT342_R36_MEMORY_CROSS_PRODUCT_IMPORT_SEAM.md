# CT342 r36 Memory cross-product import seam

`accepted / r36-memory-cross-product-import-seam`。在 accepted CT341 transaction
recovery、CT338 source evidence 与 CT340 read-admission 边界上，补 Blueprint M7 的
有限 cross-product import relation：跨产品导入必须创建新的 destination identity，
保留 exact source provenance，并分别要求 source current、lawful disclosure 与显式
import authorization；source identity 不得 reparent，same-tenant/name match 不能推导
访问权。

Scope：新增 typed import checkpoint relation 与定向测试，固定 source/destination
allocation、identity、revision、lineage、provenance、purpose、authorization/current/
disclosure 输入及 drift/reuse/malformed 边界；更新 Memory README、计划索引、STATUS 与
C2/C3 路径。

Non-goals：真实 source issuer/key authentication、跨产品 API、数据 bytes/read/release、
实际 destination write、Credential、BP04 effect、physical durability、runtime/Gate 与
全域 C2/C3。

验收：exact expected/actual import input 且 source current、lawful disclosure、explicit
authorization 均成立时，仅返回 `revalidated` checkpoint 与 `destination_new=True`；
`import_applied=False`、`source_reparented=False`、`read_authorized=False`、
`use_authorized=False` 固定不变。same allocation/identity、source drift、revoked/stale/
unknown/unauthorized、wildcard、duplicate、typed malformed 均 fail closed。

验证：Memory admitted launcher 93/93、定向 import 测试 5/5、py_compile、git diff-check；
两位未参与实现的只读 reviewer 从 accepted r36/CT338/CT340/CT341 推导 M7 正常、边界、
失败与 no-new-fact 场景，最终各 0/0/0。结果只表示 import checkpoint，不执行真实导入、
source authentication、read/use 或 physical effect；真实 source/current 与全域 C2/C3 仍未闭。
