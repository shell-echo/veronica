# CT574 r36 BP03 两级 Grant（WorkOrder → AgentRun）发行、单调收缩与撤销

`accepted`（有限 C3）。承接 [CT570 收口缺口总账](contract_foundation/R36_C2_C3_CLOSEOUT_GAP_LEDGER.md) 阶段 A 剩余专项子片（关闭 G1 的 BP03 侧），在 `spec/contract/source_inputs/capability_grant_r36/` 建立 BP03 `Authorization Authority` 独立本地 SQLite 两级 Grant 存储 `grant_store.py`，覆盖 `ExecutionGrantSnapshot → WorkOrderCapabilityGrant → AgentRunCapabilityGrant` 的严格单调收缩、同 BP03 Grant 键槽位原子认领、父子并发收缩/撤销竞争、不批量改写子历史的祖先链当前消费校验与受保护恢复。

## 范围与权威

依据 accepted r36 `04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md` 第 92–140 行（Authorization lineage and contraction）与第 510–650 行（WorkOrder and AgentRun grant authority and source boundary）。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/capability_grant_r36/`（兼容 CPython 3.9 与 3.13）：
     - `grant_store.py`：`TwoTierGrantStore`（`BP03 Authorization Authority` 独立 SQLite 存储，绑定唯一 BP03 Grant 键 `(scope, authority, lineage, work_order_identity)`）：
       - `GrantBounds` 严格单调收缩（`capabilities`/`operations`/`targets` 非空子集、无通配符、`max_uses` 单调非增、`[valid_from, valid_until)` 单调收窄），任意维度扩大均 fail-closed 拒绝；
       - `issue_work_order_grant`：校验活跃且新鲜的 `CommercialGrantSnapshot` 与 expected-absent 槽位/身份，原子认领唯一 `WorkOrderCapabilityGrant` 槽位；
       - `issue_run_grant`：支持 `root` 与 `child`（兄弟独立槽位），强制校验当前 `WorkOrder` Grant 及完整祖先链均活跃且未过期、严格收缩上游边界，绑定不可变 `ancestor_chain`；
       - `narrow_grant` 与 `revoke_grant`：expected-current CAS 推进不可变版本，已撤销 Grant 不可恢复或再收缩；撤销父 Grant 不批量改写子历史，而是由同键并发序列化与消费侧当前祖先链校验阻断继续使用；
       - `read_current_consumable`：先验受保护 `VerificationFrame` 再读库，校验目标 Grant、完整当前祖先链及商业来源投影全部活跃且未过期，返回一致祖先切面；
       - `recover`：受保护历史回执读取（撤销后仍可合法读历史而不恢复权限）；
       - 所有回执与 outbox 显式保持 `execution_created=False`、`operation_dispatched=False`、`capacity_reserved=False`、`credential_minted=False`、`commercial_fact_mutated=False`。
     - `test_grant_store.py` 与 `README.md`：覆盖完整两级 Grant 发行/子派生/收缩/撤销闭环、任意维度扩大拒绝、跨 lineage 拒绝、商业来源过期/撤销拒绝、父撤销阻断子消费而不改写子历史、父收缩与子派生并发竞争、幂等重放冲突、SQLite 故障回滚、多余表篡改拒绝与冷重启受保护恢复。
- **Non-goals**：不替代 BP01 `WorkOrder`/`AgentRun` 创建（CT571）、不替代 `OperationAuthorizationDecision` 或 `CredentialGrant` 发行、不替代 Artifact 资格消费（CT575）、不改变原父 `open` 或原案例 `not_executed` 状态、不声明正式 Gate 或目标环境运行证据。

## 所有权、验证、停止与回滚

- **Execution baseline**：`012fe413b1ac9920c8bce565f5f9f9a43206c832`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT574_R36_TWO_TIER_CAPABILITY_GRANT.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `spec/contract/source_inputs/capability_grant_r36/README.md`
  - `spec/contract/source_inputs/capability_grant_r36/grant_store.py`
  - `spec/contract/source_inputs/capability_grant_r36/test_grant_store.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 默认断言模式实跑 `capability_grant_r36.test_grant_store` 及共享底层 `evidence_trust_r36.test_authenticated_inline`。
  - `git diff --check`、白名单核对、新增相对链接检查。
  - 未参与实现的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：权威输入漂移、修改越出白名单、任一 Python 版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 原义务映射

| 原父 | 规范节 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| member04 L92–140 | Authorization lineage and contraction | two-tier contraction | partial | `ExecutionGrantSnapshot → WorkOrderCapabilityGrant → AgentRunCapabilityGrant` 全维度严格单调收缩，禁止空维度通配与扩大。 |
| member04 L510–650 | WorkOrder and AgentRun grant authority & source boundary | local serialization, revocation & current cut | partial | BP03 独立 Grant 键下槽位原子认领、同键父子序列化、撤销不改写子历史且消费侧强制核验当前祖先链与商业来源。 |

原父为 `open`，原案例为 `not_executed`。

## 验证与独立审查记录

- **双版 Python 实跑（2026-12-10）**：
  - CPython 3.9.6：`python3 -B -m unittest -v capability_grant_r36.test_grant_store evidence_trust_r36.test_authenticated_inline` -> `13/13 OK`（4 组 CT574 测试 + 9 项共享内联证据回归）。
  - CPython 3.13.16：`mise exec python@3.13.16 -- python3 -B -m unittest -v capability_grant_r36.test_grant_store evidence_trust_r36.test_authenticated_inline` -> `13/13 OK`。
- **Git 检查**：`git diff --check` 无空白/换行问题；全部修改严格落入白名单；新增相对链接已核验。
- **独立只读审查**：未参与实现的 `CT574 Independent Reviewer` 首轮发现 `P1=2, P2=4, P3=0`（中间祖先漂移与 `NarrowGrantCommand` 缺少 `expected_ancestor_chain` CAS、`read_current_consumable` 忽略 `work_order` `target_identity`、商业快照逻辑身份绑定、过期发行/收缩校验、`cmd.grant_identity == cmd.reference.identity` 及测试覆盖盲区）；逐项修复并补测后复审结果 `P1=0, P2=0, P3=0`，满足验收条件。

## 偏差与剩余风险

- **偏差**：无超出范围的偏差；在独立审查建议下为 `NarrowGrantCommand` 补充 `expected_ancestor_chain` 显式 CAS 与整条祖先链逐层无漂移校验，均在白名单与 r36 `member04` 第 510–650 行规范范围内。
- **剩余风险**：
  1. 阶段 A 仅剩最后一项专项子片 **CT575**（r36 Artifact 资格消费与安全门控，关闭 G3 产物侧），完成后首个可运行业务闭环的全部 4 项高危 C3 空白（G1/G3/G5/G6）即全部闭环。
  2. 本地 SQLite 与 HMAC 合成证据不替代正式 ContractArtifactGate、目标环境认证/持久化证据或原父关闭；原父仍为 `open`，原案例仍为 `not_executed`。
