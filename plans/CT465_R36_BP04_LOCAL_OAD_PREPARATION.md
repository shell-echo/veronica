# CT465 r36 BP04 派发准备消费本地 OAD

`accepted`（有限 C3）。在 CT350 的普通 Capability 派发准备路径接入
CT458 的本地 OAD 比较，验证两方对同一精确操作的引用及每次新尝试的前置检查。

## 范围与权威

采用 CT312 选定的 accepted r36。直接输入是 member04 第 119–140、
489–508、838–844 行，member06 第 98–103、134–142 行，member08 第
60–64、115–141 行及 ADR-BP03-002-R2 第 1893–1899 行。
接续 CT464，关联 OU36-AT-W11、OU36-K11、OR-W0339、OR-W0353 与 R4W-0153。
复用 CT350 的本地派发知识和 CT458 的只读事务。选定 profile 限于普通
Capability invocation 的尝试准备。BP04 的独立 request 与选定 OAD 比较
完整 Ref、操作 Ref、actor 与四维 lineage，以及 payload Digest。

新尝试排除缺失、未知、失效或不匹配的 OAD 复核，独立保留原 BP04 前置。
原请求重放返回历史知识。复核发生在串行的本地尝试登记前，源观察均为合成
前置。真实 source/current、完整 payload 到应用路由的绑定、适用
Handling 与受保护读取、跨 owner 顺序、真实执行关口的再次核验、物理
fencing/事务、transport、运行 Gate 和 C4–C7 按各自条件验收。

## 所有权、验证、停止和回滚

主会话唯一 writer。十路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_OAD_USE_DISPOSITION.md`，以及
`spec/contract/source_inputs/` 下的 `dispatch_r36/dispatch.py`、
`approval_use_r36/dispatch_preparation.py`、`approval_use_r36/reservation_store.py`、
`approval_use_r36/tests/test_dispatch_preparation.py`、`approval_use_r36/README.md`。

实跑原 Dispatch launcher 和 CPython 3.13.16 / SQLite 3.53.1 的 approval-use
套件。核首次准备、独立输入的 exact 匹配、拒绝后状态、消费后额度、限制后的
重放与新尝试、原检查及坏日志。检查路径、链接、原工作和 `git diff --check`。
精确候选交两位独立 reviewer。源漂移、原接口兼容性变化或 P1/P2 未闭时
保留差异，停止受影响验收。回滚用新显式提交。原工作和案例状态按原表，
偏差和余项随验收记录。

首审发现历史解码对部分损坏结构抛出底层异常。修订白名单加入 BP03 日志解码
位置，仅归一损坏历史读取结果。验证增加不可恢复结构、超大整数与深层
嵌套输入的拒绝和只读回滚检查。

## 验收

CPython 3.13.16 / SQLite 3.53.1 的 approval-use 99/99，含 8 项组合回归。
原 Dispatch launcher 在 Python 3.9.6 为 23/23。核十路径、五个新增本地链接、五个原工作及
`git diff --check`。原 C3 父和案例状态为 `open` / `not_executed`。

首审发现模块路径造成 CT350 类型重复，以及部分损坏日志泄漏底层解码异常。
改用 CT350 的 `dispatch` 类型，归一历史解码失败。拒绝时读事务结束，原
派发知识保留，恢复日志后同一请求可首次登记。语义及结构独立复审各为
P1/P2/P3 0/0/0。无未决 P3 或实施偏差，白名单已在修正前更新。
真实执行关口、跨 owner 当前性证明和原 C3 父继续开放。
