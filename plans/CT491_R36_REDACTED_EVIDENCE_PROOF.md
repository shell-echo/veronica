# CT491 r36 删节证据与保留证明

`accepted`（有限 C3）。验证一个合成删节表示能否携带原证据的全部必需证明。

## 范围与权威

采用 CT312 的 accepted r36。依据 member11 第 309–316 行、member06 第 226–292 行，
承接 [CT487](CT487_R36_EVIDENCE_MANIFEST_BUNDLE_TRACE.md) 的 B5-W0527–0530 与
B5-W0803。复用现有精确引用和成员字节类型。在独立选定的证据规则下核原证据、主题、
来源 cut、原 verdict/reason、删节表示和已选变换结果。保留、出口、Handling 和 OAD
用各自当前 fixture 观察。原件已删除时，只有精确规则和策略允许最小证明且全部必需
字节可验才继续。原处置由必需的规范化证明字节携带。
缺失证明、无权消费、表示漂移或原状态未知时保持 `unresolved`。

真实保留及删除、变换生产者、合法披露和实际 Gate 由相应阶段验收。本片仅复验
合成关系和原处置的保留。主会话唯一 writer。白名单为本计划、`STATUS.md`、
`plans/README.md`、`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_EVIDENCE_MANIFEST_BUNDLE_TRACE.md`，以及
`spec/contract/source_inputs/evidence_trust_r36/` 的 `redacted_proof.py`、
`test_redacted_proof.py` 和 `README.md`。

## 验证、停止与回滚

默认 CPython 3.9、3.13。核保留/删除/不可读、缺失或损坏的必需证明、错规则、错来源、
当前拒绝和已知失败或未知处置不丢失。核工作表、白名单、链接、`git diff --check`
并双审精确候选。输入漂移、应用边界不清或 P1/P2 未闭时停止接受。
回滚采用新显式提交。验收记录偏差和 P3 余项。

## 验收

CPython 3.13.16 默认模式 58/58。CPython 3.9.6 为 57 项通过、1 项因 SQLite
拒绝关闭回滚日志而跳过。核 5 项工作及原父、8 个白名单路径、6 个新增链接和
`git diff --check`。首审后分别核规则和投影内容摘要，补出口许可与本次读取用途的匹配。
独立终审各 P1/P2/P3 0/0/0。无实施偏差或 P3 余项。原工作与案例为 `open` 和 `not_executed`。
