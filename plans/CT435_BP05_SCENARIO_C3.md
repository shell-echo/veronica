# CT435 BP05 scenario shape-only C3 reference model

`accepted`。本切片提交 55 父（0 encoded / 0 partial / 55 out）的矩阵入口及 3 个 shape-only fixture 测试。
所有父仍 `open` / `not_executed`。

## Scope and ownership

主会话为唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、`plans/contract_foundation/R36_BP05_SCENARIO_C3.md` 及
`spec/contract/reference_models/bp05_scenario_v1/` 下的 `model.py`、`test_bp05_scenario.py`、`README.md`。

## Authoritative inputs

[bp05_obligations.csv](contract_foundation/traceability/bp05_obligations.csv)、[r36_scenario_disposition.csv](contract_foundation/traceability/r36_scenario_disposition.csv)、[r36_scenario_work.csv](contract_foundation/traceability/r36_scenario_work.csv)、[r36_scenario_sources.csv](contract_foundation/traceability/r36_scenario_sources.csv)提供原父身份和已有 C2 处置。
使用 [CT316](CT316_R36_SCENARIO_DISPOSITION.md) 的 55 父。work 按 disposition 的 `original_direct_work_ids`、`current_delta_work_ids` 顺序列出，逐项由 work 的 `direct_parent_ids` 反向核对。phase 保留 disposition 的 `current_phase` 原值。

## Model and tests

`FixtureShape` 接收 `scenario_label`、`case_label`、`observation_label` 三个本地合成标签。每个字段要求非空白字符串，
有效标签按原值保留。字段只表达 fixture 结构，不绑定父项或执行其谓词。

## Verification

使用默认解释器运行 `python3 -B spec/contract/reference_models/bp05_scenario_v1/test_bp05_scenario.py`。本机 Docker daemon 可达，
现有 Docker 环境没有项目锁定的 Python 测试镜像。本切片使用本机 Python 3.9 标准库，
无依赖安装。逐行核对原父、work、phase 和状态，从矩阵实际表格计算去重差集，核对
四页计数、白名单与 `git diff --check`。语义和结构 reviewer 独立审查精确候选，P1/P2
归零后接受，P3 写入剩余风险。

## Non-goals and stop conditions

真实 source/current、合法读取、持久或物理事务、fencing、runtime/Gate、C4–C7 与成熟度
均在本切片范围外。原 obligations、disposition、work、Blueprint、权威 Contract 与部署只读。
遇到输入漂移、work/phase 无法逐行对齐、验证失败、越出白名单、父状态被改或未关闭的
P1/P2 时暂停受影响工作并保留可审查差异。

## Rollback, deviations and residual risk

以新显式提交回滚本切片。55 父全部 `out`，父谓词和原有平台 case 留待后续阶段。
按原表与当前矩阵父集合去重，候选前有 57 个父无矩阵行。接受本片后剩余 2 个。
剩余范围为 R30 Grant c3-meta 2 父。

## Acceptance

- 独立语义与结构审查各 P1/P2/P3 为 0/0/0。55 行父项、261 条 work 反向引用、phase、五列表格渲染与原状态均通过。
- P3 residual 无。
- 实测 Python 3.9.6 默认模式 3/3 通过。矩阵逐行核对 55/55，四页计数、七文件白名单和 `git diff --check` 通过。
- Deviations：55 父为 `out`，测试仅覆盖 fixture 结构。所有父仍 `open` / `not_executed`。
