# r36 Witness 执行证据完整性追溯

[accepted r36 member10 第 193–212 行](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/10_KERNEL_WITNESS_AND_EVALUATION.md#L193-L212)
对应 M10-U0027–0029 的 32 条直接工作。依据[来源表](traceability/r36_bp05_remaining_sources.csv)、
[原父表](traceability/bp05_obligations.csv)、[处置表](traceability/r36_bp05_remaining_disposition.csv)
及[工作表](traceability/r36_bp05_remaining_work.csv)核对当前 owner、phase 和原 consumer。
下列证据只覆盖各切片已证明的局部关系，32 项工作仍为 `open`，案例仍为 `not_executed`。

## 逐分支判定与可信观察

| 原文行 | 原父 | 工作 | 原文要求 | 当前证据及未验范围 |
|---:|---|---|---|---|
| 193 | O-05-0214 | B5-W0168 | 每个必需分支绑定执行记录。 | CT522 比较选定分支的执行引用及观察，实际执行记录来源待验。 |
| 193–194 | O-05-0215 | B5-W0169 | 每个分支分别有 passed、failed 或 unresolved 判定。 | CT522 计算合成分支的局部结果并聚合选定义务，独立分支记录和正式判定待验。 |
| 194 | O-05-0216 | B5-W0170 | 缺执行不得通过。 | CT522 拒绝所选分支缺失，实际执行缺失证据待验。 |
| 194 | O-05-0217 | B5-W0171 | 来源含混不得通过。 | CT522 检查选定源观察的精确绑定及证明，真实来源唯一性待验。 |
| 195 | O-05-0218 | B5-W0172 | 无效证据不得通过。 | CT489 和 CT522 拒绝无效合成证明，实际证据链待验。 |
| 195 | O-05-0219 | B5-W0173 | 必需清理不完整不得通过。 | CT522 对合成清理未完成保留 unresolved，实际清理事实待验。 |
| 195 | O-05-0220 | B5-W0174 | 适用性过时不得通过。 | CT522 检查选定当次适用性观察，真实发行与当前性待验。 |
| 195–196 | O-05-0221 | B5-W0175 | 输入不兼容不得通过。 | CT522 比较选定 Scenario、环境、实现和输入引用，真实兼容关系待验。 |
| 196 | O-05-0222 | B5-W0176 | 总成功比例不能覆盖必需分支失败或未知。 | CT522 合成聚合保留失败和未知，完整必需分支集合及正式结果待验。 |
| 196–197 | O-05-0223 | B5-W0177 | 测试数量不能覆盖必需分支失败或未知。 | CT522 按已选分支观察判断，正式同版套件的全部必需项待验。 |
| 197 | O-05-0224 | B5-W0178 | 多数票不能覆盖必需分支失败或未知。 | CT522 的合成聚合保留失败与未知，真实分支判定待验。 |
| 197 | O-05-0225 | B5-W0179 | 参考结果不能覆盖必需分支失败或未知。 | CT522 结果限于 fixture 比较，真实执行与参考结果的独立证据待验。 |
| 198–199 | O-05-0226 | B5-W0180 | 期望负例须同时观察预期拒绝或未知及无未授权效果。 | CT522 分别检查合成 outcome 与 unauthorized effect，实际 owner 的两类观察待验。 |
| 193–199 | O-05-0842 | B5-W0795 | 原执行和每项分支判定分别需要其真实 producer。 | CT522 独立比较合成观察，实际 issuer 及原来源仍开放。原工作还涵盖非 Witness 受限测试的执行来源。 |

前 13 项为 `execution` phase。B5-W0795 保持原 `runtime` phase，属于 producer 来源待证条目。
各项执行和判定的 owner 是实际原 producer。按类型和阶段分别核定 issuer、source 及 key，
禁止由 Scenario 或 runner 代签，独立 producer 的身份关系待证。Scenario 的设计身份及相关
合成比较均保留各自范围。

[CT524](../CT524_R36_WITNESS_VERDICT_REGRESSION.md) 增补 B5-W0176–0178 的混合合成判定回归，
核跨覆盖行失败与未知同时存在时的聚合及错误候选。B5-W0179 的独立参考结果证据仍待验。

## 执行历史与执行前政策

| 原文行 | 原父 | 工作 | 原文要求 | 当前证据及未验范围 |
|---:|---|---|---|---|
| 203 | O-05-0227 | B5-W0181 | evaluator ordering 在执行前固定。 | CT512 核选定政策的执行前观察及精确 evaluator/Fixture 绑定，ordering 未覆盖。 |
| 203 | O-05-0228 | B5-W0182 | repetitions 在执行前固定。 | CT512 比较合成重复次数及政策时点，实际政策来源及执行覆盖待验。 |
| 203 | O-05-0229 | B5-W0183 | seeds 在执行前固定。 | CT512 未覆盖 seeds 的版本和执行绑定。 |
| 204 | O-05-0230 | B5-W0184 | fault schedules 在执行前固定。 | CT512 未覆盖 fault schedule 的版本与执行绑定。 |
| 203–208 | O-05-0231 | B5-W0185 | 具体阈值和次数按执行前冻结的版本化政策，禁止事后改值。 | CT512 核一个整数阈值、重复次数及时间关系，正式 policy authority 和实际执行待验。 |
| 204–207 | O-05-0232 | B5-W0186 | 确定性案例必须重复且 authoritative outcome 无冲突，非确定性测量按冻结 profile 保留种子、重复分布及不确定性，禁止只选最佳运行。 | CT522 是选定分支的有界合成比较，重复测量和分布证据待验。 |
| 201–203 | O-05-0233 | B5-W0187 | 环境或实现变化使受影响观察失效，保留失败历史，经授权的新执行有独立身份并关联原因，禁止重写历史。 | CT510 核有限环境换版后的重评，CT522 核选定执行身份。实际失效、授权及完整历史待验。 |
| 207–208 | O-05-0844 | B5-W0797 | 具体 count、seed、evaluator、threshold 和当前政策须来自原权威发行的预选版本。 | CT512 使用合成政策输入与选定观察，原 issuer 仍待验。禁止 runner 事后选值或 Definition owner 代签，缺授权来源由原 Blueprint 处理。 |

八项均为 `execution` phase。前七项保持执行和分支判定原 producer 的责任，B5-W0797 保持
具体政策源的 issuer 待证。原来源和 consumer 关系以工作表为准。

## 授权及成熟度边界

| 原文行 | 原父 | 工作 | 原文要求 | 当前证据及未验范围 |
|---:|---|---|---|---|
| 210 | O-05-0234 | B5-W0188 | Witness 遵守当前 MinimumTestAdmissionDecision。 | CT500–CT506 比较选定合成准入与环境，实际准入及执行证据待验。 |
| 210 | O-05-0235 | B5-W0189 | 执行需要当前 BP03 授权。 | CT500 核合成当前授权观察，实际合法授权与读取待验。 |
| 211 | O-05-0236 | B5-W0190 | 执行满足精确资源边界。 | CT520 核有限组件资源测量，实际 Witness 资源边界待验。 |
| 211 | O-05-0237 | B5-W0191 | 执行满足精确数据边界。 | CT500–CT506 的环境或准入合成证据保留其范围，实际数据处理边界待验。 |
| 211 | O-05-0238 | B5-W0192 | Witness 成功不授予安装。 | CT522 返回有限 fixture 比较结果，正式安装权威与拒绝案例待验。 |
| 211–212 | O-05-0239 | B5-W0193 | Witness 成功不授予激活。 | CT522 返回有限 fixture 比较结果，正式激活决定和拒绝案例待验。 |
| 212 | O-05-0240 | B5-W0194 | Witness 成功不授予业务使用。 | CT522 返回有限 fixture 比较结果，业务使用原授权与拒绝案例待验。 |
| 212 | O-05-0241 | B5-W0195 | Witness 成功不授予正式 Module admission。 | CT522 返回有限 fixture 比较结果，正式 Module admission 的独立验收待验。 |
| 212 | O-05-0242 | B5-W0196 | Witness 成功不授予生产流量。 | CT478 追溯生产批准，CT522 保留比较范围，实际生产许可待验。 |
| 212 | O-05-0243 | B5-W0197 | Witness 成功不授予 Kernel freeze。 | CT477 追溯冻结前置与决定，CT522 的候选保留有限范围，实际冻结决定待验。 |

十项均为 `execution` phase。原执行 producer 负责其自身观察和判定，授权、准入及成熟度决定继续
由各原权威负责。O-05-0847 和 O-05-0855 的其他语义关系由[Scenario 处置表](traceability/r36_scenario_disposition.csv)承接。

[CT500](../CT500_R36_RESTRICTED_TEST_ENVIRONMENT.md) ·
[CT510](../CT510_R36_ENVIRONMENT_CHANGE_REASSESSMENT.md) ·
[CT512](../CT512_R36_GATE_POLICY_PREEXECUTION.md) ·
[CT522](../CT522_R36_INTEGRATION_ASSESSMENT.md)
