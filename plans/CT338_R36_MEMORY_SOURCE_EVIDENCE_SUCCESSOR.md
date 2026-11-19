# CT338 r36 Memory source evidence successor

`accepted有限C3 / r36-memory-source-evidence-successor`。CT329 原 source evidence 候选因
coverage/type finding 保持 immutable rejected；在 CT329 correction2 与 accepted CT328
基础上重建一个独立 successor，绑定 Memory 每次消费所需的 ordered source/cut evidence。

Scope：新增 successor source-evidence relation 与定向测试，严格验证 expected/actual 的
Evidence 元素、record/cut refs、issuer、source role、mechanism、integrity Digest、current
status、lawful disclosure、顺序/全集/duplicate 及 drift；更新计划索引、STATUS 与 C2/C3 路径。

Non-goals：真实 issuer/key/source authentication、密码或网络执行、BP03 read authorization、
ordinary lawful read、new-use/physical durability、Credential、BP04 effect、runtime/Gate 与
全域 C2/C3。

验收：所有 collections 与每个 Evidence item 先做 typed shape 检查；refs 必须为非空、
trimmed、无 wildcard 的 exact strings，record/cut refs 不得重复或交叉；expected/actual
必须覆盖同一 ordered combined refs；role 仅 `original-source`/`source-cut`，status 仅
`current`，lawful 必须布尔 True，integrity 必须 `sha256:` 加 64 位小写 hex。missing、
foreign、duplicate、reordered、stale/revoked/unknown、drift 或 malformed 均 fail closed；
结果仍 unresolved/不可 usable，不授 read/use。

验证：Memory r36 admitted launcher 71/71、py_compile、git diff-check；两位未参与实现的
只读 reviewer 从 accepted r36 与 CT328 推导场景，最终各 0/0/0。结果不授 read/use、
不认证真实 source/issuer，旧 CT329 rejected predecessor 未修改。
