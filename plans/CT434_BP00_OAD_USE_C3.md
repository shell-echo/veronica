# CT434 BP00 OAD/use shape-only C3 reference model

`accepted`。本切片提交 11 父（0 encoded / 0 partial / 11 out）的矩阵入口及 3 个 shape-only fixture 测试。
所有父仍 `open` / `not_executed`。

## Scope and ownership

主会话为唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、`plans/contract_foundation/R36_BP00_OAD_USE_C3.md` 及
`spec/contract/reference_models/bp00_oad_use_v1/` 下的 `model.py`、`test_bp00_oad_use.py`、`README.md`。

## Authoritative inputs

[bp00_obligations.csv](contract_foundation/traceability/bp00_obligations.csv)、[r36_oad_use_disposition.csv](contract_foundation/traceability/r36_oad_use_disposition.csv)、[r36_oad_use_work.csv](contract_foundation/traceability/r36_oad_use_work.csv)、[r34_authorization_transaction_disposition.csv](contract_foundation/traceability/r34_authorization_transaction_disposition.csv)、[r34_authorization_transaction_work.csv](contract_foundation/traceability/r34_authorization_transaction_work.csv)、[r36_oad_use_sources.csv](contract_foundation/traceability/r36_oad_use_sources.csv)提供原父身份和已有 C2 处置。
使用 [CT315](CT315_R36_OAD_USE_DISPOSITION.md) 中与 BP00 原义务表相交的父集合。work 逐项取 `current_delta_work_ids`，由 R36 work 的 `direct_parent_ids` 反向核对。phase 取同一父在 r34 transaction disposition 保留的 `current_phase`，原 `work_ids` 与 r34 work 的父键互证。

## Model and tests

`FixtureShape` 接收 `request_label`、`decision_label`、`use_label` 三个本地合成标签。每个字段要求非空白字符串，
有效标签按原值保留。字段只表达 fixture 结构，不绑定父项或执行其谓词。

## Verification

使用默认解释器运行 `python3 -B spec/contract/reference_models/bp00_oad_use_v1/test_bp00_oad_use.py`。本机 Docker daemon 可达，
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

以新显式提交回滚本切片。11 父全部 `out`，父谓词和原有平台 case 留待后续阶段。
按原表与当前矩阵父集合去重，候选前有 68 个父无矩阵行。接受本片后剩余 57 个。
剩余范围为 BP05 scenario 55 父和 R30 Grant c3-meta 2 父。

## Acceptance

- 独立语义审查 P1/P2/P3 为 0/0/1。确认 11 父全部 out，fixture 只验证合成标签。
- 独立结构审查 P1/P2/P3 为 0/0/0。核对 62 条 R36 work、14 条 R34 work 和 11 条 phase，并验证矩阵渲染。
- P3 residual：O-00-0414 的备注只列主题。重验 current 引用、撤销只收窄和 stale/missing 拒绝以原父谓词为准。
- 既有文档风险：CT432 的原始 Markdown 含 312 条矩阵行，其中连续表格只渲染首行。余量按源文件的父列去重计算。
- 实测 Python 3.9.6 默认模式 3/3 通过。矩阵逐行核对 11/11，四页计数、七文件白名单和 `git diff --check` 通过。
- Deviations：11 父为 `out`，测试仅覆盖 fixture 结构。所有父仍 `open` / `not_executed`。
