# CT569 r36 冻结决定的 BP04 受保护发布与 BP02 消费

`in_progress`（有限 C3）。在显式零公开目标下，连接 BP05 冻结/撤回持久发布意图、BP04 受治理发布与交付流，以及 BP02 独立消费与状态收敛，严格保持三个 owner 的独立持久化与权限边界。

## 范围与权威

依据 accepted r36 member12 第 51–72、133–135、140 行及 ADR-BP05-003-R1，承接 [CT562](CT562_R36_KERNEL_FREEZE_DECISION_COMMIT.md)、[CT563](CT563_R36_KERNEL_FREEZE_REVOCATION.md) 与 [CT564](CT564_R36_KERNEL_FREEZE_HISTORY_CONSISTENCY.md)。[冻结追溯](contract_foundation/R36_KERNEL_FREEZE_TRACE.md)

- **Scope**：
  1. **BP05 受保护发布意图只读入口**：在 `FreezeDecisionStore` 新增 `read_publication(...)`，要求独立 `PUBLICATION_READ_PURPOSE` 证明帧及 `_frame_consistency_problem`（含 `history_refs`）校验，只读返回已提交决定或撤回的精确 `outbox` 发布意图字节，不修改 BP05 状态。
  2. **BP04 受治理发布存储（`FreezePublicationStore`）**：独立 SQLite 持久化（`PRAGMA read_uncommitted == (0,)`、`synchronous=FULL`、`BEGIN IMMEDIATE`、容错 `ROLLBACK`、`sqlite_master` 表集合校验）；只从 BP05 `read_publication` 消费已提交意图，校验独立 BP03 写授权证明、顺序前驱与幂等请求；同载荷重放返回 `historical=True` 不重复发布；明确区分传输发布与 BP02 最终消费（`bp02_applied=False`）。
  3. **BP02 独立消费存储（`FreezeActivationConsumerStore`）**：独立 SQLite 持久化；只从 BP04 `read_delivery(...)`（受独立 `DELIVERY_READ_PURPOSE` 保护证明）接收精确发布信封，禁止由 GateResult 或 candidate 直接推激活；核对精确空目标集合（非空/冲突目标拒绝）、预期前驱（过期/乱序 head 拒绝）、同载荷重复应用幂等（不二次激活）、撤回失效（停止当前消费并保留历史），且不创建 operation authorization、Module admission 或 production grant。
  4. **测试与文档**：新增 `test_kernel_freeze_publication.py` 覆盖正常冻结发布/消费、撤回发布/消费、同载荷重放、冲突载荷/目标/过期 head、未授权读取、故障回滚、重启恢复与并发竞争；同步更新 `contract_subject_r36/README.md` 与 `R36_KERNEL_FREEZE_TRACE.md`。
- **Non-goals**：不扩展非空公开目标集合、不替代目标环境真实网络传输/在途工作收窄与对账、不创建业务授权/Module 准入/生产批准、不改变原父 `open` 或原案例 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`1604631ffc014aafde40e3f0855173d8952340e8`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT569_R36_KERNEL_FREEZE_PUBLICATION_AND_CONSUMPTION.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_KERNEL_FREEZE_TRACE.md`
  - `spec/contract/source_inputs/contract_subject_r36/README.md`
  - `spec/contract/source_inputs/contract_subject_r36/kernel_freeze_decision_store.py`
  - `spec/contract/source_inputs/contract_subject_r36/kernel_freeze_publication.py`
  - `spec/contract/source_inputs/contract_subject_r36/test_kernel_freeze_publication.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 默认断言模式实跑 `test_kernel_freeze_publication`、`test_kernel_freeze_revocation`、`test_kernel_freeze_decision_store`、`test_kernel_freeze_predecessors` 与 `evidence_trust_r36.test_authenticated_inline`。
  - `git diff --check`、白名单核对、新增相对链接检查。
  - 未参与实现的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：权威输入漂移、修改越出白名单、任一 Python 版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 原义务映射

| 原父 | 工作 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0777 | B5-W0730 | freeze-activation | partial | BP04 仅从 BP05 持久发布意图经受保护读取发布，不写 BP05/BP02 事实且不以发布代消费。 |
| O-05-0778 | B5-W0731 | freeze-activation | partial | BP02 仅从 BP04 交付流消费精确空绑定，同载荷幂等不二次激活，拒绝目标冲突与过期 head。 |
| O-05-0779 | B5-W0732 | freeze-activation | partial | 冻结发布与消费结果显式保持不创建 operation authorization。 |
| O-05-0780 | B5-W0733 | freeze-activation | partial | 冻结发布与消费结果显式保持不创建 Module admission。 |
| O-05-0781 | B5-W0734 | freeze-activation | partial | 冻结发布与消费结果显式保持不创建 production grant。 |

原父为 `open`，原案例为 `not_executed`。

## 偏差与剩余风险

- 待实施与验收后记录。
