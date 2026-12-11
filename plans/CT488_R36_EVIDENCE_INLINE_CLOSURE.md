# CT488 r36 EvidenceManifest 与内联 Bundle 闭包

`accepted`（有限 C3）。比较一次精确评估的合成 Manifest、Bundle 及有限内联成员。

## 范围与权威

采用 CT312 的 accepted r36。依据 member11 第 282–292 行和
[CT487](CT487_R36_EVIDENCE_MANIFEST_BUNDLE_TRACE.md) 的 B5-W0486–0505、B5-W0796 与
B5-W0803。复用 CT484 的精确引用类型。用独立选定的 Manifest/Bundle 引用和上下文核
合成规范字节。清单逐项保留精确成员、producer、执行、主题、义务及来源/数据规则字段。
同一环境下按所选清单的成员顺序处理 Bundle，拒绝重复、必需缺口、错序、错误引用、
内容漂移和有效性不符。每个实际成员字节与所选 Digest 和长度比较。

本片 profile 只比较内联字节，选定顺序和编码仅为有限测试输入。实际装配与源权威、
保护引用解析、合法读取、删节保留、正式 Contract 顺序、结果签发和 Gate 按各自阶段验收。
主会话唯一 writer。八路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_EVIDENCE_MANIFEST_BUNDLE_TRACE.md`，以及
`spec/contract/source_inputs/evidence_trust_r36/` 下的 `inline_closure.py`、
`test_inline_closure.py` 和 `README.md`。

## 验证、停止与回滚

默认 CPython 3.9、3.13。核独立主题与摘要、重新签封仍不匹配独立选定、每项和两层内容
完整性、错序、重复、缺项与错上下文、已知缺口和时点。核工作表、白名单、链接及
`git diff --check`，并双审精确候选。遇输入漂移、证明范围不清或 P1/P2 未闭即停止接受。
回滚采用新显式提交。验收记录偏差和 P3 余项。

## 验收

CPython 3.13.16 默认模式 32/32。CPython 3.9.6 为 31 项通过、1 项因 SQLite
拒绝关闭回滚日志而跳过。核 22 个工作及原父、8 个白名单路径、6 个新增链接和
`git diff --check`。独立语义与结构审查均为 P1/P2/P3 0/0/1。P3 余项是固定同摘要
错主题、相同字节的不同成员，以及只更换并重新封装 Bundle 的单项回归。独立内存检查
已观察到这些场景的预期结果。无实施偏差。原工作与案例为 `open` 和 `not_executed`。
