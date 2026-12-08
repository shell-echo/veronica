# CT525 r36 直接前置观察有效期回归

`accepted`（有限 C3）。

## 范围与权威

accepted r36 member11 第 330 行及 CT522 的 B5-W0559–0560。使用已有合成夹具，补充两个
直接前置消费观察在有效期结束时的拒绝断言，保留各自独立的用途和当前性。正式来源与
Gate 验收仍遵循原阶段要求。本片只验证现有拒绝边界。

| 原父 | 工作 | 阶段 | 覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0606 | B5-W0559 | gate-catalog | partial | 直接 lock 的已过期合成使用观察被拒绝。 |
| O-05-0607 | B5-W0560 | gate-catalog | partial | 直接 Contract 的已过期合成使用观察被拒绝。 |

## 所有权与验证

主会话唯一 writer。白名单为本计划、`plans/README.md`、`STATUS.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`spec/contract/source_inputs/contract_subject_r36/test_integration_predecessors.py`。
本机两版 CPython 3.9/3.13 默认模式运行受影响回归，核映射、路径和链接、`git diff --check`。
独立只读审查精确候选；验证失败、输入漂移或 P1/P2 未闭时停止接受。提交后用新提交回滚。

## 验收

本机 CPython 3.9.6 和 3.13.16 默认模式的 `test_integration_predecessors` 各通过 7/7，
含两个直接前置的已过期观察拒绝。两项原表映射、五条白名单路径、链接及
`git diff --check` 通过。独立语义与结构审查均为 P1/P2/P3 0/0/1。
语义 P3 为观察时点早于 now，且 expires_at 等于 now 的组合拒绝，独立有效期单变量覆盖仍待验。
结构 P3 为实施偏差记录，随验收关闭。无实施偏差。原工作为 `open`，案例为 `not_executed`，
全域 C2/C3 仍 `in_progress`。
