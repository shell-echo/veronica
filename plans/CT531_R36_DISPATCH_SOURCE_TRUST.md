# CT531 r36 派发证明的当前签发信任

`accepted`（有限 C3）。

## 范围与权威

按 accepted r36 member04 第 104–138、480–508、1010 行与 member06 第
69–103、134–142 行，承接 CT530。在普通 Capability 派发的合成验证中，为
BP03 政策与 Data Handling Authority 分别选定原签发者、验证材料及其信任绑定。
读取与证据验证分开的当前观察，核精确操作边界、绑定、半开有效期、当次 tick
及受约束的本地验证材料。两份证明均覆盖其当次信任 cut，验证完成后重新读取
两个 cut 与原本地 OAD。缺失、漂移、过期和撤销阻止新尝试，精确历史回放保持。

| 原父 | 工作 | 阶段 | 覆盖 | 理由 |
|---|---|---|---|---|
| O-03C-0458 | BC-W0458 | fixtures | partial | 两条合成签发信任绑定、当次验证和复读。 |

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`plans/README.md`、`STATUS.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_BP03_CORE_DISPOSITION.md`，以及
`spec/contract/source_inputs/approval_use_r36/` 下的 `README.md`、
`dispatch_trust.py`、`dispatch_preparation.py` 和 `tests/test_dispatch_preparation.py`。

本机 CPython 3.13.16 默认模式实跑 approval-use，核原表、路径、链接和
`git diff --check`。验证两条独立来源、错误版本、过期、撤销、验证中变更、
重试重放和本地历史。两位独立 reviewer 核精确候选。输入漂移、历史不兼容或
P1/P2 未关闭时停在候选。用新提交回滚。

初审发现适配器返回的区间端点应与选定字段执行同一严格类型检查。复读先核完整
绑定，再比较内容。新增回归验证复读收到布尔端点时拒绝，恢复正确观察后可重新准备。

## 边界与偏差

复用 CT530 的验证回调及 CT484–CT486 的选定绑定、当前观察和复读模式。
既有 Evidence Trust 类型绑定其 Gate 上下文。本片把信任观察作为来自独立只读
适配器的合成输入，并通过测试材料核对证明。实际根选择、信任观察来源认证、
合法读取及跨 owner 在动作时点的验证继续按原阶段验收。GitHub SSH 当前中断，
从已验收本地 CT530 验证，发布前重新核对远端。

## 验收

本机 CPython 3.13.16 / SQLite 3.53.1 的 approval-use 套件通过 118/118。
原义务、处置和工作映射、9 条白名单、6 处本地链接及 `git diff --check` 通过。
两路独立终审均无 P1/P2，分别从精确候选通过派发定向 22/22。初审 P2 已关闭，
两次信任读取复用严格字段校验。结构终审指出的总表旧计数已同步。

常规回归余量为信任读取异常、信任读取回调重入，以及撤销后的精确历史回放与新
协调重试。独立内存探针已核这些路径。原父和工作保持 `open`，原案例为
`not_executed`，全域 C2/C3 仍在进行。
