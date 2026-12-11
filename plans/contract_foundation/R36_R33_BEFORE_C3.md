# r36 r33 Provisioning before-prepare limited C3 reference model

本页记录 CT371 对 r33 Provisioning before-prepare 47 父的 limited C3 reference model：first trust 必须在
既有 BP03 authorization context 内且 actor 已由 Lineage 认证；prior roots 先于 target binding；producer
分配不建立新 installation identity/governance authority；actor 不可被 provider subject/certificate
name/process identity/service label 替代；write permit 绑定 actor+exact operation 且 current；
authentication 不授 write；provenance 终止于独立先存输入、不递归 target OAD/binding、缺根 unresolved。
不覆盖 47 父全部要求，也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7
或成熟度。

## Coverage（47 父逐项）

14 encoded / 7 partial / 26 out-of-scope。partial/encoded/out 均未关闭；out 表示本参考模型未实现。

| parent | work | phase | status | note |
|---|---|---|---|---|
| OP33-O001 | RP-W0001 | before-prepare | encoded | first_trust requires actor+BP03 source |
| OP33-O002 | RP-W0002 | before-prepare | encoded | target before roots rejected |
| OP33-O003 | RP-W0003 | before-prepare | partial | only new-identity half; governance authority not modeled |
| OP33-O029 | RP-W0029 | before-prepare | encoded | actor must be admitted |
| OP33-O030 | RP-W0030 | before-prepare | out | not modeled |
| OP33-O031 | RP-W0031 | before-prepare | encoded | Lineage-only label; current validity not modeled |
| OP33-O032 | RP-W0032 | before-prepare | out | not modeled |
| OP33-O033 | RP-W0033 | before-prepare | out | not modeled |
| OP33-O034 | RP-W0034 | before-prepare | out | not modeled |
| OP33-O035 | RP-W0035 | before-prepare | encoded | actor==canonical (provider subject) |
| OP33-O036 | RP-W0036 | before-prepare | encoded | actor==canonical (certificate name) |
| OP33-O037 | RP-W0037 | before-prepare | encoded | actor==canonical (process identity) |
| OP33-O038 | RP-W0038 | before-prepare | encoded | actor==canonical (service label) |
| OP33-O039 | RP-W0039 | before-prepare | encoded | permit bound to actor |
| OP33-O040 | RP-W0040 | before-prepare | encoded | permit bound to operation |
| OP33-O041 | RP-W0041 | before-prepare | partial | permit current equality only; current/revocation/epoch not modeled |
| OP33-O042 | RP-W0042 | before-prepare | encoded | authorization before target |
| OP33-O043 | RP-W0043 | before-prepare | out | not modeled |
| OP33-O044 | RP-W0044 | before-prepare | encoded | authentication_only rejected |
| OP33-O045 | RP-W0045 | before-prepare | out | not modeled |
| OP33-O046 | RP-W0046 | before-prepare | out | not modeled |
| OP33-O047 | RP-W0047 | before-prepare | out | not modeled |
| OP33-O048 | RP-W0048 | before-prepare | out | not modeled |
| OP33-O049 | RP-W0049 | before-prepare | out | not modeled |
| OP33-O050 | RP-W0050 | before-prepare | out | not modeled |
| OP33-O051 | RP-W0051 | before-prepare | out | not modeled |
| OP33-O052 | RP-W0052 | before-prepare | out | not modeled |
| OP33-O053 | RP-W0053 | before-prepare | out | not modeled |
| OP33-O054 | RP-W0054 | before-prepare | out | not modeled |
| OP33-O055 | RP-W0055 | before-prepare | out | not modeled |
| OP33-O056 | RP-W0056 | before-prepare | out | not modeled |
| OP33-O057 | RP-W0057 | before-prepare | out | not modeled |
| OP33-O058 | RP-W0058 | before-prepare | out | not modeled |
| OP33-O059 | RP-W0059 | before-prepare | out | not modeled |
| OP33-O060 | RP-W0060 | before-prepare | out | not modeled |
| OP33-O061 | RP-W0061 | before-prepare | out | not modeled |
| OP33-O080 | RP-W0080 | before-prepare | partial | Lineage/BP03 source label only |
| OP33-O081 | RP-W0081 | before-prepare | partial | authorization bool only |
| OP33-O082 | RP-W0082 | before-prepare | partial | non-empty chain only; independence not enforceable |
| OP33-O083 | RP-W0083 | before-prepare | encoded | target_oad flag rejected |
| OP33-O084 | RP-W0084 | before-prepare | encoded | target_binding flag rejected |
| OP33-O085 | RP-W0085 | before-prepare | partial | empty chain only; root set not modeled |
| OP33-O086 | RP-W0086 | before-prepare | partial | empty chain rejected; root set not modeled |
| OP33-O087 | RP-W0087 | before-prepare | out | not modeled |
| OP33-O088 | RP-W0088 | before-prepare | out | not modeled |
| OP33-O089 | RP-W0089 | before-prepare | out | not modeled |
| OP33-O090 | RP-W0090 | before-prepare | out | not modeled |

## What the model actually encodes

- admit_actor：Lineage-only；actor==canonical；falsy actor/canonical 拒绝 absent-dimension。
- grant_write：BP03-only；permit 绑定 actor+operation；同 key 不同值 permit-conflict；falsy 拒绝。
- check_write：authentication_only、unknown actor/operation、stale-permit、target-binding-before-roots。
- 四个入口 falsy actor/canonical/operation/permit → absent-dimension。
- first_trust：actor 已认证、authorization 来自 BP03、authorization_present、target 不先于 roots。
- allocate_producer：新 installation identity 拒绝。
- provenance：空链 unresolved-root；target_oad/target_binding 任一使用 → target-recursion。

未编码：canonical identity/product lineage 显式、source/material/current/revocation/disclosure 原 owner
供给、required input reads、proposal 精确绑定、idempotency/absence/predecessor、wildcard 禁止、
proposal 不自选 authority/currentness、independent-root/root-set 可强制执行。

## Tests

test_provisioning_before.py 19 个 case：normal、auth no write、absent dimensions（含单维）、unknown
actor、admitted-actor other-permit、unknown operation、stale permit、target before roots、provider-
subject/certificate/process/service substitution、non-Lineage、non-BP03、permit conflict、first trust
actor/BP03、producer new identity、provenance root/recursion。
运行 python3 spec/contract/reference_models/provisioning_before_v1/test_provisioning_before.py →
PASS 19 / FAILED 0；需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户
规则使用本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；Lineage/BP03 认证与授权是 fixture premise，不由模型认证。
- 8,600 父的 C3 全 open；47 父中 21 父（14 encoded/7 partial）有本片子覆盖、26 父 out；本片未动
  8,553 父；CT368–CT371 共 155 父，其余 8,445 父仍 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
