# r36 r30 Grant authorization/boundary/reconcile/admission limited C3 reference model

本页记录 CT378 对 r30 Grant 的 authorization 5 + boundary 2 + reconcile 1 + admission 25 = 33 父的
limited C3 reference model：只有 BP03 发行 immutable OAD；authorized 仅 exact operation 且绑定输入
current，denied 为完整拒绝，unresolved 不是 permit；OAD 不等于目标事实已写；Grant key 不分配
approval-use/OAD consumption，上游 Ref 不等于材料或合法 use；同 idempotency+payload 只返回相同历史
disposition；商业原件 projection 必须 exact 且不替代原事实。不覆盖 33 父全部要求，也不声明真实
source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（33 父逐项）

8 encoded / 25 partial / 0 out-of-scope。partial 表示只编码子集谓词；partial/encoded 均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| G30-O006 | RG-W0006 | admission | partial | subset only |
| G30-O007 | RG-W0007 | admission | partial | subset only |
| G30-O008 | RG-W0008 | admission | partial | subset only |
| G30-O009 | RG-W0009 | admission | partial | subset only |
| G30-O010 | RG-W0010 | admission | partial | subset only |
| G30-O011 | RG-W0011 | admission | partial | subset only |
| G30-O040 | RG-W0040 | reconcile | encoded | predicate encoded |
| G30-O082 | RG-W0082 | admission | partial | subset only |
| G30-O083 | RG-W0083 | admission | partial | subset only |
| G30-O084 | RG-W0084 | admission | partial | subset only |
| G30-O085 | RG-W0085 | admission | partial | subset only |
| G30-O086 | RG-W0086 | admission | partial | subset only |
| G30-O087 | RG-W0087 | admission | partial | subset only |
| G30-O088 | RG-W0088 | admission | partial | subset only |
| G30-O089 | RG-W0089 | admission | partial | subset only |
| G30-O090 | RG-W0090 | admission | partial | subset only |
| G30-O091 | RG-W0091 | admission | partial | subset only |
| G30-O092 | RG-W0092 | admission | partial | subset only |
| G30-O093 | RG-W0093 | admission | partial | subset only |
| G30-O094 | RG-W0094 | admission | partial | subset only |
| G30-O095 | RG-W0095 | admission | partial | subset only |
| G30-O096 | RG-W0096 | admission | partial | subset only |
| G30-O097 | RG-W0097 | admission | partial | subset only |
| G30-O099 | RG-W0099 | authorization | encoded | predicate encoded |
| G30-O100 | RG-W0100 | authorization | encoded | predicate encoded |
| G30-O101 | RG-W0101 | authorization | encoded | predicate encoded |
| G30-O102 | RG-W0102 | authorization | encoded | predicate encoded |
| G30-O103 | RG-W0103 | authorization | encoded | predicate encoded |
| G30-O236 | RG-W0236 | boundary | encoded | predicate encoded |
| G30-O237 | RG-W0237 | boundary | encoded | predicate encoded |
| G30-O249 | RG-W0249 | admission | partial | subset only |
| G30-O250 | RG-W0250 | admission | partial | subset only |
| G30-O251 | RG-W0251 | admission | partial | subset only |

## What the model actually encodes

- authorize：issuer 必须 BP03；decision ∈ authorized/denied/unresolved；authorized 需 inputs current；
  unresolved → 拒绝。
- oad_is_not_effect / boundary / credential_independent：OA 不等于 effect、Grant key 不分配 use、
  upstream Ref 不等于 material。
- reconcile：同 idempotency+payload 返回同 Ref；异 payload → conflict。
- admission：projection_exact 必须真；substitutes_original_fact 为真拒绝；None → absent。

未编码：projection 与商业原件的精确身份比较、denied/unresolved 的完整权威求值、OAD 不 dispatch/
complete/cancel/reconcile/deliver/account 逐项、CredentialRevision 原 source 的独立 current。

## Tests

test_grant_issuance.py 8 个 case：only BP03、unresolved、inputs current、OAD not effect、boundary、
upstream ref、reconcile、admission。
运行 python3 spec/contract/reference_models/grant_issuance_v1/test_grant_issuance.py → PASS 8 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；issuer/current/projection 是 fixture premise。
- 268 行 r30 Grant C3 全 open；33 父（8 encoded/25 partial）有本片子覆盖；本片未动 8,567 父；
  另 235 个 Grant 父不在本片内（create-spawn 141、derive 41、source-read 26、postcreate 25、
  c3-meta 2）；其余 8,332 个其他域父仍 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
