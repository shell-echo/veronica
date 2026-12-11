# CT533 r36 派发读取准入的独立认证

`accepted`（有限 C3）。以 CT532 为基线。

## 范围与权威

按 accepted r36 member04 第 104–138、469–508、1010 行及 member06 第 69–103、
134–142 行，为普通 Capability 派发的两条读取准入分别验证 Lineage 读方、读取
Handling、读取 OAD 和原 owner 披露的证明。核独立选定的验证材料、当前信任 cut、
读取请求与时点、逐项决定及直接前置。完成全部准入证明验证后才验证原观察，
登记前复核签发信任、准入和本地 OAD。缺失、错签、撤销或漂移阻止新尝试。

| 原父 | 工作 | 阶段 | 覆盖 | 理由 |
|---|---|---|---|---|
| O-03C-0458 | BC-W0458 | fixtures | partial | 两条合成读取链的分权认证和消费点复核。 |

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`plans/README.md`、`STATUS.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_BP03_CORE_DISPOSITION.md`，及
`spec/contract/source_inputs/approval_use_r36/` 下的 `README.md`、
`dispatch_trust.py`、`dispatch_source_access.py`、`dispatch_preparation.py` 和
`tests/test_dispatch_preparation.py`。

用本机 CPython 3.13.16 默认模式运行 approval-use，核原表、白名单、链接和
`git diff --check`。覆盖逐项缺失及错签、跨读取重放、旧信任、撤销、复读变化、
历史回放、重试及无状态变更。两位独立 reviewer 审精确候选。原输入漂移、历史
不兼容或 P1/P2 未关闭时留在候选。用新提交回滚。

初审要求保留原来源证明层的独立回归。以当前读取准入证明配旧来源证明，分别核对
信任 cut、Handling 观察引用、读取观察及协调后请求的变化。

## 边界与偏差

复用 CT531 的信任绑定、版本化观察和验证回调，测试沿用标准库 HMAC。受限
证明交换属于候选 fixture。真实 trust provisioning、原 owner 读权限和披露、
独立当前来源、实际动作时点及同版 Conformance 继续按原阶段验收。

## 验收

本机 CPython 3.13.16 / SQLite 3.53.1 的 approval-use 套件通过 124/124。
原义务、处置和工作映射、10 条白名单、6 处本地链接与 `git diff --check` 通过。
两路独立终审均无 P1/P2/P3，分别从精确候选通过派发定向 28/28。初审指出的
原来源回归已补强，使用当次有效准入证明分别核信任 cut、披露和 Handling 观察、
协调重试请求的旧来源证明拒绝。独立探针核逐项验证顺序、角色、材料和前置。

原父及工作保持 `open`，原案例为 `not_executed`。真实信任配置、原 owner 披露及
动作边界待后续验收。全域 C2/C3 仍在进行。
