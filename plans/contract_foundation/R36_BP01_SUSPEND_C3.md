# r36 bp01 suspend/close/completion/CAS limited C3 reference model

本页记录 CT405 对 bp01 剩余 10 个 phase（confirm-suspend、continue-wait、authority key、completion
evaluation、WorkOrder.close、derived result、protected merge acceptance、merged assignment
consumption、assignment consume CAS、confirm-suspend）共 85 父（含 close outcome precedence 7 父）的 limited C3 reference model：suspend
证据 current、transition from/to/closed absorbing、completion conclusive 且不冲突、CAS expected
current + one-shot、close outcome precedence。不覆盖 78 父全部要求，也不声明真实 source/current、
读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（78 父逐项）

0 encoded / 47 partial / 38 out-of-scope。判据：partial = 通用前置/部分检查；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-01-0374 | BR36-P-0374 | Work admission, actual use and one-shot consumption / assignment consume CAS | partial | subset only |
| O-01-0375 | BR36-P-0375 | Work admission, actual use and one-shot consumption / assignment consume CAS | partial | subset only |
| O-01-0376 | BR36-P-0376 | Work admission, actual use and one-shot consumption / assignment consume CAS | partial | subset only |
| O-01-0377 | BR36-P-0377 | Work admission, actual use and one-shot consumption / assignment consume CAS | partial | subset only |
| O-01-0378 | BR36-P-0378 | Work admission, actual use and one-shot consumption / assignment consume CAS | partial | subset only |
| O-01-0379 | BR36-P-0379 | Work admission, actual use and one-shot consumption / assignment consume CAS | partial | subset only |
| O-01-0380 | BR36-P-0380 | Work admission, actual use and one-shot consumption / assignment consume CAS | partial | subset only |
| O-01-0392 | BR36-P-0392 | Restriction and scope limits / confirm-suspend证据消费 | partial | subset only |
| O-01-0393 | BR36-P-0393 | Restriction and scope limits / confirm-suspend证据消费 | partial | subset only |
| O-01-0394 | BR36-P-0394 | Restriction and scope limits / confirm-suspend证据消费 | partial | subset only |
| O-01-0395 | BR36-P-0395 | Restriction and scope limits / confirm-suspend证据消费 | partial | subset only |
| O-01-0396 | BR36-P-0396 | Restriction and scope limits / confirm-suspend证据消费 | partial | subset only |
| O-01-0397 | BR36-P-0397 | Restriction and scope limits / confirm-suspend证据消费 | partial | subset only |
| O-01-0398 | BR36-P-0398 | Restriction and scope limits / confirm-suspend证据消费 | partial | subset only |
| O-01-0399 | BR36-P-0399 | Restriction and scope limits / confirm-suspend证据消费 | partial | subset only |
| O-01-0400 | BR36-P-0400 | Restriction and scope limits / confirm-suspend证据消费 | partial | subset only |
| O-01-0470 | BR36-P-0470 | State and immutable inputs / completion evaluation | partial | subset only |
| O-01-0471 | BR36-P-0471 | State and immutable inputs / completion evaluation | partial | subset only |
| O-01-0472 | BR36-P-0472 | State and immutable inputs / completion evaluation | partial | subset only |
| O-01-0473 | BR36-P-0473 | State and immutable inputs / completion evaluation | partial | subset only |
| O-01-0474 | BR36-P-0474 | State and immutable inputs / completion evaluation | partial | subset only |
| O-01-0475 | BR36-P-0475 | State and immutable inputs / completion evaluation | partial | subset only |
| O-01-0476 | BR36-P-0476 | State and immutable inputs / completion evaluation | partial | subset only |
| O-01-0477 | BR36-P-0477 | State and immutable inputs / completion evaluation | partial | subset only |
| O-01-0578 | BR36-P-0578 | AgentRun transition matrix / AgentRun.continue-wait | partial | subset only |
| O-01-0579 | BR36-P-0579 | AgentRun transition matrix / AgentRun.continue-wait | partial | subset only |
| O-01-0586 | BR36-P-0586 | AgentRun transition matrix / AgentRun.confirm-suspend | partial | subset only |
| O-01-0587 | BR36-P-0587 | AgentRun transition matrix / AgentRun.confirm-suspend | partial | subset only |
| O-01-0674 | BR36-P-0674 | AgentRun transition matrix / AgentRun.continue-wait | partial | subset only |
| O-01-0675 | BR36-P-0675 | AgentRun transition matrix / AgentRun.continue-wait | partial | subset only |
| O-01-0676 | BR36-P-0676 | AgentRun transition matrix / AgentRun.continue-wait | partial | subset only |
| O-01-0677 | BR36-P-0677 | AgentRun transition matrix / AgentRun.continue-wait | partial | subset only |
| O-01-0678 | BR36-P-0678 | AgentRun transition matrix / AgentRun.continue-wait | partial | subset only |
| O-01-0679 | BR36-P-0679 | AgentRun transition matrix / AgentRun.continue-wait | partial | subset only |
| O-01-0680 | BR36-P-0680 | AgentRun transition matrix / AgentRun.continue-wait | partial | subset only |
| O-01-0695 | BR36-P-0695 | AgentRun transition matrix / AgentRun.confirm-suspend | partial | subset only |
| O-01-0696 | BR36-P-0696 | AgentRun transition matrix / AgentRun.confirm-suspend | partial | subset only |
| O-01-0697 | BR36-P-0697 | AgentRun transition matrix / AgentRun.confirm-suspend | partial | subset only |
| O-01-0698 | BR36-P-0698 | AgentRun transition matrix / AgentRun.confirm-suspend | partial | subset only |
| O-01-0699 | BR36-P-0699 | AgentRun transition matrix / AgentRun.confirm-suspend | partial | subset only |
| O-01-0775 | BR36-P-0775 | Termination, cancellation and recovery races / close outcome precedence | partial | subset only |
| O-01-0776 | BR36-P-0776 | Termination, cancellation and recovery races / close outcome precedence | partial | subset only |
| O-01-0777 | BR36-P-0777 | Termination, cancellation and recovery races / close outcome precedence | partial | subset only |
| O-01-0778 | BR36-P-0778 | Termination, cancellation and recovery races / close outcome precedence | partial | subset only |
| O-01-0779 | BR36-P-0779 | Termination, cancellation and recovery races / close outcome precedence | partial | subset only |
| O-01-0780 | BR36-P-0780 | Termination, cancellation and recovery races / close outcome precedence | partial | subset only |
| O-01-0781 | BR36-P-0781 | Termination, cancellation and recovery races / close outcome precedence | partial | subset only |
| O-01-0227 | BR36-P-0227 | Assignment producer and ordered allocation / assignment authority key | out | no-direct-check |
| O-01-0228 | BR36-P-0228 | Assignment producer and ordered allocation / assignment authority key | out | no-direct-check |
| O-01-0229 | BR36-P-0229 | Assignment producer and ordered allocation / assignment authority key | out | no-direct-check |
| O-01-0230 | BR36-P-0230 | Assignment producer and ordered allocation / assignment authority key | out | no-direct-check |
| O-01-0231 | BR36-P-0231 | Assignment producer and ordered allocation / assignment authority key | out | no-direct-check |
| O-01-0232 | BR36-P-0232 | Assignment producer and ordered allocation / assignment authority key | out | no-direct-check |
| O-01-0233 | BR36-P-0233 | Assignment producer and ordered allocation / assignment authority key | out | no-direct-check |
| O-01-0234 | BR36-P-0234 | Assignment producer and ordered allocation / assignment authority key | out | no-direct-check |
| O-01-0336 | BR36-P-0336 | Work admission, actual use and one-shot consumption / protected merge acceptance | out | no-direct-check |
| O-01-0337 | BR36-P-0337 | Work admission, actual use and one-shot consumption / protected merge acceptance | out | no-direct-check |
| O-01-0338 | BR36-P-0338 | Work admission, actual use and one-shot consumption / protected merge acceptance | out | no-direct-check |
| O-01-0339 | BR36-P-0339 | Work admission, actual use and one-shot consumption / protected merge acceptance | out | no-direct-check |
| O-01-0340 | BR36-P-0340 | Work admission, actual use and one-shot consumption / protected merge acceptance | out | no-direct-check |
| O-01-0341 | BR36-P-0341 | Work admission, actual use and one-shot consumption / protected merge acceptance | out | no-direct-check |
| O-01-0342 | BR36-P-0342 | Work admission, actual use and one-shot consumption / protected merge acceptance | out | no-direct-check |
| O-01-0367 | BR36-P-0367 | Work admission, actual use and one-shot consumption / merged assignment consumption | out | no-direct-check |
| O-01-0368 | BR36-P-0368 | Work admission, actual use and one-shot consumption / merged assignment consumption | out | no-direct-check |
| O-01-0369 | BR36-P-0369 | Work admission, actual use and one-shot consumption / merged assignment consumption | out | no-direct-check |
| O-01-0370 | BR36-P-0370 | Work admission, actual use and one-shot consumption / merged assignment consumption | out | no-direct-check |
| O-01-0371 | BR36-P-0371 | Work admission, actual use and one-shot consumption / merged assignment consumption | out | no-direct-check |
| O-01-0372 | BR36-P-0372 | Work admission, actual use and one-shot consumption / merged assignment consumption | out | no-direct-check |
| O-01-0373 | BR36-P-0373 | Work admission, actual use and one-shot consumption / merged assignment consumption | out | no-direct-check |
| O-01-0568 | BR36-P-0568 | WorkOrder transition matrix / WorkOrder.close | out | no-direct-check |
| O-01-0569 | BR36-P-0569 | WorkOrder transition matrix / WorkOrder.close | out | no-direct-check |
| O-01-0625 | BR36-P-0625 | WorkOrder transition matrix / WorkOrder.close | out | no-direct-check |
| O-01-0626 | BR36-P-0626 | WorkOrder transition matrix / WorkOrder.close | out | no-direct-check |
| O-01-0627 | BR36-P-0627 | WorkOrder transition matrix / WorkOrder.close | out | no-direct-check |
| O-01-0628 | BR36-P-0628 | WorkOrder transition matrix / WorkOrder.close | out | no-direct-check |
| O-01-0629 | BR36-P-0629 | WorkOrder transition matrix / WorkOrder.close | out | no-direct-check |
| O-01-0630 | BR36-P-0630 | WorkOrder transition matrix / WorkOrder.close | out | no-direct-check |
| O-01-1023 | BR36-P-1023 | Decision / derived Context result | out | no-direct-check |
| O-01-1024 | BR36-P-1024 | Decision / derived Context result | out | no-direct-check |
| O-01-1025 | BR36-P-1025 | Decision / derived Context result | out | no-direct-check |
| O-01-1026 | BR36-P-1026 | Decision / derived Context result | out | no-direct-check |
| O-01-1027 | BR36-P-1027 | Decision / derived Context result | out | no-direct-check |
| O-01-1028 | BR36-P-1028 | Decision / derived Context result | out | no-direct-check |
| O-01-1029 | BR36-P-1029 | Decision / derived Context result | out | no-direct-check |
| O-01-1030 | BR36-P-1030 | Decision / derived Context result | out | no-direct-check |

## What the model checks (all shallow/partial)

- confirm_suspend：证据 current、仅 suspending→suspended。
- transition：AgentRun + WorkOrder phase、closed absorbing、from/to 允许集合。
- completion：satisfied/failed 不冲突、必须 conclusive（all-false 拒绝）。
- cas_consume：绑定 assignment、expected==observed、one-shot。
- outcome_precedence：failed > cancelled > succeeded 顺序，all-false 拒绝。

未编码：suspend 证据来源、authority key 绑定、completion criteria 的 exact 语义、merge acceptance/
consumption 的具体谓词、crash recovery、close 的完整 terminal predicate。

## Tests

test_bp01_suspend.py 5 个 case：confirm、transition、completion、CAS、precedence。
运行 python3 spec/contract/reference_models/bp01_suspend_v1/test_bp01_suspend.py → PASS 5 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；evidence/phase 是 fixture premise。
- 8,600 父 C3 全域 all open；85 父（0 encoded/47 partial）有本片子覆盖、38 父 out；本片未关闭任何父；其中
  5,570 父尚无 matrix 入口（bp01 余 305）。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
