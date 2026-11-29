# CT437 r36 Scenario 注册结果恢复

`accepted`（有限 C3）。为 Scenario 注册结果未知的调用方提供独立只读恢复入口。该入口在一次
owner-local SQLite 读事务中验证完整历史与独立给定的检查点，按原逻辑 key、注册请求、
精确 Scenario Ref 和原 context Digest 找回原回执。

## 输入与范围

领域依据为 CT312 选定的完整 accepted r36，重点是 member01 第 39 行与 216–223 行、
member10 第 25–49 行和 S6/S7，以及有效 ADR-BP05-001-R2 中对应的注册和恢复要求。
C2 工作为 SC36-K05 及 SC36-S06、SC36-S07，直接关联 O-05-0001、O-05-0854，
上下文关联 O-05-0847。原 case 状态沿用表中 `not_executed`。

复用 CT321 已准入的 SQLite 事务、完整历史校验、精确 Ref 与请求载荷编码。三种可选
路径的语义不同。重新调用 register 可能创建新事实。单独查询 request 行无法核对整体
历史和独立检查点。沿用同一事务的只读路径可以重用现有证据并保持原事务边界。
检查点必须由调用方独立获得，缺失、漂移、未知请求及变更载荷均拒绝。查询成功返回原
回执及其历史检查点，即使已经有后续注册。其他源的当前性仍由各原 owner 提供。

[完整 r36 输入](contract_foundation/BLUEPRINT_INPUT_SCOPE.md) ·
[Scenario C2 处置](contract_foundation/R36_SCENARIO_DISPOSITION.md) ·
[CT321](CT321_R36_SCENARIO_REGISTRATION.md)

## 所有权与验证

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md` 以及
`spec/contract/source_inputs/witness_scenario_r36/` 下的 `registration.py`、
`tests/test_registration.py`、`README.md`。

沿用已准入的 CT319 工具视图，运行 registration suite。覆盖响应丢失后 reopen、
后续版本共存、未知请求、检查点缺失或漂移、精确 key/Ref/context、历史损坏，以及
只读查询无写入。按 C2 原表核对 SC36-K05、S6/S7 及其父关联，并核白名单、
本地链接和 `git diff --check`。两位未参与实现者审查精确候选的语义和边界。
P1/P2 关闭后记录结论并接受，P3 记录为剩余风险。

## 停止条件与回滚

发现输入漂移、检查点与历史未在同一事务比较、查询可能写入、越出白名单或 P1/P2
未闭合时停受影响操作并保留差异。回滚用新提交。此片只提供 owner-local 恢复关系。
真正的权威检查点取得、实际独立认证、合法普通读、物理事务、发布交付、运行 Gate、
全域 C2/C3 与后继成熟度仍待验收。

## 验收

- 已准入 launcher 的 registration suite 实测 25/25 通过，含 3 项新增恢复测试。
  已核对 SC36-K05 的正反向来源定位、父关联、原状态、七文件白名单和 `git diff --check`。
- 语义复审 P1/P2/P3 为 0/0/1，结构复审为 0/0/0。仓库外临时写入已改为仓库内
  独占目录，测试退出后清理。审查为静态核对，请求模型已显式指定，独立后端元数据不可见。
- 剩余 P3 为同 key、同序号、异合法 Digest 的独立测试仍缺，当前实现比较完整检查点。
  此偏差限制回归覆盖。原父与 S6/S7 仍为 `open` / `not_executed`。
