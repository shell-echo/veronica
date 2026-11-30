# CT482 r36 Contract 成员文件解析

`accepted`（有限 C3）。从选定的本地合成目录读取三个角色的精确成员，
将同一批读取字节交给 CT481。

## 范围与权威

采用 CT312 的 accepted r36，依据 [member11](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/11_ARCHITECTURE_ACCEPTANCE.md)
第 103–114、124–130 行。沿用 [CT481](CT481_R36_CONTRACT_MEMBER_REFERENCES.md)
及 [CT479 原文追溯](contract_foundation/R36_CONTRACT_ARTIFACT_GATE_TRACE.md)。
独立选定的成员角色和名称导出固定的两层合成布局。沿绝对目录的文件描述符
逐层读取，检查选定名称集合、普通文件与读取前后可观察的目录和成员变化，
拒绝符号链接、硬链接、错层、多余项或内容不符。未知读取阻断比较。
复用 CT49 的描述符读取思路。CT49 的实现依赖旧输入及旧工具链，本片使用仅
适用于当前两层 fixture 的读取代码，沿用 CT480/CT481 的内容和引用比较。

本地目录读取只用于有界合成包。文件名、布局和禁止硬链接规则属于本片
profile。正式 resolver、跨文件事务快照、来源授权和当前性、合法披露、
最终 Contract/Conformance、C4–C7 与 Application 按各自阶段验收。

主会话唯一 writer。八路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_CONTRACT_ARTIFACT_GATE_TRACE.md`，以及
`spec/contract/source_inputs/contract_subject_r36/` 下的 `file_resolution.py`、
`test_file_resolution.py` 和 `README.md`。

## 验证、停止与回滚

用默认 CPython 3.9 与 3.13 执行本片和 CT480/CT481 测试。核独立选定的完整
本地文件、路径替换、多余/缺失文件、非普通文件、内容及内部引用错配、
读取时文件变化。核白名单、链接、原父/工作/阶段及 `git diff --check`。
独立双审精确候选。输入漂移、范围实质变化、证明边界不清或 P1/P2 未闭时
停止接受。回滚采用新显式提交。验收记录偏差及 P3 余项。

## 验收

CPython 3.9.6 和 3.13.16 默认模式各通过 20/20，其中 7 项为本片。
核 5 行原父/工作/阶段、8 个白名单路径、8 个新增链接及 `git diff --check`。
独立语义及结构审查分别为 P1/P2/P3 0/0/0 和 0/0/1。P3 余项是同一 inode
原位 metadata 变化的单独回归，已有文件替换用例也会改变目录元数据。无实施偏差。
原工作与案例仍为 `open` 和 `not_executed`。
