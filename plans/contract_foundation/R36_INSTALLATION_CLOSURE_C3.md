# r36 installation closure/audit/review limited C3 reference model

本页记录 CT376 对 installation owner_closure 20 + audit_append 8 + review 8 = 36 父的 limited C3
reference model：每个 owner 在自身 closure 独立重验 delegation/material/claim/Lineage/BP03 current，
exact result 提交后 durable closure 且不可经 restart/reopen/restore/delete 逆转；Audit 只由
mandate-authorized audit producer append 精确 protected metadata，窄路径不创建 root/producer 权利、
transport receipt 不结 expected-audit、不改 seed；installation/allocation binding 是私有控制输入，
不是新 Kernel ID/type。不覆盖 36 父全部要求，也不声明真实 source/current、读取、持久事务、fencing、
runtime/Gate、C4–C7 或成熟度。

## Coverage（36 父逐项）

0 encoded / 27 partial / 9 out-of-scope。partial 表示只编码子集谓词；out 表示本参考模型未实现、
仍属 C3 缺口（9 父仍 open、待后继处置）；partial/out 均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| IN34-O050 | IW-W0050 | review | partial | flag premise only |
| IN34-O111 | IW-W0111 | owner_closure | partial | flag premise only |
| IN34-O112 | IW-W0112 | owner_closure | partial | flag premise only |
| IN34-O113 | IW-W0113 | owner_closure | partial | flag premise only |
| IN34-O114 | IW-W0114 | owner_closure | partial | flag premise only |
| IN34-O115 | IW-W0115 | owner_closure | partial | flag premise only |
| IN34-O116 | IW-W0116 | owner_closure | partial | flag premise only |
| IN34-O117 | IW-W0117 | owner_closure | partial | flag premise only |
| IN34-O118 | IW-W0118 | owner_closure | partial | flag premise only |
| IN34-O119 | IW-W0119 | owner_closure | partial | flag premise only |
| IN34-O120 | IW-W0120 | owner_closure | partial | flag premise only |
| IN34-O131 | IW-W0131 | owner_closure | partial | flag premise only |
| IN34-O132 | IW-W0132 | owner_closure | partial | flag premise only |
| IN34-O133 | IW-W0133 | owner_closure | partial | flag premise only |
| IN34-O134 | IW-W0134 | owner_closure | out | not modeled |
| IN34-O135 | IW-W0135 | owner_closure | out | not modeled |
| IN34-O136 | IW-W0136 | owner_closure | partial | flag premise only |
| IN34-O137 | IW-W0137 | owner_closure | partial | flag premise only |
| IN34-O138 | IW-W0138 | owner_closure | partial | flag premise only |
| IN34-O139 | IW-W0139 | owner_closure | out | not modeled |
| IN34-O140 | IW-W0140 | owner_closure | out | not modeled |
| IN34-O158 | IW-W0158 | audit_append | partial | flag premise only |
| IN34-O159 | IW-W0159 | audit_append | partial | flag premise only |
| IN34-O160 | IW-W0160 | audit_append | partial | flag premise only |
| IN34-O161 | IW-W0161 | audit_append | partial | flag premise only |
| IN34-O162 | IW-W0162 | audit_append | partial | flag premise only |
| IN34-O163 | IW-W0163 | audit_append | partial | flag premise only |
| IN34-O164 | IW-W0164 | audit_append | partial | flag premise only |
| IN34-O165 | IW-W0165 | audit_append | partial | flag premise only |
| IN34-O197 | IW-W0197 | review | partial | flag premise only |
| IN34-O198 | IW-W0198 | review | partial | flag premise only |
| IN34-O199 | IW-W0199 | review | out | not modeled |
| IN34-O200 | IW-W0200 | review | out | not modeled |
| IN34-O201 | IW-W0201 | review | out | not modeled |
| IN34-O202 | IW-W0202 | review | out | not modeled |
| IN34-O203 | IW-W0203 | review | out | not modeled |

## What the model actually encodes

- close：owner 限 Lineage/BP03；5 个 current 维非 None 且为真；result_committed/durable/reversible
  任一 None → absent-dimension；未提交/不可久/可逆 → 拒绝。
- audit_append：仅 Audit Append Authority；任意 flag 为 None → absent-dimension；
  authenticated/exact_metadata/lawful 必须为真；future_oad_required/creates_root/transport_receipt_only/
  changes_seed 任一为真拒绝；input 缺失 → handoff-incomplete。
- review：任意 flag 为 None → absent-dimension；binding_private 必须真；new_kernel_id/
  design_selected/adds_kernel_type 任一为真拒绝。

未编码：credentials/admission 移除、临时 product account 不成为 ordinary authority、closure 的
真实耐久存储、mandate-authorized producer 的认证路径、original lawful append/disclosure 规则、
实现/实际 commissioning 依赖与阶段分离。

## Tests

test_installation_closure.py 11 个 case：normal close/audit、stale/absent、committed/durable/
irreversible、unknown owner、audit authority、receipt/future OAD/root/seed、absent/unauthenticated、
review binding/kernel/design/type、None 三态、lawful/metadata、BP03 close。
运行 python3 spec/contract/reference_models/installation_closure_v1/test_installation_closure.py →
PASS 11 / FAILED 0；需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户
规则使用本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；owner/auditor/mandate 是 fixture premise。
- 214 行 installation C3 全 open；36 父中 27 父（0 encoded/27 partial）有本片子覆盖、9 父 out；本片未动 8,564 父；
  另 178 个 installation 父不在本片内（116 已由 seed/write/handoff 覆盖、52 未被任何 installation
  切片处置、10 为其它切片 out）；全 214 父中 71 个仍无任何模型覆盖（52+10+9 本片 out），8,386 个
  其他域父仍 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
