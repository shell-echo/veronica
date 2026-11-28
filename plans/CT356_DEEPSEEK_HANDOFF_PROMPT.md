# DeepSeek harness 接续 prompt

你接手的是 Veronica 仓库 `/Users/echo/Projects/shell-echo/veronica` 的长期目标。

目标是持续完成 accepted r36 全域 C2/C3。当前任务切片是 CT356，范围为 BP02 原 996 父中扣除
CT314 已处置 48 父后的 948 父。CT356 当前状态是 `in_progress`，已生成候选材料并完成作者结构验证，
独立审查已完成但未通过，接受状态未达成。

先读取这些文件

1. `AGENTS.md`
2. `STATUS.md`
3. `plans/README.md`
4. `plans/CT356_R36_BP02_REMAINING_PARENT_SEMANTICS.md`
5. `plans/contract_foundation/R36_BP02_DISPOSITION.md`
6. `plans/contract_foundation/traceability/r36_bp02_sources.csv`
7. `plans/contract_foundation/traceability/r36_bp02_disposition.csv`
8. `plans/contract_foundation/traceability/r36_bp02_work.csv`
9. `plans/contract_foundation/traceability/r36_bp02_guards.csv`
10. `plans/CT314_R36_PROVIDER_DISPOSITION.md` 和 `plans/contract_foundation/R36_PROVIDER_DISPOSITION.md`

当前事实

- 分支是 `codex/ct330-r36-provider-content-corr2`
- 远端已推送 CT356 候选 `20e9c176`；`6755ab4b`/`d3e56c58`/`c62a8ae3` 为本地后继
- CT356 当前候选已提交（不在工作树），包含 395 source unit、948 disposition、948 work、6 guard
- 21 张当前处置表的盘点已写入 `R36_C2_PARENT_DISPOSITION_INVENTORY.md` 和 inventory CSV
- 所有 CT356 parent/work/guard 行保持 `c3_status=open`、`case_status=not_executed`
- 94 个精确 `source architecture case requirement` 父项对应 95 个 source-unit 引用
- 另有 36 个 required architecture case 父项（4 组 BP02R3 ADR 各 9 类），共 130 个 case requirement
- CT356 仍未 accepted：首轮 P1 Provider reference/binding owner 与 P2 zero-target/interop/
  common-rule/deferred 归属已按 r36 重做，待独立复核本轮 candidate；详见计划 Independent review and rework
- source 表保留旧 `adr_id`，并追加 `current_adr_id`。BP02-004-R2 与 BP02R3-001-R2 的 current identity 必须使用 R2
- CT314 的 48 个 Provider 父项和其合成子覆盖不能扩展到 CT356 的其他 948 父项

执行顺序

1. 先核 `git status`, `git rev-parse HEAD` 和当前三棵树。保留已有改动，不回滚，不 amend，不 force push。
2. 独立从 accepted r36 member03、member09 和 11 个 BP02/BP02R3 ADR 推导场景，再检查 CT356 表格。
3. 校验 948 父集合等于 996 减 CT314 48，原 16 列逐值保留，current source range 与 r36 实际文件一致。
4. 校验 `current_adr_id`、11 个 canonical START/END 边界、source/work/parent/guard 正反集合、CSV UTF-8/LF/列宽/round-trip。
5. 重点审查 identity/scope/checkpoint、Artifact/Transformation/Skill、Module/Provider lifecycle、Offering/Selection/Completion、Test/Qualification/Formal Admission、zero-target 和 architecture-case 边界。
6. 检查 normal、single fault、unknown、replay、stale、conflict、cross-lineage、wrong Digest 和 wrong current head 的预期是否保留。
7. 独立审查必须读取 immutable candidate。返回 P1/P2/P3 和精确文件/行 finding。任何 finding 未关闭都不能标记 accepted。
8. 只有独立审查通过后，才把 CT356 计划和 STATUS 改成 accepted，然后提交并推送。

模型分工建议

- `v4.1-flash` 用于受限的 CSV 统计、路径检查、逐行字段保留、重复关系检查和候选表生成。每次运行限定输入目录和输出范围，先输出计数与异常，再写文件。
- `v4-pro` 用于规范语义推导、跨 owner 边界、phase/consumer 复核、独立 candidate review 和最终状态判断。要求它先列出原规范推导的正常、单 fault、unknown、replay 场景，再审实现。
- 任一模型都不能把结构验证、合成测试、旧 CT314 子覆盖或文档计数提升为真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate 或全域 C2/C3 完成。
- 不要用关键词命中替代 canonical marker、source byte、owner 或 applicability 证据。对未知保持 unknown，并说明恢复条件。
- 生成器必须使用真实换行 `lineterminator='\\n'`，写完立即用 `csv.reader` 重新读取并检查固定列宽和 round-trip。
- 任何状态变更、提交或推送前都要运行 `git diff --check`，核对白名单，并在回复中列出仍未闭的范围。

最终回复必须包含

- 当前 HEAD 和远端是否一致
- 修改过的文件
- 验证命令及结果
- 独立审查的 P1/P2/P3
- CT356 是否 accepted
- 下一片建议为 BP00 余 876 父，以及仍开放的真实 source/current、合法读取、物理事务、fencing、runtime/Gate 和全域 C2/C3
