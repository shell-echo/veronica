# CT444 r36 Provider definition 发行关系

`accepted`（有限 C3）。在 owner-local SQLite 验证 ProviderDefinitionRef
的首次发行、exact successor、幂等冲突及历史恢复。

## 范围与输入

以 CT312 选定的完整 accepted r36 为权威。适用 member01 第 31 行、member03
第 189–204 行、member09 第 15–31 行及有效 ADR-BP02-004-R2 的原事实分配。
承接 CT442 的 PV-W046、PV-W049–055 和 PV-W070。沿用 provider.py 的类型、
canonical 编码和 key 计算。参考现有 Scenario 和 OAD 本地 SQLite 对独立
存储选择及原子回滚的约束。采用一份由调用者独占分配、绑定单个 definition key
的连接，避免共享 head。接口消费独立已选的 expected key、内容、前驱和请求
上下文 Digest，并以同一事务比对本地已提交成员。

首次发行同时记录 claim、immutable revision、own current、idempotency
disposition 和 pending publication intent。后继精确比较自身不可变前驱和历史
标识，本有限 profile 保持 lineage/scope 完全相等。恢复要求独立选定的本地
历史 head，从同一读事务核对并返回原结果和意图。原 authority、真实 source/current、
合法读取、可信原请求评估、物理持久性、完整 Outbox、fencing、runtime/Gate、
projection 与 binding 发行和 C4–C7 各自待后继验收。

## 所有权、验证、停止与回滚

主会话唯一 writer。八路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/R36_PROVIDER_DISPOSITION.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`，以及
`spec/contract/source_inputs/provider_r36/` 下的 `definition_issuance.py`、
`tests/test_definition_issuance.py` 和 `README.md`。

用本机 Darwin arm64 CPython 3.13.16 / SQLite 3.53.1 跑定向和 Provider suite。
验证五成员、范围和 lineage 冲突、前驱精确比较、两连接竞争、重开后只读恢复、
聚合提交失败和历史冲突拒绝。测试临时库只放在仓库内的任务独占目录。核对来源、
工作引用、路径和 `git diff --check`。两位独立只读 reviewer 核精确候选，
P1/P2 归零后接受。输入漂移、权威缺口或证据失效时停受影响接受并保留差异。
回滚采用新显式提交。原父与 P1–P7 案例状态仍按原表。

## 验收

本机 Darwin arm64 CPython 3.13.16 与 SQLite 3.53.1 跑 Provider suite 105/105，
含 12 项定向测试。五个创建成员分别注入失败，后继发布失败保原 head。
两连接覆盖写锁、过期前驱及只读重开恢复。核对工作引用、八路径、链接和 `git diff --check`。

初审发现取出待写字节后重复读取可变输入。定向测试复现候选错误接受。修订用
同一份不可变字节校验、提交与恢复，回归通过。独立语义和结构复审均为
P1/P2/P3 0/0/0。无偏差或 P3 剩余项。原父与 P1–P7 仍为
`open` / `not_executed`。真实发行权威、完整 Outbox、真实 source/current、
合法读取、物理持久性和实际发布需独立验收。
