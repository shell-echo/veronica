# r36 bp05 gate-catalog limited C3 reference model

本页记录 CT421 对 bp05 **gate-catalog 128 父**的 limited C3 reference model：gate 定义 identity/version/
scope；GateResult passed/failed/unresolved（passed 需 evidence）；subject branch 为九分支封闭集合；
不能自报 pass。权威：member11:101-130/180-217/318-345 + member12 + ADR-BP05-002-R1。不覆盖任何父专属要求（仅通用
fixture），也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。
权威：member11（gate catalog/result/subject branch）+ member12 + ADR-BP05-002-R1；member10 仅背景。

## Coverage（128 父逐项）

0 encoded / 0 partial / 128 out-of-scope。判据：encoded = 专用谓词；partial = 部分检查；out = 无父
专属路径。GateCatalog 为无父绑定 fixture，故全部 out。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-05-0578 | B5-W0531 | gate-catalog | out | generic-fixture-only |
| O-05-0579 | B5-W0532 | gate-catalog | out | generic-fixture-only |
| O-05-0580 | B5-W0533 | gate-catalog | out | generic-fixture-only |
| O-05-0581 | B5-W0534 | gate-catalog | out | generic-fixture-only |
| O-05-0582 | B5-W0535 | gate-catalog | out | generic-fixture-only |
| O-05-0583 | B5-W0536 | gate-catalog | out | generic-fixture-only |
| O-05-0584 | B5-W0537 | gate-catalog | out | generic-fixture-only |
| O-05-0585 | B5-W0538 | gate-catalog | out | generic-fixture-only |
| O-05-0586 | B5-W0539 | gate-catalog | out | generic-fixture-only |
| O-05-0587 | B5-W0540 | gate-catalog | out | generic-fixture-only |
| O-05-0588 | B5-W0541 | gate-catalog | out | generic-fixture-only |
| O-05-0589 | B5-W0542 | gate-catalog | out | generic-fixture-only |
| O-05-0590 | B5-W0543 | gate-catalog | out | generic-fixture-only |
| O-05-0591 | B5-W0544 | gate-catalog | out | generic-fixture-only |
| O-05-0592 | B5-W0545 | gate-catalog | out | generic-fixture-only |
| O-05-0593 | B5-W0546 | gate-catalog | out | generic-fixture-only |
| O-05-0594 | B5-W0547 | gate-catalog | out | generic-fixture-only |
| O-05-0595 | B5-W0548 | gate-catalog | out | generic-fixture-only |
| O-05-0596 | B5-W0549 | gate-catalog | out | generic-fixture-only |
| O-05-0597 | B5-W0550 | gate-catalog | out | generic-fixture-only |
| O-05-0598 | B5-W0551 | gate-catalog | out | generic-fixture-only |
| O-05-0599 | B5-W0552 | gate-catalog | out | generic-fixture-only |
| O-05-0600 | B5-W0553 | gate-catalog | out | generic-fixture-only |
| O-05-0601 | B5-W0554 | gate-catalog | out | generic-fixture-only |
| O-05-0602 | B5-W0555 | gate-catalog | out | generic-fixture-only |
| O-05-0603 | B5-W0556 | gate-catalog | out | generic-fixture-only |
| O-05-0604 | B5-W0557 | gate-catalog | out | generic-fixture-only |
| O-05-0605 | B5-W0558 | gate-catalog | out | generic-fixture-only |
| O-05-0606 | B5-W0559 | gate-catalog | out | generic-fixture-only |
| O-05-0607 | B5-W0560 | gate-catalog | out | generic-fixture-only |
| O-05-0608 | B5-W0561 | gate-catalog | out | generic-fixture-only |
| O-05-0609 | B5-W0562 | gate-catalog | out | generic-fixture-only |
| O-05-0610 | B5-W0563 | gate-catalog | out | generic-fixture-only |
| O-05-0611 | B5-W0564 | gate-catalog | out | generic-fixture-only |
| O-05-0612 | B5-W0565 | gate-catalog | out | generic-fixture-only |
| O-05-0613 | B5-W0566 | gate-catalog | out | generic-fixture-only |
| O-05-0614 | B5-W0567 | gate-catalog | out | generic-fixture-only |
| O-05-0615 | B5-W0568 | gate-catalog | out | generic-fixture-only |
| O-05-0616 | B5-W0569 | gate-catalog | out | generic-fixture-only |
| O-05-0617 | B5-W0570 | gate-catalog | out | generic-fixture-only |
| O-05-0618 | B5-W0571 | gate-catalog | out | generic-fixture-only |
| O-05-0619 | B5-W0572 | gate-catalog | out | generic-fixture-only |
| O-05-0620 | B5-W0573 | gate-catalog | out | generic-fixture-only |
| O-05-0621 | B5-W0574 | gate-catalog | out | generic-fixture-only |
| O-05-0622 | B5-W0575 | gate-catalog | out | generic-fixture-only |
| O-05-0623 | B5-W0576 | gate-catalog | out | generic-fixture-only |
| O-05-0624 | B5-W0577 | gate-catalog | out | generic-fixture-only |
| O-05-0625 | B5-W0578 | gate-catalog | out | generic-fixture-only |
| O-05-0626 | B5-W0579 | gate-catalog | out | generic-fixture-only |
| O-05-0627 | B5-W0580 | gate-catalog | out | generic-fixture-only |
| O-05-0628 | B5-W0581 | gate-catalog | out | generic-fixture-only |
| O-05-0629 | B5-W0582 | gate-catalog | out | generic-fixture-only |
| O-05-0630 | B5-W0583 | gate-catalog | out | generic-fixture-only |
| O-05-0631 | B5-W0584 | gate-catalog | out | generic-fixture-only |
| O-05-0632 | B5-W0585 | gate-catalog | out | generic-fixture-only |
| O-05-0633 | B5-W0586 | gate-catalog | out | generic-fixture-only |
| O-05-0634 | B5-W0587 | gate-catalog | out | generic-fixture-only |
| O-05-0635 | B5-W0588 | gate-catalog | out | generic-fixture-only |
| O-05-0636 | B5-W0589 | gate-catalog | out | generic-fixture-only |
| O-05-0637 | B5-W0590 | gate-catalog | out | generic-fixture-only |
| O-05-0638 | B5-W0591 | gate-catalog | out | generic-fixture-only |
| O-05-0639 | B5-W0592 | gate-catalog | out | generic-fixture-only |
| O-05-0640 | B5-W0593 | gate-catalog | out | generic-fixture-only |
| O-05-0641 | B5-W0594 | gate-catalog | out | generic-fixture-only |
| O-05-0642 | B5-W0595 | gate-catalog | out | generic-fixture-only |
| O-05-0643 | B5-W0596 | gate-catalog | out | generic-fixture-only |
| O-05-0644 | B5-W0597 | gate-catalog | out | generic-fixture-only |
| O-05-0645 | B5-W0598 | gate-catalog | out | generic-fixture-only |
| O-05-0646 | B5-W0599 | gate-catalog | out | generic-fixture-only |
| O-05-0647 | B5-W0600 | gate-catalog | out | generic-fixture-only |
| O-05-0648 | B5-W0601 | gate-catalog | out | generic-fixture-only |
| O-05-0649 | B5-W0602 | gate-catalog | out | generic-fixture-only |
| O-05-0650 | B5-W0603 | gate-catalog | out | generic-fixture-only |
| O-05-0651 | B5-W0604 | gate-catalog | out | generic-fixture-only |
| O-05-0652 | B5-W0605 | gate-catalog | out | generic-fixture-only |
| O-05-0653 | B5-W0606 | gate-catalog | out | generic-fixture-only |
| O-05-0654 | B5-W0607 | gate-catalog | out | generic-fixture-only |
| O-05-0655 | B5-W0608 | gate-catalog | out | generic-fixture-only |
| O-05-0656 | B5-W0609 | gate-catalog | out | generic-fixture-only |
| O-05-0657 | B5-W0610 | gate-catalog | out | generic-fixture-only |
| O-05-0658 | B5-W0611 | gate-catalog | out | generic-fixture-only |
| O-05-0659 | B5-W0612 | gate-catalog | out | generic-fixture-only |
| O-05-0660 | B5-W0613 | gate-catalog | out | generic-fixture-only |
| O-05-0661 | B5-W0614 | gate-catalog | out | generic-fixture-only |
| O-05-0662 | B5-W0615 | gate-catalog | out | generic-fixture-only |
| O-05-0663 | B5-W0616 | gate-catalog | out | generic-fixture-only |
| O-05-0664 | B5-W0617 | gate-catalog | out | generic-fixture-only |
| O-05-0665 | B5-W0618 | gate-catalog | out | generic-fixture-only |
| O-05-0666 | B5-W0619 | gate-catalog | out | generic-fixture-only |
| O-05-0667 | B5-W0620 | gate-catalog | out | generic-fixture-only |
| O-05-0668 | B5-W0621 | gate-catalog | out | generic-fixture-only |
| O-05-0669 | B5-W0622 | gate-catalog | out | generic-fixture-only |
| O-05-0670 | B5-W0623 | gate-catalog | out | generic-fixture-only |
| O-05-0671 | B5-W0624 | gate-catalog | out | generic-fixture-only |
| O-05-0672 | B5-W0625 | gate-catalog | out | generic-fixture-only |
| O-05-0673 | B5-W0626 | gate-catalog | out | generic-fixture-only |
| O-05-0674 | B5-W0627 | gate-catalog | out | generic-fixture-only |
| O-05-0675 | B5-W0628 | gate-catalog | out | generic-fixture-only |
| O-05-0676 | B5-W0629 | gate-catalog | out | generic-fixture-only |
| O-05-0677 | B5-W0630 | gate-catalog | out | generic-fixture-only |
| O-05-0678 | B5-W0631 | gate-catalog | out | generic-fixture-only |
| O-05-0679 | B5-W0632 | gate-catalog | out | generic-fixture-only |
| O-05-0680 | B5-W0633 | gate-catalog | out | generic-fixture-only |
| O-05-0681 | B5-W0634 | gate-catalog | out | generic-fixture-only |
| O-05-0682 | B5-W0635 | gate-catalog | out | generic-fixture-only |
| O-05-0683 | B5-W0636 | gate-catalog | out | generic-fixture-only |
| O-05-0684 | B5-W0637 | gate-catalog | out | generic-fixture-only |
| O-05-0685 | B5-W0638 | gate-catalog | out | generic-fixture-only |
| O-05-0686 | B5-W0639 | gate-catalog | out | generic-fixture-only |
| O-05-0687 | B5-W0640 | gate-catalog | out | generic-fixture-only |
| O-05-0688 | B5-W0641 | gate-catalog | out | generic-fixture-only |
| O-05-0689 | B5-W0642 | gate-catalog | out | generic-fixture-only |
| O-05-0690 | B5-W0643 | gate-catalog | out | generic-fixture-only |
| O-05-0691 | B5-W0644 | gate-catalog | out | generic-fixture-only |
| O-05-0692 | B5-W0645 | gate-catalog | out | generic-fixture-only |
| O-05-0693 | B5-W0646 | gate-catalog | out | generic-fixture-only |
| O-05-0694 | B5-W0647 | gate-catalog | out | generic-fixture-only |
| O-05-0695 | B5-W0648 | gate-catalog | out | generic-fixture-only |
| O-05-0696 | B5-W0649 | gate-catalog | out | generic-fixture-only |
| O-05-0697 | B5-W0650 | gate-catalog | out | generic-fixture-only |
| O-05-0698 | B5-W0651 | gate-catalog | out | generic-fixture-only |
| O-05-0699 | B5-W0652 | gate-catalog | out | generic-fixture-only |
| O-05-0700 | B5-W0653 | gate-catalog | out | generic-fixture-only |
| O-05-0701 | B5-W0654 | gate-catalog | out | generic-fixture-only |
| O-05-0702 | B5-W0655 | gate-catalog | out | generic-fixture-only |
| O-05-0703 | B5-W0656 | gate-catalog | out | generic-fixture-only |
| O-05-0704 | B5-W0657 | gate-catalog | out | generic-fixture-only |
| O-05-0705 | B5-W0658 | gate-catalog | out | generic-fixture-only |

## What the model checks (all shallow/generic)

- define：identity/version/scope 三字段（immutable）。
- result：passed/failed/unresolved；passed 需 evidence。
- no_self_claim：subject 自报拒绝、pass 需 evidence。
- subject_branch：九分支封闭集合。

未编码：13 个 Gate 的封闭集合、每 Gate 的 subject branch 绑定、前驱依赖与 acyclicity、definition 的
validity/revocation 规则、证据 schema；模型连 predecessor/catalog closure 均未触及，仅通用 fixture。

## Tests

test_bp05_gate.py 3 个 case：define、self-claim、branch。
运行 python3 spec/contract/reference_models/bp05_gate_v1/test_bp05_gate.py → PASS 3 / FAILED 0；
需默认解释器（非 -O，脚本已硬拦）。本机 Docker 不可用（docker: command not found），按用户规则
使用本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；gate/scope 是 fixture premise。
- 8,600 父 C3 全域 all open；bp05 remaining 805 父；扣除 CT420 applicability 141 与本片 128 后余 536；128 父
  全部 out（仅通用 fixture）；本片未关闭任何父；其余累计余量 4,178（去重 4,210；含 312 bp01 原父；
  按切片累计口径）。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
