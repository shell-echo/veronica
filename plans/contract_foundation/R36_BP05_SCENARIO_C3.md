# r36 BP05 scenario shape-only C3 reference model

CT435 为 55 父（0 encoded / 0 partial / 55 out）记录矩阵入口。每行仍 `open` / `not_executed`。

## Coverage（55 父逐项）

0 encoded / 0 partial / 55 out。测试覆盖 3 个 fixture case。使用 [CT316](../CT316_R36_SCENARIO_DISPOSITION.md) 的 55 父。work 按 disposition 的 `original_direct_work_ids`、`current_delta_work_ids` 顺序列出，逐项由 work 的 `direct_parent_ids` 反向核对。phase 保留 disposition 的 `current_phase` 原值。
各行 `out` 的原因是 fixture 仅接收合成标签。逐行标出尚未编码的原要求主题。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-05-0001 | SC36-WD-G01\|SC36-WD-G09\|SC36-WD-G38\|SC36-WD-G39\|SC36-K01\|SC36-K02\|SC36-K03\|SC36-K04\|SC36-K05\|SC36-K13 | 设计发行；原事实在其原phase产生 | out | 未编码「WitnessScenario sole issuer」的 scenario 父谓词。 |
| O-05-0002 | SC36-WD-G01\|SC36-WD-G02\|SC36-WD-G39\|SC36-K13 | 设计先固定字段；实际读取及执行分别消费 | out | 未编码「WitnessScenarioRevision field exact Blueprint and ADR inputs」的 scenario 父谓词。 |
| O-05-0003 | SC36-WD-G02\|SC36-WD-G39\|SC36-K13 | 设计先固定字段；实际读取及执行分别消费 | out | 未编码「WitnessScenarioRevision field exact Contract inputs」的 scenario 父谓词。 |
| O-05-0004 | SC36-WD-G03\|SC36-WD-G39\|SC36-K13 | 设计先固定字段；实际读取及执行分别消费 | out | 未编码「WitnessScenarioRevision field purpose」的 scenario 父谓词。 |
| O-05-0005 | SC36-WD-G04\|SC36-WD-G39\|SC36-K13 | 设计先固定字段；实际读取及执行分别消费 | out | 未编码「WitnessScenarioRevision field subject class」的 scenario 父谓词。 |
| O-05-0006 | SC36-WD-G05\|SC36-WD-G38\|SC36-WD-G39\|SC36-K13 | 设计先固定字段；实际读取及执行分别消费 | out | 未编码「WitnessScenarioRevision field immutable fixture source revisions」的 scenario 父谓词。 |
| O-05-0007 | SC36-WD-G06\|SC36-WD-G39\|SC36-K13 | 设计先固定字段；实际读取及执行分别消费 | out | 未编码「WitnessScenarioRevision field deterministic setup rules」的 scenario 父谓词。 |
| O-05-0008 | SC36-WD-G07\|SC36-WD-G39\|SC36-K13 | 设计先固定字段；实际读取及执行分别消费 | out | 未编码「WitnessScenarioRevision field ordering rules」的 scenario 父谓词。 |
| O-05-0009 | SC36-WD-G08\|SC36-WD-G38\|SC36-WD-G39\|SC36-K13 | 设计先固定字段；实际读取及执行分别消费 | out | 未编码「WitnessScenarioRevision field required subject identities and lineage」的 scenario 父谓词。 |
| O-05-0010 | SC36-WD-G09\|SC36-WD-G24\|SC36-WD-G39\|SC36-K13 | 设计先固定字段；实际读取及执行分别消费 | out | 未编码「WitnessScenarioRevision field applicable obligations」的 scenario 父谓词。 |
| O-05-0011 | SC36-WD-G10\|SC36-WD-G38\|SC36-WD-G39\|SC36-K13 | 设计先固定字段；实际读取及执行分别消费 | out | 未编码「WitnessScenarioRevision field authorized observation interfaces」的 scenario 父谓词。 |
| O-05-0012 | SC36-WD-G11\|SC36-WD-G39\|SC36-K13 | 设计先固定字段；实际读取及执行分别消费 | out | 未编码「WitnessScenarioRevision field positive branch definitions」的 scenario 父谓词。 |
| O-05-0013 | SC36-WD-G12\|SC36-WD-G39\|SC36-K13 | 设计先固定字段；实际读取及执行分别消费 | out | 未编码「WitnessScenarioRevision field negative branch definitions」的 scenario 父谓词。 |
| O-05-0014 | SC36-WD-G13\|SC36-WD-G39\|SC36-K13 | 设计先固定字段；实际读取及执行分别消费 | out | 未编码「WitnessScenarioRevision field fault branch definitions」的 scenario 父谓词。 |
| O-05-0015 | SC36-WD-G14\|SC36-WD-G39\|SC36-K13 | 设计先固定字段；实际读取及执行分别消费 | out | 未编码「WitnessScenarioRevision field expected outcomes」的 scenario 父谓词。 |
| O-05-0016 | SC36-WD-G15\|SC36-WD-G39\|SC36-K13 | 设计先固定字段；实际读取及执行分别消费 | out | 未编码「WitnessScenarioRevision field allowed unresolved outcomes」的 scenario 父谓词。 |
| O-05-0017 | SC36-WD-G16\|SC36-WD-G39\|SC36-K13 | 设计先固定字段；实际读取及执行分别消费 | out | 未编码「WitnessScenarioRevision field evaluator definition」的 scenario 父谓词。 |
| O-05-0018 | SC36-WD-G17\|SC36-WD-G39\|SC36-K13 | 设计先固定字段；实际读取及执行分别消费 | out | 未编码「WitnessScenarioRevision field resource limits」的 scenario 父谓词。 |
| O-05-0019 | SC36-WD-G18\|SC36-WD-G39\|SC36-K13 | 设计先固定字段；实际读取及执行分别消费 | out | 未编码「WitnessScenarioRevision field isolation limits」的 scenario 父谓词。 |
| O-05-0020 | SC36-WD-G19\|SC36-WD-G39\|SC36-K13 | 设计先固定字段；实际读取及执行分别消费 | out | 未编码「WitnessScenarioRevision field cleanup requirements」的 scenario 父谓词。 |
| O-05-0021 | SC36-WD-G20\|SC36-WD-G39\|SC36-K13 | 设计先固定字段；实际读取及执行分别消费 | out | 未编码「WitnessScenarioRevision field rollback requirements」的 scenario 父谓词。 |
| O-05-0022 | SC36-WD-G21\|SC36-WD-G39\|SC36-K13 | 设计先固定字段；实际读取及执行分别消费 | out | 未编码「WitnessScenarioRevision field stopping rules」的 scenario 父谓词。 |
| O-05-0023 | SC36-WD-G05\|SC36-WD-G08\|SC36-WD-G14\|SC36-WD-G22\|SC36-WD-G38\|SC36-WD-G39\|SC36-K13 | 设计先于实际创建/执行 | out | 未编码「Scenario planned identities and expectations」的 scenario 父谓词。 |
| O-05-0024 | SC36-WD-G22\|SC36-WD-G39\|SC36-K13 | 设计身份先固定，execution运行时另发 | out | 未编码「Scenario fixture execution identities distinct」的 scenario 父谓词。 |
| O-05-0025 | SC36-WD-G22\|SC36-WD-G39\|SC36-K10\|SC36-K13 | 实际执行产生记录；历史消费保原绑定 | out | 未编码「Witness execution record field distinct execution identity」的 scenario 父谓词。 |
| O-05-0026 | SC36-WD-G22\|SC36-WD-G38\|SC36-WD-G39\|SC36-K01\|SC36-K10\|SC36-K13 | 实际执行产生记录；历史消费保原绑定 | out | 未编码「Witness execution record field exact selected scenario」的 scenario 父谓词。 |
| O-05-0027 | SC36-WD-G22\|SC36-WD-G38\|SC36-WD-G39\|SC36-K10\|SC36-K13 | 实际执行产生记录；历史消费保原绑定 | out | 未编码「Witness execution record field exact subject」的 scenario 父谓词。 |
| O-05-0028 | SC36-WD-G22\|SC36-WD-G39\|SC36-K10\|SC36-K13 | 实际执行产生记录；历史消费保原绑定 | out | 未编码「Witness execution record field exact implementation」的 scenario 父谓词。 |
| O-05-0029 | SC36-WD-G22\|SC36-WD-G38\|SC36-WD-G39\|SC36-K10\|SC36-K13 | 实际执行产生记录；历史消费保原绑定 | out | 未编码「Witness execution record field exact environment」的 scenario 父谓词。 |
| O-05-0030 | SC36-WD-G22\|SC36-WD-G38\|SC36-WD-G39\|SC36-K10\|SC36-K13 | 实际执行产生记录；历史消费保原绑定 | out | 未编码「Witness execution record field exact input revisions」的 scenario 父谓词。 |
| O-05-0031 | SC36-WD-G22\|SC36-WD-G23\|SC36-WD-G39\|SC36-K10\|SC36-K13 | 重复执行新发；重放只回历史 | out | 未编码「repetition new execution identity」的 scenario 父谓词。 |
| O-05-0032 | SC36-WD-G09\|SC36-WD-G24\|SC36-WD-G26\|SC36-WD-G38\|SC36-WD-G39\|SC36-K01\|SC36-K06\|SC36-K07\|SC36-K11 | Applicability评估及当前消费 | out | 未编码「Witness applicability total map」的 scenario 父谓词。 |
| O-05-0033 | SC36-WD-G24\|SC36-WD-G25\|SC36-WD-G39\|SC36-K11 | Applicability输出；执行另需admission/authorization | out | 未编码「Witness applicability exact set」的 scenario 父谓词。 |
| O-05-0034 | SC36-WD-G08\|SC36-WD-G24\|SC36-WD-G26\|SC36-WD-G39\|SC36-K11 | Applicability生成/实际消费重验 | out | 未编码「Witness applicability binding field exact subject」的 scenario 父谓词。 |
| O-05-0035 | SC36-WD-G01\|SC36-WD-G24\|SC36-WD-G26\|SC36-WD-G39\|SC36-K01\|SC36-K06\|SC36-K07\|SC36-K11 | Applicability生成/实际消费重验 | out | 未编码「Witness applicability binding field exact scenario」的 scenario 父谓词。 |
| O-05-0036 | SC36-WD-G24\|SC36-WD-G26\|SC36-WD-G39\|SC36-K11 | Applicability生成/实际消费重验 | out | 未编码「Witness applicability binding field accepted BP02 target declaration」的 scenario 父谓词。 |
| O-05-0037 | SC36-WD-G09\|SC36-WD-G24\|SC36-WD-G39\|SC36-K11 | Applicability生成/实际消费重验 | out | 未编码「Witness applicability binding field explicit obligation identity sequence」的 scenario 父谓词。 |
| O-05-0038 | SC36-WD-G09\|SC36-WD-G24\|SC36-WD-G39\|SC36-K11 | Applicability生成/实际消费重验 | out | 未编码「Witness applicability binding field each obligation owner reference」的 scenario 父谓词。 |
| O-05-0039 | SC36-WD-G25\|SC36-WD-G39\|SC36-K11 | Applicability生成/实际消费重验 | out | 未编码「Witness applicability binding field accepted exclusion rule and reason when not-applicable」的 scenario 父谓词。 |
| O-05-0040 | SC36-WD-G25\|SC36-WD-G26\|SC36-WD-G39\|SC36-K11 | 逐义务分类 | out | 未编码「Witness not applicable positive rule」的 scenario 父谓词。 |
| O-05-0041 | SC36-WD-G24\|SC36-WD-G26\|SC36-WD-G38\|SC36-WD-G39\|SC36-K11 | 评估与消费边界；历史结果不刷新 | out | 未编码「Witness applicability reject conflicting classifications」的 scenario 父谓词。 |
| O-05-0042 | SC36-WD-G24\|SC36-WD-G26\|SC36-WD-G38\|SC36-WD-G39\|SC36-K11 | 评估与消费边界；历史结果不刷新 | out | 未编码「Witness applicability reject unknown subject」的 scenario 父谓词。 |
| O-05-0043 | SC36-WD-G24\|SC36-WD-G26\|SC36-WD-G38\|SC36-WD-G39\|SC36-K11 | 评估与消费边界；历史结果不刷新 | out | 未编码「Witness applicability reject stale upstream inputs」的 scenario 父谓词。 |
| O-05-0044 | SC36-WD-G24\|SC36-WD-G26\|SC36-WD-G38\|SC36-WD-G39\|SC36-K11 | 评估与消费边界；历史结果不刷新 | out | 未编码「Witness applicability reject unknown mapping」的 scenario 父谓词。 |
| O-05-0045 | SC36-WD-G09\|SC36-WD-G24\|SC36-WD-G25\|SC36-WD-G39\|SC36-K11 | 先固定accepted target；Kernel/applicability消费 | out | 未编码「empty targets never waive Kernel」的 scenario 父谓词。 |
| O-05-0046 | SC36-WD-G09\|SC36-WD-G27\|SC36-WD-G39\|SC36-K13 | 设计逐row；实际逐branch/row verdict在运行后 | out | 未编码「coverage rows not closed scenarios」的 scenario 父谓词。 |
| O-05-0249 | SC36-WC-G20\|SC36-WD-G01\|SC36-WD-G39\|SC36-K01\|SC36-K13 | 既有合法上游及设计参数→immutable Profile→actual measurement；源读取自身须合法 | out | 未编码「EvaluationProfile field scenario」的 scenario 父谓词。 |
| O-05-0847 | SC36-WC-G26\|SC36-WC-G41\|SC36-WC-G42\|SC36-WC-G43\|SC36-WD-G01\|SC36-WD-G05\|SC36-WD-G08\|SC36-WD-G09\|SC36-WD-G10\|SC36-WD-G24\|SC36-WD-G26\|SC36-WD-G27\|SC36-WD-G28\|SC36-WD-G38\|SC36-WD-G39\|SC36-K01\|SC36-K06\|SC36-K07\|SC36-K08\|SC36-K09\|SC36-K11\|SC36-K12\|SC36-K13 | 原合法source/cut及设计选择→actual observation→exact消费/current重验 | out | 未编码「C3 source proof pending Witness source observation and coverage mapping」的 scenario 父谓词。 |
| O-05-0854 | SC36-WD-G01\|SC36-WD-G28\|SC36-WD-G29\|SC36-WD-G30\|SC36-WD-G39\|SC36-K01\|SC36-K02\|SC36-K03\|SC36-K04\|SC36-K05\|SC36-K13 | 各type设计发行与消费；非未来自己的head前置 | out | 未编码「C3 phase applicability pending Scenario Profile Definition issuance and current」的 scenario 父谓词。 |
| O-05-0855 | SC36-WD-G14\|SC36-WD-G22\|SC36-WD-G23\|SC36-WD-G27\|SC36-WD-G39\|SC36-K10\|SC36-K13 | 设计→实际执行→观察/重复与消费 | out | 未编码「C3 phase applicability pending scenario planned subjects and actual executions」的 scenario 父谓词。 |
| O-05-0856 | SC36-WD-G31\|SC36-WD-G32\|SC36-WD-G38\|SC36-WD-G39 | 执行/Evidence closure→Result发行→后继重验 | out | 未编码「C3 phase applicability pending Evidence closure and GateResult identity head」的 scenario 父谓词。 |
| O-05-0857 | SC36-WD-G33\|SC36-WD-G38\|SC36-WD-G39 | admitted test→qualification；freeze后formal；部署真实环境另核 | out | 未编码「C3 phase applicability pending qualification test formal and environment direction」的 scenario 父谓词。 |
| O-05-0858 | SC36-WD-G34\|SC36-WD-G35\|SC36-WD-G38\|SC36-WD-G39 | Baseline先有→八前序/KF Gate→freeze与activation事务 | out | 未编码「C3 phase applicability pending KernelBaseline own results and freeze transition」的 scenario 父谓词。 |
| O-05-0859 | SC36-WD-G16\|SC36-WD-G29\|SC36-WD-G36\|SC36-WD-G38\|SC36-WD-G39 | profile→measurement/EvaluationDecision/Gate→readiness | out | 未编码「C3 phase applicability pending EvaluationProfile measurement readiness phase」的 scenario 父谓词。 |
| O-05-0860 | SC36-WD-G37\|SC36-WD-G38\|SC36-WD-G39 | readiness→approval；每次新traffic当前重验；失效drain/reconcile | out | 未编码「C3 phase applicability pending production approval current bounded traffic」的 scenario 父谓词。 |

## Fixture verification

运行 `python3 -B spec/contract/reference_models/bp05_scenario_v1/test_bp05_scenario.py`。校验合成标签的存在与类型。父谓词、真实 source/current、合法读取、
持久或物理事务、fencing、runtime/Gate、C4–C7 与成熟度留待后继验收。
