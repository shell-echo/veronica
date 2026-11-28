# r36 bp02 identity/scope/classification/checkpoint limited C3 reference model

本页记录 CT388 对 bp02 identity/scope/classification/checkpoint 216 父的 limited C3 reference model：
CapabilityPortId 标识 opaque namespace 内的 semantic family；PortRevision 同 PortId 内 immutable
exact revision 且不 embed/select Profile；Profile 恰绑定一个 exact PortRevision 且不跨 revision
浮动；CPPR 是 Port/Profile 唯一 compound identity；ProfileSet 为显式有限 exact 集合；checkpoint 必须
current。不覆盖 216 父全部要求，也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、
C4–C7 或成熟度。

## Coverage（216 父逐项）

0 encoded / 40 partial / 176 out-of-scope。判据：encoded = 专用谓词；partial = 仅通用前置/部分检查；
out = 无代码路径；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-02-0001 | R5W-0001 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0002 | R5W-0002 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0003 | R5W-0003 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0004 | R5W-0004 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0005 | R5W-0005 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0006 | R5W-0006 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0007 | R5W-0007 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0008 | R5W-0008 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0009 | R5W-0009 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0010 | R5W-0010 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0011 | R5W-0011 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0012 | R5W-0012 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0013 | R5W-0013 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0014 | R5W-0014 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0015 | R5W-0015 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0016 | R5W-0016 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0017 | R5W-0017 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0018 | R5W-0018 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0019 | R5W-0019 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0020 | R5W-0020 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0021 | R5W-0021 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0022 | R5W-0022 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0023 | R5W-0023 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0024 | R5W-0024 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0025 | R5W-0025 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0026 | R5W-0026 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0027 | R5W-0027 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0028 | R5W-0028 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0029 | R5W-0029 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0030 | R5W-0030 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0031 | R5W-0031 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0032 | R5W-0032 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0033 | R5W-0033 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0034 | R5W-0034 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0035 | R5W-0035 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0036 | R5W-0036 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0037 | R5W-0037 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0038 | R5W-0038 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0039 | R5W-0039 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0040 | R5W-0040 | identity/scope/classification/checkpoint | partial | subset only |
| O-02-0041 | R5W-0041 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0042 | R5W-0042 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0043 | R5W-0043 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0044 | R5W-0044 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0045 | R5W-0045 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0046 | R5W-0046 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0047 | R5W-0047 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0048 | R5W-0048 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0049 | R5W-0049 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0050 | R5W-0050 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0051 | R5W-0051 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0052 | R5W-0052 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0053 | R5W-0053 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0054 | R5W-0054 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0055 | R5W-0055 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0056 | R5W-0056 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0057 | R5W-0057 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0058 | R5W-0058 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0059 | R5W-0059 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0060 | R5W-0060 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0061 | R5W-0061 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0062 | R5W-0062 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0063 | R5W-0063 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0064 | R5W-0064 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0065 | R5W-0065 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0066 | R5W-0066 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0067 | R5W-0067 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0068 | R5W-0068 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0069 | R5W-0069 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0070 | R5W-0070 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0071 | R5W-0071 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0072 | R5W-0072 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0073 | R5W-0073 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0074 | R5W-0074 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0075 | R5W-0075 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0076 | R5W-0076 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0077 | R5W-0077 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0078 | R5W-0078 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0079 | R5W-0079 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0080 | R5W-0080 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0081 | R5W-0081 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0082 | R5W-0082 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0083 | R5W-0083 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0084 | R5W-0084 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0085 | R5W-0085 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0086 | R5W-0086 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0087 | R5W-0087 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0088 | R5W-0088 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0089 | R5W-0089 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0090 | R5W-0090 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0091 | R5W-0091 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0092 | R5W-0092 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0093 | R5W-0093 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0094 | R5W-0094 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0095 | R5W-0095 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0096 | R5W-0096 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0097 | R5W-0097 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0098 | R5W-0098 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0099 | R5W-0099 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0100 | R5W-0100 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0101 | R5W-0101 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0102 | R5W-0102 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0103 | R5W-0103 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0104 | R5W-0104 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0105 | R5W-0105 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0106 | R5W-0106 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0107 | R5W-0107 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0108 | R5W-0108 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0109 | R5W-0109 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0110 | R5W-0110 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0111 | R5W-0111 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0112 | R5W-0112 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0113 | R5W-0113 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0114 | R5W-0114 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0115 | R5W-0115 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0116 | R5W-0116 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0117 | R5W-0117 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0118 | R5W-0118 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0119 | R5W-0119 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0120 | R5W-0120 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0121 | R5W-0121 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0122 | R5W-0122 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0123 | R5W-0123 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0124 | R5W-0124 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0125 | R5W-0125 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0126 | R5W-0126 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0127 | R5W-0127 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0128 | R5W-0128 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0129 | R5W-0129 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0130 | R5W-0130 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0131 | R5W-0131 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0132 | R5W-0132 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0133 | R5W-0133 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0134 | R5W-0134 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0135 | R5W-0135 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0136 | R5W-0136 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0137 | R5W-0137 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0138 | R5W-0138 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0139 | R5W-0139 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0140 | R5W-0140 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0141 | R5W-0141 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0142 | R5W-0142 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0143 | R5W-0143 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0144 | R5W-0144 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0145 | R5W-0145 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0146 | R5W-0146 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0147 | R5W-0147 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0148 | R5W-0148 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0149 | R5W-0149 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0150 | R5W-0150 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0151 | R5W-0151 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0152 | R5W-0152 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0153 | R5W-0153 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0154 | R5W-0154 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0155 | R5W-0155 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0156 | R5W-0156 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0157 | R5W-0157 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0158 | R5W-0158 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0159 | R5W-0159 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0160 | R5W-0160 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0161 | R5W-0161 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0162 | R5W-0162 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0163 | R5W-0163 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0164 | R5W-0164 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0165 | R5W-0165 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0166 | R5W-0166 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0167 | R5W-0167 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0168 | R5W-0168 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0169 | R5W-0169 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0170 | R5W-0170 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0171 | R5W-0171 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0172 | R5W-0172 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0173 | R5W-0173 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0762 | R5W-0714 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0763 | R5W-0715 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0764 | R5W-0716 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0765 | R5W-0717 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0766 | R5W-0718 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0767 | R5W-0719 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0768 | R5W-0720 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0769 | R5W-0721 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0770 | R5W-0722 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0771 | R5W-0723 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0772 | R5W-0724 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0773 | R5W-0725 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0774 | R5W-0726 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0775 | R5W-0727 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0776 | R5W-0728 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0777 | R5W-0729 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0778 | R5W-0730 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0779 | R5W-0731 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0780 | R5W-0732 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0781 | R5W-0733 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0782 | R5W-0734 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0783 | R5W-0735 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0784 | R5W-0736 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0785 | R5W-0737 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0786 | R5W-0738 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0787 | R5W-0739 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0788 | R5W-0740 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0789 | R5W-0741 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0790 | R5W-0742 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0791 | R5W-0743 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0792 | R5W-0744 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0793 | R5W-0745 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0794 | R5W-0746 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0795 | R5W-0747 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0796 | R5W-0748 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0799 | R5W-0751 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0800 | R5W-0752 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0801 | R5W-0753 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0802 | R5W-0754 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0933 | R5W-0885 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0934 | R5W-0886 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0935 | R5W-0887 | identity/scope/classification/checkpoint | out | not modeled |
| O-02-0936 | R5W-0888 | identity/scope/classification/checkpoint | out | not modeled |

## What the model checks (all shallow/partial)

- port：port_id/namespace 非空。
- revision：port_id/revision 非空且不得携带 profile。
- profile：profile_id/port_revision 非空。
- profile_set：显式、无重复。
- checkpoint：必须 current。

未编码：PortId/PortRevision 的 authority-issued 完整性、namespace 规则/reserved prefix、Profile 与
revision 的 1:1 约束、CPPR 的 compound identity 完整性、classification/checkpoint 的 current 证明、
CPPR 集合的 finite/exact 语义。

## Tests

test_bp02_identity.py 4 个 case：port/revision/profile、profile set、checkpoint、absent。
运行 python3 spec/contract/reference_models/bp02_identity_v1/test_bp02_identity.py → PASS 4 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；identity/checkpoint 是 fixture premise。
- 948 行 bp02 C3 全 open；216 父（0 encoded/40 partial）有本片子覆盖、176 父 out；本片未动 8,384 父；
  其余 6,982 父（48 bp02 provider + 6,934 其他域）仍 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
