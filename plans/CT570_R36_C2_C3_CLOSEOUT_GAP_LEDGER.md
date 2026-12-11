# CT570 r36 C2/C3 全域收口缺口总账与后续切片路线

`accepted`（Repository 收口规划与核对，不新增或修改契约源码）。基于 accepted r36（15 个规范成员、60 项有效 ADR）、CT459 原文定位核对、19 张 `r36*_sources.csv`、21 个 `spec/contract/source_inputs/` 目录和 110 个既有候选目录，建立机器可核的 **C2 退出缺口清单、面向首个可运行业务闭环（8 项靶子）的 C3 必补边总账、U1–U5 阻塞分界与 C4 归并前置路线**。

## 范围与权威

依据根 `AGENTS.md`、accepted r36（[接受记录](contract_foundation/R36_BLUEPRINT_ACCEPTANCE.md)、[差异路由](contract_foundation/R36_INPUT_DELTA.md)）、[CT459 原文定位](contract_foundation/R36_C2_SOURCE_LOCATION_AUDIT.md) 与 [CONTRACT_CLOSEOUT.md](contract_foundation/CONTRACT_CLOSEOUT.md)。

- **Scope**：
  1. 产出 [R36_C2_C3_CLOSEOUT_GAP_LEDGER.md](contract_foundation/R36_C2_C3_CLOSEOUT_GAP_LEDGER.md)，包含：
     - **C2 退出精确缺口**：按 15 成员、8,113 非空行、125 引文差集行、1,273 已定位无直接工作引用行及 26 个既有有限 C2 切片，列出剩余未闭项。
     - **21 个 `source_inputs/` 模块盘点**：精确生产/测试文件数、代码行数、事务模块数、Python 3.9 vs 3.10+ 语法割裂现状。
     - **首个可运行业务闭环 8 项靶子与 C3 缺口映射**：逐项定位已覆盖模块、真正阻塞 C4/C5 的 C3 高危空白（F01 WorkOrder/AgentRun 树生命周期与取消收敛、F04 技术用量/预算/结算、F07 资源清理与未知清理阻复用、F05/F06 剩余治理边），以及移交 Application 实现的 U3 边界。
     - **可执行收口切片路线（阶段 A→D）**：先补齐首个闭环的 3 块核心 C3 空白与 C2 差集清零，再进入 C4 实现归并（含 Python 版本统一、公共事务/编解码抽取与 110 候选归并），随后按序推进 C5/C6/C7 与并行 AP00 规划。
  2. 同步索引到 `plans/README.md`、`plans/contract_foundation/C2_C3_COMPLETION_PATH.md` 与 `STATUS.md`。
- **Non-goals**：不修改任何 Blueprint/Contract 源码、不关闭任何原父 `open` 或原案例 `not_executed` 状态、不宣称 C2/C3/C4/C5/C6/C7 或任何平台 Gate 通过、不替代 Blueprint owner 做新语义决策。

## 所有权、验证、停止与回滚

- **Execution baseline**：`ba44c84b3b9746b9cdc24b4054b69835adaefe62`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT570_R36_C2_C3_CLOSEOUT_GAP_LEDGER.md`
  - `plans/contract_foundation/R36_C2_C3_CLOSEOUT_GAP_LEDGER.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `STATUS.md`
- **验证**：
  - 脚本核对总账中全部统计数字（15 成员、60 ADR、21 模块文件数/行数/语法标记、19 张 `r36*_sources.csv`、110 候选目录、26 个有限 C2 切片）与仓库实际文件一致。
  - `git diff --check`、白名单路径核对与新增相对链接存在性检查。
  - 未参与编写的独立只读 reviewer 审查精确候选提交（核验数字准确性、无夸大成熟度、无越界，P1/P2 必须为 0）。
- **停止条件**：数字与仓库实查不符、存在成熟度越级声明、修改越出白名单或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验收、偏差与剩余风险

- **验证**：自动化脚本核对总账全部统计数字（15 成员、60 ADR、8,600 原父、19 张 `r36*_sources.csv`、CT459 口径 7,988/8,113、6,715、125、1,273、26 个有限 C2 切片、21 目录逐行生产/测试/事务/Py3.10+ 标记及合计 148/26,798/150/13/4、110 候选目录、`reservation_store.py` 1,031 行）与仓库实际文件 100% 一致；全部 13 处新增相对路径与锚点链接及 `git diff --check` 通过。
- **独立复审**：初审（`5f6d3a72`）检出 P2-1（`reservation_store.py` 行数由 1,024 增至 1,031）与 P3-1（阶段 A 表述细化）；修正提交 `9c0792bb` 后独立只读终审结论 **`P1/P2/P3 = 0/0/0`**。
- **偏差**：无实施偏差。
- **剩余风险**：本片为 Repository 盘点与规划交付，不关闭任何原父 `open`、原案例 `not_executed` 或未决输入 U1–U5；后续按阶段 A 依次推进 CT571（r36 F01 WorkOrder/AgentRun 创建、终态与取消/控制收敛）、CT572（F04 技术用量/预算/结算）与 CT573（F07 资源清理与释放证据）。
