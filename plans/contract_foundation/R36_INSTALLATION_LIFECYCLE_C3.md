# r36 installation commissioning-lifecycle limited C3 reference model

本页记录 CT377 对 installation 剩余 52 父（actual_consumption 11、input_read 9、resume 9、recovery 7、
bp03_prepare 6、after_handoff 5、rotation 4、claim_terminal 1）的 limited C3 reference model：mandate
不授权 business effect；input 必须 exact 且内部服务身份非豁免；resume 限 same claim/payload/selected
owner results；changed partial inputs 需 lawful current recovery mandate；bp03_prepare 只经 mandate
合法窄路径核 committed Lineage result；handoff 后 commissioning credential 必须不可用；rotation 走
ordinary independently current governance；claim terminal 只记录 custody、不写 owner domain fact。
不覆盖 52 父全部要求，也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7
或成熟度。

## Coverage（52 父逐项）

0 encoded / 52 partial / 0 out-of-scope。partial 表示只编码子集谓词；partial/encoded 均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| IN34-O057 | IW-W0057 | input_read | partial | subset only |
| IN34-O058 | IW-W0058 | input_read | partial | subset only |
| IN34-O059 | IW-W0059 | input_read | partial | subset only |
| IN34-O060 | IW-W0060 | input_read | partial | subset only |
| IN34-O061 | IW-W0061 | input_read | partial | subset only |
| IN34-O062 | IW-W0062 | input_read | partial | subset only |
| IN34-O063 | IW-W0063 | input_read | partial | subset only |
| IN34-O064 | IW-W0064 | input_read | partial | subset only |
| IN34-O065 | IW-W0065 | input_read | partial | subset only |
| IN34-O068 | IW-W0068 | actual_consumption | partial | subset only |
| IN34-O097 | IW-W0097 | bp03_prepare | partial | subset only |
| IN34-O098 | IW-W0098 | bp03_prepare | partial | subset only |
| IN34-O099 | IW-W0099 | bp03_prepare | partial | subset only |
| IN34-O100 | IW-W0100 | bp03_prepare | partial | subset only |
| IN34-O101 | IW-W0101 | bp03_prepare | partial | subset only |
| IN34-O102 | IW-W0102 | bp03_prepare | partial | subset only |
| IN34-O141 | IW-W0141 | claim_terminal | partial | subset only |
| IN34-O154 | IW-W0154 | after_handoff | partial | subset only |
| IN34-O155 | IW-W0155 | after_handoff | partial | subset only |
| IN34-O156 | IW-W0156 | after_handoff | partial | subset only |
| IN34-O157 | IW-W0157 | after_handoff | partial | subset only |
| IN34-O166 | IW-W0166 | actual_consumption | partial | subset only |
| IN34-O167 | IW-W0167 | after_handoff | partial | subset only |
| IN34-O168 | IW-W0168 | actual_consumption | partial | subset only |
| IN34-O169 | IW-W0169 | actual_consumption | partial | subset only |
| IN34-O170 | IW-W0170 | actual_consumption | partial | subset only |
| IN34-O171 | IW-W0171 | resume | partial | subset only |
| IN34-O172 | IW-W0172 | resume | partial | subset only |
| IN34-O173 | IW-W0173 | resume | partial | subset only |
| IN34-O174 | IW-W0174 | resume | partial | subset only |
| IN34-O175 | IW-W0175 | resume | partial | subset only |
| IN34-O176 | IW-W0176 | resume | partial | subset only |
| IN34-O177 | IW-W0177 | resume | partial | subset only |
| IN34-O178 | IW-W0178 | resume | partial | subset only |
| IN34-O179 | IW-W0179 | resume | partial | subset only |
| IN34-O180 | IW-W0180 | rotation | partial | subset only |
| IN34-O181 | IW-W0181 | rotation | partial | subset only |
| IN34-O182 | IW-W0182 | rotation | partial | subset only |
| IN34-O183 | IW-W0183 | rotation | partial | subset only |
| IN34-O184 | IW-W0184 | recovery | partial | subset only |
| IN34-O185 | IW-W0185 | recovery | partial | subset only |
| IN34-O186 | IW-W0186 | recovery | partial | subset only |
| IN34-O187 | IW-W0187 | recovery | partial | subset only |
| IN34-O188 | IW-W0188 | recovery | partial | subset only |
| IN34-O189 | IW-W0189 | recovery | partial | subset only |
| IN34-O190 | IW-W0190 | recovery | partial | subset only |
| IN34-O191 | IW-W0191 | actual_consumption | partial | subset only |
| IN34-O192 | IW-W0192 | actual_consumption | partial | subset only |
| IN34-O193 | IW-W0193 | actual_consumption | partial | subset only |
| IN34-O194 | IW-W0194 | actual_consumption | partial | subset only |
| IN34-O195 | IW-W0195 | actual_consumption | partial | subset only |
| IN34-O196 | IW-W0196 | actual_consumption | partial | subset only |

## What the model actually encodes

- consume：business_effect 为真拒绝；None → absent。
- input_read：internal_service_bypass 为真拒绝；exact_inputs 必须为真。
- resume：same_claim/same_payload/selected_owner_results 任一假 → resume-not-scoped。
- recover：changed partial inputs 且无 current recovery mandate → 拒绝。
- bp03_prepare：lawful_input_path 与 committed_lineage_result 必须为真。
- after_handoff：commissioning credential 仍可用 → 拒绝。
- rotate：ordinary governance 必须 current。
- claim_terminal：custody record 必须存在；写 owner domain fact → 拒绝。

未编码：mandate/business effect 的真实语义、owner-local results 的独立来源、recovery mandate 的合法
current 证明、ordinary governance 路径、custody 的耐久记录。

## Tests

test_installation_lifecycle.py 12 个 case：normal paths、business effect、internal bypass、exact inputs、
resume scoped、recovery mandate、bp03 prepare lawful/committed、credential unusable、rotation current、
claim terminal custody、absent dimensions、recover-mandate/resume-scopes。
运行 python3 spec/contract/reference_models/installation_lifecycle_v1/test_installation_lifecycle.py →
PASS 12 / FAILED 0；需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户
规则使用本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；mandate/owner/credential 是 fixture premise。
- 214 行 installation C3 全 open；52 父（0 encoded/52 partial）有本片子覆盖；本片未动 8,548 父；
  另 162 个 installation 父不在本片内（已由 seed/write/handoff/closure 覆盖，或为 out）；全 214 父中
  19 个 out 仍无任何模型覆盖（seed 2 + write 7 + handoff 1 + closure 9），8,386 个其他域父仍 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
