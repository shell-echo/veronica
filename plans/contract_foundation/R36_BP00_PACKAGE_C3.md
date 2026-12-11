# r36 BP00 package/ADR shape-only C3 reference model

CT433 为 206 父（0 encoded / 0 partial / 206 out）记录矩阵入口。范围含 adr-metadata 141、fixtures 38、package-boundary 27。每行仍 `open` / `not_executed`。

## Coverage（206 父逐项）

0 encoded / 0 partial / 206 out。测试覆盖 3 个 fixture case。沿用 [CT366](../CT366_BP00_PACKAGE_REMAINING_PARENT_SEMANTICS.md) 的分区。矩阵的 work、phase 分别取 disposition 的 `work_ids`、`current_phase`，并与 work 的 `original_parent_id`、`work_id`、`phase` 逐行互证。
各行 `out` 的原因是 fixture 仅接收合成标签。逐行标出尚未编码的原要求主题。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-00-0001 | PK2-W0001 | package-boundary | out | 未编码「权威层次」的父谓词（package-boundary）。 |
| O-00-0003 | PK2-W0002 | package-boundary | out | 未编码「权威顺序」的父谓词（package-boundary）。 |
| O-00-0004 | PK2-W0003 | package-boundary | out | 未编码「禁止反向修权威」的父谓词（package-boundary）。 |
| O-00-0341 | PK2-W0004 | package-boundary | out | 未编码「applicability」的父谓词（package-boundary）。 |
| O-00-0350 | PK2-W0005 | package-boundary | out | 未编码「snapshot ownership」的父谓词（package-boundary）。 |
| O-00-0351 | PK2-W0006 | package-boundary | out | 未编码「r29 standalone」的父谓词（package-boundary）。 |
| O-00-0352 | PK2-W0007 | package-boundary | out | 未编码「ProjectControl separation」的父谓词（package-boundary）。 |
| O-00-0491 | PK2-W0008 | package-boundary | out | 未编码「cleanup classification」的父谓词（package-boundary）。 |
| O-00-0793 | PK2-W0009 | adr-metadata | out | 未编码「selected tuple」的父谓词（adr-metadata）。 |
| O-00-0794 | PK2-W0010 | adr-metadata | out | 未编码「selected tuple」的父谓词（adr-metadata）。 |
| O-00-0795 | PK2-W0011 | adr-metadata | out | 未编码「selected tuple」的父谓词（adr-metadata）。 |
| O-00-0796 | PK2-W0012 | adr-metadata | out | 未编码「selected tuple」的父谓词（adr-metadata）。 |
| O-00-0797 | PK2-W0013 | adr-metadata | out | 未编码「forbidden selector revision number」的父谓词（adr-metadata）。 |
| O-00-0798 | PK2-W0014 | adr-metadata | out | 未编码「forbidden selector directory name」的父谓词（adr-metadata）。 |
| O-00-0799 | PK2-W0015 | adr-metadata | out | 未编码「forbidden selector Git commit」的父谓词（adr-metadata）。 |
| O-00-0800 | PK2-W0016 | adr-metadata | out | 未编码「forbidden selector registry」的父谓词（adr-metadata）。 |
| O-00-0801 | PK2-W0017 | adr-metadata | out | 未编码「forbidden selector sibling/base/history」的父谓词（adr-metadata）。 |
| O-00-0802 | PK2-W0018 | adr-metadata | out | 未编码「forbidden selector filesystem discovery」的父谓词（adr-metadata）。 |
| O-00-0803 | PK2-W0019 | adr-metadata | out | 未编码「forbidden selector latest/current」的父谓词（adr-metadata）。 |
| O-00-0804 | PK2-W0020 | adr-metadata | out | 未编码「forbidden selector fallback/automatic upgrade」的父谓词（adr-metadata）。 |
| O-00-0805 | PK2-W0021 | adr-metadata | out | 未编码「package mapping」的父谓词（adr-metadata）。 |
| O-00-0806 | PK2-W0022 | adr-metadata | out | 未编码「package mapping」的父谓词（adr-metadata）。 |
| O-00-0807 | PK2-W0023 | adr-metadata | out | 未编码「package mapping」的父谓词（adr-metadata）。 |
| O-00-0808 | PK2-W0024 | adr-metadata | out | 未编码「package mapping」的父谓词（adr-metadata）。 |
| O-00-0809 | PK2-W0025 | adr-metadata | out | 未编码「path rejection empty path」的父谓词（adr-metadata）。 |
| O-00-0810 | PK2-W0026 | adr-metadata | out | 未编码「path rejection absolute path」的父谓词（adr-metadata）。 |
| O-00-0811 | PK2-W0027 | adr-metadata | out | 未编码「path rejection backslash」的父谓词（adr-metadata）。 |
| O-00-0812 | PK2-W0028 | adr-metadata | out | 未编码「path rejection NUL」的父谓词（adr-metadata）。 |
| O-00-0813 | PK2-W0029 | adr-metadata | out | 未编码「path rejection duplicate separator」的父谓词（adr-metadata）。 |
| O-00-0814 | PK2-W0030 | adr-metadata | out | 未编码「path rejection dot component」的父谓词（adr-metadata）。 |
| O-00-0815 | PK2-W0031 | adr-metadata | out | 未编码「path rejection dot-dot component」的父谓词（adr-metadata）。 |
| O-00-0816 | PK2-W0032 | adr-metadata | out | 未编码「path rejection path escape」的父谓词（adr-metadata）。 |
| O-00-0817 | PK2-W0033 | adr-metadata | out | 未编码「path rejection symlink component」的父谓词（adr-metadata）。 |
| O-00-0818 | PK2-W0034 | adr-metadata | out | 未编码「path rejection nonregular member」的父谓词（adr-metadata）。 |
| O-00-0819 | PK2-W0035 | adr-metadata | out | 未编码「path rejection two declarations resolve to one member」的父谓词（adr-metadata）。 |
| O-00-0820 | PK2-W0036 | adr-metadata | out | 未编码「path rejection undeclared member discovery」的父谓词（adr-metadata）。 |
| O-00-0821 | PK2-W0037 | adr-metadata | out | 未编码「metadata grammar」的父谓词（adr-metadata）。 |
| O-00-0822 | PK2-W0038 | adr-metadata | out | 未编码「metadata grammar」的父谓词（adr-metadata）。 |
| O-00-0823 | PK2-W0039 | adr-metadata | out | 未编码「metadata grammar」的父谓词（adr-metadata）。 |
| O-00-0824 | PK2-W0040 | adr-metadata | out | 未编码「metadata grammar」的父谓词（adr-metadata）。 |
| O-00-0825 | PK2-W0041 | adr-metadata | out | 未编码「metadata grammar」的父谓词（adr-metadata）。 |
| O-00-0826 | PK2-W0042 | adr-metadata | out | 未编码「metadata grammar」的父谓词（adr-metadata）。 |
| O-00-0827 | PK2-W0043 | adr-metadata | out | 未编码「metadata grammar」的父谓词（adr-metadata）。 |
| O-00-0828 | PK2-W0044 | adr-metadata | out | 未编码「metadata grammar」的父谓词（adr-metadata）。 |
| O-00-0829 | PK2-W0045 | adr-metadata | out | 未编码「metadata grammar」的父谓词（adr-metadata）。 |
| O-00-0830 | PK2-W0046 | adr-metadata | out | 未编码「metadata grammar」的父谓词（adr-metadata）。 |
| O-00-0831 | PK2-W0047 | adr-metadata | out | 未编码「metadata grammar」的父谓词（adr-metadata）。 |
| O-00-0832 | PK2-W0048 | adr-metadata | out | 未编码「canonical bytes」的父谓词（adr-metadata）。 |
| O-00-0833 | PK2-W0049 | adr-metadata | out | 未编码「canonical bytes」的父谓词（adr-metadata）。 |
| O-00-0834 | PK2-W0050 | adr-metadata | out | 未编码「canonical bytes」的父谓词（adr-metadata）。 |
| O-00-0835 | PK2-W0051 | adr-metadata | out | 未编码「canonical bytes」的父谓词（adr-metadata）。 |
| O-00-0836 | PK2-W0052 | adr-metadata | out | 未编码「canonical bytes」的父谓词（adr-metadata）。 |
| O-00-0837 | PK2-W0053 | adr-metadata | out | 未编码「Blueprint digest framing canonicalization identifier与NUL prefix」的父谓词（adr-metadata）。 |
| O-00-0838 | PK2-W0054 | adr-metadata | out | 未编码「Blueprint digest framing metadata_version byte length/value」的父谓词（adr-metadata）。 |
| O-00-0839 | PK2-W0055 | adr-metadata | out | 未编码「Blueprint digest framing canonicalization byte length/value」的父谓词（adr-metadata）。 |
| O-00-0840 | PK2-W0056 | adr-metadata | out | 未编码「Blueprint digest framing revision identity byte length/value」的父谓词（adr-metadata）。 |
| O-00-0841 | PK2-W0057 | adr-metadata | out | 未编码「Blueprint digest framing positive member count」的父谓词（adr-metadata）。 |
| O-00-0842 | PK2-W0058 | adr-metadata | out | 未编码「Blueprint digest framing 每个ordered member key length/key」的父谓词（adr-metadata）。 |
| O-00-0843 | PK2-W0059 | adr-metadata | out | 未编码「Blueprint digest framing 每个member byte length/bytes」的父谓词（adr-metadata）。 |
| O-00-0844 | PK2-W0060 | adr-metadata | out | 未编码「Blueprint digest framing 各framed项精确NUL separators」的父谓词（adr-metadata）。 |
| O-00-0845 | PK2-W0061 | adr-metadata | out | 未编码「decimal framing」的父谓词（adr-metadata）。 |
| O-00-0846 | PK2-W0062 | adr-metadata | out | 未编码「decimal framing」的父谓词（adr-metadata）。 |
| O-00-0847 | PK2-W0063 | adr-metadata | out | 未编码「ADR declarations」的父谓词（adr-metadata）。 |
| O-00-0848 | PK2-W0064 | adr-metadata | out | 未编码「ADR declarations」的父谓词（adr-metadata）。 |
| O-00-0849 | PK2-W0065 | adr-metadata | out | 未编码「ADR declarations」的父谓词（adr-metadata）。 |
| O-00-0850 | PK2-W0066 | adr-metadata | out | 未编码「ADR declarations」的父谓词（adr-metadata）。 |
| O-00-0851 | PK2-W0067 | adr-metadata | out | 未编码「ADR declarations」的父谓词（adr-metadata）。 |
| O-00-0852 | PK2-W0068 | adr-metadata | out | 未编码「ADR declarations」的父谓词（adr-metadata）。 |
| O-00-0853 | PK2-W0069 | adr-metadata | out | 未编码「ADR payload」的父谓词（adr-metadata）。 |
| O-00-0854 | PK2-W0070 | adr-metadata | out | 未编码「ADR payload」的父谓词（adr-metadata）。 |
| O-00-0855 | PK2-W0071 | adr-metadata | out | 未编码「ADR payload」的父谓词（adr-metadata）。 |
| O-00-0856 | PK2-W0072 | adr-metadata | out | 未编码「ADR payload」的父谓词（adr-metadata）。 |
| O-00-0857 | PK2-W0073 | adr-metadata | out | 未编码「ADR payload」的父谓词（adr-metadata）。 |
| O-00-0858 | PK2-W0074 | adr-metadata | out | 未编码「ADR payload」的父谓词（adr-metadata）。 |
| O-00-0859 | PK2-W0075 | adr-metadata | out | 未编码「ADR payload」的父谓词（adr-metadata）。 |
| O-00-0860 | PK2-W0076 | adr-metadata | out | 未编码「ADR payload」的父谓词（adr-metadata）。 |
| O-00-0861 | PK2-W0077 | adr-metadata | out | 未编码「ADR payload」的父谓词（adr-metadata）。 |
| O-00-0862 | PK2-W0078 | adr-metadata | out | 未编码「explicit replacement」的父谓词（adr-metadata）。 |
| O-00-0863 | PK2-W0079 | adr-metadata | out | 未编码「explicit replacement」的父谓词（adr-metadata）。 |
| O-00-0864 | PK2-W0080 | adr-metadata | out | 未编码「explicit replacement」的父谓词（adr-metadata）。 |
| O-00-0865 | PK2-W0081 | adr-metadata | out | 未编码「explicit replacement」的父谓词（adr-metadata）。 |
| O-00-0866 | PK2-W0082 | adr-metadata | out | 未编码「explicit replacement」的父谓词（adr-metadata）。 |
| O-00-0867 | PK2-W0083 | adr-metadata | out | 未编码「explicit replacement」的父谓词（adr-metadata）。 |
| O-00-0868 | PK2-W0084 | adr-metadata | out | 未编码「explicit replacement」的父谓词（adr-metadata）。 |
| O-00-0869 | PK2-W0085 | package-boundary | out | 未编码「r29 local declaration values」的父谓词（package-boundary）。 |
| O-00-0870 | PK2-W0086 | package-boundary | out | 未编码「r29 local declaration values」的父谓词（package-boundary）。 |
| O-00-0871 | PK2-W0087 | adr-metadata | out | 未编码「accepted consumption」的父谓词（adr-metadata）。 |
| O-00-0872 | PK2-W0088 | adr-metadata | out | 未编码「accepted consumption」的父谓词（adr-metadata）。 |
| O-00-0873 | PK2-W0089 | adr-metadata | out | 未编码「accepted consumption」的父谓词（adr-metadata）。 |
| O-00-0874 | PK2-W0090 | adr-metadata | out | 未编码「accepted consumption」的父谓词（adr-metadata）。 |
| O-00-0875 | PK2-W0091 | adr-metadata | out | 未编码「accepted consumption」的父谓词（adr-metadata）。 |
| O-00-0876 | PK2-W0092 | adr-metadata | out | 未编码「accepted consumption」的父谓词（adr-metadata）。 |
| O-00-0877 | PK2-W0093 | adr-metadata | out | 未编码「accepted consumption」的父谓词（adr-metadata）。 |
| O-00-0878 | PK2-W0094 | adr-metadata | out | 未编码「accepted consumption」的父谓词（adr-metadata）。 |
| O-00-0879 | PK2-W0095 | adr-metadata | out | 未编码「accepted consumption」的父谓词（adr-metadata）。 |
| O-00-0880 | PK2-W0096 | adr-metadata | out | 未编码「accepted consumption」的父谓词（adr-metadata）。 |
| O-00-0881 | PK2-W0097 | adr-metadata | out | 未编码「accepted consumption」的父谓词（adr-metadata）。 |
| O-00-0882 | PK2-W0098 | adr-metadata | out | 未编码「accepted consumption」的父谓词（adr-metadata）。 |
| O-00-0883 | PK2-W0099 | adr-metadata | out | 未编码「accepted consumption」的父谓词（adr-metadata）。 |
| O-00-0884 | PK2-W0100 | adr-metadata | out | 未编码「verifier/rollback」的父谓词（adr-metadata）。 |
| O-00-0885 | PK2-W0101 | adr-metadata | out | 未编码「verifier/rollback」的父谓词（adr-metadata）。 |
| O-00-0886 | PK2-W0102 | adr-metadata | out | 未编码「verifier/rollback」的父谓词（adr-metadata）。 |
| O-00-0887 | PK2-W0103 | adr-metadata | out | 未编码「successor proposal exact successor BlueprintRevision identity」的父谓词（adr-metadata）。 |
| O-00-0888 | PK2-W0104 | adr-metadata | out | 未编码「successor proposal 全部new Decision Revision identities」的父谓词（adr-metadata）。 |
| O-00-0889 | PK2-W0105 | adr-metadata | out | 未编码「successor proposal 所选existing/proposed protocol identities」的父谓词（adr-metadata）。 |
| O-00-0890 | PK2-W0106 | adr-metadata | out | 未编码「successor proposal ordered member set」的父谓词（adr-metadata）。 |
| O-00-0891 | PK2-W0107 | adr-metadata | out | 未编码「successor proposal canonical package path」的父谓词（adr-metadata）。 |
| O-00-0892 | PK2-W0108 | adr-metadata | out | 未编码「successor proposal noncanonical helper path」的父谓词（adr-metadata）。 |
| O-00-0893 | PK2-W0109 | adr-metadata | out | 未编码「successor proposal complete per-file writer paths」的父谓词（adr-metadata）。 |
| O-00-0894 | PK2-W0110 | adr-metadata | out | 未编码「successor issuance」的父谓词（adr-metadata）。 |
| O-00-0895 | PK2-W0111 | adr-metadata | out | 未编码「successor issuance」的父谓词（adr-metadata）。 |
| O-00-0896 | PK2-W0112 | adr-metadata | out | 未编码「successor issuance」的父谓词（adr-metadata）。 |
| O-00-0897 | PK2-W0113 | adr-metadata | out | 未编码「immutable identity」的父谓词（adr-metadata）。 |
| O-00-0898 | PK2-W0114 | adr-metadata | out | 未编码「immutable identity」的父谓词（adr-metadata）。 |
| O-00-0899 | PK2-W0115 | adr-metadata | out | 未编码「immutable identity」的父谓词（adr-metadata）。 |
| O-00-0900 | PK2-W0116 | adr-metadata | out | 未编码「旧revision文字适用性」的父谓词（adr-metadata）。 |
| O-00-0901 | PK2-W0117 | adr-metadata | out | 未编码「旧revision文字适用性」的父谓词（adr-metadata）。 |
| O-00-0902 | PK2-W0118 | adr-metadata | out | 未编码「旧revision文字适用性」的父谓词（adr-metadata）。 |
| O-00-0903 | PK2-W0119 | adr-metadata | out | 未编码「旧revision文字适用性」的父谓词（adr-metadata）。 |
| O-00-0904 | PK2-W0120 | adr-metadata | out | 未编码「旧revision文字适用性」的父谓词（adr-metadata）。 |
| O-00-0905 | PK2-W0121 | adr-metadata | out | 未编码「旧revision文字适用性」的父谓词（adr-metadata）。 |
| O-00-0906 | PK2-W0122 | adr-metadata | out | 未编码「旧revision文字适用性」的父谓词（adr-metadata）。 |
| O-00-0907 | PK2-W0123 | adr-metadata | out | 未编码「旧revision文字适用性」的父谓词（adr-metadata）。 |
| O-00-0908 | PK2-W0124 | adr-metadata | out | 未编码「旧revision文字适用性」的父谓词（adr-metadata）。 |
| O-00-0909 | PK2-W0125 | adr-metadata | out | 未编码「旧revision文字适用性」的父谓词（adr-metadata）。 |
| O-00-0910 | PK2-W0126 | adr-metadata | out | 未编码「旧revision文字适用性」的父谓词（adr-metadata）。 |
| O-00-0911 | PK2-W0127 | package-boundary | out | 未编码「旧revision文字适用性」的父谓词（package-boundary）。 |
| O-00-0912 | PK2-W0128 | fixtures | out | 未编码「旧revision文字适用性」的父谓词（fixtures）。 |
| O-00-0913 | PK2-W0129 | fixtures | out | 未编码「旧revision文字适用性」的父谓词（fixtures）。 |
| O-00-0914 | PK2-W0130 | fixtures | out | 未编码「旧revision文字适用性」的父谓词（fixtures）。 |
| O-00-0915 | PK2-W0131 | adr-metadata | out | 未编码「旧revision文字适用性」的父谓词（adr-metadata）。 |
| O-00-0916 | PK2-W0132 | adr-metadata | out | 未编码「旧revision文字适用性」的父谓词（adr-metadata）。 |
| O-00-0917 | PK2-W0133 | adr-metadata | out | 未编码「旧revision文字适用性」的父谓词（adr-metadata）。 |
| O-00-0918 | PK2-W0134 | adr-metadata | out | 未编码「旧revision文字适用性」的父谓词（adr-metadata）。 |
| O-00-0919 | PK2-W0135 | adr-metadata | out | 未编码「旧revision文字适用性」的父谓词（adr-metadata）。 |
| O-00-0920 | PK2-W0136 | adr-metadata | out | 未编码「旧revision文字适用性」的父谓词（adr-metadata）。 |
| O-00-0921 | PK2-W0137 | adr-metadata | out | 未编码「旧revision文字适用性」的父谓词（adr-metadata）。 |
| O-00-0978 | PK2-W0138 | adr-metadata | out | 未编码「admission ADR scope」的父谓词（adr-metadata）。 |
| O-00-0989 | PK2-W0139 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-0990 | PK2-W0140 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-0991 | PK2-W0141 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-0992 | PK2-W0142 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-0993 | PK2-W0143 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-0994 | PK2-W0144 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-0995 | PK2-W0145 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-0996 | PK2-W0146 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-0997 | PK2-W0147 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-0998 | PK2-W0148 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-0999 | PK2-W0149 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1011 | PK2-W0150 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1012 | PK2-W0151 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1013 | PK2-W0152 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1014 | PK2-W0153 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1015 | PK2-W0154 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1016 | PK2-W0155 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1017 | PK2-W0156 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1018 | PK2-W0157 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1019 | PK2-W0158 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1020 | PK2-W0159 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1021 | PK2-W0160 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1022 | PK2-W0161 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1023 | PK2-W0162 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1024 | PK2-W0163 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1025 | PK2-W0164 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1026 | PK2-W0165 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1027 | PK2-W0166 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1028 | PK2-W0167 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1029 | PK2-W0168 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1030 | PK2-W0169 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1031 | PK2-W0170 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1032 | PK2-W0171 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1033 | PK2-W0172 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1034 | PK2-W0173 | fixtures | out | 未编码「BP00 source case requirement」的父谓词（fixtures）。 |
| O-00-1035 | PK2-W0174 | package-boundary | out | 未编码「r29 complete source set」的父谓词（package-boundary）。 |
| O-00-1037 | PK2-W0175 | adr-metadata | out | 未编码「opaque revision identity」的父谓词（adr-metadata）。 |
| O-00-1038 | PK2-W0176 | adr-metadata | out | 未编码「discovery change boundary」的父谓词（adr-metadata）。 |
| O-00-1039 | PK2-W0177 | adr-metadata | out | 未编码「README canonical remainder binding」的父谓词（adr-metadata）。 |
| O-00-1040 | PK2-W0178 | package-boundary | out | 未编码「r29 AcceptanceRecord locator」的父谓词（package-boundary）。 |
| O-00-1041 | PK2-W0179 | adr-metadata | out | 未编码「revision-scoped record/trust no inheritance」的父谓词（adr-metadata）。 |
| O-00-1042 | PK2-W0180 | adr-metadata | out | 未编码「ADR007 r7 local set applicability」的父谓词（adr-metadata）。 |
| O-00-1043 | PK2-W0181 | adr-metadata | out | 未编码「complete effective local payloads」的父谓词（adr-metadata）。 |
| O-00-1044 | PK2-W0182 | adr-metadata | out | 未编码「ADR007-R1 forbidden historical input」的父谓词（adr-metadata）。 |
| O-00-1070 | PK2-W0183 | adr-metadata | out | 未编码「forbidden selector base package」的父谓词（adr-metadata）。 |
| O-00-1071 | PK2-W0184 | package-boundary | out | 未编码「forbidden historical package lookup」的父谓词（package-boundary）。 |
| O-00-1072 | PK2-W0185 | adr-metadata | out | 未编码「export root canonical exclusions」的父谓词（adr-metadata）。 |
| O-00-1073 | PK2-W0186 | adr-metadata | out | 未编码「literal package member prefix」的父谓词（adr-metadata）。 |
| O-00-1074 | PK2-W0187 | adr-metadata | out | 未编码「canonical member keys not Git locations」的父谓词（adr-metadata）。 |
| O-00-1075 | PK2-W0188 | adr-metadata | out | 未编码「ADR007 r7 literal path applicability」的父谓词（adr-metadata）。 |
| O-00-1076 | PK2-W0189 | adr-metadata | out | 未编码「forbidden selector branch」的父谓词（adr-metadata）。 |
| O-00-1077 | PK2-W0190 | adr-metadata | out | 未编码「forbidden selector tag」的父谓词（adr-metadata）。 |
| O-00-1078 | PK2-W0191 | adr-metadata | out | 未编码「forbidden selector worktree」的父谓词（adr-metadata）。 |
| O-00-1079 | PK2-W0192 | adr-metadata | out | 未编码「forbidden selector ancestry」的父谓词（adr-metadata）。 |
| O-00-1080 | PK2-W0193 | adr-metadata | out | 未编码「forbidden selector Git」的父谓词（adr-metadata）。 |
| O-00-1081 | PK2-W0194 | package-boundary | out | 未编码「forbidden prior record or trusted-tuple inheritance」的父谓词（package-boundary）。 |
| O-00-1082 | PK2-W0195 | package-boundary | out | 未编码「forbidden selector Git data」的父谓词（package-boundary）。 |
| O-00-1083 | PK2-W0196 | package-boundary | out | 未编码「forbidden selector Git history」的父谓词（package-boundary）。 |
| O-00-1084 | PK2-W0197 | package-boundary | out | 未编码「verifier forbidden input read Git data」的父谓词（package-boundary）。 |
| O-00-1085 | PK2-W0198 | package-boundary | out | 未编码「verifier forbidden input read network resource」的父谓词（package-boundary）。 |
| O-00-1086 | PK2-W0199 | package-boundary | out | 未编码「verifier forbidden input read registry」的父谓词（package-boundary）。 |
| O-00-1087 | PK2-W0200 | package-boundary | out | 未编码「verifier forbidden input read base package」的父谓词（package-boundary）。 |
| O-00-1088 | PK2-W0201 | package-boundary | out | 未编码「verifier forbidden input read ancestor closure」的父谓词（package-boundary）。 |
| O-00-1089 | PK2-W0202 | package-boundary | out | 未编码「verifier forbidden input read sibling package」的父谓词（package-boundary）。 |
| O-00-1090 | PK2-W0203 | package-boundary | out | 未编码「verifier forbidden input read historical package」的父谓词（package-boundary）。 |
| O-00-1091 | PK2-W0204 | package-boundary | out | 未编码「verifier forbidden input read latest」的父谓词（package-boundary）。 |
| O-00-1092 | PK2-W0205 | package-boundary | out | 未编码「verifier forbidden input read current」的父谓词（package-boundary）。 |
| O-00-1093 | PK2-W0206 | package-boundary | out | 未编码「verifier forbidden input read filesystem discovery input」的父谓词（package-boundary）。 |

## Fixture verification

运行 `python3 -B spec/contract/reference_models/bp00_package_v1/test_bp00_package.py`。校验合成标签的存在与类型。父谓词、真实 source/current、合法读取、
持久或物理事务、fencing、runtime/Gate、C4–C7 与成熟度留待后继验收。
