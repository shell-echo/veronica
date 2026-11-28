# r36 installation handoff/handoff-read limited C3 reference model

本页记录 CT375 对 installation handoff 17 + handoff_read 15 = 32 父的 limited C3 reference model：
consumer 必须独立核 Lineage/BP03 exact current committed result、各自 durable local closure、
matching terminal claim、publication 与 expected-audit 逐项收敛后才普通使用 roots；每个 owner 在
自身 handoff/handoff_read 边界独立重验 delegation/material/claim/Lineage/BP03 current；final-read
只允许 mandate 指定 read-only recipient 与精确 representation，不赋 write 或 general read。不覆盖
32 父全部要求，也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或
成熟度。

## Coverage（32 父逐项）

3 encoded / 28 partial / 1 out-of-scope。partial 表示只编码子集谓词；partial/encoded/out 均未关闭；
out 表示本参考模型未实现。

| parent | work | phase | status | note |
|---|---|---|---|---|
| IN34-O121 | IW-W0121 | handoff_read | partial | flag premise only |
| IN34-O122 | IW-W0122 | handoff_read | partial | flag premise only |
| IN34-O123 | IW-W0123 | handoff_read | partial | flag premise only |
| IN34-O124 | IW-W0124 | handoff_read | partial | flag premise only |
| IN34-O125 | IW-W0125 | handoff_read | partial | flag premise only |
| IN34-O126 | IW-W0126 | handoff_read | partial | flag premise only |
| IN34-O127 | IW-W0127 | handoff_read | partial | flag premise only |
| IN34-O128 | IW-W0128 | handoff_read | partial | flag premise only |
| IN34-O129 | IW-W0129 | handoff_read | partial | flag premise only |
| IN34-O130 | IW-W0130 | handoff_read | partial | flag premise only |
| IN34-O142 | IW-W0142 | handoff | partial | flag premise only |
| IN34-O143 | IW-W0143 | handoff | partial | flag premise only |
| IN34-O144 | IW-W0144 | handoff | partial | flag premise only |
| IN34-O145 | IW-W0145 | handoff | partial | flag premise only |
| IN34-O146 | IW-W0146 | handoff | partial | flag premise only |
| IN34-O147 | IW-W0147 | handoff | partial | flag premise only |
| IN34-O148 | IW-W0148 | handoff | partial | flag premise only |
| IN34-O149 | IW-W0149 | handoff_read | encoded | exact recipient/representation |
| IN34-O150 | IW-W0150 | handoff_read | encoded | exact representation |
| IN34-O151 | IW-W0151 | handoff_read | out | not modeled |
| IN34-O152 | IW-W0152 | handoff_read | partial | final-read path only; closure interaction not modeled |
| IN34-O153 | IW-W0153 | handoff_read | encoded | read-only privilege |
| IN34-O205 | IW-W0205 | handoff | partial | flag premise only |
| IN34-O206 | IW-W0206 | handoff | partial | flag premise only |
| IN34-O207 | IW-W0207 | handoff | partial | flag premise only |
| IN34-O208 | IW-W0208 | handoff | partial | flag premise only |
| IN34-O209 | IW-W0209 | handoff | partial | flag premise only |
| IN34-O210 | IW-W0210 | handoff | partial | flag premise only |
| IN34-O211 | IW-W0211 | handoff | partial | flag premise only |
| IN34-O212 | IW-W0212 | handoff | partial | flag premise only |
| IN34-O213 | IW-W0213 | handoff | partial | flag premise only |
| IN34-O214 | IW-W0214 | handoff | partial | flag premise only |

## What the model actually encodes

- consume：consumer 必须等于 expected；lineage/bp03 current、lineage/bp03 closure、claim、
  publication 全为真；audits 必须是全真非空列表（空列表按 unknown 处理）；None → unknown-handoff，
  false → handoff-not-converged。这些是 flag premise，exact result/claim 身份比较未编码。
- revalidate：owner 仅 Lineage/BP03；boundary ∈ handoff/handoff_read；5 个 current 维非 None 且
  必须为真；返回 digest 绑定 owner+boundary+5 维输入。
- final_read：recipient 精确、representation 精确非空、privilege 必须为 read。

未编码：old observation / signed historic receipt / cached claim 的结构拒斥、ordinary-use 门禁、
mandate 指定 recipient 的 current 证明、durable closure 的真实耐久性、expected-audit obligation
的逐项来源；matching terminal claim 的身份匹配与 exact committed result 的身份比较属 fixture
premise（member11:257 允许，但不由模型认证）。

## Tests

test_installation_handoff.py 8 个 case：normal consume、wrong consumer、7 类 single-fault、unknown
handoff、revalidate boundary/current、revalidate stale/absent、final-read recipient/representation、
final-read only read。
运行 python3 spec/contract/reference_models/installation_handoff_v1/test_installation_handoff.py →
PASS 8 / FAILED 0；需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户
规则使用本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；consumer/owner/mandate 是 fixture premise。
- 214 行 installation C3 全 open；32 父中 31 父（3 encoded/28 partial）有本片模型覆盖、1 父 out；本片未动 8,568 父；另 182 个
  installation 父不在本片内（85 已由 seed/write 切片覆盖、88 未被任何 installation 切片处置、9 为
  其它切片 out）；全 214 父中 98 个仍无任何模型覆盖（88+9+本片 1 个 out），8,386 个其他域父仍 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
