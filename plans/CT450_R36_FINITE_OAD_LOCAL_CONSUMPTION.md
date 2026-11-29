# CT450 r36 有限额度 OAD 与消费同提交

`in_progress`（有限 C3）。在 CT449 的单 allocation 本地事务内提交一份 exact
authorized OAD、恰一个 reservation 的 consumed successor、更新后的 use-state、
独立 current slots、请求处置及发布/适用审计义务。

## 范围与权威

以 CT312 选定的 accepted r36 为准，使用 member01 第 27 行、member04 第
817–844 行与有效 ADR-BP03-002-R2，对应 OU36-K07、K08、K11 及 A3–A6、A10。
复用 CT448 的分配比较和 CT449 的同键日志、watermark、幂等与 pending publication。
以独立选定的精确原授权内容、policy/current 引用与顺序观察为前置，比较候选 OAD
与 exact current reservation。unknown 顺序或非 authorized 候选无提交。完整原
认证/合法读取、真实撤销排序、release、非正向 OAD 发行、AuditRecord、实际发送、
物理事务、运行 Gate 继续独立验收。

维持 CT449 的历史编码。可由精确历史请求恢复原回执和义务，恢复不触发第二次
消费。成功回执属本地关系验证，保留 unresolved、不可使用及无运行许可。

## 所有权、验证、停止与回滚

主会话唯一 writer。九路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/R36_OAD_USE_DISPOSITION.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md` 和
`spec/contract/source_inputs/approval_use_r36/` 的 `README.md`、
`reservation_store.py`、`consumption.py`、`tests/test_consumption.py`。

用本机 CPython 3.13.16 / SQLite 3.53.1 验证 exact OAD 和 consumed successor、
五类 current/幂等与义务关系、unknown 拒绝、竞争、原子回滚、恢复及旧事件兼容。
适用审计义务只记录待办。核路径、链接及 `git diff --check`，由两位独立 reviewer
复核精确候选。发现输入漂移、未明权威、原子断裂或 P1/P2 未闭时停止受影响接受，
保留差异。回滚用新显式提交。原 139 父、43 工作和 A1–A15 按原状态。

## 候选交付

本机 Darwin arm64 CPython 3.13.16 / SQLite 3.53.1 定向套件 38/38，含 11 项
消费测试。覆盖 OAD 内容与原操作绑定、unknown 顺序和非正向拒绝、原水位、两个
连接竞争、审计义务失败回滚、历史恢复和旧 reservation 兼容。独立双审待完成。
