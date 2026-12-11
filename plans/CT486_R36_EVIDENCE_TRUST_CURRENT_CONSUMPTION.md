# CT486 r36 Evidence Trust 的当前验证消费

`accepted`（有限 C3）。从本地政策日志读取精确选定版本，并为一次合成
验证请求核独立 Handling 与 OAD 观察。

## 范围与权威

采用 CT312 的 accepted r36。依据 member11 第 211–217、289–307 行，
member06 第 69–103 行，承接 [CT483](CT483_R36_EVIDENCE_TRUST_ATOMIC_TRACE.md)
的 B5-W0510、B5-W0519、B5-W0525、B5-W0802、B5-W0803。复用 CT484 验签入口及
[CT485](CT485_R36_EVIDENCE_TRUST_POLICY_LIFECYCLE.md) 本地当前政策读取。
每次验证由独立选定的请求与试验观察绑定同一 actor、action、purpose、目标证据、
表示、目的地和环境。Handling 与 OAD 保留各自引用，OAD 比对精确 Handling。
核当前政策、同一时点和两项观察后方调用测试 verifier。若 verifier 返回后
能观察到本地政策撤回或替换，阻断本次验证结果。

仅核单次合成受保护输入的形状、关联及本地政策变化。BP03 原决定发行、真实
source proof、读取授权和隔离、验证期间跨 owner 原子性、fencing、正式 Gate
及 Application 均由相应阶段验收。主会话唯一 writer。白名单为本计划、`STATUS.md`、
`plans/README.md`、`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_EVIDENCE_TRUST_ATOMIC_TRACE.md`，以及
`spec/contract/source_inputs/evidence_trust_r36/` 下的 `current_verification.py`、
`test_current_verification.py` 和 `README.md`。

## 验证、停止与回滚

默认 CPython 3.9 与 3.13 测试。核正常路径、两个权限观察独立缺失/拒绝、请求和引用
错配、已撤回政策或历史、验证中政策变化及 verifier 失败。核原工作、路径、链接、
`git diff --check` 并独立双审。输入漂移、范围变化、证明不清或 P1/P2 未闭时停止接受。
回滚用新显式提交。验收记录偏差与 P3 余项。

## 验收

CPython 3.13.16 默认模式 25/25。CPython 3.9.6 为 24 项通过、1 项跳过，
其 SQLite 拒绝关闭回滚日志。核 5 项工作、8 个白名单路径、7 个新增链接和
`git diff --check`。独立语义与结构审查均为 P1/P2/P3 0/0/1。P3 余项包括
固定独立期望时替换单个同 owner 的决定引用，以及期望和观察同为拒绝或未知时
的独立回归。无实施偏差。原工作与案例为 `open` 和 `not_executed`。
