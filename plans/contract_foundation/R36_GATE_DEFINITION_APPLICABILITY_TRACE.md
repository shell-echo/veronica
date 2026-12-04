# r36 Gate 定义与适用性原子追溯

直接来源按原表列示。`11` 指 [member11](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/11_ARCHITECTURE_ACCEPTANCE.md)，
`10` 指 [member10](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/10_KERNEL_WITNESS_AND_EVALUATION.md)，
`ADR` 指 [DECISIONS.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) 的有效 `ADR-BP05-002-R1`。
[计划](../CT492_R36_GATE_DEFINITION_APPLICABILITY_TRACE.md) · [来源表](traceability/r36_bp05_remaining_sources.csv) ·
[工作表](traceability/r36_bp05_remaining_work.csv) · [处置表](traceability/r36_bp05_remaining_disposition.csv)

| 原父 | 工作 | 阶段 | 直接来源 / 精确位置 | 发行约束与消费 |
|---|---|---|---|---|
| O-05-0498 | B5-W0451 | gate-definitions | M11-U0077、MD-U1367 · 11:182–184、189–191 / ADR:3779 | Gate Definition Authority 把一个允许的分支绑定到精确定义。按 catalog 拒绝错类型及拓宽的分支。 |
| O-05-0499 | B5-W0452 | gate-definitions | M11-U0077、MD-U1367 · 11:183–184 / ADR:3779 | 固定对应 Blueprint 语义 revision；执行与消费核所选完整输入。 |
| O-05-0500 | B5-W0453 | gate-definitions | M11-U0077、MD-U1367 · 11:183–184 / ADR:3779 | 固定精确 Contract 语义 revision；输入漂移须按新精确绑定重新验收。 |
| O-05-0501 | B5-W0454 | gate-definitions | M11-U0077、MD-U1367 · 11:184、189–191 / ADR:3779 | 固定必需前置及其类型绑定，阻断删除或弱化任何强制前置。 |
| O-05-0502 | B5-W0455 | gate-definitions | M11-U0077、MD-U1367 · 11:184–185、189–191 / ADR:3779 | 固定适用义务映射及 accepted predicate，义务遗漏、未知或错语义交由失败/未知路径。 |
| O-05-0503 | B5-W0456 | gate-definitions | M11-U0077、MD-U1367 · 11:185、187–188 / ADR:3779 | 固定 evaluator 定义，具体版本的来源与执行证据另核。runner 不能看完结果再换定义。 |
| O-05-0504 | B5-W0457 | gate-definitions | M11-U0077、MD-U1367 · 11:185 / ADR:3779 | 固定执行适用的精确 Fixture 定义，另核实际使用的版本和结果。 |
| O-05-0505 | B5-W0458 | gate-definitions | M11-U0077、MD-U1367 · 11:185、187–188 / ADR:3779 | 固定适用 policy revision。Gate 执行只能消费权威发行的具体值。 |
| O-05-0506 | B5-W0459 | gate-definitions | M11-U0077、MD-U1367 · 11:185、187–188 / ADR:3779 | 固定适用 profile revision，实际执行的范围与参数须核同版。 |
| O-05-0507 | B5-W0460 | gate-definitions | M11-U0077、MD-U1367 · 11:185–186 / ADR:3779 | 固定证据要求；哪个 producer 的哪个证明可用于该义务须按确切规则核对。 |
| O-05-0508 | B5-W0461 | gate-definitions | M11-U0077、MD-U1367 · 11:186 / ADR:3779 | 固定定义内的有效性规则，证据自身有效性和当前可消费性另核。 |
| O-05-0509 | B5-W0462 | gate-definitions | M11-U0077、MD-U1367 · 11:186 / ADR:3779 | 固定撤回规则。消费方重验当前性并保留此前历史结果。 |
| O-05-0510 | B5-W0463 | gate-definitions | M11-U0077、MD-U1367 · 11:186 / ADR:3779 | 定义明示 timeout 与 unknown 行为，禁止把空结果、超时或缺证转通过。 |
| O-05-0511 | B5-W0464 | gate-definitions | M11-U0077、MD-U1367 · 11:186–187 / ADR:3779 | 固定每条定义的精确 Result Authority。定义签发、实际结果签发和证据认证分别核。 |
| O-05-0512 | B5-W0465 | gate-definitions | M11-U0077 · 11:189–191 | 定义实例化 closed catalog 和 accepted predicates。新增分支、删 required predecessor、改领域语义或适用性须先经 Blueprint/Contract。 |
| O-05-0513 | B5-W0466 | gate-definitions | M11-U0077 · 11:187–188 | 具体 policy 值由来源权威预发不可变版本。runner 不拥有事后选择或削弱政策的权限。 |
| O-05-0514 | B5-W0467 | gate-definitions | M11-U0078 · 11:193–201 | Gate Applicability Authority 依据本次定义、确切主题及当前规则给 `required`、`not-applicable` 或 `unresolved`。冻结八前置始终 required。扩展集为空时，ExtensionFreezeGate 验证精确的 accepted 空声明，并为零目标成员签发普通的 required-Gate 结果。 |
| O-05-0515 | B5-W0468 | gate-definitions | M11-U0078 · 11:195–201 | 仅 accepted 规则的正向排除谓词可得 `not-applicable`。未知、空查询、错分支均无法排除。冻结后 Gate 按自己的主题及用途判断。 |
| O-05-0844 | B5-W0797 | execution | M10-U0028、M10-U0032、M11-U0077 · 10:201–208、224–232 / 11:185–188 | 各原评估入口须核 evaluator/Fixture、阈值与重复次数的实际 producer、权威版本及验证前固定。按适用规则绑定种子、故障日程、随机化和不确定性，保留失败及新执行的原因链。按 Witness 与产品 Evaluation 的原范围施用。 |
| O-05-0850 | B5-W0802 | gate-definitions | M11-U0077、M11-U0079、M11-U0083 · 11:186–188、203–209、298–307 | 定义指定的实际 Result Authority 须独立认证并证明授权。当前信任政策、key 或 attestation 及可信根分别可验证。缺一即阻断有利消费，保留证据类和 BP03 读取边界。 |

