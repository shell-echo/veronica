# r36 bp01 lease-use/merge/transition limited C3 reference model

本页记录 CT403 对 bp01 Lease-use admission 13 + live protected Workspace profile 11 + active
assignment 10 + AgentRun.await 10 + Workspace.merge 9 + WorkOrder.begin-termination 9 = 62 父的
limited C3 reference model：lease-use 精确绑定 admission/assignment/command/resource key/lifecycle
decision 且 one-shot；merge 需 authorized merged、拒绝 cross-tenant/app、cross-workspace 需 policy+
lineage、文件顺序非权威；transition from/to；await 依赖 current。不覆盖 62 父全部要求，也不声明
真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（62 父逐项）

0 encoded / 14 partial / 48 out-of-scope。判据：partial = 通用前置/部分检查；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-01-0203 | BR36-P-0203 | Workspace and results / Workspace.merge | partial | subset only |
| O-01-0204 | BR36-P-0204 | Workspace and results / Workspace.merge | partial | subset only |
| O-01-0205 | BR36-P-0205 | Workspace and results / Workspace.merge | partial | subset only |
| O-01-0206 | BR36-P-0206 | Workspace and results / Workspace.merge | partial | subset only |
| O-01-0207 | BR36-P-0207 | Workspace and results / Workspace.merge | partial | subset only |
| O-01-0208 | BR36-P-0208 | Workspace and results / Workspace.merge | out | no-direct-check |
| O-01-0209 | BR36-P-0209 | Workspace and results / Workspace.merge | out | no-direct-check |
| O-01-0210 | BR36-P-0210 | Workspace and results / Workspace.merge | out | no-direct-check |
| O-01-0211 | BR36-P-0211 | Workspace and results / Workspace.merge | out | no-direct-check |
| O-01-0274 | BR36-P-0274 | Assignment producer and ordered allocation / active assignment | out | no-direct-check |
| O-01-0275 | BR36-P-0275 | Assignment producer and ordered allocation / active assignment | out | no-direct-check |
| O-01-0276 | BR36-P-0276 | Assignment producer and ordered allocation / active assignment | out | no-direct-check |
| O-01-0277 | BR36-P-0277 | Assignment producer and ordered allocation / active assignment | out | no-direct-check |
| O-01-0278 | BR36-P-0278 | Assignment producer and ordered allocation / active assignment | out | no-direct-check |
| O-01-0279 | BR36-P-0279 | Assignment producer and ordered allocation / active assignment | out | no-direct-check |
| O-01-0280 | BR36-P-0280 | Assignment producer and ordered allocation / active assignment | out | no-direct-check |
| O-01-0281 | BR36-P-0281 | Assignment producer and ordered allocation / active assignment | out | no-direct-check |
| O-01-0282 | BR36-P-0282 | Assignment producer and ordered allocation / active assignment | out | no-direct-check |
| O-01-0283 | BR36-P-0283 | Assignment producer and ordered allocation / active assignment | out | no-direct-check |
| O-01-0323 | BR36-P-0323 | Work admission, actual use and one-shot consumption / Lease-use admission | partial | subset only |
| O-01-0324 | BR36-P-0324 | Work admission, actual use and one-shot consumption / Lease-use admission | partial | subset only |
| O-01-0325 | BR36-P-0325 | Work admission, actual use and one-shot consumption / Lease-use admission | partial | subset only |
| O-01-0326 | BR36-P-0326 | Work admission, actual use and one-shot consumption / Lease-use admission | partial | subset only |
| O-01-0327 | BR36-P-0327 | Work admission, actual use and one-shot consumption / Lease-use admission | partial | subset only |
| O-01-0328 | BR36-P-0328 | Work admission, actual use and one-shot consumption / Lease-use admission | out | no-direct-check |
| O-01-0329 | BR36-P-0329 | Work admission, actual use and one-shot consumption / Lease-use admission | out | no-direct-check |
| O-01-0330 | BR36-P-0330 | Work admission, actual use and one-shot consumption / Lease-use admission | out | no-direct-check |
| O-01-0331 | BR36-P-0331 | Work admission, actual use and one-shot consumption / Lease-use admission | out | no-direct-check |
| O-01-0332 | BR36-P-0332 | Work admission, actual use and one-shot consumption / Lease-use admission | out | no-direct-check |
| O-01-0333 | BR36-P-0333 | Work admission, actual use and one-shot consumption / Lease-use admission | out | no-direct-check |
| O-01-0334 | BR36-P-0334 | Work admission, actual use and one-shot consumption / Lease-use admission | out | no-direct-check |
| O-01-0335 | BR36-P-0335 | Work admission, actual use and one-shot consumption / Lease-use admission | out | no-direct-check |
| O-01-0564 | BR36-P-0564 | WorkOrder transition matrix / WorkOrder.begin-termination | partial | subset only |
| O-01-0565 | BR36-P-0565 | WorkOrder transition matrix / WorkOrder.begin-termination | partial | subset only |
| O-01-0576 | BR36-P-0576 | AgentRun transition matrix / AgentRun.await | partial | subset only |
| O-01-0577 | BR36-P-0577 | AgentRun transition matrix / AgentRun.await | partial | subset only |
| O-01-0616 | BR36-P-0616 | WorkOrder transition matrix / WorkOrder.begin-termination | out | no-direct-check |
| O-01-0617 | BR36-P-0617 | WorkOrder transition matrix / WorkOrder.begin-termination | out | no-direct-check |
| O-01-0618 | BR36-P-0618 | WorkOrder transition matrix / WorkOrder.begin-termination | out | no-direct-check |
| O-01-0619 | BR36-P-0619 | WorkOrder transition matrix / WorkOrder.begin-termination | out | no-direct-check |
| O-01-0620 | BR36-P-0620 | WorkOrder transition matrix / WorkOrder.begin-termination | out | no-direct-check |
| O-01-0621 | BR36-P-0621 | WorkOrder transition matrix / WorkOrder.begin-termination | out | no-direct-check |
| O-01-0622 | BR36-P-0622 | WorkOrder transition matrix / WorkOrder.begin-termination | out | no-direct-check |
| O-01-0666 | BR36-P-0666 | AgentRun transition matrix / AgentRun.await | out | no-direct-check |
| O-01-0667 | BR36-P-0667 | AgentRun transition matrix / AgentRun.await | out | no-direct-check |
| O-01-0668 | BR36-P-0668 | AgentRun transition matrix / AgentRun.await | out | no-direct-check |
| O-01-0669 | BR36-P-0669 | AgentRun transition matrix / AgentRun.await | out | no-direct-check |
| O-01-0670 | BR36-P-0670 | AgentRun transition matrix / AgentRun.await | out | no-direct-check |
| O-01-0671 | BR36-P-0671 | AgentRun transition matrix / AgentRun.await | out | no-direct-check |
| O-01-0672 | BR36-P-0672 | AgentRun transition matrix / AgentRun.await | out | no-direct-check |
| O-01-0673 | BR36-P-0673 | AgentRun transition matrix / AgentRun.await | out | no-direct-check |
| O-01-1071 | BR36-P-1071 | Restriction and scope limits / live protected Workspace profile | out | no-direct-check |
| O-01-1072 | BR36-P-1072 | Restriction and scope limits / live protected Workspace profile | out | no-direct-check |
| O-01-1073 | BR36-P-1073 | Restriction and scope limits / live protected Workspace profile | out | no-direct-check |
| O-01-1074 | BR36-P-1074 | Restriction and scope limits / live protected Workspace profile | out | no-direct-check |
| O-01-1075 | BR36-P-1075 | Restriction and scope limits / live protected Workspace profile | out | no-direct-check |
| O-01-1076 | BR36-P-1076 | Restriction and scope limits / live protected Workspace profile | out | no-direct-check |
| O-01-1077 | BR36-P-1077 | Restriction and scope limits / live protected Workspace profile | out | no-direct-check |
| O-01-1078 | BR36-P-1078 | Restriction and scope limits / live protected Workspace profile | out | no-direct-check |
| O-01-1079 | BR36-P-1079 | Restriction and scope limits / live protected Workspace profile | out | no-direct-check |
| O-01-1080 | BR36-P-1080 | Restriction and scope limits / live protected Workspace profile | out | no-direct-check |
| O-01-1081 | BR36-P-1081 | Restriction and scope limits / live protected Workspace profile | out | no-direct-check |

## What the model checks (all shallow/partial)

- lease_use：五绑定非空、same-payload 重放返回历史。
- merge：authorized、非文件顺序、tenant/app、cross-workspace policy+lineage；workspace 缺键 fail closed。
- transition：from/to 集合。
- await_dependency：dependency current。

未编码：lease/fencing generation/scope/Binding/holder/independent authorization、live profile 的 11
条 producer 验证（reference model 明确不能替代）、active assignment 的 10 个精确绑定、await 的 wait
condition/cuts/pending effects/timeout、merge 的 provider handle/runtime session/协作 edge/未记录共享
写、begin-termination 的 failure/completion 决定/reason/source cut/共同提交/callback。

## Tests

test_bp01_lease.py 5 个 case：lease、merge auth、cross tenant、transition、await。
运行 python3 spec/contract/reference_models/bp01_lease_v1/test_bp01_lease.py → PASS 5 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；字段是 fixture premise。
- 8,600 父 C3 全域 all open；62 父（0 encoded/14 partial）有本片子覆盖、48 父 out；本片未关闭任何父；其中
  5,805 父尚无 matrix 入口（bp01 余 540）。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
