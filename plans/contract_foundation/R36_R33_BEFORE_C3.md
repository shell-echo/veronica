# r36 r33 Provisioning before-prepare limited C3 reference model

本页记录 CT371 对 r33 Provisioning before-prepare 47 父的 limited C3 reference model：first trust 必须在
既有 BP03 authorization context 内；prior roots 先于 target source-trust/read-policy binding；producer
分配不建立新 installation identity/governance authority；actor 必须由 Lineage 认证且不可被
provider subject/certificate name/process identity/service label 替代；write permit 绑定 actor+exact
operation 且 current；authentication 不自动授 write；provenance 终止于独立先存输入、不递归 target、
缺根 unresolved。不覆盖 47 父全部要求，也不声明真实 source/current、读取、持久事务、fencing、
runtime/Gate、C4–C7 或成熟度。

## Coverage（47 父逐项）

18 encoded / 10 partial / 19 out-of-scope。partial 表示只编码子集谓词；out 表示未实现，仍属 C3 缺口。

| parent | work | phase | status |
|---|---|---|---|
| OP33-O001 | RP-W0001 | before-prepare | encoded |
| OP33-O002 | RP-W0002 | before-prepare | encoded |
| OP33-O003 | RP-W0003 | before-prepare | encoded |
| OP33-O029 | RP-W0029 | before-prepare | encoded |
| OP33-O030 | RP-W0030 | before-prepare | partial |
| OP33-O031 | RP-W0031 | before-prepare | encoded |
| OP33-O032 | RP-W0032 | before-prepare | partial |
| OP33-O033 | RP-W0033 | before-prepare | out |
| OP33-O034 | RP-W0034 | before-prepare | out |
| OP33-O035 | RP-W0035 | before-prepare | encoded |
| OP33-O036 | RP-W0036 | before-prepare | encoded |
| OP33-O037 | RP-W0037 | before-prepare | encoded |
| OP33-O038 | RP-W0038 | before-prepare | encoded |
| OP33-O039 | RP-W0039 | before-prepare | encoded |
| OP33-O040 | RP-W0040 | before-prepare | encoded |
| OP33-O041 | RP-W0041 | before-prepare | encoded |
| OP33-O042 | RP-W0042 | before-prepare | encoded |
| OP33-O043 | RP-W0043 | before-prepare | partial |
| OP33-O044 | RP-W0044 | before-prepare | encoded |
| OP33-O045 | RP-W0045 | before-prepare | out |
| OP33-O046 | RP-W0046 | before-prepare | out |
| OP33-O047 | RP-W0047 | before-prepare | out |
| OP33-O048 | RP-W0048 | before-prepare | out |
| OP33-O049 | RP-W0049 | before-prepare | out |
| OP33-O050 | RP-W0050 | before-prepare | out |
| OP33-O051 | RP-W0051 | before-prepare | out |
| OP33-O052 | RP-W0052 | before-prepare | out |
| OP33-O053 | RP-W0053 | before-prepare | out |
| OP33-O054 | RP-W0054 | before-prepare | out |
| OP33-O055 | RP-W0055 | before-prepare | out |
| OP33-O056 | RP-W0056 | before-prepare | out |
| OP33-O057 | RP-W0057 | before-prepare | out |
| OP33-O058 | RP-W0058 | before-prepare | out |
| OP33-O059 | RP-W0059 | before-prepare | out |
| OP33-O060 | RP-W0060 | before-prepare | out |
| OP33-O061 | RP-W0061 | before-prepare | out |
| OP33-O080 | RP-W0080 | before-prepare | partial |
| OP33-O081 | RP-W0081 | before-prepare | partial |
| OP33-O082 | RP-W0082 | before-prepare | encoded |
| OP33-O083 | RP-W0083 | before-prepare | encoded |
| OP33-O084 | RP-W0084 | before-prepare | encoded |
| OP33-O085 | RP-W0085 | before-prepare | encoded |
| OP33-O086 | RP-W0086 | before-prepare | partial |
| OP33-O087 | RP-W0087 | before-prepare | partial |
| OP33-O088 | RP-W0088 | before-prepare | partial |
| OP33-O089 | RP-W0089 | before-prepare | partial |
| OP33-O090 | RP-W0090 | before-prepare | partial |

## What the model actually encodes

- admit_actor(actor, canonical, lineage_current, source)：source 必须 Lineage；actor 必须等于 canonical。
- grant_write(actor, operation, permit_current, source)：source 必须 BP03；actor 必须已认证。
- check_write(...)：authentication_only → auth-does-not-grant-write；actor/operation 缺失 → unknown；
  permit 不等 → stale-permit；target_binding_first → target-binding-before-roots。
- first_trust(authorization_present, target_binding_first)：无授权 → unknown-authorization；target 先于
  roots → target-binding-before-roots。
- allocate_producer(new_installation_identity)：true → producer-new-identity。
- provenance(chain, target_used)：空链 → unresolved-root；target 递归 → target-recursion。

未编码（out）：canonical identity/product lineage 显式、source/material/current/revocation/disclosure 由
原 owner 供给、required input reads 合法准入、proposal 精确绑定、idempotency/absence/predecessor、
wildcard 禁止、proposal 不自选 authority/currentness、prior governance roots 发行准入。

## Tests

test_provisioning_before.py 11 个 case：normal write、authentication no write、unknown actor、stale
permit、target before roots、actor substitution、non-Lineage actor、non-BP03 permit、first trust
authorization、producer new identity、provenance root/recursion。
运行 python3 spec/contract/reference_models/provisioning_before_v1/test_provisioning_before.py →
PASS 11 / FAILED 0；需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户
规则使用本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；Lineage/BP03 认证与授权是 fixture premise，不由模型认证。
- 8,600 父的 C3 全 open；47 父中 28 父（18 encoded/10 partial）有本片子覆盖、19 父 out；本片未动
  8,553 父；CT368–CT371 共 155 父，其余 8,445 父仍 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
