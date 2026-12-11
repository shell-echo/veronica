# CT484 r36 Evidence Trust 政策和发行者绑定

`accepted`（有限 C3）。对一个选定的 Gate artifact class 和 issuer 比对精确
政策、受保护验证引用和本次证据上下文，调用独立的 fixture 验证器。

## 范围与权威

采用 CT312 的 accepted r36。依据 member11 第 294–307 行及有效
`ADR-BP05-002-R1` 第 3779 行。承接 [CT483](CT483_R36_EVIDENCE_TRUST_ATOMIC_TRACE.md)
的 B5-W0514–0519、B5-W0521–0525 和 B5-W0802。独立选择政策、精确 artifact
上下文和本次验证时点。政策比较须精确绑定 scope、issuer、方法、key 与
受保护验证引用、BP03 政策、有效性和撤回输入。独立提供的测试观察比较政策
和 key 当前性。验证器使用同一策略与证据上下文生成的测试字节，缺失或失败
保持 `unresolved`。用标准库 HMAC-SHA256 验证合成样例，延续 CT52 的隔离
验证思路。正式机制选择、验证根和 key custody 依据后继适用权威输入。

本次范围限单发行者、单类和一次本地验证。政策首发、同键后继、真实认证、
合法读取、真实 current、证据集和 7 项全部检查、结果签发及实际 Gate 各有独立验收。
主会话唯一 writer。白名单限本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_EVIDENCE_TRUST_ATOMIC_TRACE.md`，以及
`spec/contract/source_inputs/evidence_trust_r36/` 下的 `model.py`、`test_model.py` 和 `README.md`。

## 验证、停止与回滚

默认 CPython 3.9 和 3.13 执行定向验证。核独立选择、精确方法和作用域、缺失
或无法验证的 issuer、未知政策、失效与撤回、跨上下文 proof、失败后不继续使用。
核原工作、白名单、链接和 `git diff --check`。独立双审精确候选。
遇输入漂移、范围实质变化、验收边界不清或 P1/P2 未闭时停止接受。
回滚采用新显式提交。验收记录偏差和 P3 余项。

## 验收

CPython 3.9.6 和 3.13.16 默认模式各通过 8/8。核 12 条原工作、8 个白名单
路径、6 个新增链接及 `git diff --check`。修正后，验证引用未登记返回 `unresolved`，
实际证据单独漂移会在调用验证器前停止。独立语义及结构复审均为 P1/P2/P3 0/0/1。
P3 余项是补充信任观察到单次具体读取的适用范围说明，实际 BP03 授权属后继验收。
无实施偏差。原工作与案例为 `open` 和 `not_executed`。
