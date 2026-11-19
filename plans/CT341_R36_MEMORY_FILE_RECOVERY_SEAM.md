# CT341 r36 Memory file-backed transaction recovery seam

`accepted / r36-memory-file-recovery-seam`。在 accepted CT340 read-admission seam
与 CT327 transaction relation 上，补一个有限跨会话恢复边界：Memory record/current,
request disposition 与 publication intent 在同一 file-backed SQLite store 中可在连接
关闭后重新打开并按原 exact identity 恢复；未确认的 publication 只能继续原 intent，
不能产生第二 fact 或 permission。

Scope：为现有 `memory_tx.Registry` 增加显式 database path、schema re-open 与 close
边界；新增 file-backed create/successor/cut/merge/publication replay/retry fixtures，
覆盖 reopen 后 stale/CAS、changed-payload、unknown request 与 pending/published
intent 的 fail-closed 行为；更新 README、计划索引、STATUS 与 C2/C3 路径。

Non-goals：fsync 或介质故障证明、进程崩溃时序、跨进程 writer/fencing、分布式
durability、真实 source/current/authentication、ordinary read/use、Credential、BP04
effect、runtime/Gate 与全域 C2/C3。

验收：file-backed reopen 保留已提交 record/revision/cut/request/outbox；相同请求与
payload 返回 replay，变更 payload、stale current、unknown member、重复 key 或所有
malformed identity/bounds/manifest/source-cut/ack 输入 fail closed；publication loss 只
恢复原 pending/published intent；任何结果不发行 read/use 或 physical effect。内存模式的
既有语义保持不变。

验证：Memory admitted launcher 88/88、定向事务测试 14/14、py_compile、git diff-check；
两位未参与实现的只读 reviewer 从 accepted r36/CT327/CT340 推导正常、重开、失败、未知
与 no-new-fact 场景，最终各 0/0/0。结果保持 synthetic SQLite seam，不发行 read/use 或
physical effect；fsync、崩溃、跨进程/生产 durability、真实 source/current 与全域 C2/C3
仍未闭。
