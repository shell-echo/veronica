# r36 bp01 WorkspaceWriterAssignment limited C3 reference model

本页记录 CT398 对 bp01 WorkspaceWriterAssignment 24 父的 limited C3 reference model：首次 assignment
只 claim expected absence；后继比较 current 并 advance generation；历史 assignment 不可变；载体精确
保留 WorkOrder/AgentRun/ownership generation/execution revision/actor。不覆盖 24 父全部要求，也不声明
真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（24 父逐项）

0 encoded / 24 partial / 0 out-of-scope。判据：partial = 通用前置/部分检查；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-01-0235 | BR36-P-0235 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0236 | BR36-P-0236 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0237 | BR36-P-0237 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0238 | BR36-P-0238 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0239 | BR36-P-0239 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0240 | BR36-P-0240 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0241 | BR36-P-0241 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0242 | BR36-P-0242 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0243 | BR36-P-0243 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0244 | BR36-P-0244 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0245 | BR36-P-0245 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0246 | BR36-P-0246 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0247 | BR36-P-0247 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0248 | BR36-P-0248 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0249 | BR36-P-0249 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0250 | BR36-P-0250 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0251 | BR36-P-0251 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0252 | BR36-P-0252 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0253 | BR36-P-0253 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0254 | BR36-P-0254 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0255 | BR36-P-0255 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0256 | BR36-P-0256 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0257 | BR36-P-0257 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |
| O-01-0258 | BR36-P-0258 | Assignment producer and ordered allocation / WorkspaceWriterAssignment | partial | generic precondition only |

## What the model checks (all shallow/partial)

- claim：首次、expected absence、无 current。
- advance：observed == expected == current，advance generation。
- history_immutable：返回历史序列。
- fields：WorkOrder/AgentRun/generation/revision/actor 非空。

未编码：assignment 的 owner/authority 绑定、generation 语义、execution ownership 的 current 证明、
actor 的真实认证、历史不可变的存储/证明。

## Tests

test_bp01_assignment.py 4 个 case：claim、advance、history、fields。
运行 python3 spec/contract/reference_models/bp01_assignment_v1/test_bp01_assignment.py → PASS 4 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；assignment 是 fixture premise。
- 793 行 bp01 remaining C3 全 open；24 父（0 encoded/24 partial）有本片子覆盖；bp01 余 769 父与
  5,935 个其他域父（合计 6,704）仍 open；C3 全域 8,600 全 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
