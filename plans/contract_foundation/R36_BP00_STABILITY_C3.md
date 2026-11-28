# r36 bp00 identity-lineage/contract-stability/tf-hypothesis limited C3 reference model

本页记录 CT397 对 bp00 identity-lineage 16 + contract-stability-tier 54 + tf-hypothesis 16 = 86 父的
limited C3 reference model：stability tier 与 admission class 正交；identity 在 revision 变化时保持
stable；lineage 绑定 subject/revision/source cut；TF hypothesis report 必须 current 且由 subject
拥有，自报 not_applicable 不构成适用性决定。不覆盖 86 父全部要求，也不声明真实 source/current、
读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（86 父逐项）

0 encoded / 86 partial / 0 out-of-scope。判据：partial = 通用前置/部分检查；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-00-0252 | BW-W0249 | identity-lineage | partial | generic precondition only |
| O-00-0299 | BW-W0296 | identity-lineage | partial | generic precondition only |
| O-00-0300 | BW-W0297 | identity-lineage | partial | generic precondition only |
| O-00-0301 | BW-W0298 | identity-lineage | partial | generic precondition only |
| O-00-0302 | BW-W0299 | identity-lineage | partial | generic precondition only |
| O-00-0303 | BW-W0300 | identity-lineage | partial | generic precondition only |
| O-00-0304 | BW-W0301 | identity-lineage | partial | generic precondition only |
| O-00-0305 | BW-W0302 | identity-lineage | partial | generic precondition only |
| O-00-0306 | BW-W0303 | identity-lineage | partial | generic precondition only |
| O-00-0307 | BW-W0304 | identity-lineage | partial | generic precondition only |
| O-00-0734 | BW-W0715 | identity-lineage | partial | generic precondition only |
| O-00-0735 | BW-W0716 | identity-lineage | partial | generic precondition only |
| O-00-0736 | BW-W0717 | identity-lineage | partial | generic precondition only |
| O-00-0737 | BW-W0718 | identity-lineage | partial | generic precondition only |
| O-00-0738 | BW-W0719 | identity-lineage | partial | generic precondition only |
| O-00-0739 | BW-W0720 | contract-stability-tier | partial | generic precondition only |
| O-00-0740 | BW-W0721 | contract-stability-tier | partial | generic precondition only |
| O-00-0741 | BW-W0722 | contract-stability-tier | partial | generic precondition only |
| O-00-0742 | BW-W0723 | contract-stability-tier | partial | generic precondition only |
| O-00-0743 | BW-W0724 | contract-stability-tier | partial | generic precondition only |
| O-00-0744 | BW-W0725 | contract-stability-tier | partial | generic precondition only |
| O-00-0745 | BW-W0726 | contract-stability-tier | partial | generic precondition only |
| O-00-0746 | BW-W0727 | contract-stability-tier | partial | generic precondition only |
| O-00-0747 | BW-W0728 | contract-stability-tier | partial | generic precondition only |
| O-00-0748 | BW-W0729 | contract-stability-tier | partial | generic precondition only |
| O-00-0749 | BW-W0730 | contract-stability-tier | partial | generic precondition only |
| O-00-0750 | BW-W0731 | contract-stability-tier | partial | generic precondition only |
| O-00-0751 | BW-W0732 | contract-stability-tier | partial | generic precondition only |
| O-00-0752 | BW-W0733 | contract-stability-tier | partial | generic precondition only |
| O-00-0753 | BW-W0734 | contract-stability-tier | partial | generic precondition only |
| O-00-0754 | BW-W0735 | contract-stability-tier | partial | generic precondition only |
| O-00-0755 | BW-W0736 | contract-stability-tier | partial | generic precondition only |
| O-00-0756 | BW-W0737 | contract-stability-tier | partial | generic precondition only |
| O-00-0757 | BW-W0738 | contract-stability-tier | partial | generic precondition only |
| O-00-0758 | BW-W0739 | contract-stability-tier | partial | generic precondition only |
| O-00-0759 | BW-W0740 | contract-stability-tier | partial | generic precondition only |
| O-00-0760 | BW-W0741 | contract-stability-tier | partial | generic precondition only |
| O-00-0761 | BW-W0742 | contract-stability-tier | partial | generic precondition only |
| O-00-0762 | BW-W0743 | contract-stability-tier | partial | generic precondition only |
| O-00-0763 | BW-W0744 | contract-stability-tier | partial | generic precondition only |
| O-00-0764 | BW-W0745 | contract-stability-tier | partial | generic precondition only |
| O-00-0765 | BW-W0746 | contract-stability-tier | partial | generic precondition only |
| O-00-0766 | BW-W0747 | contract-stability-tier | partial | generic precondition only |
| O-00-0767 | BW-W0748 | contract-stability-tier | partial | generic precondition only |
| O-00-0768 | BW-W0749 | contract-stability-tier | partial | generic precondition only |
| O-00-0769 | BW-W0750 | contract-stability-tier | partial | generic precondition only |
| O-00-0770 | BW-W0751 | contract-stability-tier | partial | generic precondition only |
| O-00-0771 | BW-W0752 | contract-stability-tier | partial | generic precondition only |
| O-00-0772 | BW-W0753 | contract-stability-tier | partial | generic precondition only |
| O-00-0773 | BW-W0754 | contract-stability-tier | partial | generic precondition only |
| O-00-0774 | BW-W0755 | contract-stability-tier | partial | generic precondition only |
| O-00-0775 | BW-W0756 | contract-stability-tier | partial | generic precondition only |
| O-00-0776 | BW-W0757 | contract-stability-tier | partial | generic precondition only |
| O-00-0777 | BW-W0758 | contract-stability-tier | partial | generic precondition only |
| O-00-0778 | BW-W0759 | contract-stability-tier | partial | generic precondition only |
| O-00-0779 | BW-W0760 | contract-stability-tier | partial | generic precondition only |
| O-00-0780 | BW-W0761 | contract-stability-tier | partial | generic precondition only |
| O-00-0781 | BW-W0762 | contract-stability-tier | partial | generic precondition only |
| O-00-0782 | BW-W0763 | contract-stability-tier | partial | generic precondition only |
| O-00-0783 | BW-W0764 | contract-stability-tier | partial | generic precondition only |
| O-00-0784 | BW-W0765 | contract-stability-tier | partial | generic precondition only |
| O-00-0785 | BW-W0766 | contract-stability-tier | partial | generic precondition only |
| O-00-0786 | BW-W0767 | contract-stability-tier | partial | generic precondition only |
| O-00-0787 | BW-W0768 | contract-stability-tier | partial | generic precondition only |
| O-00-0788 | BW-W0769 | contract-stability-tier | partial | generic precondition only |
| O-00-0789 | BW-W0770 | contract-stability-tier | partial | generic precondition only |
| O-00-0790 | BW-W0771 | contract-stability-tier | partial | generic precondition only |
| O-00-0791 | BW-W0772 | contract-stability-tier | partial | generic precondition only |
| O-00-0792 | BW-W0773 | contract-stability-tier | partial | generic precondition only |
| O-00-0941 | BW-W0793 | tf-hypothesis | partial | generic precondition only |
| O-00-0942 | BW-W0794 | tf-hypothesis | partial | generic precondition only |
| O-00-0943 | BW-W0795 | tf-hypothesis | partial | generic precondition only |
| O-00-0944 | BW-W0796 | tf-hypothesis | partial | generic precondition only |
| O-00-0945 | BW-W0797 | tf-hypothesis | partial | generic precondition only |
| O-00-0946 | BW-W0798 | tf-hypothesis | partial | generic precondition only |
| O-00-0947 | BW-W0799 | tf-hypothesis | partial | generic precondition only |
| O-00-0948 | BW-W0800 | tf-hypothesis | partial | generic precondition only |
| O-00-0949 | BW-W0801 | tf-hypothesis | partial | generic precondition only |
| O-00-0950 | BW-W0802 | tf-hypothesis | partial | generic precondition only |
| O-00-0951 | BW-W0803 | tf-hypothesis | partial | generic precondition only |
| O-00-0952 | BW-W0804 | tf-hypothesis | partial | generic precondition only |
| O-00-0953 | BW-W0805 | tf-hypothesis | partial | generic precondition only |
| O-00-0954 | BW-W0806 | tf-hypothesis | partial | generic precondition only |
| O-00-0955 | BW-W0807 | tf-hypothesis | partial | generic precondition only |
| O-00-0956 | BW-W0808 | tf-hypothesis | partial | generic precondition only |
| O-00-1036 | BW-W0851 | identity-lineage | partial | generic precondition only |

## What the model checks (all shallow/partial)

- tier：ADR-002 六 tier 之一 + admission 四类之一；同 concept 不得静默换 tier。
- admission_orthogonal_tier：tier 与 admission class 正交。
- lineage：space/namespace owner/local identity/(versioned) revision。
- identity_stable：新 revision 必须新 identity，旧 identity 不得 rebind。
- hypothesis_report：exact hypothesis id/ADR revision/basis/environment/observations/outcome 六项非空。

未编码：tier 逐概念的 stability 承诺、identity lineage 的完整祖先/迁移语义、TF hypothesis 的
criteria/baseline/veto 绑定、BP05 的最终适用性决定。

## Tests

test_bp00_stability.py 6 个 case：tiers、orthogonal、lineage、identity、hypothesis。
运行 python3 spec/contract/reference_models/bp00_stability_v1/test_bp00_stability.py → PASS 6 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；tier/identity 是 fixture premise。
- 876 行 bp00 C3 全 open；86 父（0 encoded/86 partial）有本片子覆盖；bp00 876 父至此全部有矩阵入口；
  其余 6,058 个非 bp02/bp00 父仍 open；C3 全域 8,600 全 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
