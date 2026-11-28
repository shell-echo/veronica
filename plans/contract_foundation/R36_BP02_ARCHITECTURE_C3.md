# r36 bp02 architecture-cases limited C3 reference model

本页记录 CT385 对 bp02 architecture-cases 130 父的 limited C3 reference model：Port/Profile
classification 必须显式且 exact（internal/experimental/remove/defer/target_public_candidate）；absent/unknown/
unclassified → 拒绝（stale/ambiguous/conflicting 未建模）；pair 必须 canonical 且单一 exact；discoverability 不推出 resolvability；
resolvability 不推出 authorization/dispatchability；applicable BP03 predicate 缺失/非 current → fail
closed。不覆盖 130 父全部要求，也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、
C4–C7 或成熟度。

## Coverage（130 父逐项）

0 encoded / 15 partial / 115 out-of-scope。判据：encoded = 专用谓词；partial = 仅通用前置/部分检查；
out = 无代码路径；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-02-0803 | R5W-0755 | architecture-cases | partial | subset only |
| O-02-0804 | R5W-0756 | architecture-cases | partial | subset only |
| O-02-0805 | R5W-0757 | architecture-cases | partial | subset only |
| O-02-0806 | R5W-0758 | architecture-cases | out | not modeled |
| O-02-0807 | R5W-0759 | architecture-cases | out | not modeled |
| O-02-0808 | R5W-0760 | architecture-cases | partial | subset only |
| O-02-0809 | R5W-0761 | architecture-cases | partial | subset only |
| O-02-0810 | R5W-0762 | architecture-cases | partial | subset only |
| O-02-0811 | R5W-0763 | architecture-cases | out | not modeled |
| O-02-0812 | R5W-0764 | architecture-cases | out | not modeled |
| O-02-0813 | R5W-0765 | architecture-cases | out | not modeled |
| O-02-0814 | R5W-0766 | architecture-cases | partial | subset only |
| O-02-0815 | R5W-0767 | architecture-cases | out | not modeled |
| O-02-0816 | R5W-0768 | architecture-cases | partial | subset only |
| O-02-0817 | R5W-0769 | architecture-cases | partial | subset only |
| O-02-0818 | R5W-0770 | architecture-cases | out | not modeled |
| O-02-0819 | R5W-0771 | architecture-cases | out | not modeled |
| O-02-0820 | R5W-0772 | architecture-cases | out | not modeled |
| O-02-0821 | R5W-0773 | architecture-cases | out | not modeled |
| O-02-0822 | R5W-0774 | architecture-cases | out | not modeled |
| O-02-0823 | R5W-0775 | architecture-cases | out | not modeled |
| O-02-0824 | R5W-0776 | architecture-cases | out | not modeled |
| O-02-0825 | R5W-0777 | architecture-cases | out | not modeled |
| O-02-0826 | R5W-0778 | architecture-cases | out | not modeled |
| O-02-0827 | R5W-0779 | architecture-cases | out | not modeled |
| O-02-0828 | R5W-0780 | architecture-cases | out | not modeled |
| O-02-0829 | R5W-0781 | architecture-cases | out | not modeled |
| O-02-0830 | R5W-0782 | architecture-cases | out | not modeled |
| O-02-0831 | R5W-0783 | architecture-cases | out | not modeled |
| O-02-0832 | R5W-0784 | architecture-cases | out | not modeled |
| O-02-0833 | R5W-0785 | architecture-cases | out | not modeled |
| O-02-0834 | R5W-0786 | architecture-cases | out | not modeled |
| O-02-0835 | R5W-0787 | architecture-cases | out | not modeled |
| O-02-0836 | R5W-0788 | architecture-cases | out | not modeled |
| O-02-0837 | R5W-0789 | architecture-cases | out | not modeled |
| O-02-0838 | R5W-0790 | architecture-cases | out | not modeled |
| O-02-0839 | R5W-0791 | architecture-cases | out | not modeled |
| O-02-0840 | R5W-0792 | architecture-cases | out | not modeled |
| O-02-0841 | R5W-0793 | architecture-cases | out | not modeled |
| O-02-0842 | R5W-0794 | architecture-cases | out | not modeled |
| O-02-0843 | R5W-0795 | architecture-cases | out | not modeled |
| O-02-0844 | R5W-0796 | architecture-cases | out | not modeled |
| O-02-0845 | R5W-0797 | architecture-cases | out | not modeled |
| O-02-0846 | R5W-0798 | architecture-cases | out | not modeled |
| O-02-0847 | R5W-0799 | architecture-cases | out | not modeled |
| O-02-0848 | R5W-0800 | architecture-cases | out | not modeled |
| O-02-0849 | R5W-0801 | architecture-cases | out | not modeled |
| O-02-0850 | R5W-0802 | architecture-cases | out | not modeled |
| O-02-0851 | R5W-0803 | architecture-cases | out | not modeled |
| O-02-0852 | R5W-0804 | architecture-cases | out | not modeled |
| O-02-0853 | R5W-0805 | architecture-cases | out | not modeled |
| O-02-0854 | R5W-0806 | architecture-cases | out | not modeled |
| O-02-0855 | R5W-0807 | architecture-cases | out | not modeled |
| O-02-0856 | R5W-0808 | architecture-cases | out | not modeled |
| O-02-0857 | R5W-0809 | architecture-cases | out | not modeled |
| O-02-0858 | R5W-0810 | architecture-cases | out | not modeled |
| O-02-0859 | R5W-0811 | architecture-cases | out | not modeled |
| O-02-0860 | R5W-0812 | architecture-cases | out | not modeled |
| O-02-0861 | R5W-0813 | architecture-cases | out | not modeled |
| O-02-0862 | R5W-0814 | architecture-cases | partial | subset only |
| O-02-0863 | R5W-0815 | architecture-cases | partial | subset only |
| O-02-0864 | R5W-0816 | architecture-cases | out | not modeled |
| O-02-0865 | R5W-0817 | architecture-cases | out | not modeled |
| O-02-0866 | R5W-0818 | architecture-cases | partial | subset only |
| O-02-0867 | R5W-0819 | architecture-cases | out | not modeled |
| O-02-0868 | R5W-0820 | architecture-cases | out | not modeled |
| O-02-0869 | R5W-0821 | architecture-cases | out | not modeled |
| O-02-0870 | R5W-0822 | architecture-cases | partial | subset only |
| O-02-0871 | R5W-0823 | architecture-cases | out | not modeled |
| O-02-0872 | R5W-0824 | architecture-cases | partial | subset only |
| O-02-0873 | R5W-0825 | architecture-cases | partial | subset only |
| O-02-0874 | R5W-0826 | architecture-cases | out | not modeled |
| O-02-0875 | R5W-0827 | architecture-cases | out | not modeled |
| O-02-0876 | R5W-0828 | architecture-cases | out | not modeled |
| O-02-0877 | R5W-0829 | architecture-cases | out | not modeled |
| O-02-0878 | R5W-0830 | architecture-cases | out | not modeled |
| O-02-0879 | R5W-0831 | architecture-cases | out | not modeled |
| O-02-0880 | R5W-0832 | architecture-cases | out | not modeled |
| O-02-0881 | R5W-0833 | architecture-cases | out | not modeled |
| O-02-0882 | R5W-0834 | architecture-cases | out | not modeled |
| O-02-0883 | R5W-0835 | architecture-cases | out | not modeled |
| O-02-0884 | R5W-0836 | architecture-cases | out | not modeled |
| O-02-0885 | R5W-0837 | architecture-cases | out | not modeled |
| O-02-0886 | R5W-0838 | architecture-cases | out | not modeled |
| O-02-0887 | R5W-0839 | architecture-cases | out | not modeled |
| O-02-0888 | R5W-0840 | architecture-cases | out | not modeled |
| O-02-0889 | R5W-0841 | architecture-cases | out | not modeled |
| O-02-0890 | R5W-0842 | architecture-cases | out | not modeled |
| O-02-0891 | R5W-0843 | architecture-cases | out | not modeled |
| O-02-0892 | R5W-0844 | architecture-cases | out | not modeled |
| O-02-0893 | R5W-0845 | architecture-cases | out | not modeled |
| O-02-0894 | R5W-0846 | architecture-cases | out | not modeled |
| O-02-0895 | R5W-0847 | architecture-cases | out | not modeled |
| O-02-0896 | R5W-0848 | architecture-cases | out | not modeled |
| O-02-0897 | R5W-0849 | architecture-cases | out | not modeled |
| O-02-0898 | R5W-0850 | architecture-cases | out | not modeled |
| O-02-0899 | R5W-0851 | architecture-cases | out | not modeled |
| O-02-0900 | R5W-0852 | architecture-cases | out | not modeled |
| O-02-0901 | R5W-0853 | architecture-cases | out | not modeled |
| O-02-0902 | R5W-0854 | architecture-cases | out | not modeled |
| O-02-0903 | R5W-0855 | architecture-cases | out | not modeled |
| O-02-0904 | R5W-0856 | architecture-cases | out | not modeled |
| O-02-0905 | R5W-0857 | architecture-cases | out | not modeled |
| O-02-0906 | R5W-0858 | architecture-cases | out | not modeled |
| O-02-0907 | R5W-0859 | architecture-cases | out | not modeled |
| O-02-0908 | R5W-0860 | architecture-cases | out | not modeled |
| O-02-0909 | R5W-0861 | architecture-cases | out | not modeled |
| O-02-0910 | R5W-0862 | architecture-cases | out | not modeled |
| O-02-0911 | R5W-0863 | architecture-cases | out | not modeled |
| O-02-0912 | R5W-0864 | architecture-cases | out | not modeled |
| O-02-0913 | R5W-0865 | architecture-cases | out | not modeled |
| O-02-0914 | R5W-0866 | architecture-cases | out | not modeled |
| O-02-0915 | R5W-0867 | architecture-cases | out | not modeled |
| O-02-0916 | R5W-0868 | architecture-cases | out | not modeled |
| O-02-0917 | R5W-0869 | architecture-cases | out | not modeled |
| O-02-0918 | R5W-0870 | architecture-cases | out | not modeled |
| O-02-0919 | R5W-0871 | architecture-cases | out | not modeled |
| O-02-0920 | R5W-0872 | architecture-cases | out | not modeled |
| O-02-0921 | R5W-0873 | architecture-cases | out | not modeled |
| O-02-0922 | R5W-0874 | architecture-cases | out | not modeled |
| O-02-0923 | R5W-0875 | architecture-cases | out | not modeled |
| O-02-0924 | R5W-0876 | architecture-cases | out | not modeled |
| O-02-0925 | R5W-0877 | architecture-cases | out | not modeled |
| O-02-0926 | R5W-0878 | architecture-cases | out | not modeled |
| O-02-0927 | R5W-0879 | architecture-cases | out | not modeled |
| O-02-0928 | R5W-0880 | architecture-cases | out | not modeled |
| O-02-0929 | R5W-0881 | architecture-cases | out | not modeled |
| O-02-0930 | R5W-0882 | architecture-cases | out | not modeled |
| O-02-0931 | R5W-0883 | architecture-cases | out | not modeled |
| O-02-0932 | R5W-0884 | architecture-cases | out | not modeled |

