# r36 installation before-seed limited C3 reference model

本页记录 CT374 对 installation before_seed 66 父的 limited C3 reference model：唯一 fresh installation、
external authority designation（repo ownership/key possession/provider admin/self-signed 不提供
delegation）、20 维 mandate 由 Lineage 与 BP03 各自独立核验且缺失非 wildcard、one-use claim/seed
真正未初始化。不覆盖 66 父全部要求，也不声明真实 source/current、读取、持久事务、fencing、
runtime/Gate、C4–C7 或成熟度。

## Coverage（66 父逐项）

42 encoded / 22 partial / 2 out-of-scope。partial 表示只编码子集谓词；partial/encoded/out 均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| IN34-O001 | IW-W0001 | before_seed | partial | subset only |
| IN34-O002 | IW-W0002 | before_seed | out | not modeled |
| IN34-O003 | IW-W0003 | before_seed | partial | subset only |
| IN34-O004 | IW-W0004 | before_seed | partial | subset only |
| IN34-O005 | IW-W0005 | before_seed | encoded | delegation blacklist |
| IN34-O006 | IW-W0006 | before_seed | encoded | delegation blacklist |
| IN34-O007 | IW-W0007 | before_seed | out | not modeled |
| IN34-O008 | IW-W0008 | before_seed | encoded | exact mandate dim |
| IN34-O009 | IW-W0009 | before_seed | encoded | exact mandate dim |
| IN34-O010 | IW-W0010 | before_seed | encoded | exact mandate dim |
| IN34-O011 | IW-W0011 | before_seed | encoded | exact mandate dim |
| IN34-O012 | IW-W0012 | before_seed | encoded | exact mandate dim |
| IN34-O013 | IW-W0013 | before_seed | encoded | exact mandate dim |
| IN34-O014 | IW-W0014 | before_seed | encoded | exact mandate dim |
| IN34-O015 | IW-W0015 | before_seed | encoded | exact mandate dim |
| IN34-O016 | IW-W0016 | before_seed | encoded | exact mandate dim |
| IN34-O017 | IW-W0017 | before_seed | encoded | exact mandate dim |
| IN34-O018 | IW-W0018 | before_seed | encoded | exact mandate dim |
| IN34-O019 | IW-W0019 | before_seed | encoded | exact mandate dim |
| IN34-O020 | IW-W0020 | before_seed | encoded | exact mandate dim |
| IN34-O021 | IW-W0021 | before_seed | encoded | exact mandate dim |
| IN34-O022 | IW-W0022 | before_seed | encoded | exact mandate dim |
| IN34-O023 | IW-W0023 | before_seed | encoded | exact mandate dim |
| IN34-O024 | IW-W0024 | before_seed | encoded | exact mandate dim |
| IN34-O025 | IW-W0025 | before_seed | encoded | exact mandate dim |
| IN34-O026 | IW-W0026 | before_seed | encoded | exact mandate dim |
| IN34-O027 | IW-W0027 | before_seed | encoded | exact mandate dim |
| IN34-O028 | IW-W0028 | before_seed | encoded | exact mandate dim |
| IN34-O029 | IW-W0029 | before_seed | encoded | exact mandate dim |
| IN34-O030 | IW-W0030 | before_seed | encoded | exact mandate dim |
| IN34-O031 | IW-W0031 | before_seed | encoded | exact mandate dim |
| IN34-O032 | IW-W0032 | before_seed | encoded | exact mandate dim |
| IN34-O033 | IW-W0033 | before_seed | encoded | exact mandate dim |
| IN34-O034 | IW-W0034 | before_seed | encoded | exact mandate dim |
| IN34-O035 | IW-W0035 | before_seed | encoded | exact mandate dim |
| IN34-O036 | IW-W0036 | before_seed | encoded | exact mandate dim |
| IN34-O037 | IW-W0037 | before_seed | encoded | exact mandate dim |
| IN34-O038 | IW-W0038 | before_seed | encoded | exact mandate dim |
| IN34-O039 | IW-W0039 | before_seed | encoded | exact mandate dim |
| IN34-O040 | IW-W0040 | before_seed | encoded | exact mandate dim |
| IN34-O041 | IW-W0041 | before_seed | encoded | exact mandate dim |
| IN34-O042 | IW-W0042 | before_seed | encoded | exact mandate dim |
| IN34-O043 | IW-W0043 | before_seed | encoded | exact mandate dim |
| IN34-O044 | IW-W0044 | before_seed | encoded | exact mandate dim |
| IN34-O045 | IW-W0045 | before_seed | encoded | exact mandate dim |
| IN34-O046 | IW-W0046 | before_seed | encoded | exact mandate dim |
| IN34-O047 | IW-W0047 | before_seed | encoded | exact mandate dim |
| IN34-O048 | IW-W0048 | before_seed | partial | subset only |
| IN34-O049 | IW-W0049 | before_seed | partial | subset only |
| IN34-O051 | IW-W0051 | before_seed | partial | subset only |
| IN34-O052 | IW-W0052 | before_seed | partial | subset only |
| IN34-O055 | IW-W0055 | before_seed | partial | subset only |
| IN34-O056 | IW-W0056 | before_seed | partial | subset only |
| IN34-O066 | IW-W0066 | before_seed | partial | subset only |
| IN34-O067 | IW-W0067 | before_seed | partial | subset only |
| IN34-O069 | IW-W0069 | before_seed | partial | subset only |
| IN34-O070 | IW-W0070 | before_seed | partial | subset only |
| IN34-O071 | IW-W0071 | before_seed | partial | subset only |
| IN34-O072 | IW-W0072 | before_seed | partial | subset only |
| IN34-O073 | IW-W0073 | before_seed | partial | subset only |
| IN34-O074 | IW-W0074 | before_seed | partial | subset only |
| IN34-O075 | IW-W0075 | before_seed | partial | subset only |
| IN34-O076 | IW-W0076 | before_seed | partial | subset only |
| IN34-O077 | IW-W0077 | before_seed | partial | subset only |
| IN34-O078 | IW-W0078 | before_seed | partial | subset only |
| IN34-O079 | IW-W0079 | before_seed | partial | subset only |

