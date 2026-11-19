# CT339 r36 Memory evidence/revalidation composition

`accepted有限C3 / r36-memory-evidence-revalidation-composition`。在 accepted CT328 consumer
revalidation 与 CT338 source evidence successor 上，补两者在同一次 Memory 新消费检查中的
有限组合关系。

Scope：新增组合 relation 与定向测试，要求 exact ordered source/cut evidence 先通过，再
执行 cut/record/source-current/BP03 predicate/lawful-read/purpose-lineage-representation
重验；任何 evidence drift、source negative/current gap、predicate gap 或 lawful-read gap
均 fail closed。结果只表示 synthetic checkpoint revalidated，保留 unresolved/eligible/read/
use 全 false；更新计划索引、STATUS 与 C2/C3 当前路径。

Non-goals：真实 issuer/source authentication、source service/read API、ordinary lawful read、
data release、Credential、BP04 effect、physical durability、runtime/Gate 与全域 C2/C3。

验收：evidence expected/actual、record/cut refs 与 consumer inputs 均 exact；evidence 失败
不得被 consumer 结果覆盖，consumer 失败不得被 evidence 匹配掩盖；success 仍不授 read/use。

验证：Memory admitted launcher 77/77、py_compile、git diff-check；两位未参与实现的只读
reviewer 从 accepted CT328/CT338 推导正常、缺失、drift、负状态及 no-effect 场景，最终各
0/0/0。evidence refs 与 consumer record/cut refs 强绑定；结果仍不授 read/use。
