# CT347 r36 Memory process durability profile

`accepted / r36-memory-process-durability-profile`。在 accepted CT341 file-backed
recovery seam 上补一个受限 process-durability profile：file-backed SQLite 使用显式
WAL/FULL synchronous 配置，已提交 record/revision 在 writer 进程突然退出后可由新进程
恢复；未提交或未知请求仍 fail closed。

Scope：为 `memory_tx.Registry` 增加 file-backed durability PRAGMA profile、checkpoint/close
边界与进程退出 fixture；补 profile 断言和 committed replay 验证，更新 Memory README、
计划索引、STATUS 与 C2/C3 路径。

Non-goals：电源/介质故障、文件系统或磁盘控制器保证、跨主机/跨进程并发 fencing、真实
source/current/read/use、Credential、BP04 effect、runtime/Gate 与生产 durability。

验收：显式 file-backed Registry 报告 `journal_mode='wal'`、`synchronous='full'`；事务
提交后 writer 以 `os._exit` 退出，新进程可恢复 exact replay；profile/checkpoint 失败、
changed payload、stale/CAS、unknown 与 malformed 输入保持 fail closed。结果不授 read/use
或 physical effect，并明确仅为进程级 SQLite 证据。

验证：Memory durability 定向测试 **16/16**、Memory admitted launcher **102/102**、
`py_compile`、`git diff --check`；两位未参与实现的只读 reviewer 从 accepted CT341 推导
PRAGMA/profile、突然退出恢复、no-new-fact 与证据边界，最终各 **P1/P2/P3=0/0/0**。
本切片仅证明受限进程级 SQLite WAL/FULL profile，不证明 fsync、介质/文件系统、跨主机或生产 durability。
