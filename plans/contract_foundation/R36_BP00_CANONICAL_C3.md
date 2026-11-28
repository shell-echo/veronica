# r36 bp00 kernel-boundaries/canonical-rules limited C3 reference model

本页记录 CT391 对 bp00 kernel-boundaries 45 + canonical-rules 46 = 91 父的 limited C3
reference model：跨边界 tuple 显式绑定 space/namespace_owner/local_identity/revision，编码
length-delimited 且 NFC case-sensitive，禁止 trim/casefold，必须 byte-for-byte roundtrip；display
label/URL/DB key/Git/Provider alias 不能替代 canonical identity；unknown space/namespace owner 与
duplicate tuple fail closed；每个 authority key 一个逻辑串行化 writer，Provider/read-model/gateway/
reconciler/framework 不得成为 writer。不覆盖 91 父全部要求，也不声明真实 source/current、读取、
持久事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（91 父逐项）

0 encoded / 34 partial / 57 out-of-scope。判据：encoded = 专用谓词；partial = 仅通用前置/部分检查；
out = 无代码路径；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-00-0253 | BW-W0250 | canonical-rules | partial | subset only |
| O-00-0254 | BW-W0251 | canonical-rules | partial | subset only |
| O-00-0255 | BW-W0252 | canonical-rules | partial | subset only |
| O-00-0256 | BW-W0253 | canonical-rules | partial | subset only |
| O-00-0257 | BW-W0254 | canonical-rules | partial | subset only |
| O-00-0258 | BW-W0255 | canonical-rules | partial | subset only |
| O-00-0259 | BW-W0256 | canonical-rules | partial | subset only |
| O-00-0260 | BW-W0257 | canonical-rules | partial | subset only |
| O-00-0261 | BW-W0258 | canonical-rules | partial | subset only |
| O-00-0262 | BW-W0259 | canonical-rules | partial | subset only |
| O-00-0263 | BW-W0260 | canonical-rules | out | not modeled |
| O-00-0264 | BW-W0261 | canonical-rules | partial | subset only |
| O-00-0265 | BW-W0262 | canonical-rules | partial | subset only |
| O-00-0266 | BW-W0263 | canonical-rules | partial | subset only |
| O-00-0267 | BW-W0264 | canonical-rules | partial | subset only |
| O-00-0268 | BW-W0265 | canonical-rules | partial | subset only |
| O-00-0269 | BW-W0266 | canonical-rules | partial | subset only |
| O-00-0270 | BW-W0267 | canonical-rules | partial | subset only |
| O-00-0271 | BW-W0268 | canonical-rules | partial | subset only |
| O-00-0272 | BW-W0269 | canonical-rules | partial | subset only |
| O-00-0273 | BW-W0270 | canonical-rules | partial | subset only |
| O-00-0274 | BW-W0271 | canonical-rules | partial | subset only |
| O-00-0275 | BW-W0272 | canonical-rules | partial | subset only |
| O-00-0276 | BW-W0273 | canonical-rules | partial | subset only |
| O-00-0277 | BW-W0274 | canonical-rules | partial | subset only |
| O-00-0278 | BW-W0275 | canonical-rules | partial | subset only |
| O-00-0279 | BW-W0276 | canonical-rules | partial | subset only |
| O-00-0280 | BW-W0277 | canonical-rules | partial | subset only |
| O-00-0281 | BW-W0278 | canonical-rules | partial | subset only |
| O-00-0282 | BW-W0279 | canonical-rules | partial | subset only |
| O-00-0283 | BW-W0280 | canonical-rules | out | not modeled |
| O-00-0284 | BW-W0281 | canonical-rules | out | not modeled |
| O-00-0285 | BW-W0282 | canonical-rules | out | not modeled |
| O-00-0286 | BW-W0283 | canonical-rules | out | not modeled |
| O-00-0287 | BW-W0284 | canonical-rules | out | not modeled |
| O-00-0288 | BW-W0285 | canonical-rules | out | not modeled |
| O-00-0289 | BW-W0286 | canonical-rules | out | not modeled |
| O-00-0290 | BW-W0287 | canonical-rules | out | not modeled |
| O-00-0291 | BW-W0288 | canonical-rules | out | not modeled |
| O-00-0292 | BW-W0289 | canonical-rules | out | not modeled |
| O-00-0293 | BW-W0290 | canonical-rules | out | not modeled |
| O-00-0294 | BW-W0291 | canonical-rules | out | not modeled |
| O-00-0295 | BW-W0292 | canonical-rules | out | not modeled |
| O-00-0296 | BW-W0293 | canonical-rules | out | not modeled |
| O-00-0297 | BW-W0294 | canonical-rules | out | not modeled |
| O-00-0298 | BW-W0295 | canonical-rules | out | not modeled |
| O-00-0353 | BW-W0346 | kernel-boundaries | partial | subset only |
| O-00-0492 | BW-W0473 | kernel-boundaries | out | not modeled |
| O-00-0493 | BW-W0474 | kernel-boundaries | partial | subset only |
| O-00-0494 | BW-W0475 | kernel-boundaries | partial | subset only |
| O-00-0495 | BW-W0476 | kernel-boundaries | partial | subset only |
| O-00-0496 | BW-W0477 | kernel-boundaries | partial | subset only |
| O-00-0497 | BW-W0478 | kernel-boundaries | out | not modeled |
| O-00-0708 | BW-W0689 | kernel-boundaries | out | not modeled |
| O-00-0709 | BW-W0690 | kernel-boundaries | out | not modeled |
| O-00-0710 | BW-W0691 | kernel-boundaries | out | not modeled |
| O-00-0711 | BW-W0692 | kernel-boundaries | out | not modeled |
| O-00-0712 | BW-W0693 | kernel-boundaries | out | not modeled |
| O-00-0713 | BW-W0694 | kernel-boundaries | out | not modeled |
| O-00-0714 | BW-W0695 | kernel-boundaries | out | not modeled |
| O-00-0715 | BW-W0696 | kernel-boundaries | out | not modeled |
| O-00-0716 | BW-W0697 | kernel-boundaries | out | not modeled |
| O-00-0717 | BW-W0698 | kernel-boundaries | out | not modeled |
| O-00-0718 | BW-W0699 | kernel-boundaries | out | not modeled |
| O-00-0719 | BW-W0700 | kernel-boundaries | out | not modeled |
| O-00-0720 | BW-W0701 | kernel-boundaries | out | not modeled |
| O-00-0721 | BW-W0702 | kernel-boundaries | out | not modeled |
| O-00-0722 | BW-W0703 | kernel-boundaries | out | not modeled |
| O-00-0723 | BW-W0704 | kernel-boundaries | out | not modeled |
| O-00-0724 | BW-W0705 | kernel-boundaries | out | not modeled |
| O-00-0725 | BW-W0706 | kernel-boundaries | out | not modeled |
| O-00-0726 | BW-W0707 | kernel-boundaries | out | not modeled |
| O-00-0727 | BW-W0708 | kernel-boundaries | out | not modeled |
| O-00-0728 | BW-W0709 | kernel-boundaries | out | not modeled |
| O-00-0729 | BW-W0710 | kernel-boundaries | out | not modeled |
| O-00-0730 | BW-W0711 | kernel-boundaries | out | not modeled |
| O-00-0731 | BW-W0712 | kernel-boundaries | out | not modeled |
| O-00-0732 | BW-W0713 | kernel-boundaries | out | not modeled |
| O-00-0733 | BW-W0714 | kernel-boundaries | out | not modeled |
| O-00-0957 | BW-W0809 | kernel-boundaries | out | not modeled |
| O-00-0958 | BW-W0810 | kernel-boundaries | out | not modeled |
| O-00-0959 | BW-W0811 | kernel-boundaries | out | not modeled |
| O-00-0960 | BW-W0812 | kernel-boundaries | out | not modeled |
| O-00-0961 | BW-W0813 | kernel-boundaries | out | not modeled |
| O-00-0962 | BW-W0814 | kernel-boundaries | out | not modeled |
| O-00-0963 | BW-W0815 | kernel-boundaries | out | not modeled |
| O-00-0964 | BW-W0816 | kernel-boundaries | out | not modeled |
| O-00-0965 | BW-W0817 | kernel-boundaries | out | not modeled |
| O-00-0966 | BW-W0818 | kernel-boundaries | out | not modeled |
| O-00-0967 | BW-W0819 | kernel-boundaries | out | not modeled |
| O-00-1045 | BW-W0852 | kernel-boundaries | out | not modeled |

## What the model checks (all shallow/partial)

- encode：space/owner/identity/revision 非空、必须已是 NFC（否则拒绝）、无前后空白、重复 tuple 拒绝。
- alias_is_not_identity：alias 不得替代 identity。
- single_writer：同一 authority key 不得多 writer。
- forbidden_writer：Provider/read-model/gateway/reconciler/framework 不得 writer。
- fail_closed：unknown space/namespace 拒绝。

未编码：revision 的 versioned 条件、byte-for-byte roundtrip、malformed encoding、identity 永不 recycle、
migration 的 one-way mapping、governed-migration 例外、
跨边界 tuple 的 owner 证明、kernel boundary 的 phase/输出规格、TF00 的 BP04/BP05 边界。

## Tests

test_bp00_canonical.py 5 个 case：tuple、whitespace、alias、writer、fail closed。
运行 python3 spec/contract/reference_models/bp00_canonical_v1/test_bp00_canonical.py → PASS 5 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；tuple/writer 是 fixture premise。
- 876 行 bp00 C3 全 open；91 父（0 encoded/34 partial）有本片子覆盖、57 父 out；本片未动 8,509 父；
  其余 6,799 父（741 bp00 + 6,058 其他域）仍 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
