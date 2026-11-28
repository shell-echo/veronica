# r36 bp02 test/qualification/admission limited C3 reference model

本页记录 CT384 对 bp02 test/qualification/admission 111 父的 limited C3 reference model：载体精确
绑定 package/configuration/binding/CPPR/subject source+Digest/license/supply-chain/security/isolation/
Credential/data/network/file/process/resource/purpose/fixture；outcome 精确为 admitted/denied/
unresolved；证据不完整或非 current → unresolved，unresolved 不是 permit；production use 需 exact
synthetic test purpose。不覆盖 111 父全部要求，也不声明真实 source/current、读取、持久事务、fencing、
runtime/Gate、C4–C7 或成熟度。

## Coverage（111 父逐项）

10 encoded / 40 partial / 61 out-of-scope。判据：encoded = 专用谓词；partial = 仅通用前置/部分检查；
out = 无代码路径；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-02-0640 | R5W-0595 | test/qualification/admission | encoded | dedicated predicate |
| O-02-0641 | R5W-0596 | test/qualification/admission | encoded | dedicated predicate |
| O-02-0642 | R5W-0597 | test/qualification/admission | encoded | dedicated predicate |
| O-02-0643 | R5W-0598 | test/qualification/admission | encoded | dedicated predicate |
| O-02-0644 | R5W-0599 | test/qualification/admission | encoded | dedicated predicate |
| O-02-0645 | R5W-0600 | test/qualification/admission | encoded | dedicated predicate |
| O-02-0646 | R5W-0601 | test/qualification/admission | encoded | dedicated predicate |
| O-02-0647 | R5W-0602 | test/qualification/admission | encoded | dedicated predicate |
| O-02-0648 | R5W-0603 | test/qualification/admission | encoded | dedicated predicate |
| O-02-0649 | R5W-0604 | test/qualification/admission | encoded | dedicated predicate |
| O-02-0650 | R5W-0605 | test/qualification/admission | partial | subset only |
| O-02-0651 | R5W-0606 | test/qualification/admission | partial | subset only |
| O-02-0652 | R5W-0607 | test/qualification/admission | partial | subset only |
| O-02-0653 | R5W-0608 | test/qualification/admission | partial | subset only |
| O-02-0654 | R5W-0609 | test/qualification/admission | partial | subset only |
| O-02-0655 | R5W-0610 | test/qualification/admission | partial | subset only |
| O-02-0656 | R5W-0611 | test/qualification/admission | partial | subset only |
| O-02-0657 | R5W-0612 | test/qualification/admission | partial | subset only |
| O-02-0658 | R5W-0613 | test/qualification/admission | partial | subset only |
| O-02-0659 | R5W-0614 | test/qualification/admission | partial | subset only |
| O-02-0660 | R5W-0615 | test/qualification/admission | partial | subset only |
| O-02-0661 | R5W-0616 | test/qualification/admission | partial | subset only |
| O-02-0662 | R5W-0617 | test/qualification/admission | partial | subset only |
| O-02-0663 | R5W-0618 | test/qualification/admission | partial | subset only |
| O-02-0664 | R5W-0619 | test/qualification/admission | partial | subset only |
| O-02-0665 | R5W-0620 | test/qualification/admission | partial | subset only |
| O-02-0666 | R5W-0621 | test/qualification/admission | partial | subset only |
| O-02-0667 | R5W-0622 | test/qualification/admission | partial | subset only |
| O-02-0668 | R5W-0623 | test/qualification/admission | partial | subset only |
| O-02-0669 | R5W-0624 | test/qualification/admission | partial | subset only |
| O-02-0670 | R5W-0625 | test/qualification/admission | partial | subset only |
| O-02-0671 | R5W-0626 | test/qualification/admission | partial | subset only |
| O-02-0672 | R5W-0627 | test/qualification/admission | partial | subset only |
| O-02-0673 | R5W-0628 | test/qualification/admission | partial | subset only |
| O-02-0674 | R5W-0629 | test/qualification/admission | partial | subset only |
| O-02-0675 | R5W-0630 | test/qualification/admission | partial | subset only |
| O-02-0676 | R5W-0631 | test/qualification/admission | partial | subset only |
| O-02-0677 | R5W-0632 | test/qualification/admission | partial | subset only |
| O-02-0678 | R5W-0633 | test/qualification/admission | partial | subset only |
| O-02-0679 | R5W-0634 | test/qualification/admission | partial | subset only |
| O-02-0680 | R5W-0635 | test/qualification/admission | partial | subset only |
| O-02-0681 | R5W-0636 | test/qualification/admission | partial | subset only |
| O-02-0682 | R5W-0637 | test/qualification/admission | partial | subset only |
| O-02-0683 | R5W-0638 | test/qualification/admission | partial | subset only |
| O-02-0684 | R5W-0639 | test/qualification/admission | partial | subset only |
| O-02-0685 | R5W-0640 | test/qualification/admission | partial | subset only |
| O-02-0686 | R5W-0641 | test/qualification/admission | partial | subset only |
| O-02-0687 | R5W-0642 | test/qualification/admission | partial | subset only |
| O-02-0688 | R5W-0643 | test/qualification/admission | partial | subset only |
| O-02-0689 | R5W-0644 | test/qualification/admission | partial | subset only |
| O-02-0690 | R5W-0645 | test/qualification/admission | out | not modeled |
| O-02-0691 | R5W-0646 | test/qualification/admission | out | not modeled |
| O-02-0692 | R5W-0647 | test/qualification/admission | out | not modeled |
| O-02-0693 | R5W-0648 | test/qualification/admission | out | not modeled |
| O-02-0694 | R5W-0649 | test/qualification/admission | out | not modeled |
| O-02-0695 | R5W-0650 | test/qualification/admission | out | not modeled |
| O-02-0696 | R5W-0651 | test/qualification/admission | out | not modeled |
| O-02-0697 | R5W-0652 | test/qualification/admission | out | not modeled |
| O-02-0698 | R5W-0653 | test/qualification/admission | out | not modeled |
| O-02-0699 | R5W-0654 | test/qualification/admission | out | not modeled |
| O-02-0700 | R5W-0655 | test/qualification/admission | out | not modeled |
| O-02-0701 | R5W-0656 | test/qualification/admission | out | not modeled |
| O-02-0702 | R5W-0657 | test/qualification/admission | out | not modeled |
| O-02-0703 | R5W-0658 | test/qualification/admission | out | not modeled |
| O-02-0704 | R5W-0659 | test/qualification/admission | out | not modeled |
| O-02-0705 | R5W-0660 | test/qualification/admission | out | not modeled |
| O-02-0706 | R5W-0661 | test/qualification/admission | out | not modeled |
| O-02-0707 | R5W-0662 | test/qualification/admission | out | not modeled |
| O-02-0708 | R5W-0663 | test/qualification/admission | out | not modeled |
| O-02-0709 | R5W-0664 | test/qualification/admission | out | not modeled |
| O-02-0710 | R5W-0665 | test/qualification/admission | out | not modeled |
| O-02-0711 | R5W-0666 | test/qualification/admission | out | not modeled |
| O-02-0712 | R5W-0667 | test/qualification/admission | out | not modeled |
| O-02-0713 | R5W-0668 | test/qualification/admission | out | not modeled |
| O-02-0714 | R5W-0669 | test/qualification/admission | out | not modeled |
| O-02-0715 | R5W-0670 | test/qualification/admission | out | not modeled |
| O-02-0716 | R5W-0671 | test/qualification/admission | out | not modeled |
| O-02-0717 | R5W-0672 | test/qualification/admission | out | not modeled |
| O-02-0718 | R5W-0673 | test/qualification/admission | out | not modeled |
| O-02-0719 | R5W-0674 | test/qualification/admission | out | not modeled |
| O-02-0720 | R5W-0675 | test/qualification/admission | out | not modeled |
| O-02-0721 | R5W-0676 | test/qualification/admission | out | not modeled |
| O-02-0722 | R5W-0677 | test/qualification/admission | out | not modeled |
| O-02-0723 | R5W-0678 | test/qualification/admission | out | not modeled |
| O-02-0724 | R5W-0679 | test/qualification/admission | out | not modeled |
| O-02-0725 | R5W-0680 | test/qualification/admission | out | not modeled |
| O-02-0726 | R5W-0681 | test/qualification/admission | out | not modeled |
| O-02-0727 | R5W-0682 | test/qualification/admission | out | not modeled |
| O-02-0728 | R5W-0683 | test/qualification/admission | out | not modeled |
| O-02-0729 | R5W-0684 | test/qualification/admission | out | not modeled |
| O-02-0730 | R5W-0685 | test/qualification/admission | out | not modeled |
| O-02-0731 | R5W-0686 | test/qualification/admission | out | not modeled |
| O-02-0732 | R5W-0687 | test/qualification/admission | out | not modeled |
| O-02-0733 | R5W-0688 | test/qualification/admission | out | not modeled |
| O-02-0734 | R5W-0689 | test/qualification/admission | out | not modeled |
| O-02-0735 | R5W-0690 | test/qualification/admission | out | not modeled |
| O-02-0736 | R5W-0691 | test/qualification/admission | out | not modeled |
| O-02-0737 | R5W-0692 | test/qualification/admission | out | not modeled |
| O-02-0738 | R5W-0693 | test/qualification/admission | out | not modeled |
| O-02-0739 | R5W-0694 | test/qualification/admission | out | not modeled |
| O-02-0957 | R5W-0909 | test/qualification/admission | out | not modeled |
| O-02-0958 | R5W-0910 | test/qualification/admission | out | not modeled |
| O-02-0959 | R5W-0911 | test/qualification/admission | out | not modeled |
| O-02-0960 | R5W-0912 | test/qualification/admission | out | not modeled |
| O-02-0962 | R5W-0913 | test/qualification/admission | out | not modeled |
| O-02-0963 | R5W-0914 | test/qualification/admission | out | not modeled |
| O-02-0964 | R5W-0915 | test/qualification/admission | out | not modeled |
| O-02-0965 | R5W-0916 | test/qualification/admission | out | not modeled |
| O-02-0966 | R5W-0917 | test/qualification/admission | out | not modeled |
| O-02-0967 | R5W-0918 | test/qualification/admission | out | not modeled |
| O-02-0968 | R5W-0919 | test/qualification/admission | out | not modeled |

## What the model actually encodes

- bind：18 项绑定非空；expected 逐项比对，替换 → binding-mismatch。
- admit：outcome 三态；证据不完整/非 current → unresolved。
- unresolved_not_permit：unresolved 不得声称 admitted。
- synthetic_scope：production use 需 synthetic purpose。

未编码：package/external-service 身份、Provider ref、license/supply-chain/security review 的 current
证明、isolation/Credential/data/network/file/process/resource limits 的实际约束、fixture 真实性、
admission 决定的历史/幂等。

## Tests

test_bp02_admission.py 7 个 case：normal bind、replaced binding、missing binding、admit outcomes、
unknown outcome、unresolved not permit、synthetic purpose。
运行 python3 spec/contract/reference_models/bp02_admission_v1/test_bp02_admission.py → PASS 7 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；bindings/evidence 是 fixture premise。
- 948 行 bp02 C3 全 open；111 父（10 encoded/40 partial）有本片子覆盖、61 父 out；本片未动 8,489 父；
  其余 762 个 bp02 父（948 − 50 − 73 − 111 = 714 表内 + 48 provider 表）与 7,604 个非 bp02 父仍 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
