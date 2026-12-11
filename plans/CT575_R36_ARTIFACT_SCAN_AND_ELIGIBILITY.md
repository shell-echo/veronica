# CT575 r36 Artifact 安全扫描谓词与资格消费门控

`accepted`（有限 C3）。承接 [CT570 收口缺口总账](contract_foundation/R36_C2_C3_CLOSEOUT_GAP_LEDGER.md) 阶段 A 最后一项专项子片（关闭 G3 产物侧），在 `spec/contract/source_inputs/artifact_eligibility_r36/` 建立 BP03R3 `Artifact Scan Authority` 与 BP02 `Artifact Eligibility Authority` 两个独立本地 SQLite 存储，覆盖 `ArtifactScanDecision`（完整闭包覆盖、禁止部分/超时/未决/缺证明伪造 `passed`）、输出漂移重扫（禁止将源 `passed` 复制到变换/脱敏/重打包输出）、BP03R3 → BP03R2 DataHandling → BP03 OperationAuthorization → BP02 资格定向消费顺序、同键并发头竞争及受保护历史恢复。

## 范围与权威

依据 accepted r36 `07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md` 第 220–384 行（Artifact scan predicate、Directed consumption and operation authorization 与 Required fixtures F5–F8）。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/artifact_eligibility_r36/`（兼容 CPython 3.9 与 3.13）：
     - `eligibility_store.py`：
       - `ArtifactScanStore`（`BP03R3 Artifact Scan Authority` 独立 SQLite 存储）：
         - `record_scan_decision`：记录不可变 `ArtifactScanDecision`（`passed`/`failed`/`unresolved`），`passed` 强制要求完整覆盖、无未决区域、无证明错配、未超时且未过期；expected-absence/expected-current CAS 阻断并发双头与旧头回放，负向后继覆盖旧 `passed` 而不改写历史；
         - 受保护 `read_current` 与 `recover`；
         - 所有回执与 outbox 显式保持 `artifact_identity_created=False`、`promotion_created=False`、`eligibility_granted=False`、`physical_delivery_performed=False`、`operation_authorized=False`。
       - `ArtifactEligibilityStore`（`BP02 Artifact Eligibility Authority` 独立 SQLite 存储）：
         - `evaluate_eligibility`：记录不可变 `ArtifactEligibilityDecision`（`eligible`/`denied`/`unresolved`）；`eligible` 强制验明受保护 `ArtifactScanRecord` 帧、当前 `passed` 决定、同 `lineage`、精确匹配 `artifact_revision`/`content_digest`/`byte_length`/`representation`/`closure_digest`（阻断源 `passed` 跨变换输出或跨表示复用）、同 `purpose`、同策略/规则/配置版本、未过期、BP03R2 `DataHandlingDecision == allowed` 与 BP03 `OperationAuthorizationDecision == authorized`；
         - 受保护 `read_current` 与 `recover`；
         - 所有回执与 outbox 显式保持 `physical_delivery_performed=False`、`commercial_fact_mutated=False`、`workspace_content_mutated=False`、`scan_fact_mutated=False`。
     - `test_eligibility_store.py` 与 `README.md`：覆盖 F5（部分扫描/超时/未决区域/证明错配阻断 `passed`）、F6（内容/表示/闭包/策略漂移阻断旧 `passed` 复用）、F7（并发初始发行仅一胜、负向后继阻断旧正例重放、故障回滚、多余表篡改拒绝）与 F8（跨 Principal/Tenant 隔离、跨 purpose 拒绝、DataHandling/OperationAuthorization 门控、幂等重放冲突与受保护恢复）。
- **Non-goals**：不选择具体扫描器/解析器/渲染器或物理投递后端、不替代 F05/F06 完整留存/删除/Skill 扫描（阶段 B G7）、不改变原父 `open` 或原案例 `not_executed` 状态、不声明正式 Gate 或目标环境运行证据。

## 所有权、验证、停止与回滚

- **Execution baseline**：`834aa93c6e861145ec9a157fef8638922e760058`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT575_R36_ARTIFACT_SCAN_AND_ELIGIBILITY.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `spec/contract/source_inputs/artifact_eligibility_r36/README.md`
  - `spec/contract/source_inputs/artifact_eligibility_r36/eligibility_store.py`
  - `spec/contract/source_inputs/artifact_eligibility_r36/test_eligibility_store.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 默认断言模式实跑 `artifact_eligibility_r36.test_eligibility_store` 及共享底层 `evidence_trust_r36.test_authenticated_inline`。
  - `git diff --check`、白名单核对、新增相对链接检查。
  - 未参与实现的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：权威输入漂移、修改越出白名单、任一 Python 版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 原义务映射

| 原父 | 规范节 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| member07 L220–262 | Artifact scan predicate (F5/F6) | BP03R3 scan decision | partial | 完整覆盖与无未决区域方允许 `passed`；扫描通过不创建 Artifact 身份、资格、交付或授权；输出/策略漂移强制重扫。 |
| member07 L263–384 | Directed consumption & F7/F8 | BP02 eligibility gate | partial | 严格按 BP03R3 → BP03R2 DataHandling → BP03 OperationAuthorization → BP02 资格顺序定向消费，精确匹配主体/摘要/表示/用途/策略/lineage 与并发单头。 |

原父为 `open`，原案例为 `not_executed`。

## 验证与独立审查记录

- **双版 Python 实跑（2026-12-10）**：
  - CPython 3.9.6：`python3 -B -m unittest -v artifact_eligibility_r36.test_eligibility_store evidence_trust_r36.test_authenticated_inline` -> `12/12 OK`（3 组 CT575 测试 + 9 项共享内联证据回归）。
  - CPython 3.13.16：`mise exec python@3.13.16 -- python3 -B -m unittest -v artifact_eligibility_r36.test_eligibility_store evidence_trust_r36.test_authenticated_inline` -> `12/12 OK`。
- **Git 检查**：`git diff --check` 无空白/换行问题；全部修改严格落入白名单；新增相对链接已核验。
- **独立只读审查**：未参与实现的 `CT575 Independent Reviewer` 首轮发现 `P1=1, P2=3, P3=3`（`ArtifactScanRecord` 缺自验证摘要与 `lineage` 绑定、仅按 `artifact_revision.identity` 建槽导致同 Artifact 新修订死锁、`DataHandlingDecision` 缺受保护帧验签与绑定、测试顺序及盲区）；逐项修复并补测后复审结果 `P1=0, P2=0, P3=0`，满足验收条件。

## 偏差与剩余风险

- **偏差**：无超出范围的偏差；在独立审查建议下引入了受保护 `DataHandlingDecisionRecord` 与 `data_handling_frame` 验签，并将槽位键升级为完整 `ArtifactRevision` `Ref`，均在白名单与 r36 `member07` 第 220–384 行规范范围内。
- **剩余风险**：
  1. 阶段 A 全部 5 片（CT571–CT575）已验收推送，首个可运行业务闭环的全部 4 项高危 C3 空白（G1/G3/G5/G6）已关闭；下一步进入阶段 B（C2 全域双向收口，清零 U2）与阶段 C（C4 实现归并与结构收债，含 Python 基线统一、共享 SQLite/规范 JSON 层抽取及 110 个旧候选处置）。
  2. 本地 SQLite 与 HMAC 合成证据不替代正式 ContractArtifactGate、目标环境运行证据或原父关闭；原父仍为 `open`，原案例仍为 `not_executed`。
