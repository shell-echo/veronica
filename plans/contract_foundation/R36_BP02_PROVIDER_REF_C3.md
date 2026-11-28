# r36 bp02 provider reference/binding limited C3 reference model

本页记录 CT389 对 r36 provider 表中 bp02 的 48 父的 limited C3 reference model：
ProviderDefinitionRef 仅标识 Veronica 治理的 normalized definition revision；
ExternalProviderServiceRef 仅标识 external service boundary 的受治理投影；ProviderBindingRef 标识恰
一 definition + external service + exact profiles/scope/config 的 immutable binding revision；
consumer 不获得发行原 fact 的权力。不覆盖 48 父全部要求，也不声明真实 source/current、读取、持久
事务、fencing、runtime/Gate、C4–C7 或成熟度。

## Coverage（48 父逐项）

0 encoded / 8 partial / 40 out-of-scope。判据：encoded = 专用谓词；partial = 仅通用前置/部分检查；
out = 无代码路径；均未关闭。

| parent | work | phase | status | note |
|---|---|---|---|---|
| O-02-0174 | PV-W001 | provider | partial | subset only |
| O-02-0175 | PV-W002 | provider | partial | subset only |
| O-02-0176 | PV-W003 | provider | partial | subset only |
| O-02-0177 | PV-W004 | provider | partial | subset only |
| O-02-0178 | PV-W005 | provider | partial | subset only |
| O-02-0179 | PV-W006 | provider | partial | subset only |
| O-02-0180 | PV-W007 | provider | partial | subset only |
| O-02-0181 | PV-W008 | provider | partial | subset only |
| O-02-0497 | PV-W009 | provider | out | not modeled |
| O-02-0498 | PV-W010 | provider | out | not modeled |
| O-02-0499 | PV-W011 | provider | out | not modeled |
| O-02-0500 | PV-W012 | provider | out | not modeled |
| O-02-0501 | PV-W013 | provider | out | not modeled |
| O-02-0502 | PV-W014 | provider | out | not modeled |
| O-02-0503 | PV-W015 | provider | out | not modeled |
| O-02-0504 | PV-W016 | provider | out | not modeled |
| O-02-0505 | PV-W017 | provider | out | not modeled |
| O-02-0506 | PV-W018 | provider | out | not modeled |
| O-02-0507 | PV-W019 | provider | out | not modeled |
| O-02-0508 | PV-W020 | provider | out | not modeled |
| O-02-0509 | PV-W021 | provider | out | not modeled |
| O-02-0510 | PV-W022 | provider | out | not modeled |
| O-02-0511 | PV-W023 | provider | out | not modeled |
| O-02-0512 | PV-W024 | provider | out | not modeled |
| O-02-0513 | PV-W025 | provider | out | not modeled |
| O-02-0514 | PV-W026 | provider | out | not modeled |
| O-02-0515 | PV-W027 | provider | out | not modeled |
| O-02-0516 | PV-W028 | provider | out | not modeled |
| O-02-0517 | PV-W029 | provider | out | not modeled |
| O-02-0518 | PV-W030 | provider | out | not modeled |
| O-02-0519 | PV-W031 | provider | out | not modeled |
| O-02-0520 | PV-W032 | provider | out | not modeled |
| O-02-0521 | PV-W033 | provider | out | not modeled |
| O-02-0522 | PV-W034 | provider | out | not modeled |
| O-02-0523 | PV-W035 | provider | out | not modeled |
| O-02-0524 | PV-W036 | provider | out | not modeled |
| O-02-0525 | PV-W037 | provider | out | not modeled |
| O-02-0526 | PV-W038 | provider | out | not modeled |
| O-02-0527 | PV-W039 | provider | out | not modeled |
| O-02-0528 | PV-W040 | provider | out | not modeled |
| O-02-0529 | PV-W041 | provider | out | not modeled |
| O-02-0530 | PV-W042 | provider | out | not modeled |
| O-02-0531 | PV-W043 | provider | out | not modeled |
| O-02-0532 | PV-W044 | provider | out | not modeled |
| O-02-0533 | PV-W045 | provider | out | not modeled |
| O-02-0759 | PV-W046, PV-W049, PV-W050, PV-W051, PV-W052, PV-W053, PV-W054, PV-W055 | provider | out | not modeled |
| O-02-0760 | PV-W047, PV-W056, PV-W057, PV-W058, PV-W059, PV-W060, PV-W061, PV-W062 | provider | out | not modeled |
| O-02-0761 | PV-W048, PV-W063, PV-W064, PV-W065, PV-W066, PV-W067, PV-W068, PV-W069 | provider | out | not modeled |

## What the model checks (all shallow/partial)

- definition/service：非空字符串且拒绝 latest/current/*，digest 区分 type。
- binding：definition/service/scope 必须 exactly-one（纯量），profiles/config 非空且 profiles 无重复。
- binding_revision：binding/revision 非空。
- no_mint：consumer 不得声称 mint 权力。

未编码：definition/service 的 authority-issued 语义、binding 的 exactly-one definition/service 约束、
profiles/scope/config 的 exact 比较、binding revision 的 immutable 语义、provider qualification/
admission、external service 的真实边界。

## Tests

test_bp02_provider_ref.py 5 个 case：definition/service/binding、binding revision、no mint、absent。
运行 python3 spec/contract/reference_models/bp02_provider_ref_v1/test_bp02_provider_ref.py → PASS 5 /
FAILED 0；需默认解释器（非 -O）。本机 Docker 不可用（docker: command not found），按用户规则使用
本机 Python 3.9。

## Boundaries

- reference model，不是真实执行；definition/service/binding 是 fixture premise。
- 48 父（0 encoded/8 partial）有本片子覆盖、40 父 out；bp02 996 父至此全部有矩阵入口（948 表内 +
  48 provider）；其余 6,934 个尚无矩阵入口的非 bp02 父仍 open；C3 全域 8,600 全 open。
- 不可由本页提升 C3 完成、C4–C7、Gate、runtime 或生产成熟度。
