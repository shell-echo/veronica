# r36 bp00 boundary-invariants/failure-convergence limited C3 reference model

本页记录 CT393 对 bp00 boundary-invariants 47 + failure-convergence 51 = 98 父的 limited C3
reference model：每个权威 fact 同一时刻一个 logical writer，生产/存储/显示副本不获得 writer；
State/Audit/Recording/Telemetry 分层且后三层不能写 current；authority/identity/scope/eligibility/
authorization/applicability 独立；private identity 不能决定平台控制；unknown/missing/conflicting/
stale/cross-lineage/unresolvable 输入 fail closed；BP00 不选 technology/topology、不产生 Gate/Contract。
不覆盖 98 父全部要求，也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7
或成熟度。

## Coverage（98 父逐项）

0 encoded / 20 partial / 78 out-of-scope。判据：encoded = 专用谓词；partial = 仅通用前置/部分检查；
out = 无代码路径；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-00-0002 | BW-W0001 | boundary-invariants | partial | subset only |
| O-00-0005 | BW-W0002 | boundary-invariants | partial | subset only |
| O-00-0006 | BW-W0003 | boundary-invariants | partial | subset only |
| O-00-0007 | BW-W0004 | boundary-invariants | partial | subset only |
| O-00-0008 | BW-W0005 | boundary-invariants | partial | subset only |
| O-00-0009 | BW-W0006 | boundary-invariants | partial | subset only |
| O-00-0010 | BW-W0007 | boundary-invariants | partial | subset only |
| O-00-0011 | BW-W0008 | boundary-invariants | partial | subset only |
| O-00-0012 | BW-W0009 | boundary-invariants | partial | subset only |
| O-00-0013 | BW-W0010 | boundary-invariants | partial | subset only |
| O-00-0014 | BW-W0011 | boundary-invariants | partial | subset only |
| O-00-0015 | BW-W0012 | boundary-invariants | partial | subset only |
| O-00-0016 | BW-W0013 | boundary-invariants | partial | subset only |
| O-00-0017 | BW-W0014 | boundary-invariants | partial | subset only |
| O-00-0018 | BW-W0015 | boundary-invariants | partial | subset only |
| O-00-0019 | BW-W0016 | boundary-invariants | partial | subset only |
| O-00-0020 | BW-W0017 | boundary-invariants | partial | subset only |
| O-00-0021 | BW-W0018 | boundary-invariants | partial | subset only |
| O-00-0022 | BW-W0019 | boundary-invariants | partial | subset only |
| O-00-0023 | BW-W0020 | boundary-invariants | partial | subset only |
| O-00-0024 | BW-W0021 | boundary-invariants | out | not modeled |
| O-00-0343 | BW-W0339 | boundary-invariants | out | not modeled |
| O-00-0344 | BW-W0340 | boundary-invariants | out | not modeled |
| O-00-0345 | BW-W0341 | boundary-invariants | out | not modeled |
| O-00-0346 | BW-W0342 | boundary-invariants | out | not modeled |
| O-00-0347 | BW-W0343 | boundary-invariants | out | not modeled |
| O-00-0348 | BW-W0344 | boundary-invariants | out | not modeled |
| O-00-0349 | BW-W0345 | boundary-invariants | out | not modeled |
| O-00-0498 | BW-W0479 | failure-convergence | out | not modeled |
| O-00-0499 | BW-W0480 | failure-convergence | out | not modeled |
| O-00-0500 | BW-W0481 | failure-convergence | out | not modeled |
| O-00-0501 | BW-W0482 | failure-convergence | out | not modeled |
| O-00-0502 | BW-W0483 | failure-convergence | out | not modeled |
| O-00-0503 | BW-W0484 | failure-convergence | out | not modeled |
| O-00-0504 | BW-W0485 | failure-convergence | out | not modeled |
| O-00-0505 | BW-W0486 | failure-convergence | out | not modeled |
| O-00-0506 | BW-W0487 | failure-convergence | out | not modeled |
| O-00-0507 | BW-W0488 | failure-convergence | out | not modeled |
| O-00-0508 | BW-W0489 | failure-convergence | out | not modeled |
| O-00-0509 | BW-W0490 | failure-convergence | out | not modeled |
| O-00-0510 | BW-W0491 | failure-convergence | out | not modeled |
| O-00-0511 | BW-W0492 | failure-convergence | out | not modeled |
| O-00-0512 | BW-W0493 | failure-convergence | out | not modeled |
| O-00-0513 | BW-W0494 | failure-convergence | out | not modeled |
| O-00-0514 | BW-W0495 | failure-convergence | out | not modeled |
| O-00-0515 | BW-W0496 | failure-convergence | out | not modeled |
| O-00-0516 | BW-W0497 | failure-convergence | out | not modeled |
| O-00-0517 | BW-W0498 | failure-convergence | out | not modeled |
| O-00-0518 | BW-W0499 | failure-convergence | out | not modeled |
| O-00-0519 | BW-W0500 | failure-convergence | out | not modeled |
| O-00-0520 | BW-W0501 | failure-convergence | out | not modeled |
| O-00-0521 | BW-W0502 | failure-convergence | out | not modeled |
| O-00-0522 | BW-W0503 | failure-convergence | out | not modeled |
| O-00-0523 | BW-W0504 | failure-convergence | out | not modeled |
| O-00-0524 | BW-W0505 | failure-convergence | out | not modeled |
| O-00-0525 | BW-W0506 | failure-convergence | out | not modeled |
| O-00-0526 | BW-W0507 | failure-convergence | out | not modeled |
| O-00-0527 | BW-W0508 | failure-convergence | out | not modeled |
| O-00-0528 | BW-W0509 | failure-convergence | out | not modeled |
| O-00-0529 | BW-W0510 | failure-convergence | out | not modeled |
| O-00-0530 | BW-W0511 | failure-convergence | out | not modeled |
| O-00-0531 | BW-W0512 | failure-convergence | out | not modeled |
| O-00-0532 | BW-W0513 | failure-convergence | out | not modeled |
| O-00-0533 | BW-W0514 | failure-convergence | out | not modeled |
| O-00-0922 | BW-W0774 | boundary-invariants | out | not modeled |
| O-00-0923 | BW-W0775 | boundary-invariants | out | not modeled |
| O-00-0924 | BW-W0776 | boundary-invariants | out | not modeled |
| O-00-0925 | BW-W0777 | boundary-invariants | out | not modeled |
| O-00-0926 | BW-W0778 | boundary-invariants | out | not modeled |
| O-00-0927 | BW-W0779 | boundary-invariants | out | not modeled |
| O-00-0928 | BW-W0780 | boundary-invariants | out | not modeled |
| O-00-0929 | BW-W0781 | boundary-invariants | out | not modeled |
| O-00-0930 | BW-W0782 | boundary-invariants | out | not modeled |
| O-00-0931 | BW-W0783 | boundary-invariants | out | not modeled |
| O-00-0932 | BW-W0784 | boundary-invariants | out | not modeled |
| O-00-0933 | BW-W0785 | boundary-invariants | out | not modeled |
| O-00-0934 | BW-W0786 | boundary-invariants | out | not modeled |
| O-00-0935 | BW-W0787 | boundary-invariants | out | not modeled |
| O-00-0936 | BW-W0788 | boundary-invariants | out | not modeled |
| O-00-0937 | BW-W0789 | boundary-invariants | out | not modeled |
| O-00-0938 | BW-W0790 | boundary-invariants | out | not modeled |
| O-00-0939 | BW-W0791 | boundary-invariants | out | not modeled |
| O-00-0940 | BW-W0792 | boundary-invariants | out | not modeled |
| O-00-1048 | BW-W0855 | failure-convergence | out | not modeled |
| O-00-1049 | BW-W0856 | failure-convergence | out | not modeled |
| O-00-1050 | BW-W0857 | failure-convergence | out | not modeled |
| O-00-1051 | BW-W0858 | failure-convergence | out | not modeled |
| O-00-1052 | BW-W0859 | failure-convergence | out | not modeled |
| O-00-1053 | BW-W0860 | failure-convergence | out | not modeled |
| O-00-1054 | BW-W0861 | failure-convergence | out | not modeled |
| O-00-1055 | BW-W0862 | failure-convergence | out | not modeled |
| O-00-1056 | BW-W0863 | failure-convergence | out | not modeled |
| O-00-1057 | BW-W0864 | failure-convergence | out | not modeled |
| O-00-1058 | BW-W0865 | failure-convergence | out | not modeled |
| O-00-1059 | BW-W0866 | failure-convergence | out | not modeled |
| O-00-1060 | BW-W0867 | failure-convergence | out | not modeled |
| O-00-1061 | BW-W0868 | failure-convergence | out | not modeled |
| O-00-1062 | BW-W0869 | failure-convergence | out | not modeled |

## What the model checks (all shallow/partial)

- single_writer：非空且唯一 writer。
- copy_is_not_writer：副本不得成为 writer。
- layers_separate：观察层不得写 current。
- concepts_independent：六概念齐全。
- private_identity_not_control：私有身份不得决定控制。
- fail_closed_inputs：六类异常输入任一拒绝。
- no_technology_selection：BP00 不选技术、不产生 Gate。

未编码：failure-convergence 的 Outbox/local commit/retry/reconciliation 具体模式、cross-context
一致性模式、subject package 七步验证、GateSubject ref/mapping、VCS-neutral provenance、BP00 责任/
禁止范围逐角色映射。

## Tests

test_bp00_boundary.py 6 个 case：writer、layers、concepts、private、fail closed、no tech。
运行 python3 spec/contract/reference_models/bp00_boundary_v1/test_bp00_boundary.py → PASS 6 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；writer/concepts 是 fixture premise。
- 876 行 bp00 C3 全 open；98 父（0 encoded/20 partial）有本片子覆盖、78 父 out；本片未动 8,502 父；
  其中 6,644 父（586 bp00 + 6,058 其他域）尚无矩阵入口。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
