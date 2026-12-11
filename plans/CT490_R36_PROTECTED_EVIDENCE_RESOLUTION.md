# CT490 r36 受保护证据引用解析

`accepted`（有限 C3）。比较一份合成证据包的不可变保护引用，并从具体验证过的
fixture 请求取得相应的实际字节。

## 范围与权威

采用 CT312 的 accepted r36。依据 member11 第 282–292、309–316 行及 member06
第 69–103 行。承接 B5-W0505、B5-W0803 与 [CT487](CT487_R36_EVIDENCE_MANIFEST_BUNDLE_TRACE.md)。
复用 CT488 的清单与字节检查，以及 CT486 的独立 Handling 与 OAD 请求绑定。对选定
保护引用版 Bundle 比对不可变内容，把精确成员、解析引用、表示和 BP03 政策绑到同一
消费方的本次读取请求。核全部前置后调用 fixture resolver，对实际返回的身份、字节长度和
摘要逐项核验。缺失、拒绝、表示漂移和不可解析时保持 `unresolved`。

合成读取前置、内容与当前性限本片 profile。真实来源和跨 owner 权限、实际披露隔离、
删节证明、正式 Contract、Gate 和 Application 分别验收。主会话唯一 writer。
白名单为本计划、`STATUS.md`、`plans/README.md`、`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_EVIDENCE_MANIFEST_BUNDLE_TRACE.md`，以及
`spec/contract/source_inputs/evidence_trust_r36/` 的 `protected_resolution.py`、
`test_protected_resolution.py`、`inline_closure.py`、`current_verification.py` 和 `README.md`。

## 验证、停止与回滚

默认 CPython 3.9、3.13，覆盖成功、验证前拒绝、无结果、错引用/表示/字节、独立选择漂移，
并重跑复用 CT486/CT488 的受影响定向套件。核工作表、白名单、链接、`git diff --check`
并双审精确候选。输入漂移、证明范围不清或 P1/P2 未闭时停止接受。
回滚采用新显式提交。验收登记偏差和 P3 余项。

## 验收

CPython 3.13.16 默认模式 48/48。CPython 3.9.6 为 47 项通过、1 项因 SQLite
拒绝关闭回滚日志而跳过。核 2 项工作及原父、10 个白名单路径、6 个新增链接和
`git diff --check`。复审前补请求、Handling、OAD 的跨条目 revision 冲突及同一
locator revision 跨表示的 Digest 一致性。独立终审均为 P1/P2/P3 0/0/0。
无实施偏差或 P3 余项。原工作与案例为 `open` 和 `not_executed`。
