# CT451 r36 approval release 本地原子提交

`in_progress`（有限 C3）。在同一 Operation Authorization key 下比较精确
current reservation。只有显式选定的 release 判定且同一日志确无 authorized
消费时，才提交 immutable released successor、use-state/current slots、
请求处置及待发布义务。

## 范围与权威

以 CT312 的 accepted r36 member01 第 27 行、member04 第 828–844 行、
A7–A9 及有效 ADR-BP03-002-R2 为准。承接 CT449/450，关联 OU36-K09–K11。
使用两份独立选择与观测的显式 release 输入和原历史比较，拒绝已消费或已释放，
保持正向授权历史。释放只减少 outstanding reservation 占用。新 reserve 仍需
独立原 grant/current，expiry、撤销、dispatch 失败、观察或 Audit 均不自动释放。
恢复只读取精确原命令和本地历史。保留现有 reserve 与 consume 事件兼容。

原 source/current、合法读取、完整 OAD 非正向发行、物理事务、实际投递、
BP04 和运行 Gate 待独立验收。

## 所有权、验证、停止与回滚

主会话唯一 writer。九路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/R36_OAD_USE_DISPOSITION.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md` 及
`spec/contract/source_inputs/approval_use_r36/` 下 `README.md`、
`release.py`、`reservation_store.py` 和 `tests/test_release.py`。

以本机 CPython 3.13.16 / SQLite 3.53.1 运行定向套件。覆盖 release 前置、
原水位、消费与释放的两连接竞争、发布义务失败回滚、过期输入无法再用额度、
只读恢复和既有历史兼容。核工作引用、链接、路径及 `git diff --check`。
独立双审精确候选。输入漂移、历史失效或 P1/P2 未闭时保留差异并停止接受。
采用新显式提交回滚。原父与 A1–A15 按原状态。

## 候选交付

本机 CPython 3.13.16 / SQLite 3.53.1 定向套件 50/50，含 8 项 release 测试。
核显式 release、旧水位、两连接的 terminate 竞争、回滚、原回执恢复及
grant 过期时后继 reserve 拒绝。语义和结构双审待完成。
