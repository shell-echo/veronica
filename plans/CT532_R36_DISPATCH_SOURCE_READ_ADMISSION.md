# CT532 r36 派发证据的普通读取准入

`accepted`（有限 C3）。

## 范围与权威

承接 CT530–CT531。按 accepted r36 member04 第 104–138、469–508、1010 行
及 member06 第 69–103、105–142 行，对单个普通 Capability 派发需要的政策与
Handling 观察，核对各自的普通读取准入。以独立选定的读方及读取条件绑定同一
派发请求、确切证据目标与产品边界，分别核读取 Handling、最终 OAD 和原 owner
披露观察，且保持三者的单向依赖。读取 Handling 及 OAD 使用与业务动作分别发行的
身份。证明覆盖对应读取准入，验证后分别核其当前观察及既有信任和本地 OAD。
缺失、未知、拒绝或漂移阻止登记新尝试。

| 原父 | 工作 | 阶段 | 覆盖 | 理由 |
|---|---|---|---|---|
| O-03C-0458 | BC-W0458 | fixtures | partial | 两份派发证据的读取前置与受限消费。 |

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`plans/README.md`、`STATUS.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_BP03_CORE_DISPOSITION.md`，及
`spec/contract/source_inputs/approval_use_r36/` 下的 `README.md`、
`dispatch_source_access.py`、`dispatch_preparation.py` 和 `tests/test_dispatch_preparation.py`。

本机 CPython 3.13.16 默认模式运行 approval-use，核原表、白名单、链接及
`git diff --check`。验证两个目标均须准入、作用域与读方错配、原 owner 拒绝、
业务决策混用、观察漂移、重试与历史回放。两位独立 reviewer 核精确候选。
原输入漂移、历史不兼容或 P1/P2 未关闭时留在候选。用新提交回滚。

初审补核读取决策本身的内容承诺。读取 Handling、OAD 和披露各自绑定完整读请求、
判定与原前置。当前观察另绑定其不可变决策和当次 tick。跨请求沿用旧决策应拒绝。

## 边界与偏差

复用原读准入的独立输入与精确比较方式，以及 CT531 的信任读取和验证器。
本片以独立适配器提供合成准入及已取得的证明，覆盖消费侧拒绝和绑定。
原始读权限的认证与实际披露、完整前置证据和跨 owner 顺序按原阶段验收。
member04 的 A/B 规则保留在其原本的 OAD 特定读取语境。

## 验收

本机 CPython 3.13.16 与 SQLite 3.53.1 的 approval-use 套件通过 122/122。
原义务、处置与工作映射、9 条白名单、6 处本地链接及 `git diff --check` 通过。
两路独立终审均无 P1/P2，各从精确候选通过派发定向 26/26。初审 P2 已关闭，
每项读取决定及其当前观察分别核对自己的摘要和单向前置。

P3 为常规回归粒度。跨作用域用例共同更换三项决定，独立探针已逐项验证决定、
前置、结果和时点错配，并覆盖适配器异常后恢复、历史回放及新重试。
原父和工作保持 `open`，原案例为 `not_executed`。全域 C2/C3 仍在进行。
