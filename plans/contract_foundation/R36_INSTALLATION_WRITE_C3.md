# r36 installation initial-write limited C3 reference model

本页记录 CT373 对 installation 的 lineage_write 15 + bp03_write 13 = 28 父的 limited C3 reference
model：只允许 Lineage 发初始 identity、只允许 BP03 在 mandate 指定 actions/scopes 内发初始 policy；
每个 owner 只在自身本地事务提交自身 staged fact，不跨 owner、不标他人 done；staged facts 不 eligible
for ordinary operations；revalidate 外部 delegation/material/claim continuity。不覆盖 28 父全部要求，
也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（28 父逐项）

2 encoded / 22 partial / 4 out-of-scope。partial 表示只编码子集谓词；partial/encoded/out 均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| IN34-O053 | IW-W0053 | lineage_write | encoded | identity Lineage-only |
| IN34-O054 | IW-W0054 | bp03_write | partial | actions subset; scopes subset added; scope semantics partial |
| IN34-O080 | IW-W0080 | lineage_write | partial | generic local-commit slot; identity fact not distinguished |
| IN34-O081 | IW-W0081 | lineage_write | partial | generic slot; source binding not distinguished |
| IN34-O082 | IW-W0082 | lineage_write | partial | generic slot; result not distinguished |
| IN34-O083 | IW-W0083 | lineage_write | partial | generic slot; current slot not distinguished |
| IN34-O084 | IW-W0084 | lineage_write | partial | generic slot; claim consumption not distinguished |
| IN34-O085 | IW-W0085 | lineage_write | out | not modeled |
| IN34-O086 | IW-W0086 | lineage_write | out | not modeled |
| IN34-O087 | IW-W0087 | bp03_write | partial | policy commit partial |
| IN34-O088 | IW-W0088 | bp03_write | partial | claim comparison partial |
| IN34-O089 | IW-W0089 | bp03_write | partial | current comparison partial |
| IN34-O090 | IW-W0090 | bp03_write | partial | named claim substep partial |
| IN34-O091 | IW-W0091 | bp03_write | out | not modeled |
| IN34-O092 | IW-W0092 | bp03_write | out | not modeled |
| IN34-O093 | IW-W0093 | lineage_write | partial | provenance not modeled |
| IN34-O094 | IW-W0094 | lineage_write | partial | material provenance not modeled |
| IN34-O095 | IW-W0095 | lineage_write | partial | staged_only flag echoed; staged set not modeled |
| IN34-O096 | IW-W0096 | lineage_write | partial | local-not-global tx not modeled |
| IN34-O103 | IW-W0103 | bp03_write | encoded | BP03 cannot mark others done |
| IN34-O104 | IW-W0104 | lineage_write | partial | 3-flag revalidate; owner write boundary not modeled |
| IN34-O105 | IW-W0105 | lineage_write | partial | 3-flag revalidate; material binding partial |
| IN34-O106 | IW-W0106 | lineage_write | partial | 3-flag revalidate; claim continuity partial |
| IN34-O107 | IW-W0107 | bp03_write | partial | 3-flag revalidate |
| IN34-O108 | IW-W0108 | bp03_write | partial | material binding partial |
| IN34-O109 | IW-W0109 | bp03_write | partial | claim continuity partial |
| IN34-O110 | IW-W0110 | bp03_write | partial | Lineage facts partial |
| IN34-O204 | IW-W0204 | bp03_write | partial | immutable result partial |

## What the model actually encodes

- mandate(installation, authority, scopes)：falsy 拒绝；同一 installation 不可重复 mandate。
- initial_identity：仅 Lineage；mandate 必须存在；canonical/current 非空。
- initial_policy：仅 BP03；actions/scopes 非空且都必须是 mandate scopes 子集；否则 policy-widening。
- local_commit：owner 仅 Lineage/BP03；kind 白名单 lineage/bp03；mandate 必须存在；BP03 不得标
  lineage/audit done；kind 与 owner 匹配；同 key 冲突拒绝。
- ordinary_use：staged-only 拒绝。
- revalidate：delegation/material/claim 任一 None → absent；任一 false → stale/claim-discontinuity。

未编码：耐久 publication/expected-audit obligation、delegation/material provenance、local-not-global
transaction、逐 named claim substep、immutable committed result 的完整语义。

## Tests

test_installation_write.py 16 个 case：normal、identity Lineage-only、policy BP03-only、policy widening、
unknown mandate、absent dimensions、mandate conflict、cross-owner、BP03 marks other done、Lineage
audit kind、unknown kind、commit without mandate、scopes outside mandate、commit conflict、staged not
ordinary、revalidate dims。
运行 python3 spec/contract/reference_models/installation_write_v1/test_installation_write.py →
PASS 16 / FAILED 0；需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户
规则使用本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；external commissioning mandate/Lineage/BP03 是 fixture premise。
- 214 行 installation C3 全 open；28 父中 24 父（2 encoded/22 partial）有本片子覆盖、4 父 out；本片
  未动 8,572 父；其余 186 个 installation 父与 8,386 个其他域父仍 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
