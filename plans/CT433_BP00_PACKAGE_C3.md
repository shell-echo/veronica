# CT433 BP00 package/ADR shape-only C3 reference model

`accepted`。本切片提交 206 父（0 encoded / 0 partial / 206 out）的矩阵入口及 3 个 shape-only fixture 测试。
范围含 adr-metadata 141、fixtures 38、package-boundary 27。所有父仍 `open` / `not_executed`。

## Scope and ownership

主会话为唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、`plans/contract_foundation/R36_BP00_PACKAGE_C3.md` 及
`spec/contract/reference_models/bp00_package_v1/` 下的 `model.py`、`test_bp00_package.py`、`README.md`。

## Authoritative inputs

[bp00_obligations.csv](contract_foundation/traceability/bp00_obligations.csv)、[r36_bp00_package_disposition.csv](contract_foundation/traceability/r36_bp00_package_disposition.csv)、[r36_bp00_package_work.csv](contract_foundation/traceability/r36_bp00_package_work.csv)、[r36_bp00_package_sources.csv](contract_foundation/traceability/r36_bp00_package_sources.csv)提供原父身份和已有 C2 处置。
沿用 [CT366](CT366_BP00_PACKAGE_REMAINING_PARENT_SEMANTICS.md) 的分区。矩阵的 work、phase 分别取 disposition 的 `work_ids`、`current_phase`，并与 work 的 `original_parent_id`、`work_id`、`phase` 逐行互证。

## Model and tests

`FixtureShape` 接收 `package_label`、`adr_label`、`fixture_label` 三个本地合成标签。每个字段要求非空白字符串，
有效标签按原值保留。字段只表达 fixture 结构，不绑定父项或执行其谓词。

## Verification

使用默认解释器运行 `python3 -B spec/contract/reference_models/bp00_package_v1/test_bp00_package.py`。本机 Docker daemon 可达，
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

以新显式提交回滚本切片。206 父全部 `out`，父谓词和原有平台 case 留待后续阶段。
按原表与当前矩阵父集合去重，候选前有 274 个父无矩阵行。接受本片后剩余 68 个。
剩余范围为 BP00 OAD/use 11 父、BP05 scenario 55 父和 R30 Grant c3-meta 2 父。

## Acceptance

- 独立语义审查 P1/P2/P3 为 0/0/1。确认本地标签保持原值，父谓词未编码。
- 独立结构审查 P1/P2/P3 为 0/0/1。确认 206 行归属、七条路径、相对链接与原始状态。
- P3 residual：仓内正例仅 package_label 带首尾空格，独立补查验证了其余字段。优化模式退出 1，仍在执行测试前拦截。
- 实测 Python 3.9.6 默认模式 3/3 通过。矩阵逐行核对 206/206，四页计数、七文件白名单和 `git diff --check` 通过。
- Deviations：206 父为 `out`，测试仅覆盖 fixture 结构。所有父仍 `open` / `not_executed`。
