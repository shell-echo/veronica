# CT439 r36 Scenario 待发布义务恢复

`accepted`（有限 C3）。为 CT321 已写入的 Scenario 待发布义务提供 owner-local
恢复入口。发布准备方在一次 SQLite 只读事务内校验独立检查点与完整登记历史，
按预选事件身份和登记回执 Digest 取得原义务。

## 范围与输入

CT312 选定的完整 accepted r36 为权威。适用 member01 第 39 行及 publication
一致性和故障收敛段，member10 注册与恢复要求及有效 ADR-BP05-001-R2，
member08 的 Publication and incoming application 定义后继 Outbox/attempt/receipt
边界。C2 关联 SC36-K03、SC36-K05、S7。

复用 CT321 完整快照、事件绑定与已准入 SQLite/codec。快照验证和义务查询使用
同一事务。原登记回执是恢复的内部记录。后继需按 member08 提供独立目的地、用途、
规范 payload、准入与物理投递证据。输出仅含事件和原登记回执字节，由原 owner 控制。
查询只读。传输结果由后继独立记录。

## 所有权与验证

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md` 和
`spec/contract/source_inputs/witness_scenario_r36/` 下的 `registration.py`、
`tests/test_registration.py`、`README.md`。

沿用 registration suite，验证独立预选的检查点、事件与回执 Digest 精确绑定，
重开只读连接后可重复恢复早期义务，缺失或错配时拒绝，后续注册的缺失义务也会阻断恢复。
核 CSV 关联、范围与 `git diff --check`，精确候选由两位独立只读 reviewer 复核。

## 停止与回滚

若完整历史、预选输入或写入范围失效，或必要审查未关闭，保留差异并停止受影响操作。
回滚使用新显式提交。真实 source/current、合法读取、Outbox 全载体与传输、物理事务、
fencing、运行 Gate、全域 C2/C3 仍待验收。

## 验收

- 已准入的 registration suite 实跑 27/27 通过。只读重开后可重复恢复较早登记的
  待发布义务。过期检查点、同序号异 Digest、事件与回执错配及历史缺失均拒绝。
- 独立语义与边界审查各为 P1/P2/P3 0/0/0。两路均静态检查精确候选。已核对
  七路径白名单、SC36-K03/K05/S7 的工作关联与 `git diff --check`。
- 片内无已知偏差。S7 与关联父项保持 `open` / `not_executed`。
  完整 Outbox 载体、独立检查点认证、合法披露和实际投递仍待后继验收。
