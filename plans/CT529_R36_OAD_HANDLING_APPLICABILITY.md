# CT529 r36 派发准备的 Handling 适用性

`accepted`（有限 C3）。

## 范围与权威

按 accepted r36 member04 第 104–138、469–478、498–508、1010 行及 member06
第 69–103、134–142 行，承接 CT465、CT527、CT528。普通 Capability 派发准备需要
独立选定的 BP03 授权政策、当次观察及该政策要求的精确 Handling 引用。
比较政策引用与本地 OAD 使用的政策，复用已提交输入和当前输入观察，并将适用性
绑定到选定操作、主体、用途和载荷。缺失、未知、冲突或无依据的排除均阻止新尝试。

| 原父 | 工作 | 阶段 | 覆盖 | 理由 |
|---|---|---|---|---|
| O-03C-0458 | BC-W0458 | fixtures | partial | 单一普通 Capability 分支的政策适用性、Handling 选择与尝试准备。 |

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`plans/README.md`、`STATUS.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_BP03_CORE_DISPOSITION.md`，及
`spec/contract/source_inputs/approval_use_r36/` 下的 `README.md`、`consumer.py`、
`reservation_store.py`、`dispatch_preparation.py`、`tests/test_consumer.py`、
`tests/test_dispatch_preparation.py`。

用本机 CPython 3.13.16 默认模式运行 approval-use。核原表、链接、白名单及
`git diff --check`。验证有限批准与独立 OAD、正确和错位政策、前置缺失或未知、拒绝后
状态、已有 OAD 历史兼容、已协调重试与历史重放。两位独立 reviewer 审查精确候选。
源漂移、历史解码不兼容或 P1/P2 未关闭时停在候选。用新提交回滚。

## 边界与偏差

普通 Capability 的前置要求取自 accepted r36。本地夹具比较该要求的政策引用和合成
观察。真实政策选择、来源认证、完整 Handling predicate、同版 Conformance 和实际
Gate 继续按原阶段验收。既有本地 OAD 查询和历史字节保留，普通派发的新尝试必须提供
适用性。GitHub SSH 当前中断，在已验收本地 CT528 上准备候选，发布前核对远端漂移。

## 验收

本机 CPython 3.13.16 / SQLite 3.53.1 的 approval-use 套件通过 110/110。
原义务、来源、处置和工作映射、11 条白名单、6 处本地链接及 `git diff --check`
通过。独立语义及结构审查均为 P1/P2/P3 0/0/1，各从精确候选运行内存定向
测试 26/26。结构审查另用 CT528 生成的历史验证重开和旧查询。

P3 余量为当次政策观察引用脱离当前序列、单侧自洽漂移，以及已协调重试中
适用性缺失或 Handling 拒绝及未知的持久回归。独立探针覆盖单侧漂移、拒绝后
状态和恢复同一请求。原父及工作为 `open`，原案例为 `not_executed`。
