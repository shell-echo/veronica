# r36 bp01 protected merge/active assignment inheritance limited C3 reference model

本页记录 CT399 对 bp01 protected merge 22 + active assignment immutable inheritance 21 = 43 父的
limited C3 reference model：active assignment 的 WorkOrder/AgentRun/ownership generation/execution
revision/actor 必须等于精确 pending predecessor 的同名字段；实际 mutation 独立消费当前 Grant/
policy/approval/Credential/purpose/sharing。不覆盖 43 父全部要求，也不声明真实 source/current、
读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（43 父逐项）

0 encoded / 11 partial / 32 out-of-scope。判据：encoded = 专用谓词；partial = 仅通用前置/部分检查；
out = 无代码路径；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-01-0343 | BR36-P-0343 | Work admission, actual use and one-shot consumption / protected merge | partial | subset only |
| O-01-0344 | BR36-P-0344 | Work admission, actual use and one-shot consumption / protected merge | partial | subset only |
| O-01-0345 | BR36-P-0345 | Work admission, actual use and one-shot consumption / protected merge | partial | subset only |
| O-01-0346 | BR36-P-0346 | Work admission, actual use and one-shot consumption / protected merge | partial | subset only |
| O-01-0347 | BR36-P-0347 | Work admission, actual use and one-shot consumption / protected merge | partial | subset only |
| O-01-0348 | BR36-P-0348 | Work admission, actual use and one-shot consumption / protected merge | partial | subset only |
| O-01-0349 | BR36-P-0349 | Work admission, actual use and one-shot consumption / protected merge | out | no-direct-check |
| O-01-0350 | BR36-P-0350 | Work admission, actual use and one-shot consumption / protected merge | out | no-direct-check |
| O-01-0351 | BR36-P-0351 | Work admission, actual use and one-shot consumption / protected merge | out | no-direct-check |
| O-01-0352 | BR36-P-0352 | Work admission, actual use and one-shot consumption / protected merge | out | no-direct-check |
| O-01-0353 | BR36-P-0353 | Work admission, actual use and one-shot consumption / protected merge | out | no-direct-check |
| O-01-0354 | BR36-P-0354 | Work admission, actual use and one-shot consumption / protected merge | out | no-direct-check |
| O-01-0355 | BR36-P-0355 | Work admission, actual use and one-shot consumption / protected merge | out | no-direct-check |
| O-01-0356 | BR36-P-0356 | Work admission, actual use and one-shot consumption / protected merge | out | no-direct-check |
| O-01-0357 | BR36-P-0357 | Work admission, actual use and one-shot consumption / protected merge | out | no-direct-check |
| O-01-0358 | BR36-P-0358 | Work admission, actual use and one-shot consumption / protected merge | out | no-direct-check |
| O-01-0359 | BR36-P-0359 | Work admission, actual use and one-shot consumption / protected merge | out | no-direct-check |
| O-01-0360 | BR36-P-0360 | Work admission, actual use and one-shot consumption / protected merge | out | no-direct-check |
| O-01-0361 | BR36-P-0361 | Work admission, actual use and one-shot consumption / protected merge | out | no-direct-check |
| O-01-0362 | BR36-P-0362 | Work admission, actual use and one-shot consumption / protected merge | out | no-direct-check |
| O-01-0363 | BR36-P-0363 | Work admission, actual use and one-shot consumption / protected merge | out | no-direct-check |
| O-01-0364 | BR36-P-0364 | Work admission, actual use and one-shot consumption / protected merge | out | no-direct-check |
| O-01-1083 | BR36-P-1083 | Assignment producer and ordered allocation / active assignment immutable inheritance | partial | subset only |
| O-01-1084 | BR36-P-1084 | Assignment producer and ordered allocation / active assignment immutable inheritance | partial | subset only |
| O-01-1085 | BR36-P-1085 | Assignment producer and ordered allocation / active assignment immutable inheritance | partial | subset only |
| O-01-1086 | BR36-P-1086 | Assignment producer and ordered allocation / active assignment immutable inheritance | partial | subset only |
| O-01-1087 | BR36-P-1087 | Assignment producer and ordered allocation / active assignment immutable inheritance | partial | subset only |
| O-01-1088 | BR36-P-1088 | Assignment producer and ordered allocation / active assignment immutable inheritance | out | no-direct-check |
| O-01-1089 | BR36-P-1089 | Assignment producer and ordered allocation / active assignment immutable inheritance | out | no-direct-check |
| O-01-1090 | BR36-P-1090 | Assignment producer and ordered allocation / active assignment immutable inheritance | out | no-direct-check |
| O-01-1091 | BR36-P-1091 | Assignment producer and ordered allocation / active assignment immutable inheritance | out | no-direct-check |
| O-01-1092 | BR36-P-1092 | Assignment producer and ordered allocation / active assignment immutable inheritance | out | no-direct-check |
| O-01-1093 | BR36-P-1093 | Assignment producer and ordered allocation / active assignment immutable inheritance | out | no-direct-check |
| O-01-1094 | BR36-P-1094 | Assignment producer and ordered allocation / active assignment immutable inheritance | out | no-direct-check |
| O-01-1095 | BR36-P-1095 | Assignment producer and ordered allocation / active assignment immutable inheritance | out | no-direct-check |
| O-01-1096 | BR36-P-1096 | Assignment producer and ordered allocation / active assignment immutable inheritance | out | no-direct-check |
| O-01-1097 | BR36-P-1097 | Assignment producer and ordered allocation / active assignment immutable inheritance | out | no-direct-check |
| O-01-1098 | BR36-P-1098 | Assignment producer and ordered allocation / active assignment immutable inheritance | out | no-direct-check |
| O-01-1099 | BR36-P-1099 | Assignment producer and ordered allocation / active assignment immutable inheritance | out | no-direct-check |
| O-01-1100 | BR36-P-1100 | Assignment producer and ordered allocation / active assignment immutable inheritance | out | no-direct-check |
| O-01-1101 | BR36-P-1101 | Assignment producer and ordered allocation / active assignment immutable inheritance | out | no-direct-check |
| O-01-1102 | BR36-P-1102 | Assignment producer and ordered allocation / active assignment immutable inheritance | out | no-direct-check |
| O-01-1103 | BR36-P-1103 | Assignment producer and ordered allocation / active assignment immutable inheritance | out | no-direct-check |

## What the model checks (all shallow/partial)

- inherit：五字段与 pending predecessor 逐一相等。
- consume_current：六类 current 真值标志（第 7 类 Data Handling 未建模）。

未编码：inheritance 的 21 字段族完整比较、protected merge 的 protected/merge 语义、mutation 与
Grant/policy/approval/Credential 的 exact binding、sharing/purpose 的具体规则。

## Tests

test_bp01_inheritance.py 3 个 case：inheritance match/mismatch、missing、consume current。
运行 python3 spec/contract/reference_models/bp01_inheritance_v1/test_bp01_inheritance.py → PASS 3 /
FAILED 0；需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用
本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；pending/active 是 fixture premise。
- 793 行 bp01 remaining C3 全 open；43 父（0 encoded/11 partial）有本片子覆盖、32 父 out；本片未动
  8,557 父；其余 6,661 父（726 bp01 + 5,935 其他域）仍 open；C3 全域 8,600 全 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
