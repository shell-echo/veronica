# r36 r30 Grant create-spawn limited C3 reference model

本页记录 CT381 对 r30 Grant create-spawn 141 父的 limited C3 reference model：两 Grant 的唯一
issuer/current disposition writer 为 BP03；BP01/codec/read-model/Provider/service/caller 不 mint/seal；
versioned authority-owned identity、exact key（grant domain/product lineage/WO identity/与 BP01 key
不同域）、每 WO 一个 logical slot/每 Run 独立 slot；first/successor 输出绑定 commercial snapshot/
issuer-status/actor/WO/Run/relation/target/proposal/source cuts/Port/Profile/lifecycle/purpose/boundary；
projection 不扩张/恢复/合并/替代原商业权利；alias 不是 exact Ref。不覆盖 141 父全部要求，也不声明
真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（141 父逐项）

10 encoded / 20 partial / 111 out-of-scope。判据：encoded = 有专用谓词；partial = 仅通用前置/部分
检查；out = 无代码路径；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| G30-O001 | RG-W0001 | create-spawn | encoded | dedicated predicate |
| G30-O002 | RG-W0002 | create-spawn | encoded | dedicated predicate |
| G30-O003 | RG-W0003 | create-spawn | encoded | dedicated predicate |
| G30-O004 | RG-W0004 | create-spawn | partial | subset only |
| G30-O005 | RG-W0005 | create-spawn | partial | subset only |
| G30-O012 | RG-W0012 | create-spawn | partial | subset only |
| G30-O018 | RG-W0018 | create-spawn | encoded | dedicated predicate |
| G30-O019 | RG-W0019 | create-spawn | partial | subset only |
| G30-O020 | RG-W0020 | create-spawn | encoded | dedicated predicate |
| G30-O021 | RG-W0021 | create-spawn | encoded | dedicated predicate |
| G30-O022 | RG-W0022 | create-spawn | encoded | dedicated predicate |
| G30-O023 | RG-W0023 | create-spawn | encoded | dedicated predicate |
| G30-O024 | RG-W0024 | create-spawn | encoded | dedicated predicate |
| G30-O025 | RG-W0025 | create-spawn | encoded | dedicated predicate |
| G30-O028 | RG-W0028 | create-spawn | partial | subset only |
| G30-O047 | RG-W0047 | create-spawn | partial | subset only |
| G30-O048 | RG-W0048 | create-spawn | partial | subset only |
| G30-O049 | RG-W0049 | create-spawn | partial | subset only |
| G30-O050 | RG-W0050 | create-spawn | partial | subset only |
| G30-O051 | RG-W0051 | create-spawn | partial | subset only |
| G30-O052 | RG-W0052 | create-spawn | partial | subset only |
| G30-O053 | RG-W0053 | create-spawn | partial | subset only |
| G30-O054 | RG-W0054 | create-spawn | partial | subset only |
| G30-O055 | RG-W0055 | create-spawn | partial | subset only |
| G30-O056 | RG-W0056 | create-spawn | partial | subset only |
| G30-O057 | RG-W0057 | create-spawn | partial | subset only |
| G30-O058 | RG-W0058 | create-spawn | partial | subset only |
| G30-O059 | RG-W0059 | create-spawn | partial | subset only |
| G30-O060 | RG-W0060 | create-spawn | partial | subset only |
| G30-O061 | RG-W0061 | create-spawn | partial | subset only |
| G30-O062 | RG-W0062 | create-spawn | out | not modeled |
| G30-O063 | RG-W0063 | create-spawn | out | not modeled |
| G30-O064 | RG-W0064 | create-spawn | out | not modeled |
| G30-O065 | RG-W0065 | create-spawn | out | not modeled |
| G30-O066 | RG-W0066 | create-spawn | out | not modeled |
| G30-O067 | RG-W0067 | create-spawn | out | not modeled |
| G30-O068 | RG-W0068 | create-spawn | out | not modeled |
| G30-O069 | RG-W0069 | create-spawn | out | not modeled |
| G30-O070 | RG-W0070 | create-spawn | out | not modeled |
| G30-O071 | RG-W0071 | create-spawn | out | not modeled |
| G30-O072 | RG-W0072 | create-spawn | out | not modeled |
| G30-O073 | RG-W0073 | create-spawn | out | not modeled |
| G30-O074 | RG-W0074 | create-spawn | out | not modeled |
| G30-O075 | RG-W0075 | create-spawn | out | not modeled |
| G30-O076 | RG-W0076 | create-spawn | out | not modeled |
| G30-O077 | RG-W0077 | create-spawn | out | not modeled |
| G30-O079 | RG-W0079 | create-spawn | out | not modeled |
| G30-O080 | RG-W0080 | create-spawn | out | not modeled |
| G30-O081 | RG-W0081 | create-spawn | out | not modeled |
| G30-O098 | RG-W0098 | create-spawn | out | not modeled |
| G30-O106 | RG-W0106 | create-spawn | out | not modeled |
| G30-O107 | RG-W0107 | create-spawn | out | not modeled |
| G30-O108 | RG-W0108 | create-spawn | out | not modeled |
| G30-O109 | RG-W0109 | create-spawn | out | not modeled |
| G30-O111 | RG-W0111 | create-spawn | out | not modeled |
| G30-O112 | RG-W0112 | create-spawn | out | not modeled |
| G30-O113 | RG-W0113 | create-spawn | out | not modeled |
| G30-O114 | RG-W0114 | create-spawn | out | not modeled |
| G30-O115 | RG-W0115 | create-spawn | out | not modeled |
| G30-O116 | RG-W0116 | create-spawn | out | not modeled |
| G30-O117 | RG-W0117 | create-spawn | out | not modeled |
| G30-O118 | RG-W0118 | create-spawn | out | not modeled |
| G30-O119 | RG-W0119 | create-spawn | out | not modeled |
| G30-O120 | RG-W0120 | create-spawn | out | not modeled |
| G30-O121 | RG-W0121 | create-spawn | out | not modeled |
| G30-O122 | RG-W0122 | create-spawn | out | not modeled |
| G30-O128 | RG-W0128 | create-spawn | out | not modeled |
| G30-O129 | RG-W0129 | create-spawn | out | not modeled |
| G30-O130 | RG-W0130 | create-spawn | out | not modeled |
| G30-O131 | RG-W0131 | create-spawn | out | not modeled |
| G30-O132 | RG-W0132 | create-spawn | out | not modeled |
| G30-O133 | RG-W0133 | create-spawn | out | not modeled |
| G30-O134 | RG-W0134 | create-spawn | out | not modeled |
| G30-O135 | RG-W0135 | create-spawn | out | not modeled |
| G30-O136 | RG-W0136 | create-spawn | out | not modeled |
| G30-O137 | RG-W0137 | create-spawn | out | not modeled |
| G30-O138 | RG-W0138 | create-spawn | out | not modeled |
| G30-O139 | RG-W0139 | create-spawn | out | not modeled |
| G30-O140 | RG-W0140 | create-spawn | out | not modeled |
| G30-O141 | RG-W0141 | create-spawn | out | not modeled |
| G30-O142 | RG-W0142 | create-spawn | out | not modeled |
| G30-O143 | RG-W0143 | create-spawn | out | not modeled |
| G30-O144 | RG-W0144 | create-spawn | out | not modeled |
| G30-O145 | RG-W0145 | create-spawn | out | not modeled |
| G30-O146 | RG-W0146 | create-spawn | out | not modeled |
| G30-O147 | RG-W0147 | create-spawn | out | not modeled |
| G30-O148 | RG-W0148 | create-spawn | out | not modeled |
| G30-O149 | RG-W0149 | create-spawn | out | not modeled |
| G30-O150 | RG-W0150 | create-spawn | out | not modeled |
| G30-O151 | RG-W0151 | create-spawn | out | not modeled |
| G30-O152 | RG-W0152 | create-spawn | out | not modeled |
| G30-O153 | RG-W0153 | create-spawn | out | not modeled |
| G30-O154 | RG-W0154 | create-spawn | out | not modeled |
| G30-O155 | RG-W0155 | create-spawn | out | not modeled |
| G30-O156 | RG-W0156 | create-spawn | out | not modeled |
| G30-O157 | RG-W0157 | create-spawn | out | not modeled |
| G30-O158 | RG-W0158 | create-spawn | out | not modeled |
| G30-O159 | RG-W0159 | create-spawn | out | not modeled |
| G30-O160 | RG-W0160 | create-spawn | out | not modeled |
| G30-O161 | RG-W0161 | create-spawn | out | not modeled |
| G30-O162 | RG-W0162 | create-spawn | out | not modeled |
| G30-O163 | RG-W0163 | create-spawn | out | not modeled |
| G30-O164 | RG-W0164 | create-spawn | out | not modeled |
| G30-O165 | RG-W0165 | create-spawn | out | not modeled |
| G30-O166 | RG-W0166 | create-spawn | out | not modeled |
| G30-O167 | RG-W0167 | create-spawn | out | not modeled |
| G30-O168 | RG-W0168 | create-spawn | out | not modeled |
| G30-O181 | RG-W0181 | create-spawn | out | not modeled |
| G30-O185 | RG-W0185 | create-spawn | out | not modeled |
| G30-O186 | RG-W0186 | create-spawn | out | not modeled |
| G30-O187 | RG-W0187 | create-spawn | out | not modeled |
| G30-O189 | RG-W0189 | create-spawn | out | not modeled |
| G30-O190 | RG-W0190 | create-spawn | out | not modeled |
| G30-O204 | RG-W0204 | create-spawn | out | not modeled |
| G30-O205 | RG-W0205 | create-spawn | out | not modeled |
| G30-O206 | RG-W0206 | create-spawn | out | not modeled |
| G30-O207 | RG-W0207 | create-spawn | out | not modeled |
| G30-O208 | RG-W0208 | create-spawn | out | not modeled |
| G30-O211 | RG-W0211 | create-spawn | out | not modeled |
| G30-O212 | RG-W0212 | create-spawn | out | not modeled |
| G30-O213 | RG-W0213 | create-spawn | out | not modeled |
| G30-O214 | RG-W0214 | create-spawn | out | not modeled |
| G30-O215 | RG-W0215 | create-spawn | out | not modeled |
| G30-O216 | RG-W0216 | create-spawn | out | not modeled |
| G30-O217 | RG-W0217 | create-spawn | out | not modeled |
| G30-O218 | RG-W0218 | create-spawn | out | not modeled |
| G30-O219 | RG-W0219 | create-spawn | out | not modeled |
| G30-O221 | RG-W0221 | create-spawn | out | not modeled |
| G30-O226 | RG-W0226 | create-spawn | out | not modeled |
| G30-O227 | RG-W0227 | create-spawn | out | not modeled |
| G30-O228 | RG-W0228 | create-spawn | out | not modeled |
| G30-O229 | RG-W0229 | create-spawn | out | not modeled |
| G30-O230 | RG-W0230 | create-spawn | out | not modeled |
| G30-O238 | RG-W0238 | create-spawn | out | not modeled |
| G30-O241 | RG-W0241 | create-spawn | out | not modeled |
| G30-O247 | RG-W0247 | create-spawn | out | not modeled |
| G30-O248 | RG-W0248 | create-spawn | out | not modeled |
| G30-O252 | RG-W0252 | create-spawn | out | not modeled |
| G30-O253 | RG-W0253 | create-spawn | out | not modeled |
| G30-O254 | RG-W0254 | create-spawn | out | not modeled |
| G30-O255 | RG-W0255 | create-spawn | out | not modeled |

