# CT481 r36 Contract 成员内部引用

`accepted`（有限 C3）。在 CT480 已比较的选定成员内，核对 schema、fixture
和 conformance 三类合成记录的精确引用和可达性。

## 范围与权威

采用 CT312 的 accepted r36，承接 [CT480](CT480_R36_CONTRACT_SUBJECT_CONTENT.md)
及 [CT479 原文追溯](contract_foundation/R36_CONTRACT_ARTIFACT_GATE_TRACE.md)。
依据 [member11](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/11_ARCHITECTURE_ACCEPTANCE.md)
第 103–114、124–130 行。使用合成 JSON profile，先通过 CT480 的独立主题、
Blueprint 与成员内容比较，再从同一字节读取引用。Fixture 指向 schema，
conformance 声明指向 fixture 和同一个 schema。引用精确匹配角色、名称和
Digest。从本 profile 的 conformance 声明出发核选定 schema 和 fixture 的
可达性。固定合成字节独立选择，负例另采一致封装隔离内部引用错误。

正式编码、独立的文件解析、业务 schema 语义、全域成员目录、真实来源和
当前性、用例执行、C4–C7 与 Application 适用各自阶段。

主会话为唯一 writer。八路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_CONTRACT_ARTIFACT_GATE_TRACE.md`，以及
`spec/contract/source_inputs/contract_subject_r36/` 下的 `member_references.py`、
`test_member_references.py` 和 `README.md`。

## 验证、停止与回滚

默认 CPython 3.9 与 3.13 执行本片与 CT480 定向测试。核精确闭包、声明和成员
错配、各类引用缺失或漂移、跨 fixture 的 schema 错配、不可达成员、非规范或
重复字段及 CT480 原有内容拒绝。核原工作行、白名单、链接与 `git diff --check`。
独立双审精确候选。输入漂移、范围实质变化、通过边界不清或 P1/P2 未闭时停止
接受。回滚采用新显式提交。验收时登记偏差和 P3 余项。

## 验收

CPython 3.9.6 和 3.13.16 默认模式各通过 13/13，其中 7 项为本片。
对照 6 行原父、工作与阶段，核对白名单 8 路径、8 个新增链接及
`git diff --check`。独立语义与结构审查各为 P1/P2/P3 0/0/0，无 P3 余项。
3.13.16 通过 mise 按命令选取已安装版本。无实施偏差。原工作与案例维持
`open` 和 `not_executed`。
