# r36 bp01 context/derived/immutable revision/transition decision limited C3 reference model

本页记录 CT402 对 bp01 Context内容 16 + DerivedContextResult 13 + ImmutableExecutionRevision 12 +
ImmutableTransitionDecision 12 = 53 父的 limited C3 reference model：prompt/conversation 等不是 final
control authority/operation authorization；derived 保留 lineage/omissions/uncertainty/reason 且不
覆盖源；revision 保留 WorkOrder/topology/lineage/phase；decision 保留 operation/actor/WO target/Run
target。不覆盖 53 父全部要求，也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、
C4–C7 或成熟度。

## Coverage（53 父逐项）

0 encoded / 29 partial / 24 out-of-scope。判据：partial = 通用前置/部分检查；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-01-0144 | BR36-P-0144 | Context Engineering / Context内容 | partial | subset only |
| O-01-0145 | BR36-P-0145 | Context Engineering / Context内容 | partial | subset only |
| O-01-0146 | BR36-P-0146 | Context Engineering / Context内容 | partial | subset only |
| O-01-0147 | BR36-P-0147 | Context Engineering / Context内容 | partial | subset only |
| O-01-0148 | BR36-P-0148 | Context Engineering / Context内容 | partial | subset only |
| O-01-0149 | BR36-P-0149 | Context Engineering / Context内容 | partial | subset only |
| O-01-0150 | BR36-P-0150 | Context Engineering / Context内容 | partial | subset only |
| O-01-0151 | BR36-P-0151 | Context Engineering / Context内容 | partial | subset only |
| O-01-0152 | BR36-P-0152 | Context Engineering / Context内容 | partial | subset only |
| O-01-0153 | BR36-P-0153 | Context Engineering / Context内容 | partial | subset only |
| O-01-0154 | BR36-P-0154 | Context Engineering / Context内容 | partial | subset only |
| O-01-0155 | BR36-P-0155 | Context Engineering / Context内容 | partial | subset only |
| O-01-0156 | BR36-P-0156 | Context Engineering / Context内容 | partial | subset only |
| O-01-0157 | BR36-P-0157 | Context Engineering / Context内容 | partial | subset only |
| O-01-0158 | BR36-P-0158 | Context Engineering / Context内容 | partial | subset only |
| O-01-0159 | BR36-P-0159 | Context Engineering / Context内容 | partial | subset only |
| O-01-0178 | BR36-P-0178 | Context Engineering / DerivedContextResult | partial | subset only |
| O-01-0179 | BR36-P-0179 | Context Engineering / DerivedContextResult | partial | subset only |
| O-01-0180 | BR36-P-0180 | Context Engineering / DerivedContextResult | partial | subset only |
| O-01-0181 | BR36-P-0181 | Context Engineering / DerivedContextResult | partial | subset only |
| O-01-0182 | BR36-P-0182 | Context Engineering / DerivedContextResult | out | no-direct-check |
| O-01-0183 | BR36-P-0183 | Context Engineering / DerivedContextResult | partial | subset only |
| O-01-0184 | BR36-P-0184 | Context Engineering / DerivedContextResult | out | no-direct-check |
| O-01-0185 | BR36-P-0185 | Context Engineering / DerivedContextResult | out | no-direct-check |
| O-01-0186 | BR36-P-0186 | Context Engineering / DerivedContextResult | out | no-direct-check |
| O-01-0187 | BR36-P-0187 | Context Engineering / DerivedContextResult | out | no-direct-check |
| O-01-0188 | BR36-P-0188 | Context Engineering / DerivedContextResult | out | no-direct-check |
| O-01-0189 | BR36-P-0189 | Context Engineering / DerivedContextResult | out | no-direct-check |
| O-01-0190 | BR36-P-0190 | Context Engineering / DerivedContextResult | out | no-direct-check |
| O-01-0439 | BR36-P-0439 | State and immutable inputs / ImmutableExecutionRevision | partial | subset only |
| O-01-0440 | BR36-P-0440 | State and immutable inputs / ImmutableExecutionRevision | partial | subset only |
| O-01-0441 | BR36-P-0441 | State and immutable inputs / ImmutableExecutionRevision | partial | subset only |
| O-01-0442 | BR36-P-0442 | State and immutable inputs / ImmutableExecutionRevision | partial | subset only |
| O-01-0443 | BR36-P-0443 | State and immutable inputs / ImmutableExecutionRevision | out | no-direct-check |
| O-01-0444 | BR36-P-0444 | State and immutable inputs / ImmutableExecutionRevision | out | no-direct-check |
| O-01-0445 | BR36-P-0445 | State and immutable inputs / ImmutableExecutionRevision | out | no-direct-check |
| O-01-0446 | BR36-P-0446 | State and immutable inputs / ImmutableExecutionRevision | out | no-direct-check |
| O-01-0447 | BR36-P-0447 | State and immutable inputs / ImmutableExecutionRevision | out | no-direct-check |
| O-01-0448 | BR36-P-0448 | State and immutable inputs / ImmutableExecutionRevision | out | no-direct-check |
| O-01-0449 | BR36-P-0449 | State and immutable inputs / ImmutableExecutionRevision | out | no-direct-check |
| O-01-0450 | BR36-P-0450 | State and immutable inputs / ImmutableExecutionRevision | out | no-direct-check |
| O-01-0491 | BR36-P-0491 | Serialization and A/B/C application / ImmutableTransitionDecision | partial | subset only |
| O-01-0492 | BR36-P-0492 | Serialization and A/B/C application / ImmutableTransitionDecision | partial | subset only |
| O-01-0493 | BR36-P-0493 | Serialization and A/B/C application / ImmutableTransitionDecision | partial | subset only |
| O-01-0494 | BR36-P-0494 | Serialization and A/B/C application / ImmutableTransitionDecision | partial | subset only |
| O-01-0495 | BR36-P-0495 | Serialization and A/B/C application / ImmutableTransitionDecision | out | no-direct-check |
| O-01-0496 | BR36-P-0496 | Serialization and A/B/C application / ImmutableTransitionDecision | out | no-direct-check |
| O-01-0497 | BR36-P-0497 | Serialization and A/B/C application / ImmutableTransitionDecision | out | no-direct-check |
| O-01-0498 | BR36-P-0498 | Serialization and A/B/C application / ImmutableTransitionDecision | out | no-direct-check |
| O-01-0499 | BR36-P-0499 | Serialization and A/B/C application / ImmutableTransitionDecision | out | no-direct-check |
| O-01-0500 | BR36-P-0500 | Serialization and A/B/C application / ImmutableTransitionDecision | out | no-direct-check |
| O-01-0501 | BR36-P-0501 | Serialization and A/B/C application / ImmutableTransitionDecision | out | no-direct-check |
| O-01-0502 | BR36-P-0502 | Serialization and A/B/C application / ImmutableTransitionDecision | out | no-direct-check |

## What the model checks (all shallow/partial)

- content_not_authority：八类来源不得声称 final control/operation authorization。
- derived：lineage/omissions/uncertainty/reason/depth 五字段非空且不覆盖源（covers_sources 必须 bool）。
- execution_revision：四字段非空。
- transition_decision：四字段非空。

未编码：八类来源逐类语义、omissions/uncertainty 的真实内容、transform reason 的权威、revision 的
current/immutable 证明、decision 的 authorization 绑定。

## Tests

test_bp01_carrier.py 4 个 case：content、derived、revision、decision。
运行 python3 spec/contract/reference_models/bp01_carrier_v1/test_bp01_carrier.py → PASS 4 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；source/fields 是 fixture premise。
- 8,600 父 C3 全域 all open；53 父（0 encoded/29 partial）有本片子覆盖、24 父 out；本片未关闭任何父；其中
  5,867 父尚无 matrix 入口（bp01 余 602；16 父与 CT401 重叠）。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
