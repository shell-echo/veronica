# CT449 r36 approval reservation 本地原子提交

`accepted`（有限 C3）。用 CT448 的 exact allocation 关系处理同一
Operation Authorization key 的 reservation 创建、剩余额度、幂等及发布义务。

## 范围与权威输入

以 CT312 选定的 accepted r36 member01 第 27 行、member04 第 724–730、
781–815 行及有效 ADR-BP03-002-R2 为准。复用 CT443 的 OU36-K03–K06、
A1/A2/A11/A15 与 CT448 的分配校验。用 owner-local SQLite 在单一选定 allocation
上串行，将各 grant 和 reservation 保持独立 current slot。以独立选择的原 grant
版本、上限和 local history checkpoint 为前置。请求完整 identity 的 claim 只
包含 allocation、governed kind、lineage namespace 与 request identity。原 grant、
actor、operation、reservation 及 payload Digest 随请求负载比较。

此片实现 reserve-only 私有 profile，创建时比较 authoritative absence 的本地
前置，随后比较所属 grant 的精确 watermark。提交 exact reservation、immutable
use-state/current slots、request disposition 与 durable pending publication 一并
成立。恢复以独立选定的本地历史 checkpoint 核原提交记录。该 profile 仅接受自身跟踪的 reservation 历史。运行中的连接核对已观察的
最新 checkpoint，重开依赖调用方独立保留并提供最新已提交 checkpoint。
历史恢复使用原命令和独立本地 checkpoint，可在原 grant 撤销后恢复原回执。
实际 grant 认证、合法读取、consumed/released successor、OAD 发行、完整
Outbox、物理事务、真实 dispatch 及运行 Gate 按原条件验收。

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单是本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/R36_OAD_USE_DISPOSITION.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`，以及
`spec/contract/source_inputs/approval_use_r36/` 的 `reservation_store.py`、
`tests/test_reservation_store.py`、`README.md`。

本机 CPython 3.13.16 / SQLite 3.53.1，连接使用仓库内任务独占临时库。
验证最后额度竞争、五成员提交、失败回滚、track 的 per-grant 独立性、同请求
恢复、payload 冲突、历史缺失、错误 allocation 和旧 grant revision。
核工作引用、链接、路径及 `git diff --check`，精确候选独立双审。输入漂移、
出现未知权威、缺失历史或 P1/P2 未闭时保留差异并停止受影响接受。
回滚用新显式提交。原 139 父、43 工作及 A1–A15 按原状态。

## 验收

本机 CPython 3.13.16 / SQLite 3.53.1 定向套件 27/27，含 14 项事务测试。
两个不同 operation identity 分别在独立连接竞争同一 grant 末次额度，仅一个
事务提交并保留 pending 意图。另覆盖 grant 独立水位、成员失败回滚、请求冲突、
grant 撤销后的只读恢复、已知历史一致回退和空库重开拒绝。

最终语义复审为 P1/P2/P3 0/0/0，结构复审为 0/0/1。原 P2 均关闭。P3
剩余项为完整库以合法旧 checkpoint 构造 store 的单独断言。已测试旧 checkpoint
的恢复请求、完整库回退和使用已提交 checkpoint 重开空库。八路径、链接、工作
引用和 `git diff --check` 通过。无偏差。原 139 父、43 工作及 A1–A15 保持
`open` / `not_executed`。真实 grant 认证、consumed/released successor、OAD
发行、实际发布和物理持久性待后继验收。
