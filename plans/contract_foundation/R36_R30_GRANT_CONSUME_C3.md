# r36 r30 Grant source-read/postcreate limited C3 reference model

本页记录 CT380 对 r30 Grant source-read 26 + postcreate 25 = 51 父的 limited C3 reference model：
damaged/multiply-current 状态保持 unresolved、不选 last-write-wins/隐式 winner；source-read cut 必须
绑定 authority/keys/identities/revisions/digests/reader cut/ancestors/restrictions/gaps；cut 不是
Lease/one-use admission/physical fence/cross-owner transaction；实际 consumer 在自身边界消费与
operation/target 精确匹配的 current authorized OAD，CredentialGrant 不超过 OAD；planned Grant 不
activate/dispatch/handoff/establish ownership/reserve capacity/authorize business effect。不覆盖 51 父
全部要求，也不声明真实 source/current、读取、持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（51 父逐项）

12 encoded / 20 partial / 19 out-of-scope。判据：encoded = 有专用谓词；partial = 仅通用前置/部分
检查；out = 无代码路径。partial 表示只编码子集谓词；out 表示本参考模型未实现、
仍属 C3 缺口；partial/encoded/out 均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| G30-O046 | RG-W0046 | source-read | encoded | dedicated predicate |
| G30-O104 | RG-W0104 | postcreate | partial | subset only |
| G30-O105 | RG-W0105 | postcreate | out | not modeled |
| G30-O110 | RG-W0110 | postcreate | encoded | dedicated predicate |
| G30-O124 | RG-W0124 | source-read | partial | subset only |
| G30-O169 | RG-W0169 | postcreate | encoded | dedicated predicate |
| G30-O170 | RG-W0170 | postcreate | encoded | dedicated predicate |
| G30-O171 | RG-W0171 | postcreate | encoded | dedicated predicate |
| G30-O172 | RG-W0172 | postcreate | encoded | dedicated predicate |
| G30-O173 | RG-W0173 | postcreate | encoded | dedicated predicate |
| G30-O174 | RG-W0174 | postcreate | encoded | dedicated predicate |
| G30-O175 | RG-W0175 | postcreate | out | not modeled |
| G30-O176 | RG-W0176 | postcreate | partial | subset only |
| G30-O177 | RG-W0177 | postcreate | out | not modeled |
| G30-O178 | RG-W0178 | postcreate | out | not modeled |
| G30-O179 | RG-W0179 | postcreate | out | not modeled |
| G30-O191 | RG-W0191 | postcreate | out | not modeled |
| G30-O192 | RG-W0192 | source-read | partial | subset only |
| G30-O193 | RG-W0193 | source-read | partial | subset only |
| G30-O194 | RG-W0194 | source-read | partial | subset only |
| G30-O195 | RG-W0195 | source-read | partial | subset only |
| G30-O196 | RG-W0196 | source-read | partial | subset only |
| G30-O197 | RG-W0197 | source-read | partial | subset only |
| G30-O198 | RG-W0198 | source-read | partial | subset only |
| G30-O199 | RG-W0199 | source-read | partial | subset only |
| G30-O200 | RG-W0200 | source-read | partial | subset only |
| G30-O201 | RG-W0201 | source-read | partial | subset only |
| G30-O202 | RG-W0202 | source-read | partial | subset only |
| G30-O203 | RG-W0203 | source-read | partial | subset only |
| G30-O222 | RG-W0222 | source-read | encoded | dedicated predicate |
| G30-O223 | RG-W0223 | source-read | encoded | dedicated predicate |
| G30-O224 | RG-W0224 | source-read | encoded | dedicated predicate |
| G30-O225 | RG-W0225 | source-read | encoded | dedicated predicate |
| G30-O242 | RG-W0242 | source-read | out | not modeled |
| G30-O243 | RG-W0243 | source-read | out | not modeled |
| G30-O244 | RG-W0244 | source-read | out | not modeled |
| G30-O245 | RG-W0245 | source-read | out | not modeled |
| G30-O246 | RG-W0246 | source-read | out | not modeled |
| G30-O256 | RG-W0256 | postcreate | partial | subset only |
| G30-O257 | RG-W0257 | postcreate | partial | subset only |
| G30-O258 | RG-W0258 | postcreate | partial | subset only |
| G30-O259 | RG-W0259 | postcreate | out | not modeled |
| G30-O260 | RG-W0260 | postcreate | out | not modeled |
| G30-O261 | RG-W0261 | postcreate | out | not modeled |
| G30-O262 | RG-W0262 | postcreate | out | not modeled |
| G30-O263 | RG-W0263 | postcreate | out | not modeled |
| G30-O264 | RG-W0264 | postcreate | out | not modeled |
| G30-O265 | RG-W0265 | postcreate | out | not modeled |
| G30-O266 | RG-W0266 | source-read | partial | subset only |
| G30-O267 | RG-W0267 | source-read | partial | subset only |
| G30-O268 | RG-W0268 | source-read | out | not modeled |

## What the model actually encodes

- source_read：damaged/multiply → unresolved；winner_selected → implicit-winner；authority/keys/
  identities/revisions/digests/reader_cut 必须非空，ancestors/restrictions/gaps 允许 known-empty；
  缺失/None/必需项为空 → cut-binding-missing。
- consume：OAD current、outcome authorized、operation/target 匹配、Credential 不超过 OAD。
- planned_grant_has_no_effect：activation/dispatch/handoff/ownership/capacity/business-effect 任一真拒绝。
- cut_is_not：lease/one-use/physical fence/cross-owner/BP01 proof 任一真拒绝。

未编码：cut binding 与真实 authority/keys 的身份比较、restrictions/gaps 的来源、required CredentialGrant
精确语义、已创建目标的业务 use/read/release 复核、Grant 消费不替代 execution/ownership/Handling/
content/capability/Resource/accounting、O202 的 cached child label 分支、reader authentication、BP03
history/current slots、typed cut/current-proof。

## Tests

test_grant_consume.py 7 个 case：normal cut、damaged/multiply、implicit winner、missing binding、consume
exact、planned grant no effect、cut is not fence。
运行 python3 spec/contract/reference_models/grant_consume_v1/test_grant_consume.py → PASS 7 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；authority/keys/cut/OAD 是 fixture premise。
- 268 行 r30 Grant C3 全 open；51 父中 32 父（12 encoded/20 partial）有本片子覆盖、19 父 out；未动 8,549 父（217 个 Grant 父 +
  8,332 个其他域父）。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
