# CT327 r36 Memory 原子事务、幂等与未知恢复

## Scope、状态与输入

`accepted有限C3 / r36-memory-transactions`。主会话唯一writer，基于accepted CT326内容候选；
execution baseline临时锁于当前HEAD。范围是有限C3事务关系：用标准库SQLite合成
record/cut registry，编码record absence/current CAS、固定max bounds、target-only merge、
cut ordered manifest、request idempotency、publication intent及unknown commit恢复。
来源真实性、BP03 predicates、合法read/new-use、物理durability、OS/资源/运行仍未闭。

权威输入为accepted r36 member01/02、ADR-BP01-004-R2及CT326的两概念内容边；CT326
schema/memory.py是内容前置，不反向改变Blueprint。旧CT321 SQLite只作有限事务模式参考，
不复用其Scenario语义或证明。成熟候选比较：标准SQLite事务满足本片原子成员/唯一键/CAS
建模且无新增依赖；自写字典不能表达约束，外部数据库会扩大供应链和运行范围，故选
SQLite内存数据库，仅作合成关系验证。

## 设计与Non-goals

record写入同一事务：exact allocation+logical identity absence claim、immutable revision
payload、current slot、request disposition、publication intent；successor比较exact current
并拒绝stale/changed payload。max bounds首次固定，successor/merge不得扩大。merge只提交
目标record新revision及immutable merge disposition，source cuts只作引用，不改source record
或BP03 fact。cut另有allocation+cut identity key、ordered manifest、request disposition和
publication intent；无mutable head alias。相同request/payload重放返回原结果，changed payload
或unknown required input fail closed。commit后publication reply丢失可由已记录意图重试，不能
新建事实或新许可；commit前unknown不报告成功。

本片不实现真实磁盘同步/崩溃证明、跨进程唯一writer、真实source/cut current、absence服务、
BP03 privacy/consent/classification/retention/retrieval authorization、ordinary read/Handling/
final OAD、new-use revalidation、M1–M7领域执行或Application/Gate。所有结果仍标有限
synthetic、不可usable；物理durability仅记录为未验证。

## 白名单与验证

tracked：本计划、plans/README.md、STATUS.md；contract_foundation下R36_MEMORY_TRANSACTIONS.md、
CT327_REVIEW.md、C2_C3_COMPLETION_PATH.md；spec/contract/source_inputs/memory_r36新增
memory_tx.py、tests/test_memory_tx.py、README增补。私有收据.checks/ct327-20261118/。
复用CT326已准入launcher/schema/memory内容，child `-I -S -B`、minimal env、无网络。
测试从r36规则构造正常/重放/changed payload/stale CAS/竞争/merge source preservation/
cut order/unknown commit/reply loss/publication retry/duplicate key/bounds widen；current/noGit、
AST/JSON/链接/UTF8LF/git diff--check。修正candidate独立双审最终各0/0/0，Memory launcher
当前全套64/64、py_compile与diff-check通过。测试不等真实Durability或平台Gate。

## 审查、停止与收尾

精确candidate冻结后两位未参与实现者独立从规范推场景再审；配置沿用default/gpt-6-astra/high/
fork_turns=none，只读不执行作者代码。finding未闭不accepted；必要时新candidate修复。
输入或边界改变先停并改计划；保留可审diff，回滚新Commit。用户已授权commit/push/PR，发布
渠道不可用如实记录，禁止合并/auto-merge。完成后清理本片独有可再生noGit副本，保留收据。
