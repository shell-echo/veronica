# r36 bp01 work admission/context content/AgentRun.activate limited C3 reference model

本页记录 CT401 对 bp01 Workspace work admission 17 + Context内容 16 + AgentRun.activate 15 = 48 父的
limited C3 reference model：admission 需 current admitted/grant/policy 且 one-shot 消费；activation
必须匹配允许的 from→to；content 存在不是权威；derived context 需 exact source cut + current。不覆盖
48 父全部要求，也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（48 父逐项）

0 encoded / 24 partial / 24 out-of-scope。判据：partial = 通用前置/部分检查；均未关闭。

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
| O-01-0300 | BR36-P-0300 | Work admission, actual use and one-shot consumption / Workspace work admission | out | no-direct-check |
| O-01-0301 | BR36-P-0301 | Work admission, actual use and one-shot consumption / Workspace work admission | out | no-direct-check |
| O-01-0302 | BR36-P-0302 | Work admission, actual use and one-shot consumption / Workspace work admission | partial | subset only |
| O-01-0303 | BR36-P-0303 | Work admission, actual use and one-shot consumption / Workspace work admission | partial | subset only |
| O-01-0304 | BR36-P-0304 | Work admission, actual use and one-shot consumption / Workspace work admission | out | no-direct-check |
| O-01-0305 | BR36-P-0305 | Work admission, actual use and one-shot consumption / Workspace work admission | out | no-direct-check |
| O-01-0306 | BR36-P-0306 | Work admission, actual use and one-shot consumption / Workspace work admission | out | no-direct-check |
| O-01-0307 | BR36-P-0307 | Work admission, actual use and one-shot consumption / Workspace work admission | partial | subset only |
| O-01-0308 | BR36-P-0308 | Work admission, actual use and one-shot consumption / Workspace work admission | out | no-direct-check |
| O-01-0309 | BR36-P-0309 | Work admission, actual use and one-shot consumption / Workspace work admission | out | no-direct-check |
| O-01-0310 | BR36-P-0310 | Work admission, actual use and one-shot consumption / Workspace work admission | out | no-direct-check |
| O-01-0311 | BR36-P-0311 | Work admission, actual use and one-shot consumption / Workspace work admission | out | no-direct-check |
| O-01-0312 | BR36-P-0312 | Work admission, actual use and one-shot consumption / Workspace work admission | out | no-direct-check |
| O-01-0313 | BR36-P-0313 | Work admission, actual use and one-shot consumption / Workspace work admission | out | no-direct-check |
| O-01-0314 | BR36-P-0314 | Work admission, actual use and one-shot consumption / Workspace work admission | partial | subset only |
| O-01-0315 | BR36-P-0315 | Work admission, actual use and one-shot consumption / Workspace work admission | out | no-direct-check |
| O-01-0316 | BR36-P-0316 | Work admission, actual use and one-shot consumption / Workspace work admission | partial | subset only |
| O-01-0574 | BR36-P-0574 | AgentRun transition matrix / AgentRun.activate | partial | subset only |
| O-01-0575 | BR36-P-0575 | AgentRun transition matrix / AgentRun.activate | partial | subset only |
| O-01-0653 | BR36-P-0653 | AgentRun transition matrix / AgentRun.activate | out | no-direct-check |
| O-01-0654 | BR36-P-0654 | AgentRun transition matrix / AgentRun.activate | out | no-direct-check |
| O-01-0655 | BR36-P-0655 | AgentRun transition matrix / AgentRun.activate | out | no-direct-check |
| O-01-0656 | BR36-P-0656 | AgentRun transition matrix / AgentRun.activate | out | no-direct-check |
| O-01-0657 | BR36-P-0657 | AgentRun transition matrix / AgentRun.activate | out | no-direct-check |
| O-01-0658 | BR36-P-0658 | AgentRun transition matrix / AgentRun.activate | out | no-direct-check |
| O-01-0659 | BR36-P-0659 | AgentRun transition matrix / AgentRun.activate | out | no-direct-check |
| O-01-0660 | BR36-P-0660 | AgentRun transition matrix / AgentRun.activate | out | no-direct-check |
| O-01-0661 | BR36-P-0661 | AgentRun transition matrix / AgentRun.activate | out | no-direct-check |
| O-01-0662 | BR36-P-0662 | AgentRun transition matrix / AgentRun.activate | out | no-direct-check |
| O-01-0663 | BR36-P-0663 | AgentRun transition matrix / AgentRun.activate | out | no-direct-check |
| O-01-0664 | BR36-P-0664 | AgentRun transition matrix / AgentRun.activate | out | no-direct-check |
| O-01-0665 | BR36-P-0665 | AgentRun transition matrix / AgentRun.activate | partial | subset only |

## What the model checks (all shallow/partial)

- admit：current admitted/grant/policy，one-shot 历史重放返回历史结果。
- activate：AgentRun phase 词汇 + 允许的 from→to 边。
- context_opaque：content 存在不得作为权威。
- derived_context：exact source cut + current。

未编码：admission 的完整 authority/scope 绑定、phase 排除/共同提交、activate 的 Lease/fencing/OAD/
source cut/WO 绑定、Context 内容的
opaque/classification 规则、DerivedContextResult 的 current/失败语义、AgentRun 全 transition matrix。

## Tests

test_bp01_work.py 4 个 case：admission、activation、content、derived。
运行 python3 spec/contract/reference_models/bp01_work_v1/test_bp01_work.py → PASS 4 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；key/phases 是 fixture premise。
- 8,600 父 C3 全域 all open；48 父（0 encoded/24 partial）有本片子覆盖、24 父 out；本片未关闭任何父；其中 5,904 父尚无任何 matrix 入口（bp01 余 639）；derived_context 仅为额外通用检查。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
