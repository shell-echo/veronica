# r36 r30 Grant derive limited C3 reference model

本页记录 CT379 对 r30 Grant derive 41 父的 limited C3 reference model：新 Grant 的 self Ref 显式绑定
kind/namespace/identity/revision/digest；slot/identity occupancy（非事务原子），first issuance 比较
expected absence，successor 比较 predecessor identity/revision/digest；同 identity 异 Ref/
competing/stale/fork 不产生第二 current head；new successor 不超过 prior/upstream bounds；derivation
不 consume ApprovalUseReservation、不 issue CredentialGrant、不 allocate resources、不 move execution
state、不 perform accounting。不覆盖 41 父全部要求，也不声明真实 source/current、读取、持久事务、
fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（41 父逐项）

19 encoded / 9 partial / 13 out-of-scope。partial 表示只编码子集谓词；out 表示本参考模型未实现、
仍属 C3 缺口；partial/encoded/out 均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| G30-O013 | RG-W0013 | derive | encoded | predicate encoded |
| G30-O014 | RG-W0014 | derive | encoded | predicate encoded |
| G30-O015 | RG-W0015 | derive | encoded | predicate encoded |
| G30-O016 | RG-W0016 | derive | encoded | predicate encoded |
| G30-O017 | RG-W0017 | derive | encoded | predicate encoded |
| G30-O026 | RG-W0026 | derive | encoded | predicate encoded |
| G30-O027 | RG-W0027 | derive | partial | subset only |
| G30-O029 | RG-W0029 | derive | encoded | predicate encoded |
| G30-O030 | RG-W0030 | derive | encoded | predicate encoded |
| G30-O031 | RG-W0031 | derive | encoded | predicate encoded |
| G30-O032 | RG-W0032 | derive | encoded | predicate encoded |
| G30-O033 | RG-W0033 | derive | encoded | predicate encoded |
| G30-O034 | RG-W0034 | derive | partial | subset only |
| G30-O035 | RG-W0035 | derive | partial | subset only |
| G30-O036 | RG-W0036 | derive | partial | subset only |
| G30-O037 | RG-W0037 | derive | partial | subset only |
| G30-O038 | RG-W0038 | derive | out | not modeled |
| G30-O039 | RG-W0039 | derive | out | not modeled |
| G30-O041 | RG-W0041 | derive | partial | subset only |
| G30-O042 | RG-W0042 | derive | encoded | predicate encoded |
| G30-O043 | RG-W0043 | derive | encoded | predicate encoded |
| G30-O044 | RG-W0044 | derive | encoded | predicate encoded |
| G30-O045 | RG-W0045 | derive | partial | subset only |
| G30-O078 | RG-W0078 | derive | partial | subset only |
| G30-O123 | RG-W0123 | derive | out | not modeled |
| G30-O125 | RG-W0125 | derive | out | not modeled |
| G30-O126 | RG-W0126 | derive | out | not modeled |
| G30-O127 | RG-W0127 | derive | out | not modeled |
| G30-O180 | RG-W0180 | derive | out | not modeled |
| G30-O182 | RG-W0182 | derive | out | not modeled |
| G30-O183 | RG-W0183 | derive | out | not modeled |
| G30-O184 | RG-W0184 | derive | out | not modeled |
| G30-O188 | RG-W0188 | derive | out | not modeled |
| G30-O209 | RG-W0209 | derive | out | not modeled |
| G30-O210 | RG-W0210 | derive | partial | subset only |
| G30-O220 | RG-W0220 | derive | out | not modeled |
| G30-O231 | RG-W0231 | derive | encoded | predicate encoded |
| G30-O232 | RG-W0232 | derive | encoded | predicate encoded |
| G30-O233 | RG-W0233 | derive | encoded | predicate encoded |
| G30-O234 | RG-W0234 | derive | encoded | predicate encoded |
| G30-O235 | RG-W0235 | derive | encoded | predicate encoded |

## What the model actually encodes

- derive：kind/namespace/identity/revision/digest/source 必须存在；parent/source/self current；同 identity
  不同 Ref → second-current-head。
- claim：expected absence 必须为真；slot 已由另一 identity 占用 → slot-occupied；identity 已占
  另一 slot → identity-already-claimed。
- successor：predecessor identity/revision/digest 必须匹配。
- no_second_head：competing/stale/fork 任一真拒绝。
- bounds：new 必须是 prior/upstream 的子集。
- no_side_effects：approval-use/credential/resource/execution-state/accounting 任一真拒绝。

未编码：derive 仅 first issuance（successor head commit 未建模）、claim/derive 顺序与合并状态、
planned WO/root proposal、verified commercial authority、creation lineage/restriction、
parent contraction 与 child derivation 的序列化、same-key replay 不恢复 revoked、required parent
current head 集合。

## Tests

test_grant_derive.py 9 个 case：normal、absent/unknown kind、parent/source/self stale、self-ref
incomplete、second head、claim absence/slot-occupied/identity-already-claimed、successor mismatch、
no second head/bounds、no side effects。
运行 python3 spec/contract/reference_models/grant_derive_v1/test_grant_derive.py → PASS 9 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；parent/source/self current、expected_absence、slot/identity 占用、
  competing/stale/fork、五类 side-effect 与 claim/derive 顺序均为 caller premise/fixture，不由模型认证。
- 268 行 r30 Grant C3 全 open；41 父（19 encoded/9 partial）有本片子覆盖、13 父 out；本片未动
  8,559 父；另 227 个 Grant 父不在本片内（194 未覆盖 + 33 属 CT378 处置范围；未覆盖为 create-spawn 141、
  source-read 26、postcreate 25、c3-meta 2）；其余 8,332 个其他域父仍 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
