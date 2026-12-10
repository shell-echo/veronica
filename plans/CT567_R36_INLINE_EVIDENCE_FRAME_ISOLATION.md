# CT567 r36 内联证据验证的准入前置与跨帧引用唯一性修复

`accepted`（有限 C3 缺陷修复）。修复 `evidence_trust_r36/authenticated_inline.py` 中 `verify_inline` 目标身份去重过松、缺少跨帧读取引用唯一性检查以及任一帧准入失败时仍提前触发外部 `verify` 回调的 P2 缺陷（审查表 F-08）。

## 范围与权威

依据 accepted r36 Evidence Trust 逐项验证与受保护读取准入边界，承接 [CT489](CT489_R36_AUTHENTICATED_INLINE_EVIDENCE.md) 与 [CT490](CT490_R36_PROTECTED_EVIDENCE_RESOLUTION.md)。

- **Scope**：
  1. `verify_inline` 目标去重由完整 `Ref` 收紧为 `(owner, identity)`，防止 `manifest`、`bundle` 与 `member` 复用同一 `(owner, identity)`。
  2. 在调用任何外部 `verify` 回调前，先对全部 frame 完成选择上下文、读取准入（`_access_problem`）与跨 frame 的 `(request.reference, handling.reference, authorization.reference)` 在 `(owner, identity, revision)` 上的唯一性校验（与 `protected_resolution.py` 对齐）。
  3. 在 `test_authenticated_inline.py` 补充定向回归测试：覆盖目标 `(owner, identity)` 冲突、跨 frame 读取引用冲突，以及后继 frame 读取准入失败时外部 `verify` 回调调用次数为 0。
- **Non-goals**：保持 `compare_inline` 先于验证器调用的既有 CT489 契约（`test_bad_content_stops_before_any_verification`），不改变原父 `open` 或原案例 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`e0ca0d6c27cb0157f45c740365862ea8afb1b8a7`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT567_R36_INLINE_EVIDENCE_FRAME_ISOLATION.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `spec/contract/source_inputs/evidence_trust_r36/authenticated_inline.py`
  - `spec/contract/source_inputs/evidence_trust_r36/test_authenticated_inline.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 实跑 `evidence_trust_r36` 全套及 `contract_subject_r36` 关键消费回归（含 `test_artifact_assessment`、`test_gate_result_closure`、`test_kernel_freeze_predecessors`）。
  - `git diff --check`、白名单核对、新增链接检查。
  - 未参与实现的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：权威输入漂移、修改越出白名单、任一回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验收、偏差与剩余风险

- **验证**：本机 CPython 3.9.6 与 3.13.16 各通过 77 项相关回归（3.9 含 1 项既有 SQLite `journal_mode=OFF` 跳过），CPython 3.13.16 通过 `test_kernel_freeze_predecessors` 24/24 交叉回归。`git diff --check`、白名单路径和引用链接检查通过。
- **独立复审**：未参与实现的独立只读 reviewer 审查精确候选提交 `5c4c3d95` 并实跑全部下游消费方 79 项回归，结论 `P1/P2/P3 = 0/0/1`（无 P1/P2 阻断项）。
- **偏差**：无实施偏差。保持 `compare_inline` 先于外部验证器调用的既有 CT489 契约。
- **剩余风险**：独立审查记录 1 项非阻塞 P3 建议（测试局部 import 整理及 `handling`/`authorization` 跨帧冲突 subTest 补充）。原父仍为 `open`，原案例仍为 `not_executed`。
