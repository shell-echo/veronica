# r36 bp04 common protocol/pending Context limited C3 reference model

本页记录 CT414 对 bp04 **common type-specific protocol 62 + pending Context assignment 62 = 124 父**
的 limited C3 reference model：protocol 不选基础设施/不编码 Contract/不声称 Gate/SLO/成熟度/
feasibility；source successor 由 source owner 写、attempt 由 publication 写、inbox attempt 由 inbox
写、final receipt 由 consumer 写；pending Context assignment 绑定 resource key/context/workspace/
boundary mapping，显式后继授权才可复用。权威：ADR-BP04-001-R1 + 010-R1（+003）。不覆盖任何父专属要求（仅通用 fixture，矩阵只登记入口），也不声明真实 source/current、读取、
持久事务、fencing、runtime/Gate、C4–C7 或成熟度。权威：ADR-BP04-002-R1/009-R1。

## Coverage（124 父逐项）

0 encoded / 0 partial / 124 out-of-scope。判据：encoded = 专用谓词；partial = 部分检查；out = 无父
专属路径。Protocol 为无父绑定 fixture，故全部 out。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-04-0001 | R4W-0001 | common type-specific protocol | out | generic-fixture-only |
| O-04-0002 | R4W-0002 | common type-specific protocol | out | generic-fixture-only |
| O-04-0003 | R4W-0003 | common type-specific protocol | out | generic-fixture-only |
| O-04-0004 | R4W-0004 | common type-specific protocol | out | generic-fixture-only |
| O-04-0005 | R4W-0005 | common type-specific protocol | out | generic-fixture-only |
| O-04-0006 | R4W-0006 | common type-specific protocol | out | generic-fixture-only |
| O-04-0007 | R4W-0007 | common type-specific protocol | out | generic-fixture-only |
| O-04-0008 | R4W-0008 | common type-specific protocol | out | generic-fixture-only |
| O-04-0009 | R4W-0009 | common type-specific protocol | out | generic-fixture-only |
| O-04-0010 | R4W-0010 | common type-specific protocol | out | generic-fixture-only |
| O-04-0011 | R4W-0011 | common type-specific protocol | out | generic-fixture-only |
| O-04-0012 | R4W-0012 | common type-specific protocol | out | generic-fixture-only |
| O-04-0013 | R4W-0013 | common type-specific protocol | out | generic-fixture-only |
| O-04-0014 | R4W-0014 | common type-specific protocol | out | generic-fixture-only |
| O-04-0015 | R4W-0015 | common type-specific protocol | out | generic-fixture-only |
| O-04-0016 | R4W-0016 | common type-specific protocol | out | generic-fixture-only |
| O-04-0017 | R4W-0017 | common type-specific protocol | out | generic-fixture-only |
| O-04-0018 | R4W-0018 | common type-specific protocol | out | generic-fixture-only |
| O-04-0019 | R4W-0019 | common type-specific protocol | out | generic-fixture-only |
| O-04-0020 | R4W-0020 | common type-specific protocol | out | generic-fixture-only |
| O-04-0021 | R4W-0021 | common type-specific protocol | out | generic-fixture-only |
| O-04-0022 | R4W-0022 | common type-specific protocol | out | generic-fixture-only |
| O-04-0023 | R4W-0023 | common type-specific protocol | out | generic-fixture-only |
| O-04-0024 | R4W-0024 | common type-specific protocol | out | generic-fixture-only |
| O-04-0025 | R4W-0025 | common type-specific protocol | out | generic-fixture-only |
| O-04-0026 | R4W-0026 | common type-specific protocol | out | generic-fixture-only |
| O-04-0027 | R4W-0027 | common type-specific protocol | out | generic-fixture-only |
| O-04-0028 | R4W-0028 | common type-specific protocol | out | generic-fixture-only |
| O-04-0029 | R4W-0029 | common type-specific protocol | out | generic-fixture-only |
| O-04-0030 | R4W-0030 | common type-specific protocol | out | generic-fixture-only |
| O-04-0031 | R4W-0031 | common type-specific protocol | out | generic-fixture-only |
| O-04-0032 | R4W-0032 | common type-specific protocol | out | generic-fixture-only |
| O-04-0033 | R4W-0033 | common type-specific protocol | out | generic-fixture-only |
| O-04-0034 | R4W-0034 | common type-specific protocol | out | generic-fixture-only |
| O-04-0035 | R4W-0035 | common type-specific protocol | out | generic-fixture-only |
| O-04-0036 | R4W-0036 | common type-specific protocol | out | generic-fixture-only |
| O-04-0037 | R4W-0037 | common type-specific protocol | out | generic-fixture-only |
| O-04-0038 | R4W-0038 | common type-specific protocol | out | generic-fixture-only |
| O-04-0039 | R4W-0039 | common type-specific protocol | out | generic-fixture-only |
| O-04-0040 | R4W-0040 | common type-specific protocol | out | generic-fixture-only |
| O-04-0041 | R4W-0041 | common type-specific protocol | out | generic-fixture-only |
| O-04-0042 | R4W-0042 | common type-specific protocol | out | generic-fixture-only |
| O-04-0043 | R4W-0043 | common type-specific protocol | out | generic-fixture-only |
| O-04-0044 | R4W-0044 | common type-specific protocol | out | generic-fixture-only |
| O-04-0045 | R4W-0045 | common type-specific protocol | out | generic-fixture-only |
| O-04-0046 | R4W-0046 | common type-specific protocol | out | generic-fixture-only |
| O-04-0047 | R4W-0047 | common type-specific protocol | out | generic-fixture-only |
| O-04-0048 | R4W-0048 | common type-specific protocol | out | generic-fixture-only |
| O-04-0049 | R4W-0049 | common type-specific protocol | out | generic-fixture-only |
| O-04-0050 | R4W-0050 | common type-specific protocol | out | generic-fixture-only |
| O-04-0051 | R4W-0051 | common type-specific protocol | out | generic-fixture-only |
| O-04-0052 | R4W-0052 | common type-specific protocol | out | generic-fixture-only |
| O-04-0053 | R4W-0053 | common type-specific protocol | out | generic-fixture-only |
| O-04-0054 | R4W-0054 | common type-specific protocol | out | generic-fixture-only |
| O-04-0067 | R4W-0067 | common type-specific protocol | out | generic-fixture-only |
| O-04-0068 | R4W-0068 | common type-specific protocol | out | generic-fixture-only |
| O-04-0069 | R4W-0069 | common type-specific protocol | out | generic-fixture-only |
| O-04-0094 | R4W-0094 | common type-specific protocol | out | generic-fixture-only |
| O-04-0095 | R4W-0095 | common type-specific protocol | out | generic-fixture-only |
| O-04-0096 | R4W-0096 | common type-specific protocol | out | generic-fixture-only |
| O-04-0097 | R4W-0097 | common type-specific protocol | out | generic-fixture-only |
| O-04-0238 | R4W-0238 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0239 | R4W-0239 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0240 | R4W-0240 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0241 | R4W-0241 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0242 | R4W-0242 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0243 | R4W-0243 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0244 | R4W-0244 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0245 | R4W-0245 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0246 | R4W-0246 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0247 | R4W-0247 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0248 | R4W-0248 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0249 | R4W-0249 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0250 | R4W-0250 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0251 | R4W-0251 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0252 | R4W-0252 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0253 | R4W-0253 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0254 | R4W-0254 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0255 | R4W-0255 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0256 | R4W-0256 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0257 | R4W-0257 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0258 | R4W-0258 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0259 | R4W-0259 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0260 | R4W-0260 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0261 | R4W-0261 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0262 | R4W-0262 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0263 | R4W-0263 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0264 | R4W-0264 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0265 | R4W-0265 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0266 | R4W-0266 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0267 | R4W-0267 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0268 | R4W-0268 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0269 | R4W-0269 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0270 | R4W-0270 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0271 | R4W-0271 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0272 | R4W-0272 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0273 | R4W-0273 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0274 | R4W-0274 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0275 | R4W-0275 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0276 | R4W-0276 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0277 | R4W-0277 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0278 | R4W-0278 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0279 | R4W-0279 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0280 | R4W-0280 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0281 | R4W-0281 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0282 | R4W-0282 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0283 | R4W-0283 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0284 | R4W-0284 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0285 | R4W-0285 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0286 | R4W-0286 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0287 | R4W-0287 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0288 | R4W-0288 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0289 | R4W-0289 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0290 | R4W-0290 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0291 | R4W-0291 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0292 | R4W-0292 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0293 | R4W-0293 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0294 | R4W-0294 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0295 | R4W-0295 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0296 | R4W-0296 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0736 | R4W-0736 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0746 | R4W-0746 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0747 | R4W-0747 | pending Context assignment to BP04 allocation/use and endpoint | out | generic-fixture-only |
| O-04-0753 | R4W-0753 | common type-specific protocol | out | generic-fixture-only |

## What the model checks (all shallow/generic)

- scope：六维（infra/Contract encoding/Gate/SLO/maturity/feasibility）全否。
- owner_writer：fact→owner 四角色（source_owner/publication/inbox/consumer）。
- context_assignment：resource key/context/workspace/boundary mapping 四字段非空。
- pending_no_reuse：pending current；复用需显式 successor 授权。

未编码：各 type-specific protocol 的字段/状态机、owner 分离的具体事实、pending→allocation→active
分步、endpoint 绑定、publication attempt/receipt 内容。

## Tests

test_bp04_protocol.py 4 个 case：scope、owner、assignment、pending。
运行 python3 spec/contract/reference_models/bp04_protocol_v1/test_bp04_protocol.py → PASS 4 / FAILED 0；
需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用本机
Python 3.9。

## Boundaries

- reference model，不是真实执行；owner/fields 是 fixture premise。
- 8,600 父 C3 全域 all open；124 父全部 out（仅通用 fixture）；本片未关闭任何父；其中 4,840 父尚无
  matrix 入口（bp04 余 393；含 312 bp01 原父）。3,776 为按切片入口累计，口径不可由单一 CSV 复算。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
