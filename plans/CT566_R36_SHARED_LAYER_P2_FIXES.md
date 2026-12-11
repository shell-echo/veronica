# CT566 r36 共享底层授权与证据信任存储 P2 缺陷修复

`accepted`（有限 C3 缺陷修复）。统一归零独立审查在 `approval_use_r36` 与 `evidence_trust_r36` 共享底层定位的剩余 P2 缺陷：SQLite 异常穿透 fail-closed 边界、`ReservationStore` 跨 `AuthorityKey` 错配误报成功态原因码，以及 `PolicyStore` 文件库持久化与表集合校验缺口。

## 范围与权威

依据 accepted r36 BP03/BP04/BP05 授权读取、证据信任与 fail-closed 边界，承接 [CT449](CT449_R36_APPROVAL_RESERVATION_LOCAL_COMMIT.md)–[CT458](CT458_R36_OAD_LOCAL_CONSUMER_CHECK.md)、[CT485](CT485_R36_EVIDENCE_TRUST_POLICY_LIFECYCLE.md) 与 [CT533](CT533_R36_DISPATCH_READ_ATTESTATIONS.md)–[CT534](CT534_R36_DISPATCH_SOURCE_DISCLOSURE.md)。

- **Scope**：
  1. `approval_use_r36/dispatch_preparation.py`：`LocalOADRegistry` 5 处外部信任/准入/来源回调补齐 `sqlite3.Error` 捕获，统一降级为 fail-closed `unresolved`。
  2. `approval_use_r36/reservation_store.py`：`release`、`record_nonpositive`、`record_standalone`、`restrict_oad` 在跨 `AuthorityKey` 错配时返回 `'store-allocation-mismatch'` 而非成功态原因码；将 `journal_mode`/`synchronous` 校验置于 `BEGIN` 之后并容错 `ROLLBACK` 异常。
  3. `evidence_trust_r36/policy_store.py`：`__init__` 校验 `sqlite3.Connection` 与 `bool` 参数；`_transaction` 补齐文件库 `synchronous in (2, 3)` 与非内存库禁用 `journal_mode='memory'` 校验并容错 `ROLLBACK` 异常；`_history` 补齐 `sqlite_master` 表集合校验。
  4. 补充定向单元测试覆盖上述全部正反例。
- **Non-goals**：不改动 `dispatch_source_access.py`（`admission.reader` 由 `admission_proof_message` 覆盖而非 `observation_digest`）、不改动 `verify_inline` 既有错误顺序契约、不改变原父 `open` 或原案例 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`81987640f8964d96d05c8c66837a3bfc6002a5da`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT566_R36_SHARED_LAYER_P2_FIXES.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `spec/contract/source_inputs/approval_use_r36/dispatch_preparation.py`
  - `spec/contract/source_inputs/approval_use_r36/reservation_store.py`
  - `spec/contract/source_inputs/approval_use_r36/tests/test_dispatch_preparation.py`
  - `spec/contract/source_inputs/approval_use_r36/tests/test_release.py`
  - `spec/contract/source_inputs/evidence_trust_r36/policy_store.py`
  - `spec/contract/source_inputs/evidence_trust_r36/test_policy_store.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 实跑 `evidence_trust_r36` 全套测试；CPython 3.13.16 实跑 `approval_use_r36` 全套与 `workspace_writer_r36` 全套交叉回归。
  - `git diff --check`、白名单核对、新增链接检查。
  - 未参与实现的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：权威输入漂移、修改越出白名单、任一回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验收、偏差与剩余风险

- **验证**：本机 CPython 3.13.16 通过 `approval_use_r36` 128/128、`evidence_trust_r36` 59/59、`workspace_writer_r36` 180/180 交叉回归；CPython 3.9.6 通过 `evidence_trust_r36` 59 项（含 1 项既有 SQLite `journal_mode=OFF` 跳过）。`git diff --check`、白名单路径和引用链接检查通过。
- **独立复审**：未参与实现的独立只读 reviewer 审查精确候选提交 `529a9c6a`，结论 `P1/P2/P3 = 0/0/2`（无 P1/P2 阻断项）。
- **偏差**：初稿曾拟在 `dispatch_source_access.py` 为 `admission.reader` 增补 `observation_digest` 校验，经实跑 126 项既有测试核验 `admission.reader` 属外部 Lineage Authority 观察、由 `admission_proof_message` 签名覆盖而非内部 `observation_digest`，已按真实契约还原并从白名单移除。
- **剩余风险**：独立审查记录 2 项非阻塞 P3 测试补充建议（`record_nonpositive`/`record_standalone`/`restrict_oad` 跨 key 错配回归、`PolicyStore` 内存库正例与 `_source_drift` 二次读 SQLite 异常断言，留后续按需补齐）。原父仍为 `open`，原案例仍为 `not_executed`。
