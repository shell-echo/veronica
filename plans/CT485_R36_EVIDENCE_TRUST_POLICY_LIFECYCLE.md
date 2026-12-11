# CT485 r36 Evidence Trust 政策的当前版本与历史

`accepted`（有限 C3）。以一个本地 SQLite 日志验证单证据类政策的首发、替换、
撤回、幂等和当前读取关系。

## 范围与权威

采用 CT312 选定的 accepted r36。依据 member11 第 203–217、298–306 行，
承接 [CT483](CT483_R36_EVIDENCE_TRUST_ATOMIC_TRACE.md) B5-W0520 和 B5-W0802、
[CT484](CT484_R36_EVIDENCE_TRUST_BINDING.md) 的政策记录类型。各类日志使用
独立选定的 policy identity 与 artifact class。受控样例分别选定变更授权、
当前 BP03 观察和本次命令。首发核缺席，替换及撤回核精确前驱。日志单事务追加，
唯一请求键幂等，撤回历史保持。当前读取核独立选定的政策、日志 head 和时点。
同一受控类可在撤回后以精确撤回记录为前驱提交一个新政策 revision。

复用 CT484 的政策和引用类型。CT52 的旧候选与 Provider 私有日志只提供设计比较。
目标环境权威和合法读取、信任根、发布、正式编码、跨 owner 事务、Gate 和 Application
各按原阶段验收。主会话唯一 writer。白名单限本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_EVIDENCE_TRUST_ATOMIC_TRACE.md`，以及
`spec/contract/source_inputs/evidence_trust_r36/` 下的 `policy_store.py`、
`test_policy_store.py` 和 `README.md`。

## 验证、停止与回滚

默认 CPython 3.9、3.13。核首发、有效期、过时前驱、同键冲突、撤回、精确重放、
单库双连接竞争、写入失败回滚、重新打开及前驱/内容完整性。核工作表、路径、链接、
`git diff --check` 和独立双审。输入或范围漂移、证明不足或 P1/P2 未闭时停止接受。
回滚走新显式提交。验收登记偏差与 P3 余项。

## 验收

CPython 3.13.16 默认模式 18/18。CPython 3.9.6 为 17 项通过、1 项跳过，
其 SQLite 拒绝关闭回滚日志。核 2 项原工作、8 个白名单路径、7 个链接和
`git diff --check`。修正后拒绝错角色、`journal_mode=OFF` 及错类型 checkpoint。
独立语义及结构复审均为 P1/P2/P3 0/0/1。P3 余项是记录摘要自洽但前驱
不符的专项回归。无实施偏差。原工作与案例为 `open` 和 `not_executed`。
