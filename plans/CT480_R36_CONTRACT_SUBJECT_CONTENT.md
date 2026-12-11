# CT480 r36 ContractRevision 内容闭合比较

`accepted`（有限 C3）。验证独立选定的 ContractRevision 分支、完整 accepted r36
与有效 ADR，以及局部合成成员的精确内容闭合。

## 范围与权威

采用 CT312 的 accepted r36，依据 member11 第 103–114、124–130、327 行。
承接 CT479 及 B5-W0314–0321、B5-W0388–0398、B5-W0532–0538、B5-W0799。
复用现行 r36 Blueprint verifier 和包外接受预期。测试 profile 独立选择精确主题，
以各自作用域比较确定的 Schema、Fixture、Conformance 成员集合、完整字节和
Digest，以及兼容和编码版本。固定测试成员用于验证引用与内容关系。正式 Contract
编码、唯一实现、全域闭包、文件 resolver/路径隔离、实际来源认证、Conformance
执行、Gate 和 Application 的验收仍按各自阶段。

主会话唯一 writer。八路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_CONTRACT_ARTIFACT_GATE_TRACE.md`，以及
`spec/contract/source_inputs/contract_subject_r36/` 的 `subject.py`、
`test_subject.py` 和 `README.md`。

## 验证、停止与回滚

在默认 CPython 模式执行定向测试及 accepted r36 输入验证。核同包有序 ADR、
原选择漂移、错 branch、缺失、多余、错序、错角色、字节/Digest、错兼容或编码版本。
核路径、链接、工作表与 `git diff --check`，独立双审精确候选。输入漂移、
scope 改变、通过边界不清或 P1/P2 未闭时停止接受。回滚采用新显式提交。
偏差及 P3 余项随验收记录。

## 验收

CPython 3.9.6 与 3.13.16 默认模式各通过 6/6。验证 15 个规范成员及 60 项有序
ADR、无 Git 包、受损接受记录、成员替换及与精确版本的比较。首审后独立固定
预期成员摘要，补观察声明与字节同时漂移的反例。八路径、五链接、27 项原工作及
`git diff --check` 通过。独立语义和结构复审各为 P1/P2/P3 0/0/0。无偏差和 P3
余项。原工作及案例仍为 `open` 和 `not_executed`。
