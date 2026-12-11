# r36 bp01 remaining carriers limited C3 reference model

本页记录 CT410 对 bp01 最后 101 父的 limited C3 reference model：identity（subject/revision/owner）、
fields 非空、transition from→to、no implicit inheritance。不覆盖全部要求，也不声明真实
source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（101 父逐项）

0 encoded / 0 partial / 101 out-of-scope。判据：Carrier 为无父绑定的通用 fixture，因此全部父均无专属代码路径；
out = 无父专属路径。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-01-0212 | BR36-P-0212 | Workspace and results / ArtifactPromotionRequest | out | generic-fixture-only |
| O-01-0259 | BR36-P-0259 | Assignment producer and ordered allocation / assignment issuance | out | generic-fixture-only |
| O-01-0260 | BR36-P-0260 | Assignment producer and ordered allocation / assignment issuance | out | generic-fixture-only |
| O-01-0261 | BR36-P-0261 | Assignment producer and ordered allocation / allocation causality | out | generic-fixture-only |
| O-01-0388 | BR36-P-0388 | Restriction and scope limits / assignment revoke | out | generic-fixture-only |
| O-01-0389 | BR36-P-0389 | Restriction and scope limits / Lease逻辑use限制 | out | generic-fixture-only |
| O-01-0391 | BR36-P-0391 | Restriction and scope limits / no-new-work | out | generic-fixture-only |
| O-01-0431 | BR36-P-0431 | State and immutable inputs / WorkOrder.phase | out | generic-fixture-only |
| O-01-0432 | BR36-P-0432 | State and immutable inputs / WorkOrder.phase | out | generic-fixture-only |
| O-01-0433 | BR36-P-0433 | State and immutable inputs / AgentRun.phase | out | generic-fixture-only |
| O-01-0434 | BR36-P-0434 | State and immutable inputs / AgentRun.phase | out | generic-fixture-only |
| O-01-0469 | BR36-P-0469 | State and immutable inputs / replan/active inputs | out | generic-fixture-only |
| O-01-0503 | BR36-P-0503 | Serialization and A/B/C application / transition decision/application | out | generic-fixture-only |
| O-01-0507 | BR36-P-0507 | Serialization and A/B/C application / spawn | out | generic-fixture-only |
| O-01-0508 | BR36-P-0508 | Serialization and A/B/C application / activate | out | generic-fixture-only |
| O-01-0509 | BR36-P-0509 | Serialization and A/B/C application / continue-wait | out | generic-fixture-only |
| O-01-0510 | BR36-P-0510 | Serialization and A/B/C application / record-progress | out | generic-fixture-only |
| O-01-0511 | BR36-P-0511 | Serialization and A/B/C application / handoff | out | generic-fixture-only |
| O-01-0512 | BR36-P-0512 | Serialization and A/B/C application / resume | out | generic-fixture-only |
| O-01-0519 | BR36-P-0519 | Serialization and A/B/C application / requested cancellation/pause | out | generic-fixture-only |
| O-01-0520 | BR36-P-0520 | Serialization and A/B/C application / requested cancellation/pause | out | generic-fixture-only |
| O-01-0521 | BR36-P-0521 | Serialization and A/B/C application / BP01 protective suspension/stop | out | generic-fixture-only |
| O-01-0522 | BR36-P-0522 | Serialization and A/B/C application / BP01 protective suspension/stop | out | generic-fixture-only |
| O-01-0523 | BR36-P-0523 | Serialization and A/B/C application / await | out | generic-fixture-only |
| O-01-0524 | BR36-P-0524 | Serialization and A/B/C application / confirm-suspend | out | generic-fixture-only |
| O-01-0525 | BR36-P-0525 | Serialization and A/B/C application / record-drain(非新control) | out | generic-fixture-only |
| O-01-0526 | BR36-P-0526 | Serialization and A/B/C application / WorkOrder.begin-termination | out | generic-fixture-only |
| O-01-0527 | BR36-P-0527 | Serialization and A/B/C application / WorkOrder.record-convergence | out | generic-fixture-only |
| O-01-0528 | BR36-P-0528 | Serialization and A/B/C application / WorkOrder.close | out | generic-fixture-only |
| O-01-0529 | BR36-P-0529 | Serialization and A/B/C application / AgentRun.close | out | generic-fixture-only |
| O-01-0533 | BR36-P-0533 | Serialization and A/B/C application / convergence-triggered cleanup | out | generic-fixture-only |
| O-01-0535 | BR36-P-0535 | Serialization and A/B/C application / convergence-triggered dispatch | out | generic-fixture-only |
| O-01-0536 | BR36-P-0536 | Serialization and A/B/C application / convergence-triggered 其他external effect | out | generic-fixture-only |
| O-01-0727 | BR36-P-0727 | AgentRun transition matrix / cleanup not resume | out | generic-fixture-only |
| O-01-0728 | BR36-P-0728 | AgentRun transition matrix / cleanup not resume | out | generic-fixture-only |
| O-01-0800 | BR36-P-0800 | Termination, cancellation and recovery races / late usage after execution closure | out | generic-fixture-only |
| O-01-1020 | BR36-P-1020 | Decision / Conversation access | out | generic-fixture-only |
| O-01-1031 | BR36-P-1031 | Decision / over-limit/failed transformation | out | generic-fixture-only |
| O-01-1041 | BR36-P-1041 | Decision / Workspace fork | out | generic-fixture-only |
| O-01-1042 | BR36-P-1042 | Decision / Workspace source | out | generic-fixture-only |
| O-01-1043 | BR36-P-1043 | Consequences / Workspace source-cut | out | generic-fixture-only |
| O-01-1055 | BR36-P-1055 | Alternatives and consequences / distributed Application serialization | out | generic-fixture-only |
| O-01-1056 | BR36-P-1056 | Alternatives and consequences / external uncertainty | out | generic-fixture-only |
| O-01-1057 | BR36-P-1057 | Single-use Workspace writer assignment / Workspace writer authority | out | generic-fixture-only |
| O-01-1058 | BR36-P-1058 | Work admission, actual use and one-shot consumption / assigned holder | out | generic-fixture-only |
| O-01-1059 | BR36-P-1059 | State and immutable inputs / execution encoding | out | generic-fixture-only |
| O-01-1062 | BR36-P-1062 | AgentRun transition matrix / activate | out | generic-fixture-only |
| O-01-1063 | BR36-P-1063 | AgentRun transition matrix / activate | out | generic-fixture-only |
| O-01-1104 | BR36-P-1104 | State and immutable inputs / initial cuts existing references | out | generic-fixture-only |
| O-01-0086 | BR36-P-0086 | Context and Conversation / Conversation | out | generic-fixture-only |
| O-01-0087 | BR36-P-0087 | Context and Conversation / Context | out | generic-fixture-only |
| O-01-0088 | BR36-P-0088 | Context and Conversation / Workspace | out | generic-fixture-only |
| O-01-0089 | BR36-P-0089 | Context and Conversation / Memory | out | generic-fixture-only |
| O-01-0096 | BR36-P-0096 | Context and Conversation / Conversation.read | out | generic-fixture-only |
| O-01-0097 | BR36-P-0097 | Context and Conversation / Conversation.append | out | generic-fixture-only |
| O-01-0098 | BR36-P-0098 | Context and Conversation / Conversation.branch | out | generic-fixture-only |
| O-01-0099 | BR36-P-0099 | Context and Conversation / Conversation.share | out | generic-fixture-only |
| O-01-0100 | BR36-P-0100 | Context and Conversation / Conversation.revoke | out | generic-fixture-only |
| O-01-0166 | BR36-P-0166 | Context Engineering / Context.selection | out | generic-fixture-only |
| O-01-0167 | BR36-P-0167 | Context Engineering / Context.ordering | out | generic-fixture-only |
| O-01-0168 | BR36-P-0168 | Context Engineering / Context.projection | out | generic-fixture-only |
| O-01-0169 | BR36-P-0169 | Context Engineering / Context.allocation | out | generic-fixture-only |
| O-01-0170 | BR36-P-0170 | Context Engineering / Context.pruning | out | generic-fixture-only |
| O-01-0171 | BR36-P-0171 | Context Engineering / Context.explicit truncation | out | generic-fixture-only |
| O-01-0172 | BR36-P-0172 | Context Engineering / Context.compaction | out | generic-fixture-only |
| O-01-0173 | BR36-P-0173 | Context Engineering / Context.offloading | out | generic-fixture-only |
| O-01-0174 | BR36-P-0174 | Context Engineering / Context.retrieval | out | generic-fixture-only |
| O-01-0175 | BR36-P-0175 | Context Engineering / Context.invalidation | out | generic-fixture-only |
| O-01-0176 | BR36-P-0176 | Context Engineering / Context.recovery | out | generic-fixture-only |
| O-01-0177 | BR36-P-0177 | Context Engineering / Context.quality | out | generic-fixture-only |
| O-01-0195 | BR36-P-0195 | Workspace and results / Workspace contribution consumption | out | generic-fixture-only |
| O-01-0196 | BR36-P-0196 | Workspace and results / Workspace contribution consumption | out | generic-fixture-only |
| O-01-0197 | BR36-P-0197 | Workspace and results / Workspace fork record | out | generic-fixture-only |
| O-01-0198 | BR36-P-0198 | Workspace and results / Workspace sharing decision | out | generic-fixture-only |
| O-01-0199 | BR36-P-0199 | Workspace and results / Workspace merge request | out | generic-fixture-only |
| O-01-0200 | BR36-P-0200 | Workspace and results / Workspace merge decision/application | out | generic-fixture-only |
| O-01-0201 | BR36-P-0201 | Workspace and results / Workspace merge policy/decision | out | generic-fixture-only |
| O-01-0202 | BR36-P-0202 | Workspace and results / Workspace merge result | out | generic-fixture-only |
| O-01-0222 | BR36-P-0222 | Workspace and results / output consumption | out | generic-fixture-only |
| O-01-0223 | BR36-P-0223 | Workspace and results / output consumption | out | generic-fixture-only |
| O-01-0288 | BR36-P-0288 | Assignment producer and ordered allocation / orphan allocation | out | generic-fixture-only |
| O-01-0289 | BR36-P-0289 | Assignment producer and ordered allocation / orphan allocation | out | generic-fixture-only |
| O-01-0365 | BR36-P-0365 | Work admission, actual use and one-shot consumption / work obligation | out | generic-fixture-only |
| O-01-0366 | BR36-P-0366 | Work admission, actual use and one-shot consumption / work obligation | out | generic-fixture-only |
| O-01-0390 | BR36-P-0390 | Restriction and scope limits / 物理scope fence watermark/effect顺序 | out | generic-fixture-only |
| O-01-0458 | BR36-P-0458 | State and immutable inputs / execution optional fields | out | generic-fixture-only |
| O-01-0478 | BR36-P-0478 | State and immutable inputs / required child result | out | generic-fixture-only |
| O-01-0479 | BR36-P-0479 | State and immutable inputs / required child result | out | generic-fixture-only |
| O-01-0534 | BR36-P-0534 | Serialization and A/B/C application / convergence-triggered resource fencing request | out | generic-fixture-only |
| O-01-1021 | BR36-P-1021 | Consequences / derived Context consumption | out | generic-fixture-only |
| O-01-1022 | BR36-P-1022 | Consequences / derived Context consumption | out | generic-fixture-only |
| O-01-1037 | BR36-P-1037 | Consequences / Context quality | out | generic-fixture-only |
| O-01-1054 | BR36-P-1054 | Alternatives and consequences / execution state representation | out | generic-fixture-only |
| O-01-1060 | BR36-P-1060 | State and immutable inputs / completion criteria boundary | out | generic-fixture-only |
| O-01-1061 | BR36-P-1061 | State and immutable inputs / completion criteria boundary | out | generic-fixture-only |
| O-01-1066 | BR36-P-1066 | Restriction and scope limits / in-flight Workspace effect/fence | out | generic-fixture-only |
| O-01-1067 | BR36-P-1067 | Restriction and scope limits / in-flight Workspace effect/fence | out | generic-fixture-only |
| O-01-1068 | BR36-P-1068 | Restriction and scope limits / in-flight committed Workspace result | out | generic-fixture-only |
| O-01-1069 | BR36-P-1069 | Restriction and scope limits / in-flight unknown effect reconciliation | out | generic-fixture-only |
| O-01-1070 | BR36-P-1070 | Restriction and scope limits / in-flight quiescence proof | out | generic-fixture-only |
| O-01-1105 | BR36-P-1105 | State and immutable inputs / initial cuts explicit absence | out | generic-fixture-only |

## What the model checks (all shallow/partial)

- identity：subject/revision/owner 非空。
- fields：字段非空。
- transition：operation 的 from→to 集合。
- no_implicit_inheritance：reused permissions 需 explicit grant。

未编码：Context selection/ordering/projection/allocation/pruning/compaction/offloading/retrieval/
invalidation/recovery/quality、Conversation 作者/历史 cut、Workspace fork/sharing/merge 具体谓词、
orphan allocation、输出消费、required child result、completion criteria boundary、derived Context
consumption、in-flight effect/fence。

## Tests

test_bp01_carrier2.py 4 个 case：identity、fields、transition、inheritance。
运行 python3 spec/contract/reference_models/bp01_carrier2_v1/test_bp01_carrier2.py → PASS 4 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；subject/fields 是 fixture premise。
- 8,600 父 C3 全域 all open；101 父全部 out（仅通用 fixture，无父绑定）；本片未关闭任何父；
  bp01 793 remaining 全部有本套 C3 矩阵行（另 312 父为 disposition 入口，仍无 C3 matrix）；其余 5,265 父尚无
  matrix 入口（其他域）。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
