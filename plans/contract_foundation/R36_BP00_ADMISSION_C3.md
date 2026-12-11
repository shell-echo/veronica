# r36 bp00 admission-matrix limited C3 reference model

本页记录 CT394 对 bp00 admission-matrix 145 父的 limited C3 reference model：四互斥类别
Kernel Core/Platform Governance/Post-freeze/Adapter-private-or-removed 的精确边界；跨类移动必须新 BP00 ADR；
每个概念精确准入分类与消费者集合；组合值不合并 writer；exact schemas/migration fixtures 属
BP03/Contract，本页不冻结。不覆盖 145 父全部要求，也不声明真实 source/current、读取、持久事务、
fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（145 父逐项）

0 encoded / 145 partial / 0 out-of-scope。判据：encoded = 专用谓词；partial = 仅通用前置/部分检查；
out = 无代码路径；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-00-0558 | BW-W0539 | admission-matrix | partial | generic precondition only |
| O-00-0559 | BW-W0540 | admission-matrix | partial | generic precondition only |
| O-00-0560 | BW-W0541 | admission-matrix | partial | generic precondition only |
| O-00-0561 | BW-W0542 | admission-matrix | partial | generic precondition only |
| O-00-0562 | BW-W0543 | admission-matrix | partial | generic precondition only |
| O-00-0563 | BW-W0544 | admission-matrix | partial | generic precondition only |
| O-00-0564 | BW-W0545 | admission-matrix | partial | generic precondition only |
| O-00-0565 | BW-W0546 | admission-matrix | partial | generic precondition only |
| O-00-0566 | BW-W0547 | admission-matrix | partial | generic precondition only |
| O-00-0567 | BW-W0548 | admission-matrix | partial | generic precondition only |
| O-00-0568 | BW-W0549 | admission-matrix | partial | generic precondition only |
| O-00-0569 | BW-W0550 | admission-matrix | partial | generic precondition only |
| O-00-0570 | BW-W0551 | admission-matrix | partial | generic precondition only |
| O-00-0571 | BW-W0552 | admission-matrix | partial | generic precondition only |
| O-00-0572 | BW-W0553 | admission-matrix | partial | generic precondition only |
| O-00-0573 | BW-W0554 | admission-matrix | partial | generic precondition only |
| O-00-0574 | BW-W0555 | admission-matrix | partial | generic precondition only |
| O-00-0575 | BW-W0556 | admission-matrix | partial | generic precondition only |
| O-00-0576 | BW-W0557 | admission-matrix | partial | generic precondition only |
| O-00-0577 | BW-W0558 | admission-matrix | partial | generic precondition only |
| O-00-0578 | BW-W0559 | admission-matrix | partial | generic precondition only |
| O-00-0579 | BW-W0560 | admission-matrix | partial | generic precondition only |
| O-00-0580 | BW-W0561 | admission-matrix | partial | generic precondition only |
| O-00-0581 | BW-W0562 | admission-matrix | partial | generic precondition only |
| O-00-0582 | BW-W0563 | admission-matrix | partial | generic precondition only |
| O-00-0583 | BW-W0564 | admission-matrix | partial | generic precondition only |
| O-00-0584 | BW-W0565 | admission-matrix | partial | generic precondition only |
| O-00-0585 | BW-W0566 | admission-matrix | partial | generic precondition only |
| O-00-0586 | BW-W0567 | admission-matrix | partial | generic precondition only |
| O-00-0587 | BW-W0568 | admission-matrix | partial | generic precondition only |
| O-00-0588 | BW-W0569 | admission-matrix | partial | generic precondition only |
| O-00-0589 | BW-W0570 | admission-matrix | partial | generic precondition only |
| O-00-0590 | BW-W0571 | admission-matrix | partial | generic precondition only |
| O-00-0591 | BW-W0572 | admission-matrix | partial | generic precondition only |
| O-00-0592 | BW-W0573 | admission-matrix | partial | generic precondition only |
| O-00-0593 | BW-W0574 | admission-matrix | partial | generic precondition only |
| O-00-0594 | BW-W0575 | admission-matrix | partial | generic precondition only |
| O-00-0595 | BW-W0576 | admission-matrix | partial | generic precondition only |
| O-00-0596 | BW-W0577 | admission-matrix | partial | generic precondition only |
| O-00-0597 | BW-W0578 | admission-matrix | partial | generic precondition only |
| O-00-0598 | BW-W0579 | admission-matrix | partial | generic precondition only |
| O-00-0599 | BW-W0580 | admission-matrix | partial | generic precondition only |
| O-00-0600 | BW-W0581 | admission-matrix | partial | generic precondition only |
| O-00-0601 | BW-W0582 | admission-matrix | partial | generic precondition only |
| O-00-0602 | BW-W0583 | admission-matrix | partial | generic precondition only |
| O-00-0603 | BW-W0584 | admission-matrix | partial | generic precondition only |
| O-00-0604 | BW-W0585 | admission-matrix | partial | generic precondition only |
| O-00-0605 | BW-W0586 | admission-matrix | partial | generic precondition only |
| O-00-0606 | BW-W0587 | admission-matrix | partial | generic precondition only |
| O-00-0607 | BW-W0588 | admission-matrix | partial | generic precondition only |
| O-00-0608 | BW-W0589 | admission-matrix | partial | generic precondition only |
| O-00-0609 | BW-W0590 | admission-matrix | partial | generic precondition only |
| O-00-0610 | BW-W0591 | admission-matrix | partial | generic precondition only |
| O-00-0611 | BW-W0592 | admission-matrix | partial | generic precondition only |
| O-00-0612 | BW-W0593 | admission-matrix | partial | generic precondition only |
| O-00-0613 | BW-W0594 | admission-matrix | partial | generic precondition only |
| O-00-0614 | BW-W0595 | admission-matrix | partial | generic precondition only |
| O-00-0615 | BW-W0596 | admission-matrix | partial | generic precondition only |
| O-00-0616 | BW-W0597 | admission-matrix | partial | generic precondition only |
| O-00-0617 | BW-W0598 | admission-matrix | partial | generic precondition only |
| O-00-0618 | BW-W0599 | admission-matrix | partial | generic precondition only |
| O-00-0619 | BW-W0600 | admission-matrix | partial | generic precondition only |
| O-00-0620 | BW-W0601 | admission-matrix | partial | generic precondition only |
| O-00-0621 | BW-W0602 | admission-matrix | partial | generic precondition only |
| O-00-0622 | BW-W0603 | admission-matrix | partial | generic precondition only |
| O-00-0623 | BW-W0604 | admission-matrix | partial | generic precondition only |
| O-00-0624 | BW-W0605 | admission-matrix | partial | generic precondition only |
| O-00-0625 | BW-W0606 | admission-matrix | partial | generic precondition only |
| O-00-0626 | BW-W0607 | admission-matrix | partial | generic precondition only |
| O-00-0627 | BW-W0608 | admission-matrix | partial | generic precondition only |
| O-00-0628 | BW-W0609 | admission-matrix | partial | generic precondition only |
| O-00-0629 | BW-W0610 | admission-matrix | partial | generic precondition only |
| O-00-0630 | BW-W0611 | admission-matrix | partial | generic precondition only |
| O-00-0631 | BW-W0612 | admission-matrix | partial | generic precondition only |
| O-00-0632 | BW-W0613 | admission-matrix | partial | generic precondition only |
| O-00-0633 | BW-W0614 | admission-matrix | partial | generic precondition only |
| O-00-0634 | BW-W0615 | admission-matrix | partial | generic precondition only |
| O-00-0635 | BW-W0616 | admission-matrix | partial | generic precondition only |
| O-00-0636 | BW-W0617 | admission-matrix | partial | generic precondition only |
| O-00-0637 | BW-W0618 | admission-matrix | partial | generic precondition only |
| O-00-0638 | BW-W0619 | admission-matrix | partial | generic precondition only |
| O-00-0639 | BW-W0620 | admission-matrix | partial | generic precondition only |
| O-00-0640 | BW-W0621 | admission-matrix | partial | generic precondition only |
| O-00-0641 | BW-W0622 | admission-matrix | partial | generic precondition only |
| O-00-0642 | BW-W0623 | admission-matrix | partial | generic precondition only |
| O-00-0643 | BW-W0624 | admission-matrix | partial | generic precondition only |
| O-00-0644 | BW-W0625 | admission-matrix | partial | generic precondition only |
| O-00-0645 | BW-W0626 | admission-matrix | partial | generic precondition only |
| O-00-0646 | BW-W0627 | admission-matrix | partial | generic precondition only |
| O-00-0647 | BW-W0628 | admission-matrix | partial | generic precondition only |
| O-00-0648 | BW-W0629 | admission-matrix | partial | generic precondition only |
| O-00-0649 | BW-W0630 | admission-matrix | partial | generic precondition only |
| O-00-0650 | BW-W0631 | admission-matrix | partial | generic precondition only |
| O-00-0651 | BW-W0632 | admission-matrix | partial | generic precondition only |
| O-00-0652 | BW-W0633 | admission-matrix | partial | generic precondition only |
| O-00-0653 | BW-W0634 | admission-matrix | partial | generic precondition only |
| O-00-0654 | BW-W0635 | admission-matrix | partial | generic precondition only |
| O-00-0655 | BW-W0636 | admission-matrix | partial | generic precondition only |
| O-00-0656 | BW-W0637 | admission-matrix | partial | generic precondition only |
| O-00-0657 | BW-W0638 | admission-matrix | partial | generic precondition only |
| O-00-0658 | BW-W0639 | admission-matrix | partial | generic precondition only |
| O-00-0659 | BW-W0640 | admission-matrix | partial | generic precondition only |
| O-00-0660 | BW-W0641 | admission-matrix | partial | generic precondition only |
| O-00-0661 | BW-W0642 | admission-matrix | partial | generic precondition only |
| O-00-0662 | BW-W0643 | admission-matrix | partial | generic precondition only |
| O-00-0663 | BW-W0644 | admission-matrix | partial | generic precondition only |
| O-00-0664 | BW-W0645 | admission-matrix | partial | generic precondition only |
| O-00-0665 | BW-W0646 | admission-matrix | partial | generic precondition only |
| O-00-0666 | BW-W0647 | admission-matrix | partial | generic precondition only |
| O-00-0667 | BW-W0648 | admission-matrix | partial | generic precondition only |
| O-00-0668 | BW-W0649 | admission-matrix | partial | generic precondition only |
| O-00-0669 | BW-W0650 | admission-matrix | partial | generic precondition only |
| O-00-0670 | BW-W0651 | admission-matrix | partial | generic precondition only |
| O-00-0671 | BW-W0652 | admission-matrix | partial | generic precondition only |
| O-00-0672 | BW-W0653 | admission-matrix | partial | generic precondition only |
| O-00-0673 | BW-W0654 | admission-matrix | partial | generic precondition only |
| O-00-0674 | BW-W0655 | admission-matrix | partial | generic precondition only |
| O-00-0675 | BW-W0656 | admission-matrix | partial | generic precondition only |
| O-00-0676 | BW-W0657 | admission-matrix | partial | generic precondition only |
| O-00-0677 | BW-W0658 | admission-matrix | partial | generic precondition only |
| O-00-0678 | BW-W0659 | admission-matrix | partial | generic precondition only |
| O-00-0679 | BW-W0660 | admission-matrix | partial | generic precondition only |
| O-00-0680 | BW-W0661 | admission-matrix | partial | generic precondition only |
| O-00-0681 | BW-W0662 | admission-matrix | partial | generic precondition only |
| O-00-0682 | BW-W0663 | admission-matrix | partial | generic precondition only |
| O-00-0683 | BW-W0664 | admission-matrix | partial | generic precondition only |
| O-00-0684 | BW-W0665 | admission-matrix | partial | generic precondition only |
| O-00-0685 | BW-W0666 | admission-matrix | partial | generic precondition only |
| O-00-0686 | BW-W0667 | admission-matrix | partial | generic precondition only |
| O-00-0687 | BW-W0668 | admission-matrix | partial | generic precondition only |
| O-00-0688 | BW-W0669 | admission-matrix | partial | generic precondition only |
| O-00-0689 | BW-W0670 | admission-matrix | partial | generic precondition only |
| O-00-0690 | BW-W0671 | admission-matrix | partial | generic precondition only |
| O-00-0691 | BW-W0672 | admission-matrix | partial | generic precondition only |
| O-00-0692 | BW-W0673 | admission-matrix | partial | generic precondition only |
| O-00-0693 | BW-W0674 | admission-matrix | partial | generic precondition only |
| O-00-0694 | BW-W0675 | admission-matrix | partial | generic precondition only |
| O-00-0695 | BW-W0676 | admission-matrix | partial | generic precondition only |
| O-00-0696 | BW-W0677 | admission-matrix | partial | generic precondition only |
| O-00-0697 | BW-W0678 | admission-matrix | partial | generic precondition only |
| O-00-0698 | BW-W0679 | admission-matrix | partial | generic precondition only |
| O-00-0699 | BW-W0680 | admission-matrix | partial | generic precondition only |
| O-00-0700 | BW-W0681 | admission-matrix | partial | generic precondition only |
| O-00-0701 | BW-W0682 | admission-matrix | partial | generic precondition only |
| O-00-0702 | BW-W0683 | admission-matrix | partial | generic precondition only |

## What the model checks (all shallow/partial)

- classify：概念非空、类别四选一、同 concept 第二次换类拒绝。
- move_requires_adr：跨类移动需 BP00-owned ADR（identity + owner）。
- consumers：允许 none（空集）。
- writers_not_merged：多 authority 组合值不得由单一 merged writer 代表。
- evidence_only：不冻结 schema。

未编码：四类的逐条边界语义、每个概念的准入分类明细、跨四类移动的 ADR 绑定、降级/移除结果与开放
证据、组合值的 writer 责任映射、schema/migration fixture 的具体定义。

## Tests

test_bp00_admission.py 4 个 case：四类、跨类 ADR、消费者/writer、schema。
运行 python3 spec/contract/reference_models/bp00_admission_v1/test_bp00_admission.py → PASS 4 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；concept/class 是 fixture premise。
- 876 行 bp00 C3 全 open；145 父（0 encoded/145 partial）有本片子覆盖、0 父 out；本片未动 8,455 父；
  其中 6,499 父（441 bp00 + 6,058 其他域）尚无矩阵入口。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
