# CT530 r36 派发准备的原观察证明

`accepted`（有限 C3）。

## 范围与权威

按 accepted r36 member04 第 104–138、480–508、1010 行与 member06 第
69–103、134–142 行，承接 CT529。BP04 在登记一次新普通 Capability 尝试前，
分别核 BP03 授权政策适用性和 Data Handling Authority 的当前 Handling 观察。
分别向独立注入的验证器提交原 owner、准确观察内容以及同一请求的完整摘要，
绑定操作、用途、派发请求身份、期望前置及当次时间。验证后复读 BP03 本地 cut。
未知、无效、跨 owner 或跨请求重放阻止新尝试，精确历史回放保持原口径。

| 原父 | 工作 | 阶段 | 覆盖 | 理由 |
|---|---|---|---|---|
| O-03C-0458 | BC-W0458 | fixtures | partial | 两份合成原观察分别验证并绑定一次派发请求。 |

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`plans/README.md`、`STATUS.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_BP03_CORE_DISPOSITION.md`，以及
`spec/contract/source_inputs/approval_use_r36/` 下的 `README.md`、
`dispatch_preparation.py`、`tests/test_dispatch_preparation.py`。

用本机 CPython 3.13.16 默认模式运行 approval-use，核原表、路径、链接和
`git diff --check`。验证两份独立证明、错误 owner、签名篡改、请求和证据漂移、
重试重放及验证中本地 OAD 变更。两位独立 reviewer 审精确候选。输入漂移、旧历史
不可恢复或 P1/P2 未关闭时停在候选，回滚用新提交。

首轮审查补查证明编码的 Unicode 标量边界和同步验证回调中的仓库重入。
证明使用严格 UTF-8，验证期间同一派发日志拒绝重入，新增回归覆盖两条拒绝路径。

## 边界与偏差

沿用 CT484 的独立验证器接口模式和标准库 HMAC 测试原语。CT484 的 Evidence 类型
属于 Gate 证据且绑定专用上下文，本片使用私有派发证明输入以保持原职责。实际验收
还需真实 root、当前 trust、合法读取、可靠时间、跨 owner 顺序及完整 Handling 证据。
GitHub SSH 当前中断，从已验收本地 CT529 验证，发布前重新核对远端。

## 验收

本机 CPython 3.13.16 / SQLite 3.53.1 的 approval-use 套件通过 115/115。
原义务、处置和工作双向映射、8 条白名单、6 处本地链接及 `git diff --check`
通过。两路独立终审均无 P1/P2，各从精确候选通过派发定向 19/19。终审另以
内存对照确认 Unicode 代理拒绝以及验证回调中的迟到证据同步重入被阻止。
结构终审指出的总表旧计数已同步。

P3 为单独的 cut 漂移回归。独立探针已确认验证过程中发行另一份 OAD 后，即使
目标 OAD 仍可局部复核，cut 变化也会阻止新尝试。该断言尚待写入常规回归。
原父及工作为 `open`，原案例为 `not_executed`。全域 C2/C3 仍进行中。
