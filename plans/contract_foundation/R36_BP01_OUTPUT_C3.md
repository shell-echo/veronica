# r36 bp01 output source/workspace/convergence limited C3 reference model

本页记录 CT409 对 bp01 剩余 15 个 phase 共 44 父的 limited C3 reference model：output source 非权威、
WorkspaceWriterAssignment 字段、三类 restriction 阻断、live write producer 验证、create-root 唯一、
pure convergence、source cut current。不覆盖全部要求，也不声明真实 source/current、读取、持久事务、
fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（44 父逐项）

0 encoded / 21 partial / 23 out-of-scope。判据：partial = 通用前置/部分检查；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-01-0094 | BR36-P-0094 | Context and Conversation / Conversation message作者/actor记录 | out | no-direct-check |
| O-01-0095 | BR36-P-0095 | Context and Conversation / Conversation message作者/actor记录 | out | no-direct-check |
| O-01-0101 | BR36-P-0101 | Context and Conversation / ConversationHistoryCut | partial | subset only |
| O-01-0102 | BR36-P-0102 | Context and Conversation / ConversationHistoryCut | partial | subset only |
| O-01-0213 | BR36-P-0213 | Workspace and results / normalized invocation/technical-operation outcome中的输出来源 | partial | subset only |
| O-01-0214 | BR36-P-0214 | Workspace and results / normalized invocation/technical-operation outcome中的输出来源 | partial | subset only |
| O-01-0215 | BR36-P-0215 | Workspace and results / normalized invocation/technical-operation outcome中的输出来源 | partial | subset only |
| O-01-0216 | BR36-P-0216 | Workspace and results / 受保护callback/poll观察中的输出来源 | partial | subset only |
| O-01-0217 | BR36-P-0217 | Workspace and results / 受保护callback/poll观察中的输出来源 | partial | subset only |
| O-01-0218 | BR36-P-0218 | Workspace and results / 受保护callback/poll观察中的输出来源 | partial | subset only |
| O-01-0219 | BR36-P-0219 | Workspace and results / ArtifactRevision输出内容及其来源 | partial | subset only |
| O-01-0220 | BR36-P-0220 | Workspace and results / ArtifactRevision输出内容及其来源 | partial | subset only |
| O-01-0221 | BR36-P-0221 | Workspace and results / ArtifactRevision输出内容及其来源 | partial | subset only |
| O-01-0224 | BR36-P-0224 | Single-use Workspace writer assignment / WorkspaceWriterAssignment | partial | subset only |
| O-01-0225 | BR36-P-0225 | Single-use Workspace writer assignment / WorkspaceWriterAssignment | partial | subset only |
| O-01-0226 | BR36-P-0226 | Single-use Workspace writer assignment / WorkspaceWriterAssignment | partial | subset only |
| O-01-0317 | BR36-P-0317 | Work admission, actual use and one-shot consumption / work admission restriction race | partial | subset only |
| O-01-0318 | BR36-P-0318 | Work admission, actual use and one-shot consumption / work admission restriction race | partial | subset only |
| O-01-0319 | BR36-P-0319 | Work admission, actual use and one-shot consumption / work admission restriction race | out | no-direct-check |
| O-01-0320 | BR36-P-0320 | Work admission, actual use and one-shot consumption / work admission | out | no-direct-check |
| O-01-0321 | BR36-P-0321 | Work admission, actual use and one-shot consumption / work admission | out | no-direct-check |
| O-01-0322 | BR36-P-0322 | Work admission, actual use and one-shot consumption / work admission | out | no-direct-check |
| O-01-0401 | BR36-P-0401 | Restriction and scope limits / live protected write | partial | subset only |
| O-01-0402 | BR36-P-0402 | Restriction and scope limits / live protected write | out | no-direct-check |
| O-01-0403 | BR36-P-0403 | Restriction and scope limits / live protected write | out | no-direct-check |
| O-01-0451 | BR36-P-0451 | State and immutable inputs / execution generations | out | no-direct-check |
| O-01-0452 | BR36-P-0452 | State and immutable inputs / execution generations | out | no-direct-check |
| O-01-0453 | BR36-P-0453 | State and immutable inputs / execution generations | out | no-direct-check |
| O-01-0504 | BR36-P-0504 | Serialization and A/B/C application / create/create-root authority | out | no-direct-check |
| O-01-0505 | BR36-P-0505 | Serialization and A/B/C application / create/create-root authority | out | no-direct-check |
| O-01-0506 | BR36-P-0506 | Serialization and A/B/C application / create/create-root authority | partial | subset only |
| O-01-0530 | BR36-P-0530 | Serialization and A/B/C application / pure convergence | partial | subset only |
| O-01-0531 | BR36-P-0531 | Serialization and A/B/C application / pure convergence | out | no-direct-check |
| O-01-0532 | BR36-P-0532 | Serialization and A/B/C application / pure convergence | out | no-direct-check |
| O-01-0570 | BR36-P-0570 | AgentRun transition matrix / AgentRun.create-root | out | no-direct-check |
| O-01-0571 | BR36-P-0571 | AgentRun transition matrix / AgentRun.create-root | out | no-direct-check |
| O-01-0638 | BR36-P-0638 | AgentRun transition matrix / AgentRun.create-root | out | no-direct-check |
| O-01-0771 | BR36-P-0771 | Termination, cancellation and recovery races / run close convergence | partial | subset only |
| O-01-0772 | BR36-P-0772 | Termination, cancellation and recovery races / run close convergence | out | no-direct-check |
| O-01-0773 | BR36-P-0773 | Termination, cancellation and recovery races / run close convergence | out | no-direct-check |
| O-01-0774 | BR36-P-0774 | Termination, cancellation and recovery races / run close convergence | partial | subset only |
| O-01-1038 | BR36-P-1038 | Workspace and results / Workspace source-cut | out | no-direct-check |
| O-01-1039 | BR36-P-1039 | Workspace and results / Workspace source-cut | out | no-direct-check |
| O-01-1040 | BR36-P-1040 | Workspace and results / Workspace source-cut | out | no-direct-check |

## What the model checks (all shallow/partial)

- output：invocation/callback/artifact 观察不是 authority，observed 入 digest。
- writer_assignment：四字段非空。
- restriction：三类 restriction 各自保留，restriction/admission/unknown 三分支。
- live_write：protected 需 producer verified。
- create_root：same-admission replay 返回历史，第二 root 拒绝。
- convergence：pure 且无 pending effects。
- source_cut：cut current。

未编码：Conversation 作者/历史 cut、profile 非适用性、scope 完整性、execution generations、create-root
authority、WO create 事务、terminal convergence、optional child relinquish、ArtifactRevision 内容、
source cut lineage/visibility、output partial/unknown。Workspace contribution/output consumption、conversation
作者/历史 cut、assignment issuance/orphan、create-root authority、execution generations、phase 字段。

## Tests

test_bp01_output.py 7 个 case：output、assignment、restriction、live、root、convergence、cut。
运行 python3 spec/contract/reference_models/bp01_output_v1/test_bp01_output.py → PASS 7 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；source/fields 是 fixture premise。
- 8,600 父 C3 全域 all open；44 父（0 encoded/21 partial）有本片子覆盖、23 父 out；本片未关闭任何父；其中
  5,366 父尚无 matrix 入口（bp01 余 101）。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
