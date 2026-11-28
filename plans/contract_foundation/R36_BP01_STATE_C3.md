# r36 bp01 state/transition records limited C3 reference model

本页记录 CT408 对 bp01 剩余 10 个 phase 共 40 父的 limited C3 reference model：record edge、final
outcome、generation +1、context assembly、activation（pending/allocation/lease）、restriction race。
不覆盖全部要求，也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（40 父逐项）

0 encoded / 26 partial / 14 out-of-scope。判据：partial = 通用前置/部分检查；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-01-0191 | BR36-P-0191 | Context Engineering / Context assembly | partial | subset only |
| O-01-0192 | BR36-P-0192 | Context Engineering / Context assembly | partial | subset only |
| O-01-0193 | BR36-P-0193 | Context Engineering / Context assembly | partial | subset only |
| O-01-0194 | BR36-P-0194 | Context Engineering / Context assembly | partial | subset only |
| O-01-0284 | BR36-P-0284 | Assignment producer and ordered allocation / assignment activation | partial | subset only |
| O-01-0285 | BR36-P-0285 | Assignment producer and ordered allocation / assignment activation | partial | subset only |
| O-01-0286 | BR36-P-0286 | Assignment producer and ordered allocation / assignment activation | partial | subset only |
| O-01-0287 | BR36-P-0287 | Assignment producer and ordered allocation / assignment activation | partial | subset only |
| O-01-0296 | BR36-P-0296 | Assignment producer and ordered allocation / bounded assignment | out | no-direct-check |
| O-01-0297 | BR36-P-0297 | Assignment producer and ordered allocation / bounded assignment | out | no-direct-check |
| O-01-0298 | BR36-P-0298 | Assignment producer and ordered allocation / bounded assignment | out | no-direct-check |
| O-01-0299 | BR36-P-0299 | Assignment producer and ordered allocation / bounded assignment | out | no-direct-check |
| O-01-0435 | BR36-P-0435 | State and immutable inputs / execution final outcome | partial | subset only |
| O-01-0436 | BR36-P-0436 | State and immutable inputs / execution final outcome | partial | subset only |
| O-01-0437 | BR36-P-0437 | State and immutable inputs / execution final outcome | partial | subset only |
| O-01-0438 | BR36-P-0438 | State and immutable inputs / execution final outcome | partial | subset only |
| O-01-0454 | BR36-P-0454 | State and immutable inputs / execution ownership generation | partial | subset only |
| O-01-0455 | BR36-P-0455 | State and immutable inputs / execution ownership generation | partial | subset only |
| O-01-0456 | BR36-P-0456 | State and immutable inputs / execution ownership generation | partial | subset only |
| O-01-0457 | BR36-P-0457 | State and immutable inputs / execution ownership generation | partial | subset only |
| O-01-0465 | BR36-P-0465 | State and immutable inputs / completion criteria | out | no-direct-check |
| O-01-0466 | BR36-P-0466 | State and immutable inputs / completion criteria | out | no-direct-check |
| O-01-0467 | BR36-P-0467 | State and immutable inputs / completion criteria | out | no-direct-check |
| O-01-0468 | BR36-P-0468 | State and immutable inputs / completion criteria | out | no-direct-check |
| O-01-0566 | BR36-P-0566 | WorkOrder transition matrix / WorkOrder.record-convergence | partial | subset only |
| O-01-0567 | BR36-P-0567 | WorkOrder transition matrix / WorkOrder.record-convergence | partial | subset only |
| O-01-0580 | BR36-P-0580 | AgentRun transition matrix / AgentRun.record-progress | partial | subset only |
| O-01-0581 | BR36-P-0581 | AgentRun transition matrix / AgentRun.record-progress | partial | subset only |
| O-01-0592 | BR36-P-0592 | AgentRun transition matrix / AgentRun.record-drain | partial | subset only |
| O-01-0593 | BR36-P-0593 | AgentRun transition matrix / AgentRun.record-drain | partial | subset only |
| O-01-0594 | BR36-P-0594 | AgentRun transition matrix / AgentRun.close | partial | subset only |
| O-01-0595 | BR36-P-0595 | AgentRun transition matrix / AgentRun.close | partial | subset only |
| O-01-0623 | BR36-P-0623 | WorkOrder transition matrix / WorkOrder.record-convergence | out | no-direct-check |
| O-01-0624 | BR36-P-0624 | WorkOrder transition matrix / WorkOrder.record-convergence | out | no-direct-check |
| O-01-0681 | BR36-P-0681 | AgentRun transition matrix / AgentRun.record-progress | partial | subset only |
| O-01-0682 | BR36-P-0682 | AgentRun transition matrix / AgentRun.record-progress | partial | subset only |
| O-01-0718 | BR36-P-0718 | AgentRun transition matrix / AgentRun.record-drain | out | no-direct-check |
| O-01-0719 | BR36-P-0719 | AgentRun transition matrix / AgentRun.record-drain | out | no-direct-check |
| O-01-0720 | BR36-P-0720 | AgentRun transition matrix / AgentRun.close | out | no-direct-check |
| O-01-0721 | BR36-P-0721 | AgentRun transition matrix / AgentRun.close | out | no-direct-check |

## What the model checks (all shallow/partial)

- record：closed absorbing、from→to 集合（调用方 fixture）。
- final_outcome：closed 仅 succeeded/failed/cancelled（unresolved 非终态）。
- generations：current == previous + 1。
- assembly：sources/representation 非空。
- activation：pending/allocation/lease 非空。
- restriction_race：restriction 赢→无新 admission；admission 赢→in-flight。

未编码：record 的 authority/lineage/current slot、final outcome 的 precedence、generation 的存储、
assembly 的 trust/precedence、activation 的 Lease/fencing/Binding、restriction 的具体范围。

## Tests

test_bp01_state.py 6 个 case：record、outcome、generation、assembly、activation、restriction。
运行 python3 spec/contract/reference_models/bp01_state_v1/test_bp01_state.py → PASS 6 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；phase/state 是 fixture premise。
- 8,600 父 C3 全域 all open；40 父（0 encoded/26 partial）有本片子覆盖、14 父 out；本片未关闭任何父；其中
  5,410 父尚无 matrix 入口（bp01 余 145）。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
