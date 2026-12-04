# CT509 r36 Gate 证据用途与环境绑定

`in_progress`（有限 C3）。核同一部署主体的部署证据和定义明示的受限测试证据。

## 范围与权威

依据 accepted r36 member11 第 121、133–158、162–191、207–211、337 行和
B5-W0449。选定一个 DeploymentQualificationGate 夹具，定义投影锁定具体义务、
证据用途、环境、evaluator、fixture 和结果权威。本夹具固定部署专属 capacity，
允许定义另列部署 backup 或受限 restoration-test。每份证据保独立选定的原观察，
其原事实 Digest 绑定 producer、原执行、用途与环境。同一执行版本的多份观察
共用其精确执行引用、用途与环境。

复用旧 `gate_v1` 的逐义务用途规则、CT508 部署环境谓词、r36 的 inline Manifest/Bundle
与逐份 fixture 证据验证，以及 BP05 本地环境头。旧候选的 subject 和 proof 编码
留在其版本范围。本片使用当前 r36 有限投影。无新增依赖。

部署义务只消费本部署及其正式激活集合的部署证据。受限测试义务只消费定义指定的
精确测试环境下的原观察，可与部署环境不同。核对独立选定的记录、每项义务的证据
成员和内容、验证时点后的本地头及原观察时点。范围限于一组有限选定义务和合成证据。
实际生产者身份、合法读取、适用性、完整 Gate 定义和正式结果按各自阶段验收。

| 原父 | 工作 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0496 | B5-W0449 | assessment-env | partial | 核明示测试义务、精确环境和部署专属证据。真实原来源和正式 Gate 消费仍待验。 |

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`，以及
`spec/contract/source_inputs/assessment_environment_r36/` 下的 `gate_evidence_use.py`、
`test_gate_evidence_use.py`、`deployment.py` 和 `README.md`。

Docker daemon 不可用，使用本机 CPython 3.9 和 3.13 默认模式。核两种用途同时存在和
纯部署义务正向、测试替换部署、未明示测试义务、环境、消费者、执行及证据重绑定、旧头
和验证期间变更。核原表、白名单、链接与 `git diff --check`，由独立语义和结构审查精确候选。
输入漂移、越界、存在实质权威缺口或 P1/P2 未关闭时停止受影响验收。已提交变更用新提交回滚。

## 验收

验证、偏差和剩余风险待候选审查后记录。全域 C2/C3 仍 `in_progress`。