## What the model actually encodes

- designate：authority 非空；repo-ownership/installation-access/env/path/key-possession/provider-admin/
  self-signed 不提供 delegation；必须独立于 target。
- one_installation(count)：必须恰为 1。
- bind(dimensions)：20 维必须存在且非 wildcard；已绑定后不同值 → mandate-conflict。
- check(owner, dimensions)：与已绑定 mandate 逐维比较，错配 → dimension-mismatch。
- claim(owner, claim_id, payload)：同 owner/claim 同 payload 幂等，不同 payload claim-conflict。
- seed：authority 必须已 designate、claim 存在且 payload 匹配、truly_uninitialized、同 (owner, claim)
  只能消费一次。

未编码：claim 的 durable custody、truly-uninitialized 的独立证据、restored/restricted 分支、每 owner
named substep 的独立消费、不造其它 owner 事实、installation 计数与 seed 组合。

## Tests

test_installation_seed.py 13 个 case：normal、no delegation、independent designation、missing dimension、
mismatch、check authority/mandate、unknown owner、one installation、claim one-use/conflict、seed
claim/authority/uninitialized、authority conflict。
运行 python3 spec/contract/reference_models/installation_seed_v1/test_installation_seed.py →
PASS 13 / FAILED 0；需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户
规则使用本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；external authority/delegation/custody 是 fixture premise。
- 214 行 installation C3 全 open；66 父中 64 父（42 encoded/22 partial）有本片子覆盖、2 父 out；本片
  未动 8,534 父；其余 148 个 installation 父与 8,386 个其他域父仍 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