## What the model checks (all shallow/partial)

- classify：classification 必须显式且属于五类（internal/experimental/remove/defer/target_public_candidate）；
  public 不属于该类，拒绝。
- pair：namespace_valid 与 one_exact 必须真。
- discoverability：成功时必须有独立 resolvability 结果，不得推出。
- dispatchability：不得由 installation/reachability 推出。
- bp03_guard：predicate 非 current → fail closed。

未编码：PortId/PortRevision/Profile 的 namespace 规则、reserved prefix、malformed 形式、latest/
current/suffix 拒绝、compatible predecessor/successor 保留、lineage/scope 绑定、qualification/provenance、
extension admission、public compatibility promise。

## Tests

test_bp02_architecture.py 7 个 case：classify explicit、absent dimensions、unknown classification、
canonical pair、resolvability not inferred、dispatchability not inferred、bp03 fail closed。
运行 python3 spec/contract/reference_models/bp02_architecture_v1/test_bp02_architecture.py → PASS 7 /
FAILED 0；需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用
本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；classification/pair 是 fixture premise。
- 948 行 bp02 C3 全 open；130 父（0 encoded/15 partial）有本片子覆盖、115 父 out；本片未动 8,470 父；
  其余 632 个 bp02 父（948 − 50 − 73 − 111 − 130 = 584 表内 + 48 provider 表）与 7,604 个非 bp02
  父仍 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
