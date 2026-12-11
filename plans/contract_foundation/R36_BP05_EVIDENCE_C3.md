# r36 bp05 evidence/fixtures limited C3 reference model

本页记录 CT424 对 bp05 **evidence 47 + fixtures 46 = 93 父**的 limited C3 reference model：evidence
issuer/subject/current + aggregate override 拒绝 + missing issuer→unresolved；fixtures normal/negative/
unknown 且非 execution result。不覆盖任何父专属要求（仅通用 fixture），也不
声明真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。权威：member10/
member11 + ADR-BP05-002-R1。

## Coverage（93 父逐项）

0 encoded / 1 partial / 92 out-of-scope。判据：encoded = 专用谓词；partial = 部分检查；out = 无父
专属路径。Evidence 为无父绑定 fixture，故全部 out。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-05-0303 | B5-W0256 | fixtures | out | generic-fixture-only |
| O-05-0304 | B5-W0257 | fixtures | out | generic-fixture-only |
| O-05-0305 | B5-W0258 | fixtures | out | generic-fixture-only |
| O-05-0306 | B5-W0259 | fixtures | out | generic-fixture-only |
| O-05-0307 | B5-W0260 | fixtures | out | generic-fixture-only |
| O-05-0308 | B5-W0261 | fixtures | out | generic-fixture-only |
| O-05-0309 | B5-W0262 | fixtures | out | generic-fixture-only |
| O-05-0310 | B5-W0263 | fixtures | out | generic-fixture-only |
| O-05-0311 | B5-W0264 | fixtures | out | generic-fixture-only |
| O-05-0312 | B5-W0265 | fixtures | out | generic-fixture-only |
| O-05-0313 | B5-W0266 | fixtures | out | generic-fixture-only |
| O-05-0533 | B5-W0486 | evidence | out | generic-fixture-only |
| O-05-0534 | B5-W0487 | evidence | out | generic-fixture-only |
| O-05-0535 | B5-W0488 | evidence | out | generic-fixture-only |
| O-05-0536 | B5-W0489 | evidence | out | generic-fixture-only |
| O-05-0537 | B5-W0490 | evidence | out | generic-fixture-only |
| O-05-0538 | B5-W0491 | evidence | out | generic-fixture-only |
| O-05-0539 | B5-W0492 | evidence | out | generic-fixture-only |
| O-05-0540 | B5-W0493 | evidence | out | generic-fixture-only |
| O-05-0541 | B5-W0494 | evidence | out | generic-fixture-only |
| O-05-0542 | B5-W0495 | evidence | out | generic-fixture-only |
| O-05-0543 | B5-W0496 | evidence | out | generic-fixture-only |
| O-05-0544 | B5-W0497 | evidence | out | generic-fixture-only |
| O-05-0545 | B5-W0498 | evidence | out | generic-fixture-only |
| O-05-0546 | B5-W0499 | evidence | out | generic-fixture-only |
| O-05-0547 | B5-W0500 | evidence | out | generic-fixture-only |
| O-05-0548 | B5-W0501 | evidence | out | generic-fixture-only |
| O-05-0549 | B5-W0502 | evidence | out | generic-fixture-only |
| O-05-0550 | B5-W0503 | evidence | out | generic-fixture-only |
| O-05-0551 | B5-W0504 | evidence | out | generic-fixture-only |
| O-05-0552 | B5-W0505 | evidence | out | generic-fixture-only |
| O-05-0553 | B5-W0506 | evidence | out | generic-fixture-only |
| O-05-0554 | B5-W0507 | evidence | out | generic-fixture-only |
| O-05-0555 | B5-W0508 | evidence | out | generic-fixture-only |
| O-05-0556 | B5-W0509 | evidence | out | generic-fixture-only |
| O-05-0557 | B5-W0510 | evidence | out | generic-fixture-only |
| O-05-0558 | B5-W0511 | evidence | out | generic-fixture-only |
| O-05-0559 | B5-W0512 | evidence | out | generic-fixture-only |
| O-05-0560 | B5-W0513 | evidence | out | generic-fixture-only |
| O-05-0561 | B5-W0514 | evidence | out | generic-fixture-only |
| O-05-0562 | B5-W0515 | evidence | out | generic-fixture-only |
| O-05-0563 | B5-W0516 | evidence | out | generic-fixture-only |
| O-05-0564 | B5-W0517 | evidence | out | generic-fixture-only |
| O-05-0565 | B5-W0518 | evidence | out | generic-fixture-only |
| O-05-0566 | B5-W0519 | evidence | out | generic-fixture-only |
| O-05-0567 | B5-W0520 | evidence | out | generic-fixture-only |
| O-05-0568 | B5-W0521 | evidence | partial | subset only |
| O-05-0569 | B5-W0522 | evidence | out | generic-fixture-only |
| O-05-0570 | B5-W0523 | evidence | out | generic-fixture-only |
| O-05-0571 | B5-W0524 | evidence | out | generic-fixture-only |
| O-05-0572 | B5-W0525 | evidence | out | generic-fixture-only |
| O-05-0573 | B5-W0526 | evidence | out | generic-fixture-only |
| O-05-0574 | B5-W0527 | evidence | out | generic-fixture-only |
| O-05-0575 | B5-W0528 | evidence | out | generic-fixture-only |
| O-05-0576 | B5-W0529 | evidence | out | generic-fixture-only |
| O-05-0577 | B5-W0530 | evidence | out | generic-fixture-only |
| O-05-0715 | B5-W0668 | fixtures | out | generic-fixture-only |
| O-05-0716 | B5-W0669 | fixtures | out | generic-fixture-only |
| O-05-0717 | B5-W0670 | fixtures | out | generic-fixture-only |
| O-05-0718 | B5-W0671 | fixtures | out | generic-fixture-only |
| O-05-0719 | B5-W0672 | fixtures | out | generic-fixture-only |
| O-05-0720 | B5-W0673 | fixtures | out | generic-fixture-only |
| O-05-0721 | B5-W0674 | fixtures | out | generic-fixture-only |
| O-05-0722 | B5-W0675 | fixtures | out | generic-fixture-only |
| O-05-0723 | B5-W0676 | fixtures | out | generic-fixture-only |
| O-05-0724 | B5-W0677 | fixtures | out | generic-fixture-only |
| O-05-0725 | B5-W0678 | fixtures | out | generic-fixture-only |
| O-05-0726 | B5-W0679 | fixtures | out | generic-fixture-only |
| O-05-0727 | B5-W0680 | fixtures | out | generic-fixture-only |
| O-05-0728 | B5-W0681 | fixtures | out | generic-fixture-only |
| O-05-0729 | B5-W0682 | fixtures | out | generic-fixture-only |
| O-05-0730 | B5-W0683 | fixtures | out | generic-fixture-only |
| O-05-0731 | B5-W0684 | fixtures | out | generic-fixture-only |
| O-05-0732 | B5-W0685 | fixtures | out | generic-fixture-only |
| O-05-0733 | B5-W0686 | fixtures | out | generic-fixture-only |
| O-05-0734 | B5-W0687 | fixtures | out | generic-fixture-only |
| O-05-0823 | B5-W0776 | fixtures | out | generic-fixture-only |
| O-05-0824 | B5-W0777 | fixtures | out | generic-fixture-only |
| O-05-0825 | B5-W0778 | fixtures | out | generic-fixture-only |
| O-05-0826 | B5-W0779 | fixtures | out | generic-fixture-only |
| O-05-0827 | B5-W0780 | fixtures | out | generic-fixture-only |
| O-05-0828 | B5-W0781 | fixtures | out | generic-fixture-only |
| O-05-0829 | B5-W0782 | fixtures | out | generic-fixture-only |
| O-05-0830 | B5-W0783 | fixtures | out | generic-fixture-only |
| O-05-0831 | B5-W0784 | fixtures | out | generic-fixture-only |
| O-05-0832 | B5-W0785 | fixtures | out | generic-fixture-only |
| O-05-0833 | B5-W0786 | fixtures | out | generic-fixture-only |
| O-05-0838 | B5-W0791 | fixtures | out | generic-fixture-only |
| O-05-0839 | B5-W0792 | fixtures | out | generic-fixture-only |
| O-05-0840 | B5-W0793 | fixtures | out | generic-fixture-only |
| O-05-0841 | B5-W0794 | fixtures | out | generic-fixture-only |
| O-05-0843 | B5-W0796 | evidence | out | generic-fixture-only |
| O-05-0851 | B5-W0803 | evidence | out | generic-fixture-only |

## What the model checks (all shallow/generic)

- evidence：issuer/subject；self-evidence 按身份拒绝；current；aggregate score/test-count 不得覆盖
  required branch；missing issuer→unresolved。
- fixture：fixture id、kind normal/negative/unknown、非 execution result。

未编码：EvidenceBundle resolution、issuer 信任链、trust policy/revocation、failed/unknown disposition、
fixture 的输入/预期副作用。

## Tests

test_bp05_evidence.py 2 个 case：evidence、fixture。
运行 python3 spec/contract/reference_models/bp05_evidence_v1/test_bp05_evidence.py → PASS 2 / FAILED 0；
需默认解释器（非 -O，脚本已硬拦）。本机 Docker 不可用（docker: command not found），按用户规则
使用本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；issuer/subject 是 fixture premise。
- 8,600 父 C3 全域 all open；bp05 remaining 805，本片登记 93；扣除前四片后归入 bp05 余 187；其余
  累计余量 3,829（去重 3,861；含 312 bp01 原父；按切片累计口径，不可由单一 CSV 复算）。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
