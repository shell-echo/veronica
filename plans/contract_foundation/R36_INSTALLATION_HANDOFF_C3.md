# r36 installation handoff/handoff-read limited C3 reference model

本页记录 CT375 对 installation handoff 17 + handoff_read 15 = 32 父的 limited C3 reference model：
consumer 必须独立核 Lineage/BP03 exact current committed result、durable local closure、matching
terminal claim、publication 与 expected-audit 收敛后才普通使用 roots；每个 owner 在自身 handoff/
handoff_read 独立重验 delegation/material/claim/Lineage/BP03 current；final-read 只允许 mandate 指定
read-only recipient 与精确 representation，不赋 write 或 general read。不覆盖 32 父全部要求，也不
声明真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（32 父逐项）

10 encoded / 22 partial / 0 out-of-scope。partial 表示只编码子集谓词；partial/encoded 均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| IN34-O121 | IW-W0121 | handoff_read | partial | subset only |
| IN34-O122 | IW-W0122 | handoff_read | partial | subset only |
| IN34-O123 | IW-W0123 | handoff_read | partial | subset only |
| IN34-O124 | IW-W0124 | handoff_read | partial | subset only |
| IN34-O125 | IW-W0125 | handoff_read | partial | subset only |
| IN34-O126 | IW-W0126 | handoff_read | partial | subset only |
| IN34-O127 | IW-W0127 | handoff_read | partial | subset only |
| IN34-O128 | IW-W0128 | handoff_read | partial | subset only |
| IN34-O129 | IW-W0129 | handoff_read | partial | subset only |
| IN34-O130 | IW-W0130 | handoff_read | partial | subset only |
| IN34-O142 | IW-W0142 | handoff | encoded | predicate encoded |
| IN34-O143 | IW-W0143 | handoff | encoded | predicate encoded |
| IN34-O144 | IW-W0144 | handoff | encoded | predicate encoded |
| IN34-O145 | IW-W0145 | handoff | encoded | predicate encoded |
| IN34-O146 | IW-W0146 | handoff | encoded | predicate encoded |
| IN34-O147 | IW-W0147 | handoff | encoded | predicate encoded |
| IN34-O148 | IW-W0148 | handoff | encoded | predicate encoded |
| IN34-O149 | IW-W0149 | handoff_read | encoded | predicate encoded |
| IN34-O150 | IW-W0150 | handoff_read | encoded | predicate encoded |
| IN34-O151 | IW-W0151 | handoff_read | partial | subset only |
| IN34-O152 | IW-W0152 | handoff_read | partial | subset only |
| IN34-O153 | IW-W0153 | handoff_read | encoded | predicate encoded |
| IN34-O205 | IW-W0205 | handoff | partial | subset only |
| IN34-O206 | IW-W0206 | handoff | partial | subset only |
| IN34-O207 | IW-W0207 | handoff | partial | subset only |
| IN34-O208 | IW-W0208 | handoff | partial | subset only |
| IN34-O209 | IW-W0209 | handoff | partial | subset only |
| IN34-O210 | IW-W0210 | handoff | partial | subset only |
| IN34-O211 | IW-W0211 | handoff | partial | subset only |
| IN34-O212 | IW-W0212 | handoff | partial | subset only |
| IN34-O213 | IW-W0213 | handoff | partial | subset only |
| IN34-O214 | IW-W0214 | handoff | partial | subset only |

## What the model actually encodes

- consume：consumer 必须等于 expected；lineage/bp03 current、closure、claim、publication、audits
  全为真才返回 digest；None → unknown-handoff，false → handoff-not-converged。
- revalidate：owner 仅 Lineage/BP03；5 个 current 维任一 None → absent，false → stale-current。
- final_read：recipient 精确、representation 精确、write/general-read 拒绝。

未编码：owner 各自 write/handoff 边界的独立重验路径、durable closure 的真实耐久性、expected-audit
obligation 的逐项收敛、mandate admission 的 current 证明。

## Tests

test_installation_handoff.py 8 个 case：normal consume、wrong consumer、stale handoff、unknown
handoff、revalidate all current、revalidate stale/absent、final-read recipient/representation、
final-read no write/general。
运行 python3 spec/contract/reference_models/installation_handoff_v1/test_installation_handoff.py →
PASS 8 / FAILED 0；需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户
规则使用本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；consumer/owner/mandate 是 fixture premise。
- 214 行 installation C3 全 open；32 父中 32 父（10 encoded/22 partial）有本片子覆盖；本片未动
  8,568 父；其余 88 个 installation 父与 8,386 个其他域父仍 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