后继为 ContractArtifactGate 锁独立选定的有限定义和适用性比较。第 211–217 行的
后继消费还须核精确定义、当前 authority、有效性和同一 composition。实际 evaluator、
主体内容、同版 Conformance、真实证据签发、读取和 Gate 结果各按原阶段验收。
原工作与案例仍为 `open` 和 `not_executed`。[CT479](R36_CONTRACT_ARTIFACT_GATE_TRACE.md) ·
[证据信任追溯](R36_EVIDENCE_TRUST_ATOMIC_TRACE.md)

[CT493](../CT493_R36_CONTRACT_ARTIFACT_GATE_INPUTS.md)（`accepted`，有限 C3）
对应 B5-W0451–0468 与 B5-W0532–0538。仅核独立选定 ContractArtifactGate 的定义、
合成内容和适用性输入。原工作与案例仍为 `open` 和 `not_executed`。

[CT511](../CT511_R36_GATE_DEFINITION_CATALOG.md)（`accepted`，有限 C3）
对应 B5-W0451–0465，核 13 种目录分支、前置主题关系和各自选定的定义规则。

[CT512](../CT512_R36_GATE_POLICY_PREEXECUTION.md)（`accepted`，有限 C3）
对应 B5-W0466 与 B5-W0797，核具体策略载荷、执行前选定和消费时的原权威观察。

[CT513](../CT513_R36_GATE_APPLICABILITY.md)（`in_progress`，有限 C3）
对应 B5-W0467 与 B5-W0468，核适用性决定和规则来源。八个冻结前置要求各自的 Gate，
无已选 Gate 级正向谓词的排除请求保持 unresolved。
