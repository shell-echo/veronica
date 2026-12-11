# r36 bp01 context content/WorkOrder.create limited C3 reference model

本页记录 CT400 对 bp01 Context Engineering opaque content 20 + WorkOrder.create 19 = 39 父的 limited
C3 reference model：content 存在不是 parse/render/execute/model-consume/control 五类权限的权威（representation/
media-type/opaque object 依据未建模）；WorkOrder transition 的 source 必须在 from 集合、target 必须在 to 集合；create 精确绑定
current BP03 admitted（未消费）与 exact planned identity。不覆盖 39 父全部要求，也不声明真实
source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（39 父逐项）

0 encoded / 14 partial / 25 out-of-scope。判据：partial = 通用前置/部分检查；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-01-0124 | BR36-P-0124 | Context Engineering / opaque content | partial | subset only |
| O-01-0125 | BR36-P-0125 | Context Engineering / opaque content | partial | subset only |
| O-01-0126 | BR36-P-0126 | Context Engineering / opaque content | partial | subset only |
| O-01-0127 | BR36-P-0127 | Context Engineering / opaque content | partial | subset only |
| O-01-0128 | BR36-P-0128 | Context Engineering / opaque content | partial | subset only |
| O-01-0129 | BR36-P-0129 | Context Engineering / opaque content | out | no-direct-check |
| O-01-0130 | BR36-P-0130 | Context Engineering / opaque content | out | no-direct-check |
| O-01-0131 | BR36-P-0131 | Context Engineering / opaque content | out | no-direct-check |
| O-01-0132 | BR36-P-0132 | Context Engineering / opaque content | out | no-direct-check |
| O-01-0133 | BR36-P-0133 | Context Engineering / opaque content | out | no-direct-check |
| O-01-0134 | BR36-P-0134 | Context Engineering / opaque content | out | no-direct-check |
| O-01-0135 | BR36-P-0135 | Context Engineering / opaque content | out | no-direct-check |
| O-01-0136 | BR36-P-0136 | Context Engineering / opaque content | out | no-direct-check |
| O-01-0137 | BR36-P-0137 | Context Engineering / opaque content | out | no-direct-check |
| O-01-0138 | BR36-P-0138 | Context Engineering / opaque content | out | no-direct-check |
| O-01-0139 | BR36-P-0139 | Context Engineering / opaque content | out | no-direct-check |
| O-01-0140 | BR36-P-0140 | Context Engineering / opaque content | out | no-direct-check |
| O-01-0141 | BR36-P-0141 | Context Engineering / opaque content | out | no-direct-check |
| O-01-0142 | BR36-P-0142 | Context Engineering / opaque content | out | no-direct-check |
| O-01-0143 | BR36-P-0143 | Context Engineering / opaque content | out | no-direct-check |
| O-01-0560 | BR36-P-0560 | WorkOrder transition matrix / WorkOrder.create | partial | subset only |
| O-01-0561 | BR36-P-0561 | WorkOrder transition matrix / WorkOrder.create | partial | subset only |
| O-01-0596 | BR36-P-0596 | WorkOrder transition matrix / WorkOrder.create | partial | subset only |
| O-01-0597 | BR36-P-0597 | WorkOrder transition matrix / WorkOrder.create | partial | subset only |
| O-01-0598 | BR36-P-0598 | WorkOrder transition matrix / WorkOrder.create | partial | subset only |
| O-01-0599 | BR36-P-0599 | WorkOrder transition matrix / WorkOrder.create | partial | subset only |
| O-01-0600 | BR36-P-0600 | WorkOrder transition matrix / WorkOrder.create | out | no-direct-check |
| O-01-0601 | BR36-P-0601 | WorkOrder transition matrix / WorkOrder.create | out | no-direct-check |
| O-01-0602 | BR36-P-0602 | WorkOrder transition matrix / WorkOrder.create | out | no-direct-check |
| O-01-0603 | BR36-P-0603 | WorkOrder transition matrix / WorkOrder.create | out | no-direct-check |
| O-01-0604 | BR36-P-0604 | WorkOrder transition matrix / WorkOrder.create | partial | subset only |
| O-01-0605 | BR36-P-0605 | WorkOrder transition matrix / WorkOrder.create | partial | subset only |
| O-01-0606 | BR36-P-0606 | WorkOrder transition matrix / WorkOrder.create | out | no-direct-check |
| O-01-0607 | BR36-P-0607 | WorkOrder transition matrix / WorkOrder.create | out | no-direct-check |
| O-01-0608 | BR36-P-0608 | WorkOrder transition matrix / WorkOrder.create | partial | subset only |
| O-01-0609 | BR36-P-0609 | WorkOrder transition matrix / WorkOrder.create | out | no-direct-check |
| O-01-0610 | BR36-P-0610 | WorkOrder transition matrix / WorkOrder.create | out | no-direct-check |
| O-01-0611 | BR36-P-0611 | WorkOrder transition matrix / WorkOrder.create | out | no-direct-check |
| O-01-0612 | BR36-P-0612 | WorkOrder transition matrix / WorkOrder.create | out | no-direct-check |

## What the model checks (all shallow/partial)

- content_not_authority：仅 content 存在依据；五类权限之一。
- transition：closed absorbing；source/target 在 from/to 集合内。
- admitted_decision：admitted current 且未消费（布尔前提）。
- planned_identity：planned identity 非空且 inputs 非空（不证明 current）。


未编码：representation 相似/media-type/opaque retained object、Context 内容完整 opaque 规则、WorkOrder transition matrix 全表、admission
decision 的 authority/ref、planned WorkOrder 的完整参数绑定、消费 claim 的 expected absence。

## Tests

test_bp01_context.py 4 个 case：content、transition、admitted、planned。
运行 python3 spec/contract/reference_models/bp01_context_v1/test_bp01_context.py → PASS 4 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；content/transition 是 fixture premise。
- 8,600 父 C3 全域 all open；39 父（0 encoded/14 partial）有本片子覆盖、25 父 out；本片未关闭任何父；其中 8,561 父无本片矩阵入口（754 bp01 + 7,807 其他域）。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
