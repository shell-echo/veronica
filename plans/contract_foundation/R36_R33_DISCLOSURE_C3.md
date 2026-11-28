# r36 r33 Provisioning disclosure limited C3 reference model

本页记录 CT370 对 r33 Provisioning disclosure 36 父的 limited C3 reference model：9 维（reader/product
lineage/target Ref/action/purpose/representation/destination/environment/request）必须同时由 BP03 read
policy 与 original source disclosure 独立准许且 exact 匹配；A 不发行新 OAD/Handling；B 需自身
Handling/own-cut；drift 停止 payload。不覆盖 36 父全部要求，也不声明真实 source/current、读取、
持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（36 父逐项）

19 encoded / 8 partial / 9 out-of-scope。partial 表示只编码子集谓词；out 表示未实现，仍属 C3 缺口。

| parent | work | phase | status | note |
|---|---|---|---|---|
| OP33-O062 | RP-W0062 | disclosure | encoded | policy exact reader |
| OP33-O063 | RP-W0063 | disclosure | encoded | source exact reader |
| OP33-O064 | RP-W0064 | disclosure | encoded | policy exact product lineage |
| OP33-O065 | RP-W0065 | disclosure | encoded | source exact product lineage |
| OP33-O066 | RP-W0066 | disclosure | encoded | policy exact target Ref |
| OP33-O067 | RP-W0067 | disclosure | encoded | source exact target Ref |
| OP33-O068 | RP-W0068 | disclosure | encoded | policy exact action |
| OP33-O069 | RP-W0069 | disclosure | encoded | source exact action |
| OP33-O070 | RP-W0070 | disclosure | encoded | policy exact purpose |
| OP33-O071 | RP-W0071 | disclosure | encoded | source exact purpose |
| OP33-O072 | RP-W0072 | disclosure | encoded | policy exact representation |
| OP33-O073 | RP-W0073 | disclosure | encoded | source exact representation |
| OP33-O074 | RP-W0074 | disclosure | encoded | policy exact destination |
| OP33-O075 | RP-W0075 | disclosure | encoded | source exact destination |
| OP33-O076 | RP-W0076 | disclosure | encoded | policy exact environment |
| OP33-O077 | RP-W0077 | disclosure | encoded | source exact environment |
| OP33-O078 | RP-W0078 | disclosure | encoded | policy exact request |
| OP33-O079 | RP-W0079 | disclosure | encoded | source exact request |
| OP33-O131 | RP-W0131 | disclosure | out | not modeled |
| OP33-O132 | RP-W0132 | disclosure | out | not modeled |
| OP33-O133 | RP-W0133 | disclosure | partial | exact policy permit via check; read-policy current not checked |
| OP33-O134 | RP-W0134 | disclosure | partial | active reader via check; authenticated identity is premise |
| OP33-O135 | RP-W0135 | disclosure | partial | source permit exists; original-owner disclosure current not modeled |
| OP33-O136 | RP-W0136 | disclosure | partial | handling presence bool only; Handling binding/content not modeled |
| OP33-O137 | RP-W0137 | disclosure | out | not modeled |
| OP33-O138 | RP-W0138 | disclosure | partial | own_cut bool only; own-current-cut not modeled |
| OP33-O139 | RP-W0139 | disclosure | out | not modeled |
| OP33-O140 | RP-W0140 | disclosure | out | not modeled |
| OP33-O141 | RP-W0141 | disclosure | out | not modeled |
| OP33-O142 | RP-W0142 | disclosure | out | not modeled |
| OP33-O143 | RP-W0143 | disclosure | partial | a_read forbids new Handling; no-new-OAD half is O146 out |
| OP33-O144 | RP-W0144 | disclosure | partial | representation is one dim; restrictions not modeled |
| OP33-O145 | RP-W0145 | disclosure | partial | b_read needs handling+own_cut; classification/predicate not modeled |
| OP33-O146 | RP-W0146 | disclosure | out | not modeled |
| OP33-O147 | RP-W0147 | disclosure | encoded | drift check encodes stop |
| OP33-O148 | RP-W0148 | disclosure | out | not modeled |

## What the model actually encodes

- permit_policy/permit_source(dim, value)：dim ∈ 9 维；同维只存一个 exact 值，不同值 policy/source-conflict。
- check(request)：9 维必须完整；缺任一 policy/source 许可 → unknown-dimension；任一不等（含 wildcard）
  → disclosure-mismatch。
- a_read(oad_present, needs_new_handling)：无 OAD → unknown-oad；A 需新 Handling → a-new-handling。
- b_read(handling_present, own_cut)：缺任一 → b-missing-control。
- drift(before, after)：不等 → current-drift。

A/B 成功路径不调用 check，9 维 permit 与 A/B 的组合未编码；denied/unresolved 不因读取变 authorized
未编码。publication/Inbox/historical 不自证 trust 亦未编码。

## Tests

test_provisioning_disclosure.py 16 个 case：normal 9 维、dimensions 不完整、unknown dimension、缺
policy/source 维、policy-only/source-only mismatch、request mismatch、wildcard、extra dimension、
policy/source conflict、A 新 Handling、A 无 OAD、B 缺控制、drift。
运行 python3 spec/contract/reference_models/provisioning_disclosure_v1/test_provisioning_disclosure.py →
PASS 16 / FAILED 0；需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户
规则使用本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；policy/source 许可是 fixture premise，不由模型认证。
- 8,600 父的 C3 全 open；36 父中 27 父（19 encoded/8 partial）有本片子覆盖、9 父 out；本片未动
  8,564 父；CT368+CT369+CT370 共 108 父，其余 8,492 父仍 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