## What the model actually encodes

- issue：issuer BP03；grant type 两类；identity/slot/payload/commercial/actor/target/cuts/purpose/
  boundary 非空；slot 占用 → slot-occupied。
- no_other_mint：BP01/codec/read-model/Provider/service/caller 任一真拒绝。
- alias_is_not_ref、distinct_authority_domains、projection_does_not_expand。

未编码：versioned authority-owned identity 的版本语义、grant key 的 product lineage/WO identity 完整
组成、ancestors 序列化、commercial snapshot/issuer-status 的 current 比较、capability Port/Profile/
lifecycle inputs、每 consumer 的 invariant 复核、BP01 独占 execution identity/topology。

## Tests

test_grant_create.py 9 个 case：normal/replay、only BP03、unknown type、absent binding、slot occupied、
no other mint、alias not ref、distinct domains、projection no expand。
运行 python3 spec/contract/reference_models/grant_create_v1/test_grant_create.py → PASS 9 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；issuer/identity/slot/binding 是 fixture premise。
- 268 行 r30 Grant C3 全 open；141 父（10 encoded/20 partial）有本片子覆盖、111 父 out；本片未动
  8,459 父；其余 127 个 Grant 父（CT378 33 + CT379 41 + CT380 51 + c3-meta 2）与 8,332 个其他域父仍
  open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
