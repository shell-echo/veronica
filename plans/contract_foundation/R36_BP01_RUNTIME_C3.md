# r36 bp01 execution/termination/serialization limited C3 reference model

本页记录 CT406 对 bp01 剩余 11 个 phase 共 69 父的 limited C3 reference model：request-stop/
request-suspend 边、closed outcome、crash recovery current、ExecutionContext 四字段、
WorkOrder/continuation serialization、immutable completion criteria、pending assignment/
Workspace allocation/bounded proposal 前提。不覆盖 69 父全部要求，也不声明真实 source/current、
读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（69 父逐项）

0 encoded / 2 partial / 67 out-of-scope。判据：partial = 通用前置/部分检查；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-01-0118 | BR36-P-0118 | Context Engineering / ExecutionContext | out | no-direct-check |
| O-01-0119 | BR36-P-0119 | Context Engineering / ExecutionContext | out | no-direct-check |
| O-01-0120 | BR36-P-0120 | Context Engineering / ExecutionContext | out | no-direct-check |
| O-01-0121 | BR36-P-0121 | Context Engineering / ExecutionContext | out | no-direct-check |
| O-01-0122 | BR36-P-0122 | Context Engineering / ExecutionContext | out | no-direct-check |
| O-01-0123 | BR36-P-0123 | Context Engineering / ExecutionContext | out | no-direct-check |
| O-01-0160 | BR36-P-0160 | Context Engineering / side-effect dispatch | out | no-direct-check |
| O-01-0161 | BR36-P-0161 | Context Engineering / side-effect dispatch | out | no-direct-check |
| O-01-0162 | BR36-P-0162 | Context Engineering / side-effect dispatch | out | no-direct-check |
| O-01-0163 | BR36-P-0163 | Context Engineering / side-effect dispatch | out | no-direct-check |
| O-01-0164 | BR36-P-0164 | Context Engineering / side-effect dispatch | out | no-direct-check |
| O-01-0165 | BR36-P-0165 | Context Engineering / side-effect dispatch | out | no-direct-check |
| O-01-0262 | BR36-P-0262 | Assignment producer and ordered allocation / pending assignment | out | no-direct-check |
| O-01-0263 | BR36-P-0263 | Assignment producer and ordered allocation / pending assignment | out | no-direct-check |
| O-01-0264 | BR36-P-0264 | Assignment producer and ordered allocation / pending assignment | out | no-direct-check |
| O-01-0265 | BR36-P-0265 | Assignment producer and ordered allocation / pending assignment | out | no-direct-check |
| O-01-0266 | BR36-P-0266 | Assignment producer and ordered allocation / pending assignment | out | no-direct-check |
| O-01-0267 | BR36-P-0267 | Assignment producer and ordered allocation / pending assignment | out | no-direct-check |
| O-01-0268 | BR36-P-0268 | Assignment producer and ordered allocation / Workspace allocation | out | no-direct-check |
| O-01-0269 | BR36-P-0269 | Assignment producer and ordered allocation / Workspace allocation | out | no-direct-check |
| O-01-0270 | BR36-P-0270 | Assignment producer and ordered allocation / Workspace allocation | out | no-direct-check |
| O-01-0271 | BR36-P-0271 | Assignment producer and ordered allocation / Workspace allocation | out | no-direct-check |
| O-01-0272 | BR36-P-0272 | Assignment producer and ordered allocation / Workspace allocation | out | no-direct-check |
| O-01-0273 | BR36-P-0273 | Assignment producer and ordered allocation / Workspace allocation | out | no-direct-check |
| O-01-0290 | BR36-P-0290 | Assignment producer and ordered allocation / bounded proposal | out | no-direct-check |
| O-01-0291 | BR36-P-0291 | Assignment producer and ordered allocation / bounded proposal | out | no-direct-check |
| O-01-0292 | BR36-P-0292 | Assignment producer and ordered allocation / bounded proposal | out | no-direct-check |
| O-01-0293 | BR36-P-0293 | Assignment producer and ordered allocation / bounded proposal | out | no-direct-check |
| O-01-0294 | BR36-P-0294 | Assignment producer and ordered allocation / bounded proposal | out | no-direct-check |
| O-01-0295 | BR36-P-0295 | Assignment producer and ordered allocation / bounded proposal | out | no-direct-check |
| O-01-0459 | BR36-P-0459 | State and immutable inputs / immutable completion criteria | out | no-direct-check |
| O-01-0460 | BR36-P-0460 | State and immutable inputs / immutable completion criteria | out | no-direct-check |
| O-01-0461 | BR36-P-0461 | State and immutable inputs / immutable completion criteria | out | no-direct-check |
| O-01-0462 | BR36-P-0462 | State and immutable inputs / immutable completion criteria | out | no-direct-check |
| O-01-0463 | BR36-P-0463 | State and immutable inputs / immutable completion criteria | out | no-direct-check |
| O-01-0464 | BR36-P-0464 | State and immutable inputs / immutable completion criteria | out | no-direct-check |
| O-01-0480 | BR36-P-0480 | Serialization and A/B/C application / WorkOrder serialization | out | no-direct-check |
| O-01-0481 | BR36-P-0481 | Serialization and A/B/C application / WorkOrder serialization | out | no-direct-check |
| O-01-0482 | BR36-P-0482 | Serialization and A/B/C application / WorkOrder serialization | out | no-direct-check |
| O-01-0483 | BR36-P-0483 | Serialization and A/B/C application / WorkOrder serialization | out | no-direct-check |
| O-01-0484 | BR36-P-0484 | Serialization and A/B/C application / WorkOrder serialization | out | no-direct-check |
| O-01-0485 | BR36-P-0485 | Serialization and A/B/C application / WorkOrder serialization | out | no-direct-check |
| O-01-0513 | BR36-P-0513 | Serialization and A/B/C application / continuation/control | out | no-direct-check |
| O-01-0514 | BR36-P-0514 | Serialization and A/B/C application / continuation/control | out | no-direct-check |
| O-01-0515 | BR36-P-0515 | Serialization and A/B/C application / continuation/control | out | no-direct-check |
| O-01-0516 | BR36-P-0516 | Serialization and A/B/C application / continuation/control | out | no-direct-check |
| O-01-0517 | BR36-P-0517 | Serialization and A/B/C application / continuation/control | out | no-direct-check |
| O-01-0518 | BR36-P-0518 | Serialization and A/B/C application / continuation/control | out | no-direct-check |
| O-01-0590 | BR36-P-0590 | AgentRun transition matrix / AgentRun.request-stop | partial | subset only |
| O-01-0591 | BR36-P-0591 | AgentRun transition matrix / AgentRun.request-stop | partial | subset only |
| O-01-0713 | BR36-P-0713 | AgentRun transition matrix / AgentRun.request-stop | out | no-direct-check |
| O-01-0714 | BR36-P-0714 | AgentRun transition matrix / AgentRun.request-stop | out | no-direct-check |
| O-01-0715 | BR36-P-0715 | AgentRun transition matrix / AgentRun.request-stop | out | no-direct-check |
| O-01-0716 | BR36-P-0716 | AgentRun transition matrix / AgentRun.request-stop | out | no-direct-check |
| O-01-0717 | BR36-P-0717 | AgentRun transition matrix / AgentRun.request-stop | out | no-direct-check |
| O-01-0764 | BR36-P-0764 | Termination, cancellation and recovery races / run close terminal predicate | out | no-direct-check |
| O-01-0765 | BR36-P-0765 | Termination, cancellation and recovery races / run close terminal predicate | out | no-direct-check |
| O-01-0766 | BR36-P-0766 | Termination, cancellation and recovery races / run close terminal predicate | out | no-direct-check |
| O-01-0767 | BR36-P-0767 | Termination, cancellation and recovery races / run close terminal predicate | out | no-direct-check |
| O-01-0768 | BR36-P-0768 | Termination, cancellation and recovery races / run close terminal predicate | out | no-direct-check |
| O-01-0769 | BR36-P-0769 | Termination, cancellation and recovery races / run close terminal predicate | out | no-direct-check |
| O-01-0770 | BR36-P-0770 | Termination, cancellation and recovery races / run close terminal predicate | out | no-direct-check |
| O-01-0801 | BR36-P-0801 | Termination, cancellation and recovery races / crash recovery | out | no-direct-check |
| O-01-0802 | BR36-P-0802 | Termination, cancellation and recovery races / crash recovery | out | no-direct-check |
| O-01-0803 | BR36-P-0803 | Termination, cancellation and recovery races / crash recovery | out | no-direct-check |
| O-01-0804 | BR36-P-0804 | Termination, cancellation and recovery races / crash recovery | out | no-direct-check |
| O-01-0805 | BR36-P-0805 | Termination, cancellation and recovery races / crash recovery | out | no-direct-check |
| O-01-0806 | BR36-P-0806 | Termination, cancellation and recovery races / crash recovery | out | no-direct-check |
| O-01-0807 | BR36-P-0807 | Termination, cancellation and recovery races / crash recovery | out | no-direct-check |

## What the model checks (all shallow/partial)

- request：request-stop→stopping、request-suspend→suspending、closed absorbing（仅 0590/0591）。
- terminal：closed 必须有 outcome，非 closed 不得有 outcome。
- crash_recovery：recovered state 非空且 current。
- execution_context：run/WO/revision/phase 非空（通用检查，不是 0118-0123 的来源/信任语义）。
- serialized：subject/revision/digest 非空（未编码 key/ordering/单 winner）。
- immutable_criteria：changed 由调用方声明（循环证据）。

未编码：request 的 authority、terminal predicate 全表、recovery 的 crash/fencing、serialization 的
canonical 内容、pending allocation/bounded proposal 的具体谓词。

## Tests

test_bp01_runtime.py 6 个 case：request、terminal、recovery、context、serialization、criteria。
运行 python3 spec/contract/reference_models/bp01_runtime_v1/test_bp01_runtime.py → PASS 6 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；phase/state 是 fixture premise。
- 8,600 父 C3 全域 all open；69 父（0 encoded/2 partial）有本片子覆盖、67 父 out；本片未关闭任何父；其中
  5,501 父尚无 matrix 入口（bp01 余 236）。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
