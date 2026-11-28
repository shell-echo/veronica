# r36 bp04 observability/reservation limited C3 reference model

本页记录 CT417 对 bp04 **versioned observability policy / own stream / governed export 53 + request
parameters / admission / reservation lifecycle / protected release 49 = 102 父**的 limited C3
reference model：own stream、cross-tenant export 需 governed；reservation 需 request params +
admission，released 需既有 reservation；protected release 需 current 未消费。不覆盖任何父专属要求
（仅通用 fixture），也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或
成熟度。权威：ADR-BP04-008-R1（observability 53）+ ADR-BP04-006-R1（reservation 49）+ member08；
O-04-0751/0756 仅 member08；BP03R2 redaction/retention/no-export。

## Coverage（102 父逐项）

0 encoded / 0 partial / 102 out-of-scope。判据：encoded = 专用谓词；partial = 部分检查；out = 无父
专属路径。ObservabilityReservation 为无父绑定 fixture，故全部 out。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-04-0510 | R4W-0510 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0511 | R4W-0511 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0512 | R4W-0512 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0513 | R4W-0513 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0514 | R4W-0514 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0515 | R4W-0515 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0516 | R4W-0516 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0517 | R4W-0517 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0518 | R4W-0518 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0519 | R4W-0519 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0520 | R4W-0520 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0521 | R4W-0521 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0522 | R4W-0522 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0523 | R4W-0523 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0524 | R4W-0524 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0525 | R4W-0525 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0526 | R4W-0526 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0527 | R4W-0527 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0528 | R4W-0528 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0529 | R4W-0529 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0530 | R4W-0530 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0531 | R4W-0531 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0532 | R4W-0532 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0533 | R4W-0533 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0534 | R4W-0534 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0535 | R4W-0535 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0536 | R4W-0536 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0537 | R4W-0537 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0538 | R4W-0538 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0539 | R4W-0539 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0540 | R4W-0540 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0541 | R4W-0541 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0542 | R4W-0542 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0543 | R4W-0543 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0544 | R4W-0544 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0545 | R4W-0545 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0546 | R4W-0546 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0547 | R4W-0547 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0548 | R4W-0548 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0549 | R4W-0549 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0550 | R4W-0550 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0616 | R4W-0616 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0617 | R4W-0617 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0618 | R4W-0618 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0619 | R4W-0619 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0620 | R4W-0620 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0621 | R4W-0621 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0622 | R4W-0622 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0623 | R4W-0623 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0624 | R4W-0624 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0625 | R4W-0625 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0626 | R4W-0626 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0627 | R4W-0627 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0628 | R4W-0628 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0629 | R4W-0629 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0630 | R4W-0630 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0631 | R4W-0631 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0632 | R4W-0632 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0633 | R4W-0633 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0634 | R4W-0634 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0635 | R4W-0635 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0636 | R4W-0636 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0637 | R4W-0637 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0638 | R4W-0638 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0639 | R4W-0639 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0640 | R4W-0640 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0641 | R4W-0641 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0642 | R4W-0642 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0643 | R4W-0643 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0644 | R4W-0644 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0645 | R4W-0645 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0646 | R4W-0646 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0647 | R4W-0647 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0648 | R4W-0648 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0649 | R4W-0649 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0650 | R4W-0650 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0651 | R4W-0651 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0652 | R4W-0652 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0653 | R4W-0653 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0654 | R4W-0654 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0655 | R4W-0655 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0656 | R4W-0656 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0657 | R4W-0657 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0658 | R4W-0658 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0659 | R4W-0659 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0660 | R4W-0660 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0661 | R4W-0661 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0662 | R4W-0662 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0742 | R4W-0742 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0743 | R4W-0743 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0751 | R4W-0751 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0756 | R4W-0756 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0785 | R4W-0785 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0786 | R4W-0786 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0787 | R4W-0787 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0788 | R4W-0788 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0789 | R4W-0789 | request parameters / admission / reservation lifecycle / protected release | out | generic-fixture-only |
| O-04-0795 | R4W-0795 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0796 | R4W-0796 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0797 | R4W-0797 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0798 | R4W-0798 | versioned observability policy / own stream / governed export | out | generic-fixture-only |
| O-04-0799 | R4W-0799 | versioned observability policy / own stream / governed export | out | generic-fixture-only |

## What the model checks (all shallow/generic)

- stream_policy：own stream；export decision + redaction + retention current。
- reservation：admission 三值（仅 allowed）；state attach/renew/release/expire/revoke。
- protected_release：admission 必须 allowed、current、measured use 不得擦除。

未编码：observability policy 版本/字段、export 的完整 BP03R2 决策、reservation 的 capacity/fairness/
CAS/幂等/冲突、budget non-substitution、protected release 的真实 fencing。

## Tests

test_bp04_observability.py 4 个 case：policy、lifecycle、admission、release。
运行 python3 spec/contract/reference_models/bp04_observability_v1/test_bp04_observability.py → PASS 4 /
FAILED 0；需默认解释器（非 -O，脚本已硬拦）。本机 Docker 不可用（docker: command not found），按
用户规则使用本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；fields 是 fixture premise。
- 8,600 父 C3 全域 all open；102 父全部 out（仅通用 fixture）；本片未关闭任何父；其中 4,576 父尚无
  matrix 入口（bp04 余 129；含 312 bp01 原父）。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
